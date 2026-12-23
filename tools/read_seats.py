"""写真から席の色を 1 席ずつ読む。

build/seatlist.json(1 席ずつの世界座標)と、解いたカメラ(tools/cams/bundle.json)で、背の殻と座面の見える所の画素の平均を取る。
  P=/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13
  $P tools/read_seats.py sample west SE1 WS K25 …   # build/seatread_<スタンド>_<写真>.npz と、席を格子に並べた絵 out/seats/<…>.png
  $P tools/read_seats.py solve                      # 全部の読みをまとめて config/seat_colors.json に書く
"""
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from bundle import project  # noqa: E402
from px3d import Cam  # noqa: E402

OUT = os.path.join(ROOT, "out", "seats")
MINPX = 3.0
LIN = ((np.arange(256) / 255 + 0.055) / 1.055) ** 2.4
LIN[:11] = np.arange(11) / 255 / 12.92


def image(path, W, H):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(ROOT, path), "-vf", "scale=%d:%d" % (W, H), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(H, W, 3)


def seats(name):
    return np.array(json.load(open(os.path.join(ROOT, "build", "seatlist.json")))[name])


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x < 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055) * 255


PTS = [(x, dz, y) for x in np.linspace(-0.15, 0.15, 7) for dz, y in ((0.045, 0.0), (0.02, 0.01), (-0.01, 0.015), (-0.09, 0.2), (-0.12, 0.2), (-0.15, 0.2))]


SUB = [i for i, (x, dz, y) in enumerate(PTS) if abs(abs(x) - 0.05) < 1e-6 or abs(abs(x) - 0.15) < 1e-6]        # 位置合わせに使う点


def points(name, key):
    """席ごとに、背の殻と座面の見える所の点の画素(席 × 点 × 2)、前から見えているか、1 席の幅の画素。"""
    c = Cam(key)
    L = seats(name)
    p = L[:, 5:8]                                                     # 背の札
    w = np.stack([L[:, 8], L[:, 9], 0 * L[:, 8]], 1)
    n = np.stack([w[:, 1], -w[:, 0], 0 * w[:, 0]], 1)                 # スタンドの前(ピッチ側)
    n = np.where((np.einsum("ij,ij->i", n[:, :2], -p[:, :2]) < 0)[:, None], -n, n)
    pts = np.stack([p + x * w + y * n + np.array([0, 0, dz]) for x, dz, y in PTS], 1)
    q = project(c.c, pts.reshape(-1, 3), c.W, c.H).reshape(len(L), -1, 2)
    dep = (pts - c.loc) @ c.f
    face = np.einsum("ij,ij->i", c.loc - p, n)
    ok = (dep.min(1) > 1) & (face > 0) & (q[..., 0].min(1) > 12) & (q[..., 0].max(1) < c.W - 13) & (q[..., 1].min(1) > 12) & (q[..., 1].max(1) < c.H - 13)
    a = project(c.c, p - 0.225 * w, c.W, c.H) - project(c.c, p + 0.225 * w, c.W, c.H)
    return c, L, q, ok, np.where(ok, np.hypot(a[:, 0], a[:, 1]), 0)


def _take(im, q):
    """画素の間をなめらかに読む(線形の色)。"""
    x, y = q[..., 0] - 0.5, q[..., 1] - 0.5
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    g = lambda i, j: LIN[im[j, i]]
    return (g(x0, y0) * (1 - fx) + g(x0 + 1, y0) * fx) * (1 - fy) + (g(x0, y0 + 1) * (1 - fx) + g(x0 + 1, y0 + 1) * fx) * fy


def align(im, L, q, ok, px, ref=None):
    """写真の上での席の位置のずれを、横 8 × 縦 3 の窓ごとに探し、なめらかな式(u, 段)に直す。
    よい位置では、1 席の中の点の色がそろう。ref(席ごとの色の対数)があれば、それとの一致も見る(1 席ずれの取り違えを防ぐ)。"""
    w = L[:, 8:10].mean(0)
    u = L[:, 5] * w[0] + L[:, 6] * w[1]
    h = L[:, 7]
    nu, nh = (u - u.mean()) / (np.ptp(u) / 2), (h - h.mean()) / (np.ptp(h) / 2)
    B = np.stack([np.ones_like(u), nu, nh, nu * nu, nu * nh], 1)
    off = np.zeros((len(L), 2))
    at = {tuple(k): i for i, k in enumerate(L[:, :4].astype(int).tolist())}
    inner = np.array([at.get((a, b, c, 1 if d == 0 else d - 1), -1) if d in (0, n - 1) and n > 3 else -1 for a, b, c, d, n in L[:, :5].astype(int).tolist()])
    rk = {k: i for i, k in enumerate(sorted({(a, b) for a, b in L[:, :2]}))}                                            # 縦も同じ: 一番上の段と、横の通路のすぐ前の段は、1 つ前の段と同じくらいの色
    rr = np.array([rk[(a, b)] for a, b in L[:, :2]])
    byrow = {}
    for i, (a, b) in enumerate(zip(rr, u)):
        byrow.setdefault(a, []).append(i)
    lower = -np.ones(len(L), int)
    for a in {rr.max(), rr[L[:, 0] == L[:, 0].min()].max()}:
        p0 = np.array(byrow.get(a - 1, []))
        for i in byrow[a]:
            if len(p0):
                k = p0[np.argmin(np.abs(u[p0] - u[i]))]
                lower[i] = k if abs(u[k] - u[i]) < 0.3 else -1
    for R, st in ((0.75 if ref is not None else 0.42, 1.0), (1.5 / 8, 0.5), (1.0 / 8, 0.25)):
        rows, tgt, wt = [], [], []
        eu = np.quantile(u[ok], np.linspace(0, 1, 9)); eh = np.quantile(h[ok], np.linspace(0, 1, 4))
        for i in range(8):
            for j in range(3):
                s = np.where(ok & (u >= eu[i]) & (u <= eu[i + 1]) & (h >= eh[j]) & (h <= eh[j + 1]))[0]
                if len(s) < 25:
                    continue
                m = np.median(px[s])
                r = max(R * m, 2 * st)
                g = np.arange(-r, r + 1e-6, st)
                kr = np.isfinite(ref[s]).sum() if ref is not None else 0
                kr = kr > 24 and np.std(ref[s][np.isfinite(ref[s])]) > 0.05
                if not kr and R > 0.45:
                    r = max(0.3 * m, 2 * st); g = np.arange(-r, r + 1e-6, st)
                if len(s) > 220:
                    s = s[:: len(s) // 220 + 1]
                e0 = np.array([i0 for i0 in np.where(ok & (u >= eu[i]) & (u <= eu[i + 1]) & (h >= eh[j]) & (h <= eh[j + 1]))[0] if inner[i0] >= 0 and ok[inner[i0]]], int)
                fl = [e0[L[e0, 3] == 0], e0[L[e0, 3] > 0]]
                fl = [(a, inner[a]) for a in fl if len(a) >= 6]
                a = np.where(ok & (lower >= 0) & (u >= eu[i]) & (u <= eu[i + 1]) & (h >= eh[j]) & (h <= eh[j + 1]))[0]
                a = a[ok[lower[a]]]
                fl += [(b, lower[b]) for b in (a[rr[a] == rr.max()], a[rr[a] < rr.max()]) if len(b) >= 6]
                best = []
                for dy in g:
                    for dx in g:
                        v = np.log(_take(im, q[s][:, SUB] + off[s][:, None] + (dx, dy)) + 0.004)
                        c = np.median(np.abs(v - v.mean(1, keepdims=True)).mean((1, 2)))
                        if kr:
                            y, x = v.mean(1)[:, 1], ref[s]
                            k = np.isfinite(x)
                            c = 0.3 * c - np.corrcoef(x[k], y[k])[0, 1]
                        for a in fl:
                            v = [np.log(_take(im, q[b][:, SUB] + off[b][:, None] + (dx, dy)) + 0.004).mean(1)[:, 0] for b in a]
                            c += 0.35 * np.median(np.abs(v[0] - v[1]))
                        best.append((c, dx, dy))
                C = np.array([b[0] for b in best]).reshape(len(g), len(g))
                c, dx, dy = min(best)
                rows.append(B[s].mean(0)); tgt.append(off[s].mean(0) + (dx, dy)); wt.append((np.median(C) - c) * (1.0 if kr or ref is None else 0.1))
        if len(rows) < 2:                                             # 手がかりが足りない: カメラの解のまま
            return off, 9.9
        A, T, wt = np.array(rows), np.array(tgt), np.array(wt) / max(wt)
        for _ in range(6):                                            # 外れの窓を弱める
            k = np.linalg.solve((A * wt[:, None]).T @ A + np.diag([1e-6, 0.05, 0.05, 0.4, 0.4]), (A * wt[:, None]).T @ T)
            e = np.hypot(*(T - A @ k).T)
            wt = wt / (1 + (e / max(np.median(e), 0.2)) ** 2)
        off = B @ k
    return off, np.median(e)


START = {("west_c1", "K25"): (1.5, 3.5), ("west_c1_2", "K25"): (1.5, 3.5)}   # 探し始めの位置(画素)。北の角は、ここから始めないと 1 段下と取り違える(白い席の並びで確かめた)


def sample(name, key, ref=None):
    """1 席ごとの線形の色(中央値)と、1 席の幅の画素。写っていない席は nan。"""
    c, L, q, ok, px = points(name, key)
    col = np.full((len(L), 3), np.nan)
    if ok.sum() < 60:
        return L, col, px, None
    ok &= px >= MINPX
    im = image(c.file, c.W, c.H)
    q = q + np.array(START.get((name, key), (0.0, 0.0)))
    off, e = align(im, L, np.where(ok[:, None, None], q, 100), ok, px, ref)
    col[ok] = np.median(_take(im, q[ok] + off[ok][:, None]), 1)
    print("  %-8s %-4s ずれ %s〜%s 画素(窓のばらつき %.2f)、1 席 %.1f 画素" % (name, key, off[ok].min(0).round(1), off[ok].max(0).round(1), e, np.median(px[ok])))
    return L, col, px, off


def grid(L, col, path, s=8, gain=None):
    """席を(段、横の位置)の格子に並べた絵。上が後ろの段。"""
    w = L[:, 8:10].mean(0)
    u = L[:, 5] * w[0] + L[:, 6] * w[1]
    rows = {k: i for i, k in enumerate(sorted({(a, b) for a, b in L[:, :2]}))}
    r = np.array([rows[(a, b)] for a, b in L[:, :2]])
    x = np.round((u - u.min()) / 0.45).astype(int)
    G = np.zeros((len(rows), x.max() + 1, 3))
    g = gain or 0.75 / np.nanpercentile(col[:, 1], 99)
    G[len(rows) - 1 - r, x] = np.nan_to_num(srgb(col * g)) / 255
    G = np.repeat(np.repeat((G * 255).astype(np.uint8), s, 0), s, 1)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (G.shape[1], G.shape[0]), "-i", "-", path], input=G.tobytes(), check=True)


# 4 色の反射の比(写真 SS1・SS2・SE2 の近くの席)。線形の対数で使う
CLS = "nbsw"
REF = np.log(np.array([LIN[list(c)] for c in ((64, 82, 130), (80, 107, 155), (103, 148, 189), (205, 205, 203))]))
USE = {
    "west": ("K25", "WS", "K08", "SE1", "SE2", "SSs"), "north": ("SS1", "K04", "SS2", "SE2", "SE1", "K08"), "east": ("K01", "K07", "K04", "SS2", "EE"),
    "west_c0": ("K08", "WS", "SSs", "SE2", "SE1"), "west_c0_2": ("K08", "SSs", "SE1", "SE2"), "west_c1": ("K25", "SE1", "SE2", "SS1"), "west_c1_2": ("K25", "SE1", "SE2", "SS1"),
    "north_c1": ("SS1", "K04", "SS2", "K08", "K07"), "south_c0": ("K07", "K01"), "south": ("K07", "SSs"),
}


def neighbours(L):
    """左・右・前の段・後ろの段の席の番号(なければ -1)。"""
    w = L[:, 8:10].mean(0)
    u = L[:, 5] * w[0] + L[:, 6] * w[1]
    rows = {k: i for i, k in enumerate(sorted({(a, b) for a, b in L[:, :2]}))}
    r = np.array([rows[(a, b)] for a, b in L[:, :2]])
    N = -np.ones((len(L), 4), int)
    by = [np.where(r == k)[0] for k in range(len(rows))]
    for i in range(len(L)):
        for j, (rr, uu) in enumerate(((r[i], u[i] - 0.45), (r[i], u[i] + 0.45), (r[i] - 1, u[i]), (r[i] + 1, u[i]))):
            if 0 <= rr < len(rows) and len(by[rr]):
                q = by[rr][np.argmin(np.abs(u[by[rr]] - uu))]
                if q != i and abs(u[q] - uu) < 0.26:
                    N[i, j] = q
    return u, r, len(rows), N


def letters(name):
    """文字の席(1=白、0=中の地と上下の空き)。文字の外は nan。"""
    a = seats(name)[:, 10]
    return np.where(a == 1, 1.0, np.where(a < 0, np.nan, 0.0)) if (a >= 0).any() else None


def _one(a):
    name, k, ref = a
    _, col, px, _ = sample(name, k, ref)
    np.savez(os.path.join(ROOT, "build", "seatread_%s_%s.npz" % (name, k)), col=col, px=px)


def read(name, ref=None, keys=None):
    """全部の写真を読む。1 枚目(または文字)で位置を決めてから、それを手がかりに残りを読む。"""
    from multiprocessing import get_context
    K = list(keys or USE[name])
    if ref is None:
        _one((name, K[0], letters(name)))
        c = np.load(os.path.join(ROOT, "build", "seatread_%s_%s.npz" % (name, K[0])))["col"]
        ref = np.log(c[:, 1] + 0.004)
        K = K[1:]
    with get_context("fork").Pool(4) as p:
        p.map(_one, [(name, k, ref) for k in K], 1)


def load(name, keys=None):
    out = []
    for k in keys or USE[name]:
        z = np.load(os.path.join(ROOT, "build", "seatread_%s_%s.npz" % (name, k)))
        col = np.where((z["px"] >= MINPX)[:, None], z["col"], np.nan)
        if np.isfinite(col[:, 0]).sum() > 60:
            out.append((k, col, float(np.nanmedian(z["px"][z["px"] >= MINPX]))))
    return out


def solve(name, known=None, verbose=True, keys=None):
    """席ごとの色の番号(0〜3、読めなければ -1)と残り。4 色の写り方・横の明るさのむら・にじみ(隣の席の混ざり)を写真ごとに解きながら、席の色を決める。"""
    L = seats(name)
    u, r, nr, N = neighbours(L)
    D = load(name, keys)
    has = N >= 0
    f = r / max(nr - 1, 1)
    uu = (u - u.mean()) / (np.ptp(u) / 2)
    top = {}
    for a, b in zip(np.round(u / 0.45).astype(int), r):
        top[a] = max(top.get(a, 0), b)
    shade = np.array([top[a] < nr - 4 for a in np.round(u / 0.45).astype(int)], float) if name == "west" else 0 * u     # 上の段が欠けている所 = 記者席の箱と屋根の下
    B = np.stack([uu, uu * uu, uu ** 3, f - 0.5, shade * np.clip(f * 2 - 0.6, 0, 1)], 1)
    lam = np.diag([3.0, 6, 10, 400, 3])
    S = []                                                            # 写真ごと: 色 y、4 色の写り T、むら G、にじみ w、ばらつき s
    for k, col, px in D:
        y = np.log(np.clip(col, 0, 1) + 0.004)
        g = np.isfinite(y[:, 0])
        a, b = y[g & (f < 0.15)], y[g & (f > 0.6)]
        lo = np.median(a, 0) if len(a) > 12 else np.percentile(y[g], 4, axis=0)
        hi = np.percentile(b, 90, axis=0) if len(b) > 12 else np.percentile(y[g], 97, axis=0)
        n0 = 0.7 * REF[0] + 0.3 * REF[1]
        T = lo + (REF - n0) / (REF[3] - n0) * (hi - lo)
        S.append(dict(k=k, y=y, T=T, G=np.zeros((5, 3)), w=np.array([0.8, 0.05, 0.05, 0.05, 0.05]), s=np.full(3, 0.25), px=px))
    z = np.zeros(len(L), int)
    order = (np.round(u / 0.45).astype(int) + 2 * r) % 5

    def cost_of(z2):
        c = np.zeros(len(L))
        for q in S:
            e = (q["y"] - B @ q["G"] - np.log(_mix(np.exp(q["T"])[z2], q["w"], N, has))) / q["s"]
            c += np.minimum(np.nan_to_num((e * e).mean(1), nan=0) / 2, 4.0) * min(1.6, q["px"] / 7)
        return c

    for t in range(16):
        for sweep in range(2):
            for o in range(5):
                s = np.where(order == o)[0]
                C = np.zeros((len(s), 4))
                for c in range(4):
                    z2 = z.copy(); z2[s] = c
                    d = cost_of(z2)
                    C[:, c] = d[s] + sum(np.where(has[s, j], d[N[s, j]], 0) for j in range(4))
                if known is not None:
                    q = np.where(known[s] >= 0)[0]
                    C[q, known[s][q]] -= 99
                z[s] = C.argmin(1)
        for q in S:
            W = np.zeros((len(L), 4))                                 # 4 色の混ざりの割合
            W[np.arange(len(L)), z] += q["w"][0]
            for j in range(4):
                W[np.arange(len(L)), np.where(has[:, j], z[N[:, j]], z)] += q["w"][j + 1]
            m = np.log(W @ np.exp(q["T"]))
            e = q["y"] - m - B @ q["G"]
            ok = np.nan_to_num(np.abs(e / q["s"]).max(1), nan=9) < 2.5
            q["G"] = np.linalg.solve(B[ok].T @ B[ok] + lam, B[ok].T @ (q["y"] - m)[ok])
            lin = np.exp(q["y"] - B @ q["G"])
            for ch in range(3):
                wt = 1 / np.exp(m[ok, ch])                            # 割合の誤差をそろえる
                A = W[ok] * wt[:, None]; g = np.exp(q["T"][:, ch])
                R = np.diag(15 / g ** 2) * np.mean(g ** 2 * 0 + 1)
                q["T"][:, ch] = np.log(np.clip(np.linalg.solve(A.T @ A + R, A.T @ (lin[ok, ch] * wt) + R @ g), 1e-4, None))
            if t >= 3:
                C = np.exp(q["T"])[z]; c0 = np.exp(m)
                cols = np.stack([(c / c0)[ok].ravel() for c in [C] + [np.where(has[:, [j]], C[N[:, j]], C) for j in range(4)]], 1)
                w = np.linalg.lstsq(np.concatenate([cols, np.eye(5) * 4]), np.concatenate([(lin / c0)[ok].ravel(), np.array([0.8, 0.05, 0.05, 0.05, 0.05]) * 4]), rcond=None)[0]
                w = np.clip(w, 0, None); w[0] = max(w[0], 0.45); q["w"] = w / w.sum()
            e = q["y"] - B @ q["G"] - np.log(_mix(np.exp(q["T"])[z], q["w"], N, has))
            q["s"] = np.clip(1.48 * np.nanmedian(np.abs(e), 0), 0.06, 0.4)
    E, pred = [], []
    for q in S:
        m = B @ q["G"] + np.log(_mix(np.exp(q["T"])[z], q["w"], N, has))
        e = (q["y"] - m) / q["s"]
        E.append(np.nan_to_num(np.sqrt((e * e).mean(1)), nan=99)); pred.append(np.exp(m))
        if verbose:
            print("  %-8s %-4s 4 色 %s  にじみ %s  ばらつき %s" % (name, q["k"], " ".join("/".join("%d" % v for v in srgb(np.exp(c))) for c in q["T"]), np.round(q["w"], 2), np.round(q["s"], 2)))
    best = np.min(E, 0)
    return L, np.where(best > 3.0, -1, z), best, [q["k"] for q in S], [d[1] for d in D], pred


def _mix(C, w, N, has):
    m = w[0] * C
    for j in range(4):
        m = m + w[j + 1] * np.where(has[:, [j]], C[N[:, j]], C)
    return m

# 写真 K08 の近くの席を目で読んだ所(スタンド → 段/かたまり → 左から)。「.」は写真の解のまま、「-」は水色
HAND = {
    "west": {
        "4/8/0": "-------......",
        "4/9/0": "-b--------....",
        "4/10/0": "------b--w---.",
        "4/11/0": "w--w---w-----w",
        "4/12/0": "-----w--w---w--",
        "4/12/1": "-w..........",
        "4/13/0": "...w---w--ww-w-",
        "4/13/1": "-w--........",
        "4/14/0": ".......-----ww-",
        "4/14/1": "w--w--w.....",
        "4/15/0": "...........---ww",
        "4/15/1": "---w--www...",
        "4/16/0": "..............w-",
        "4/16/1": "w--ww---w--.",
        "4/17/1": "www-ww---ww-"
    },
    "west_c0": {
        "4/8/0": "ssbssssbs",
        "4/8/1": "ssbss",
        "4/9/0": "ssssbsswss",
        "4/9/1": "ssbwss",
        "4/10/1": "swssss",
        "4/10/0": ".......sbs",
        "4/11/1": "..sssw"
    }
}


def write(name, z, keep=False):
    """config/seat_colors.json に書く。読めなかった席と、その段でまず出ない色(手すりや旗のポールの白など)は、近い段の割合から補う(大文字)。"""
    p = os.path.join(ROOT, "config", "seat_colors.json")
    J = json.load(open(p)) if os.path.exists(p) else {}
    L = seats(name)
    _, r, nr, _ = neighbours(L)
    out = L[:, 10] < 0
    rng = np.random.default_rng(7)
    T, fill = {}, 0
    H = np.array([[((z == c) & (r == k) & out).sum() for c in range(4)] for k in range(nr)], float)
    w = np.array([[np.exp(-0.5 * ((a - b) / 0.8) ** 2) for b in range(nr)] for a in range(nr)])
    H = w @ H + 0.05
    H /= H.sum(1, keepdims=True)
    for i, (a, b, c, d, n) in enumerate(L[:, :5].astype(int).tolist()):
        s = T.setdefault("%d/%d/%d" % (a, b, c), ["?"] * n)
        k = z[i]
        if k < 0 or (H[r[i], k] < 0.02 and out[i]):
            h = np.where(H[r[i]] < 0.02, 0, H[r[i]])
            s[d] = CLS[rng.choice(4, p=h / h.sum())].upper(); fill += 1
        else:
            s[d] = CLS[k]
    new = {k: "".join(v) for k, v in T.items()}
    if keep:                                                         # 席の数が変わったかたまりだけ入れ替える(段ごとに左からの順で合わせる)
        old, G = J.get(name, {}), {}
        for k in sorted(old, key=lambda k: [int(v) for v in k.split("/")]):
            G.setdefault(k.rsplit("/", 1)[0], []).append(k)
        N = {}
        for k in sorted(new, key=lambda k: [int(v) for v in k.split("/")]):
            N.setdefault(k.rsplit("/", 1)[0], []).append(k)
        for r_, ks in N.items():
            o = G.get(r_, [])
            o = o[1:-1] if len(o) == len(ks) + 2 else o              # 端の半端なかたまりがなくなった段
            for a, b in zip(ks, o) if len(o) == len(ks) else ():
                if len(new[a]) == len(old[b]):
                    new[a] = old[b]
    if name.startswith("west"):                                      # 横通路のすぐ後ろの 4 段(角の面では 8 段)と、下の段の両端には白い席がない(写真 K25・SSs)。白く読めるのは笠木・手すり・段の写り込み
        for k, v in new.items():
            a, b, c = map(int, k.split("/"))
            if (a == 1 and (name != "west" or b < 4 or c == 0)) or (a > 1 and b < (4 if name == "west" else 8)):
                new[k] = "".join(("n" if a == 1 else "b") if x in "wW" else x for x in v)
    for k, v in HAND.get(name, {}).items():                           # 目で読んだ段(「.」はそのまま)
        if len(new.get(k, "")) == len(v):
            new[k] = "".join(x if y == "." else ("s" if y == "-" else y) for x, y in zip(new[k], v))
    J[name] = new
    json.dump(J, open(p, "w"), ensure_ascii=False, separators=(",", ":"))
    print(name, "書いた席", len(L), "うち補った席", fill)


if __name__ == "__main__":
    KEYS = None
    if "--with" in sys.argv:                                          # 使う写真を決めて試す: read west --with K25 WS
        i = sys.argv.index("--with"); KEYS = sys.argv[i + 1:]; sys.argv = sys.argv[:i]
    if sys.argv[1] == "read":
        for n in sys.argv[2:]:
            read(n, None, KEYS)
    if sys.argv[1] == "again":                                        # 解いた色を手がかりに、全部の写真の位置を合わせ直す
        for n in sys.argv[2:]:
            read(n, np.load(os.path.join(ROOT, "build", "seatz_%s.npy" % n)))
    if sys.argv[1] in ("read", "again", "try"):
        for n in sys.argv[2:]:
            L, z, best, keys, X, pred = solve(n, keys=KEYS)
            np.save(os.path.join(ROOT, "build", "seatz_%s.npy" % n), np.where(z >= 0, REF[z][:, 1], np.nan))
            np.save(os.path.join(ROOT, "build", "seatk_%s.npy" % n), z)
            print(n, "読めた", int((z >= 0).sum()), "/", len(L), dict(zip(CLS, np.bincount(z[z >= 0], minlength=4).tolist())))
            grid(L, np.where((z >= 0)[:, None], np.exp(REF)[z], [0.3, 0.02, 0.02]), os.path.join(OUT, "z_%s.png" % n), gain=1.0)
            for i, k in enumerate(keys):
                grid(L, X[i], os.path.join(OUT, "x_%s_%s.png" % (n, k)))
            grid(L, X[0], os.path.join(OUT, "x_%s.png" % n)); grid(L, pred[0], os.path.join(OUT, "p_%s.png" % n))
    if sys.argv[1] == "write":
        for n in sys.argv[2:]:
            if n != "--keep":
                write(n, np.load(os.path.join(ROOT, "build", "seatk_%s.npy" % n)), "--keep" in sys.argv)
