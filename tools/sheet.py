"""写真(左)と描いた絵(右)を縦に 3 組ずつ並べた一覧を out/sheet/s1.jpg … に作る。まとめて見比べる用。
  blender -b build/kumagaya.blend -P scripts/compare.py -- --width 900 --samples 12 --dir sheet
  python3 tools/sheet.py [01,05,...]
"""
import glob, os, re, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(R)
src = open("scripts/compare.py", encoding="utf-8").read()
only = sys.argv[1].split(",") if len(sys.argv) > 1 else []
items = [(m[0], m[1]) for m in re.findall(r'\("(\d\d_[^"]+)", "([^"]+)"', src) if not only or m[0][:2] in only]
for f in glob.glob("out/sheet/s[0-9]*.jpg"):
    os.remove(f)
W, N = 960, 3
for k in range(0, len(items), N):
    part = items[k:k + N]
    cmd, flt = ["ffmpeg", "-y", "-loglevel", "error"], ""
    for i, (name, ref) in enumerate(part):
        cmd += ["-i", "refs/commons/" + ref, "-i", "out/sheet/%s.jpg" % name]
        flt += "[%d]scale=%d:-2,setsar=1[a%d];[%d][a%d]scale2ref[b%d][c%d];[b%d]setsar=1[d%d];[c%d][d%d]hstack[r%d];" % (2*i, W, i, 2*i+1, i, i, i, i, i, i, i, i)
    flt += "".join("[r%d]" % i for i in range(len(part))) + ("vstack=inputs=%d" % len(part) if len(part) > 1 else "null")
    o = "out/sheet/s%d.jpg" % (k // N + 1)
    subprocess.run(cmd + ["-filter_complex", flt, "-q:v", "3", o], check=True)
    print(o, " ".join(p[0] for p in part))
