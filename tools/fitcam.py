"""写真のカメラ(位置・向き・傾き・焦点距離)を、規定の寸法で位置のわかる点から最小二乗で解く。
解いたカメラで、ほかの物の位置や高さを写真から測る。

Blender 付属の Python(numpy がある)で動かす:
  PY=/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13
  $PY tools/fitcam.py solve tools/cams/01.json          # 解いて、残差と Blender 用の値を出す
  $PY tools/fitcam.py height tools/cams/01.json X Y px py   # (X, Y) に立つ物の、画素 (px, py) の高さ
  $PY tools/fitcam.py ground tools/cams/01.json px py Z      # 画素 (px, py) が高さ Z の面に落ちる (X, Y)
  $PY tools/fitcam.py project tools/cams/01.json X Y Z       # 模型の点が写真のどこに写るか

cams/*.json の形:
  {"photo": "refs/commons/xxx.jpg", "W": 3648, "H": 2736,      # 画素は原寸の写真で読む
   "init": [X, Y, Z, yaw度, pitch度, 焦点距離mm],              # 初めの値(yaw は +X から反時計回り、pitch は下向きが正)
   "fix_roll": false, "free_pp": false, "fix_lens": false,                          # free_pp: 光軸の位置も解く(切り抜いた写真)
   "points": [[X, Y, Z, px, py, "名前"], ...]}                 # 規定で位置のわかる点だけ(ライン・ポストの根元・クロスバー)
解いた値は同じファイルの "solved" に書き戻す。座標は模型の座標(原点=芝の中心、+X=北寄り、+Y=西、+Z=上、m)。
焦点距離は横 36 mm の撮像面に直した値(Blender の sensor_fit=HORIZONTAL、sensor_width=36 と同じ)。
"""
import json
import math
import sys

import numpy as np


def basis(yaw, pitch, roll):
    f = np.array([math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), -math.sin(pitch)])
    r = np.array([f[1], -f[0], 0.0])
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    cr, sr = math.cos(roll), math.sin(roll)
    return f, r * cr + u * sr, u * cr - r * sr


def project(p, P, W, H):
    """p = [x, y, z, yaw, pitch, roll, lens_mm]。P は (n, 3)。戻りは (n, 2) の画素(左上原点、y は下向き)。"""
    C = np.array(p[:3])
    f, r, u = basis(p[3], p[4], p[5])
    fp = W * p[6] / 36.0
    cx, cy = (W / 2 + p[7], H / 2 + p[8]) if len(p) > 8 else (W / 2, H / 2)   # 切り抜いた写真は光軸が中央からずれる
    d = np.atleast_2d(P) - C
    z = d @ f
    return np.stack([cx + fp * (d @ r) / z, cy - fp * (d @ u) / z], axis=1)


def solve(cfg):
    W, H = cfg["W"], cfg["H"]
    pts = np.array([q[:3] for q in cfg["points"]], float)
    obs = np.array([q[3:5] for q in cfg["points"]], float)
    x, y, z, yaw, pitch, lens = cfg["init"]
    fix_roll = cfg.get("fix_roll", False)
    free_pp = cfg.get("free_pp", False)   # 光軸の位置(画素のずれ)も解く。切り抜かれた写真用
    fix_lens = cfg.get("fix_lens", False)   # 焦点距離を init の値に固定する(Exif でわかるとき)
    p0 = np.array([x, y, z, math.radians(yaw), math.radians(pitch), 0.0, lens] + ([0.0, 0.0] if free_pp else []), float)
    NP = len(p0)

    L = cfg.get("lines", [])   # [[Ax, Ay, Az, Bx, By, Bz, px, py, 名前], ...] 線 AB の上にある画素
    LA = np.array([q[0:3] for q in L], float).reshape(-1, 3)
    LB = np.array([q[3:6] for q in L], float).reshape(-1, 3)
    LO = np.array([q[6:8] for q in L], float).reshape(-1, 2)

    def res(p):
        e = (project(p, pts, W, H) - obs).ravel()
        if len(L):
            a, b = project(p, LA, W, H), project(p, LB, W, H)
            t = b - a
            n = np.stack([-t[:, 1], t[:, 0]], axis=1) / np.linalg.norm(t, axis=1)[:, None]
            e = np.concatenate([e, np.sum((LO - a) * n, axis=1)])
        return e

    best = None
    rng = np.random.default_rng(1)
    for trial in range(40):
        p = p0.copy()
        if trial:
            p[:3] += rng.normal(0, 8, 3)
            p[3:5] += rng.normal(0, 0.08, 2)
            if not fix_lens:
                p[6] *= math.exp(rng.normal(0, 0.25))
        lam = 1e-2
        for it in range(300):
            e = res(p)
            J = np.zeros((e.size, NP))
            for k in range(NP):
                if (fix_roll and k == 5) or (fix_lens and k == 6):
                    continue
                dp = np.zeros(NP)
                dp[k] = 1e-5 * max(1.0, abs(p[k]))
                J[:, k] = (res(p + dp) - e) / dp[k]
            A = J.T @ J
            g = J.T @ e
            step = -np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-9), g)
            pn = p + step
            if np.sum(res(pn) ** 2) < np.sum(e ** 2):
                p, lam = pn, lam * 0.3
                if np.linalg.norm(step) < 1e-9:
                    break
            else:
                lam *= 10
                if lam > 1e9:
                    break
        v = np.sum(res(p) ** 2)
        if np.isfinite(v) and (best is None or v < best[1]):
            best = (p, v)
    e = res(best[0])
    k = 2 * len(pts)
    return best[0], e[:k].reshape(-1, 2), e[k:]


def load(path):
    return json.load(open(path))


def cam_of(cfg):
    s = cfg["solved"]
    return [s["x"], s["y"], s["z"], math.radians(s["yaw"]), math.radians(s["pitch"]), math.radians(s["roll"]), s["lens"]] + \
        ([s["pp_dx"], s["pp_dy"]] if "pp_dx" in s else [])


def ray(cfg, px, py):
    p = cam_of(cfg)
    W = cfg["W"]
    H = cfg["H"]
    f, r, u = basis(p[3], p[4], p[5])
    fp = W * p[6] / 36.0
    cx, cy = (W / 2 + p[7], H / 2 + p[8]) if len(p) > 8 else (W / 2, H / 2)
    d = f + r * (px - cx) / fp - u * (py - cy) / fp
    return np.array(p[:3]), d / np.linalg.norm(d)


def main():
    cmd, path = sys.argv[1], sys.argv[2]
    cfg = load(path)
    if cmd == "solve":
        p, e, el = solve(cfg)
        rms = math.sqrt(float((np.sum(e ** 2) + np.sum(el ** 2)) / max(1, len(e) + len(el))))
        f, r, u = basis(p[3], p[4], p[5])
        tgt = np.array(p[:3]) + f * 100.0
        cfg["solved"] = {"x": round(p[0], 2), "y": round(p[1], 2), "z": round(p[2], 2), "yaw": round(math.degrees(p[3]), 3),
                         "pitch": round(math.degrees(p[4]), 3), "roll": round(math.degrees(p[5]), 3), "lens": round(p[6], 2),
                         "target": [round(t, 2) for t in tgt], "rms_px": round(rms, 2)}
        if len(p) > 8:
            cfg["solved"].update(pp_dx=round(p[7], 1), pp_dy=round(p[8], 1))
        json.dump(cfg, open(path, "w"), ensure_ascii=False, indent=1)
        print("rms %.2f px  cam (%.2f, %.2f, %.2f)  yaw %.2f  pitch %.2f  roll %.2f  lens %.2f mm" % (
            rms, p[0], p[1], p[2], math.degrees(p[3]), math.degrees(p[4]), math.degrees(p[5]), p[6]))
        print("見る先(100 m 先)", [round(float(t), 1) for t in tgt], ("光軸のずれ %.0f, %.0f px" % (p[7], p[8])) if len(p) > 8 else "")
        for q, ee in zip(cfg["points"], e):
            print("   %-18s  dx %6.1f  dy %6.1f" % (q[5] if len(q) > 5 else "", ee[0], ee[1]))
        for q, ee in zip(cfg.get("lines", []), el):
            print("   線 %-15s  ずれ %6.1f" % (q[8] if len(q) > 8 else "", ee))
    elif cmd == "project":
        P = np.array([[float(v) for v in sys.argv[3:6]]])
        print("画素", project(cam_of(cfg), P, cfg["W"], cfg["H"])[0].round(1))
    elif cmd == "height":
        X, Y, px, py = map(float, sys.argv[3:7])
        C, d = ray(cfg, px, py)
        # (X, Y) を通る縦の線と光線のいちばん近い点
        t = ((X - C[0]) * d[0] + (Y - C[1]) * d[1]) / (d[0] ** 2 + d[1] ** 2)
        Pp = C + d * t
        print("高さ %.2f m(光線は (X, Y) から水平に %.2f m)" % (Pp[2], math.hypot(Pp[0] - X, Pp[1] - Y)))
    elif cmd == "ground":
        px, py, Z = map(float, sys.argv[3:6])
        C, d = ray(cfg, px, py)
        t = (Z - C[2]) / d[2]
        P = C + d * t
        print("X %.2f  Y %.2f  (Z %.2f)" % (P[0], P[1], Z))
    elif cmd == "tri":   # tri cam1.json px py cam2.json px py: 2 枚の写真の光線のいちばん近い点
        c2 = load(sys.argv[5])
        C1, d1 = ray(cfg, float(sys.argv[3]), float(sys.argv[4]))
        C2, d2 = ray(c2, float(sys.argv[6]), float(sys.argv[7]))
        w = C1 - C2
        a, b, c, d, e = d1 @ d1, d1 @ d2, d2 @ d2, d1 @ w, d2 @ w
        den = a * c - b * b
        t1, t2 = (b * e - c * d) / den, (a * e - b * d) / den
        P1, P2 = C1 + d1 * t1, C2 + d2 * t2
        M = (P1 + P2) / 2
        print("X %.2f  Y %.2f  Z %.2f   (2 本の光線のすき間 %.2f m)" % (M[0], M[1], M[2], np.linalg.norm(P1 - P2)))
    elif cmd == "plane":   # 画素が平面 X = 値 または Y = 値 に当たる点
        px, py = map(float, sys.argv[3:5])
        axis, v = sys.argv[5], float(sys.argv[6])
        C, d = ray(cfg, px, py)
        k = 0 if axis == "X" else 1
        t = (v - C[k]) / d[k]
        P = C + d * t
        print("X %.2f  Y %.2f  Z %.2f" % tuple(P))


if __name__ == "__main__":
    main()
