"""⑦外側と周り。

周り(surround.py の汎用の部品): 地面、OSM の道路・公園・運動場、PLATEAU の建物 232 棟、空中写真の緑から置いた木。
スタジアムの外側(写真 Facade_01、2018-12-23、Wakuna99、CC BY-SA 4.0):
- メインスタンド(東)の裏: 上の階を包む白い縦の波板の帯(下の縁は丸い)、帯に「熊谷ラグビー場 / Kumagaya Rugby Stadium」の濃い灰色の文字、
  その下は灰色のコンクリートの床が重なる吹きさらしの階で、黒い鋼の外階段、灰色と白の縦じまの板を張った張り出し
- バックスタンド(西)の裏: 段を支える斜めの梁と、上の縁の帯。上の縁の旗竿(2025-08-16 の写真で、記者席の北に約 6 m おき)
- スタンドのまわりの舗装の広場
推定の所は各所に書いた。看板の位置(帯の南の端)は写真の向きからの推定。
"""
import math

from mathutils import Vector

from . import config, layout, materials as M, surround
from .util import MB, coll, text_obj


def build():
    S = surround.load()
    c = coll("exterior")
    surround._ground(c)
    _plaza(c)
    _monument(c)
    _nw_parking(c)
    surround._areas(S, c)
    surround._roads(S, c)
    B = surround._plateau_load()
    if B:
        surround._plateau_buildings(S, B, c)
    _main_back(c)
    _main_south_stair(c)
    for name in ("north", "south"):
        _end_back(name, c)
        _end_corner(name, c)
    _west_back(c)
    _flagpoles(c)
    surround._trees(S, c)


def _plaza(c):
    """スタンドのまわりの舗装(空中写真の明るい灰色の帯)。範囲は空中写真から(±3 m)。"""
    mb = MB()
    # 舗装は黒っぽいアスファルト(写真 Kumagayarugby-02・03。空中写真では明るく写る)
    mb.rect(-112.0, 112.0, -96.0, 100.0, -0.089, M.get("asphalt"))   # 公園の面(−0.096〜−0.091)より上、歩道(−0.087)より下、芝より下
    # 南の広場の続き: 空中写真では X −143 まで舗装が続き、西の角は丸い。その外に幅 6 m の園路(±3 m)
    south = [(-112.0, 100.0), (-112.0, -96.0), (-149.0, -96.0), (-149.0, 40.0), (-147.0, 57.0),
             (-141.0, 71.0), (-130.0, 84.0), (-118.0, 95.0)]
    mb.face([(x, y, -0.089) for (x, y) in south[::-1]], M.get("asphalt"))
    # 南の広場の赤い花の植え込みは、南スタンドの床の張り出しの縁(exterior._south_terrace)
    mb.build("plaza", c)


def _main_back(c):
    B = config.load()["main_building"]
    x0, x1 = B["x0"], B["x1"]
    yb = B["lounge"]["y_back"]                 # −76.5
    zt = B["roof"]["z_back"]                   # 23.4
    zb = 15.6                                  # 帯の下の縁(写真の比からの推定、±1 m)
    mb = MB()
    rib = M.get("rib_white")
    conc = M.get("concrete_light")
    dark = M.get("dark_steel")
    # 白い帯(厚さ 1.2 m、下の縁は丸い)と両端の回り込み(10 m)
    yo = yb - 1.2
    mb.face(((x0, yo, zb + 0.6), (x1, yo, zb + 0.6), (x1, yo, zt), (x0, yo, zt)), rib)
    for i in range(4):                         # 丸い下の縁(4 分の 1 の円を 4 面で)
        a0, a1 = math.pi * i / 8, math.pi * (i + 1) / 8
        p = [(yo + 0.6 - 0.6 * math.cos(a), zb + 0.6 - 0.6 * math.sin(a)) for a in (a0, a1)]
        mb.face(((x0, p[0][0], p[0][1]), (x0, p[1][0], p[1][1]), (x1, p[1][0], p[1][1]), (x1, p[0][0], p[0][1])), rib)
    mb.face(((x0, yo + 0.6, zb), (x1, yo + 0.6, zb), (x1, yb, zb), (x0, yb, zb)), rib)
    for x, s in ((x0, -1), (x1, 1)):
        q = [(x + s * 0.3, yb + 10.0, zb), (x + s * 0.3, yo, zb), (x + s * 0.3, yo, zt), (x + s * 0.3, yb + 10.0, zt)]
        mb.face(q if s > 0 else q[::-1], rib)
    # 縦の波(0.5 m おきの細い出っ張り)
    n = int((x1 - x0) / 0.5)
    for i in range(n):
        x = x0 + (i + 0.5) * (x1 - x0) / n
        mb.box(x - 0.06, x + 0.06, yo - 0.06, yo, zb + 0.6, zt, rib, bottom=False)
    # 帯の下の並び(写真 KumagayaRugbyGround-B_03 で解いたカメラから読んだ X、±3 m。写真 Facade_01 の寄りと合う):
    # 南の端 X −63.5〜−49 と北の端 49〜63.5 は吹きさらしの床が重なり、黒い鋼の外階段。その内側に縦じまの板の張り出し
    # (X −49〜−31 と 31〜49)。真ん中(−31〜31)は閉じた外壁で、上に背の高い横長のガラス、その下に白い腰、さらに下に暗い開口の列
    PX = ((-49.0, -31.0), (31.0, 49.0))
    xm0, xm1 = PX[0][1], PX[1][0]
    yw = yb + 1.5
    mb.face(((x0, yw, 0), (x1, yw, 0), (x1, yw, zb), (x0, yw, zb)), conc)
    for (xa, xb) in ((x0, PX[0][0]), (PX[1][1], x1)):
        for z in (4.6, 8.8, 12.4):
            mb.box(xa, xb, yb - 0.3, yw, z - 0.5, z, conc)
            mb.box(xa, xb, yw - 0.05, yw, z + 0.9, z + 2.6, M.get("glass_dark"))
        k = max(1, int(round((xb - xa) / 7.0)))
        for i in range(k + 1):
            x = xa + 0.5 + i * (xb - xa - 1.0) / k
            mb.box(x - 0.45, x + 0.45, yb - 0.6, yb + 0.3, 0.0, zb, conc)
    # 真ん中の外壁(面は yb − 0.3)
    yf = yb - 0.3
    glass = M.get("glass_dark")
    mb.box(xm0, xm1, yf, yb + 1.6, 0.0, 3.4, conc)                       # 1 階の腰(前の別棟と植え込みでほぼ隠れる)
    mb.box(xm0, xm1, yf, yb + 0.6, 6.6, 9.4, conc)                       # 白い腰
    mb.box(xm0, xm1, yf, yb + 0.6, 15.0, zb, conc)                       # ガラスの上の見付け
    mb.box(xm0, xm1, yf + 1.5, yf + 1.55, 3.4, 6.6, glass)                # 暗い開口の奥(1.5 m 引っ込む)
    mb.box(xm0, xm1, yf, yf + 1.5, 6.45, 6.6, conc)                      # 開口の天井
    mb.box(xm0, xm1, yf + 0.3, yf + 0.35, 9.4, 15.0, glass)              # 横長のガラス(0.3 m 引っ込む)
    nb = int(round((xm1 - xm0) / 4.3))
    for i in range(nb + 1):                                              # 開口の間の柱(約 4.3 m おき)
        x = xm0 + i * (xm1 - xm0) / nb
        mb.box(x - 0.35, x + 0.35, yf, yf + 1.5, 3.4, 6.6, conc)
    nm = int(round((xm1 - xm0) / 1.6))
    for i in range(1, nm):                                               # ガラスの縦の方立(約 1.6 m おき)と横の桟 1 本
        x = xm0 + i * (xm1 - xm0) / nm
        mb.box(x - 0.05, x + 0.05, yf + 0.15, yf + 0.3, 9.4, 15.0, dark)
    mb.box(xm0, xm1, yf + 0.15, yf + 0.3, 13.35, 13.5, dark)
    mb.box(xm0, xm1, yf - 0.15, yf, 9.3, 9.4, conc)                      # ガラスの下の水切り
    # 縦じまの板を張った張り出し(写真 Facade_01・B_03: 細い縦の帯が白・明るい灰色・濃い灰色の 3 色で不規則に並び、
    # 高さを 3 つに分ける横の目地ごとに並びがずれる)。帯は 0.75 m、並びは写真の見た目からの作り
    tones = ("white_paint", "concrete_light", "louver_grey")
    seqs = ([2, 0, 1, 2, 0, 2, 1, 0, 2, 1, 0, 0, 2, 1, 2, 0, 1, 2, 0, 1, 2, 2, 0, 1],
            [0, 2, 2, 1, 0, 1, 2, 0, 0, 2, 1, 2, 0, 2, 1, 0, 2, 0, 1, 1, 2, 0, 2, 1],
            [1, 2, 0, 2, 1, 0, 0, 2, 1, 2, 0, 1, 2, 2, 0, 1, 0, 2, 1, 0, 0, 2, 1, 2])
    tiers = (0.3, 0.3 + (zb - 0.7) / 3, 0.3 + 2 * (zb - 0.7) / 3, zb - 0.4)
    for (xa, xb) in PX:
        w = xb - xa
        mb.box(xa, xb, yb - 2.6, yb - 0.3, 0.0, zb - 0.2, conc)
        m = int(round(w / 0.75))
        for t in range(3):
            for j in range(m):
                xs_ = xa + j * w / m
                tone = tones[seqs[t][j % 24]]
                mb.box(xs_, xs_ + w / m, yb - 2.75, yb - 2.6, tiers[t], tiers[t + 1], M.get(tone), bottom=False)
        for zj in tiers[1:3]:
            mb.box(xa, xb, yb - 2.77, yb - 2.75, zj - 0.03, zj + 0.03, M.get("joint_dark"), bottom=False)
    mb.build("main_back", c)
    # 黒い鋼の外階段(写真 Facade_01・B_03): 南と北の端の吹きさらしの床の前に 1 つずつ。1 階ごとに 1 本のまっすぐな段で、
    # どの段も同じ向き(張り出しのほうへ)に上り、下の端に床から出た踊り場がつく。踏み板、両側の桁、手すり(上の横棒と縦の細い桟)。
    # 南の階段の上の端は張り出しの南の面に届く(写真 Facade_01)。北は南と同じ形と仮定
    mb = MB()
    mesh = M.get("fence_mesh")
    levels = (0.0, 4.6, 8.8, 12.4)
    ys = yb - 2.0
    for (xs0, xs1) in ((-62.0, -50.0), (62.0, 50.0)):
        sg = 1 if xs1 > xs0 else -1
        for i in range(3):
            za, zc = levels[i], levels[i + 1]
            xa, xe = xs0 + sg * 2.0, xs1
            n = int(round((zc - za) / 0.18))
            run = abs(xe - xa) / n
            for k in range(n):
                x = xa + sg * run * k
                z = za + (zc - za) * (k + 1) / n
                mb.box(min(x, x + sg * run), max(x, x + sg * run), ys - 0.7, ys + 0.7, z - 0.05, z, dark)
            for dy in (-0.75, 0.75):
                mb.bar((xa, ys + dy, za - 0.1), (xe, ys + dy, zc - 0.1), 0.06, 0.32, dark)
                mb.cyl((xa, ys + dy, za + 1.1), (xe, ys + dy, zc + 1.1), 0.025, dark, n=5)
                mb.face(((xa, ys + dy, za + 0.1), (xe, ys + dy, zc + 0.1), (xe, ys + dy, zc + 1.05), (xa, ys + dy, za + 1.05)), mesh)
                m = int(abs(xe - xa) / 1.2)
                for j in range(m + 1):
                    x = xa + (xe - xa) * j / m
                    z = za + (zc - za) * j / m
                    mb.cyl((x, ys + dy, z), (x, ys + dy, z + 1.1), 0.02, dark, n=4)
            # 下の端の踊り場(床から張り出す)と外側の手すり。地上の段は踊り場なし
            if i > 0:
                xl0, xl1 = xs0, xa
                mb.box(min(xl0, xl1), max(xl0, xl1), ys - 0.8, yb - 0.3, za - 0.25, za, dark)
                mb.cyl((xl0, ys - 0.8, za + 1.1), (xl1, ys - 0.8, za + 1.1), 0.025, dark, n=5)
                mb.face(((xl0, ys - 0.8, za + 0.1), (xl1, ys - 0.8, za + 0.1), (xl1, ys - 0.8, za + 1.05), (xl0, ys - 0.8, za + 1.05)), mesh)
                mb.cyl((xl0, ys - 0.8, za + 1.1), (xl0, yb - 0.3, za + 1.1), 0.025, dark, n=5)
                mb.face(((xl0, ys - 0.8, za + 0.1), (xl0, yb - 0.3, za + 0.1), (xl0, yb - 0.3, za + 1.05), (xl0, ys - 0.8, za + 1.05)), mesh)
            # 上の端の踊り場(床へ渡る)
            xl1 = xe + sg * 1.2
            mb.box(min(xe, xl1), max(xe, xl1), ys - 0.8, yb - 0.3, zc - 0.2, zc, dark)
            mb.cyl((xl1, ys - 0.8, zc + 1.1), (xl1, ys + 0.8, zc + 1.1), 0.025, dark, n=5)
        mb.box(min(xs0, xs1) - 0.5, max(xs0, xs1) + 0.5, ys - 0.05, ys + 0.05, 0.0, 0.05, dark)
    mb.build("main_back_stairs", c)
    # 文字(帯の南の端の寄り。写真の文字の高さは帯の約 1/7)
    grey = M.get("text_dark")
    n = (0.0, -1.0, 0.0)
    xs = x0 + 2.5                              # 写真 B_03 で文字は X −61〜−51(±3 m)
    text_obj("sign_main_jp", "熊谷ラグビー場", 1.6, grey, c, (xs, yo - 0.08, zt - 2.4), n, align="LEFT", jp=True, extrude=0.04)
    text_obj("sign_main_en", "Kumagaya Rugby Stadium", 0.95, grey, c, (xs + 0.5, yo - 0.08, zt - 4.3), n, align="LEFT", extrude=0.03)


WB = dict(band_h=3.0, band_t=0.8, conc_z=4.6, conc_t=0.5, col_w=1.8, col_d=2.2, col_set=3.5, bay=19.0 / 2,
          wall_y=63.0, ground_y=66.5, pillar_out=4.7, pillar_x0=-36.6, pillar_dx=5.4, pillar_h=5.0)
# バックスタンドの裏(写真 Kumagayarugby-06、Waka77、パブリックドメイン)の寸法。4 回目に写真 06 のカメラを解き直した:
# 焦点距離 28 mm(Exif)で、記者席の屋根の角 2 つ(PLATEAU)と柱の根元 4 本から。柱の間隔は 9.5 m(出入口 19 m おきの半分)で
# 4 画素(6.33 m では 22 画素)。カメラは (−67.8, 106.6)、石の柱の横の人の背丈(1.6 m で 43 画素、約 35 m 先)とも合う。
# このカメラから: 外の通路の床 4.6 m(腰壁の上端と W8 の札の高さ、写真の地面から ±0.4 m)、石の柱は約 5.4 m おきで帯の 4.7 m 外、
# 帯の上端は写真の地面から 19〜20 m。標高(国土地理院 1 m)では外の歩道 26.0 m・グラウンド 27.5 m で、外は 1.5 m 低い。
# 模型の地面は平ら(グラウンドと同じ 0)なので、帯と段はグラウンドから、通路・階段・石の柱は外の地面から測った高さで置いた


def _west_outline(x):
    """裏の外形(空中写真の弧): 中央 Y 84、X ±72 で Y 78。"""
    ax = min(abs(x), 72.0)
    return 84.0 - 6.0 * (ax / 72.0) ** 2


def _west_back(c):
    """バックスタンド(西)の裏。写真 Kumagayarugby-06(南西から北を見る)で読んだ形:
    - 上の縁: 裏の弧(空中写真)にそう白い帯(高さ 約 3 m、板の目地)。帯の上に旗竿。最上段の後ろは帯までの平らな通路。
    - 帯の下は外に開いていて、上段の裏の段々の面と、段を支える太い梁(柱ごと)が見える。
    - 太い角柱(約 1.8 × 2.2 m)が帯から 3.5 m 内側に約 9.5 m おき。出入口の位置の柱に「GATE W8」などの札。
    - 高さ 4.2 m に外の通路(白い腰壁と手すり)。その下の 1 階は奥の壁とガラスの店。
    - 前の歩道に、ラグビーボールをのせた石の柱の列。南の端に通路へ上る広い階段(手すりが何本も)。
    数(柱の間隔・石の柱の数)と高さは写真の比からの推定。"""
    st = layout.stand("west")
    T = layout.treads(st)
    dE, zE = T[-1]["d1"], T[-1]["z"]
    Y0 = st["wall"]
    yE = Y0 + dE
    ph = st.get("back_parapet", 0.0)
    ztop = zE + ph
    zb = ztop - WB["band_h"]
    P = config.load()["press_box"]
    band = M.get("band_white")
    conc = M.get("concrete_light")
    soff = M.get("concrete")
    mb = MB()
    a, b = layout.u_range(st, 31.7)                # 帯の両端(上段の後ろの斜めの線の端)
    # 上段の裏(段々の面): 上段の各段の踏み面の 0.45 m 下。横通路(Y 61.5)から最上段まで
    up = [t for t in T if t["seg"] >= 3]
    for t in up:
        y0, y1, z = Y0 + t["d0"], Y0 + t["d1"], t["z"] - 0.45
        aa, bb = layout.u_range(st, t["d0"])
        a1, b1 = layout.u_range(st, t["d1"])           # 端の斜めの線にそって台形に(はみ出さない)
        mb.face(((aa, y0, z), (a1, y1, z), (b1, y1, z), (bb, y0, z)), soff)
    for t0, t1 in zip(up, up[1:]):
        y = Y0 + t1["d0"]
        aa, bb = layout.u_range(st, t1["d0"])
        mb.face(((aa, y, t0["z"] - 0.45), (bb, y, t0["z"] - 0.45), (bb, y, t1["z"] - 0.45), (aa, y, t1["z"] - 0.45)), soff)
    # 段は帯の内側の弧で切れる(上の段ほど短い)。各 X で、いちばん後ろの段の後ろから帯までのすき間を、その段の高さの床で埋める
    def back(x):
        d = dE
        while d > 0.0:
            u0_, u1_ = layout.u_range(st, d)
            if u0_ - 1e-6 <= x <= u1_ + 1e-6:
                break
            d -= 0.05
        tz = [t for t in T if t["d0"] - 1e-6 <= d <= t["d1"] + 1e-6]
        return Y0 + d, (tz[-1]["z"] if tz else zE)
    def zt(x):
        """帯の上端: その X のいちばん後ろの段 + 手すり(段が弧で切れる端ほど低い。写真 03 の南の端、比較 03)。
        段の高さ 0.45 m / 奥行 0.85 m の傾きでなめらかに"""
        return ztop - 0.45 * (dE - (back(x)[0] - Y0)) / 0.85
    xs = [a + (b - a) * i / int((b - a) / 3.0) for i in range(int((b - a) / 3.0) + 1)]
    for x0, x1 in zip(xs, xs[1:]):
        yo0, yo1 = _west_outline(x0), _west_outline(x1)
        (yb0, z0), (yb1, z1) = back(x0), back(x1)
        t0, t1 = zt(x0), zt(x1)
        b0, b1 = t0 - WB["band_h"], t1 - WB["band_h"]
        yi0, yi1 = yo0 - WB["band_t"], yo1 - WB["band_t"]
        if yi0 - yb0 > 0.05 or yi1 - yb1 > 0.05:
            mb.face(((x0, yb0, z0), (x1, yb1, z1), (x1, max(yb1, yi1), z1), (x0, max(yb0, yi0), z0)), conc)
            mb.face(((x0, yb0, z0 - 0.45), (x0, max(yb0, yi0), min(b0, z0 - 0.45)), (x1, max(yb1, yi1), min(b1, z1 - 0.45)), (x1, yb1, z1 - 0.45)), soff)
        # 帯: 外の面、上の面、内の面、下の面
        mb.face(((x0, yo0, b0), (x1, yo1, b1), (x1, yo1, t1), (x0, yo0, t0)), band)
        mb.face(((x0, yo0, t0), (x1, yo1, t1), (x1, yo1 - WB["band_t"], t1), (x0, yo0 - WB["band_t"], t0)), band)
        mb.face(((x0, yo0 - WB["band_t"], b0), (x0, yo0 - WB["band_t"], t0), (x1, yo1 - WB["band_t"], t1), (x1, yo1 - WB["band_t"], b1)), band)
        mb.face(((x0, yo0, b0), (x0, yo0 - WB["band_t"], b0), (x1, yo1 - WB["band_t"], b1), (x1, yo1, b1)), band)
        mb.box(x0 - 0.02, x0 + 0.02, yo0, yo0 + 0.01, b0, t0, M.get("joint_dark"), bottom=False)
    for x in (a, b):
        yo = _west_outline(x)
        mb.box(x - 0.3, x + 0.3, min(back(x)[0], yo - 1.0), yo, zt(x) - WB["band_h"], zt(x), band)
    # 奥の壁(横通路の下): 地面から上段の裏まで。外の通路の階は出入口の暗い口、1 階はガラスの店と壁
    zw = [t for t in T if Y0 + t["d0"] <= WB["wall_y"] < Y0 + t["d1"]]
    zwt = (zw[0]["z"] - 0.45) if zw else 7.5
    aw, bw = layout.u_range(st, WB["wall_y"] - Y0)
    mb.face(((aw, WB["wall_y"], WB["conc_z"]), (bw, WB["wall_y"], WB["conc_z"]), (bw, WB["wall_y"], zwt), (aw, WB["wall_y"], zwt)), M.get("wall_grey"))
    ag, bg = layout.u_range(st, WB["ground_y"] - Y0)
    mb.face(((ag, WB["ground_y"], 0.0), (bg, WB["ground_y"], 0.0), (bg, WB["ground_y"], WB["conc_z"] - WB["conc_t"]),
             (ag, WB["ground_y"], WB["conc_z"] - WB["conc_t"])), conc)
    vx = st["voms"][0]["us"]
    zg0 = WB["conc_z"] - WB["conc_t"]
    for k, x in enumerate(vx):
        mb.box(x - 1.6, x + 1.6, WB["wall_y"], WB["wall_y"] + 0.06, WB["conc_z"], WB["conc_z"] + 2.6, M.get("black"))
        g = st["gate_nos"][k]
        # 1 階: 写真 06 で読めた W8 の店(ガラス X −36.85〜−48.65)と W7 の南の通り抜けの口(X −23〜−34)は、
        # 解いたカメラで 1 階の壁(Y 66.5)に戻した位置(±0.5 m)。ほかの出入口は 1 回目の推定(両脇 9.5 m に店、真下に口)のまま
        if g == "W8":
            shops, mouths = [(-48.65, -36.85)], []
        elif g == "W7":
            shops, mouths = [], [(-34.0, -23.0)]
        else:
            shops = [(x + dx - 2.6, x + dx + 2.6) for dx in (-WB["bay"], WB["bay"])]
            mouths = [(x - 2.2, x + 2.2)]
        for (g0, g1) in shops:                  # 店のガラス(細い縦の桟、下に腰の白い帯)
            mb.box(g0, g1, WB["ground_y"], WB["ground_y"] + 0.06, 0.25, zg0 - 0.25, M.get("glass_dark"))
            nm = max(2, int(round((g1 - g0) / 0.65)))
            for j in range(nm + 1):
                xm = g0 + (g1 - g0) * j / nm
                mb.box(xm - 0.04, xm + 0.04, WB["ground_y"] + 0.06, WB["ground_y"] + 0.12, 0.25, zg0 - 0.25, M.get("aluminium"), bottom=False)
        for (m0, m1) in mouths:
            mb.box(m0, m1, WB["ground_y"], WB["ground_y"] + 0.05, 0.0, zg0 - 0.1, M.get("black"))   # 1 階の通り抜けの口
        # 外の通路の奥の壁の小さな窓(青緑のガラス)と丸い換気口(写真 06 の W8 の両脇。数と位置は写真の見た目、±0.5 m)
        for dx in (-6.0, -4.7, 4.7, 6.0):
            mb.box(x + dx - 0.3, x + dx + 0.3, WB["wall_y"], WB["wall_y"] + 0.04, WB["conc_z"] + 1.25, WB["conc_z"] + 1.7, M.get("glass_teal"))
        for dx in (-7.6, -3.3, 3.3, 7.6):
            mb.cyl((x + dx, WB["wall_y"], WB["conc_z"] + 2.75), (x + dx, WB["wall_y"] + 0.05, WB["conc_z"] + 2.75), 0.13,
                   M.get("dark_steel"), n=12, caps=True)
    # 店のガラスの飾り(写真 06 の W8 の店: 銀色の帯を編んだ球、幅 約 1.1 m。解いたカメラでガラスの面に戻した位置 X −43.6・高さ 2.3、±0.5 m)
    xo, yo_, zo, ro = -43.56, WB["ground_y"] + 0.62, 2.3, 0.55
    for k in range(7):
        ax = math.radians(26.0 * k)
        tilt = math.radians((-1) ** k * (25.0 + 8 * k))
        ring = []
        for j in range(25):
            t = 2 * math.pi * j / 24
            px_, py_, pz_ = ro * math.cos(t), 0.0, ro * math.sin(t)
            py_, pz_ = py_ * math.cos(tilt) - pz_ * math.sin(tilt), py_ * math.sin(tilt) + pz_ * math.cos(tilt)
            px_, py_ = px_ * math.cos(ax) - py_ * math.sin(ax), px_ * math.sin(ax) + py_ * math.cos(ax)
            ring.append((xo + px_, yo_ + py_ * 0.45, zo + pz_ * 0.78))
        for pa, pb in zip(ring, ring[1:]):
            mb.cyl(pa, pb, 0.022, M.get("aluminium"), n=5)
    # 外の通路: 床、外の縁の白い腰壁と手すり(弧より 1.5 m 内側まで)
    for x0, x1 in zip(xs, xs[1:]):
        yo0, yo1 = _west_outline(x0) - 1.5, _west_outline(x1) - 1.5
        z0, z1 = WB["conc_z"] - WB["conc_t"], WB["conc_z"]
        mb.face(((x0, WB["wall_y"], z1), (x1, WB["wall_y"], z1), (x1, yo1, z1), (x0, yo0, z1)), M.get("paving_light"))
        mb.face(((x0, WB["wall_y"], z0), (x0, yo0, z0), (x1, yo1, z0), (x1, WB["wall_y"], z0)), soff)
        mb.face(((x0, yo0, z0), (x1, yo1, z0), (x1, yo1, z1), (x0, yo0, z1)), conc)
        gx0, gx1 = GS["up_x0"] - GS["top"], GS["up_x0"]           # 上の踊り場から通路へ入る所
        cut = [(max(x0, gx0), min(x1, gx1))] if x0 < gx1 and x1 > gx0 else []
        for (p0, p1) in _gaps(x0, x1, cut):
            q0, q1 = _west_outline(p0) - 1.5, _west_outline(p1) - 1.5
            mb.face(((p0, q0, z1), (p1, q1, z1), (p1, q1, z1 + 1.0), (p0, q0, z1 + 1.0)), conc)
            mb.face(((p0, q0, z1 + 1.0), (p1, q1, z1 + 1.0), (p1, q1 - 0.25, z1 + 1.0), (p0, q0 - 0.25, z1 + 1.0)), conc)
            mb.face(((p1, q1 - 0.25, z1), (p0, q0 - 0.25, z1), (p0, q0 - 0.25, z1 + 1.0), (p1, q1 - 0.25, z1 + 1.0)), conc)
            mb.bar((p0, q0 - 0.12, z1 + 1.12), (p1, q1 - 0.12, z1 + 1.12), 0.045, 0.045, M.get("aluminium"))
    # 柱(約 9.5 m おき、出入口の位置とその間)と、段を支える梁(柱の上から帯の下へ)
    cols = [vx[0] + WB["bay"] * k for k in range(-6, 40)]
    cols = [x for x in cols if a + 2 < x < b - 2]
    heads = []
    for x in cols:
        yc = _west_outline(x) - WB["col_set"]
        zc = _soffit_z(T, Y0, yc, zE)
        zbx = zt(x) - WB["band_h"]
        zh = zbx - 3.2                     # 柱の頭。ここから外へ帯まで上る梁と、内へ段の裏を下る梁が出る(写真 06 の斜めの線)
        heads.append((x, yc, zh))
        mb.box(x - WB["col_w"] / 2, x + WB["col_w"] / 2, yc - WB["col_d"] / 2, yc + WB["col_d"] / 2, 0.0, zh, conc)
        # 段の裏へ上る太い梁(奥の壁から柱の頭を通って帯まで)
        mb.bar((x, WB["wall_y"], zwt - 0.6), (x, yc, zh + 0.4), 0.7, 1.2, conc)
        mb.bar((x, yc, zh + 0.4), (x, _west_outline(x) - WB["band_t"], zbx - 0.3), 0.9, 1.5, conc)
    for (x0, y0_, z0_), (x1, y1_, z1_) in zip(heads, heads[1:]):   # 柱の頭をつなぐ横の梁
        mb.bar((x0, y0_, z0_ + 0.2), (x1, y1_, z1_ + 0.2), 0.7, 1.0, conc)
    # 出入口の札(出入口の位置の柱の外の面、通路の床の上)
    for x, g in zip(vx, st["gate_nos"]):
        if not (a + 2 < x < b - 2):
            continue                       # 柱のない端の出入口(W1・W10)には札を出さない(写真がない)
        yc = _west_outline(x) - WB["col_set"] + WB["col_d"] / 2 + 0.03
        zg = WB["conc_z"] + 2.4
        text_obj("gate_t_" + g, "GATE", 0.16, M.get("text_dark"), c, (x, yc, zg + 0.62), (0.0, 1.0, 0.0), extrude=0.005)
        text_obj("gate_" + g, g, 0.62, M.get("text_dark"), c, (x, yc, zg), (0.0, 1.0, 0.0), extrude=0.01)
        text_obj("gate_a_" + g, "→" if x < 0 else "←", 0.3, M.get("text_dark"), c, (x, yc, zg - 0.6), (0.0, 1.0, 0.0), jp=True, extrude=0.005)
    # ラグビーボールをのせた石の柱(前の歩道。写真 06 の 5 本の根元を解いたカメラで地面に戻すと X −36.6〜−58.1、約 5.4 m おき)。
    # 写真に写らない所も同じ間隔で続くとした(推定)
    stone = M.get("stone_pink")
    k0 = int((a - WB["pillar_x0"]) / WB["pillar_dx"]) - 1
    for k in range(k0, k0 + int((b - a) / WB["pillar_dx"]) + 3):
        xp = WB["pillar_x0"] + WB["pillar_dx"] * k
        if not (a + 6 < xp < b - 6) or GS["x0"] - 3 < xp < GS["x1"] + 3:
            continue
        yp = _west_outline(xp) + WB["pillar_out"]
        h = WB["pillar_h"]
        mb.box(xp - 0.42, xp + 0.42, yp - 0.42, yp + 0.42, 0.0, 0.45, stone)
        mb.cyl((xp, yp, 0.45), (xp, yp, h), 0.24, stone, n=16, caps=True)
        mb.cyl((xp, yp, h - 0.5), (xp, yp, h - 0.42), 0.27, stone, n=16, caps=True)
        mb.cyl((xp, yp, h), (xp, yp, h + 0.14), 0.3, stone, n=16, caps=True)
        _ball(mb, (xp, yp, h + 0.14 + 0.2), 0.36, 0.24, M.get("stone_grey"))
    mb.build("west_back", c)
    # 帯の看板「熊谷ラグビー場 / Kumagaya Rugby Stadium」(写真 06: 記者席のすぐ南の帯)
    xs_ = -20.2                                    # 写真 06 の文字の中心を解いたカメラで帯に戻した(±1.5 m)
    yo = _west_outline(xs_) + 0.05
    sl = -12.0 * xs_ / (72.0 ** 2)                 # 弧の傾き dY/dX
    nrm = (-sl / math.hypot(1, sl), 1.0 / math.hypot(1, sl), 0.0)
    navy = M.get("text_navy")
    text_obj("sign_back_jp", "熊谷ラグビー場", 0.95, navy, c, (xs_, yo, zb + 1.85), nrm, jp=True, extrude=0.04)
    text_obj("sign_back_en", "Kumagaya Rugby Stadium", 0.42, navy, c, (xs_, yo, zb + 0.95), nrm, extrude=0.03)
    _west_grand_stair(c)
    _west_end_stairs(c)


def _ball(mb, cen, rl, rs, mat, n=12, m=8):
    """ラグビーボール(長い軸は X に 30 度傾ける)。"""
    ca, sa = math.cos(math.radians(30)), math.sin(math.radians(30))
    rings = []
    for j in range(m + 1):
        th = math.pi * j / m
        ring = []
        for i in range(n):
            ph = 2 * math.pi * i / n
            lx, ly, lz = rl * math.cos(th), rs * math.sin(th) * math.cos(ph), rs * math.sin(th) * math.sin(ph)
            ring.append((cen[0] + lx * ca - lz * sa, cen[1] + ly, cen[2] + lx * sa + lz * ca))
        rings.append(ring)
    for j in range(m):
        for i in range(n):
            i2 = (i + 1) % n
            mb.face((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]), mat)


GS = dict(x0=-31.5, x1=-0.5, y_bot=88.5, rise1=0.15, run1=0.33, n1=11, land=0.9, up_x0=-33.3, up_x1=-26.0, top=2.0)
# バックスタンドの裏の大階段(写真 Kumagayarugby-06 の左)。4 回目に解き直したカメラで、Y のわかっている線に当てて X を読んだ:
# 下の広い段の南の端の壁は X −31.5(段の前の線 Y 88.5 の上)、上の狭い段は踊り場(X 約 −26、高さ 1.3〜1.7 m)から
# 外の通路の縁(Y 81.7)の X −33.3 まで、帯の下を南へ上る。下の段の北の端は写真の外(X 0 より北)で、幅 31 m は前と同じとした(推定)


def _west_end_stairs(c):
    """バックスタンドの裏の南北の端の階段(空中写真: 南は X −64〜−79・Y 76〜86 の明るい斜めの形と北の端の影、北は X 70〜80 の暗い形)。
    端から中央へ向かって上り、外の通路(4.6 m)に着く。幅 7 m、途中に踊り場。段の寸法と側壁は推定(位置は ±2 m)"""
    pav = M.get("paving_light")
    wall = M.get("concrete_light")
    alu = M.get("aluminium")
    zc = WB["conc_z"]
    mb = MB()
    n = int(round(zc / 0.16))
    rise, run, land = zc / n, 0.33, 1.6
    for sg, x_bot in ((1, -79.5), (-1, 79.5)):           # sg: 上る向き(+1 = 北へ)
        y0, y1 = 78.3, 85.3
        x = x_bot
        z = 0.0
        prof = [(x, 0.0)]
        for k in range(n):
            if k == n // 2:
                xa, xb = sorted((x, x + sg * land))
                mb.box(xa, xb, y0, y1, 0.0, z, pav)
                x += sg * land
                prof.append((x, z))
            xa, xb = sorted((x, x + sg * run))
            mb.box(xa, xb, y0, y1, 0.0, z + rise, pav)
            x += sg * run
            z += rise
            prof.append((x, z))
        xt = x
        xa, xb = sorted((xt, xt + sg * 4.0))           # 上の踊り場(外の通路へつながる)
        mb.box(xa, xb, _west_outline(xt) - 1.5, y1, 0.0, zc, pav)
        for yy in (y0 - 0.3, y1):                       # 側壁(段の 1.0 m 上が上端)
            for pa, pb in zip(prof, prof[1:]):
                q = ((pa[0], yy, 0.0), (pb[0], yy, 0.0), (pb[0], yy, pb[1] + 1.0), (pa[0], yy, pa[1] + 1.0))
                mb.face(q if sg > 0 else q[::-1], wall)
                q2 = tuple((v[0], v[1] + 0.3, v[2]) for v in q[::-1])
                mb.face(q2 if sg > 0 else q2[::-1], wall)
                tq = ((pa[0], yy, pa[1] + 1.0), (pb[0], yy, pb[1] + 1.0), (pb[0], yy + 0.3, pb[1] + 1.0), (pa[0], yy + 0.3, pa[1] + 1.0))
                mb.face(tq if sg > 0 else tq[::-1], wall)
        xa, xb = sorted((xt, xt + sg * 4.0))
        mb.box(xa, xb, y1, y1 + 0.3, 0.0, zc + 1.1, wall)   # 上の踊り場の外の腰壁
        for yy in ((y0 + y1) / 2,):                     # 中間の手すり
            for pa, pb in zip(prof, prof[1:]):
                mb.cyl((pa[0], yy, pa[1] + 0.85), (pb[0], yy, pb[1] + 0.85), 0.025, alu, n=6)
            for pa in prof[::4]:
                mb.cyl((pa[0], yy, pa[1]), (pa[0], yy, pa[1] + 0.85), 0.022, alu, n=6)
    mb.build("west_end_stairs", c)


def _gaps(x0, x1, cuts):
    """[x0, x1] から cuts の区間を除いた区間の一覧。"""
    out, cur = [], x0
    for c0, c1 in sorted(cuts):
        if c0 > cur:
            out.append((cur, min(c0, x1)))
        cur = max(cur, c1)
    if cur < x1:
        out.append((cur, x1))
    return [(p, q) for p, q in out if q - p > 0.05]


def _soffit_z(T, Y0, y, zE):
    tz = [t for t in T if Y0 + t["d0"] <= y < Y0 + t["d1"]]
    return (tz[0]["z"] - 0.45) if tz else zE - 0.45


def _west_grand_stair(c):
    g = GS
    pav = M.get("paving_light")
    wall = M.get("concrete_light")
    alu = M.get("aluminium")
    mb = MB()
    zl = g["n1"] * g["rise1"]                      # 踊り場の高さ 1.65
    y_land0 = g["y_bot"] - g["n1"] * g["run1"]     # 下の段の上の端
    y_land1 = y_land0 - g["land"]                  # 踊り場の東の端
    zc = WB["conc_z"]
    yw = _west_outline(g["up_x0"]) - 1.5           # 外の通路の縁(腰壁の線)
    # 下の広い段(西から東へ上る)と踊り場(東は外の通路の縁まで。腰壁の下)
    for k in range(g["n1"]):
        y1 = g["y_bot"] - k * g["run1"]
        mb.box(g["x0"], g["x1"], y1 - g["run1"], y1, 0.0, (k + 1) * g["rise1"], pav)
    mb.box(g["x0"], g["x1"], y_land1, y_land0, 0.0, zl, pav)
    mb.box(g["up_x1"], g["x1"], _west_outline(g["x1"]) - 1.5, y_land1, 0.0, zl, pav)
    # 上の狭い段: 踊り場の南の端(X up_x1)から南へ、外の通路の高さまで。幅は踊り場の東の端から通路の縁まで(下は空いて斜めの裏が見える)
    ya, yb = yw, y_land1
    n2 = int(round((zc - zl) / 0.15))
    rise2, run2 = (zc - zl) / n2, (g["up_x1"] - g["up_x0"]) / n2
    prof = [(g["up_x1"], zl)]
    for k in range(n2):
        x1 = g["up_x1"] - k * run2
        z0 = zl + k * rise2
        mb.box(x1 - run2, x1, ya, yb, max(0.0, z0 - 0.35), z0 + rise2, pav)
        prof.append((x1 - run2, z0 + rise2))
    xt = g["up_x0"] - g["top"]                     # 上の踊り場(通路へ入る)
    mb.box(xt, g["up_x0"], ya - 0.6, yb, zc - 0.35, zc, pav)
    mb.face(((g["up_x1"], ya, zl - 0.35), (g["up_x1"], yb, zl - 0.35), (g["up_x0"], yb, zc - 0.35), (g["up_x0"], ya, zc - 0.35)), M.get("concrete"))
    # 側壁(白、段の 0.9 m 上が上端): 下の段の南の端(X x0)と、上の段の外側(Y yb、踊り場の上から上の踊り場まで)。下の段の北の端
    def side_x(x, t):                              # X 一定の壁(下の段の断面)
        pts = [(g["y_bot"], 0.0), (y_land0, zl), (y_land1, zl)]
        for (y0_, z0_), (y1_, z1_) in zip(pts, pts[1:]):
            for xx, flip in ((x, False), (x + t, True)):
                q = ((xx, y0_, 0.0), (xx, y1_, 0.0), (xx, y1_, z1_ + 0.9), (xx, y0_, z0_ + 0.9))
                mb.face(q[::-1] if flip else q, wall)
            mb.face(((x, y0_, z0_ + 0.9), (x, y1_, z1_ + 0.9), (x + t, y1_, z1_ + 0.9), (x + t, y0_, z0_ + 0.9)), wall)
    side_x(g["x1"], 0.3)
    side_x(g["x0"] - 0.3, 0.3)
    pts = prof + [(xt, zc)]
    for (x0_, z0_), (x1_, z1_) in zip(pts, pts[1:]):   # 上の段の外の壁(踊り場より上だけ、下は柱のない斜めの裏)
        lo0, lo1 = (zl if x0_ > g["x0"] else max(0.0, z0_ - 0.6)), (zl if x1_ > g["x0"] else max(0.0, z1_ - 0.6))
        for yy, flip in ((yb, False), (yb + 0.3, True)):
            q = ((x0_, yy, lo0), (x1_, yy, lo1), (x1_, yy, z1_ + 0.9), (x0_, yy, z0_ + 0.9))
            mb.face(q[::-1] if flip else q, wall)
        mb.face(((x0_, yb, z0_ + 0.9), (x1_, yb, z1_ + 0.9), (x1_, yb + 0.3, z1_ + 0.9), (x0_, yb + 0.3, z0_ + 0.9)), wall)
    # 手すり: 下の段に約 3 m おき、上の段に 3 本(写真 06)
    nr = int(round((g["x1"] - g["x0"]) / 3.0))
    for i in range(1, nr):
        x = g["x0"] + (g["x1"] - g["x0"]) * i / nr
        mb.bar((x, g["y_bot"] - 0.2, 0.9 + 0.03), (x, y_land0 + 0.2, zl + 0.9 - 0.03), 0.04, 0.04, alu)
        for y, z in ((g["y_bot"] - 0.3, g["rise1"]), (y_land0 + 0.3, zl)):
            mb.cyl((x, y, z), (x, y, z + 0.9), 0.025, alu, n=6)
        mb.cyl((x, (g["y_bot"] + y_land0) / 2, zl / 2), (x, (g["y_bot"] + y_land0) / 2, zl / 2 + 0.9), 0.025, alu, n=6)
    for y in (ya + 0.15, (ya + yb) / 2, yb - 0.15):
        mb.bar((g["up_x1"], y, zl + 0.9), (g["up_x0"], y, zc + 0.9), 0.04, 0.04, alu)
        mb.cyl((g["up_x1"] - 0.2, y, zl), (g["up_x1"] - 0.2, y, zl + 0.9), 0.025, alu, n=6)
    mb.build("west_grand_stair", c)
    # 前の赤い植え込み(写真 06 の手前、石の縁): 解き直したカメラで南の丸い端は X 約 −56、空中写真の赤い帯は X −53〜−31・Y 92.5〜97.5。
    # その南に続く空中写真の細い赤い帯(Y 94〜96)は、写真 06 では道路で植え込みも色の舗装も見えないので作らない
    rb = MB()
    red = M.get("shrub_red")
    def bed(xa, xb, yc, hw, h, step=0.2):
        """丸く刈りこんだ植え込み(写真 06: 上は丸い面がゆるく波打ち、縁は御影石の縁石 高さ 0.2 m・幅 0.3 m)。
        平面は長方形の両端を半円にした形。高さは縁からの距離で丸く上がる(頂部 h)"""
        import random
        rng = random.Random(11)
        def dist(x, y):
            xc = min(max(x, xa), xb)
            return math.hypot(x - xc, y - yc)
        n = 24                                       # 縁石の輪(外側 hw + 0.3、内側 hw)
        ring = []
        for xe, sg in ((xb, 1), (xa, -1)):
            for k in range(n + 1):
                t = -math.pi / 2 + math.pi * k / n
                ring.append((xe + sg * math.cos(t), yc + sg * math.sin(t)))
        for i in range(len(ring)):
            (ca, sa_), (cb, sb_) = ring[i], ring[(i + 1) % len(ring)]
            def P(c_, s_, r, z):
                xe = xb if c_ >= xb - 1e-6 else (xa if c_ <= xa + 1e-6 else c_)
                dx, dy = c_ - xe, s_ - yc
                L = math.hypot(dx, dy) or 1.0
                return (xe + dx / L * r, yc + dy / L * r, z)
            for (r0, r1, z) in ((hw, hw + 0.3, 0.2),):
                rb.face((P(ca, sa_, r0, z), P(cb, sb_, r0, z), P(cb, sb_, r1, z), P(ca, sa_, r1, z))[::-1], M.get("stone_grey"))
                rb.face((P(ca, sa_, r1, 0.0), P(cb, sb_, r1, 0.0), P(cb, sb_, r1, z), P(ca, sa_, r1, z))[::-1], M.get("stone_grey"))
        # 上の面: 中心の線からの距離 f·hw の輪を重ねる(縁がなめらか)。頂部 h、縁(f = 1)で縁石の高さ
        base = []                                     # 外周の点と、中心の線の上の足
        L = xb - xa
        ns = max(2, int(L / 0.2))
        for k in range(ns + 1):
            xx = xa + L * k / ns
            base.append(((xx, yc - 1.0), (xx, yc)))
        for k in range(1, 16):
            t = -math.pi / 2 + math.pi * k / 16
            base.append(((xb + math.cos(t), yc + math.sin(t)), (xb, yc)))
        for k in range(ns, -1, -1):
            xx = xa + L * k / ns
            base.append(((xx, yc + 1.0), (xx, yc)))
        for k in range(1, 16):
            t = math.pi / 2 + math.pi * k / 16
            base.append(((xa + math.cos(t), yc + math.sin(t)), (xa, yc)))
        fs = [0.0, 0.12, 0.25, 0.37, 0.48, 0.58, 0.67, 0.75, 0.82, 0.88, 0.93, 0.97, 1.0]
        def ringpt(i, f):
            (ox, oy), (cx, cy) = base[i]
            dx, dy = ox - cx, oy - cy
            x_, y_ = cx + dx * hw * f, cy + dy * hw * f
            q = max(0.0, 1.0 - f ** 2.5)
            z_ = 0.2 + (h - 0.2) * math.sqrt(q) + (0.07 * math.sin(x_ * 0.45) + 0.05 * math.sin(x_ * 1.9 + y_ * 2.3)
                                         + 0.03 * math.sin(x_ * 4.1 - y_ * 3.7)) * q + (rng.uniform(-0.03, 0.03) if 0 < f < 1 else 0.0)
            return (x_, y_, z_)
        R = [[ringpt(i, f) for i in range(len(base))] for f in fs]
        for k in range(len(fs) - 1):
            for i in range(len(base)):
                j = (i + 1) % len(base)
                rb.face((R[k][i], R[k][j], R[k + 1][j], R[k + 1][i])[::-1], red)
    bed(-52.0, -24.0, 97.5, 3.0, 0.85)              # 写真 06 の手前の縁(Y 99〜102、南の端 X 約 −55)寄り。空中写真(Y 92.5〜97.5)とは 2 m ずれる
    # 道路の線(写真 06 の手前を、解いたカメラで地面に戻した。±0.5 m): 黄色の実線は Y 92.1 にそって X −25〜−66、
    # 白い破線は Y 97.8 にそって X −53〜−70(線 1.0 m・間 1.0 m)。植え込みの北の道の続きは推定
    rb.box(-66.0, -25.0, 92.0, 92.15, -0.075, -0.07, M.get("line_yellow"), bottom=False)
    x = -70.0
    while x < -53.0:
        rb.box(x, x + 1.0, 97.72, 97.87, -0.075, -0.07, M.get("line_white"), bottom=False)
        x += 2.0
    rb.build("west_bed", c)


def _flagpoles(c):
    """バックスタンドの上の縁の旗竿(2025-08-16 の写真で記者席の北に 12 本ほど、約 6.3 m おき)。南も同じとした。高さ 8 m は写真の比。"""
    st = layout.stand("west")
    T = layout.treads(st)
    dE, zE = T[-1]["d1"], T[-1]["z"] + st["back_parapet"]
    P = config.load()["press_box"]
    mb = MB()
    a, b = -72.0, 72.0                     # 帯の弧の上
    for u in layout.aisle_us(st):
        if P["x0"] - 2 < u < P["x1"] + 2 or not (a + 1 < u < b - 1):
            continue
        y = _west_outline(u) - 0.4          # 帯の上(写真 06・08)。帯は端ほど低い(_west_back の zt と同じ)
        db = min(dE, max(0.0, y - 0.4 - st["wall"]))
        zu = zE - 0.45 * (dE - db) / 0.85
        mb.cyl((u, y, zu - 1.0), (u, y, zu + 8.0), 0.06, M.get("aluminium"), n=6)
    mb.build("flagpoles", c)


def _end_back(name, c):
    """北・南のスタンドの裏(写真 Kumagayarugby-02・03): 上の縁の角の丸い帯、帯を持ち上げる柱、屋根のある通路(広場より高い床)、
    段の裏の面と梁、奥の灰色の壁と色の扉、鉄の階段、柱の出入口の番号。寸法は end_back。
    南は写真 02 のカメラ(tools/cams/p02.json)で測った値(end_back.south)で作る: 柱はブロックの真ん中、段の裏は段なり、
    鉄の階段は出入口の真下の踊り場から左右へ下りる形。北は写真がないので 1 回目の作りのまま(推定)。"""
    E0 = config.load()["end_back"]
    SO = E0.get(name, {})
    E = dict(E0)
    E.update(SO)
    south = bool(SO)
    st = layout.stand(name)
    xf = layout.xf(name)
    T = layout.treads(st)
    dE, zE = T[-1]["d1"], T[-1]["z"]
    ph = st.get("back_parapet", 0.0)
    aE, bE = layout.u_range(st, dE)
    ztop = zE + ph
    zb = ztop - E["band_h"]
    do = dE + E["band_out"]
    r = E["band_r"]
    hp = E["podium_h"]
    band = M.get("band_white")
    conc = M.get("concrete_light")
    soff = M.get("concrete")
    mb = MB(xf)
    V = [v for v in layout.voms(st) if v.get("open_stair")]

    # 帯: 外の面、丸い下の縁(4 分の 1 円)、下の面、両端の回り込み
    mb.face(((bE, do, zb + r), (aE, do, zb + r), (aE, do, ztop), (bE, do, ztop)), band)
    for i in range(6):
        a0, a1 = (math.pi / 2) * i / 6, (math.pi / 2) * (i + 1) / 6
        p = [(do - r + r * math.cos(a), zb + r - r * math.sin(a)) for a in (a0, a1)]
        mb.face(((bE, p[0][0], p[0][1]), (aE, p[0][0], p[0][1]), (aE, p[1][0], p[1][1]), (bE, p[1][0], p[1][1])), band)
    mb.face(((aE, dE - 0.3, zb), (bE, dE - 0.3, zb), (bE, do - r, zb), (aE, do - r, zb)), band)
    mb.face(((aE, dE - 0.3, ztop), (bE, dE - 0.3, ztop), (bE, do, ztop), (aE, do, ztop)), band)
    for u, sg in ((aE, -1), (bE, 1)):
        q = [(u, dE - 0.3, zb), (u, do, zb), (u, do, ztop), (u, dE - 0.3, ztop)]
        mb.face(q if sg > 0 else q[::-1], band)
    # 帯の目地(3.6 m おきの縦、中ほどの横。写真の板の割り)
    joint = M.get("joint_dark")
    n = max(1, int((bE - aE) / 3.6))
    for i in range(1, n):
        u = aE + (bE - aE) * i / n
        mb.box(u - 0.02, u + 0.02, do, do + 0.01, zb + r, ztop, joint, bottom=False)
    mb.box(aE, bE, do, do + 0.01, zb + E["band_h"] * 0.55 - 0.02, zb + E["band_h"] * 0.55 + 0.02, joint, bottom=False)

    di = dE - E["room_set"]
    ti = [t for t in T if t["d0"] <= di < t["d1"]]
    zi = (ti[0]["z"] if ti else zE) - 0.6
    cw, cd = E["col_w"] / 2, E["col_d"]
    if south:
        us = list(E["col_us"])
        # 段の裏(写真 02 の段なりの天井): 各段の下 0.5 m に水平の面、段の境に縦の面。出入口の溝の上は抜く
        rows = [t for t in T if t["kind"] == "row" and t["d1"] > di]
        prev = None
        for t in rows:
            da, db, zs = max(t["d0"], di), min(t["d1"], dE - 0.3), t["z"] - 0.5
            if db <= da:
                continue
            cuts = [(v["u0"] - 0.2, v["u1"] + 0.2) for v in V if da < v["d1"] - 1e-6]
            for (p0, p1) in layout.subtract(aE + 0.3, bE - 0.3, cuts):
                mb.face(((p0, da, zs), (p1, da, zs), (p1, db, zs), (p0, db, zs)), soff)
                if prev is not None:
                    mb.face(((p0, da, prev), (p1, da, prev), (p1, da, zs), (p0, da, zs)), soff)
            prev = zs
        # 梁: 柱から奥の壁へ段なりに下りる(写真 02 の斜めの梁)
        zr0 = (ti[0]["z"] if ti else zE) - 1.2
        zr1 = zE - 1.2
        for u in us:
            mb.bar((u, di, zr0), (u, dE - 0.4, zr1), 0.5, 0.9, conc)
            mb.box(u - cw, u + cw, dE - 0.4, dE + 0.6, zb, zr1, conc)
            mb.box(u - cw, u + cw, dE - 0.4, dE - 0.4 + cd, hp, zb + 0.05, conc)
    else:
        # 段の裏の斜めの面(通路の天井): 奥の壁の上から帯の下まで
        mb.face(((aE + 0.3, di, zi), (bE - 0.3, di, zi), (bE - 0.3, dE - 0.3, zb), (aE + 0.3, dE - 0.3, zb)), soff)
        # 柱と斜めの梁(縦通路の位置と両端)
        us = sorted(set([aE + 1.0, bE - 1.0] + [u for u in layout.aisle_us(st) if aE + 3 < u < bE - 3]))
        for u in us:
            mb.box(u - cw, u + cw, dE - 0.4, dE - 0.4 + cd, hp, zb + 0.05, conc)
            mb.bar((u, di, zi - 0.45), (u, dE - 0.4, zb - 0.45), 0.5, 0.9, conc)

    # 床(広場より高い)、前の縁、広い階段
    d0p, d1p = di, dE + E["podium_out"]
    pave = M.get("paving_light")
    mb.box(aE + 0.3, bE - 0.3, d0p, d1p, 0.0, hp, pave)
    ns = max(2, round(hp / 0.16))
    if south:
        _south_terrace(mb, E["terrace"], d1p, hp, ns, pave)
    else:
        uc, sw = (aE + bE) / 2 + 6.0, 16.0
        s0, s1 = uc - sw / 2, uc + sw / 2
        for k in range(ns):
            dk = d1p + (ns - k) * 0.33
            mb.box(s0, s1, d1p, dk, 0.0, hp * (k + 1) / ns, pave)

    # 奥の壁(便所・売店の列)と色の扉、暗い口。南は出入口の溝の下を開ける
    wallg = M.get("wall_grey")
    gaps = [(v["u0"] - 0.2, v["u1"] + 0.2) for v in V]
    zsi = zi if not south else (ti[0]["z"] - 0.5 if ti else zi)
    for (p0, p1) in layout.subtract(aE + 1.0, bE - 1.0, gaps):
        mb.face(((p1, di, hp), (p0, di, hp), (p0, di, E["room_h"]), (p1, di, E["room_h"])), wallg)
        # 部屋の上から段の裏まで: 南は写真 02 で黒っぽい奥の空間(北は写真がなく天井と同じ色)
        mb.face(((p1, di, E["room_h"]), (p0, di, E["room_h"]), (p0, di, zsi), (p1, di, zsi)), M.get("wall_dark") if south else soff)
    if south:
        lightg = M.get("concrete_light")
        for (u, w, mat) in E["doors"]:
            mb.box(u - w / 2, u + w / 2, di + 0.02, di + 0.08, hp, hp + 2.2, M.get(mat))
        g0, g1, gh = E["shop"]
        mb.box(g0, g1, di + 0.02, di + 0.1, hp, hp + gh, M.get("glass_dark"))
        for k in range(5):
            u = g0 + (g1 - g0) * k / 4
            mb.box(u - 0.04, u + 0.04, di + 0.1, di + 0.14, hp, hp + gh, M.get("aluminium"))
        mb.box(g0, g1, di + 0.1, di + 0.14, hp + gh - 0.08, hp + gh, M.get("aluminium"))
        # 壁の下半分は明るい灰色の帯(写真 02 の 2 色の板)
        for (p0, p1) in layout.subtract(aE + 1.0, bE - 1.0, gaps + [(g0, g1)]):
            mb.box(p0, p1, di, di + 0.02, hp, hp + 1.2, lightg, bottom=False)
        # 板の横じま(写真 02: 下の明るい帯の上に濃い灰色、明るい細い帯、濃い灰色。高さは写真の比 ±0.2 m)
        for (p0, p1) in layout.subtract(aE + 1.0, bE - 1.0, gaps + [(g0, g1)] + [(u - w / 2 - 0.1, u + w / 2 + 0.1) for (u, w, _) in E["doors"]]):
            mb.box(p0, p1, di, di + 0.02, hp + 2.35, hp + 2.75, lightg, bottom=False)
            for zj in (hp + 1.2, hp + 2.35, hp + 2.75):
                mb.box(p0, p1, di + 0.02, di + 0.03, zj - 0.015, zj + 0.015, M.get("joint_dark"), bottom=False)
    else:
        L = bE - aE
        for (f, mat, w) in ((0.22, "door_red", 2.4), (0.34, "door_green", 2.4), (0.86, "door_blue", 2.4),
                            (0.10, "black", 3.0), (0.47, "glass_dark", 4.0), (0.58, "black", 3.0), (0.72, "grey_steel", 3.2)):
            u = bE - f * L
            mb.box(u - w / 2, u + w / 2, di + 0.02, di + 0.08, hp, hp + 2.6, M.get(mat))

    steel = M.get("grey_steel")
    if south:
        _south_stairs(mb, E, V, T, hp, di, M.get("stair_steel"))
    else:
        # 鉄の階段(2 か所、通路の中で u に沿って上る)。手すりつき
        L = bE - aE
        for uf, sgn in ((0.30, 1), (0.80, -1)):
            ua = bE - uf * L
            ub = ua + sgn * 9.0
            ds = dE - 4.2
            mb.bar((ua, ds, hp + 0.15), (ub, ds, 5.4), 1.6, 0.3, steel)
            for k in range(16):
                t0 = k / 16
                uk = ua + (ub - ua) * t0
                zk = hp + (5.4 - hp) * t0
                mb.box(min(uk, uk + sgn * 0.56), max(uk, uk + sgn * 0.56), ds - 0.8, ds + 0.8, zk + 0.1, zk + 0.16, steel)
            for dy in (-0.8, 0.8):
                mb.cyl((ua, ds + dy, hp + 1.1), (ub, ds + dy, 5.4 + 1.1), 0.03, steel, n=5)
            mb.box(min(ub, ub + sgn * 2.4), max(ub, ub + sgn * 2.4), ds - 0.9, ds + 0.9, 5.25, 5.4, steel)
    mb.build("end_back_" + name, c)

    # 柱の出入口の番号(西から数えた柱の番号に。写真 02 で S2〜S5、S6 は角の柱)
    labels = SO.get("labels") or E0["labels"].get(name, [])
    if labels:
        cols = sorted(us, key=lambda u: -(xf @ Vector((u, 0, 0))).y)      # 西(+Y)から
        nrm = xf.to_3x3() @ Vector((0, 1, 0))
        for (k, txt) in labels:
            if k < len(cols):
                u = cols[k]
                pos = xf @ Vector((u, dE - 0.4 + cd + 0.02, hp + 0.62 * (zb - hp)))
                text_obj("gate_%s" % txt, txt, 0.55, M.get("text_dark"), c, pos, tuple(nrm), extrude=0.01)


def _south_terrace(mb, R, d1p, hp, ns, pave):
    """南の床の張り出し(国土地理院の空中写真、写真 02): 前の縁の細い花壇、真ん中の広い階段、両脇の花壇と下り坂。"""
    u0, u1 = R["u"]
    dF = R["d1"]
    bw = R["bed_w"]
    mb.box(u0, u1, d1p, dF, 0.0, hp, pave)
    kerb, fl = M.get("concrete_light"), M.get("flowers_red")
    s0, s1 = R["steps"]
    for k in range(ns):
        mb.box(s0, s1, dF, dF + (ns - k) * 0.3, 0.0, hp * (k + 1) / ns, M.get("white_paint"))
    for (a, b) in layout.subtract(u0, u1, [(s0, s1)]):
        mb.box(a, b, dF, dF + bw, 0.0, 0.3, kerb)
        _flower_bed(mb, a + 0.1, b - 0.1, dF + 0.1, dF + bw - 0.1, 0.3, hp + 0.4, fl)     # 花は床より 0.4 m 高く茂る(写真 02)
    for (a, b) in R["side_beds"]:
        mb.box(a, b, d1p, dF + bw, 0.0, hp + 0.1, kerb)
        _flower_bed(mb, a + 0.1, b - 0.1, d1p + 0.1, dF + bw - 0.1, hp + 0.1, hp + 0.4, fl)
    # 両脇の下り坂: 床の高さから広場へ
    dR = R["ramp_d1"]
    for (a, b) in R["ramps"]:
        mb.face(((a, d1p, hp), (b, d1p, hp), (b, dR, 0.0), (a, dR, 0.0)), pave)
        for u in (a, b):
            q = [(u, d1p, 0.0), (u, dR, 0.0), (u, d1p, hp)]
            mb.face(q if u == b else q[::-1], pave)


def _flower_bed(mb, u0, u1, d0, d1, z0, z1, fl, step=0.15):
    """花壇: 上の面を細かい格子にして高さを波と乱数で揺らした、こんもりした茂み(写真 02 の赤い葉)。乱数の種は位置から(毎回同じ形)。"""
    import random
    rng = random.Random(int(abs(u0) * 100 + abs(d0) * 7))
    nu, nd = max(1, int((u1 - u0) / step)), max(1, int((d1 - d0) / step))
    U = [u0 + (u1 - u0) * i / nu for i in range(nu + 1)]
    D = [d0 + (d1 - d0) * j / nd for j in range(nd + 1)]
    def edge(u, d):                                  # 縁から 0.3 m で丸く下がる(茂みの肩)
        e = min(u - u0, u1 - u, d - d0, d1 - d)
        return math.sqrt(max(0.0, min(1.0, e / 0.3) * (2 - min(1.0, e / 0.3))))
    H = [[z0 + 0.05 + (z1 - z0 - 0.05) * edge(u, d) * (0.88 + 0.07 * math.sin(u * 4.1 + d * 1.7) + 0.05 * math.sin(u * 9.3 - d * 6.1))
          + rng.uniform(-0.012, 0.012) for d in D] for u in U]
    for i in range(nu):
        for j in range(nd):
            mb.face(((U[i], D[j], H[i][j]), (U[i + 1], D[j], H[i + 1][j]), (U[i + 1], D[j + 1], H[i + 1][j + 1]),
                     (U[i], D[j + 1], H[i][j + 1])), fl)
    for i in range(nu):                                     # 前後の縁
        mb.face(((U[i], d0, z0), (U[i + 1], d0, z0), (U[i + 1], d0, H[i + 1][0]), (U[i], d0, H[i][0])), fl)
        mb.face(((U[i + 1], d1, z0), (U[i], d1, z0), (U[i], d1, H[i][nd]), (U[i + 1], d1, H[i + 1][nd])), fl)
    for j in range(nd):                                     # 左右の縁
        mb.face(((u0, D[j + 1], z0), (u0, D[j], z0), (u0, D[j], H[0][j]), (u0, D[j + 1], H[0][j + 1])), fl)
        mb.face(((u1, D[j], z0), (u1, D[j + 1], z0), (u1, D[j + 1], H[nu][j + 1]), (u1, D[j], H[nu][j])), fl)


def _flight(mb, p0, p1, w, steel, rail=True):
    """鉄の階段 1 本: p0 (下) から p1 (上) へ、幅 w。側桁 2 本、踏み板、両側の手すり(縦の格子)。局所座標。"""
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    L = math.hypot(dx, dy)
    tx, ty = dx / L, dy / L
    nx, ny = -ty, tx
    nst = max(2, round(dz / 0.18))
    for sgn in (-1, 1):
        o = (nx * sgn * w / 2, ny * sgn * w / 2)
        a = (p0[0] + o[0], p0[1] + o[1], p0[2] - 0.15)
        b = (p1[0] + o[0], p1[1] + o[1], p1[2] - 0.15)
        mb.bar(a, b, 0.08, 0.45, steel)
        if rail:
            mb.cyl((a[0], a[1], a[2] + 1.25), (b[0], b[1], b[2] + 1.25), 0.03, steel, n=5)
            nb = max(2, int(L / 0.12))
            for j in range(nb + 1):
                s = j / nb
                q = (a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s, a[2] + (b[2] - a[2]) * s)
                mb.box(q[0] - 0.01, q[0] + 0.01, q[1] - 0.01, q[1] + 0.01, q[2] + 0.2, q[2] + 1.25, steel, bottom=False)
    for k in range(nst):
        s = (k + 0.5) / nst
        cx, cy = p0[0] + dx * s, p0[1] + dy * s
        z = p0[2] + dz * (k + 1) / nst
        hl = L / nst / 2 + 0.02
        pts = [(cx + tx * a + nx * b, cy + ty * a + ny * b) for (a, b) in ((-hl, -w / 2), (hl, -w / 2), (hl, w / 2), (-hl, w / 2))]
        mb.face([(x, y, z) for (x, y) in pts], steel)
        mb.face([(x, y, z - 0.05) for (x, y) in pts[::-1]], steel)


def _south_stairs(mb, E, V, T, hp, di, steel):
    """南の鉄の階段(写真 02): 出入口の真下の踊り場(1 本の丸い柱)から左右へ下りる 2 本(「へ」の字)と、
    踊り場から裏の溝へ上る 1 本。溝の中(奥の壁より前)はコンクリートの段と床。"""
    l0, l1 = E["land_d"]
    dm = (l0 + l1) / 2
    for s in E["stairs"]:
        v = min(V, key=lambda v: abs((v["u0"] + v["u1"]) / 2 - s["vom_u"]))
        uc, zl, run = s["vom_u"], s["z"], s["run"]
        hw = (v["u1"] - v["u0"]) / 2 + 0.2
        # 踊り場と柱
        mb.box(uc - hw, uc + hw, l0, l1, zl - 0.25, zl, steel)
        mb.cyl((uc, dm, 0.0), (uc, dm, zl - 0.25), 0.15, steel, n=10)
        rail_c = M.get("grey_steel")
        mb.cyl((uc - hw, l1, zl + 1.1), (uc + hw, l1, zl + 1.1), 0.03, rail_c, n=5)
        for k in range(9):
            u = uc - hw + 2 * hw * k / 8
            mb.box(u - 0.012, u + 0.012, l1 - 0.012, l1 + 0.012, zl, zl + 1.1, rail_c, bottom=False)
        # 左右へ下りる 2 本(踊り場の後ろ寄りの帯)
        dw = 1.5
        dc = l1 - dw / 2 - 0.1
        _flight(mb, (uc + hw + run, dc, hp), (uc + hw, dc, zl), dw, steel)
        _flight(mb, (uc - hw - run, dc, hp), (uc - hw, dc, zl), dw, steel)
        # 裏の溝へ上る段: 踊り場の前の縁から出入口の床(横通路の高さ)まで
        zf = v["zf"]
        n = max(2, round((zf - zl) / 0.17))
        dtop = l0 - n * 0.3
        w = v["u1"] - v["u0"] - 0.1
        dout = di                                     # 奥の壁より前はコンクリートの段
        conc = M.get("concrete_light")
        for k in range(n):
            d1 = l0 - k * 0.3
            d0 = d1 - 0.3
            z = zl + (zf - zl) * (k + 1) / n
            if d0 >= dout:
                mb.box(uc - w / 2, uc + w / 2, d0, d1, z - 0.06, z, steel)
            else:
                mb.box(uc - w / 2, uc + w / 2, d0, d1, hp, z, conc)
        mb.box(uc - w / 2, uc + w / 2, v["d0"], dtop, hp, zf, conc)
        # 外の部分の側桁と手すり
        for sg in (-1, 1):
            u = uc + sg * w / 2
            a = (u, l0, zl - 0.15)
            b = (u, dout, zl + (zf - zl) * (l0 - dout) / (l0 - dtop) - 0.15)
            mb.bar(a, b, 0.06, 0.32, steel)
            mb.cyl((a[0], a[1], a[2] + 1.25), (b[0], b[1], b[2] + 1.25), 0.03, steel, n=5)
            # 奥の壁から踊り場までの両脇の灰色の壁(写真 02 の踊り場の奥の箱)
            x0, x1 = (u - 0.25, u - 0.05) if sg < 0 else (u + 0.05, u + 0.25)
            mb.box(x0, x1, di, l0 - 0.6, hp, b[2] + 1.4, M.get("wall_grey"))


def _obox(mb, a, t, n, ht, n0, n1, z0, z1, mat):
    """向きの任意な箱: 中心 a (u, d)、長さの向き t、外向き n(単位ベクトル)。t に ±ht、n に n0〜n1、高さ z0〜z1。"""
    def P(st, sn, z):
        return (a[0] + t[0] * st + n[0] * sn, a[1] + t[1] * st + n[1] * sn, z)
    ring = ((-ht, n0), (ht, n0), (ht, n1), (-ht, n1))
    for i in range(4):
        (s0, m0), (s1, m1) = ring[i], ring[(i + 1) % 4]
        mb.face((P(s0, m0, z0), P(s1, m1, z0), P(s1, m1, z1), P(s0, m0, z1)), mat)
    mb.face([P(st, sn, z1) for (st, sn) in ring], mat)


def _end_corner(name, c):
    """北・南のスタンドのメインスタンド側の角(写真 Kumagayarugby-03): 裏の帯が角で折れ、斜めの端にそって
    同じ高さのままメインスタンドの妻壁の手前まで続き、柱が支える。空中写真でもスタンドの斜めの端の外に帯の白い線がある。
    北の角は南と同じ形と仮定(推定)。"""
    E = config.load()["end_back"]
    st = layout.stand(name)
    xf = layout.xf(name)
    T = layout.treads(st)
    dE, zE = T[-1]["d1"], T[-1]["z"]
    ztop = zE + st.get("back_parapet", 0.0)
    zb = ztop - E["band_h"]
    bo, r = E["band_out"], E["band_r"]
    key = "u0" if len(st["u0"]) > 1 else "u1"
    (da, ua), (db, ub) = st[key][-2], st[key][-1]     # 最後の区間 = 後ろの斜めの縁(空中写真)
    sg = -1.0 if key == "u0" else 1.0             # 外向きの u の符号
    # 斜めの端の線: 前 (ua, da) → 後ろ (ub, db)。外向きの法線
    L = math.hypot(ub - ua, db - da)
    t = ((ub - ua) / L, (db - da) / L)
    n = (t[1], -t[0])
    if n[0] * sg < 0:
        n = (-n[0], -n[1])
    do = dE + bo
    # 外の線の角: 裏の帯の外の線 d = do と、斜めの端を bo だけ外へずらした線の交わり
    k = (do - (da + n[1] * bo)) / t[1]
    C = (ua + n[0] * bo + t[0] * k, do)
    d_end = E.get("corner_d_end", -5.0)            # メインの妻壁の 1 m 手前まで(X −64.5)
    k2 = (d_end - (da + n[1] * bo)) / t[1]
    Ept = (ua + n[0] * bo + t[0] * k2, d_end)
    u_cap = ub + sg * 0.0                          # 裏の帯の端(aE / bE)
    band = M.get("band_white")
    conc = M.get("concrete_light")
    mb = MB(xf)
    segs = [((u_cap - sg * 0.5, do), C, (0.0, 1.0)), (C, Ept, n)]
    for (A, B, nn) in segs:
        def P(s, off, z, A=A, B=B, nn=nn):
            return (A[0] + (B[0] - A[0]) * s + nn[0] * off, A[1] + (B[1] - A[1]) * s + nn[1] * off, z)
        quad = [P(0, 0, zb + r), P(1, 0, zb + r), P(1, 0, ztop), P(0, 0, ztop)]
        mb.face(quad, band)
        mb.face(quad[::-1], band)
        for i in range(6):
            a0, a1 = (math.pi / 2) * i / 6, (math.pi / 2) * (i + 1) / 6
            q = [(-r + r * math.cos(a), zb + r - r * math.sin(a)) for a in (a0, a1)]
            mb.face((P(0, q[0][0], q[0][1]), P(1, q[0][0], q[0][1]), P(1, q[1][0], q[1][1]), P(0, q[1][0], q[1][1])), band)
        w = bo + 0.6
        for z in (zb, ztop):
            f = [P(0, -r if z == zb else 0.0, z), P(1, -r if z == zb else 0.0, z), P(1, -w, z), P(0, -w, z)]
            mb.face(f if z == ztop else f[::-1], band)
        mb.face((P(0, -w, zb), P(1, -w, zb), P(1, -w, ztop), P(0, -w, ztop)), band)
    # 端の蓋(メインの側)
    def Pe(off, z):
        return (Ept[0] + n[0] * off, Ept[1] + n[1] * off, z)
    w = bo + 0.6
    mb.face((Pe(0, zb), Pe(-w, zb), Pe(-w, ztop), Pe(0, ztop)), band)
    # 柱(約 7 m おき)と、帯の目地
    Ls = math.hypot(Ept[0] - C[0], Ept[1] - C[1])
    tt = ((Ept[0] - C[0]) / Ls, (Ept[1] - C[1]) / Ls)
    m = max(1, int(Ls / 7.0))
    cw, cd = E["col_w"] / 2, E["col_d"]
    for i in range(m + 1):
        s = 1.0 + i * (Ls - 2.0) / m
        a = (C[0] + tt[0] * s, C[1] + tt[1] * s)
        _obox(mb, a, tt, n, cw, -cd, 0.0, 0.0, zb + 0.05, conc)
        lab = E.get(name, {}).get("corner_label") if isinstance(E.get(name), dict) else None
        if lab and i == 0:
            pos = xf @ Vector((a[0] + n[0] * 0.02, a[1] + n[1] * 0.02, 0.62 * zb))
            text_obj("gate_%s" % lab, lab, 0.55, M.get("text_dark"), c, pos, tuple(xf.to_3x3() @ Vector((n[0], n[1], 0.0))), extrude=0.01)
    joint = M.get("joint_dark")
    for i in range(1, int(Ls / 3.6)):
        s = i * Ls / int(Ls / 3.6)
        a = (C[0] + tt[0] * s, C[1] + tt[1] * s)
        _obox(mb, a, tt, n, 0.02, 0.0, 0.01, zb + r, ztop, joint)
    mb.build(f"end_corner_{name}", c)


def _main_south_stair(c):
    """メインスタンドの南の端の大階段(写真 Kumagayarugby-03・KumagayaRugbyGround-B_03)。平面は PLATEAU の棟
    ((−95.7, −63.5)〜(−94.0, −74.8)〜(−72.6, −75.6)〜(−72.3, −71.3)〜(−64.8, −70.9)〜(−64.8, −62.8)): 南の端 X −94 から北へ上り、
    X −76.7 で下段の横通路の高さ(4.44 m)のデッキに着く。デッキは X −64.8 のメインスタンドまで。幅 11.5 m(Y −63.5〜−75)。
    2 つの流れの間に踊り場、蹴上げに芝・スタンド・ボール・空の 1 枚の絵(階段グラフィック)、中間の手すり 2 本。段の寸法と踊り場の長さは推定(全体の長さは PLATEAU)。"""
    y0, y1 = -75.0, -63.5
    x_top, z_top = -76.7, 4.44
    n1 = 14
    rise = z_top / (2 * n1)
    run = 0.40
    land = 5.6
    mb = MB()
    pav = M.get("paving_light")
    riser = M.get("stair_graphic")         # 蹴上げに 1 枚の絵(株式会社コアの事例写真の並び。tools/make_stair_graphic.py)
    wall = M.get("concrete_light")
    x, z = x_top, z_top
    prof = [(x, z)]
    for k in range(2 * n1):
        if k == n1:
            mb.box(x - land, x, y0, y1, 0.0, z, pav)          # 踊り場
            x -= land
            prof.append((x, z))
        mb.box(x - run, x, y0, y1, 0.0, z - rise, pav)
        mb.box(x - 0.003, x, y0, y1, z - rise, z, riser, bottom=False)     # 蹴上げの絵
        x -= run
        z -= rise
        prof.append((x, z))
    xb = x
    prof = prof[::-1]
    # デッキ(PLATEAU の北の部分): 階段の上から X −64.8 まで。東の縁は X −72.4 から Y −71.1 へ細くなる
    mb.box(x_top, -72.4, y0, y1, 0.0, z_top, M.get("wall_grey"))
    mb.box(-72.4, -64.8, -71.1, y1 + 0.5, 0.0, z_top, M.get("wall_grey"))
    mb.box(x_top, -72.4, y0, y1, z_top - 0.02, z_top, pav)
    mb.box(-72.4, -64.8, -71.1, y1 + 0.5, z_top - 0.02, z_top, pav)
    # デッキの縁の腰壁(東と南)と手すり
    mb.box(x_top, -72.4, y0 - 0.25, y0, 0.0, z_top + 1.1, wall)
    mb.box(-72.65, -72.4, y0 - 0.25, -71.1, 0.0, z_top + 1.1, wall)
    mb.box(-72.4, -64.8, -71.35, -71.1, 0.0, z_top + 1.1, wall)
    # 両脇の壁(段より 1.0 m 上が上端の、斜めの白い壁)
    for yy, t in ((y0 - 0.3, 0.3), (y1, 0.3)):
        for (pa, pb) in zip(prof, prof[1:]):
            q = ((pa[0], yy, 0.0), (pb[0], yy, 0.0), (pb[0], yy, pb[1] + 1.0), (pa[0], yy, pa[1] + 1.0))
            mb.face(q, wall)
            mb.face(tuple((v[0], v[1] + t, v[2]) for v in q[::-1]), wall)
            mb.face(((pa[0], yy, pa[1] + 1.0), (pb[0], yy, pb[1] + 1.0), (pb[0], yy + t, pb[1] + 1.0), (pa[0], yy + t, pa[1] + 1.0)), wall)
        mb.box(xb - 0.3, xb, yy, yy + t, 0.0, prof[0][1] + 1.0, wall)
    # 手すり: 両脇の壁の上と、中間に 2 本(支柱つき)
    alu = M.get("aluminium")
    for yy in (y0 - 0.15, y1 + 0.15):
        for (pa, pb) in zip(prof, prof[1:]):
            mb.cyl((pa[0], yy, pa[1] + 1.1), (pb[0], yy, pb[1] + 1.1), 0.03, alu, n=6)
    for i in (1, 2):
        yy = y0 + (y1 - y0) * i / 3
        for (pa, pb) in zip(prof, prof[1:]):
            mb.cyl((pa[0], yy, pa[1] + 0.85), (pb[0], yy, pb[1] + 0.85), 0.025, alu, n=6)
        for pa in prof[::3]:
            mb.cyl((pa[0] - 0.2, yy, pa[1]), (pa[0] - 0.2, yy, pa[1] + 0.85), 0.022, alu, n=6)
    # 階段の右(東)の下のチケット売り場(写真: 階段の右の壁の下、正面は南、上に濃い灰色のひさしと「TICKET & INFORMATION」)。
    # 正面は階段の下の端より北(写真で階段の下の端が手前に出る)。大きさは写真の比(±1 m)
    xf_, xb_ = -79.5, -70.5
    mb.box(xf_, xb_, -86.0, -76.2, 0.0, 3.4, M.get("wall_grey"))
    for yw in (-84.6, -81.4):
        mb.box(xf_ - 0.05, xf_, yw, yw + 2.6, 0.9, 2.4, M.get("glass_dark"))
    mb.box(xf_ - 1.6, xb_, -87.5, -76.0, 3.4, 3.75, M.get("dark_steel"))
    mb.build("main_south_stair", c)
    text_obj("sign_ticket", "TICKET & INFORMATION", 0.22, M.get("white_paint"), c, (xf_ - 1.62, -81.8, 3.57), (-1.0, 0.0, 0.0), extrude=0.005)


# 南の広場の西の花壇と、ラグビーワールドカップ 2019 開催記念のモニュメント(道しるべ)。
# 写真「ラグビーワールドカップ開催記念のモニュメント (53373674467)」(Nori Norisa、2023-11-11、CC BY 2.0)と国土地理院の空中写真。
# 花壇: 空中写真の茶色のくさび形(東の辺は Y 41.6 でまっすぐ、北の先は X −82、南は X −106、西の辺は斜め、±1 m)。
# 道しるべ: 解いたカメラ(tools/cams/mon.json)の 3.45 m 先(±1 m)。柱の太さ 0.2 m、板の長さ 1.0 m・高さ 0.3 m と各板の高さは
# 同じ写真の比から(±15%)。板の向きは各国の首都への大圏の方角(札の距離と 1 km 以内で合う。南アフリカはケープタウン)。
# 札の文字は写真のとおり(チームの紋章は描かない)。府中の会社のチームの札は距離だけ。青い札は写真で横向きで読めないので文字なし
SW_BED = [(-82.0, 41.6), (-106.0, 41.6), (-106.0, 48.4), (-104.8, 49.2), (-100.0, 49.2)]
MONUMENT = (-101.6, 45.0)
# (向き θ 度 = +X から反時計回り、高さ、地の色、文字の色、[(文字, 大きさ, 板の長さに対する位置 0〜1, 上下)])
MON_BOARDS = [
    (203.5, 3.95, "sign_maroon", "text_white", [("63 km", 0.10, 0.45, 0.0)]),
    (226.2, 3.55, "sign_blue", None, []),
    (99.7, 3.25, "sign_sa_green", "sign_yellow", [("14,720 km", 0.055, 0.22, 0.0), ("南アフリカ", 0.06, 0.62, 0.05), ("スプリングボクス", 0.035, 0.62, -0.07)]),
    (31.0, 2.85, "sign_maroon", "text_white", [("Russia", 0.06, 0.30, 0.04), ("Bears", 0.035, 0.30, -0.07), ("7,420 km", 0.05, 0.75, 0.0)]),
    (265.2, 2.40, "sign_sky", "text_dark", [("Uruguay", 0.06, 0.30, 0.04), ("Los Teros", 0.035, 0.30, -0.07), ("18,600 km", 0.065, 0.74, 0.0)]),
    (265.0, 2.03, "sign_sky", "text_white", [("Argentina", 0.06, 0.30, 0.04), ("Los Pumas", 0.035, 0.30, -0.07), ("18,395 km", 0.065, 0.74, 0.0)]),
    (326.3, 1.66, "sign_usa", "text_dark", [("USA", 0.06, 0.30, 0.04), ("Eagles", 0.035, 0.30, -0.07), ("10,870 km", 0.06, 0.74, 0.0)]),
]


def _bed_poly(mb, poly, z0, z1, mat, step=0.2, seed=7):
    """多角形の花壇: 格子の升ごとに中が多角形の中なら上の面を置き、外と接する辺に縁の面を立てる。高さは波と乱数(種は固定)。"""
    import random
    rng = random.Random(seed)
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    x0, y0 = min(xs), min(ys)
    nx, ny = int((max(xs) - x0) / step) + 1, int((max(ys) - y0) / step) + 1
    ins = [[surround._inside((x0 + (i + 0.5) * step, y0 + (j + 0.5) * step), poly) for j in range(ny)] for i in range(nx)]
    H = [[z1 - 0.08 + 0.05 * math.sin(i * 0.5 + j * 0.23) + 0.025 * math.sin(i * 1.3 - j * 0.9) + rng.uniform(-0.02, 0.02)
          for j in range(ny + 1)] for i in range(nx + 1)]
    X = lambda i: x0 + i * step
    Y = lambda j: y0 + j * step
    for i in range(nx):
        for j in range(ny):
            if not ins[i][j]:
                continue
            mb.face(((X(i), Y(j), H[i][j]), (X(i + 1), Y(j), H[i + 1][j]), (X(i + 1), Y(j + 1), H[i + 1][j + 1]),
                     (X(i), Y(j + 1), H[i][j + 1])), mat)
            if i == 0 or not ins[i - 1][j]:
                mb.face(((X(i), Y(j + 1), z0), (X(i), Y(j), z0), (X(i), Y(j), H[i][j]), (X(i), Y(j + 1), H[i][j + 1])), mat)
            if i == nx - 1 or not ins[i + 1][j]:
                mb.face(((X(i + 1), Y(j), z0), (X(i + 1), Y(j + 1), z0), (X(i + 1), Y(j + 1), H[i + 1][j + 1]), (X(i + 1), Y(j), H[i + 1][j])), mat)
            if j == 0 or not ins[i][j - 1]:
                mb.face(((X(i), Y(j), z0), (X(i + 1), Y(j), z0), (X(i + 1), Y(j), H[i + 1][j]), (X(i), Y(j), H[i][j])), mat)
            if j == ny - 1 or not ins[i][j + 1]:
                mb.face(((X(i + 1), Y(j + 1), z0), (X(i), Y(j + 1), z0), (X(i), Y(j + 1), H[i][j + 1]), (X(i + 1), Y(j + 1), H[i + 1][j + 1])), mat)


def _monument(c):
    mb = MB()
    _bed_poly(mb, SW_BED, -0.09, 0.42, M.get("bed_dry"), step=0.15)
    kerb = M.get("concrete_light")
    for p, q in zip(SW_BED, SW_BED[1:] + SW_BED[:1]):             # 縁石(高さ 0.12 m、幅 0.15 m)
        L = math.dist(p, q)
        ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = uy * 0.15, -ux * 0.15
        a, b = (p[0] - nx / 2, p[1] - ny / 2), (q[0] - nx / 2, q[1] - ny / 2)
        quad = [(a[0], a[1]), (b[0], b[1]), (b[0] + nx, b[1] + ny), (a[0] + nx, a[1] + ny)]
        mb.face([(x, y, 0.12) for (x, y) in quad], kerb)
        for k in range(4):
            (xa, ya), (xb, yb) = quad[k], quad[(k + 1) % 4]
            mb.face(((xa, ya, -0.09), (xb, yb, -0.09), (xb, yb, 0.12), (xa, ya, 0.12)), kerb)
    mx, my = MONUMENT
    brown = M.get("mon_pole")
    mb.cyl((mx, my, -0.09), (mx, my, 4.05), 0.1, brown, n=12, caps=True)
    mb.cyl((mx, my, 3.0), (mx, my, 3.3), 0.115, brown, n=12, caps=True)       # 継ぎ目の帯(写真)
    th_, hh = 0.03, 0.3
    for (deg, z, bg, fg, texts) in MON_BOARDS:
        a = math.radians(deg)
        e = (math.cos(a), math.sin(a))
        n = (-e[1], e[0])
        P = lambda s, v, w: (mx + e[0] * s + n[0] * w, my + e[1] * s + n[1] * w, z + v)
        out = [(0.1, -hh / 2), (0.82, -hh / 2), (1.0, 0.0), (0.82, hh / 2), (0.1, hh / 2)]
        bgm = M.get(bg)
        mb.face([P(s, v, th_ / 2) for (s, v) in out], bgm)
        mb.face([P(s, v, -th_ / 2) for (s, v) in out[::-1]], bgm)
        for k in range(len(out)):
            (sa, va), (sb, vb) = out[k], out[(k + 1) % len(out)]
            mb.face((P(sa, va, -th_ / 2), P(sb, vb, -th_ / 2), P(sb, vb, th_ / 2), P(sa, va, th_ / 2)), M.get("sign_white"))
        if fg:
            for side in (1, -1):
                nn = (n[0] * side, n[1] * side, 0.0)
                for (txt, hgt, pos, dv) in texts:
                    s = 0.1 + 0.72 * pos
                    jp = any(ord(ch) > 0x3000 for ch in txt)
                    text_obj("mon_" + txt, txt, hgt, M.get(fg), c, P(s, dv, side * (th_ / 2 + 0.004)), nn, jp=jp,
                             max_width=0.36 if pos < 0.5 else 0.34, align="CENTER")
    # てっぺんのラグビーボール形の札「SAITAMA KUMAGAYA」(白に青緑の縁)
    zb = 4.25
    a = math.radians(120.0)
    e = (math.cos(a), math.sin(a))
    n = (-e[1], e[0])
    ell = [(0.32 * math.cos(2 * math.pi * k / 20), 0.2 * math.sin(2 * math.pi * k / 20)) for k in range(20)]
    for side in (1, -1):
        pts = [(mx + e[0] * u + n[0] * side * 0.015, my + e[1] * u + n[1] * side * 0.015, zb + v) for (u, v) in ell]
        mb.face(pts if side > 0 else pts[::-1], M.get("sign_white"))
        text_obj("mon_ball", "SAITAMA\nKUMAGAYA", 0.055, M.get("text_dark"), c,
                 (mx + n[0] * side * 0.02, my + n[1] * side * 0.02, zb), (n[0] * side, n[1] * side, 0.0), max_width=0.42)
    mb.cyl((mx, my, 4.05), (mx, my, zb - 0.18), 0.03, brown, n=6)
    # 案内の板(青い縁の白い板、柱の前、0.5 × 0.62 m)
    a = math.radians(218.0)                        # 写真で正面を向く(カメラの方)
    nrm = (math.cos(a), math.sin(a))
    tx, ty = -nrm[1], nrm[0]
    zc, w2, h2 = 1.14, 0.25, 0.31
    Q = lambda u, v, o: (mx + nrm[0] * (0.12 + o) + tx * u, my + nrm[1] * (0.12 + o) + ty * u, zc + v)
    mb.face((Q(-w2, -h2, 0.0), Q(w2, -h2, 0.0), Q(w2, h2, 0.0), Q(-w2, h2, 0.0))[::-1], M.get("sign_blue"))
    mb.face((Q(-w2 + 0.03, -h2 + 0.03, 0.004), Q(w2 - 0.03, -h2 + 0.03, 0.004), Q(w2 - 0.03, h2 - 0.1, 0.004),
             Q(-w2 + 0.03, h2 - 0.1, 0.004))[::-1], M.get("sign_white"))
    for (txt, hgt, v) in (("ラグビーワールドカップ 2019/ 埼玉・熊谷開催記念", 0.018, 0.13), ("埼玉県・熊谷市", 0.016, -0.24)):
        text_obj("mon_plate", txt, hgt, M.get("text_dark"), c, Q(0.0, v, 0.008), (nrm[0], nrm[1], 0.0), jp=True, max_width=0.42)
    for k in range(6):                             # 試合の一覧の行(細い線で表す)
        v = 0.06 - k * 0.045
        mb.face((Q(-0.19, v - 0.006, 0.006), Q(0.19, v - 0.006, 0.006), Q(0.19, v + 0.006, 0.006), Q(-0.19, v + 0.006, 0.006))[::-1],
                M.get("text_dark"))
    mb.build("sw_monument", c)


def _nw_parking(c):
    """北西の白いかまぼこ屋根の建物と青い屋根の建物のまわりの駐車場(空中写真、surround.KG_NW_PARKING)。
    区画の白線は空中写真の車の列から(東の列は Y 35〜45 で X 125〜165、上の列は X 175〜195。間隔 2.5 m、±1 m)"""
    mb = MB()
    poly = surround.KG_NW_PARKING
    mb.face([(x, y, -0.088) for (x, y) in poly[::-1]], M.get("asphalt"))
    white = M.get("line_white")
    for (x0, x1, y0, y1, along) in ((125.0, 165.0, 35.5, 40.5, "x"), (125.0, 165.0, 41.0, 46.0, "x"), (176.0, 196.0, 92.0, 97.0, "x"),
                                    (176.0, 196.0, 98.0, 103.0, "x")):
        x = x0
        while x <= x1 + 1e-6:
            mb.rect(x - 0.06, x + 0.06, y0, y1, -0.082, white)
            x += 2.5
    mb.build("nw_parking", c)
