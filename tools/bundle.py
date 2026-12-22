"""何枚もの写真のカメラと、写真に共通して写る建物の点の座標を、同時に最小二乗で解く(バンドル調整)。

  /Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 tools/bundle.py [--warm]
入力: tools/cams/bundle.json
  cams:   写真ごとの {file, W, H, init: [x, y, z, yaw, pitch, roll, lens]}(度、焦点距離は横 36 mm 換算)
  known:  座標のわかっている点(芝のライン・ポスト。競技規則)
  obs:    写真 → [[点の名前, 画素 x, 画素 y, 重み?], ...]
  soft:   ゆるい条件 [["same", "A", "B", 軸, 許す差 m], ["at", "A", 軸, 値, 許す差], ["diff", "A", "B", 軸, 値, 許す差], ...]
          席の背の札(TG…)は「列の位置(X, Z)と席の間隔」がわかっている点として、近くの席まで合うカメラを決めるのに使う
出力: 同じ JSON の solved(カメラと点)。1 枚ずつ解くと奥の点が数 m ずれた(2026-12-22)ので、これに替えた。
"""
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "tools", "cams", "bundle.json")


def basis(yaw, pitch, roll):
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    f = np.array([cy * cp, sy * cp, sp])
    r = np.array([sy, -cy, 0.0])
    u = np.cross(r, f)
    c, s = math.cos(roll), math.sin(roll)
    return c * r + s * u, -s * r + c * u, f


def project(c, P, W, H):
    """c = [x, y, z, yaw, pitch, roll, lens, k1](角度は rad)。P は (n, 3)。"""
    r, u, f = basis(c[3], c[4], c[5])
    v = P - c[:3]
    z = np.maximum(v @ f, 0.05)
    x, y = (v @ r) / z, (v @ u) / z
    k = 1 + c[7] * (x * x + y * y)
    g = c[6] / 36.0 * W
    return np.stack([W / 2 + g * x * k, H / 2 - g * y * k], 1)


def lm(fun, p, it=200):
    r = fun(p)
    lam, cost = 1e-2, r @ r
    for _ in range(it):
        J = np.empty((len(r), len(p)))
        for i in range(len(p)):
            h = 1e-5 * max(1.0, abs(p[i]))
            q = p.copy(); q[i] += h
            J[:, i] = (fun(q) - r) / h
        A, g = J.T @ J, J.T @ r
        ok = False
        for _ in range(12):
            d = np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-9), -g)
            r2 = fun(p + d)
            if r2 @ r2 < cost:
                p, r, ok = p + d, r2, True
                done = (cost - r2 @ r2) < 1e-9 * cost
                cost = r2 @ r2
                lam = max(lam / 5, 1e-9)
                break
            lam *= 4
        if not ok or done:
            break
    return p, r, J


def rob(r, s=4.0):
    """外れた読みの力を弱める(Cauchy 風。符号を保つ)。"""
    return np.sign(r) * s * np.sqrt(np.log1p((r / s) ** 2))


def main():
    D = json.load(open(PATH, encoding="utf-8"))
    K = {k: np.array(v, float) for k, v in D["known"].items()}
    cams = D["cams"]
    allnames = [n for n in cams if D["obs"].get(n)]            # 読みのない写真(K06・F1 など別に解いたもの)は前の答えを残す
    names = [n for n in allnames if not cams[n].get("second")]
    # 芝の写っていない写真("second")は、先にほかの写真で解いた建物の点からカメラを決めて加える
    pts = sorted({o[0] for n in names for o in D["obs"][n]} - set(K))
    # 1) 1 枚ずつ、わかっている点だけで
    C = {}

    def single(n, K):
        c = cams[n]
        i = c["init"]
        c0 = np.array([i[0], i[1], i[2], *[math.radians(a) for a in i[3:6]], i[6], 0.0])
        ob = [o for o in D["obs"][n] if o[0] in K]
        P = np.array([K[o[0]] for o in ob]); q = np.array([o[1:3] for o in ob], float)
        w = np.array([o[3] if len(o) > 3 else 1.0 for o in ob])[:, None]
        pr = np.array([20, 20, 4, .3, .3, .1, 2.0, 1e-3])
        fun = lambda p: np.concatenate([rob(((project(p, P, c["W"], c["H"]) - q) * w).ravel(), 30.0), (p - c0) / pr * 1.0])
        best = None
        rng = np.random.default_rng(1)
        for t in range(12):
            s = c0 + (0 if t == 0 else 1) * rng.normal(size=8) * np.array([6, 6, 2, .08, .05, .02, .6, 0])
            p, r, _ = lm(fun, s, 80)
            if best is None or r @ r < best[1]:
                best = (p, r @ r)
        C[n] = best[0]
        if len(ob) == 0:
            return
        e = np.linalg.norm(project(C[n], P, c["W"], c["H"]) - q, axis=1)
        print("%-4s 単独 rms %.1f 画素" % (n, math.sqrt((e ** 2).mean())), "位置 %.1f %.1f %.1f" % tuple(C[n][:3]))
    old = D.get("solved") if "--warm" in sys.argv else None           # 前の答えから始める(読みを少し足したとき。速く、飛ばない)
    if old:
        names = [n for n in allnames if n in old["cams"]]
        pts = sorted({o[0] for n in names for o in D["obs"][n]} - set(K))
        for n in names:
            v = old["cams"][n]
            C[n] = np.array(list(v["loc"]) + [math.radians(v[k]) for k in ("yaw", "pitch", "roll")] + [v["lens"], v["k1"]])
        p, r, J, sd, resid, ix, raw = joint(D, K, cams, names, pts, C)
        return report(D, K, cams, names, pts, p, sd, ix, raw)
    for n in names:
        single(n, K)
    p, r, J, sd, resid, ix, raw = joint(D, K, cams, names, pts, C)
    rest = [n for n in allnames if n not in names]
    if rest:
        K2 = dict(K); K2.update({k: p[ix[k]:ix[k] + 3] for k in pts})
        for j, n in enumerate(names):
            C[n] = p[j * 8:j * 8 + 8]
        for n in rest:
            single(n, K2)
        names = allnames
        pts = sorted({o[0] for n in names for o in D["obs"][n]} - set(K))
        p, r, J, sd, resid, ix, raw = joint(D, K, cams, names, pts, C)
    report(D, K, cams, names, pts, p, sd, ix, raw)


def joint(D, K, cams, names, pts, C):
    # 2) 共通の点を交会で初期化
    X0 = {}
    for k in pts:
        A, b, one = np.zeros((3, 3)), np.zeros(3), []
        for n in names:
            for o in D["obs"][n]:
                if o[0] == k:
                    c = C[n]; r, u, f = basis(*c[3:6]); g = c[6] / 36 * cams[n]["W"]
                    d = f + (o[1] - cams[n]["W"] / 2) / g * r + (cams[n]["H"] / 2 - o[2]) / g * u
                    d /= np.linalg.norm(d); M = np.eye(3) - np.outer(d, d)
                    A += M; b += M @ c[:3]; one.append(c[:3] + 4.0 * d)
        X0[k] = one[0] if len(one) == 1 else np.linalg.solve(A + 1e-4 * np.eye(3), b)     # 1 枚だけの点(席の札など)は 4 m 先から始める
    if "--warm" in sys.argv:
        for k, v in D.get("solved", {}).get("points", {}).items():
            if k in X0:
                X0[k] = np.array(v[:3], float)
    # 3) まとめて解く
    nc = len(names)
    p0 = np.concatenate([np.concatenate([C[n] for n in names]), np.concatenate([X0[k] for k in pts])])
    ix = {k: nc * 8 + 3 * i for i, k in enumerate(pts)}
    pr_l = np.array([cams[n]["init"][6] for n in names])

    def resid(p, full=False):
        out, raw = [], []
        for j, n in enumerate(names):
            ob = D["obs"][n]
            P = np.array([K[o[0]] if o[0] in K else p[ix[o[0]]:ix[o[0]] + 3] for o in ob])
            q = np.array([o[1:3] for o in ob], float)
            w = np.array([o[3] if len(o) > 3 else 1.0 for o in ob])[:, None]
            e = project(p[j * 8:j * 8 + 8], P, cams[n]["W"], cams[n]["H"]) - q
            raw.append(e); out.append(rob((e * w).ravel()))
            out.append([(p[j * 8 + 6] - pr_l[j]) / 1.0, p[j * 8 + 7] / 0.02])
        if "--warm" in sys.argv:                                     # 決まりきらない点が飛ばないよう、出発点へごく弱く引く(10 m で 1)
            out.append((p[nc * 8:] - p0[nc * 8:]) / 10.0)
        for s in D.get("soft", []):
            get = lambda k: p[ix[k]:ix[k] + 3] if k in ix else K[k]
            if s[0] == "same" and (s[1] in ix or s[1] in K) and (s[2] in ix or s[2] in K):
                out.append([(get(s[1])[s[3]] - get(s[2])[s[3]]) / s[4] * 2])
            if s[0] == "diff" and s[1] in ix and s[2] in ix:          # A の軸の座標 = B + 値(席の間隔など)
                out.append([(get(s[1])[s[3]] - get(s[2])[s[3]] - s[4]) / s[5] * 2])
            if s[0] == "at" and s[1] in ix:
                out.append([(get(s[1])[s[2]] - s[3]) / s[4] * 2])
        return (raw if full else np.concatenate([np.ravel(o) for o in out]))
    p, r, J = lm(resid, p0, 120)
    cov = np.linalg.pinv(J.T @ J) * max(1.0, (r @ r) / max(1, len(r) - len(p)))
    sd = np.sqrt(np.maximum(np.diag(cov), 0))
    return p, r, J, sd, resid, ix, resid(p, True)


def report(D, K, cams, names, pts, p, sd, ix, raw):
    sol = {"cams": {}, "points": {}}
    for j, n in enumerate(names):
        c = p[j * 8:j * 8 + 8]
        e = np.linalg.norm(raw[j], axis=1)
        _, _, f = basis(*c[3:6])
        sol["cams"][n] = dict(loc=[round(v, 3) for v in c[:3]], target=[round(a + 100 * b, 3) for a, b in zip(c[:3], f)],
                              yaw=round(math.degrees(c[3]), 3), pitch=round(math.degrees(c[4]), 3), roll=round(math.degrees(c[5]), 3),
                              lens=round(c[6], 3), k1=round(c[7], 5), rms_px=round(float(math.sqrt((e ** 2).mean())), 2))
        print("%-4s rms %5.1f  位置 (%.2f, %.2f, %.2f) ±(%.2f %.2f %.2f) yaw %.2f pitch %.2f roll %.2f lens %.2f k1 %.4f" % (
            n, math.sqrt((e ** 2).mean()), *c[:3], *sd[j * 8:j * 8 + 3], math.degrees(c[3]), math.degrees(c[4]), math.degrees(c[5]), c[6], c[7]))
        bad = [(D["obs"][n][i][0], round(float(raw[j][i][0]), 1), round(float(raw[j][i][1]), 1)) for i in range(len(e)) if e[i] > 6]
        if bad:
            print("      外れ:", bad)
    for n, v in D.get("solved", {}).get("cams", {}).items():
        sol["cams"].setdefault(n, v)
    for k in pts:
        i = ix[k]
        cnt = sum(1 for n in names for o in D["obs"][n] if o[0] == k)
        sol["points"][k] = [round(float(v), 3) for v in p[i:i + 3]] + [round(float(v), 3) for v in sd[i:i + 3]] + [cnt]
        print("  %-8s (%7.2f, %7.2f, %6.2f) ±(%.2f %.2f %.2f) %d 枚" % (k, *p[i:i + 3], *sd[i:i + 3], cnt))
    D["solved"] = sol
    json.dump(D, open(PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
