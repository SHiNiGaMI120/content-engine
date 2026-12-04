"""Religious STORY reels: narration + Quranic verses, no depiction of any person.

Rules baked in:
  * every verse shown on screen is fetched live from AlQuran Cloud (exact text, never retyped)
  * narration is short, clear Arabic; the sources are written into the metadata and the end card
  * visuals are abstract: landscapes, light, water, rock, arabesque. No prophets, no companions,
    no faces of any kind, no characters at all.
  * voice: edge-tts (free) Egyptian Arabic; the Quranic verse itself is the reciter's audio,
    never a synthetic voice.

CLI:
  python -m engine.story_reel --story kahf --out /tmp/story/story.mp4
"""
import os, sys, json, math, random, subprocess, argparse, time
from PIL import Image, ImageDraw, ImageFilter
from engine import reel as R

W, H, FPS = R.W, R.H, R.FPS
BW, BH = R.BW, R.BH
VOICE = os.getenv("STORY_VOICE", "ar-EG-ShakirNeural")
GAP = 0.45

STORIES = {
    "buruj": {
        "title": "أصحاب الأخدود",
        "sources": ["سورة البروج: ٤-٨، ١١"],
        "reciter": "ar.alafasy",
        "scenes": [
            {"n": "في زمن بعيد، حفر قومٌ أخدودًا في الأرض، وأشعلوا فيه نارًا ذات وقود.",
             "bg": "fire"},
            {"n": "", "v": (85, "4-5"), "bg": "fire"},
            {"n": "قعدوا حول النار، وهم على ما يفعلون بالمؤمنين شهود.",
             "bg": "fire"},
            {"n": "", "v": (85, "6-7"), "bg": "fire"},
            {"n": "وما كان ذنب المؤمنين عندهم إلا أنهم آمنوا بالله العزيز الحميد.",
             "bg": "rays"},
            {"n": "", "v": (85, "8"), "bg": "rays"},
            {"n": "أما الذين آمنوا وعملوا الصالحات، فلهم جنات تجري من تحتها الأنهار.",
             "bg": "dawn"},
            {"n": "", "v": (85, "11"), "bg": "dawn"},
        ],
    },
    "kahf": {
        "title": "أصحاب الكهف",
        "sources": ["سورة الكهف: ١٠-١٧، ٢٥-٢٦", "تفسير ابن كثير"],
        "reciter": "ar.alafasy",
        "scenes": [
            {"n": "في زمن بعيد، كان قومٌ يعبدون الأصنام، ويعادون من يقول: ربنا الله.",
             "bg": "town"},
            {"n": "فتيةٌ صغار آمنوا بالله وحده، فخرجوا من المدينة هاربين بدينهم.",
             "bg": "cave"},
            {"n": "لجأوا إلى كهفٍ في الجبل، ودعوا الله أن يرحمهم ويهيّئ لهم رشدًا.",
             "v": (18, "10"), "bg": "cave"},
            {"n": "فأنامهم الله فيه سنين عددا، والشمس تزاور عن كهفهم ذات اليمين.",
             "bg": "rays"},
            {"n": "وبعد ثلاث مئة سنين وزيادة، بعثهم الله، فقاموا يسأل بعضهم بعضًا: كم لبثتم؟",
             "bg": "dawn"},
        ],
    },
}


# ---------------------------------------------------------------- visuals
def _grad(stops):
    img = Image.new("RGB", (BW, BH), stops[0][1])
    d = ImageDraw.Draw(img)
    for y in range(BH):
        t = y / (BH - 1)
        c = stops[-1][1]
        for k in range(len(stops) - 1):
            p0, c0 = stops[k]; p1, c1 = stops[k + 1]
            if p0 <= t <= p1:
                u = (t - p0) / max(1e-6, p1 - p0)
                c = tuple(int(c0[j] + (c1[j] - c0[j]) * u) for j in range(3))
                break
        d.line([(0, y), (BW, y)], fill=c)
    return img

def _rock(img, seed, y0, flip=False):
    rnd = random.Random(seed)
    d = ImageDraw.Draw(img, "RGBA")
    for side in (0, 1):
        pts = []
        x = 0 if side == 0 else BW
        base = BW * 0.34
        n = 7
        for i in range(n + 1):
            yy = y0 + (BH - y0) * i / n
            xx = (0 if side == 0 else BW) + (1 if side == 0 else -1) * (base * (0.45 + rnd.random() * 0.55))
            pts.append((xx, yy))
        pts += [(x, BH), (x, y0)]
        d.polygon(pts, fill=(6, 7, 10, 255))
    return img

def _shaft(img, cx=0.30, top=0.02, w=0.16, color=(190, 200, 220), alpha=60):
    lay = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.polygon([(BW * (cx - w * 0.25), BH * top), (BW * (cx + w * 0.25), BH * top),
               (BW * (cx + w * 1.5), BH), (BW * (cx + w * 0.2), BH)],
              fill=color + (alpha,))
    lay = lay.filter(ImageFilter.GaussianBlur(BW * 0.05))
    return Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")

def bg_town(path):
    img = _grad([(0.0, (10, 9, 18)), (0.45, (32, 24, 40)), (0.75, (70, 44, 40)), (1.0, (12, 10, 14))])
    img = _shaft(img, 0.62, 0.0, 0.10, (240, 200, 150), 45)
    d = ImageDraw.Draw(img, "RGBA")
    rnd = random.Random(4)
    for i in range(16):                                   # flat-roofed houses, no people
        x = rnd.uniform(-40, BW); w = rnd.uniform(90, 260); h = rnd.uniform(120, 420)
        y = BH * 0.72 + rnd.uniform(-40, 120)
        d.rectangle([x, y - h, x + w, y + 60], fill=(8, 8, 12, 235))
        d.rectangle([x + w * 0.25, y - h - 26, x + w * 0.45, y - h], fill=(8, 8, 12, 235))
    img = R._vignette(img, 0.5)
    R._scrim(img).save(path, quality=95); return path

def bg_cave(path):
    img = _grad([(0.0, (14, 13, 16)), (0.4, (26, 24, 28)), (0.8, (34, 30, 30)), (1.0, (8, 8, 10))])
    img = _shaft(img, 0.34, 0.0, 0.20, (200, 205, 220), 70)
    img = _rock(img, 3, BH * 0.10)
    img = _rock(img, 8, BH * 0.22)
    img = R._vignette(img, 0.55)
    R._scrim(img).save(path, quality=95); return path

def bg_sleep(path):
    img = _grad([(0.0, (8, 10, 18)), (0.5, (14, 17, 28)), (1.0, (6, 7, 12))])
    img = _rock(img, 5, BH * 0.16)
    img = _shaft(img, 0.42, 0.0, 0.12, (150, 165, 200), 40)
    img = R._vignette(img, 0.6)
    R._scrim(img).save(path, quality=95); return path

def bg_rays(path):
    img = _grad([(0.0, (16, 18, 26)), (0.5, (30, 32, 40)), (1.0, (10, 10, 14))])
    for i, (cx, a) in enumerate(((0.22, 80), (0.40, 55), (0.58, 40))):
        img = _shaft(img, cx, 0.0, 0.07 + i * 0.02, (235, 232, 215), a)
    img = _rock(img, 11, BH * 0.30)
    img = R._vignette(img, 0.5)
    R._scrim(img).save(path, quality=95); return path

def bg_dawn(path):
    img = _grad([(0.0, (12, 14, 30)), (0.35, (36, 40, 66)), (0.62, (120, 96, 88)), (1.0, (18, 16, 22))])
    glow = Image.new("L", (BW, BH), 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse([BW * 0.10, BH * 0.42, BW * 0.95, BH * 0.72], fill=160)
    glow = glow.filter(ImageFilter.GaussianBlur(BW * 0.09))
    img = Image.composite(Image.new("RGB", (BW, BH), (220, 170, 120)), img, glow)
    img = R._vignette(img, 0.45)
    R._scrim(img).save(path, quality=95); return path


def bg_fire(path):
    img = _grad([(0.0, (10, 6, 6)), (0.45, (46, 14, 8)), (0.78, (120, 42, 10)), (1.0, (210, 96, 18))])
    img = img.filter(ImageFilter.GaussianBlur(1.2))
    d = ImageDraw.Draw(img, "RGBA")
    rnd = random.Random(85)
    for k in range(240):
        x = rnd.uniform(0, BW); y = rnd.uniform(BH * 0.55, BH)
        r = rnd.uniform(1.0, 3.2) * (1 + (y / BH))
        a = int(90 + 150 * (y / BH))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, int(170 + 60 * rnd.random()), 60, a))
    lay = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
    dl = ImageDraw.Draw(lay)
    dl.rectangle([0, BH * 0.80, BW, BH], fill=(255, 140, 40, 40))
    img = Image.alpha_composite(img.convert("RGBA"), lay.filter(ImageFilter.GaussianBlur(28))).convert("RGB")
    img = R._vignette(img, 0.55)
    img.save(path); return path

BGS = {"town": bg_town, "fire": bg_fire, "cave": bg_cave, "sleep": bg_sleep, "rays": bg_rays, "dawn": bg_dawn}

def background(work, name):
    p = os.path.join(work, "sbg_%s.jpg" % name)
    if not os.path.exists(p):
        BGS.get(name, bg_cave)(p)
    return p


# ---------------------------------------------------------------- voice
_EDGE_OK = [True]


def tts(text, dst, tries=2):
    """Narration voice. edge-tts first (free), gTTS as the fallback: the edge service
    started returning no audio for religious Arabic phrases, so we fall back and stop
    retrying edge for the rest of the run."""
    if os.path.exists(dst) and os.path.getsize(dst) > 6000:
        return dst
    last = None
    if _EDGE_OK[0]:
        for k in range(tries):
            try:
                subprocess.run([sys.executable, "-m", "edge_tts", "--voice", VOICE, "--rate=-4%",
                                "--text", text, "--write-media", dst], check=True,
                               timeout=90, capture_output=True)
                if os.path.getsize(dst) > 6000:
                    return dst
                last = "tiny file"
            except Exception as e:
                last = e
            time.sleep(1 + k)
            if os.path.exists(dst) and os.path.getsize(dst) <= 6000:
                os.remove(dst)
        _EDGE_OK[0] = False
        R.log("edge-tts gave no audio; switching to gTTS for the rest of this run")
    try:
        from gtts import gTTS
        gTTS(text=text, lang="ar").save(dst)
        if os.path.getsize(dst) > 6000:
            return dst
    except Exception as e:
        last = e
    raise RuntimeError("tts failed: %s" % last)


# ---------------------------------------------------------------- build
ASS_HEAD = R.ASS_HEAD.replace(
    "Style: EndSub,",
    "Style: Narr,Noto Sans Arabic,76,&H00FFFFFF,&H000000FF,&H00000000,&H78000000,-1,0,0,0,100,100,0,0,1,6,3,2,80,80,300,1\n"
    "Style: Verse,Noto Sans Arabic,86,&H0080D7FF,&H000000FF,&H00000000,&H78000000,-1,0,0,0,100,100,0,0,1,7,3,5,80,80,0,1\n"
    "Style: EndSub,")


def seg(bg, n, path, z):
    if os.path.exists(path) and os.path.getsize(path) > 20000:
        return path
    tmp = path + ".part.mp4"
    R.segment(bg, n, tmp, z)
    os.replace(tmp, path)
    return path


def render_story(spec, work="/tmp/story_work", out=None, log=R.log):
    os.makedirs(work, exist_ok=True)
    out = out or os.path.join(work, "story.mp4")
    clips, audios, beats, sources_txt = [], [], [], " | ".join(spec["sources"])
    t = 0.0

    # intro
    n = int(round(1.6 * FPS))
    clips.append(seg(background(work, spec["scenes"][0]["bg"]), n, os.path.join(work, "c0.mp4"), True))
    audios.append(R.silence(1.6, os.path.join(work, "a0.wav")))
    t += 1.6

    for i, sc in enumerate(spec["scenes"]):
        bgp = background(work, sc.get("bg", "cave"))
        # 1) narration (a scene may carry only a verse)
        if not sc.get("n"):
            v0 = sc.get("v")
            if v0:
                s0 = R.fetch_surah(v0[0])
                a0, a1 = R.parse_range(v0[1], s0["count"])
                ay0 = [x for x in s0["ayahs"] if a0 <= x["i"] <= a1]
                mp3s0 = [R.ayah_audio(spec.get("reciter", "ar.husary"), x["g"], work) for x in ay0]
                parts0 = [R.norm_audio(m, os.path.join(work, "v%d_%d.wav" % (i, x["i"])), 0.15) for m, x in zip(mp3s0, ay0)]
                vd0 = sum(R.dur(p) for p in parts0)
                cat0 = os.path.join(work, "v%d.wav" % i)
                with open(os.path.join(work, "vc%d.txt" % i), "w") as f:
                    for p in parts0:
                        f.write("file '%s'\n" % os.path.abspath(p))
                R.sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i",
                      os.path.join(work, "vc%d.txt" % i), "-c", "copy", cat0])
                clips.append(seg(bgp, int(round(vd0 * FPS)), os.path.join(work, "s%d_v.mp4" % i), i % 2 == 0))
                audios.append(cat0)
                txt0 = "\\N".join(R.wrap_rtl(" ".join(x["text"] for x in ay0), 86, 900))
                beats.append({"t0": t + 0.1, "t1": t + vd0 - 0.15, "style": "Verse", "text": txt0, "y": 1150, "raw": True})
                t += vd0
                log("scene %d/%d (verse only) %.1fs" % (i + 1, len(spec["scenes"]), t))
                continue
            continue
        mp3 = tts(sc["n"], os.path.join(work, "n%d.mp3" % i))
        wav = R.norm_audio(mp3, os.path.join(work, "n%d.wav" % i), GAP)
        d = R.dur(wav)
        clips.append(seg(bgp, int(round(d * FPS)), os.path.join(work, "s%d_n.mp4" % i), i % 2 == 0))
        audios.append(wav)
        beats.append({"t0": t, "t1": t + d - 0.15, "style": "Narr", "text": sc["n"], "y": 1390})
        t += d
        # 2) verse (exact text from AlQuran Cloud, real recitation)
        v = sc.get("v")
        if v:
            s = R.fetch_surah(v[0])
            a0, a1 = R.parse_range(v[1], s["count"])
            ay = [x for x in s["ayahs"] if a0 <= x["i"] <= a1]
            mp3s = [R.ayah_audio(spec.get("reciter", "ar.husary"), x["g"], work) for x in ay]
            parts = [R.norm_audio(m, os.path.join(work, "v%d_%d.wav" % (i, x["i"])), 0.15) for m, x in zip(mp3s, ay)]
            vd = 0.0
            for p in parts:
                vd += R.dur(p)
            cat = os.path.join(work, "v%d.wav" % i)
            with open(os.path.join(work, "vc%d.txt" % i), "w") as f:
                for p in parts:
                    f.write("file '%s'\n" % os.path.abspath(p))
            R.sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i",
                  os.path.join(work, "vc%d.txt" % i), "-c", "copy", cat])
            clips.append(seg(background(work, "rays" if sc.get("bg") != "rays" else "dawn"),
                             int(round(vd * FPS)), os.path.join(work, "s%d_v.mp4" % i), i % 2 == 1))
            audios.append(cat)
            txt = "\\N".join(R.wrap_rtl(" ".join(x["text"] for x in ay), 86, 900))
            beats.append({"t0": t + 0.1, "t1": t + vd - 0.15, "style": "Verse", "text": txt, "y": 1150, "raw": True})
            t += vd
        log("scene %d/%d  %.1fs" % (i + 1, len(spec["scenes"]), t))

    OUT = 3.4
    n = int(round(OUT * FPS))
    clips.append(seg(background(work, "dawn"), n, os.path.join(work, "c_out.mp4"), False))
    audios.append(R.silence(OUT, os.path.join(work, "a_out.wav")))
    total = t + OUT

    with open(os.path.join(work, "v.txt"), "w") as f:
        for c in clips:
            f.write("file '%s'\n" % os.path.abspath(c))
    R.sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i",
          os.path.join(work, "v.txt"), "-c", "copy", os.path.join(work, "v.mp4")])
    with open(os.path.join(work, "a.txt"), "w") as f:
        for x in audios:
            f.write("file '%s'\n" % os.path.abspath(x))
    R.sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i",
          os.path.join(work, "a.txt"), "-c", "copy", os.path.join(work, "a.wav")])

    ev = ["Dialogue: 3,0:00:00.15,0:00:01.45,Intro,,0,0,0,,{\\fad(300,280)\\pos(540,880)}%s" % spec["title"],
          "Dialogue: 3,0:00:00.35,0:00:01.45,IntroSub,,0,0,0,,{\\fad(300,280)\\pos(540,1010)}قصة من القرآن"]
    ev.append("Dialogue: 0,0:00:01.40,%s,Surah,,0,0,0,,{\\fad(300,300)\\pos(540,150)}%s" % (R.tstamp(total), spec["title"]))
    for b in beats:
        body = b["text"] if b.get("raw") else "\\N".join(R.wrap_rtl(b["text"], 64, 920))
        ev.append("Dialogue: 1,%s,%s,%s,,0,0,0,,{\\fad(240,240)\\pos(540,%d)}%s" % (
            R.tstamp(b["t0"]), R.tstamp(b["t1"]), b["style"], b["y"], body))
    e0 = total - OUT + 0.4
    ev.append("Dialogue: 2,%s,%s,End,,0,0,0,,{\\fad(400,400)\\pos(540,800)}المصادر" % (R.tstamp(e0), R.tstamp(total - 0.2)))
    ev.append("Dialogue: 2,%s,%s,EndSub,,0,0,0,,{\\fad(400,400)\\pos(540,930)}%s" % (R.tstamp(e0 + 0.2), R.tstamp(total - 0.2), sources_txt))
    ev.append("Dialogue: 2,%s,%s,EndSub,,0,0,0,,{\\fad(400,400)\\pos(540,1080)}تابعنا للمزيد" % (R.tstamp(e0 + 0.4), R.tstamp(total - 0.2)))
    ass = os.path.join(work, "story.ass")
    open(ass, "w", encoding="utf-8").write(ASS_HEAD + "\n".join(ev) + "\n")

    R.sh(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(work, "v.mp4"),
          "-i", os.path.join(work, "a.wav"), "-vf", "ass=%s" % ass,
          "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p",
          "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", out])
    log("wrote %s (%.1fs)" % (out, R.dur(out)))
    meta = {
        "title": "%s | قصة من القرآن" % spec["title"],
        "description": "%s\n\nالمصادر: %s\n\n#قصص_القرآن #قرآن #shorts" % (spec["title"], sources_txt),
        "tags": ["قصص القرآن", "قصص الأنبياء", spec["title"], "quran stories", "islamic stories", "shorts"],
        "story": spec["title"], "sources": spec["sources"],
        "voice": VOICE, "visuals": "abstract: no prophets, no companions, no faces",
        "ass": open(ass, encoding="utf-8").read(),
    }
    json.dump(meta, open(os.path.splitext(out)[0] + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out, meta


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--story", default="kahf")
    ap.add_argument("--work", default="/tmp/story_work")
    ap.add_argument("--out", default=None)
    o = ap.parse_args(argv)
    spec = STORIES[o.story]
    render_story(spec, o.work, o.out)


if __name__ == "__main__":
    main()
