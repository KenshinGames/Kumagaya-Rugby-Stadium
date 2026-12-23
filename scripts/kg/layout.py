"""スタンドの平面と断面。stands.py・seats.py・details.py・front.py・exterior.py が共通で使う。

10 回目に作り直した。1 つのスタンドは、まっすぐな部分(<名前>)と、端で折れた先の面(<名前>_c<端>、2 つ目は <名前>_c<端>_2)からなる。
どの面も同じ断面(segments)を持ち、折れ目(二等分線)で段の高さがぴったりつながる。
dimensions.json の stands の書き方:
  span      まっすぐな部分の前の端 [u0, u1]
  facets    端で折れた先の面の一覧。at = 前の面の前の線の上での折れ目の位置(外へ正)、alpha = 折れる角度(グラウンドの側へ)、
            aisles = 縦通路の位置(自分の局所座標、外へ正)、voms = 出入口、clip = 切る線(世界座標の |X|, |Y|)
  facet_sides  折れた面のある端(0 = u0 の端、1 = u1 の端)
  clip      まっすぐな部分を切る線(世界座標の |X|, |Y|。両端に同じ線)
  back      後ろの縁の深さ(まっすぐな部分は X で変わる弧、折れた面は一定)
縦通路は {"lower": [...], "upper": [...]}(横通路の下と上)か、共通の一覧。[u, 幅] と書くと幅を変えられる。
局所座標 (u, d): u = 左右、d = 前の壁から外へ。
"""
import math

from mathutils import Matrix, Vector

from . import config
from .util import stand_xf

_cache = {}


def _bases():
    return [n for n, st in config.load()["stands"].items() if isinstance(st, dict) and "side" in st]


def names():
    """作るスタンドの名前(折れた先の面を含む)。"""
    out = []
    for n in _bases():
        out.append(n)
        st = config.load()["stands"][n]
        for k in st.get("facet_sides", []):
            for i in range(len(st["facets"])):
                out.append("%s_c%d%s" % (n, k, "" if i == 0 else "_%d" % (i + 1)))
    return out


def base_name(name):
    return name.split("_c")[0]


def _split(name):
    """<名前>_c<端>_<番号> を (名前, 端, 番号 0〜) に分ける。まっすぐな部分は端が None。"""
    if "_c" not in name:
        return name, None, -1
    b, r = name.split("_c")
    p = r.split("_")
    return b, int(p[0]), (int(p[1]) - 1 if len(p) > 1 else 0)


def back_arc(P, x):
    """バックスタンドの後ろの外の縁の深さ(南北同じ形の弧)。縁の高さはこれで決まる。"""
    B = P["back"]
    return B["d_out"] - B["sag"] * (x / B["x_ref"]) ** 2


def north_in(P, x):
    """北半分だけ、縁が弧より内側にある分(写真 06 と、傾きを直した空中写真の両方で同じ)。"""
    B = P["back"]
    return B.get("north_in", 0.0) * (x / 60.0) ** 2 if x > 0 else 0.0


def back_out(P, x):
    """バックスタンドの後ろの外の縁の深さ(まっすぐな部分)。"""
    return back_arc(P, x) - north_in(P, x)


def seat_line(name):
    """後ろの縁のあるスタンドで、席を置ける範囲の後ろの線 [(u, d)](縁の外の線から seat_set 内。その外は通り道)。"""
    B = config.load()["stands"][stand(name)["_base"]].get("back")
    return [(u, o - B["seat_set"]) for (u, o, i, z) in rim(name)] if B else None


def back_z(P, d_out):
    """後ろの外の縁の高さ。弧の部分は深さに比例してゆるく下がり、折れた面で端の高さまで下がる。"""
    B = P["back"]
    dk = P["facets"][0]["out"][0]                          # 弧の端(折れ目)の深さ
    zk = B["z_out"] - B["slope"] * (B["d_out"] - dk)
    if d_out >= dk:
        return B["z_out"] - B["slope"] * (B["d_out"] - d_out)
    return B["z_end"] + (zk - B["z_end"]) * max(0.0, (d_out - B["d_end"]) / (dk - B["d_end"]))


def rim(name, n=48):
    """後ろの縁の点の一覧 [(u, 外の縁の d, 内の壁の d, 外の縁の z)](局所座標、u の小さい順)。back のあるスタンドだけ。"""
    st = stand(name)
    P = config.load()["stands"][st["_base"]]
    if st["_k"] is None:
        t = [math.tan(math.radians(P["facets"][0]["alpha"]) / 2)] * 2
        ends = []
        for k in (0, 1):                                  # 折れ目の線と弧の交わり
            u = abs(P["span"][k])
            for _ in range(20):
                u = abs(P["span"][k]) + t[k] * back_out(P, u)
            ends.append(-u if k == 0 else u)
        U = [ends[0] + (ends[1] - ends[0]) * j / n for j in range(n + 1)]
        return [(u, back_out(P, u), back_out(P, u) - P["back"]["cap_w"], back_z(P, back_arc(P, u))) for u in U]
    g = north_in(P, P["back"]["x_ref"]) if st["_k"] == 1 else 0.0
    z0, z1 = [back_z(P, o) for o in P["facets"][st["_i"]]["out"]]
    o0, o1 = [o - g for o in P["facets"][st["_i"]]["out"]]
    (a0, a1), (b0, b1) = st["_edge"](o0), st["_edge"](o1)
    sg = -1.0 if st["_k"] == 0 else 1.0
    p = (a0 if sg > 0 else a1, o0)
    q = (b1 if sg > 0 else b0, o1)
    w = P["back"]["cap_w"]
    R = [(p[0], o0, o0 - w, z0), (q[0], o1, o1 - w, z1)]
    return R if sg > 0 else R[::-1]


def _sect_depth(st):
    d = 0.0
    for seg in st["segments"]:
        d += seg[1] * seg[2] if seg[0] == "rows" else (seg[1] if seg[0] == "flat" else 0.0)
    return d


def stand(name):
    if name not in _cache:
        _cache[name] = _make(name)
    return _cache[name]


def _frames(base, k):
    """端 k の折れた面の局所座標の行列(親の局所座標へ)の一覧。"""
    P = config.load()["stands"][base]
    sg = -1.0 if k == 0 else 1.0
    m = Matrix.Identity(4)
    out = []
    for i, F in enumerate(P["facets"]):
        at = abs(P["span"][k]) if i == 0 else F["at"]
        m = m @ Matrix.Translation((sg * at, 0.0, 0.0)) @ Matrix.Rotation(-sg * math.radians(F["alpha"]), 4, "Z")
        out.append(m.copy())
    return out


def _half(p, n, c):
    """n·p >= c の側を残す関数。"""
    return lambda q: n[0] * q[0] + n[1] * q[1] - c


def _make(name):
    base, k, i = _split(name)
    P = config.load()["stands"][base]
    st = dict(P)
    dE = _sect_depth(P)
    big = 200.0
    m0 = stand_xf(P["side"], P["wall"])
    st["_base"], st["_k"], st["_i"] = base, k, i
    if k is None:
        st["_xf"] = m0
        poly = [(-big, 0.0), (big, 0.0), (big, dE), (-big, dE)]
        for kk in (0, 1):
            sg = -1.0 if kk == 0 else 1.0
            u = P["span"][kk]
            if kk in P.get("facet_sides", []):
                t = math.tan(math.radians(P["facets"][0]["alpha"]) / 2)
                poly = _clip(poly, lambda q, sg=sg, u=u, t=t: abs(u) + q[1] * t - sg * q[0])
            else:
                poly = _clip(poly, lambda q, sg=sg, u=u: sg * (u - q[0]))
        if "end_w" in P:                                 # 南北の西の端(斜めに開く壁の内の面)
            E = P["end_w"]
            (x0, y0), (x1, y1) = [p[:2] for p in E["wall"][:2]]
            k = E["t"] / math.cos(math.atan2(y1 - y0, x1 - x0))
            w = abs(P["wall"])
            sw = 1.0 if P["wall"] < 0 else -1.0          # 南は u = +Y、北は u = -Y
            poly = _clip(poly, lambda q: (y0 - k + (y1 - y0) * (q[1] + w - x0) / (x1 - x0)) - sw * q[0])
        for ln in P.get("clip", []):
            for sx in (-1.0, 1.0):
                poly = _clip(poly, _line_local(st["_xf"], ln, sx, P))
        st["_poly"] = poly
        if "back" in P:                                  # 後ろの縁の弧の内側だけ残す
            _cache[name] = st
            R = rim(name)
            for (x0, _, y0, _), (x1, _, y1, _) in zip(R, R[1:]):
                poly = _clip(poly, lambda q, x0=x0, x1=x1, y0=y0, y1=y1: (y0 + (y1 - y0) * (q[0] - x0) / (x1 - x0)) - q[1])
            st["_poly"] = poly
        return st
    sg = -1.0 if k == 0 else 1.0
    F = P["facets"][i]
    st["_xf"] = m0 @ _frames(base, k)[i]
    poly = [(-big, 0.0), (big, 0.0), (big, dE), (-big, dE)]
    t = math.tan(math.radians(F["alpha"]) / 2)
    poly = _clip(poly, lambda q: sg * q[0] + q[1] * t)                      # 内の折れ目
    if i + 1 < len(P["facets"]):                                            # 外の折れ目
        G = P["facets"][i + 1]
        t2 = math.tan(math.radians(G["alpha"]) / 2)
        poly = _clip(poly, lambda q: G["at"] + q[1] * t2 - sg * q[0])
    for ln in F.get("clip", []):
        poly = _clip(poly, _line_local(st["_xf"], ln, None, P))
    st["_poly"] = poly
    if "back" in P:
        whole = list(poly)
        st["_edge"] = lambda d: _poly_span(whole, d)
        _cache[name] = st
        (x0, _, y0, _), (x1, _, y1, _) = rim(name)
        st["_poly"] = _clip(poly, lambda q: (y0 + (y1 - y0) * (q[0] - x0) / (x1 - x0)) - q[1])
    st["aisle_us"] = {key: [([sg * v[0], v[1]] if isinstance(v, list) else sg * v) for v in F.get("aisles", {}).get(key, [])]
                      for key in ("lower", "upper")}
    st["top_row"] = F.get("top_row")
    st["voms"] = [dict(v, us=[sg * u for u in v["us"]], nos=[v["nos"][k]] if v.get("nos") else None) for v in F.get("voms", [])]
    for key in ("deck", "vip"):
        st.pop(key, None)
    return st


def _line_local(xf, ln, sx, P):
    """世界座標の |X|, |Y| で書いた線 [[x0, y0], [x1, y1], 残す側の点 [x, y]] を、局所座標の「残す側が正」の関数に。
    符号は面の中心のある象限に合わせる(sx があれば X の符号はそれ)。"""
    c = xf @ Vector((0.0, 5.0, 0.0))
    sgx = sx if sx is not None else (1.0 if c.x > 0 else -1.0)
    sgy = 1.0 if c.y > 0 else -1.0
    inv = xf.inverted()
    q = [inv @ Vector((p[0] * sgx, p[1] * sgy, 0.0)) for p in ln]
    (ax, ay), (bx, by), (kx, ky) = [(v.x, v.y) for v in q]
    n = (-(by - ay), bx - ax)
    L = math.hypot(*n)
    s = 1.0 if (kx - ax) * n[0] + (ky - ay) * n[1] > 0 else -1.0
    return lambda p: s * ((p[0] - ax) * n[0] + (p[1] - ay) * n[1]) / L


def west_m():
    """バックスタンドの「X 0 に対称に書いた座標」から世界座標への行列(dimensions.json の west.frame)。"""
    dx, k = config.load()["stands"]["west"]["frame"]
    return Matrix.Translation((dx, 0.0, 0.0)) @ Matrix.Diagonal((k, 1.0, 1.0, 1.0))


def west_place(objs):
    """対称の座標で組んだバックスタンドの物(裏・記者席など)を、世界座標の位置へ置く。"""
    m = west_m()
    for o in objs:
        if o.parent is None:
            o.matrix_world = m @ o.matrix_world


def xf0(name):
    """西は対称に書いた座標まで。ほかは世界座標まで。"""
    return stand(name)["_xf"]


def xf(name):
    """局所座標から世界座標への行列。"""
    return west_m() @ stand(name)["_xf"] if base_name(name) == "west" else stand(name)["_xf"]


def _clip(poly, f):
    """多角形のうち f(p) >= 0 の側を残す(Sutherland-Hodgman)。"""
    out = []
    n = len(poly)
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]
        fp, fq = f(p), f(q)
        if fp >= 0:
            out.append(p)
        if (fp >= 0) != (fq >= 0):
            t = fp / (fp - fq)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def _poly_span(poly, d):
    xs = []
    n = len(poly)
    for i in range(n):
        (pu, pd), (qu, qd) = poly[i], poly[(i + 1) % n]
        if min(pd, qd) - 1e-9 <= d <= max(pd, qd) + 1e-9:
            if abs(qd - pd) < 1e-9:
                xs += [pu, qu]
            else:
                xs.append(pu + (qu - pu) * (d - pd) / (qd - pd))
    return (min(xs), max(xs)) if xs else None


def treads(st):
    """前から順に、踏み面の一覧 [{d0, d1, z, kind('row'|'flat'), seg, row}]。"""
    d = 0.0
    z = st["front_wall_h"]
    out = []
    for si, seg in enumerate(st["segments"]):
        k = seg[0]
        if k == "rows":
            _, n, t, r = seg
            for i in range(n):
                out.append(dict(d0=d, d1=d + t, z=z, kind="row", seg=si, row=i, riser=r))
                d += t
                z += r
        elif k == "flat":
            dz = seg[2] if len(seg) > 2 else 0.0                       # 平らな所のすぐ後ろの段の高さ
            out.append(dict(d0=d, d1=d + seg[1], z=z, kind="flat", seg=si, row=0, riser=dz))
            d += seg[1]
            z += dz
        elif k == "rise":
            z += seg[1]
    return out


def u_range(st, d):
    """深さ d での左右の端。面にかからないときは (0, 0)。"""
    sp = _poly_span(st["_poly"], d)
    return sp if sp else (0.0, 0.0)


def folds(st):
    """左右の端が折れ目(その向こうに続きの面がある)かどうか (u の小さい側, 大きい側)。折れ目には縦通路が載る。"""
    P = config.load()["stands"][st["_base"]]
    if st["_k"] is None:
        return tuple(k in P.get("facet_sides", []) or "clip" in P for k in (0, 1))
    inner, outer = True, st["_i"] + 1 < len(P["facets"]) or st["_base"] in ("north", "south")
    return (inner, outer) if st["_k"] == 1 else (outer, inner)


def fold_gap(st, seg):
    """折れ目の線から席の端までの空き (u の小さい側, 大きい側)。seg は断面の区間(下の段と上の段で違う)。決めていなければ縦通路の半分ずつ。"""
    G = st.get("fold_gap")
    h = st.get("aisle_w", 0.93) / 2 + 0.04
    if not G:
        return (h, h)
    G = G["lower" if seg < cross_seg(st) else "upper"]
    if st["_k"] is None:
        return (G["main"], G["main"])
    inner, outer = G["facets"][st["_i"]]
    return (inner, outer) if st["_k"] == 1 else (outer, inner)


def width(st, d):
    a, b = u_range(st, d)
    return b - a


def breaks(st, d0, d1):
    """d0〜d1 の間にある外形の角の d(段の面を角で分けるため)。"""
    return sorted(set(round(p[1], 4) for p in st["_poly"] if d0 + 1e-4 < p[1] < d1 - 1e-4))


def depth(st):
    return treads(st)[-1]["d1"]


def reach(st):
    """外形のいちばん深い所。"""
    return max(p[1] for p in st["_poly"])


def top_z(st):
    return treads(st)[-1]["z"]


def cross_seg(st):
    """横通路の区間の番号(断面の 2 つ目の flat)。"""
    fl = [i for i, s in enumerate(st["segments"]) if s[0] == "flat"]
    return fl[1]


def cross(st):
    """横通路の踏み面。"""
    s = cross_seg(st)
    return [t for t in treads(st) if t["seg"] == s][0]


def aisles(st, seg=None):
    """縦通路の一覧 [(中心の u, 幅)](両端と折れ目の通路は含まない)。seg を渡すと、その段の側(下・上)のものだけ。"""
    w = config.load()["seats"]["aisle_w"] if "aisle_w" not in st else st["aisle_w"]
    A = st.get("aisle_us", [])
    if isinstance(A, dict):
        if seg is None:
            src = list(A.get("lower", [])) + [v for v in A.get("upper", []) if v not in A.get("lower", [])]
        else:
            src = A.get("lower" if seg < cross_seg(st) else "upper", [])
    else:
        src = A
    return [(v[0], v[1]) if isinstance(v, (list, tuple)) else (v, w) for v in src]


def aisle_us(st, seg=None):
    return [u for u, _ in aisles(st, seg)]


def voms(st):
    """出入口の一覧 [{u0, u1, d0, d1, zf, seg, kind, no}]。u0〜u1 は席を切る内のり、壁は外へ t。
    kind: 'west'(ブロックいっぱいの浅い箱)、'gate'(両脇の壁の間を奥へ下りる)、'mouth'(前の壁から奥へ)。"""
    T = treads(st)
    out = []
    for v in st.get("voms", []):
        flat = [t for t in T if t["seg"] == v["seg"]][0]
        rows = [t for t in T if t["d0"] >= flat["d1"] - 1e-6 and t["kind"] == "row"][:v["rows"]]
        for j, u in enumerate(v["us"]):
            nos = v.get("nos") or []
            out.append(dict(u0=u - v["w"] / 2, u1=u + v["w"] / 2, d0=flat["d1"], d1=rows[-1]["d1"], zf=flat["z"], seg=v["seg"],
                            kind=v["kind"], no=nos[j] if j < len(nos) else None, t=v.get("t", 0.2),
                            open_stair=v.get("open_stair", False)))
    return out


def win_cuts(st, t):
    """段 t のうち、ない所の u の区間(row_windows: 後ろの段が一部の幅だけある所)。"""
    W = st.get("row_windows")
    if not W or st["_k"] is not None or t["seg"] < W["seg"]:
        return []
    i = t["row"] - W["from"] if t["seg"] == W["seg"] else len(W["u"]) - 1
    if i < 0:
        return []
    out, p = [], -300.0
    for (a, b) in sorted(W["u"][i]):
        if a > p:
            out.append((p, a))
        p = b
    out.append((p, 300.0))
    return out


def subtract(a, b, cuts):
    """区間 [a, b] から cuts の区間を除いた残り。"""
    out = [(a, b)]
    for (c0, c1) in sorted(cuts):
        nxt = []
        for (x0, x1) in out:
            if c1 <= x0 or c0 >= x1:
                nxt.append((x0, x1))
            else:
                if c0 > x0:
                    nxt.append((x0, c0))
                if c1 < x1:
                    nxt.append((c1, x1))
        out = nxt
    return out


def stand_world(side):
    """原点を通る局所座標(u = 左右、d = 外へ)。床や花壇など、スタンドの前の壁によらない物に使う。"""
    from .util import stand_xf
    return stand_xf(side, 0.0)
