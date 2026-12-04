"""One-surah reel from a single continuous recording (QuranicAudio / Quran Foundation).

The recording is one continuous file, so no per-ayah sync is claimed: the whole surah
text sits on screen for the whole recitation, with the ayah numbers inline.

Rights note (QuranicAudio developer terms): credited finished videos are allowed;
credit the Foundation and the reciter, do not rehost the raw audio, do not commit it
to the repo, and keep no server copy for more than a week. This module downloads the
file to a temp work dir and never writes it anywhere else.

CLI:
  python -m engine.single_reel --surah 105 --audio /tmp/luhaidan_105.mp3 \
      --label "محمد اللحيدان" --credit "QuranicAudio — مؤسسة القرآن" --out /tmp/x/reel.mp4
"""
import os, json, argparse, subprocess
from engine import reel as R

AR_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def render_block(surah_num, audio, label, credit, out, work="/tmp/block_work",
                 bg="night", start=0.0, end=None, log=R.log):
    os.makedirs(work, exist_ok=True)
    s = R.fetch_surah(surah_num)
    # trim the leading/trailing silence of the recording, normalise loudness
    trim = os.path.join(work, "rec.wav")
    args = ["ffmpeg", "-y", "-loglevel", "error", "-i", audio, "-ss", "%.2f" % start]
    if end:
        args += ["-to", "%.2f" % end]
    args += ["-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "44100", "-ac", "2", trim]
    R.sh(args)
    d = R.dur(trim)

    bgs = R.backgrounds(work)
    bgp = bgs[0] if bg == "night" else bgs[1]

    INTRO, OUTRO = 1.6, 3.2
    clips = [R.segment(bgp, int(round(INTRO * R.FPS)), os.path.join(work, "b0.mp4"), True),
             R.segment(bgp, int(round(d * R.FPS)), os.path.join(work, "b1.mp4"), False),
             R.segment(bgs[2], int(round(OUTRO * R.FPS)), os.path.join(work, "b2.mp4"), True)]
    audios = [R.silence(INTRO, os.path.join(work, "ba0.wav")), trim,
              R.silence(OUTRO, os.path.join(work, "ba2.wav"))]
    total = INTRO + d + OUTRO

    with open(os.path.join(work, "v.txt"), "w") as f:
        for c in clips:
            f.write("file '%s'\n" % os.path.abspath(c))
    R.sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i",
          os.path.join(work, "v.txt"), "-c", "copy", os.path.join(work, "v.mp4")])
    with open(os.path.join(work, "a.txt"), "w") as f:
        for a in audios:
            f.write("file '%s'\n" % os.path.abspath(a))
    R.sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i",
          os.path.join(work, "a.txt"), "-c", "copy", os.path.join(work, "a.wav")])

    body = " ".join("%s ﴿%s﴾" % (a["text"], str(a["i"]).translate(AR_DIGITS)) for a in s["ayahs"])
    lines = R.wrap_rtl(body, 72, 930)
    ev = ["Dialogue: 3,0:00:00.15,0:00:01.45,Intro,,0,0,0,,{\\fad(300,280)\\pos(540,880)}%s" % s["name"],
          "Dialogue: 3,0:00:00.35,0:00:01.45,IntroSub,,0,0,0,,{\\fad(300,280)\\pos(540,1010)}%s" % label,
          "Dialogue: 0,0:00:01.40,%s,Surah,,0,0,0,,{\\fad(300,300)\\pos(540,150)}%s" % (R.tstamp(total), s["name"]),
          "Dialogue: 0,0:00:01.40,%s,Reciter,,0,0,0,,{\\fad(300,300)\\pos(540,224)}%s" % (R.tstamp(total), label)]
    for i, ln in enumerate(lines):
        pass
    ev.append("Dialogue: 1,%s,%s,Ayah,,0,0,0,,{\\fad(400,400)\\pos(540,1180)}%s" % (
        R.tstamp(INTRO), R.tstamp(INTRO + d), "\\N".join(lines)))
    e0 = total - OUTRO + 0.35
    ev.append("Dialogue: 2,%s,%s,End,,0,0,0,,{\\fad(400,400)\\pos(540,820)}%s" % (R.tstamp(e0), R.tstamp(total - 0.2), "تلاوة عطرة"))
    ev.append("Dialogue: 2,%s,%s,EndSub,,0,0,0,,{\\fad(400,400)\\pos(540,950)}%s" % (R.tstamp(e0 + 0.2), R.tstamp(total - 0.2), credit))
    ev.append("Dialogue: 2,%s,%s,EndSub,,0,0,0,,{\\fad(400,400)\\pos(540,1080)}تابعنا للمزيد" % (R.tstamp(e0 + 0.4), R.tstamp(total - 0.2)))
    ass = os.path.join(work, "block.ass")
    open(ass, "w", encoding="utf-8").write(R.ASS_HEAD + "\n".join(ev) + "\n")

    R.sh(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(work, "v.mp4"),
          "-i", os.path.join(work, "a.wav"), "-vf", "ass=%s" % ass,
          "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p",
          "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", out])
    meta = {"title": "سورة %s | %s" % (s["en"], label),
            "description": "تلاوة سورة %s بصوت %s.\n\nالتسجيل: %s\n\n#قرآن #تلاوة #shorts" % (
                s["name"], label, credit),
            "tags": ["قرآن", "تلاوة", s["name"], s["en"], "quran", "recitation", "shorts"],
            "surah": s["number"], "reciter": label, "credit": credit,
            "note": "continuous recording, whole surah on screen, no per-ayah sync claimed",
            "ass": open(ass, encoding="utf-8").read()}
    json.dump(meta, open(os.path.splitext(out)[0] + ".json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    log("wrote %s (%.1fs)" % (out, R.dur(out)))
    return out, meta


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--surah", type=int, default=105)
    ap.add_argument("--audio", required=True)
    ap.add_argument("--label", default="محمد اللحيدان")
    ap.add_argument("--credit", default="QuranicAudio — مؤسسة القرآن")
    ap.add_argument("--work", default="/tmp/block_work")
    ap.add_argument("--out", default=None)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=None)
    o = ap.parse_args(argv)
    render_block(o.surah, o.audio, o.label, o.credit,
                 o.out or os.path.join(o.work, "reel.mp4"), o.work, start=o.start, end=o.end)


if __name__ == "__main__":
    main()
