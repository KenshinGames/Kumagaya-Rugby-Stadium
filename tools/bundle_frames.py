"""写真のカメラ・建物の点と、バックスタンドの「置き方」(南北のずれと伸び)を一緒に解く。tools/bundle.py の続き。

  P=/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13
  $P tools/bundle_frames.py free          # ずれと伸びも解く(結果を見るだけ)
  $P tools/bundle_frames.py given write   # dimensions.json の west.frame を決まりとしてカメラを解き、bundle.json に書く
  SKIP=K07,SE1 $P tools/bundle_frames.py free     # 写真を外して、答えが変わらないかを見る
席の位置(soft の "at" の S:…)は、西では X 0 に対称に書いた座標。
2026-12-23: 手前の席まで入れてカメラ K07 を解くと、遠くの点と 19 画素食い違った。原因はスタンドを芝の中心に対称と仮定したこと。
"""
import json
import math
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bundle import PATH, ROOT, basis, project, rob  # noqa: E402

FR = ("west", "north", "east")
PLATE = re.compile(r"^(WL|WU|WGb|WGbf|WGf|WGff)_")


def frame(n):
    return next((f for f in FR if n.startswith("S:" + f)), None)


def main():
    given, write = sys.argv[1] == "given", "write" in sys.argv
    G = json.load(open(os.path.join(ROOT, "config", "dimensions.json"), encoding="utf-8"))["stands"]["west"]["frame"]
    D = json.load(open(PATH, encoding="utf-8"))
    sol = D["solved"]
    skip = os.environ.get("SKIP", "").split(",") + ["K03", "K02", "B03"]              # 西の写らない外の写真は別に解く
    names = [n for n in D["cams"] if D["obs"].get(n) and n not in skip]
    K = {k: np.array(v, float) for k, v in D["known"].items()}
    used = {o[0] for n in names for o in D["obs"][n]}
    W0 = {}
    for s in D["soft"]:
        if s[0] == "at" and s[1].startswith("S:") and s[1] in used:
            W0.setdefault(s[1], [0, 0, 0])[s[2]] = s[3]
    W0 = {k: np.array(v, float) for k, v in W0.items()}
    pts = sorted(used - set(K) - set(W0))
    nc = len(names) * 8
    ip = {k: nc + 3 * i for i, k in enumerate(pts)}
    io = nc + 3 * len(pts)
    C0 = [list(sol["cams"][n]["loc"]) + [math.radians(sol["cams"][n][k]) for k in ("yaw", "pitch", "roll")] + [sol["cams"][n]["lens"], sol["cams"][n]["k1"]] for n in names]
    p0 = np.concatenate([np.ravel(C0), np.ravel([sol["points"][k][:3] for k in pts]), np.zeros(15)])
    if given:
        p0[io], p0[io + 4] = G[0], G[1] - 1

    def T(p, f, v):
        """スタンド f の座標 v → 世界座標。[dx, dy, dz, 回転, 伸び(西の X だけ)]"""
        t = p[io + 5 * FR.index(f):][:5]
        x = np.atleast_2d(v) * np.array([1 + t[4], 1, 1])
        c, s = math.cos(t[3]), math.sin(t[3])
        return np.stack([c * x[:, 0] - s * x[:, 1], s * x[:, 0] + c * x[:, 1], x[:, 2]], 1) + t[:3]

    O = []
    for n in names:
        ob = D["obs"][n]
        ks = [o[0] for o in ob]
        g = {f: np.array([i for i, k in enumerate(ks) if frame(k) == f]) for f in FR if any(frame(k) == f for k in ks)}
        O.append((np.array([o[1:3] for o in ob], float), np.array([o[3] if len(o) > 3 else 1.0 for o in ob])[:, None],
                  {f: (ii, np.array([W0[ks[i]] for i in ii])) for f, ii in g.items()},
                  [(i, K[k]) for i, k in enumerate(ks) if k in K], [(i, ip[k]) for i, k in enumerate(ks) if k in ip], ks))
    lens0 = [D["cams"][n]["init"][6] for n in names]
    soft = [s for s in D["soft"] if not (s[0] == "at" and s[1].startswith("S:"))]

    def cam(p, j, full=False):
        q, w, M, kn, un, _ = O[j]
        X = np.empty((len(q), 3))
        for f, (ii, v) in M.items():
            X[ii] = T(p, f, v)
        for i, v in kn:
            X[i] = v
        for i, a in un:
            X[i] = p[a:a + 3]
        c = D["cams"][names[j]]
        e = project(p[j * 8:j * 8 + 8], X, c["W"], c["H"]) - q
        return e if full else np.concatenate([rob((e * w).ravel()), [p[j * 8 + 6] - lens0[j], p[j * 8 + 7] / 0.02]])

    def softr(p):
        out, tw = [], p[io:io + 5]
        g = lambda k: p[ip[k]:ip[k] + 3] if k in ip else K.get(k)
        for s in soft:
            a = g(s[1])
            if a is None:
                continue
            if s[0] == "at":
                v = tw[0] + (1 + tw[4]) * s[3] - tw[3] * a[1] if PLATE.match(s[1]) else s[3]
                out.append((a[s[2]] - v) / s[4] * 2)
                continue
            b = g(s[2])
            if b is None:
                continue
            v, sg = (0, s[4]) if s[0] == "same" else (s[4], s[5])
            d = a - b
            if s[0] == "diff" and PLATE.match(s[1]):
                c, z = math.cos(tw[3]), math.sin(tw[3])
                d = np.array([(c * d[0] + z * d[1]) / (1 + tw[4]), -z * d[0] + c * d[1], d[2]])
            out.append((d[s[3]] - v) / sg * 2)
        out += list((p[nc:io] - p0[nc:io]) / 10.0)
        lim = np.array([1.0, 1.0, 1.0, 0.02, 0.02] + [1.0, 1.0, 1.0, 0.02, 1e-6] * 2)
        if given:
            lim[:5] = 1e-5
        return np.concatenate([out, (p[io:] - (p0[io:] if given else 0)) / lim])

    off = np.cumsum([0] + [len(cam(p0, j)) for j in range(len(names))])
    dep = [set() for _ in p0]
    for j in range(len(names)):
        for a in range(8):
            dep[j * 8 + a].add(j)
        for _, a in O[j][4]:
            for b in range(3):
                dep[a + b].add(j)
        for f in O[j][2]:
            for b in range(5):
                dep[io + 5 * FR.index(f) + b].add(j)
    resid = lambda p: np.concatenate([cam(p, j) for j in range(len(names))] + [softr(p)])

    def jac(p, r):
        J = np.zeros((len(r), len(p)))
        for i in range(len(p)):
            h = 1e-6 if i >= io or (i < nc and i % 8 in (3, 4, 5, 7)) else 1e-4
            q = p.copy(); q[i] += h
            for j in dep[i]:
                J[off[j]:off[j + 1], i] = (cam(q, j) - r[off[j]:off[j + 1]]) / h
            if i >= nc:
                J[off[-1]:, i] = (softr(q) - r[off[-1]:]) / h
        return J
    p, r = p0.copy(), resid(p0)
    c, lam = r @ r, 1e-3
    for _ in range(60):
        J = jac(p, r); A = J.T @ J; g = J.T @ r; dn = 0
        for _ in range(8):
            q = p + np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-9), -g)
            r2 = resid(q)
            if r2 @ r2 < c:
                dn, p, r, c, lam = (c - r2 @ r2) / c, q, r2, r2 @ r2, max(lam / 6, 1e-9)
                break
            lam *= 5
        if dn < 1e-5:
            break
    J = jac(p, r)
    sd = np.sqrt(np.diag(np.linalg.pinv(J.T @ J) * max(1, c / (len(r) - len(p)))))
    print("費用 %.0f" % c)
    for i, f in enumerate(FR):
        t, s = p[io + 5 * i:][:5], sd[io + 5 * i:][:5]
        print("%-6s dx %.3f±%.3f dy %.3f±%.3f dz %.3f±%.3f 回転 %.3f±%.3f 度 伸び %.4f±%.4f" % (f, t[0], s[0], t[1], s[1], t[2], s[2], math.degrees(t[3]), math.degrees(s[3]), t[4], s[4]))
    for j, n in enumerate(names):
        e = np.linalg.norm(cam(p, j, True), axis=1)
        grp = {}
        for k, x in zip(O[j][5], e):
            grp.setdefault(k.split(":")[1] if ":" in k else "芝" if k in K else "点", []).append(x)
        q = p[j * 8:j * 8 + 8]
        print("%-4s (%.2f, %.2f, %.2f) lens %.2f k1 %.4f" % (n, *q[:3], q[6], q[7]), {k: round(float(np.sqrt(np.mean(np.square(v)))), 1) for k, v in grp.items()})
        f = basis(*q[3:6])[2]
        sol["cams"][n] = dict(loc=[round(float(v), 3) for v in q[:3]], target=[round(float(a + 100 * b), 3) for a, b in zip(q[:3], f)],
                              yaw=round(math.degrees(q[3]), 3), pitch=round(math.degrees(q[4]), 3), roll=round(math.degrees(q[5]), 3),
                              lens=round(float(q[6]), 3), k1=round(float(q[7]), 5), rms_px=round(float(np.sqrt((e ** 2).mean())), 2))
    for k in pts:
        sol["points"][k] = [round(float(v), 3) for v in p[ip[k]:ip[k] + 3]] + [round(float(v), 3) for v in sd[ip[k]:ip[k] + 3]] + [sum(o[0] == k for n in names for o in D["obs"][n])]
    for f, P in ((f, [k for k in W0 if frame(k) == f]) for f in FR):
        for k in P:
            sol["points"][k] = [round(float(v), 3) for v in T(p, f, W0[k])[0]] + [0, 0, 0, 1]
    if write:
        json.dump(D, open(PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("書いた", PATH)


if __name__ == "__main__":
    main()
