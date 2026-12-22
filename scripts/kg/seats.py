"""⑤座席: 1 脚の形を点の上に並べる。色ごと・スタンドごとに点の集まりを分ける。

並べ方: 縦通路・折れ目・出入口の間を 1 つのかたまりとして、席の幅で割って真ん中に寄せる(写真 SS1・K01 を真正面に直した画像と、席の列が
ぴったり合うことを確かめた。tools/blocks.py)。
色(10 回目): 紺・青・水色・白。写真 15 枚のカメラを 1 度に解いたことで席 1 脚ずつの位置が写真と合うようになったので、
1 席ずつ写真から読んだ(tools/read_seats.py → config/seat_colors.json)。読めなかった席は、段ごとの割合で埋める。
南スタンドは正面からの写真がないので、北の色を同じ位置に使う(推定)。
バックスタンドの文字(下段 KUMAGAYA、上段 SAITAMA)は、写真から 1 席ずつ読んだ 12 席 × 6 段の升目(GLYPHS)。文字の中の地と上下 1 段に白は置かない。
"""
import json
import math
import os
import random

import bpy
from mathutils import Vector

from . import config, layout, materials as M
from .util import MB, coll, merge_by_distance

COLORS = ("navy", "blue", "sky", "white")

# 文字は 1 ブロック(縦通路の間の 12 席)× 6 段の升目。上の行が一番上の段、# が白い席。
# 2025-08-16 の写真(Kenkinau、CC BY-SA 4.0)を原寸で、ブロックごとに通路の線と段の向きで真っすぐに直し、
# 1 席ずつ読んだ(tools/trace_letters.py)。縦の線は 2 席、横の線は 1 段、斜めは 1 段に 1 席ずつずれる階段。
# 角は 1 席ずつ欠いて丸める(G・U・S)。A は 3 回、M は 2 回出てくるので、近くて読みやすい方に合わせた。
# Y は遠くて少し傾いて写るので、傾きを戻して左右をそろえた(推定を含む)。
GLYPHS = {
    "K": [".##.......##",
          ".##.....##..",
          ".##...##....",
          ".#####.##...",
          ".##......##.",
          ".##........#"],
    "U": ["##........##",
          "##........##",
          "##........##",
          "##........##",
          ".##......##.",
          "...######..."],
    "M": ["##........##",
          "###......###",
          "####....####",
          "##.##..##.##",
          "##..####..##",
          "##...##...##"],
    "A": [".....##.....",
          "....####....",
          "...##..##...",
          "..##....##..",
          ".##########.",
          "##........##"],
    "G": ["..########..",
          "##........##",
          "##..........",
          "##......####",
          "##........##",
          "..########.."],
    "Y": ["##........##",
          ".##......##.",
          "..##....##..",
          "....####....",
          ".....##.....",
          ".....##....."],
    "S": ["..#######...",
          "##.......##.",
          "..####......",
          "......###...",
          "##.......##.",
          "..#######..."],
    "I": [".....##.....",
          ".....##.....",
          ".....##.....",
          ".....##.....",
          ".....##.....",
          ".....##....."],
    "T": ["############",
          ".....##.....",
          ".....##.....",
          ".....##.....",
          ".....##.....",
          ".....##....."],
}
L_COLS = 12        # 1 ブロックの席の数。文字は通路から通路までいっぱいに使う
L_MARGIN = 1       # 文字の上下の段には白を置かない(白い字に白がくっつくと字の形が崩れる。本人の指摘 2026-12-15)
VIP_PITCH = 0.53
EXTRA = {"main_upper": "upper_list", "main_terrace": "terrace_list"}   # メインスタンドの上の階と、貴賓室の前の席(main.py)


def _stand_of(name):
    """席の一覧の名前 → 局所座標のスタンドの名前。"""
    return "east" if name in EXTRA else name


def _at(L, u):
    """折れ線 [(u, d)] の u での d(端の外は延長)。"""
    k = 0
    while k < len(L) - 2 and u > L[k + 1][0]:
        k += 1
    (u0, d0), (u1, d1) = L[k], L[k + 1]
    return d0 + (d1 - d0) * (u - u0) / (u1 - u0)


def seat_list(name):
    """スタンドの席の一覧 [dict(seg, row, blk, col, n, u, d, z, vip)](局所座標)。u は席の中心、d は段の後ろの縁、z は踏み面。
    blk は段の中での左からのかたまりの番号、col はその中の左からの番号。"""
    if name in EXTRA:
        from . import main
        return getattr(main, EXTRA[name])()
    st = layout.stand(name)
    T = layout.treads(st)
    fold = layout.folds(st)
    fw = st["aisle_w"] / 2
    pitch = st["pitch"]
    P = config.load()["press_box"]
    dmax = layout.reach(st)
    top = max(t["row"] for t in T if t["kind"] == "row" and t["seg"] > layout.cross_seg(st))
    line = layout.seat_line(name)
    out = []
    for t in T:
        if t["kind"] != "row" or t["d1"] > dmax + 1e-6:
            continue
        d = t["d1"]
        a, b = layout.u_range(st, d - 0.05)
        a1, b1 = layout.u_range(st, d - 0.35)
        a, b = max(a, a1), min(b, b1)
        if b - a < 1.2:
            continue
        if line:                                                     # 後ろの縁の前の通り道には席を置かない
            ok = [u for u in (a + (b - a) * i / 400 for i in range(401)) if _at(line, u) > d - 0.05]
            if not ok:
                continue
            a, b = max(a, ok[0]), min(b, ok[-1])
        cuts = [(a - 1, a + (fw + 0.04 if fold[0] else 0.12)), (b - (fw + 0.04 if fold[1] else 0.12), b + 1)]
        cuts += [(u - w / 2, u + w / 2) for u, w in layout.aisles(st, t["seg"])] + layout.win_cuts(st, t)
        for v in layout.voms(st):
            if v["d0"] - 1e-6 <= t["d0"] < v["d1"] - 1e-6:
                cuts.append((v["u0"] - v["t"] - 0.03, v["u1"] + v["t"] + 0.03))
        if st.get("deck") and t["seg"] == 1:
            y = st["deck"]["side_y"] + 0.05
            cuts.append((-y, y))
        if st.get("pit") and st["_k"] is None and t["d0"] < st["pit"]["d"] - 1e-6:
            cuts += [(-200, -st["pit"]["u0"] + 0.02), (st["pit"]["u0"] - 0.02, 200)]
        if st.get("tunnel") and st["_k"] is None and t["d0"] < st["tunnel"]["d"]:
            cuts.append((st["tunnel"]["u"][0] - 0.33, st["tunnel"]["u"][1] + 0.33))
        if name == "west":                                           # 記者席の箱の下
            cuts += [(x0, x1) for x0, x1, y in P["seat_cuts"] if st["wall"] + d > y]
        vip = st.get("vip") if t["seg"] > layout.cross_seg(st) else None
        if vip:
            cuts.append((-7.45, 7.45))
        k = 0
        for (x0, x1) in layout.subtract(a, b, cuts):
            n = int((x1 - x0 + 0.02) // pitch)
            if n <= 0:
                continue
            off = (x0 + x1) / 2 - (n - 1) * pitch / 2
            for i in range(n):
                out.append(dict(seg=t["seg"], row=t["row"], blk=k, col=i, n=n, u=off + i * pitch, d=d, z=t["z"], vip=False))
            k += 1
        if vip:                                                     # 中央の貴賓席(世界座標の X = −u)
            for (x0, x1, skip) in vip["blocks"]:
                if t["row"] > top - skip:
                    continue
                n = int(round((x1 - x0) / VIP_PITCH))
                p = (x1 - x0) / n
                for i in range(n):
                    out.append(dict(seg=t["seg"], row=t["row"], blk=k, col=i, n=n, u=-x1 + (i + 0.5) * p, d=d, z=t["z"], vip=True))
                k += 1
    return out


def _letter_mask(name, st):
    """バックスタンドの文字の一覧。文字ごとに、段の範囲・ブロックの中心の u・字の升目。斜体にはしない(本物はまっすぐ)。"""
    L = config.load()["seats"].get("letters", {}).get(name)
    out = []
    for w in L or []:
        A = sorted(layout.aisle_us(st))
        centers = [(p + q) / 2 for p, q in zip(A, A[1:])]
        n = len(w["word"])
        for i, ch in enumerate(w["word"]):
            uc = w["x_center"] + (i - (n - 1) / 2) * w["spacing"]
            uc = min(centers, key=lambda c: abs(c - uc))            # 通路の間のブロックの真ん中にそろえる
            out.append(dict(seg=w["seg"], r0=w["rows"][0], r1=w["rows"][1], uc=uc, glyph=GLYPHS[ch]))
    return out


def _in_letter(mask, s, pitch):
    """席 s が文字の白なら True、文字のブロックの中の地なら False、その上下 L_MARGIN 段なら "margin"、文字の外なら None。"""
    for m in mask:
        if s["seg"] != m["seg"] or not (m["r0"] - L_MARGIN <= s["row"] < m["r1"] + L_MARGIN):
            continue
        c = (s["u"] - m["uc"]) / pitch + (L_COLS - 1) / 2           # 0 〜 11 が席の列(左が u の小さい側)
        if not (-0.5 <= c < L_COLS - 0.5):
            continue
        r = (m["r1"] - 1) - s["row"]                                # 升目の上の行が一番上の段
        if 0 <= r < len(m["glyph"]):
            return m["glyph"][r][int(round(c))] == "#"
        return "margin"
    return None


GRAD = {  # 読めなかった席を埋める割合(紺・青・水色・白)。段の割合 f(0=その層の最前、1=最上段)ごと。写真 SS1・K01・SE2 を真正面に直して数えた目安
    "lower": ((0.0, (0.75, 0.25, 0.00, 0.0)), (0.7, (0.55, 0.42, 0.03, 0.0)), (1.0, (0.15, 0.65, 0.20, 0.0))),
    "deck": ((0.0, (0.0, 0.0, 0.13, 0.87)), (1.0, (0.0, 0.0, 0.13, 0.87))),
    "upper": ((0.0, (0.05, 0.55, 0.40, 0.0)), (0.45, (0.0, 0.30, 0.68, 0.02)), (0.6, (0.0, 0.15, 0.70, 0.15)), (1.0, (0.0, 0.03, 0.17, 0.80))),
}


def _mix(tier, f):
    G = GRAD[tier]
    for (f0, w0), (f1, w1) in zip(G, G[1:]):
        if f <= f1:
            t = (f - f0) / (f1 - f0)
            return [a + (b - a) * t for a, b in zip(w0, w1)]
    return list(G[-1][1])


def _pick(v, w):
    r = v * sum(w)
    for c, x in zip(COLORS, w):
        r -= x
        if r <= 0:
            return c
    return COLORS[-1]


def _read_colors():
    p = os.path.join(config.ROOT, "config", "seat_colors.json")
    return json.load(open(p)) if os.path.exists(p) else {}


CH = {"n": "navy", "b": "blue", "s": "sky", "w": "white"}


def seat_points(name):
    """[(席, 色)]。色は config/seat_colors.json(スタンド → "seg/row/blk" → 列ごとの文字、? は読めなかった席)。"""
    st = layout.stand(_stand_of(name))
    S = seat_list(name)
    D = _read_colors()
    tab = D.get(name) or D.get(name.replace("south", "north").replace("_c0", "_c1"), {})
    mirror = name not in D and "_c" in name                         # 南の角は北の角の鏡
    mask = _letter_mask(name, st)
    cs = layout.cross_seg(st)
    nrow = {}
    for s in S:
        nrow[s["seg"]] = max(nrow.get(s["seg"], 1), s["row"])
    rng = random.Random(sum(map(ord, name)) + 7)
    out = []
    for s in S:
        v = rng.random()
        if s["vip"]:
            out.append((s, "vip"))
            continue
        tier = "deck" if name in EXTRA else ("lower" if s["seg"] < cs else "upper")
        w = _mix(tier, s["row"] / nrow[s["seg"]])
        key = "%d/%d/%d" % (s["seg"], s["row"], s["blk"])
        row = tab.get(key, "")
        if name.startswith("south") and "_c" not in name and name not in D:
            row = _by_u(tab, S, s)
        ch = row[s["col"]] if s["col"] < len(row) else "?"
        if mirror and row:
            nb = max(q["blk"] for q in S if q["seg"] == s["seg"] and q["row"] == s["row"])
            r2 = tab.get("%d/%d/%d" % (s["seg"], s["row"], nb - s["blk"]), "")
            k = len(r2) - 1 - s["col"]
            ch = r2[k] if 0 <= k < len(r2) else "?"
        col = CH.get(ch) or _pick(v, w)
        lt = _in_letter(mask, s, st["pitch"]) if mask else None
        if lt is True:
            col = "white"
        elif lt is not None and col == "white":
            col = "blue" if tier == "lower" else "sky"
        out.append((s, col))
    return out


_north_u = {}


def _by_u(tab, S, s):
    """南のまっすぐな部分: 北の同じ段の、同じ u に近い席の色を使う(下段の台の所で、かたまりの番号が違うため)。"""
    if not _north_u:
        for q in seat_list("north"):
            r = tab.get("%d/%d/%d" % (q["seg"], q["row"], q["blk"]), "")
            if q["col"] < len(r):
                _north_u.setdefault((q["seg"], q["row"]), []).append((q["u"], r[q["col"]]))
    L = _north_u.get((s["seg"], s["row"]))
    if not L:
        return ""
    u, ch = min(L, key=lambda p: abs(p[0] - s["u"]))
    return ("?" * s["col"]) + (ch if abs(u - s["u"]) < 0.3 else "?")


def _lerp(P, z):
    """[(z, y)](z の小さい順)から z での y。"""
    for (z0, y0), (z1, y1) in zip(P, P[1:]):
        if z <= z1:
            return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
    return P[-1][1]


def _seat_mesh(name, shell, pan):
    """たたんだ座席 1 脚(前は -Y、原点は段の後ろの縁の床。幅は 0.45 m 間隔のとき)。形は写真 K08 の寄り(前と後ろの両方)から:
    ゆるく反った背(上の縁は後ろへ丸く返る、隣とほぼすき間なし)、裏の真ん中に黒い輪の飲み物入れ、上の縁の裏に小さい楕円の札、
    下の片側に黒い覆い。前にたたんだ座面は、上がまっすぐで角が丸く、下が U 字に細まる。上の真ん中に白い丸い札。"""
    mb = MB()
    blk, tag = M.get("cup_black"), M.get("seat_tag")
    F = [(0.29, -0.142), (0.38, -0.127), (0.47, -0.107), (0.56, -0.083), (0.65, -0.057), (0.73, -0.033), (0.785, -0.015)]      # 前の面 (z, y)
    lip = [(0.806, -0.003), (0.8145, 0.010), (0.809, 0.024), (0.795, 0.031)]
    rear = [(z, y + 0.020) for z, y in F]
    nx = 10

    def pt(s, z, y):
        hw = 0.196 + 0.0215 * min(1.0, max(0.0, (z - 0.29) / 0.22)) ** 0.7
        r = 0.036
        q = (z - (0.8145 - r)) / r
        if q > 0:
            hw -= r * (1 - math.sqrt(max(0.0, 1 - min(1.0, q) ** 2)))
        return (s * hw, y + 0.036 * (1 - s * s) * (0.35 + 0.65 * (z - 0.29) / 0.52), z)
    P = F + lip + rear[::-1]
    for i in range(nx):
        s0, s1 = -1 + 2 * i / nx, -1 + 2 * (i + 1) / nx
        for (z0, y0), (z1, y1) in zip(P, P[1:]):
            mb.face((pt(s0, z0, y0), pt(s1, z0, y0), pt(s1, z1, y1), pt(s0, z1, y1)), shell)
        mb.face((pt(s0, *rear[0]), pt(s1, *rear[0]), pt(s1, *F[0]), pt(s0, *F[0])), shell)
    for s in (-1, 1):                                               # 左右の切り口
        for k in range(len(F) - 1):
            q = (pt(s, *F[k]), pt(s, *rear[k]), pt(s, *rear[k + 1]), pt(s, *F[k + 1]))
            mb.face(q if s > 0 else q[::-1], shell)
        q = [pt(s, *F[-1])] + [pt(s, *rear[-1])] + [pt(s, *p) for p in lip[::-1]]
        mb.face(q if s > 0 else q[::-1], shell)
    # たたんだ座面。v は下 0 〜 上 1
    def half(v):
        if v < 0.32:
            return 0.075 + 0.108 * math.sqrt(max(0.0, 1 - ((0.32 - v) / 0.32) ** 2.2))
        return 0.183 - 0.017 * (v - 0.32) / 0.68
    V = [0.0, 0.03, 0.09, 0.18, 0.32, 0.55, 0.80, 0.91, 0.965, 1.0]
    C = [0, 0, 0, 0, 0, 0, 0, 0.004, 0.014, 0.036]                  # 上の角の丸み
    out = [(half(v) - c, v) for v, c in zip(V, C)]
    ring = out + [(-x, v) for x, v in out[::-1]]

    def pp(x, v, inset, off):
        x -= math.copysign(min(inset, abs(x)), x)
        v = v + (0.5 - v) * 2 * inset / 0.41 if abs(v - 0.5) > 0.3 else v
        return (x, -0.150 - 0.052 * v + off, 0.285 + 0.395 * v)
    R = [[pp(x, v, i, o) for x, v in ring] for i, o in ((0.004, 0.022), (0.0, 0.006), (0.0, -0.010), (0.010, -0.021), (0.022, -0.023), (0.040, -0.017))]
    m = len(ring)
    for A, B in zip(R, R[1:]):
        for k in range(m):
            k2 = (k + 1) % m
            mb.face((A[k], A[k2], B[k2], B[k])[::-1], pan)
    n = len(out)
    for L, f in ((R[-1], 1), (R[0], -1)):
        for k in range(n - 1):
            q = (L[k], L[k + 1], L[m - 2 - k], L[m - 1 - k])
            mb.face(q[::f], pan)

    def disc(cx, cy, cz, rx, rz, ny, tilt, mat, k=12):
        q = [(cx + rx * math.cos(2 * math.pi * i / k), cy + tilt * rz * math.sin(2 * math.pi * i / k), cz + rz * math.sin(2 * math.pi * i / k)) for i in range(k)]
        mb.face(q if ny < 0 else q[::-1], mat)
    zt = 0.285 + 0.395 * 0.925
    disc(0.0, -0.150 - 0.052 * 0.925 - 0.0245, zt, 0.0135, 0.0135, -1, -0.127, tag)
    disc(0.0, _lerp(rear, 0.772) + 0.036 * 0.97 + 0.0035, 0.772, 0.027, 0.0095, 1, 0.33, tag)
    # 黒い金具: 座面の両脇の低い腕、背の裏の片側の覆い、下の受け
    for sg in (-1, 1):
        mb.face([(sg * 0.208 + e, y, z) for y, z in ((-0.06, 0.24), (-0.165, 0.24), (-0.175, 0.29), (-0.10, 0.40), (-0.06, 0.40))], blk) if (e := -0.011) else None
        mb.bar((sg * 0.208, -0.165, 0.26), (sg * 0.208, -0.09, 0.39), 0.024, 0.05, blk)
    mb.box(-0.15, 0.15, -0.105, -0.06, 0.20, 0.31, blk)
    zz = [0.26, 0.34, 0.45, 0.55]
    for z0, z1 in zip(zz, zz[1:]):
        y0, y1 = [_lerp(rear, max(z, 0.29)) + 0.018 for z in (z0, z1)]
        x0, x1 = [-0.115 - 0.02 * (z - 0.26) / 0.29 for z in (z0, z1)]
        mb.face(((-0.223, y0, z0), (x0, y0 + 0.008, z0), (x1, y1 + 0.008, z1), (-0.223, y1, z1))[::-1], blk)
        mb.face(((x0, y0 + 0.008, z0), (x0, y0 - 0.02, z0), (x1, y1 - 0.02, z1), (x1, y1 + 0.008, z1))[::-1], blk)
    # 飲み物入れの輪(向こうが透ける)
    cx, cy, k = -0.012, _lerp(rear, 0.60) + 0.036 * 0.75 + 0.058, 14
    for i in range(k):
        a0, a1 = 2 * math.pi * i / k, 2 * math.pi * (i + 1) / k
        g = lambda a, r, z: (cx + r * math.cos(a), cy + r * math.sin(a), z)
        (zb, ro0, ri0), (zu, ro1, ri1) = (0.572, 0.040, 0.034), (0.628, 0.047, 0.041)
        mb.face((g(a0, ro0, zb), g(a1, ro0, zb), g(a1, ro1, zu), g(a0, ro1, zu)), blk)
        mb.face((g(a0, ri0, zb), g(a1, ri0, zb), g(a1, ri1, zu), g(a0, ri1, zu))[::-1], blk)
        mb.face((g(a0, ro1, zu), g(a1, ro1, zu), g(a1, ri1, zu), g(a0, ri1, zu)), blk)
        mb.face((g(a0, ro0, zb), g(a1, ro0, zb), g(a1, ri0, zb), g(a0, ri0, zb))[::-1], blk)
    mb.box(cx - 0.03, cx + 0.03, cy - 0.060, cy - 0.036, 0.555, 0.625, blk)
    ob = mb.build(name, coll("seat_proto"), smooth=True)
    merge_by_distance(ob)
    ob.data.set_sharp_from_angle(angle=math.radians(42))
    return ob.data


_SEG7 = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg", "-": "g"}


def _digits(mb, txt, o, eu, h, mat):
    """小さい数字を棒で書く(番号札。o は文字列の真ん中の下、eu は字の進む水平の向き、h は字の高さ)。"""
    w, t = h * 0.5, h * 0.15
    x = -len(txt) * (w + t * 1.6) / 2 + t * 0.8
    P = lambda a, z: (o[0] + eu[0] * a, o[1] + eu[1] * a, o[2] + z)
    for ch in txt:
        for s in _SEG7.get(ch, ""):
            a0, a1, z0, z1 = {"a": (0, w, h - t, h), "g": (0, w, (h - t) / 2, (h + t) / 2), "d": (0, w, 0, t), "f": (0, t, h / 2, h), "b": (w - t, w, h / 2, h), "e": (0, t, 0, h / 2), "c": (w - t, w, 0, h / 2)}[s]
            mb.face((P(x + a0, z0), P(x + a1, z0), P(x + a1, z1), P(x + a0, z1)), mat)
        x += w + t * 1.6


def _rows_hardware(name, S, c):
    """席を留める亜鉛めっきの梁(段ごと)と、列の端の黒い板・白い番号札(写真 EE・SSs)。"""
    mb = MB(layout.xf(_stand_of(name)))
    st, blk, wh = M.get("grey_steel"), M.get("cup_black"), M.get("seat_tag")
    G = {}
    for s in S:
        G.setdefault((s["seg"], s["row"], s["blk"]), []).append(s)
    ink = M.get("black")
    low = max([s["row"] for s in S if s["seg"] <= 1] or [-1]) + 1     # 列の番号は下の段からの通し(写真の札 21〜28)
    pitch = layout.stand(_stand_of(name))["pitch"]
    for (seg, row, blk_no), L in G.items():
        a, b = L[0]["u"] - pitch / 2, L[-1]["u"] + pitch / 2
        d, z = L[0]["d"], L[0]["z"]
        mb.box(a + 0.02, b - 0.02, d - 0.115, d - 0.045, z + 0.20, z + 0.27, st)
        n = max(1, int(round((b - a) / 1.45)))
        for i in range(n + 1):
            u = a + 0.12 + (b - a - 0.24) * i / n
            mb.box(u - 0.02, u + 0.02, d - 0.10, d, z + 0.12, z + 0.22, st)
        # 端の黒い腕(写真 K08 の寄り): 背の下から前の下へ折れ、先の足に白っぽい番号札(幅 0.075、高さ 0.09)
        for u, sg in ((a + 0.012, -1), (b - 0.012, 1)):
            q = [(d - 0.035, z + 0.52), (d - 0.095, z + 0.52), (d - 0.115, z + 0.36), (d - 0.20, z + 0.31), (d - 0.235, z + 0.27), (d - 0.235, z + 0.10), (d - 0.13, z + 0.10), (d - 0.12, z + 0.24), (d - 0.05, z + 0.30)]
            parts = (q[0:3] + q[8:9], [q[2], q[3], q[7], q[8]], [q[3], q[4], q[5], q[6], q[7]])
            for r in parts:
                for e in (-0.012, 0.012):
                    f = [(u + e, y_, z_) for y_, z_ in r]
                    mb.face(f if e > 0 else f[::-1], blk)
            e = u + sg * 0.0125
            t = [(e, d - 0.225, z + 0.125), (e, d - 0.145, z + 0.125), (e, d - 0.145, z + 0.215), (e, d - 0.225, z + 0.215)]
            mb.face(t if sg > 0 else t[::-1], wh)
            r = row + 1 + (low if seg > 1 else 0)
            for txt, z_, h in (("%d" % (201 + blk_no), 0.193, 0.014), ("%d" % r, 0.158, 0.026), ("1-%d" % len(L), 0.134, 0.014)):
                _digits(mb, txt, (e + sg * 0.0006, d - 0.185, z + z_), (0.0, float(sg)), h, ink)
    if not mb.empty():
        mb.build("seat_hw_" + name, c)


def build():
    c = coll("seats")
    sh = {k: M.get("kseat_" + k) for k in COLORS}
    meshes = {k: _seat_mesh("seat_" + k, sh[k], sh[k]) for k in COLORS}
    meshes["vip"] = _seat_mesh("seat_vip", sh["white"], sh["blue"])
    proto = bpy.data.collections["seat_proto"]
    proto.hide_render = True
    proto.hide_viewport = True
    total = 0
    sets = []
    dump = []
    for n in layout.names() + list(EXTRA):
        P = seat_points(n)
        sets.append((n, [(s["u"], s["d"], s["z"], col) for s, col in P], layout.xf(_stand_of(n))))
        _rows_hardware(n, [s for s, _ in P], c)
        for s, _ in P:
            dump.append((n, s))
    for name, pts, xf in sets:
        total += len(pts)
        groups = {}
        for p in pts:
            groups.setdefault(p[3], []).append(p[:3])
        print("[seats] %-10s %5d 席(%s)" % (name, len(pts), "、".join("%s %d" % (k, len(v)) for k, v in groups.items())))
        for col, plist in groups.items():
            me = bpy.data.meshes.new("seatpts_%s_%s" % (name, col))
            me.from_pydata(plist, [], [])
            ob = bpy.data.objects.new(me.name, me)
            ob.matrix_world = xf
            c.objects.link(ob)
            ob.instance_type = "VERTS"
            child = bpy.data.objects.new("seat_%s_%s" % (name, col), meshes[col])
            c.objects.link(child)
            child.parent = ob
            child.scale.x = layout.stand(_stand_of(name))["pitch"] / 0.45
    print("[seats] 合計 %d 席(公式 約 24,000、コトブキ 23,706)" % total)
    _dump(dump)


def _dump(rows):
    """1 席ずつの世界座標を build/seatlist.json に書く(tools/read_seats.py が写真の色を読むのに使う)。
    f は席の前の面の真ん中、t は背の上の縁の真ん中、w は席の右の向き。"""
    out = {}
    for name, s in rows:
        if s["vip"]:
            continue
        xf = layout.xf(_stand_of(name))
        f = xf @ Vector((s["u"], s["d"] - 0.12, s["z"] + 0.60))
        w = xf.to_3x3() @ Vector((1, 0, 0))
        out.setdefault(name, []).append([s["seg"], s["row"], s["blk"], s["col"], s["n"], round(f.x, 3), round(f.y, 3), round(f.z, 3), round(w.x, 4), round(w.y, 4)])
    d = os.path.join(config.ROOT, "build")
    os.makedirs(d, exist_ok=True)
    json.dump(out, open(os.path.join(d, "seatlist.json"), "w"))
