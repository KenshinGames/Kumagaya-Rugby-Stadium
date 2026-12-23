"""写真(左)と絵(右)の同じ所を何か所も 1 枚に拡大して並べる → out/sheet/z.jpg
  python3 tools/zoom_sheet.py 15:.38,.40,.14,.10 08:.1,.5,.4,.2 …     番号:x,y,w,h(割合)
"""
import os, re, subprocess, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
src = open("scripts/compare.py", encoding="utf-8").read()
ref = {n[:2]: (n, r) for n, r in re.findall(r'\("(\d\d_[^"]+)", "([^"]+)"', src)}
cmd, flt, W, H = ["ffmpeg", "-y", "-loglevel", "error"], "", 620, 400
for i, t in enumerate(sys.argv[1:]):
    k, b = t.split(":"); x, y, w, h = b.split(",")
    cmd += ["-i", "refs/commons/" + ref[k][1], "-i", "out/sheet/%s.jpg" % ref[k][0]]
    for j in (0, 1):
        flt += "[%d]crop=iw*%s:ih*%s:iw*%s:ih*%s,scale=%d:%d:force_original_aspect_ratio=decrease,pad=%d:%d,setsar=1[v%d];" % (2*i+j, w, h, x, y, W, H, W, H, 2*i+j)
n = 2 * len(sys.argv[1:])
if n % 4:
    cmd += ["-f", "lavfi", "-i", "color=black:s=%dx%d:d=1" % (2*W, H)]
    flt += "[%d]setsar=1[pad];" % n
rows = [("[v%d][v%d][v%d][v%d]hstack=4[r%d];" % (q, q+1, q+2, q+3, q//4)) if q + 3 < n else ("[v%d][v%d][pad]hstack=3[r%d];" % (q, q+1, q//4)) for q in range(0, n, 4)]
flt += "".join(rows) + "".join("[r%d]" % q for q in range(len(rows))) + ("vstack=%d" % len(rows) if len(rows) > 1 else "null")
subprocess.run(cmd + ["-filter_complex", flt, "-frames:v", "1", "-q:v", "3", "out/sheet/z.jpg"], check=True)
