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


def _bare(seed, bark, rmin=0.0045, depth=6, rstop=0.0030):
    """葉の落ちたケヤキ(写真 B03 の北の土手の木): 幹は高さの 1/5 で 6〜8 本に分かれ、扇形に広がる。枝先は細かく分かれて霞のように見える。"""
    rnd = random.Random(seed)
    G = rnd.gauss
    H = H0
    segs = {10: [], 7: [], 5: [], 3: []}
    tips = []

    def unit(x, y, z):
        k = 1.0 / math.sqrt(x * x + y * y + z * z)
        return x * k, y * k, z * k

    def grow(p, d, L, r, lv):
        q, n = p, (3 if lv < 2 else 2)
        for i in range(n):                                       # 少しずつ曲げる。上へ戻る力を弱くかける
            d = unit(d[0] + G(0, 0.09), d[1] + G(0, 0.09), d[2] + G(0, 0.09) + (0.05 if lv else 0.0))
            e = (q[0] + d[0] * L / n, q[1] + d[1] * L / n, q[2] + d[2] * L / n)
            r1 = r * (1 - 0.32 * (i + 1) / n)
            segs[7 if lv < 1 else (5 if lv < 3 else 3)].append((q, e, max(rmin, r * (1 - 0.32 * i / n)), max(rmin * 0.8, r1)))
            if lv >= 1 and i < n - 1:                            # 途中からも小枝を出す
                side(e, d, L * 0.6, r1 * 0.55, lv + 1)
            q = e
        if lv >= depth or r1 < rstop:
            tips.append(q)
            return
        for k in range(2 if rnd.random() < 0.75 else 3):
            side(q, d, L * rnd.uniform(0.70, 0.88), r1 * rnd.uniform(0.66, 0.82), lv + 1)

    def side(p, d, L, r, lv):
        if lv > depth or r < rstop * 0.6:
            return
        x, y, z = G(0, 1), G(0, 1), G(0, 1)
        k = x * d[0] + y * d[1] + z * d[2]
        x, y, z = unit(x - d[0] * k, y - d[1] * k, z - d[2] * k)
        t = math.radians(rnd.uniform(14, 34))
        c, s = math.cos(t), math.sin(t)
        grow(p, (d[0] * c + x * s, d[1] * c + y * s, d[2] * c + z * s), L, r, lv)
    top = (rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1), 0.19 * H)
    segs[10] += [((0, 0, -0.4), (0, 0, 0.3), 0.30, 0.235), ((0, 0, 0.3), top, 0.235, 0.20)]
    m = rnd.choice((6, 7, 8))
    for i in range(m):
        a = 2 * math.pi * (i + rnd.uniform(-0.25, 0.25)) / m
        t = math.radians(rnd.uniform(24, 48) if i % 3 else rnd.uniform(6, 20))
        grow((top[0], top[1], top[2] - rnd.uniform(0.0, 0.5)), (math.cos(a) * math.sin(t), math.sin(a) * math.sin(t), math.cos(t)),
             rnd.uniform(2.1, 2.7), rnd.uniform(0.085, 0.12), 0)
    Vs, Fs, n0 = [], [], 0
    for k, S in segs.items():
        v, f = _tubes(k, S)
        Vs.append(v); Fs.append(f + n0); n0 += len(v)
    nb = sum(len(f) for f in Fs)
    rs = np.random.RandomState(seed)
    T = np.array(tips)
    T = T[rs.rand(len(T)) < min(1.0, 900.0 / len(T))]            # 枝先に残る赤茶の葉
    n = len(T)
    o = T + rs.normal(size=(n, 3)) * 0.08
    a = rs.normal(size=(n, 3)); a *= 0.032 / np.linalg.norm(a, axis=1, keepdims=True)
    b = np.cross(a, rs.normal(size=(n, 3))); b *= 0.016 / np.linalg.norm(b, axis=1, keepdims=True)
    Vs.append(np.stack((o - a, o + b, o + a, o - b), axis=1).reshape(-1, 3))
    Fs.append(n0 + np.arange(4 * n).reshape(-1, 4))
    V, F = np.concatenate(Vs), np.concatenate(Fs)
    V *= H / V[:, 2].max()
    me = bpy.data.meshes.new("tree_bare_%d" % seed)
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32))
    me.materials.append(M._cache["leaf_left"]); me.materials.append(bark)
    me.polygons.foreach_set("material_index", np.concatenate((np.ones(nb, dtype=np.int32), np.zeros(n, dtype=np.int32))))
    me.update(calc_edges=True)
    print("[trees] 葉のない木 %d 面(枝先 %d、幅 %.1f m)" % (len(F), len(tips), V[:, 0].max() - V[:, 0].min()))
    return me


_PAIR = {}


def keyaki_pair(c, name, x, y, z, h, rnd, w=1.0, far=False):
    """同じ場所に、冬の葉のない木と夏の葉のある木を置く。描くときの季節で片方だけにする(sky.set_season)。"""
    _materials()
    if not _PAIR:
        _PAIR["winter"] = [_bare(31 + k, M._cache["bark"]) for k in range(3)]
        _PAIR["winter_far"] = [_bare(51 + k, M._cache["bark_far"], 0.011, 5, 0.0) for k in range(4)]       # 遠くの木: 枝先を太めにして、細かい枝の霞を出す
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
# 写真で場所のわかる木 (x, y, 高さ, 樹冠の幅の倍率)。写真 06 の左の木は、葉の右の縁と上の端を K06 のカメラで合わせた(±0.7 m)
PHOTO_TREES = [(-36.8, 102.9, 10.6, 1.06), (-31.0, 107.0, 9.5, 1.0),
               # 北の道ぞいの林(空中写真の位置、高さは影の長さから。写真 06 では手前の白い屋根の建物がまだなく、林がよく見える)
               (195.0, 64.0, 12.5, 0.8), (188.0, 54.0, 12.5, 0.75), (180.0, 44.0, 11.5, 0.8), (203.0, 74.0, 12.5, 0.8), (208.0, 86.0, 12.5, 0.8), (212.0, 97.0, 12.5, 0.8)]
# 南西の外の林(写真 SSs。向きと上の端は写真のとおり、奥行は空中写真の木の列に合わせた推定)
SW_TREES = [(-142.1, 95.4, 15.7, 0.72, "keyaki"), (-142.5, 105.8, 16.4, 0.7, "broad"), (-142.5, 132.0, 24.2, 0.96, "meta"), (-136.9, 138.7, 18.8, 0.72, "keyaki"),
            (-133.5, 144.7, 19.5, 0.8, "conifer"), (-131.3, 150.2, 19.5, 0.72, "keyaki"), (-127.4, 138.8, 20.8, 0.8, "meta"), (-127.2, 151.1, 19.2, 0.8, "conifer"),
            (-122.5, 141.7, 23.5, 0.8, "meta"), (-121.7, 157.0, 18.7, 0.72, "keyaki"), (-117.0, 147.6, 19.3, 0.72, "keyaki"), (-113.3, 153.1, 19.1, 0.72, "keyaki"),
            (-108.5, 145.6, 20.9, 0.72, "keyaki"), (-103.7, 154.0, 20.8, 0.8, "meta"), (-100.9, 146.1, 19.6, 0.8, "meta"), (-98.8, 152.2, 19.3, 0.72, "keyaki"),
            (-93.6, 146.4, 19.7, 0.72, "keyaki"), (-89.2, 150.4, 18.7, 0.72, "keyaki")]
CLEAR = [(44.0, 74.0, -178.0, -88.0), (-146.0, -126.0, -185.0, -100.0), (-48.0, -26.0, 94.0, 109.0), (-170.0, -94.0, 100.0, 164.0)]                 # この四角の中は写真の木だけにする


def _materials():
    if "foliage" not in M._cache:
        s = M.srgb
        M._cache["foliage"] = _foliage("foliage", [(0.0, s(30, 38, 22)), (0.35, s(44, 54, 28)), (0.7, s(62, 72, 36)), (0.93, s(88, 94, 48)), (1.0, s(116, 108, 60))], s(84, 96, 36))
        M._cache["foliage2"] = _foliage("foliage2", [(0.0, s(44, 58, 28)), (0.4, s(68, 84, 38)), (0.75, s(92, 104, 48)), (1.0, s(128, 122, 60))], s(110, 124, 48), winter=s(142, 120, 108))
        M._cache["foliage3"] = _foliage("foliage3", [(0.0, s(24, 42, 26)), (0.5, s(38, 62, 36)), (1.0, s(60, 84, 46))], s(80, 110, 50))
        M._cache["foliage4"] = _foliage("foliage4", [(0.0, s(40, 58, 26)), (0.5, s(66, 88, 40)), (1.0, s(98, 112, 56))], s(110, 124, 48), winter=s(154, 104, 96))
        M._cache["foliage_core"] = M._principled("foliage_core", s(24, 34, 18), rough=0.95)
        M._cache["foliage_core4"] = M._principled("foliage_core4", s(88, 64, 56), rough=0.95)     # 冬に葉の色が変わる木の芯
        M._cache["leaf_left"] = M._principled("leaf_left", s(128, 74, 58), rough=0.8)
        M._cache["bark_far"] = M._principled("bark_far", s(112, 92, 86), rough=0.9)
        M._cache["bark"] = M._principled("bark", s(74, 64, 56), rough=0.9)


def build_trees(pts, heights, c):
    """pts: [(x, y, kind)]、heights: 各木の高さ。"""
    _materials()
    leaf = {"broad": "foliage", "keyaki": "foliage2", "conifer": "foliage3", "meta": "foliage4"}
    protos = {k: [_proto(k, 100 * i + j + 7, M._cache[leaf[k]], M._cache["bark"]) for j in range(VARIANTS)] for i, k in enumerate(SHAPES)}
    rnd = random.Random(2718)
    items = [(x, y, kind, h, 1.0) for (x, y, kind), h in zip(pts, heights) if not any(a <= x <= b and p <= y <= q for (a, b, p, q) in CLEAR)]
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
        ob = bpy.data.objects.new("tree_%04d" % idx, protos[sel][rnd.randrange(VARIANTS)])
        s = h / H0
        f = w * (rnd.uniform(0.88, 1.12) if kind != "photo" else 1.0)
        ob.scale = (s * f, s * f * (rnd.uniform(0.92, 1.08) if kind != "photo" else 1.0), s)
        ob.rotation_euler = (0, 0, rnd.uniform(0, 2 * math.pi))
        ob.location = (x, y, terrain.gz(x, y) - 0.05)
        c.objects.link(ob)
    print("[trees] 木 %d 本(原型 %d、原型の面 計 %d)" % (len(items), sum(len(v) for v in protos.values()), sum(len(m.polygons) for v in protos.values() for m in v)))
