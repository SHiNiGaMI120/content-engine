"""Quran reels: ayah recitation reel, built from free sources only.

Pipeline (mirrors the n8n flow, but the heavy work runs in GitHub Actions):
  AlQuran Cloud text  ->  islamic.network recitation mp3  ->  generated background stills
  ->  ken-burns segments  ->  ASS ayah text  ->  ffmpeg mux  ->  mp4

No paid services. No API key needed for the core path.
Optional: PEXELS_API_KEY switches the background from generated art to stock footage.
Optional: GEMINI_API_KEY writes the title/description/tags; otherwise a template is used.

CLI:
  python -m engine.reel --surah 105 --ayahs 1-5 --out /tmp/reel/reel.mp4
"""
import os, sys, json, math, random, subprocess, argparse, base64, re
from PIL import Image, ImageDraw, ImageFilter, ImageFont

API = "https://api.alquran.cloud/v1/surah/{n}/{ed}"
CDN = "https://cdn.islamic.network/quran/audio/128/{rec}/{g}.mp3"
RECITERS = {
    "ar.alafasy": "مشاري راشد العفاسي",
    "ar.husary": "محمود خليل الحصري",
    "ar.minshawi": "محمد صديق المنشاوي",
    "ar.hudhaify": "علي الحذيفي",
    "ar.shaatree": "أبو بكر الشاطري",
    "ar.muhammadayyoub": "محمد أيوب",
}
FONT_B = "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf"
if not os.path.exists(FONT_B):
    FONT_B = FONT_R

W, H = 1080, 1920
BW, BH = 1620, 2880          # background stills rendered larger for smooth ken burns
FPS = 30
INTRO, OUTRO = 1.4, 3.0
GAP = 0.30                    # silence after each ayah
MAX_AYAHS = 12                # one reel must stay short; longer ranges are trimmed

def log(*a):
    print(*a, flush=True)

def sh(cmd, **kw):
    subprocess.run(cmd, check=True, **kw)

def dur(path):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
        text=True).strip())

def http_get(url, dest, timeout=120):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "quran-reel/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r, open(dest, "wb") as f:
        f.write(r.read())
    return dest

# ---------------------------------------------------------------- quran text
def fetch_surah(n, edition="quran-simple"):
    tmp = "/tmp/_surah.json"
    http_get(API.format(n=n, ed=edition), tmp)
    d = json.load(open(tmp, encoding="utf-8"))
    if d.get("code") != 200:
        raise RuntimeError("alquran.cloud: %s" % d)
    s = d["data"]
    return {
        "number": s["number"],
        "name": s["name"],                       # e.g. سُورَةُ الفِيلِ
        "en": s["englishName"],
        "count": s["numberOfAyahs"],
        "ayahs": [{"i": a["numberInSurah"], "g": a["number"], "text": a["text"].strip()}
                  for a in s["ayahs"]],
    }

def parse_range(spec, count):
    spec = (spec or "").strip()
    if not spec or spec == "all":
        return 1, count
    m = re.match(r"^(\d+)\s*[-–]\s*(\d+)$", spec)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
    else:
        a = b = int(spec)
    a = max(1, min(a, count)); b = max(a, min(b, count))
    return a, b

# ---------------------------------------------------------------- audio
def ayah_audio(rec, g, work):
    p = os.path.join(work, "%s_%d.mp3" % (rec.replace(".", "_"), g))
    if not os.path.exists(p) or os.path.getsize(p) < 2000:
        http_get(CDN.format(rec=rec, g=g), p)
    return p

# ---------------------------------------------------------------- backgrounds
def _grad(size, stops):
    w, h = size
    img = Image.new("RGB", size, stops[0][1])
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / (h - 1)
        for k in range(len(stops) - 1):
            p0, c0 = stops[k]; p1, c1 = stops[k + 1]
            if p0 <= t <= p1:
                u = (t - p0) / max(1e-6, (p1 - p0))
                c = tuple(int(c0[j] + (c1[j] - c0[j]) * u) for j in range(3))
                break
        else:
            c = stops[-1][1]
        d.line([(0, y), (w, y)], fill=c)
    return img

def _vignette(img, strength=0.55):
    w, h = img.size
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    d.ellipse([-w * 0.35, -h * 0.25, w * 1.35, h * 1.25], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(w * 0.12))
    dark = Image.new("RGB", (w, h), (0, 0, 0))
    return Image.composite(img, dark, m.point(lambda v: int(255 - (255 - v) * strength)))

def _scrim(img):
    """darken top and bottom bands so text always reads"""
    w, h = img.size
    g = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(g)
    for y in range(h):
        t = y / (h - 1)
        a = 0
        if t < 0.22:
            a = int(150 * (1 - t / 0.22) ** 1.4)
        if t > 0.48:
            a = max(a, int(175 * ((t - 0.48) / 0.52) ** 1.25))
        if a:
            d.line([(0, y), (w, y)], fill=(0, 0, 0, a))
    return Image.alpha_composite(img.convert("RGBA"), g).convert("RGB")

def _noise(w, h, octaves=4, seed=1):
    import numpy as np
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        gh, gw = max(2, h >> (octaves + 2 - o)), max(2, w >> (octaves + 2 - o))
        g = rng.random((gh, gw)).astype(np.float32)
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        out += amp * (np.asarray(im, np.float32) / 255.0)
        tot += amp; amp *= 0.55
    out /= tot
    return out

def _crescent(img, cx, cy, r, color=(248, 238, 205)):
    w, h = img.size
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    d.ellipse([cx - r * 1.02 + r * 0.52, cy - r * 1.06 - r * 0.10,
               cx + r * 0.98 + r * 0.52, cy + r * 0.94 - r * 0.10], fill=0)
    halo = mask.filter(ImageFilter.GaussianBlur(r * 0.55)).point(lambda v: int(v * 0.55))
    img = Image.composite(Image.new("RGB", (w, h), (150, 132, 92)), img, halo)
    img = Image.composite(Image.new("RGB", (w, h), color), img, mask)
    return img

def bg_night(path):
    import numpy as np
    img = _grad((BW, BH), [(0.0, (3, 6, 14)), (0.35, (8, 15, 34)), (0.62, (14, 26, 52)), (1.0, (5, 8, 16))])
    band = _noise(BW, BH, 5, 3)                                   # faint milky band
    a = np.asarray(img, np.float32)
    yy = np.linspace(0, 1, BH)[:, None]
    band = np.clip((band - 0.45) * 2.2, 0, 1) * np.exp(-((yy - 0.30) ** 2) / 0.02)
    a += (band[..., None] * np.array([58, 66, 92], np.float32))
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img, "RGBA")
    rnd = random.Random(11)
    for _ in range(700):
        x, y = rnd.uniform(0, BW), rnd.uniform(0, BH * 0.72)
        r = rnd.choice([1, 1, 1, 2, 2, 3, 4]) * (BW / 1080.0)
        al = rnd.randint(35, 235)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(235, 242, 255, al))
    for _ in range(14):                                            # a few bright stars with flare
        x, y = rnd.uniform(0, BW), rnd.uniform(0, BH * 0.55)
        rr = rnd.uniform(3, 5) * (BW / 1080.0)
        d.ellipse([x - rr * 3, y - rr * 3, x + rr * 3, y + rr * 3], fill=(210, 224, 255, 26))
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(255, 255, 255, 240))
        d.line([x - rr * 6, y, x + rr * 6, y], fill=(200, 216, 255, 60), width=2)
        d.line([x, y - rr * 6, x, y + rr * 6], fill=(200, 216, 255, 60), width=2)
    glow = Image.new("L", (BW, BH), 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse([BW * 0.02, BH * 0.60, BW * 0.98, BH * 0.96], fill=105)
    glow = glow.filter(ImageFilter.GaussianBlur(BW * 0.09))
    img = Image.composite(Image.new("RGB", (BW, BH), (44, 62, 104)), img, glow)
    img = _crescent(img, BW * 0.71, BH * 0.185, BW * 0.105)
    img = _vignette(img, 0.42)
    _scrim(img).save(path, quality=95)
    return path

def bg_arabesque(path):
    img = _grad((BW, BH), [(0.0, (3, 10, 9)), (0.45, (7, 19, 16)), (1.0, (3, 8, 8))])
    lay = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    step = BW / 6.0
    for gy in range(-1, int(BH / step) + 2):
        for gx in range(-1, 8):
            cx = gx * step + (step / 2 if gy % 2 else 0)
            cy = gy * step
            for k in range(8):
                a1 = math.radians(k * 45); a2 = math.radians(k * 45 + 45)
                r1, r2 = step * 0.48, step * 0.31
                d.line([(cx + r1 * math.cos(a1), cy + r1 * math.sin(a1)),
                        (cx + r2 * math.cos(a2), cy + r2 * math.sin(a2))],
                       fill=(222, 186, 112, 62), width=max(2, int(BW / 460)))
    lay = lay.filter(ImageFilter.GaussianBlur(0.8))
    img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
    glow = Image.new("L", (BW, BH), 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse([BW * 0.10, BH * 0.26, BW * 0.90, BH * 0.80], fill=120)
    glow = glow.filter(ImageFilter.GaussianBlur(BW * 0.13))
    img = Image.composite(Image.new("RGB", (BW, BH), (26, 50, 42)), img, glow)
    img = _vignette(img, 0.45)
    _scrim(img).save(path, quality=95)
    return path

def bg_clouds(path):
    import numpy as np
    n1 = _noise(BW, BH, 5, 9)
    n2 = _noise(BW, BH, 4, 21)
    img = _grad((BW, BH), [(0.0, (10, 8, 20)), (0.45, (30, 18, 34)), (0.75, (62, 34, 34)), (1.0, (12, 9, 16))])
    a = np.asarray(img, np.float32)
    yy = np.linspace(0, 1, BH)[:, None]
    c = np.clip((n1 * 0.65 + n2 * 0.35 - 0.42) * 2.6, 0, 1)
    c = c * np.clip(1.15 - np.abs(yy - 0.55) * 1.7, 0, 1)
    a += (c[..., None] * np.array([190, 126, 82], np.float32)) * 0.85
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    glow = Image.new("L", (BW, BH), 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse([BW * 0.18, BH * 0.30, BW * 0.86, BH * 0.66], fill=130)
    glow = glow.filter(ImageFilter.GaussianBlur(BW * 0.10))
    img = Image.composite(Image.new("RGB", (BW, BH), (150, 96, 62)), img, glow)
    d = ImageDraw.Draw(img, "RGBA")
    rnd = random.Random(5)
    for _ in range(220):
        x, y = rnd.uniform(0, BW), rnd.uniform(BH * 0.05, BH * 0.9)
        r = rnd.uniform(1.2, 3.6) * (BW / 1080.0)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 228, 178, rnd.randint(30, 95)))
    img = _vignette(img, 0.45)
    _scrim(img).save(path, quality=95)
    return path

BG_BUILDERS = [bg_night, bg_arabesque, bg_clouds]

def backgrounds(work):
    out = []
    for i, f in enumerate(BG_BUILDERS):
        p = os.path.join(work, "bg%d.jpg" % i)
        if not os.path.exists(p):
            f(p)
        out.append(p)
    return out

def pexels_background(work, query="night sky stars"):
    """Optional: stock footage instead of generated art. Needs PEXELS_API_KEY (free)."""
    key = os.getenv("PEXELS_API_KEY")
    if not key:
        return None
    import urllib.parse, urllib.request
    u = "https://api.pexels.com/videos/search?" + urllib.parse.urlencode(
        {"query": query, "orientation": "portrait", "per_page": 5, "size": "medium"})
    req = urllib.request.Request(u, headers={"Authorization": key})
    d = json.loads(urllib.request.urlopen(req, timeout=60).read())
    for v in d.get("videos", []):
        files = sorted(v.get("video_files", []), key=lambda f: (f.get("height") or 0))
        for f in files:
            if (f.get("height") or 0) >= 1280:
                p = os.path.join(work, "pexels.mp4")
                http_get(f["link"], p)
                return p
    return None

# ---------------------------------------------------------------- subtitles
ASS_HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Ayah,Noto Sans Arabic,104,&H00FFFFFF,&H000000FF,&H00000000,&H78000000,-1,0,0,0,100,100,0,0,1,8,3,5,70,70,0,1
Style: Surah,Noto Sans Arabic,60,&H0080D7FF,&H000000FF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,5,2,8,40,40,92,1
Style: Reciter,Noto Sans Arabic,40,&H00C8D0DC,&H000000FF,&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,3,0,8,40,40,172,1
Style: Num,Noto Sans Arabic,54,&H0080D7FF,&H000000FF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,4,0,5,60,60,0,1
Style: Intro,Noto Sans Arabic,108,&H0080D7FF,&H000000FF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,7,3,5,60,60,0,1
Style: IntroSub,Noto Sans Arabic,48,&H00DCDCD2,&H000000FF,&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,4,0,5,60,60,0,1
Style: End,Noto Sans Arabic,92,&H00FFFFFF,&H000000FF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,8,3,5,60,60,0,1
Style: EndSub,Noto Sans Arabic,52,&H00C8D0DC,&H000000FF,&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,4,0,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

def tstamp(t):
    h = int(t // 3600); m = int((t % 3600) // 60); s = t % 60
    return "%d:%02d:%05.2f" % (h, m, s)

def _font(sz):
    try:
        return ImageFont.truetype(FONT_B, sz, layout_engine=ImageFont.Layout.RAQM)
    except Exception:
        return ImageFont.truetype(FONT_B, sz)

def wrap_rtl(text, size, maxw):
    f = _font(size)
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        try:
            wid = probe.textlength(t, font=f, direction="rtl", language="ar")
        except Exception:
            wid = len(t) * size * 0.5
        if wid <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines

AR_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")

def build_ass(path, surah, ayah_segments, reciter_label, total, end_title="تابعنا للمزيد", intro=INTRO, header=None):
    ev = []
    # intro title card
    ev.append("Dialogue: 3,%s,%s,Intro,,0,0,0,,{\\fad(350,320)\\pos(540,880)}%s" % (tstamp(0.15), tstamp(intro - 0.10), surah["name"]))
    ev.append("Dialogue: 3,%s,%s,IntroSub,,0,0,0,,{\\fad(350,320)\\pos(540,1010)}%s" % (tstamp(0.35), tstamp(intro - 0.10), reciter_label))
    # persistent header
    ev.append("Dialogue: 0,%s,%s,Surah,,0,0,0,,{\\fad(300,300)\\pos(540,150)}%s" % (tstamp(intro - 0.2), tstamp(total), surah["name"]))
    ev.append("Dialogue: 0,%s,%s,Reciter,,0,0,0,,{\\fad(300,300)\\pos(540,224)}%s" % (tstamp(intro), tstamp(total), reciter_label))
    for seg in ayah_segments:
        a, b = seg["t0"], seg["t1"]
        lines = wrap_rtl(seg["text"], 104, 940)
        blockh = len(lines) * 104 * 1.45
        badge_y = int(1200 - blockh / 2 - 84)
        ev.append("Dialogue: 1,%s,%s,Num,,0,0,0,,{\\fad(250,250)\\pos(540,%d)}﴿%s﴾" % (
            tstamp(a + 0.12), tstamp(min(b, a + 2.6)), badge_y, str(seg["i"]).translate(AR_DIGITS)))
        ev.append("Dialogue: 1,%s,%s,Ayah,,0,0,0,,{\\fad(220,220)\\pos(540,1200)}%s" % (
            tstamp(a), tstamp(b), "\\N".join(lines)))
    e0 = total - OUTRO + 0.35
    ev.append("Dialogue: 2,%s,%s,End,,0,0,0,,{\\fad(400,400)\\pos(540,850)}%s" % (tstamp(e0), tstamp(total - 0.2), end_title))
    ev.append("Dialogue: 2,%s,%s,EndSub,,0,0,0,,{\\fad(400,400)\\pos(540,985)}%s" % (
        tstamp(e0 + 0.2), tstamp(total - 0.2), surah["name"]))
    open(path, "w", encoding="utf-8").write((header or ASS_HEAD) + "\n".join(ev) + "\n")
    return path

# ---------------------------------------------------------------- render
def segment(bg, nframes, out, zoom_in=True):
    if str(bg).lower().endswith((".mp4", ".mov", ".webm")):
        sh(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", bg, "-t", "%.3f" % (nframes / FPS),
            "-vf", "scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,fps=%d,format=yuv420p" % (W, H, W, H, FPS),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-an", out])
        return out
    z0, z1 = (1.0, 1.09) if zoom_in else (1.09, 1.0)
    vf = ("zoompan=z='%.3f+(%.3f)*on/%d':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
          ":d=%d:s=%dx%d:fps=%d" % (z0, z1 - z0, max(1, nframes - 1), nframes, W, H, FPS))
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", bg, "-vf", vf, "-frames:v", str(nframes),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-an", out])
    return out

def norm_audio(src, dst, tail):
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af",
        "loudnorm=I=-16:TP=-1.5:LRA=11,apad=pad_dur=%.2f" % tail,
        "-ar", "44100", "-ac", "2", dst])
    return dst

def silence(d, dst):
    sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
        "anullsrc=r=44100:cl=stereo", "-t", "%.2f" % d, dst])
    return dst

def render(surah, a, b, reciter="ar.alafasy", work="/tmp/reel_work", out=None,
           title=None, desc=None, tags=None, end_title="تابعنا للمزيد", ass_file=None, bg_url=None,
           ass_header=None, log=log):
    os.makedirs(work, exist_ok=True)
    out = out or os.path.join(work, "reel.mp4")
    if b - a + 1 > MAX_AYAHS:
        log("range %d-%d is %d ayahs: trimming to %d-%d (one reel stays short)" % (a, b, b - a + 1, a, a + MAX_AYAHS - 1))
        b = a + MAX_AYAHS - 1
    ayahs = [x for x in surah["ayahs"] if a <= x["i"] <= b]
    if not ayahs:
        raise RuntimeError("no ayahs in range")

    bgs = backgrounds(work)
    if bg_url:
        stock = os.path.join(work, "stock_bg.mp4")
        if not os.path.exists(stock):
            http_get(bg_url, stock)
        bgs = [stock] * 3
        log("background: stock footage", bg_url)
        pex = None
    else:
        pex = pexels_background(work)
    if pex:
        log("background: pexels stock footage")
    else:
        log("background: generated art (no PEXELS_API_KEY)")

    clips, audios, segments = [], [], []
    t = 0.0
    # intro
    n = int(round(INTRO * FPS))
    clips.append(segment(bgs[0], n, os.path.join(work, "seg_intro.mp4"), True))
    audios.append(silence(INTRO, os.path.join(work, "a_intro.wav")))
    t += INTRO

    for k, ay in enumerate(ayahs):
        mp3 = ayah_audio(reciter, ay["g"], work)
        wav = norm_audio(mp3, os.path.join(work, "a_%d.wav" % ay["g"]), GAP)
        d = dur(wav)
        n = int(round(d * FPS))
        clips.append(segment(bgs[(k + 1) % len(bgs)], n, os.path.join(work, "seg_%d.mp4" % ay["g"]), k % 2 == 0))
        audios.append(wav)
        segments.append({"i": ay["i"], "text": ay["text"], "t0": t, "t1": t + d - GAP * 0.5})
        t += d
        log("ayah %d/%d  %.1fs" % (ay["i"], b, d))

    n = int(round(OUTRO * FPS))
    clips.append(segment(bgs[2], n, os.path.join(work, "seg_outro.mp4"), False))
    audios.append(silence(OUTRO, os.path.join(work, "a_outro.wav")))
    total = t + OUTRO

    # concat video
    with open(os.path.join(work, "v.txt"), "w") as f:
        for c in clips:
            f.write("file '%s'\n" % os.path.abspath(c))
    sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i",
        os.path.join(work, "v.txt"), "-c", "copy", os.path.join(work, "v.mp4")])
    with open(os.path.join(work, "a.txt"), "w") as f:
        for x in audios:
            f.write("file '%s'\n" % os.path.abspath(x))
    sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i",
        os.path.join(work, "a.txt"), "-c", "copy", os.path.join(work, "a.wav")])

    rec_label = "بصوت " + RECITERS.get(reciter, reciter)
    if ass_file and os.path.exists(ass_file):
        ass = ass_file                      # subtitles built upstream (n8n) win
        log("subtitles: upstream ASS", ass)
    else:
        ass = build_ass(os.path.join(work, "subs.ass"), surah, segments, rec_label, total, end_title, header=ass_header)
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(work, "v.mp4"),
        "-i", os.path.join(work, "a.wav"), "-vf", "ass=%s" % ass,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", out])
    log("wrote %s  (%.1fs)" % (out, dur(out)))

    meta = make_meta(surah, ayahs, reciter, title, desc, tags)
    try:
        meta["ass"] = open(ass, encoding="utf-8").read()
    except Exception:
        pass
    json.dump(meta, open(os.path.splitext(out)[0] + ".json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    return out, meta

# ---------------------------------------------------------------- metadata
def make_meta(surah, ayahs, reciter, title=None, desc=None, tags=None):
    names = "، ".join("الآية %s" % str(x["i"]).translate(AR_DIGITS) for x in ayahs)
    t = title or ("سورة %s | %s" % (surah["name"].replace("سُورَةُ ", ""), names))
    d = desc or (
        "تلاوة %s من سورة %s بصوت %s.\n\n%s\n\n"
        "لو التلاوة عجبتك، اعمل لايك واشترك في القناة، وفعّل الجرس عشان يوصلك كل جديد.\n"
        "#قرآن #تلاوة #سورة_%s"
    ) % (names, surah["name"].replace("سُورَةُ ", ""), RECITERS.get(reciter, reciter),
         "\n".join(x["text"] for x in ayahs), surah["en"])
    tg = tags or ["قرآن", "تلاوة", "القرآن الكريم", surah["name"], surah["en"], "quran", "recitation", "shorts"]
    return {"title": t, "description": d, "tags": tg,
            "surah": surah["number"], "ayahs": [x["i"] for x in ayahs], "reciter": reciter,
            "made_for_kids": False}

def gemini_meta(surah, ayahs, reciter):
    """Optional: Gemini free tier writes a hook title + description. Falls back to the template."""
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        return None
    try:
        import urllib.request
        body = {"contents": [{"parts": [{"text":
            "اكتب عنواناً قصيراً (أقل من 70 حرفاً) ووصفاً (3 أسطر) و10 هاشتاجات لريل قرآني "
            "من سورة %s، الآيات %s، بصوت %s. أعد JSON فقط بالشكل "
            '{"title":"","description":"","tags":[]}' % (surah["en"], ",".join(str(x["i"]) for x in ayahs), reciter)}]}]}
        req = urllib.request.Request(
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-flash-lite:generateContent",
            data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": key})
        r = json.loads(urllib.request.urlopen(req, timeout=90).read())
        txt = r["candidates"][0]["content"]["parts"][0]["text"]
        txt = re.sub(r"^```[a-zA-Z]*\n?|```$", "", txt.strip())
        return json.loads(txt)
    except Exception as e:
        log("gemini meta skipped:", e)
        return None

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--surah", type=int, default=105)
    ap.add_argument("--ayahs", default="1-5")
    ap.add_argument("--reciter", default="ar.alafasy")
    ap.add_argument("--work", default="/tmp/reel_work")
    ap.add_argument("--out", default=None)
    ap.add_argument("--end-title", default="تابعنا للمزيد")
    ap.add_argument("--no-gemini", action="store_true")
    ap.add_argument("--title", default=None)
    ap.add_argument("--desc", default=None)
    ap.add_argument("--tags", default=None, help="comma separated")
    ap.add_argument("--ass", default=None, help="use this ASS file instead of building one")
    ap.add_argument("--ass-b64", default=None, help="base64 ASS from an upstream builder")
    ap.add_argument("--bg-url", default=None, help="stock background video URL (Pexels etc.)")
    ap.add_argument("--ass-header-b64", default=None, help="ASS header/styles built upstream (base64)")
    o = ap.parse_args(argv)
    s = fetch_surah(o.surah)
    a, b = parse_range(o.ayahs, s["count"])
    log("surah %s (%s) ayahs %d-%d of %d" % (s["name"], s["en"], a, b, s["count"]))
    ayahs = [x for x in s["ayahs"] if a <= x["i"] <= b]
    g = None if o.no_gemini else gemini_meta(s, ayahs, o.reciter)
    ass_file = o.ass
    if not ass_file and o.ass_b64:
        ass_file = os.path.join(o.work, "upstream.ass")
        open(ass_file, "wb").write(base64.b64decode(o.ass_b64))
    hdr = base64.b64decode(o.ass_header_b64).decode("utf-8") if o.ass_header_b64 else None
    tags = [t.strip() for t in o.tags.split(",") if t.strip()] if o.tags else (g or {}).get("tags")
    out, meta = render(s, a, b, o.reciter, o.work, o.out, end_title=o.end_title,
                       title=o.title or (g or {}).get("title"),
                       desc=o.desc or (g or {}).get("description"),
                       tags=tags, ass_file=ass_file, bg_url=o.bg_url, ass_header=hdr)
    log(json.dumps(meta, ensure_ascii=False)[:400])

if __name__ == "__main__":
    main()
