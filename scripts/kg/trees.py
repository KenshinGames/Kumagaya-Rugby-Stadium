"""木。葉を 1 枚ずつ小さな面で作った原型を数本作り、位置ごとに向き・大きさ・色を変えて並べる(同じメッシュを使い回す)。

10 回目に作り直した(前は丸い塊の集まりで、写真 06 の手前の木と比べて作り物に見えた)。
  broad: 公園に多い常緑の広葉樹(写真 06 の左。下まで葉が茂る丸い形)
  keyaki: ケヤキ(下がすぼまり上に広がる扇形)
  conifer: 細い円錐の針葉樹
  meta: メタセコイア(円錐。冬は赤茶色。写真 SSs の南西の林)
形と割合は写真と空中写真からの推定。葉の大きさは実物(5〜10 cm)より少し大きい。
"""
import math
import random

import bpy
import numpy as np

from . import materials as M, terrain

H0 = 10.0                                        # 原型の高さ


def _foliage(name, cols, back, winter=None):
    """葉: 房ごと・木ごとに色を変え、裏からの日を少し通す。"""
    m = M._leaf(name, cols)()
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N.get("Principled BSDF")
    out = [n for n in N if n.type == "OUTPUT_MATERIAL"][0]
    tr = N.new("ShaderNodeBsdfTranslucent")
    tr.inputs["Color"].default_value = back
    mx = N.new("ShaderNodeMixShader")
    mx.inputs[0].default_value = 0.14
    L.new(b.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs[0])
    b.inputs["Roughness"].default_value = 0.5
    if winter:                                                       # 冬は葉が落ちて枝の色に見える(写真 K04・K07・SS1 の遠くの木)
        lk = b.inputs["Base Color"].links[0]
        w = N.new("ShaderNodeMix"); w.data_type = "RGBA"
        sv = N.new("ShaderNodeValue"); sv.label = "winter"; sv.outputs[0].default_value = 0.0
        L.new(sv.outputs[0], w.inputs["Factor"])
        L.new(lk.from_socket, w.inputs["A"])
        w.inputs["B"].default_value = winter
        L.new(w.outputs["Result"], b.inputs["Base Color"])
    return m


# 樹冠: (下端, 上端, 最大の半径, 最大になる高さ) 高さ 1 に対する比、房の数、1 房の葉の数、葉の長さ(m)
SHAPES = {
    "broad": (0.10, 1.00, 0.40, 0.50, 620, 130, 0.17),
    "keyaki": (0.26, 1.00, 0.44, 0.72, 480, 100, 0.15),
    "conifer": (0.05, 1.00, 0.20, 0.14, 330, 90, 0.13),
    "meta": (0.06, 1.00, 0.26, 0.20, 420, 110, 0.15),
}

CONES = ("conifer", "meta")


def _radius(kind, t):
    z0, z1, r, zm = SHAPES[kind][:4]
    if t <= z0 or t >= z1:
        return 0.0
    if t < zm:
        return r * math.sqrt(max(0.0, 1 - (1 - (t - z0) / (zm - z0)) ** 2)) ** (1.0 if kind != "keyaki" else 1.3)
    u = (t - zm) / (z1 - zm)
    return r * ((1 - u) ** 0.9 if kind in CONES else max(0.0, 1 - u ** 2.0) ** 0.55)


def _limb(V, F, FM, p0, p1, r0, r1, seg=7):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0
    d /= np.linalg.norm(d)
    a = np.cross(d, (0, 0, 1.0) if abs(d[2]) < 0.9 else (1.0, 0, 0))
    a /= np.linalg.norm(a)
    b = np.cross(d, a)
    n = len(V)
    for (p, r) in ((p0, r0), (p1, r1)):
        for i in range(seg):
            t = 2 * math.pi * i / seg
            V.append(p + (a * math.cos(t) + b * math.sin(t)) * r)
    for i in range(seg):
        j = (i + 1) % seg
        F.append((n + i, n + j, n + seg + j, n + seg + i))
        FM.append(1)


def _proto(kind, seed, leaf, bark):
    rnd, rs = random.Random(seed), np.random.RandomState(seed)
    z0, z1, rmax, zm, nc, nl, ll = SHAPES[kind]
    H = H0
    # 樹冠のでこぼこ: 方向ごとの半径の倍率を、大きな山と谷で変える
    lobes = [(rs.normal(size=3), rs.uniform(0.10, 0.24)) for _ in range(9)]
    lobes = [(v / np.linalg.norm(v), a) for v, a in lobes]
    c0 = np.array((0, 0, (z0 + z1) / 2 * H))

    def bump(p):
        d = p - c0
        d = d / (np.linalg.norm(d) + 1e-9)
        return 0.82 + sum(a * max(0.0, float(d @ v)) ** 6 for v, a in lobes) * 1.4
    C = []
    while len(C) < nc:
        t = z0 + (z1 - z0) * rnd.random()
        R = _radius(kind, t) * H
        if R < 0.12 or rnd.random() > (R / (rmax * H)) ** 0.8 + 0.12:
            continue
        a = rnd.uniform(0, 2 * math.pi)
        r = R * rnd.random() ** 0.28
        p = np.array((r * math.cos(a), r * math.sin(a), t * H))
        q = p.copy(); q[:2] *= bump(p)
        C.append((q, r / R))
    V, F, FM = [], [], []
    # 幹と枝
    top = (rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), H * (0.62 if kind not in CONES else 0.93))
    _limb(V, F, FM, (0, 0, -0.4), (top[0] * 0.4, top[1] * 0.4, H * 0.3), H * 0.022, H * 0.016, 9)
    _limb(V, F, FM, (top[0] * 0.4, top[1] * 0.4, H * 0.3), top, H * 0.016, H * 0.006, 8)
    for i in range(26 if kind not in CONES else 0):
        q, _ = C[rnd.randrange(len(C))]
        s = rnd.uniform(0.25, 0.8)
        b = np.array((top[0] * s, top[1] * s, max(0.12 * H, min(q[2] - 0.6, H * (0.12 + 0.5 * s)))))
        _limb(V, F, FM, b, b + (q - b) * 0.9, H * 0.006, H * 0.002, 5)
    # 樹冠の中の暗い芯: 大きな暗い面をまばらに重ねて、向こうの空が透けすぎないようにする
    for q, f in C:
        for _ in range(3 if kind not in CONES else 2):
            o = q * np.array((0.72, 0.72, 1.0)) + rs.normal(size=3) * 0.25
            o[2] = max(o[2] * 0.96 + 0.02 * H, z0 * H + 0.3)
            a = rs.normal(size=3); a /= np.linalg.norm(a)
            b = np.cross(a, rs.normal(size=3)); b /= np.linalg.norm(b)
            r = rnd.uniform(0.35, 0.6) * (1.0 if kind not in CONES else 0.5 * max(0.0, 1.0 - q[2] / H) + 0.08)
            n = len(V)
            V += [o - a * r, o + b * r * 0.6, o + a * r, o - b * r * 0.6]
            F.append((n, n + 1, n + 2, n + 3)); FM.append(2)
    nb = len(V)
    # 葉: 房の中心のまわりに散らし、外と上を向きやすくする
    P = np.array([c for c, _ in C])
    P = np.repeat(P, nl, axis=0)
    n = len(P)
    sp = 0.62 if kind not in CONES else 0.42
    off = rs.normal(size=(n, 3)) * np.array((sp, sp, sp * 0.62)) * 0.62
    O = P + off
    O[:, 2] = np.maximum(O[:, 2], H * z0 * 0.8 + 0.2)
    N = (O - c0) / (np.linalg.norm(O - c0, axis=1, keepdims=True) + 1e-9) * 0.7 + np.array((0, 0, 0.55)) + rs.normal(size=(n, 3)) * 0.55
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    A = np.cross(N, rs.normal(size=(n, 3)))
    A /= np.linalg.norm(A, axis=1, keepdims=True)
    B = np.cross(N, A)
    L = (ll * rs.uniform(0.7, 1.25, size=(n, 1)))
    W = L * 0.27
    Q = np.stack([O - A * L * 0.5, O + B * W + N * L * 0.06, O + A * L * 0.5, O - B * W + N * L * 0.06], axis=1).reshape(-1, 3)
    co = np.concatenate([np.array(V).reshape(-1, 3), Q]) if nb else Q
    faces = np.concatenate([np.array(F, dtype=np.int32).reshape(-1, 4), nb + np.arange(n * 4, dtype=np.int32).reshape(-1, 4)])
    me = bpy.data.meshes.new("tree_%s_%d" % (kind, seed))
    me.vertices.add(len(co)); me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.loops.add(faces.size); me.loops.foreach_set("vertex_index", faces.ravel())
    me.polygons.add(len(faces))
    me.polygons.foreach_set("loop_start", np.arange(0, faces.size, 4, dtype=np.int32))
    me.materials.append(leaf); me.materials.append(bark); me.materials.append(M._cache["foliage_core" if kind in ("broad", "conifer") else "foliage_core4"])
    me.polygons.foreach_set("material_index", np.concatenate([np.array(FM, dtype=np.int32), np.zeros(n, dtype=np.int32)]))
    me.update(calc_edges=True)
    return me


def _tubes(seg, S):
    """枝をまとめて筒にする。S: [(p, q, r0, r1)]。1 本ずつ作ると遅いので numpy で一度に。"""
    A = np.array([np.concatenate((p, q, (r0, r1))) for p, q, r0, r1 in S])
    P, Q, R = A[:, :3], A[:, 3:6], A[:, 6:8]
    d = Q - P
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    ref = np.where(np.abs(d[:, 2:3]) < 0.9, np.array((0.0, 0.0, 1.0)), np.array((1.0, 0.0, 0.0)))
    a = np.cross(d, ref); a /= np.linalg.norm(a, axis=1, keepdims=True)
    b = np.cross(d, a)
    t = 2 * np.pi * np.arange(seg) / seg
    o = a[:, None, :] * np.cos(t)[None, :, None] + b[:, None, :] * np.sin(t)[None, :, None]
    V = np.concatenate((P[:, None, :] + o * R[:, 0][:, None, None], Q[:, None, :] + o * R[:, 1][:, None, None]), axis=1).reshape(-1, 3)
    i = np.arange(seg); j = (i + 1) % seg
    f = np.stack((i, j, seg + j, seg + i), axis=1)
    F = (np.arange(len(S))[:, None, None] * (2 * seg) + f[None]).reshape(-1, 4)
    return V, F


def _skeleton(seed, step=0.26):
    """枝の骨組み: 樹冠の中に散らした点を、近い枝が取り合いながら伸びる(space colonization)。節の位置と親の番号を返す。
    樹冠の形は写真 B03 の北の土手のケヤキ: 高さの 1/5 で 7〜9 本の太い枝に分かれ、50° ほどに開いて、上は平たい丸屋根。"""
    rs = np.random.RandomState(seed)
    H = H0
    R = 0.57 * H
    zs = np.array((0.24, 0.34, 0.46, 0.58, 0.70, 0.80, 0.89, 0.96, 1.0)) * H
    rr = np.array((0.02, 0.30, 0.66, 0.93, 1.0, 0.92, 0.72, 0.40, 0.05)) * R
    ph, amp = rs.uniform(0, 6.283, 3), rs.uniform(0.05, 0.12, 3)
    lob = lambda a: 1.0 + sum(amp[k] * np.sin((k + 2) * a + ph[k]) for k in range(3))        # 上から見た輪郭のでこぼこ
    n = 5200
    z = rs.uniform(zs[0], zs[-1], n * 4)
    r = np.interp(z, zs, rr)
    keep = rs.rand(n * 4) < (r / R) ** 1.6
    z, r = z[keep][:n], r[keep][:n]
    a = rs.uniform(0, 6.283, len(z))
    q = rs.rand(len(z)) ** 0.33                                                              # 外側ほど細かい枝が多い
    A = np.stack((np.cos(a) * r * q * lob(a), np.sin(a) * r * q * lob(a), z), 1)
    pos, par = [np.array((0.0, 0.0, -0.4))], [-1]

    def add(p, k):
        pos.append(np.asarray(p, dtype=float)); par.append(k)
        return len(pos) - 1
    k = 0
    lean = rs.uniform(-0.12, 0.12, 2)
    top = 0.17 * H + rs.uniform(-0.2, 0.2)
    zz = 0.0
    while zz < top + 0.5:                                                                    # 幹
        k = add((lean[0] * zz / top, lean[1] * zz / top, zz), k)
        zz += step
    trunk = [t for t in range(1, len(pos)) if pos[t][2] > top - 0.45]
    m = rs.randint(7, 10)
    a0 = rs.uniform(0, 6.283)
    for i in range(m):                                                                       # 太い枝: 外の枝ほど寝ている
        an = a0 + 2 * math.pi * (i + rs.uniform(-0.25, 0.25)) / m
        t = math.radians((46, 24, 38, 14, 50, 30)[i % 6] + rs.uniform(-5, 5))
        L = H * (0.34 if t > 0.55 else 0.42)
        k, p = trunk[rs.randint(len(trunk))], None
        p = pos[k].copy()
        d = np.array((math.cos(an) * math.sin(t), math.sin(an) * math.sin(t), math.cos(t)))
        for _ in range(int(L / step)):
            d = d + rs.normal(size=3) * 0.045 + np.array((0, 0, 0.012))
            d /= np.linalg.norm(d)
            p = p + d * step
            k = add(p, k)
    P = np.array(pos)
    di, dk = 1.5, 0.34
    near = np.full(len(A), -1); dist = np.full(len(A), 1e9)
    alive = np.ones(len(A), bool)

    def update(lo):
        for b in range(lo, len(P), 400):
            D = np.linalg.norm(A[:, None, :] - P[None, b:b + 400, :], axis=2)
            i = D.argmin(1); v = D[np.arange(len(A)), i]
            w = v < dist
            near[w] = i[w] + b; dist[w] = v[w]
    update(0)
    alive &= dist > dk
    seen = set()
    for it in range(120):
        w = alive & (dist < (di if it > 6 else 3.0))
        if not w.any():
            break
        ids, inv = np.unique(near[w], return_inverse=True)
        d = A[w] - P[near[w]]
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        s_ = np.zeros((len(ids), 3))
        np.add.at(s_, inv, d)
        nn = np.linalg.norm(s_, axis=1, keepdims=True)
        s_ = s_ / np.maximum(nn, 1e-6)
        back = P[ids] - P[np.maximum(0, np.array([par[t] for t in ids]))]                     # 前の向きを少し残して、なめらかに曲げる
        back /= np.maximum(np.linalg.norm(back, axis=1, keepdims=True), 1e-6)
        s_ = s_ + back * 0.75 + rs.normal(size=s_.shape) * 0.05 + np.array((0, 0, 0.10))
        s_ /= np.linalg.norm(s_, axis=1, keepdims=True)
        new, lo = [], len(P)
        for t, v in zip(ids, s_):
            key = (int(t), int(round(v[0] * 6)), int(round(v[1] * 6)), int(round(v[2] * 6)))
            if key in seen:
                continue
            seen.add(key)
            new.append(P[t] + v * step); par.append(int(t))
        if not new:
            break
        P = np.concatenate((P, np.array(new)))
        update(lo)
        alive &= dist > dk
    return P, np.array(par)


def _bare(seed, bark, tip=0.0045, twigs=3, leaves=900, leaf=0.032, bloom=None):
    """葉の落ちたケヤキ。tip: 枝先の太さ(半径 m)、twigs: 枝先ごとに足す小枝の数、leaves: 残った赤茶の葉の数。
    bloom: (葉, 花) の材料。葉のある夏の木にし、外と上の枝先に花の房をつける(サルスベリ)。"""
    rs = np.random.RandomState(seed + 1000)
    P, par = _skeleton(seed)
    n = len(P)
    kids = np.bincount(par[1:], minlength=n)
    e = 2.35                                                       # 枝分かれの太さの決まり: 親^e = 子^e の和
    w = np.where(kids == 0, (tip * 1.5) ** e, 0.0)
    order = np.arange(n)[::-1]
    for i in order:                                                # 親はいつも番号が小さい
        if par[i] >= 0:
            w[par[i]] += w[i]
    r = w ** (1 / e)
    r *= 0.235 / r[2]
    r = r[2] * (r / r[2]) ** 1.22                                   # 幹は写真の太さ(径 0.5 m 弱)、枝は細めに
    r = np.maximum(tip, r)
    r[0] = r[1] * 1.45
    segs = {9: [], 6: [], 4: [], 3: []}
    for i in range(1, n):
        q = par[i]
        a, b = min(r[q], r[i] * 1.25), r[i]
        segs[9 if b > 0.12 else (6 if b > 0.045 else (4 if b > 0.015 else 3))].append((P[q], P[i], a, b))
    ends = np.where(kids == 0)[0]
    tips = []
    for i in ends:                                                 # 枝先の小枝: 前の向きから少しずつ開く
        d = P[i] - P[par[i]]
        d /= np.linalg.norm(d)
        for k in range(twigs):
            v = d + rs.normal(size=3) * (0.42 if k else 0.15)
            v /= np.linalg.norm(v)
            L = rs.uniform(0.25, 0.75)
            m = P[i] + v * L * 0.5
            v2 = v + rs.normal(size=3) * 0.18
            q = m + v2 / np.linalg.norm(v2) * L * 0.5
            segs[3] += [(P[i], m, tip, tip * 0.8), (m, q, tip * 0.8, tip * 0.5)]
            tips.append(q)
            if k == 0:
                tips.append(m)
    Vs, Fs, n0 = [], [], 0
    for k, S in segs.items():
        if S:
            v, f = _tubes(k, S)
            Vs.append(v); Fs.append(f + n0); n0 += len(v)
    nb = sum(len(f) for f in Fs)
    T = np.array(tips)
    nf = 0
    if bloom:
        rad = np.hypot(T[:, 0], T[:, 1]) / (0.57 * H0)
        out = np.clip((np.maximum(rad, (T[:, 2] / H0 - 0.45) / 0.5) - 0.72) / 0.2, 0, 1)
        K = T[rs.rand(len(T)) < out * min(1.0, 330 / max(1.0, out.sum()))]                    # 花の房
        q = np.repeat(K, 60, axis=0)
        q = q + rs.normal(size=q.shape) * np.array((0.085, 0.085, 0.13)) + np.array((0, 0, 0.12))
        nf = len(q)
        sel = T[rs.rand(len(T)) < 0.80]
        L_ = np.repeat(sel, 17, axis=0)
        L_ = L_ + rs.normal(size=L_.shape) * np.array((0.24, 0.24, 0.19))
        TT, leaves, leaf = np.concatenate((L_, q)), 0, None
    pw = np.clip((T[:, 2] / H0 - 0.55) / 0.4, 0.05, 1.0)           # 赤茶の葉は上の方に残る(写真 B03)
    patch = 0.5 + 0.5 * np.sin(T[:, 0] * 0.9 + rs.uniform(0, 6)) * np.sin(T[:, 1] * 0.8 + rs.uniform(0, 6))
    T = T[rs.rand(len(T)) < np.minimum(1.0, pw * patch * leaves / max(1.0, (pw * patch).sum()))]
    if bloom:
        T = TT
        leaf = np.where(np.arange(len(T)) < len(T) - nf, 0.062, 0.036)[:, None]
    n = len(T)
    o = T + rs.normal(size=(n, 3)) * (0.0 if bloom else 0.06)
    a = rs.normal(size=(n, 3)); a *= leaf / np.linalg.norm(a, axis=1, keepdims=True)
    b = np.cross(a, rs.normal(size=(n, 3))); b *= leaf * 0.5 / np.linalg.norm(b, axis=1, keepdims=True)
    Vs.append(np.stack((o - a, o + b, o + a, o - b), axis=1).reshape(-1, 3))
    Fs.append(n0 + np.arange(4 * n).reshape(-1, 4))
    V, F = np.concatenate(Vs), np.concatenate(Fs)
    V *= H0 / np.percentile(V[:, 2], 99.8)
    me = bpy.data.meshes.new("tree_%s_%d" % ("bloom" if bloom else "bare", seed))
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32))
    me.materials.append(bloom[0] if bloom else M._cache["leaf_left"]); me.materials.append(bark)
    if bloom:
        me.materials.append(bloom[1])
    me.polygons.foreach_set("material_index", np.concatenate((np.ones(nb, dtype=np.int32), np.zeros(n - nf, dtype=np.int32), np.full(nf, 2, dtype=np.int32))))
    me.update(calc_edges=True)
    print("[trees] 葉のない木 %d 面(節 %d、枝先 %d、幅 %.1f m、幹の半径 %.2f)" % (len(F), len(P), len(ends), V[:, 0].max() - V[:, 0].min(), r[2]))
    return me


_PAIR = {}


def keyaki_pair(c, name, x, y, z, h, rnd, w=1.0, far=False):
    """同じ場所に、冬の葉のない木と夏の葉のある木を置く。描くときの季節で片方だけにする(sky.set_season)。"""
    _materials()
    if not _PAIR:
        _PAIR["winter"] = [_bare(31 + k, M._cache["bark"], 0.0028, 6) for k in range(3)]
        _PAIR["winter_far"] = [_bare(51 + k, M._cache["bark_far"], 0.0082, 8, (250, 1500, 500)[k], 0.055) for k in range(3)]       # 遠くの木: 枝先を太めにして、細かい枝の霞を出す
        _PAIR["summer"] = [_proto("keyaki", 431 + k, M._cache["foliage2"], M._cache["bark"]) for k in range(2)]
    a = rnd.uniform(0, 2 * math.pi)
    for k in ("winter", "summer"):
        P = _PAIR["winter_far" if far and k == "winter" else k]
        ob = bpy.data.objects.new("%s_%s" % (k, name), P[rnd.randrange(len(P))])
        s = h / H0
        ob.scale = (s * w, s * w, s)
        ob.rotation_euler = (0, 0, a)
        ob.location = (x, y, z)
        ob.hide_render = k == "winter"
        c.objects.link(ob)


# 置き場所の種類 → 原型の割合
MIX = {
    "row": {"keyaki": 0.8, "broad": 0.2},
    "wood": {"broad": 0.62, "keyaki": 0.26, "conifer": 0.12},
    "aerial": {"broad": 0.62, "keyaki": 0.28, "conifer": 0.10},
    "lawn": {"keyaki": 0.4, "broad": 0.6},
    "osm": {"broad": 0.6, "keyaki": 0.4},
    "road": {"keyaki": 0.7, "broad": 0.3},
    "photo": {"broad": 1.0},
    "bare": {"keyaki": 1.0},
    "far": {"broad": 0.45, "keyaki": 0.4, "conifer": 0.15},
}
VARIANTS = 3
# 写真 06 の左の常緑樹 (x, y, 大きさの倍率, 回す角度): 葉の右の縁(K06)と、大階段に落ちた影の縁の両方に接する円、空中写真の葉の位置の 3 つが合う所(±0.7 m)。あとの 3 本は空中写真の位置
CAMPHORS = [(-44.4, 104.4, 1.0, 0.4), (-27.0, 118.0, 1.2, 2.1), (-26.0, 127.0, 1.25, 4.0), (-29.5, 122.5, 1.0, 5.2)]
# 写真で場所のわかる木 (x, y, 高さ, 樹冠の幅の倍率)。写真 06 の左の木は CAMPHORS
PHOTO_TREES = [
               # 北の道ぞいの林(空中写真の位置、高さは影の長さから。写真 06 では手前の白い屋根の建物がまだなく、林がよく見える)
               (190.0, 70.0, 16.0, 1.15), (192.0, 57.5, 15.8, 0.75), (186.0, 49.5, 12.6, 0.75), (180.0, 41.0, 11.0, 0.8), (203.0, 80.0, 14.5, 0.95), (208.0, 92.0, 13.5, 0.95), (212.0, 104.0, 13.0, 0.9)]
# 南西の外の林(写真 SSs。向きと上の端は写真のとおり、奥行は空中写真の木の列に合わせた推定)
SW_TREES = [(200.0, 50.5, 19.8, 0.55, "keyaki"), (-142.1, 95.4, 15.7, 0.72, "keyaki"), (-142.5, 105.8, 16.4, 0.7, "broad"), (-142.5, 132.0, 24.2, 0.96, "meta"), (-136.9, 138.7, 18.8, 0.72, "keyaki"),
            (-133.5, 144.7, 19.5, 0.8, "conifer"), (-131.3, 150.2, 19.5, 0.72, "keyaki"), (-127.4, 138.8, 20.8, 0.8, "meta"), (-127.2, 151.1, 19.2, 0.8, "conifer"),
            (-122.5, 141.7, 23.5, 0.8, "meta"), (-121.7, 157.0, 18.7, 0.72, "keyaki"), (-117.0, 147.6, 19.3, 0.72, "keyaki"), (-113.3, 153.1, 19.1, 0.72, "keyaki"),
            (-108.5, 145.6, 20.9, 0.72, "keyaki"), (-103.7, 154.0, 20.8, 0.8, "meta"), (-100.9, 146.1, 19.6, 0.8, "meta"), (-98.8, 152.2, 19.3, 0.72, "keyaki"),
            (-93.6, 146.4, 19.7, 0.72, "keyaki"), (-89.2, 150.4, 18.7, 0.72, "keyaki"),
            # 白い屋根の建物の西の常緑樹(空中写真)。高さは、写真 06 の手前の道に落ちた影の縁(生け垣の南の端)から
            (-68.5, 142.5, 16.0, 0.85, "broad"), (-76.5, 142.0, 19.2, 0.85, "broad"), (-85.0, 142.5, 20.0, 0.8, "broad")]
CLEAR = [(44.0, 74.0, -178.0, -88.0), (-146.0, -126.0, -185.0, -100.0), (-50.0, -18.0, 94.0, 132.0), (-170.0, -94.0, 100.0, 164.0), (-90.0, -62.0, 134.0, 151.0)]                 # この四角の中は写真の木だけにする


LOW = [(74.0, 135.0, -125.0, -50.0)]                 # 北東の道ぞい: 写真 B03 では土手の上に空が見えるので、低い落葉樹だけ
MID = [(-95.0, 170.0, -480.0, -125.0), (-330.0, -95.0, -480.0, -290.0), (-330.0, -181.0, -290.0, -205.0)]                 # B グラウンドの東とソフトボール場の先: 写真 B02・B06 では葉の落ちた低い木立(上の端は地面から 9 m ほど)
# その中で葉のある木と大きなケヤキ(写真 B02 と B06 の向きの交わる所、±3 m)
EAST_TREES = [(4.0, -198.5, 13.0, 0.95, "keyaki"), (-5.0, -204.0, 10.2, 1.0, "broad"), (-69.4, -214.5, 9.6, 0.95, "broad"), (-78.0, -212.0, 10.0, 0.75, "conifer"),
              # C グラウンドの北東の石垣のまわり(空中写真の位置。写真 C1 では夏の葉の濃い林が石垣の上に続く)
              (-161.0, -108.5, 11.5, 0.95, "broad"), (-160.5, -116.0, 12.0, 0.9, "broad"), (-163.5, -121.0, 10.5, 0.8, "broad"), (-183.0, -147.0, 11.5, 0.9, "broad"), (-181.0, -152.0, 11.0, 0.9, "broad"),
              (-160.0, -128.0, 11.5, 0.9, "keyaki"), (-163.0, -134.5, 12.0, 0.9, "keyaki"), (-158.0, -139.0, 12.5, 0.9, "keyaki"), (-168.0, -141.5, 12.0, 0.9, "keyaki"), (-172.0, -133.0, 11.0, 0.9, "keyaki"), (-173.0, -146.0, 11.5, 0.9, "keyaki"),
              (-150.0, -100.0, 11.0, 0.8, "keyaki"), (-152.0, -92.0, 10.5, 0.8, "keyaki")]


def _materials():
    if "foliage" not in M._cache:
        s = M.srgb
        M._cache["foliage"] = _foliage("foliage", [(0.0, s(30, 38, 22)), (0.35, s(44, 54, 28)), (0.7, s(62, 72, 36)), (0.93, s(88, 94, 48)), (1.0, s(116, 108, 60))], s(84, 96, 36))
        M._cache["foliage2"] = _foliage("foliage2", [(0.0, s(44, 58, 28)), (0.4, s(68, 84, 38)), (0.75, s(92, 104, 48)), (1.0, s(128, 122, 60))], s(110, 124, 48), winter=s(142, 120, 108))
        M._cache["foliage3"] = _foliage("foliage3", [(0.0, s(24, 42, 26)), (0.5, s(38, 62, 36)), (1.0, s(60, 84, 46))], s(80, 110, 50))
        M._cache["foliage4"] = _foliage("foliage4", [(0.0, s(40, 58, 26)), (0.5, s(66, 88, 40)), (1.0, s(98, 112, 56))], s(110, 124, 48), winter=s(154, 104, 96))
        M._cache["foliage_camphor"] = _foliage("foliage_camphor", [(0.0, s(71, 71, 44)), (0.4, s(103, 100, 62)), (0.8, s(138, 129, 85)), (1.0, s(175, 159, 110))], s(140, 136, 67))
        M._cache["foliage_olive"] = _foliage("foliage_olive", [(0.0, s(50, 54, 42)), (0.4, s(74, 74, 54)), (0.8, s(98, 94, 68)), (1.0, s(124, 114, 82))], s(100, 104, 60))
        M._cache["foliage_core"] = M._principled("foliage_core", s(24, 34, 18), rough=0.95)
        m = M._cache["foliage_core4"] = M._principled("foliage_core4", s(88, 64, 56), rough=0.95)     # 冬に葉の色が変わる木の芯: 夏は濃い緑、冬は枝の茶
        N, L = m.node_tree.nodes, m.node_tree.links
        w = N.new("ShaderNodeMix"); w.data_type = "RGBA"
        sv = N.new("ShaderNodeValue"); sv.label = "winter"; sv.outputs[0].default_value = 0.0
        L.new(sv.outputs[0], w.inputs["Factor"])
        w.inputs["A"].default_value, w.inputs["B"].default_value = s(36, 46, 22), s(88, 64, 56)
        L.new(w.outputs["Result"], N.get("Principled BSDF").inputs["Base Color"])
        M._cache["leaf_left"] = M._principled("leaf_left", s(128, 74, 58), rough=0.8)
        M._cache["bark_far"] = M._principled("bark_far", s(66, 54, 52), rough=0.9)
        M._cache["bark"] = M._principled("bark", s(74, 64, 56), rough=0.9)


CAMPHOR = [(3.2, 2.6), (3.7, 4.2), (4.4, 4.8), (5.1, 5.0), (6.0, 4.6), (7.0, 3.7), (7.8, 2.8), (8.5, 1.8), (9.0, 0.9), (9.2, 0.3)]      # 写真 06 の左の木の輪郭 (地面からの高さ, 半径)


def _camphor(seed, leaf, bark):
    """写真 06 の左の常緑樹: もくもくした葉のかたまり(半径 0.7〜1.1 m)が輪郭の面に並び、間に影と空のすき間ができる。葉は 10 cm ほどで、枝先から放射状に出る。"""
    rs = np.random.RandomState(seed)
    Z, R = np.array([p[0] for p in CAMPHOR]), np.array([p[1] for p in CAMPHOR])
    ph = rs.uniform(0, 6.283, 4)
    lob = lambda a, z: 1.0 + 0.06 * np.sin(2 * a + ph[0]) + 0.05 * np.sin(3 * a + ph[1] + 0.5 * z) + 0.05 * np.sin(5 * a + ph[2] - 0.8 * z)
    C = []
    tries = 0
    while len(C) < 190 and tries < 20000:                              # かたまりの中心(近すぎるものは捨てる)
        tries += 1
        z = rs.uniform(Z[0], Z[-1])
        r = np.interp(z, Z, R)
        if rs.rand() > r / R.max() + 0.1:
            continue
        a = rs.uniform(0, 6.283)
        q = max(0.0, r * lob(a, z) - 0.75) * (1.0 if rs.rand() < 0.8 else rs.uniform(0.45, 0.8))
        p = np.array((q * np.cos(a), q * np.sin(a), z))
        if all(np.linalg.norm((p - c) * (1, 1, 1.35)) > 0.98 for c, _ in C):
            C.append((p, rs.uniform(0.72, 1.12)))
    V, F, FM = [], [], []
    top = np.array((0.3, -0.2, 6.4))
    _limb(V, F, FM, (0, 0, -0.4), (0.1, 0.0, 2.6), 0.24, 0.19, 10)
    _limb(V, F, FM, (0.1, 0.0, 2.6), top, 0.19, 0.07, 8)
    for p, r in C:
        t = rs.uniform(0.15, 0.75)
        b = np.array((0.1, 0.0, 2.6)) + (top - np.array((0.1, 0.0, 2.6))) * t * min(1.0, max(0.1, (p[2] - 2.4) / 5.0))
        m = (b + p) / 2 + np.array((0, 0, 0.35))
        _limb(V, F, FM, b, m, 0.045, 0.028, 5)
        _limb(V, F, FM, m, p, 0.028, 0.012, 5)
    for p, r in C:                                                     # かたまりの芯の暗い面
        for _ in range(9):
            o = p * np.array((0.93, 0.93, 1.0)) + rs.normal(size=3) * 0.22 * r - np.array((0, 0, 0.12))
            a = rs.normal(size=3); a /= np.linalg.norm(a)
            b = np.cross(a, rs.normal(size=3)); b /= np.linalg.norm(b)
            k = rs.uniform(0.25, 0.42) * r
            n = len(V)
            V += [o - a * k, o + b * k * 0.7, o + a * k, o - b * k * 0.7]
            F.append((n, n + 1, n + 2, n + 3)); FM.append(2)
    nb = len(V)
    # 枝先: かたまりの面に散らし、外と上へ向く。1 つの枝先に葉 11 枚
    ns, nl = 150, 11
    PC = np.repeat(np.array([p for p, _ in C]), ns, axis=0)
    RC = np.repeat(np.array([r for _, r in C]), ns)[:, None]
    d = rs.normal(size=PC.shape)
    out = PC / (np.linalg.norm(PC[:, :2], axis=1, keepdims=True) + 0.4) * np.array((1, 1, 0)) + np.array((0, 0, 0.35))
    d = d / np.linalg.norm(d, axis=1, keepdims=True) + out * 0.55
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    T = PC + d * RC * np.array((1.0, 1.0, 0.78)) * rs.uniform(0.62, 1.0, size=RC.shape) ** 0.7
    T = np.repeat(T, nl, axis=0); D = np.repeat(d, nl, axis=0)
    n = len(T)
    A = D * 0.45 + rs.normal(size=(n, 3)) * 0.55 + np.array((0, 0, -0.22))           # 葉の向き: 外へ開いて少し垂れる
    A /= np.linalg.norm(A, axis=1, keepdims=True)
    N = np.cross(A, rs.normal(size=(n, 3))) * 0.7 + D * 0.5 + np.array((0, 0, 0.45))
    N -= A * np.sum(N * A, axis=1, keepdims=True); N /= np.linalg.norm(N, axis=1, keepdims=True)
    B = np.cross(N, A)
    L = 0.10 * rs.uniform(0.7, 1.25, size=(n, 1)); W = L * 0.22
    O = T + A * L * 0.6
    Q = np.stack([O - A * L * 0.5, O + B * W + N * L * 0.05, O + A * L * 0.5, O - B * W + N * L * 0.05], axis=1).reshape(-1, 3)
    co = np.concatenate([np.array(V).reshape(-1, 3), Q])
    faces = np.concatenate([np.array(F, dtype=np.int32).reshape(-1, 4), nb + np.arange(n * 4, dtype=np.int32).reshape(-1, 4)])
    me = bpy.data.meshes.new("tree_camphor_%d" % seed)
    me.vertices.add(len(co)); me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.loops.add(faces.size); me.loops.foreach_set("vertex_index", faces.ravel())
    me.polygons.add(len(faces))
    me.polygons.foreach_set("loop_start", np.arange(0, faces.size, 4, dtype=np.int32))
    me.materials.append(leaf); me.materials.append(bark); me.materials.append(M._cache["foliage_core"])
    me.polygons.foreach_set("material_index", np.concatenate([np.array(FM, dtype=np.int32), np.zeros(n, dtype=np.int32)]))
    me.update(calc_edges=True)
    return me


def build_trees(pts, heights, c, extra=True):
    """pts: [(x, y, kind)]、heights: 各木の高さ。"""
    _materials()
    leaf = {"broad": "foliage", "keyaki": "foliage2", "conifer": "foliage3", "meta": "foliage4"}
    protos = {k: [_proto(k, 100 * i + j + 7, M._cache[leaf[k]], M._cache["bark"]) for j in range(VARIANTS)] for i, k in enumerate(SHAPES)}
    rnd = random.Random(2718)
    items = [(x, y, kind, h, 1.0) for (x, y, kind), h in zip(pts, heights) if not any(a <= x <= b and p <= y <= q for (a, b, p, q) in CLEAR)]
    items = [((x, y, "bare", min(h, 5.0), 0.9) if any(a <= x <= b and p <= y <= q for (a, b, p, q) in LOW) else (x, y, k, h, w)) for (x, y, k, h, w) in items]
    items = [((x, y, "bare", min(h * 0.85, 9.5), 1.0) if any(a <= x <= b and p <= y <= q for (a, b, p, q) in MID) else (x, y, k, h, w)) for (x, y, k, h, w) in items]
    if extra:
        items += [(x, y, "=" + kind, h, w) for (x, y, h, w, kind) in EAST_TREES]
        items += [(x, y, "photo", h, w) for (x, y, h, w) in PHOTO_TREES]
        items += [(x, y, "=" + kind, h, w) for (x, y, h, w, kind) in SW_TREES]
        from . import bground
        items += [(x, y, "=" + kind, h, w) for (x, y, h, w, kind) in bground.SHRUBS]
    for idx, (x, y, kind, h, w) in enumerate(items):
        mix = MIX.get(kind.lstrip("="), MIX["osm"])
        r, acc, sel = rnd.random(), 0.0, next(iter(mix))
        for k, p in mix.items():
            acc += p
            if r <= acc:
                sel = k
                break
        if kind[0] == "=":
            sel, kind = kind[1:], "photo"
        if sel == "keyaki":
            keyaki_pair(c, "tree_%04d" % idx, x, y, terrain.gz(x, y) - 0.05, h, rnd, w * (rnd.uniform(0.85, 1.05) if kind != "photo" else 1.0),
                        far=x * x + y * y > 130.0 ** 2)
            continue
        pm = protos[sel][rnd.randrange(VARIANTS)]
        if kind == "photo" and (x, y, h, w) in PHOTO_TREES:                    # 写真 06 の北の林は、少しかすんだ枯れ気味の緑
            if pm.name + "_olive" not in bpy.data.meshes:
                q = pm.copy(); q.name = pm.name + "_olive"
                for i, m in enumerate(q.materials):
                    if m == M._cache["foliage"]:
                        q.materials[i] = M._cache["foliage_olive"]
            pm = bpy.data.meshes[pm.name + "_olive"]
        ob = bpy.data.objects.new("tree_%04d" % idx, pm)
        s = h / H0
        f = w * (rnd.uniform(0.88, 1.12) if kind != "photo" else 1.0)
        ob.scale = (s * f, s * f * (rnd.uniform(0.92, 1.08) if kind != "photo" else 1.0), s)
        ob.rotation_euler = (0, 0, rnd.uniform(0, 2 * math.pi))
        ob.location = (x, y, terrain.gz(x, y) - 0.05)
        c.objects.link(ob)
    me = _camphor(5, M._cache["foliage_camphor"], M._cache["bark"])
    for i, (x, y, k, a) in enumerate(CAMPHORS if extra else []):
        ob = bpy.data.objects.new("tree_camphor_%d" % i, me)
        ob.scale = (k, k, k); ob.rotation_euler = (0, 0, a); ob.location = (x, y, terrain.gz(x, y) - 0.05)
        c.objects.link(ob)
    from . import park                                               # 乱数の順を変えないよう、舗装の上の木は最後に外す
    for ob in [o for o in c.objects if o.name.split("_")[0] in ("tree", "winter", "summer") and math.hypot(o.location.x, o.location.y) > 400 and park.paved(o.location.x, o.location.y)]:
        bpy.data.objects.remove(ob)
    print("[trees] 木 %d 本(原型 %d、原型の面 計 %d)" % (len(items), sum(len(v) for v in protos.values()), sum(len(m.polygons) for v in protos.values() for m in v)))
