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
    stretch = bool(st.get("fold_gap"))
    dmax = layout.reach(st)
    top = max(t["row"] for t in T if t["kind"] == "row" and t["seg"] > layout.cross_seg(st))
    line = layout.seat_line(name)
    lastrow = [t for t in T if t["kind"] == "row"][-1]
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
        push = 0.0
        if line and st.get("top_row") and t["seg"] > layout.cross_seg(st):   # いちばん外の面は、最後の列が後ろの壁のすぐ前(写真 SSs・K25)
            if t["row"] > st["top_row"]:
                continue
            if t["row"] == st["top_row"]:
                push = max(0.0, d - min(_at(line, a + 1.4), _at(line, b - 1.4)) - 0.8)
        elif line:                                                   # 後ろの縁の前の通り道には席を置かない
            ok = [u for u in (a + (b - a) * i / 400 for i in range(401)) if _at(line, u) > d - 0.05]
            if not ok:
                continue
            a, b = max(a, ok[0]), min(b, ok[-1])
        g0, g1 = layout.fold_gap(st, t["seg"])
        if st.get("pit") and st["_k"] is None and t["seg"] == 1 and t["row"] == 2:      # カップ入れの壁の裏の段は 8 席(写真 WS・K07)
            g0 = g1 = -0.04
        cuts = [(a - 1, a + (g0 if fold[0] or stretch else 0.12)), (b - (g1 if fold[1] or stretch else 0.12), b + 1)]
        cuts += [(u - w / 2, u + w / 2) for u, w in layout.aisles(st, t["seg"])] + layout.win_cuts(st, t)
        for v in layout.voms(st):
            if v["d0"] - 1e-6 <= t["d0"] < v["d1"] - 1e-6:
                cuts.append((v["u0"] - v["t"] - 0.03, v["u1"] + v["t"] + 0.03))
        if st.get("deck") and t["seg"] == 1:
            y = st["deck"]["side_y"] + 0.05
            cuts.append((-y, y))
        if st.get("pit") and st["_k"] is None and t["d0"] < st["pit"]["d"] - 1e-6:
            cuts += [(-200, -st["pit"]["end"] + 0.02), (st["pit"]["end"] - 0.02, 200)]
        if st.get("pit") and st["_k"] is not None and t["d0"] < st["pit"]["d_facet"] - 1e-6:
            continue
        if st.get("tunnel") and st["_k"] is None and t["d0"] < st["tunnel"]["d"]:
            cuts.append((st["tunnel"]["u"][0] - 0.33, st["tunnel"]["u"][1] + 0.33))
        if name == "west":                                           # 記者席の箱の下
            cuts += [(x0, x1) for x0, x1, y in P["seat_cuts"] if st["wall"] + d > y]
        vip = st.get("vip") if t["seg"] > layout.cross_seg(st) else None
        if vip:
            cuts.append((-7.45, 7.45))
        dz = st.get("seat_dz", {}).get("lower" if t["seg"] < layout.cross_seg(st) else "upper", 0.0)
        k = 0
        over = st["_k"] is not None and t["seg"] > layout.cross_seg(st)          # 席の端が折れ目を少し越える所(空きが負。写真 K08)
        for (x0, x1) in layout.subtract(a + min(g0, 0.0) if over else a, b - min(g1, 0.0) if over else b, cuts):
            sp, off = pitch, None
            edge = stretch and (st["_k"] is not None or min(x0 - a, b - x1) < 1.6)       # 折れ目に接するかたまり
            if edge and t["seg"] > layout.cross_seg(st):                  # 上の段: 間隔は 0.45 m のまま。どのかたまりもスタンドの真ん中に近い側でそろい、外の側が段ごとにふぞろい(写真 K08)
                n = int((x1 - x0 + 0.2) // pitch)
                left = st["_k"] == 1 if st["_k"] is not None else x1 > b - 1.6
                off = x0 + pitch / 2 if left else x1 - (n - 0.5) * pitch
                mn = st["fold_gap"].get("upper_fill") if st["_k"] is not None else None
                mn = mn[st["_i"]][0 if ((x0 + x1) / 2 > (a + b) / 2) != left else 1] if mn else None      # 角の面: 通路の縁から折れ目まで均等に(写真 K08)
                if mn:
                    n = max(1, int((x1 - x0) / mn + 1e-6))
                    sp = (x1 - x0) / n
                    off = x0 + sp / 2
            elif edge:                                                    # 下の段: 間隔を 0.44〜0.48 m に変えて端まで詰める(写真 WS)
                n = int((x1 - x0 + (0.02 if st["_i"] == 1 else 0.13)) // pitch)     # いちばん外の面は 0.45 m を下回らない(写真 K07 の 8 列)
                sp = (x1 - x0) / max(n, 1)
            else:
                n = int((x1 - x0 + 0.02) // pitch)
            if n <= 0 or (stretch and n < 3 and (st["_k"] is None or t["row"] < 3)):      # 角の先の半端な所には置かない(写真 SSs)
                continue
            off = (x0 + x1) / 2 - (n - 1) * sp / 2 if off is None else off
            for i in range(n):
                out.append(dict(seg=t["seg"], row=t["row"], blk=k, col=i, n=n, u=off + i * sp, d=d - push, z=t["z"] + dz, dz=dz, rise=t["riser"], last=t is lastrow, vip=False))
            k += 1
        if vip:                                                     # 中央の貴賓席(世界座標の X = −u)
            for (x0, x1, skip) in vip["blocks"]:
                if t["row"] > top - skip:
                    continue
                n = int(round((x1 - x0) / VIP_PITCH))
                p = (x1 - x0) / n
                for i in range(n):
                    out.append(dict(seg=t["seg"], row=t["row"], blk=k, col=i, n=n, u=-x1 + (i + 0.5) * p, d=d, z=t["z"], rise=t["riser"], last=False, vip=True))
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
    """[(席, 色)]。色は config/seat_colors.json(スタンド → "seg/row/blk" → 列ごとの文字。大文字は隠れて読めず、同じ段の割合から補った席)。作るのは tools/read_seats.py。"""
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
        col = CH.get(ch.lower()) or _pick(v, w)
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


# 席の形。写真 4 枚(SE2・SS2・SS1・K08)の席 15 脚の角・札・輪・下の端を、解いたカメラからまとめて解いた(tools/seatfit.py。残り 4〜7 画素、およそ 5 mm)。
# 幅は席の間隔 0.45 m のとき。y は背の札からの前後(後ろが +)、z は踏み面から。大きさの物差しは席の間隔 0.45 m。
SEAT_BACK = -0.020                                                  # 背の札は、段の後ろの縁(次の段の角)より 2 cm 前、踏み面から 0.752 m(写真 SS1・SS2・SE2・SSs)
# 背の殻の半分の幅
SHELL_HW = [(0.3554, 0.155), (0.3976, 0.163), (0.4445, 0.17), (0.5382, 0.182), (0.5945, 0.190), (0.6507, 0.201), (0.707, 0.212), (0.7445, 0.2195), (0.8101, 0.2215)]
# バックスタンドの席は、すき間が細いまま下まで続く(写真 K08 の寄り)
SHELL_HW_W = [(0.3554, 0.160), (0.3976, 0.170), (0.4445, 0.180), (0.5382, 0.198), (0.5945, 0.208), (0.6507, 0.2150), (0.707, 0.2190), (0.7445, 0.2205), (0.8101, 0.2215)]
# 殻の後ろの面(真ん中)。下はほぼ垂直、0.75 m から上が約 15 度後ろへ反る
REAR = [(0.3554, -0.0427), (0.3976, -0.0445), (0.4445, -0.0464), (0.5195, -0.0483), (0.5664, -0.0455), (0.6132, -0.037), (0.6601, -0.0258), (0.707, -0.0127), (0.7349, -0.0058)]
# 両脇の前への折れ: 折れ目の位置(幅の割合)、深さ、折れ方の強さ、全体のゆるい反り
FOLD = [(0.3554, 0.6, 0.0225, 1, 0.0037), (0.4445, 0.66, 0.0281, 1, 0.0075), (0.557, 0.76, 0.0319, 1.15, 0.0103), (0.632, 0.6, 0.0272, 1.5, 0.0159), (0.7258, 0.45, 0.0234, 2, 0.0206), (0.8195, 0.45, 0.0225, 2, 0.0225)]
CUP_X, CUP_Y, CUP_Z = -0.159, 0.0050, 0.5982                          # 飲み物入れの輪の縁の中心(後ろから見て右)
CUP_W = (-0.165, -0.0170, 0.6220)                                    # バックスタンドのもの(写真 K08 の 3 か所。浅く、下がすぼまる)
# たたんだ座面の輪郭(半分の幅、z)と、後ろの面・前の面
PAN = [(0, 0.2757), (0.05, 0.2786), (0.09, 0.2889), (0.122, 0.3114), (0.146, 0.3507), (0.162, 0.4023), (0.173, 0.4679), (0.178, 0.5289), (0.1780, 0.5800), (0.1765, 0.6060), (0.1715, 0.6290), (0.1600, 0.6490), (0.1420, 0.6620), (0.1180, 0.6695), (0.0800, 0.6732), (0.0400, 0.6748), (0, 0.6750)]
PAN_BACK = [(0.2757, -0.1617), (0.6747, -0.1711)]
PAN_FRONT = [(0.2757, -0.2367), (0.5382, -0.218), (0.6747, -0.2105)]
# 席と席の間に立つ黒い板の横顔(y, z)
PLATE = [(-0.1080, 0.5600), (-0.0560, 0.5660), (-0.0300, 0.4126), (-0.0360, 0.3520), (-0.1050, 0.3520)]
PLATE_W = [(-0.1000, 0.5520), (-0.0550, 0.5540), (-0.0420, 0.4100), (-0.0450, 0.3800), (-0.0560, 0.3560), (-0.1000, 0.3560)]        # バックスタンド(写真 K08: 殻の脇がそのまま黒い板へ続く。幅 4.5 cm)


def _pan_top(x):
    """座面の輪郭の、横の位置 x での上の高さ。"""
    P = [(a, z) for a, z in PAN if z > 0.53][::-1]                    # x の小さい順
    return _lerp(P, abs(x)) if abs(x) < P[-1][0] else 0.53


def _seat_mesh(name, shell, pan, west=False, cup=True):
    """たたんだ座席 1 脚(前は -Y、原点は段の後ろの縁の床。幅は 0.45 m 間隔のとき)。
    背の殻は両脇が前へ折れ、上の縁は厚く丸い。上の縁の裏に楕円の札。後ろから見て右に黒い輪の飲み物入れ(底はない)、その外に黒い板が立つ。"""
    mb = MB()
    blk, tag, no, fr = M.get("cup_black"), M.get("seat_tag"), M.get("seat_no"), M.get("seat_frame")
    D = SEAT_BACK
    TH = 0.020
    F = [(z, y - TH) for z, y in REAR]
    y9, zb = 0.0, REAR[0][0]
    top = 0.7862
    # 上の縁: 前の面がそのまま後ろへ丸く返り、後ろに幅 4 cm の平らな面(札)。前へは出っぱらない(写真 K08 の寄り)
    lip = [(0.7570, -0.0225), (0.7710, -0.0185), (0.7805, -0.0125), (0.7853, -0.0050), (0.7862, 0.0015), (0.7825, 0.0035),
           (0.7600, 0.0138), (0.7520, 0.0125), (0.7475, 0.0078), (0.7440, 0.0025)]
    fold = [[(f[0], f[k]) for f in FOLD] for k in (1, 2, 3, 4)]

    def pt(i, z, y):
        """i は -7〜7。折れ目と縁に点を合わせる。"""
        ac, dp, pw, cc = (_lerp(f, z) for f in fold)
        k = abs(i)
        a = (0.0, 0.36, 0.7, 1.0)[k] * ac if k <= 3 else ac + (1 - ac) * (0.3, 0.58, 0.82, 1.0)[k - 4]
        hw = _lerp(SHELL_HW_W if west else SHELL_HW, z)
        r = 0.045                                                    # 下の角の丸み
        if z < zb + r:
            hw -= r * (1 - math.sqrt(max(0.0, 1 - ((zb + r - z) / r) ** 2)))
        r = 0.016                                                    # 上の角の丸み
        q = (z - (top - r)) / r
        if q > 0:
            hw -= r * (1 - math.sqrt(max(0.0, 1 - min(1.0, q) ** 2)))
        w = dp * max(0.0, (a - ac) / (1 - ac)) ** pw + cc * a * a
        return (math.copysign(a * hw, i), D + y - w, z)
    def lp(i, z, y):
        """折り返しの点。肩(両端の 2 割)では殻の後ろの面へなじませる。"""
        k = abs(i)
        f = (1.0, 1.0, 1.0, 1.0, 0.92, 0.72, 0.4, 0.12)[k]
        yb = -0.0036 - (0.7435 - z) * 0.2 if z < 0.7435 else min(-0.0036 + (z - 0.7435) * 0.12, y + 0.001)
        return pt(i, z, yb + (y - yb) * f if y > yb else y)
    zs = [zb, zb + 0.004, zb + 0.011, zb + 0.024, zb + 0.045]                       # 下の角の丸みのための細かい刻み
    up = [(z, _lerp(REAR, z)) for z in zs] + [p for p in REAR if p[0] > zb + 0.05]
    P = [(z, y - TH) for z, y in up] + lip + up[::-1]
    n = len(up)
    at = [(lp if n <= k < n + len(lip) else pt) for k in range(len(P))]
    for i in range(-7, 7):
        for k in range(len(P) - 1):
            f0, f1 = at[k], at[k + 1]
            mb.face((f0(i, *P[k]), f0(i + 1, *P[k]), f1(i + 1, *P[k + 1]), f1(i, *P[k + 1])), shell)
        mb.face((pt(i, *up[0]), pt(i + 1, *up[0]), pt(i + 1, *P[0]), pt(i, *P[0])), shell)
    for s in (-7, 7):                                               # 左右の切り口
        for k in range(n - 1):
            q = (pt(s, *P[k]), pt(s, *up[k]), pt(s, *up[k + 1]), pt(s, *P[k + 1]))
            mb.face(q if s > 0 else q[::-1], shell)
        q = [pt(s, *P[n - 1])] + [pt(s, *up[-1])] + [lp(s, *p) for p in lip[::-1]]
        mb.face(q if s > 0 else q[::-1], shell)
    # たたんだ座面(写真 K08): 縁は小さく丸めた角、上の 3 cm だけ帯になって前へ出る(白い丸札はこの帯の右)。その下は浅くくぼんだ平らな面
    zs = [0.2757, 0.2768, 0.2800, 0.2860, 0.2950, 0.3080, 0.3250, 0.3507, 0.40, 0.4679, 0.53, 0.58, 0.60, 0.617, 0.63, 0.6365, 0.6410, 0.6450, 0.6530, 0.6600, 0.6650, 0.6695, 0.6725, 0.6742, 0.6750]
    half = sorted((z, x) for x, z in PAN)
    As = (0.0, 0.3, 0.55, 0.70, 0.80, 0.87, 0.925, 0.965, 0.99, 1.0)

    def pp(a, z, w):
        """a は -1〜1(半分の幅に対する割合)、w は 0=後ろの面、1=前の面。"""
        hw = max(_lerp(half, z), 0.0015)
        x = a * hw
        y0, y1 = _lerp(PAN_BACK, z), _lerp(PAN_FRONT, z)
        bow = 0.014 * (x / 0.18) ** 2
        # 縁からの距離(上は輪郭が横に走るので、z の向きの距離も見る)
        e = min(hw - abs(x), max(0.0, _pan_top(x) - z), (z - 0.2757) * 1.3)
        if w < 0.5:                                                  # 後ろの角の丸み
            r = 0.012
            return (x, D + y0 + bow * 0.3 - (r - math.sqrt(max(0.0, r * r - (r - e) ** 2)) if e < r else 0.0), z)
        r = 0.022                                                    # 前の角の丸み(写真 SSs の寄り: 厚い座ぶとんのように、縁の全体が丸い)
        y = y1 + bow + (r - math.sqrt(max(0.0, r * r - (r - e) ** 2)) if e < r else 0.0)
        g = min(1.0, max(0.0, (0.6450 - 0.10 * abs(x) ** 1.5 - z) / 0.008))      # 帯の下のくぼみ
        y += 0.0135 * g * min(1.0, max(0.0, (hw - abs(x) - 0.003) / 0.014)) * min(1.0, max(0.0, (z - 0.30) / 0.10))
        return (x, D + y, z)
    A2 = [-a for a in As[:0:-1]] + list(As)
    for z0, z1 in zip(zs, zs[1:]):
        for a0, a1 in zip(A2, A2[1:]):
            mb.face((pp(a0, z0, 1), pp(a1, z0, 1), pp(a1, z1, 1), pp(a0, z1, 1)), pan)
            mb.face((pp(a1, z0, 0), pp(a0, z0, 0), pp(a0, z1, 0), pp(a1, z1, 0)), pan)
        for a in (-1.0, 1.0):
            q = (pp(a, z0, 1), pp(a, z0, 0), pp(a, z1, 0), pp(a, z1, 1))
            mb.face(q if a > 0 else q[::-1], pan)
    for z, f in ((zs[0], 1), (zs[-1], -1)):
        for a0, a1 in zip(A2, A2[1:]):
            mb.face((pp(a0, z, 0), pp(a1, z, 0), pp(a1, z, 1), pp(a0, z, 1))[::f], pan)

    def disc(cx, cy, cz, rx, rz, ny, tilt, mat, k=16):
        q = [(cx + rx * math.cos(2 * math.pi * i / k), D + cy + tilt * rz * math.sin(2 * math.pi * i / k), cz + rz * math.sin(2 * math.pi * i / k)) for i in range(k)]
        mb.face(q if ny < 0 else q[::-1], mat)
    disc(0.088, _lerp(PAN_FRONT, 0.6560) + 0.0030, 0.6560, 0.0125, 0.0105, -1, 0.75, tag)
    disc(0.0, 0.0093, 0.7712, 0.033, 0.0105, 1, -0.458, no)
    for sg in (-1, 1):                                              # 座面の脇の黒い鋲
        for z_, x_, y_ in ((0.5336, 0.1786, -0.1908), (0.3957, 0.1615, -0.1852)):
            q = [(sg * x_, D + y_ + 0.0085 * math.cos(a), z_ + 0.0085 * math.sin(a)) for a in [math.pi * i / 4 for i in range(8)]]
            mb.face(q if sg > 0 else q[::-1], blk)
    # 席の間に立つ黒い板(後ろから見て右)と、下の黒い受け金具・ねじ
    _plate(mb, -0.225, 0.016, D, 0.0, PLATE_W if west else PLATE, fr)
    bolt = M.get("stainless")
    for e in (-0.012, 0.012):
        _plate(mb, -0.225 + e, 0.003, D, 0.0, [(-0.222, 0.262), (-0.228, 0.330), (-0.215, 0.392), (-0.198, 0.402), (-0.182, 0.392), (-0.150, 0.330), (-0.140, 0.262)], blk)
        mb.cyl((-0.225 + e, D - 0.218, 0.268), (-0.225 + e, D - 0.229, 0.268), 0.007, bolt, n=6, caps=True)
    for e in (() if west else (-0.010,)):                           # バックスタンドにはない(写真 K08 の列の端)
        mb.box(-0.225 + e - 0.014, -0.225 + e + 0.014, D - 0.090, D - 0.036, 0.262, 0.300, blk)
        mb.cyl((-0.225 + e, D - 0.046, 0.300), (-0.225 + e, D - 0.046, 0.311), 0.008, bolt, n=6, caps=True)
    # 飲み物入れの輪(底がなく、向こうの席の色が見える。後ろへ 8 度下がり、席の側は浅く 3.4 cm、黒い板に近い後ろの側は 7.6 cm まで下がる。写真 SSs の寄り)
    cx, cy, k = CUP_X, D + CUP_Y, 24
    zc = CUP_Z
    if west:
        cx, cy, zc = CUP_W[0], D + CUP_W[1], CUP_W[2]
    tl = math.tan(math.radians(8))
    low = lambda a: zc - 0.034 - 0.042 * max(0.0, math.cos(a - math.radians(140)))
    if west:
        low = lambda a: zc - 0.057
    g = lambda a, r, z: (cx + r * math.cos(a), cy + r * math.sin(a) * (1.0 if math.sin(a) > 0 else 0.86) - (zc - z) * (0.26 if west else 0.10), z - r * math.sin(a) * tl)
    ro0, ri0, ro1, ri1, zu = (0.0330, 0.029, 0.0520, 0.0465, zc) if west else (0.0490, 0.043, 0.0575, 0.0495, zc)
    for i in range(k if cup else 0):
        a0, a1 = 2 * math.pi * i / k, 2 * math.pi * (i + 1) / k
        mb.face((g(a0, ro0, low(a0)), g(a1, ro0, low(a1)), g(a1, ro1, zu), g(a0, ro1, zu)), blk)
        mb.face((g(a0, ri0, low(a0)), g(a1, ri0, low(a1)), g(a1, ri1, zu), g(a0, ri1, zu))[::-1], blk)
        mb.face((g(a0, ro1, zu), g(a1, ro1, zu), g(a1, ri1, zu), g(a0, ri1, zu)), blk)
        mb.face((g(a0, ro0, low(a0)), g(a1, ro0, low(a1)), g(a1, ri0, low(a1)), g(a0, ri0, low(a0)))[::-1], blk)
    if cup:
        mb.box(-0.226, -0.206, D -0.070, D -0.020, 0.540, 0.572, blk)
    ob = mb.build(name, coll("seat_proto"), smooth=True)
    merge_by_distance(ob)
    ob.data.set_sharp_from_angle(angle=math.radians(40))
    return ob.data


def _plate(mb, u, t, d, z, prof, mat):
    """横顔 prof(y, z)を u の両側へ t だけ厚くした板。"""
    Q = [(d + y_, z + z_) for y_, z_ in prof]
    for e in (-t, t):
        f = [(u + e, y_, z_) for y_, z_ in Q]
        mb.face(f[::-1] if e > 0 else f, mat)
    for (y0, z0), (y1, z1) in zip(Q, Q[1:] + Q[:1]):
        mb.face(((u - t, y0, z0), (u + t, y0, z0), (u + t, y1, z1), (u - t, y1, z1)), mat)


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


def _block_no(name, seg, u, k):
    """番号札のブロック番号。西の南の角の 1 つめの面の札が 259(写真 K08)。番号は出入口と同じ左回りに増えるとした(259 のほかは推定)。"""
    if not name.startswith("west"):
        return 201 + k
    n = len(layout.aisles(layout.stand("west"), 4)) + 1
    if name == "west":
        v = 257 - sum(1 for a, _ in layout.aisles(layout.stand("west"), 4) if a < u)
    else:
        v = {"west_c0": 259, "west_c0_2": 261, "west_c1": 257 - n, "west_c1_2": 255 - n}[name] - (1 if u > 0 else 0)
    return v if seg > 1 else v - 100


def _rows_hardware(name, S, c):
    """席を留める亜鉛めっきの梁(段ごと)と、列の端の黒い板・白い番号札(写真 EE・SSs)。"""
    mb = MB(layout.xf(_stand_of(name)))
    st, blk, wh = M.get("galv"), M.get("cup_black"), M.get("seat_tag")
    west = _stand_of(name).startswith("west")
    gs = M.get("grey_steel")
    if west:
        st = M.get("galv_w")
    G = {}
    for s in S:
        G.setdefault((s["seg"], s["row"], s["blk"]), []).append(s)
    ink = M.get("black")
    low = max([s["row"] for s in S if s["seg"] <= 1] or [-1]) + 1     # 列の番号は下の段からの通し(写真の札 21〜28)
    pitch = layout.stand(_stand_of(name))["pitch"]
    for (seg, row, blk_no), L in G.items():
        gap = (L[-1]["u"] - L[0]["u"]) / (len(L) - 1) if len(L) > 1 else pitch
        a, b = L[0]["u"] - gap / 2, L[-1]["u"] + gap / 2
        d, z = L[0]["d"], L[0]["z"]
        rise, last = L[0].get("rise", 0.4), L[0].get("last", False)
        y0, y1, zt = d - 0.150, d - 0.085, z + 0.262                 # 席の下の梁(亜鉛めっき)
        if west:                                                     # 西の梁は、端の黒い脚のすぐ後ろに隠れる(写真 K08)
            y0, y1 = d - 0.232, d - 0.182
        zf = z - L[0].get("dz", 0.0)                                 # 床
        legs = last or (west and seg <= 1)                           # 西の下の段は、3 席おきに床に立つ脚(写真 WS)
        hb = 0.042 if west else 0.065                                # 梁の高さ(写真 K08 では細い)
        n = max(1, int(round((b - a) / 1.35)))                       # 受けは 3 席おき(写真 SSs)
        sp = (b - a) / len(L)
        if west and not legs:                                        # 西の上の段は段の縁まで届く幅 14 cm の明るい板。受けのところ(幅 13 cm)だけ切れて、溝の底が暗い(写真 K08)
            us = [a + 0.12 + (b - a - 0.24) * i / n for i in range(n + 1)]
            for u0, u1 in zip([a + 0.02] + [u + 0.065 for u in us], [u - 0.065 for u in us] + [b - 0.02]):
                if u1 - u0 > 0.02:
                    mb.box(max(u0, a + 0.05), min(u1, b - 0.05), d - 0.105, d - 0.004, z + rise - 0.082, z + rise - 0.078, gs)
        mb.box(a + 0.02, b - 0.02, y0, y1, zt - hb, zt, st)
        for i in range(len(L)) if west and not legs else ():                      # 西は席ごとに、梁から段の側面へ下りる細い受け(写真 K08)
            u = a + sp * (i + 0.78)
            mb.box(u - 0.013, u + 0.013, y0 + 0.004, y0 + 0.010, zt - hb - 0.055, zt - hb, st)
            mb.box(u - 0.013, u - 0.009, y0 + 0.004, y0 + 0.034, zt - hb - 0.055, zt - hb, st)
        for i in range(n + 1):
            u = a + (0.30 if west else 0.12) + (b - a - (0.60 if west else 0.24)) * i / n
            if legs:                                                 # 最後列は後ろに段がないので、床に立つ脚と、ボルトで留めた足の板(写真 EE・SSs)
                mb.box(u - (0.036 if west else 0.03), u + (0.036 if west else 0.03), min(d - 0.200, y0 + 0.004), y1 - (0.004 if west else 0.02), zf, zt - hb, st)
                if west:
                    continue
                mb.box(u - 0.045, u + 0.045, d - 0.295, y1 + 0.01, zf, zf + 0.009, M.get("grey_steel"))
                mb.cyl((u, d - 0.272, zf), (u, d - 0.272, zf + 0.030), 0.009, M.get("grey_steel"), n=6)
                continue
            if west:                                                 # 溝形の受け: 両脇の板と暗い底
                mb.box(u - 0.061, u + 0.061, y1, d - 0.001, zt - 0.070, zt - 0.066, M.get("grey_steel"))
                for e in (-0.065, 0.061):
                    mb.box(u + e, u + e + 0.004, y1, d - 0.001, zt - 0.070, z + 0.337, gs)
                continue
            f = [(d, z + 0.06), (d, z + 0.24), (y1, zt + 0.006), (y0 - 0.004, zt + 0.006), (y0 - 0.004, zt - 0.07)]     # 段の側面から出る三角の受け
            for e in (-0.03, 0.03):
                mb.face([(u + e, y_, z_) for y_, z_ in (f if e < 0 else f[::-1])], st)
            for (p0, q0), (p1, q1) in ((f[1], f[2]), (f[0], f[4])):
                mb.face(((u - 0.03, p0, q0), (u + 0.03, p0, q0), (u + 0.03, p1, q1), (u - 0.03, p1, q1)), st)
        # 端の黒い板と腕(写真 SS2 の白い席・青い席の端を、席の端の面との交わりで読んだ): 板 → 前へ下がる腕 → 白っぽい番号札のついた脚
        D = d + SEAT_BACK
        if gap > pitch + 0.008:                                       # 間隔の広い列は、席の間を黒い板が埋める(写真 K08)
            for s in L[:-1]:
                _plate(mb, s["u"] + gap / 2, (gap - pitch) / 2 + 0.014, D - 0.001, z, PLATE_W, M.get("seat_frame"))
        for u, sg in ((a + 0.012, -1), (b - 0.012, 1)):
            _plate(mb, u, 0.013, D, z, PLATE_W if west else PLATE, M.get("seat_frame"))
            _plate(mb, u, 0.015, D, z, [(-0.073, 0.418), (-0.136, 0.416), (-0.193, 0.388), (-0.216, 0.362), (-0.226, 0.323), (-0.180, 0.294), (-0.157, 0.315), (-0.131, 0.343), (-0.073, 0.349)], blk)
            _plate(mb, u, 0.015, D, z, [(-0.226, 0.323), (-0.234, 0.220), (-0.227, 0.194), (-0.211, 0.184), (-0.170, 0.184), (-0.157, 0.195), (-0.153, 0.220), (-0.157, 0.315)], blk)
            e = u + sg * 0.0160
            t = [(e, D -0.2208, z + 0.2054), (e, D -0.1664, z + 0.2054), (e, D -0.1664, z + 0.2607), (e, D -0.2208, z + 0.2607)]
            mb.face(t if sg > 0 else t[::-1], wh)
            r = row + 1 + (low if seg > 1 else 0)
            n0 = 8 if name in ("west_c0", "west_c1") and seg > 1 and blk_no == (0 if name == "west_c0" else 1) else 1      # 札 K08: 259 の 23 列 8-15、26 列 8-16、27 列 8-17
            for txt, z_, h in (("%d" % _block_no(name, seg, (L[0]["u"] + L[-1]["u"]) / 2, blk_no), 0.2462, 0.0098), ("%d" % r, 0.2232, 0.0178), ("%d-%d" % (n0, n0 + len(L) - 1), 0.2092, 0.0090)):
                _digits(mb, txt, (e + sg * 0.0006, D -0.1936, z + z_), (0.0, float(sg)), h, ink)
    if not mb.empty():
        mb.build("seat_hw_" + name, c)


def build():
    c = coll("seats")
    sh = {k: M.get("kseat_" + k) for k in COLORS}
    meshes = {k: _seat_mesh("seat_" + k, sh[k], sh[k]) for k in COLORS}
    meshes_w = {k: _seat_mesh("seatw_" + k, sh[k], sh[k], west=True) for k in COLORS}
    meshes_n = {k: _seat_mesh("seatn_" + k, sh[k], sh[k], west=True, cup=False) for k in COLORS}
    meshes["vip"] = _seat_mesh("seat_vip", sh["white"], sh["blue"])
    proto = bpy.data.collections["seat_proto"]
    proto.hide_render = True
    proto.hide_viewport = True
    total = 0
    sets = []
    dump = []
    for n in layout.names() + list(EXTRA):
        P = seat_points(n)
        lo = max([s["row"] for s, _ in P if s["seg"] == 1] or [-1]) if n.startswith("west") else -1
        sets.append((n, [(s["u"], s["d"], s["z"], col + ("/n" if s["seg"] == 1 and s["row"] == lo else "")) for s, col in P], layout.xf(_stand_of(n))))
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
            child = bpy.data.objects.new("seat_%s_%s" % (name, col), meshes_n[col[:-2]] if col.endswith("/n") else (meshes_w if name.startswith("west") else meshes).get(col) or meshes[col])
            c.objects.link(child)
            child.parent = ob
            child.scale.x = layout.stand(_stand_of(name))["pitch"] / 0.45
    print("[seats] 合計 %d 席(公式 約 24,000、コトブキ 23,706)" % total)
    _dump(dump)


def _dump(rows):
    """1 席ずつの世界座標を build/seatlist.json に書く(tools/read_seats.py が写真の色を読むのに使う)。
    f は席の前の面の真ん中、t は背の上の縁の真ん中、w は席の右の向き。最後は文字の席(1=白、0=文字の中の地、2=文字の上下の空き、-1=文字の外)。"""
    out, masks = {}, {}
    for name, s in rows:
        if s["vip"]:
            continue
        if name not in masks:
            masks[name] = _letter_mask(name, layout.stand(_stand_of(name)))
        lt = _in_letter(masks[name], s, layout.stand(_stand_of(name))["pitch"]) if masks[name] else None
        xf = layout.xf(_stand_of(name))
        f = xf @ Vector((s["u"], s["d"] - 0.02, s["z"] + 0.752))         # 背の札の位置
        w = xf.to_3x3() @ Vector((1, 0, 0))
        out.setdefault(name, []).append([s["seg"], s["row"], s["blk"], s["col"], s["n"], round(f.x, 3), round(f.y, 3), round(f.z, 3), round(w.x, 4), round(w.y, 4),
                                         {True: 1, False: 0, "margin": 2, None: -1}[lt]])
    d = os.path.join(config.ROOT, "build")
    os.makedirs(d, exist_ok=True)
    json.dump(out, open(os.path.join(d, "seatlist.json"), "w"))
