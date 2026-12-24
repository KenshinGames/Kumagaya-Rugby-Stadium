"""scripts/short.py が描いたコマをつないで、縦のショート動画を out/ に作る(Blender は要らない)。

  python3 scripts/short_assemble.py            # out/kumagaya_short.mp4(文字と音楽つき)と out/kumagaya_short_clean.mp4(文字も音もなし)
  python3 scripts/short_assemble.py --preview  # build/short_preview の小さいコマから out/kumagaya_short_preview.mp4

文字は tools/short_text.swift、音は scripts/short_music.py が作る。色はカットごとに GRADE で整える(描き直さずに直せる)。
"""
import argparse
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPS, BEAT = 24, 15
SHOTS = [(1, 12), (2, 6), (3, 6), (4, 6), (5, 6), (6, 6), (7, 12)]          # scripts/short.py の SHOTS と同じ拍の数
TOTAL = sum(b for _, b in SHOTS) * BEAT / FPS
FADE = 0.8
# カットごとの色(ffmpeg のフィルタ)
GRADE = {
    1: "eq=contrast=1.10:saturation=1.12:gamma=0.97,colorbalance=rs=-0.01:bs=0.02:rm=0.02:bm=-0.02:rh=0.03:bh=-0.03",
    2: "eq=contrast=1.05:saturation=1.05,colorbalance=rm=0.02:bm=-0.02:rh=0.02:bh=-0.02",
    3: "eq=contrast=1.05:saturation=1.05,colorbalance=rm=0.02:bm=-0.02:rh=0.02:bh=-0.02",
    4: "eq=contrast=1.06:saturation=1.10,colorbalance=rs=0.02:bs=-0.02:rm=0.05:bm=-0.05:rh=0.03:bh=-0.03",
    5: "eq=saturation=1.08",
    6: "eq=saturation=1.05",
    7: "eq=contrast=1.04:saturation=1.08",
}
# カットごとの切り取り。3 は下の端にメインスタンドの影が細い黒帯のように写るので、下を少し落とす
CROP = {3: "crop=iw*0.97:ih*0.97:(iw-ow)/2:0,"}
# 文字: 画像 → (出始めの拍, 消え終わりの拍)
TEXT = [("t1", 0.4, 5.0), ("t2", 5.6, 10.6), ("t3", 12.5, 17.7), ("title", 44.5, 60.0)]
BLENDER_PY = "/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13"


def run(cmd):
    if subprocess.run(cmd).returncode != 0:
        sys.exit("[short] 失敗: " + " ".join(cmd[:6]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--text-only", action="store_true", help="文字も音もない版は作り直さない(文字や音だけを直したとき)")
    a = ap.parse_args()
    b = os.path.join(ROOT, "build")
    fr = os.path.join(b, "short_preview" if a.preview else "short")
    step = 1
    inputs, fc = [], []
    for i, (sid, beats) in enumerate(SHOTS):
        n = beats * BEAT
        d = os.path.join(fr, "s%02d" % sid)
        got = sorted(f for f in os.listdir(d) if f.endswith(".jpg") and ".part" not in f) if os.path.isdir(d) else []
        if a.preview and got and len(got) < n:
            step = n // len(got)                                  # 間引いて描いた試し
        if len(got) * step < n:
            sys.exit("[short] カット %d のコマが足りません(%d / %d)" % (sid, len(got), n))
        inputs += ["-framerate", "%d/%d" % (FPS, step), "-pattern_type", "glob", "-i", os.path.join(d, "f*.jpg")]
        fc.append("[%d:v]%sscale=1080:1920:flags=lanczos,setsar=1,format=gbrp,%s,format=yuv444p,fps=%d,setpts=PTS-STARTPTS[p%d]" % (i, CROP.get(sid, ""), GRADE[sid], FPS, i))
    k = len(SHOTS)
    fc.append("".join("[p%d]" % i for i in range(k)) + "concat=n=%d:v=1:a=0,fade=t=out:st=%.3f:d=%.2f[base]" % (k, TOTAL - FADE, FADE))
    os.makedirs(os.path.join(b, "short_text"), exist_ok=True)
    run(["swift", os.path.join(ROOT, "tools", "short_text.swift"), os.path.join(b, "short_text")])
    wav = os.path.join(b, "short_music.wav")
    run([BLENDER_PY, os.path.join(ROOT, "scripts", "short_music.py"), wav])
    out = os.path.join(ROOT, "out")
    enc = ["-c:v", "libx264", "-profile:v", "high", "-crf", "23" if a.preview else "15", "-preset", "medium" if a.preview else "slow",
           "-pix_fmt", "yuv420p", "-r", str(FPS), "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart"]
    if not a.preview and not a.text_only:
        run(["ffmpeg", "-v", "error", "-y"] + inputs + ["-filter_complex", ";".join(fc), "-map", "[base]"] + enc + [os.path.join(out, "kumagaya_short_clean.mp4")])
        print("[short] 保存 out/kumagaya_short_clean.mp4")
    last = "base"
    for j, (name, s, e) in enumerate(TEXT):
        t0, t1 = s * BEAT / FPS, min(TOTAL - FADE, e * BEAT / FPS)
        inputs += ["-loop", "1", "-framerate", str(FPS), "-t", "%.3f" % TOTAL, "-i", os.path.join(b, "short_text", name + ".png")]
        fades = "fade=t=in:st=%.3f:d=0.45:alpha=1,fade=t=out:st=%.3f:d=%.2f:alpha=1" % (t0, t1 - 0.4 if e < 54 else t1, 0.4 if e < 54 else FADE)
        fc.append("[%d:v]format=rgba,%s[t%d]" % (k + j, fades, j))
        fc.append("[%s][t%d]overlay=x=0:y='26*pow(1-min(1\\,max(0\\,(t-%.3f)/0.7))\\,3)':eval=frame:shortest=0[v%d]" % (last, j, t0, j))
        last = "v%d" % j
    inputs += ["-i", wav]
    fc.append("[%d:a]loudnorm=I=-14:TP=-1.2:LRA=11,aresample=48000[a]" % (k + len(TEXT)))
    name = "kumagaya_short_preview.mp4" if a.preview else "kumagaya_short.mp4"
    run(["ffmpeg", "-v", "error", "-y"] + inputs + ["-filter_complex", ";".join(fc), "-map", "[%s]" % last, "-map", "[a]", "-t", "%.3f" % TOTAL] + enc +
        ["-c:a", "aac", "-b:a", "256k", os.path.join(out, name)])
    print("[short] 保存 out/%s(%.2f 秒)" % (name, TOTAL))


main()
