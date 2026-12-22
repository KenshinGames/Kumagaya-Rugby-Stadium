"""②グラウンド: 芝、ライン、ゴールポストとパッド、フラッグ、芝の外の帯(ベンチは寸法があれば)。"""
import math

from . import config, materials as M
from .util import MB, coll, text_obj

Z_LINE = 0.012


def build():
    cfg = config.load()
    c = coll("pitch")
    _turf(cfg, c)
    _lines(cfg, c)
    _goals(cfg, c)
    _flags(cfg, c)
    if "benches" in cfg:
        _benches(cfg, c)


EAST_DROP = 0.28


def gz(x, y):
    """グラウンドの高さ。メイン側だけ、タッチラインの外から壁へ向かって 0.28 m 下がる(写真 K01・K04・K07 の 3 枚で、壁の裾が芝の線より 0.25〜0.30 m 低い)。
    バックスタンド側は、写真 K25 の看板の足もとが芝とほぼ同じ高さなので平ら(±0.1 m)。"""
    if y > -35.0:
        return 0.0
    t = min(1.0, (-35.0 - y) / 7.5)
    e = min(1.0, max(0.0, (abs(x) - 60.0) / 6.0))
    return -EAST_DROP * (t * t * (3 - 2 * t)) * (1 - e * e * (3 - 2 * e))


def _turf(cfg, c):
    t = cfg["turf"]
    y_ = -35.0
    mb = MB()
    mb.rect(t["x_min"], t["x_max"], y_, t["y_max"], 0.0, M.get("grass"))
    # 芝の外の人工芝の帯。スタンドの下までのばしておく(外側はスタンドが隠す)
    ap = MB()
    x0, x1, y0, y1 = t["apron"]
    ap.rect(x0 - 3, x1 + 3, y_, y1 + 3, -0.012, M.get("apron"))
    xs = [x0 - 3, t["x_min"], -66, -64.5, -63, -61.5, -60, 60, 61.5, 63, 64.5, 66, t["x_max"], x1 + 3]
    ys = [y_, -36.5, -38, -39.5, t["y_min"], -41.5, -42.5, y0 - 3]
    for a, b in zip(xs, xs[1:]):
        for q, p in zip(ys, ys[1:]):
            grass = q > t["y_min"] - 1e-6 and p >= t["y_min"] - 1e-6 and a >= t["x_min"] - 1e-6 and b <= t["x_max"] + 1e-6
            d = 0.0 if grass else -0.012
            (mb if grass else ap).face(((a, p, gz(a, p) + d), (b, p, gz(b, p) + d), (b, q, gz(b, q) + d), (a, q, gz(a, q) + d)), M.get("grass" if grass else "apron"))
    mb.build("turf", c)
    ap.build("apron", c)


def _lines(cfg, c):
    f = cfg["field"]
    hl, hw = f["length"] / 2, f["width"] / 2
    dg = hl + f["in_goal_depth"]
    w = f["line_width"]
    dash = f["dash_length"]
    mat = M.get("line_white")
    mb = MB()

    def along_x(x0, x1, y):
        mb.rect(x0, x1, y - w / 2, y + w / 2, Z_LINE, mat)

    def along_y(x, y0, y1):
        mb.rect(x - w / 2, x + w / 2, y0, y1, Z_LINE, mat)

    # 実線: タッチライン(インゴール含む)、ゴールライン、デッドボールライン、ハーフウェイ、22 m
    for s in (-1, 1):
        along_x(-dg, dg, s * hw)
        along_y(s * hl, -hw, hw)
        along_y(s * dg, -hw, hw)
        along_y(s * (hl - f["line_22m_from_goal"]), -hw, hw)
    along_y(0.0, -hw, hw)
    along_x(-f["centre_mark_length"] / 2, f["centre_mark_length"] / 2, 0.0)

    y5 = hw - f["line_5m_from_touch"]
    y15 = hw - f["line_15m_from_touch"]
    x10 = f["line_10m_from_halfway"]
    x22 = hl - f["line_22m_from_goal"]
    x5 = hl - f["line_5m_from_goal"]

    # 10 m ライン(破線)
    for s in (-1, 1):
        for yc in (-y5, -y15, -10.0, 0.0, 10.0, y15, y5):
            along_y(s * x10, yc - dash / 2, yc + dash / 2)

    # 5 m・15 m ライン(破線)。ハーフウェイ・10 m・22 m と交わる所、ゴール前 5 m から内へ
    for sy in (-1, 1):
        for y in (y5, y15):
            for xc in (0.0, -x10, x10, -x22, x22):
                along_x(xc - dash / 2, xc + dash / 2, sy * y)
            for sx in (-1, 1):
                along_x(sx * x5, sx * (x5 - dash), sy * y)

    # ゴールラインの 5 m 手前の破線(6 本)
    ps = cfg["goal"]["post_spacing"] / 2
    for sx in (-1, 1):
        for yc in (-y5, -y15, y15, y5):
            along_y(sx * x5, yc - dash / 2, yc + dash / 2)
        along_y(sx * x5, ps - 2.5, ps + 2.5)
        along_y(sx * x5, -ps - 2.5, -ps + 2.5)
    mb.build("lines", c)


def _goals(cfg, c):
    f, g = cfg["field"], cfg["goal"]
    hl = f["length"] / 2
    ps = g["post_spacing"] / 2
    white = M.get("white_paint")
    mb = MB()
    pads = MB()
    for sx in (-1, 1):
        x = sx * hl
        for sy in (-1, 1):
            y = sy * ps
            mb.cyl((x, y, 0), (x, y, g["post_height"]), g["post_radius_bottom"], white, n=16,
                   r1=g["post_radius_top"], caps=True)
            p = g["pad_size"] / 2
            ph = g["pad_height"]
            # パッドはポストを包み、フィールド側へ少し出る
            pads.box(x - p, x + p, y - p, y + p, 0.0, ph, M.get("pad_red"))
            for (nx, ny) in ((1, 0), (-1, 0), (0, 1), (0, -1)):          # 縦書きの文字(写真は実在の会社名。架空の名前にした)
                for k, ch in enumerate("ホシノカワ"):
                    text_obj("pad_%d_%d_%d%d_%d" % (sx, sy, nx, ny, k), ch, 0.27, M.get("text_white"), c,
                             (x + nx * (p + 0.004), y + ny * (p + 0.004), ph - 0.27 - k * 0.355), (nx, ny, 0), jp=True)
        mb.cyl((x, -ps, g["crossbar_height"]), (x, ps, g["crossbar_height"]), g["crossbar_radius"], white, n=12)
    mb.build("goal_posts", c, smooth=True)
    pads.build("goal_pads", c)


def _flags(cfg, c):
    f, fl = cfg["field"], cfg["flags"]
    hl, hw = f["length"] / 2, f["width"] / 2
    dg = hl + f["in_goal_depth"]
    off = fl["offset_outside_touch"]
    x22 = hl - f["line_22m_from_goal"]
    pts = []
    for sy in (-1, 1):
        for sx in (-1, 1):
            pts.append((sx * hl, sy * hw))            # ゴールラインとタッチラインの角
            pts.append((sx * dg, sy * hw))            # デッドボールラインの角
            pts.append((sx * x22, sy * (hw + off)))   # 22 m
        pts.append((0.0, sy * (hw + off)))            # ハーフウェイ
    mb = MB()
    h = fl["post_height"]
    for (x, y) in pts:
        h = fl["post_height"] + gz(x, y)
        mb.cyl((x, y, gz(x, y)), (x, y, h), 0.014, M.get("flag_pole"), n=8, caps=True)
        mb.cyl((x, y, gz(x, y)), (x, y, gz(x, y) + 0.22), 0.022, M.get("cup_black"), n=8)
        # 旗は風がなく、たれている(写真 SS2・K04)。ひだを 6 つに折る
        sy = 1 if y > 0 else -1
        W, H = fl["flag_w"], fl["flag_h"]
        G = []
        for i in range(7):
            v = i / 6
            G.append([(x - W * 0.62 * u / 3 * (1 - 0.25 * v) + 0.02 * math.sin(u * 2.4 + v * 2) * u / 3, y + sy * W * 0.42 * u / 3 * (0.5 + 0.5 * math.sin(math.pi * min(1, v + 0.25))), h - 0.02 - (H + 0.10) * v - 0.12 * u / 3 * (1 - v * 0.3)) for u in range(4)])
        for i in range(6):
            for u in range(3):
                mb.face((G[i][u], G[i + 1][u], G[i + 1][u + 1], G[i][u + 1]), M.get("pad_white"))
    mb.build("flags", c)


def _benches(cfg, c):
    """控えのベンチ(写真 K04・K01): 白い細い骨、後ろの壁から前へ丸くかぶさる透明な屋根、青い座席の列。"""
    b = cfg["benches"]
    frame, clear, seat, blk = M.get("white_steel"), M.get("glass_rail"), M.get("kseat_blue"), M.get("cup_black")
    h, dp = b["height"], b["depth"]
    yb = b["y"] - dp / 2                                                # 後ろ(メイン側)
    mb = MB()
    prof = [(yb, 0.05), (yb, 0.55), (yb - 0.02, 1.05), (yb + 0.08, 1.5), (yb + 0.32, 1.82), (yb + 0.7, h - 0.02), (yb + 1.15, h), (yb + dp + 0.05, h - 0.09)]
    for (x0, x1) in b["x"]:
        for p, q in zip(prof, prof[1:]):
            mb.face(((x0, *p), (x1, *p), (x1, *q), (x0, *q)), clear)
        for x in (x0, x1):
            mb.face([(x, *p) for p in prof] + [(x, yb + dp - 0.4, 1.2), (x, yb + dp - 0.55, 0.05)], clear)
            for (p, q) in ((prof[-1], (yb + dp - 0.4, 1.2)), ((yb + dp - 0.4, 1.2), (yb + dp - 0.55, 0.05))):
                mb.bar((x, *p), (x, *q), 0.05, 0.05, frame)
        n = int(round((x1 - x0) / 1.55))
        for k in range(n + 1):
            x = x0 + (x1 - x0) * k / n
            for p, q in zip(prof, prof[1:]):
                mb.bar((x, *p), (x, *q), 0.045, 0.045, frame)
        for p in (prof[1], prof[3], prof[5], prof[-1]):
            mb.bar((x0, *p), (x1, *p), 0.04, 0.04, frame)
        m = int((x1 - x0 - 0.3) / 0.52)
        for k in range(m):
            x = x0 + 0.15 + (x1 - x0 - 0.3) * (k + 0.5) / m
            mb.box(x - 0.21, x + 0.21, yb + 0.35, yb + 0.80, 0.42, 0.50, seat)
            mb.box(x - 0.21, x + 0.21, yb + 0.28, yb + 0.36, 0.46, 0.92, seat)
        mb.box(x0 + 0.1, x1 - 0.1, yb + 0.45, yb + 0.52, 0.3, 0.42, blk)
        mb.box(x0, x1, yb - 0.05, yb + dp - 0.45, 0.0, 0.05, M.get("concrete_strip"))
    mb.build("benches", c).location.z = gz(0.0, b["y"])
