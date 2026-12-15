"""③スタンドの大きな形。

- 四方の段の躯体(layout の断面から。出入口の所は穴あき)と両端の側壁
- メインスタンド(東)の上: 貴賓室のガラス、上段の段、ラウンジの階、裏の建物、両端の妻壁(main_building)
- バックスタンド(西)の上の記者席の箱(press_box)。屋根は roof.py

出入口の箱・縦通路・手すりは details.py、座席は seats.py。
"""
from . import config, layout, materials as M
from .util import MB, coll


def build():
    c = coll("stands")
    for name in layout.names():
        _mass(name, c)
    _main_building(c)
    _press_box(c)


def _spans(st, d0, d1):
    ds = [d0] + layout.breaks(st, d0, d1) + [d1]
    return list(zip(ds, ds[1:]))


def _pieces(st, d, cuts):
    a, b = layout.u_range(st, d)
    if b - a < 1e-6:
        return []
    return [(p, q) for (p, q) in layout.subtract(a, b, cuts) if q - p > 1e-6]


def _mass(name, c):
    """段(踏み面と蹴上げ)、両脇の壁、後ろの壁。出入口の範囲は踏み面と蹴上げを抜く。"""
    st = layout.stand(name)
    mb = MB(layout.xf(name))
    conc = M.get("concrete")
    wall = M.get("concrete_light")
    T = layout.treads(st)
    V = layout.voms(st)
    zprev = 0.0
    for i, t in enumerate(T):
        d0, d1, z = t["d0"], t["d1"], t["z"]
        dm = (d0 + d1) / 2
        cuts = [(v["u0"], v["u1"]) for v in V if v["d0"] - 1e-6 <= dm < v["d1"]]
        dk = st.get("deck")
        if dk and dk["d"][0] <= dm < dk["d"][1]:
            cuts.append(tuple(dk["area_u"]))
        if z > zprev:
            for (p, q) in _pieces(st, d0, cuts):
                mb.face(((p, d0, zprev), (q, d0, zprev), (q, d0, z), (p, d0, z)), wall if i == 0 else conc)
        for (da, db) in _spans(st, d0, d1):
            A, B = _pieces(st, da, cuts), _pieces(st, db, cuts)
            if not A or not B or len(A) != len(B):
                continue
            for (pa, qa), (pb, qb) in zip(A, B):
                mb.face(((pa, da, z), (qa, da, z), (qb, db, z), (pb, db, z)), conc)
        zprev = z
    dE = T[-1]["d1"]
    aE, bE = layout.u_range(st, dE)
    ph = st.get("back_parapet", 0.0)
    if bE - aE > 0.05 and not st.get("open_back"):      # open_back: 後ろは柱の並ぶ通路(exterior._end_back)
        mb.face(((bE, dE, 0), (aE, dE, 0), (aE, dE, zprev + ph), (bE, dE, zprev + ph)), wall)
        if ph:
            mb.box(aE, bE, dE - 0.2, dE, zprev, zprev + ph, wall)
    _end_walls(st, mb, ph)
    if st.get("deck"):
        _deck(st, T, mb)
    mb.build("stand_" + name, c)


END_WALL = dict(th=0.3, above=1.0)


def _end_walls(st, mb, ph):
    """両端の側壁: 地面から、各段の中央より 1.0 m 上を結んだ斜めの線まで。厚さ 0.3 m。高さは推定。"""
    conc = M.get("concrete")
    T = layout.treads(st)
    dE = T[-1]["d1"]
    prof = [(0.0, T[0]["z"] + END_WALL["above"])]
    prof += [((t["d0"] + t["d1"]) / 2, t["z"] + END_WALL["above"]) for t in T]
    prof += [(dE, T[-1]["z"] + max(ph, END_WALL["above"]))]
    ds = sorted(set([p[0] for p in prof] + layout.breaks(st, 0.0, dE)))
    dmax = st.get("end_wall_dmax", dE)             # 裏が帯の弧で切れるスタンドは、弧の部分に側壁を立てない(下は開いている)
    ds = [d for d in ds if d <= dmax + 1e-6]

    def top(d):
        for (d0, z0), (d1, z1) in zip(prof, prof[1:]):
            if d0 - 1e-9 <= d <= d1:
                return z0 + (z1 - z0) * (d - d0) / max(1e-9, d1 - d0)
        return prof[-1][1]

    th = END_WALL["th"]
    for side, s in ((0, -1.0), (1, 1.0)):
        def U(d, off=0.0):
            return layout.u_range(st, d)[side] + s * off
        for da, db in zip(ds, ds[1:]):
            za, zb = top(da), top(db)
            q = [(U(da), da, 0.0), (U(db), db, 0.0), (U(db), db, zb), (U(da), da, za)]
            mb.face(q if s > 0 else q[::-1], conc)
            q = [(U(da, th), da, 0.0), (U(db, th), db, 0.0), (U(db, th), db, zb), (U(da, th), da, za)]
            mb.face(q[::-1] if s > 0 else q, conc)
            q = [(U(da), da, za), (U(db), db, zb), (U(db, th), db, zb), (U(da, th), da, za)]
            mb.face(q if s > 0 else q[::-1], conc)


# ---------------------------------------------------------------- メインスタンドの上
def upper_treads():
    """メイン上段の踏み面 [(y0, y1, z)](世界座標。y0 が前=グラウンド側、値は負)。"""
    B = config.load()["main_building"]
    U, V = B["upper"], B["vip"]
    out = [(V["slab_y"], V["slab_y"] - 0.6, V["slab_top"])]
    y = V["slab_y"] - 0.6
    for i in range(U["rows"]):
        out.append((y, y - U["tread"], V["slab_top"] + U["riser"] * (i + 1)))
        y -= U["tread"]
    return out


def _main_building(c):
    """写真 p01・SS2: 下段の上に、暗いガラスの貴賓室の帯、白い床板の縁、白い席の上段(数段)、白い腰壁とガラスのラウンジ、
    その上は屋根の下の暗い梁の帯。裏(東)は 4 階建ての建物の箱(外装は exterior.py)。"""
    B = config.load()["main_building"]
    V, U, L = B["vip"], B["upper"], B["lounge"]
    x0, x1 = B["x0"], B["x1"]
    mb = MB()
    white = M.get("white_paint")
    conc = M.get("concrete_light")
    glass = M.get("glass_dark")
    lounge_glass = M.emissive("lounge_glass", (1.0, 0.86, 0.66, 1.0), 0.0, 2.2, base=(0.09, 0.105, 0.12, 1.0))   # 写真 p01: 灰色に映る窓(2 回目に明るく)。夜は室内の明かり
    dark = M.get("dark_steel")
    st = layout.stand("east")
    zl = layout.top_z(st)
    yl = st["wall"] - layout.depth(st)                   # 下段の後ろ(−61.9)
    yb = L["y_back"]
    # 下段の後ろから裏までの建物(下段の上端まで)
    mb.box(x0, x1, yb, yl, 0.0, zl, conc)
    # 貴賓室のガラス(少し奥)と、その上の床板の縁(前へ張り出す)
    mb.box(x0, x1, yl - 0.4, yl - 0.2, zl, V["glass_top"], glass)
    mb.box(x0, x1, V["slab_y"] - 1.5, V["slab_y"], V["glass_top"], V["slab_top"], white)
    # 床板の下面(ガラスの前)
    mb.face(((x0, yl - 0.2, V["glass_top"]), (x1, yl - 0.2, V["glass_top"]), (x1, V["slab_y"], V["glass_top"]),
             (x0, V["slab_y"], V["glass_top"])), white)
    # 上段の段(上段の範囲の外は床の高さのまま)
    T = upper_treads()
    zprev = V["slab_top"]
    for (y0, y1, z) in T:
        ux0, ux1 = (x0, x1) if (y0, y1, z) == T[0] else (U["x0"], U["x1"])
        if z > zprev:
            mb.face(((ux0, y0, zprev), (ux1, y0, zprev), (ux1, y0, z), (ux0, y0, z)), conc)
        mb.face(((ux0, y0, z), (ux0, y1, z), (ux1, y1, z), (ux1, y0, z)), conc)
        zprev = z
    yt = T[-1][1]
    # 上段の両脇の床(段の外)と、上段の端の側壁
    for (a, b) in ((x0, U["x0"]), (U["x1"], x1)):
        mb.box(a, b, yt, T[0][1], V["slab_top"], V["slab_top"] + 0.05, conc)
        xw = U["x0"] if a == x0 else U["x1"]
        mb.box(xw - 0.15, xw + 0.15, yt, T[0][1], V["slab_top"], zprev + 1.0, white)
    # 上段の下の箱(貴賓室の階)
    mb.box(x0, x1, yb, yl - 0.4, V["glass_top"], V["slab_top"], conc)
    mb.box(x0, x1, yb, yt, V["slab_top"], zprev, conc)
    # ラウンジ: 白い腰壁、ガラス、その上の暗い帯(屋根の下の梁)
    yf = L["y_front"]
    mb.box(x0, x1, yf - 0.3, yf, zprev, L["wall_top"], white)
    mb.box(x0, x1, yf - 0.6, yf - 0.4, L["wall_top"], L["glass_top"], lounge_glass)
    for i in range(int((x1 - x0) / 9.3) + 1):          # ガラスの縦の柱(写真 p01 で約 9.3 m おき)
        x = x0 + 0.3 + i * (x1 - x0 - 0.6) / int((x1 - x0) / 9.3)
        mb.box(x - 0.45, x + 0.45, yf - 0.5, yf - 0.1, L["wall_top"], L["glass_top"], white)
    mb.box(x0, x1, yf - 0.4, yf, L["glass_top"], L["band_top"], dark)
    mb.box(x0, x1, yb, yf - 0.6, zprev, L["band_top"], conc)
    # 妻壁: 地面から上段の床までは白い壁(下段の上端より後ろ)
    for x, s in ((x0, -1), (x1, 1)):
        mb.box(x - 0.3 * s if s > 0 else x, x if s > 0 else x + 0.3, yb, yl, 0.0, V["slab_top"], white)
    # 前の壁の窓(写真 p01: 前の壁の下に暗い横長の窓が並ぶ。窓の大きさは写真の比、出入口の所は除く)
    yw = st["wall"] + 0.02
    x = x0 + 4.0
    while x < x1 - 8.0:
        if all(abs(x + 2.1 - xv) > 4.5 for xv in (41.0, 0.8, -41.0)):
            mb.face(((x + 4.2, yw, 0.25), (x, yw, 0.25), (x, yw, 0.85), (x + 4.2, yw, 0.85)), M.get("glass_dark"))
        x += 6.0
    mb.build("main_building", c)


def _press_box(c):
    """記者席の箱(写真 SE2・08): 下の灰色の壁、暗い帯、ガラスの帯(前に手すり)、上の灰色の帯。裏(西)は窓のない壁で、屋根が外へ張り出す(写真 06)。屋根は roof.py。"""
    P = config.load()["press_box"]
    mb = MB()
    conc = M.get("concrete")
    x0, x1, y0, y1 = P["x0"], P["x1"], P["y0"], P["y1"]
    mb.box(x0, x1, y0, y1, P["z_base"], P["dark_top"], conc)
    mb.box(x0 + 0.1, x1 - 0.1, y0 + 0.6, y1, P["dark_top"], P["glass_bottom"], M.get("concourse_dark"))
    mb.box(x0, x1, y0, y0 + 1.2, P["glass_bottom"] - 0.15, P["glass_bottom"], conc)      # 前のバルコニーの床
    mb.box(x0 + 0.1, x1 - 0.1, y0 + 1.2, y1 - 2.5, P["glass_bottom"], P["glass_top"], M.get("glass_dark"))
    mb.box(x0, x1, y1 - 2.5, y1, P["dark_top"], P["glass_top"], M.get("wall_grey"))     # 裏(西)は窓のない壁(写真 06 で屋根の下は暗い灰色)
    mb.box(x0, x1, y0 + 0.4, y1, P["glass_top"], P["band_top"], conc)
    mb.box(x0, x1, y0 + 1.0, y1, P["band_top"], P["roof"]["z_top"] - P["roof"]["thick"], conc)
    mb.build("press_box", c)


def _deck(st, T, mb):
    """南の下段の後ろの真ん中の箱(写真 01・SouthStands_-_ViewFromSouthEastStands、空中写真): 段を切った一段低い床、
    横通路側の壁、両端の壁(上が斜め)と札、グラウンド側の手すり。両脇は横通路から下の段へ下りる階段(推定)。"""
    from .details import rail_u, rail_line
    dk = st["deck"]
    u0, u1 = dk["u"]
    a0, a1 = dk["area_u"]
    d0, d1 = dk["d"]
    z, zr, zrf = dk["z"], dk["rim"], dk["rim_front"]
    conc, wall = M.get("concrete_light"), M.get("concrete")
    zb = max([t["z"] for t in T if t["d1"] <= d0 + 1e-6] or [0.0])       # 前の段(箱の前の縁の下)
    zx = [t for t in T if t["d0"] >= d1 - 1e-6][0]["z"]                   # 横通路
    # 床と前の縁の壁、横通路側の壁
    mb.box(u0, u1, d0, d1, zb - 0.3, z, conc)
    mb.box(u0, u1, d1 - 0.25, d1, z, zr, conc)
    # 両端の壁: 上は横通路側 zr から前の縁 zrf - 1.1 + 0.3 へ斜め
    zfe = zrf - 0.8
    for (a, b) in ((u0 - 0.25, u0), (u1, u1 + 0.25)):
        pts = [(d0, zb - 0.3), (d1, zb - 0.3), (d1, zr), (d0, zfe)]
        for uu, flip in ((a, True), (b, False)):
            q = [(uu, dd, zz) for (dd, zz) in pts]
            mb.face(q[::-1] if flip else q, wall)
        mb.face([(a, d0, zb - 0.3), (b, d0, zb - 0.3), (b, d0, zfe), (a, d0, zfe)], wall)
        mb.face([(a, d0, zfe), (b, d0, zfe), (b, d1, zr), (a, d1, zr)], wall)
        # 端の札(写真 01 の黒い札、横通路のほうを向く)
        um = (a + b) / 2
        mb.box(um - 0.5, um + 0.5, d0 + 0.55, d0 + 0.6, zfe + 0.15, zfe + 0.45, M.get("black"))
        rail_line(mb, (um, d1, zr), (um, d0 + 0.05, zfe), h=0.4)
    rail_u(mb, u0, u1, d0 + 0.06, z, h=zrf - z, post=1.25)
    # 両脇の階段: 前の段の高さから横通路の高さまで(段 0.17 m)
    n = max(2, round((zx - zb) / 0.17))
    for (p, q) in ((a0, u0 - 0.25), (u1 + 0.25, a1)):
        if q - p < 0.5:
            continue
        for k in range(n):
            dd0 = d0 + (d1 - d0) * k / n
            mb.box(p, q, dd0, d1, zb - 0.3, zb + (zx - zb) * (k + 1) / n, conc)
        rail_line(mb, ((p + q) / 2, d0 + 0.1, zb), ((p + q) / 2, d1 - 0.1, zx), h=0.9)
