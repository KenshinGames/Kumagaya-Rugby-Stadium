"""昼と夜の光。描く直前に呼ぶ(1 つの .blend で両方に切り替えられる)。"""
import math
import os

import bpy
from mathutils import Vector

from . import config

# 昼の太陽: 熊谷(北緯 36.17°、東経 139.40°)の 10 月上旬 14 時の太陽(方位 約 228°、高さ 約 36°。赤緯 −5°、均時差 +11 分で計算)。
# 2019 年のワールドカップの試合の季節。南西の日で、メインスタンド(東)の客席に日が入り、バックスタンドの前は記者席の屋根の影
DAY_SUN_AZIMUTH = float(os.environ.get("SUN_AZ", 228.0))
DAY_SUN_ELEVATION = float(os.environ.get("SUN_EL", 36.0))


# 昼の色の出し方。AgX は空も席も白っぽく眠くなる。PBR Neutral は暗い所で全部の色から最大 0.04 を引くので、暗い灰色が紺や黒になる(写真の暗い所はもっと明るい灰色)。
# そこで Standard(暗い所はそのまま)に、明るい所だけなだらかに頭を抑える線を足して使う(10 回目の見比べ)
DAY_VIEW = os.environ.get("HZ_VT", "Standard")
KNEE = 0.70                                          # ここから上の明るさを 1 へなだらかに寄せる: y = 1 − (1−k)²/(x + 1 − 2k)
BLACK = 0.005                                        # 引く黒(線形)。写真の暗部は PBR Neutral の 0.04 よりずっと浅い


TOE = 0.15                                           # 暗い所の沈み方(カメラの調子)。compare.py が写真ごとに変える。0.12 より暗い所を最大この割合だけ下げる


TOE_W = 0.12                                         # 沈みが届く明るさの幅(線形)


def toe_of(x):
    return x * (1 - TOE * math.exp(-x / TOE_W))


def shoulder_of(x, k=KNEE):
    x = toe_of(x)
    return x if x < k else 1 - (1 - k) ** 2 / (x + 1 - 2 * k)
DAY_LOOK = os.environ.get("HZ_LOOK", "None")
DAY_EXPOSURE = float(os.environ.get("HZ_EXP", 0.0))


def _look(scene, view, look, exposure, white, levels=None, shoulder=False):
    """色の出し方。white は白く写す光の色温度(K)。None なら合わせない。"""
    vs = scene.view_settings
    vs.view_transform = view
    try:
        vs.look = look
    except Exception as e:
        print("[look] 設定できません:", look, e)
    vs.exposure = exposure
    try:                                                                 # 黒と白の位置(線形)。None なら使わない
        vs.use_curve_mapping = levels is not None or shoulder
        cm = vs.curve_mapping
        cm.black_level, cm.white_level = (0, 0, 0), (1, 1, 1)
        C = cm.curves[3]
        while len(C.points) > 2:
            C.points.remove(C.points[1])
        C.points[0].location, C.points[-1].location = (0, 0), (1, 1)
        if shoulder:                                                     # 横の軸は 0〜4 を 0〜1 に縮めて使う
            cm.black_level, cm.white_level = (BLACK,) * 3, (4 + BLACK,) * 3
            for x in (0.0157, 0.0314, 0.0628, 0.11, 0.17, 0.25, 0.36, 0.5, 0.65, 0.75, 0.9, 1.1, 1.4, 1.9, 2.7):
                C.points.new(x / 4, shoulder_of(x))
            C.points[-1].location = (1, shoulder_of(4.0))
        cm.update()
        if levels:
            vs.curve_mapping.black_level, vs.curve_mapping.white_level = levels
            vs.curve_mapping.update()
    except Exception as e:
        print("[look] 明暗の合わせは使えません:", e)
    try:
        vs.use_white_balance = white is not None
        if white is not None:
            vs.white_balance_temperature = white
    except Exception as e:
        print("[look] 白の合わせは使えません:", e)
    print("[look]", vs.view_transform, vs.look, vs.exposure, white)


def sun_vector(az_deg, el_deg):
    """方位角(北=0、東=90)と高度から、太陽へ向かう単位ベクトル(シーンの座標)。"""
    ax = math.radians(config.load()["site"]["x_axis_azimuth_deg"])
    # +X の方位が ax。方位 az の水平の向きは +X から時計回りに (az-ax)。時計回り = -Y の側へ
    d = math.radians(az_deg) - ax
    el = math.radians(el_deg)
    return Vector((math.cos(d) * math.cos(el), -math.sin(d) * math.cos(el), math.sin(el)))


def sun_at(month, day, hour, minute, lat=36.17, lon=139.40):
    """日本時間の日付と時刻から太陽の (方位, 高さ)。比較のときに写真と同じ向きの光にする(±0.5°)。"""
    n = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334][month - 1] + day
    g = 2 * math.pi / 365 * (n - 1 + (hour - 12) / 24)
    eq = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    dec = 0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g)
    t = hour * 60 + minute + eq + 4 * (lon - 135.0)
    h = math.radians(t / 4 - 180)
    la = math.radians(lat)
    el = math.asin(math.sin(la) * math.sin(dec) + math.cos(la) * math.cos(dec) * math.cos(h))
    az = math.atan2(math.sin(h), math.cos(h) * math.sin(la) - math.tan(dec) * math.cos(la)) + math.pi
    return math.degrees(az) % 360, math.degrees(el)


def _world(scene):
    w = scene.world
    if w is None:
        w = bpy.data.worlds.new("world")
        scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    return w, nt


def _set_night_collections(night):
    for c in bpy.data.collections:
        if c.name.startswith("night_"):
            c.hide_render = not night
        if c.name.startswith("day_"):
            c.hide_render = night
    # ラベル "dn 昼 夜" の Value ノード(窓の明かり、虹色の帯、霞)を切り替える
    for m in bpy.data.materials:
        if m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == "VALUE" and n.label.startswith("dn "):
                    parts = n.label.split()
                    n.outputs[0].default_value = float(parts[2] if night else parts[1])
    # 光る面(投光器のレンズ、映像装置)は夜だけ強くする
    for m in bpy.data.materials:
        if "emit_day" in m and m.use_nodes:
            b = m.node_tree.nodes.get("Principled BSDF")
            if b:
                b.inputs["Emission Strength"].default_value = m["emit_night"] if night else m["emit_day"]


# 日なたと日陰の比は写真 K03(冬の晴れ)で約 3.4 : 1。空の実際の色で照らすと日陰が青黒くなるので、
# 照らす光は「太陽のランプ + 灰色がかった空」、見える空と映り込みは本物の空、と分ける
SUN_E = float(os.environ.get("HZ_SUN", 5.4))
WB = (1.0, 1.0, 1.0)                                  # 光の色の倍率。写真ごとのカメラの白の合わせ方の差(compare.py が変える。空の見た目には効かない)
FILL = float(os.environ.get("HZ_FILL", 0.9))


# 晴れの空の色: 2018-01-19 の 7 枚(K01〜K04・K06〜K08)の、雲のない空に合わせた式。log(色) = Σ 係数 × (1, z, z^2, g, g^2, exp(−z/.06), exp(−z/.14))
# (z は視線の上向きの成分、g は太陽との角度の cos。写真ごとの空の明るさ SKY_GAIN も一緒に解いた。残り 5〜19 %)
CLEAR = ((-1.1644, -0.8557, -0.4686), (-5.4768, -0.8618, 1.1999), (3.6263, -1.1896, -2.9788), (0.1473, 0.3697, 0.2487), (0.3502, 0.7046, 0.6554),
         (-0.5077, -1.1158, -1.0526), (1.3038, 1.3067, 0.7034))
FILL_C = (1.0, 1.0, 1.0)                               # 日かげの光の色の倍率。写真ごと(compare.py が入れる)
SKY_GAIN = 1.0                                       # 写真ごとの空の明るさ(compare.py が入れる)


DAMP = (0.70, 0.73, 0.725)                            # 2018-12-23 の曇りの写真では、コンクリートだけが晴れの写真の 0.7 倍の明るさ(白い板・波板は 1 倍)。湿って暗くなった色とみる


def _damp(on):
    for m in bpy.data.materials:
        for n in (m.node_tree.nodes if m.use_nodes else []):
            if n.type == "RGB" and n.label == "damp":
                n.outputs[0].default_value = (*(DAMP if on else (1.0, 1.0, 1.0)), 1.0)


SKY_EXPO = 1.0                                       # 写真ごとの露出(compare.py が入れる)


def _clear_sky(nt, sun):
    N, L = nt.nodes, nt.links

    def mth(op, a, b=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                L.new(x, n.inputs[i])
        return n.outputs[0]
    tc = N.new("ShaderNodeTexCoord")
    sp = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sp.inputs[0])
    dt = N.new("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"
    L.new(tc.outputs["Generated"], dt.inputs[0]); dt.inputs[1].default_value = tuple(sun)
    z = mth("MINIMUM", mth("MAXIMUM", sp.outputs["Z"], 0.0), 0.66)       # 写真にあるのは仰角 37° まで。上は同じ色
    g = mth("MINIMUM", dt.outputs["Value"], 0.75)
    terms = (None, z, mth("MULTIPLY", z, z), g, mth("MULTIPLY", g, g), mth("EXPONENT", mth("MULTIPLY", z, -1 / 0.06)), mth("EXPONENT", mth("MULTIPLY", z, -1 / 0.14)))
    out = N.new("ShaderNodeCombineColor")
    col = []
    for c in range(3):
        t = CLEAR[0][c] + math.log(SKY_GAIN[c] if isinstance(SKY_GAIN, tuple) else SKY_GAIN)
        for k in range(1, 7):
            t = mth("ADD", mth("MULTIPLY", terms[k], CLEAR[k][c]), t)
        col.append(mth("EXPONENT", t))
    col[1] = mth("MINIMUM", col[1], mth("MAXIMUM", col[0], col[2]))         # 日の側の地平線で、式が緑に寄りすぎるのを止める(空の緑が赤と青の両方を超えることはない)
    # 写真の空は、いちばん明るい青が頭打ちになっても色みを保つ。そこで、いちばん明るい成分で縮め、描く側の明るい所の線(shoulder_of)を先に打ち消しておく
    k = KNEE
    mx = mth("MULTIPLY", mth("MAXIMUM", mth("MAXIMUM", col[0], col[1]), col[2]), SKY_EXPO)
    cp = mth("SUBTRACT", 1.0, mth("DIVIDE", (1 - 0.76) ** 2, mth("MAXIMUM", mth("ADD", mx, 1 - 2 * 0.76), 0.05)))
    hi = mth("GREATER_THAN", mx, 0.76)
    sc = mth("DIVIDE", mth("ADD", mth("MULTIPLY", hi, cp), mth("MULTIPLY", mth("SUBTRACT", 1.0, hi), mx)), mx)
    for c in range(3):
        s1 = mth("POWER", sc, (0.35, 0.75, 1.0)[c])                       # 明るく撮れた写真(K07・K08)では、青が頭打ちのまま赤と緑が上がって白っぽくなる
        v = mth("MINIMUM", mth("MULTIPLY", mth("MULTIPLY", col[c], SKY_EXPO), s1), 0.975)
        x = mth("SUBTRACT", mth("DIVIDE", (1 - k) ** 2, mth("SUBTRACT", 1.0, v)), 1 - 2 * k)
        up = mth("GREATER_THAN", v, k)
        x = mth("ADD", mth("MULTIPLY", up, x), mth("MULTIPLY", mth("SUBTRACT", 1.0, up), v))
        for _ in range(4):                                               # 暗い所の沈みも先に打ち消す(4 回で十分近い)
            y = x if _ == 0 else y
            y = mth("DIVIDE", x, mth("SUBTRACT", 1.0, mth("MULTIPLY", mth("EXPONENT", mth("MULTIPLY", y, -1 / TOE_W)), TOE)))
        x = y
        L.new(mth("DIVIDE", mth("ADD", x, BLACK), SKY_EXPO), out.inputs[c])
    return out.outputs[0]


def setup_day(scene, az=DAY_SUN_AZIMUTH, el=DAY_SUN_ELEVATION):
    w, nt = _world(scene)
    N, L = nt.nodes, nt.links
    _damp(False)
    v = sun_vector(az, el)
    bg = N.new("ShaderNodeBackground")
    L.new(_clear_sky(nt, v), bg.inputs[0])
    seen = _clouds(nt, bg.outputs[0])
    # 照らす空: 上は薄い青、地平線は白
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Generated"], sep.inputs[0])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs["A"].default_value = (*(a * b for a, b in zip((0.33, 0.475, 0.66), (p * q for p, q in zip(WB, FILL_C)))), 1)                   # 写真 K01・K04・K08 の日なたと日かげの比から逆算(日かげは青く、日なたの 1/5〜1/8)
    mx.inputs["B"].default_value = (*(a * b for a, b in zip((0.225, 0.355, 0.565), (p * q for p, q in zip(WB, FILL_C)))), 1)
    L.new(sep.outputs["Z"], mx.inputs["Factor"])
    fill = N.new("ShaderNodeBackground")
    fill.inputs["Strength"].default_value = FILL
    L.new(mx.outputs["Result"], fill.inputs["Color"])
    lp = N.new("ShaderNodeLightPath")
    a = N.new("ShaderNodeMath"); a.operation = "MAXIMUM"
    L.new(lp.outputs["Is Camera Ray"], a.inputs[0]); L.new(lp.outputs["Is Glossy Ray"], a.inputs[1])
    b = N.new("ShaderNodeMath"); b.operation = "MAXIMUM"
    L.new(a.outputs[0], b.inputs[0]); L.new(lp.outputs["Is Transmission Ray"], b.inputs[1])
    ms = N.new("ShaderNodeMixShader")
    L.new(b.outputs[0], ms.inputs[0]); L.new(fill.outputs[0], ms.inputs[1]); L.new(seen, ms.inputs[2])
    out = N.new("ShaderNodeOutputWorld")
    L.new(ms.outputs[0], out.inputs[0])
    _sun(v)
    _set_night_collections(False)
    if "mountains" in bpy.data.collections:
        bpy.data.collections["mountains"].hide_render = False
    _look(scene, DAY_VIEW, DAY_LOOK, DAY_EXPOSURE, None, shoulder=DAY_VIEW == "Standard")
    _glare(scene, False)


def setup_cloudy(scene, az, el):
    """曇りの昼(写真 2018-12-23)。空は灰色の層雲、日はぼんやりした弱い光だけで、影はほとんど出ない。遠くの山は見えない。"""
    w, nt = _world(scene)
    N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sep.inputs[0])
    from .materials import srgb
    ramp = N.new("ShaderNodeValToRGB")                                   # 地平線は青灰、上は明るい灰(写真 SS1・SE2 の画素)
    E = ramp.color_ramp.elements
    E[0].position, E[0].color = 0.0, srgb(170, 178, 187)
    E[1].position, E[1].color = 1.0, srgb(204, 206, 211)
    for p, col in ((0.10, (174, 181, 190)), (0.22, (190, 192, 197)), (0.4, (190, 192, 199))):
        e = E.new(p); e.color = srgb(*col)
    L.new(sep.outputs["Z"], ramp.inputs[0])
    # 雲の底は平らな層なので、向きを高さで割って平面に投げる(地平に近いほど横に縮む)。暗い所は青灰、明るい所はわずかに暖かい白(写真 SS1・SE1・SSs)
    up = N.new("ShaderNodeMath"); up.operation = "ADD"; up.use_clamp = False
    mxz = N.new("ShaderNodeMath"); mxz.operation = "MAXIMUM"; L.new(sep.outputs["Z"], mxz.inputs[0]); mxz.inputs[1].default_value = 0.0
    L.new(mxz.outputs[0], up.inputs[0]); up.inputs[1].default_value = 0.16
    dv = N.new("ShaderNodeVectorMath"); dv.operation = "DIVIDE"; L.new(tc.outputs["Generated"], dv.inputs[0]); L.new(up.outputs[0], dv.inputs[1])
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.8, 0.8, 0.0)
    L.new(dv.outputs[0], mp.inputs[0])
    nb = N.new("ShaderNodeTexNoise"); nb.inputs["Scale"].default_value = 0.9; nb.inputs["Detail"].default_value = 4.0; nb.inputs["Roughness"].default_value = 0.45
    ofs = N.new("ShaderNodeVectorMath"); ofs.operation = "ADD"; ofs.inputs[1].default_value = (7.3, 2.1, 4.0)
    L.new(mp.outputs[0], ofs.inputs[0]); L.new(ofs.outputs[0], nb.inputs["Vector"])
    pr = N.new("ShaderNodeMapRange"); pr.interpolation_type = "SMOOTHSTEP"; pr.inputs["From Min"].default_value = 0.36; pr.inputs["From Max"].default_value = 0.64
    L.new(nb.outputs["Fac"], pr.inputs["Value"])
    tint = N.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.inputs["A"].default_value = (0.86, 0.90, 0.97, 1); tint.inputs["B"].default_value = (1.05, 1.0, 1.01, 1)
    L.new(pr.outputs["Result"], tint.inputs["Factor"])
    skc = N.new("ShaderNodeMix"); skc.data_type = "RGBA"; skc.blend_type = "MULTIPLY"; skc.inputs["Factor"].default_value = 1.0
    L.new(ramp.outputs[0], skc.inputs["A"]); L.new(tint.outputs["Result"], skc.inputs["B"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.6; nz.inputs["Detail"].default_value = 5.0
    L.new(mp.outputs[0], nz.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 1.36 * SKY_GAIN; mr.inputs["To Max"].default_value = 1.60 * SKY_GAIN
    mr.inputs["From Min"].default_value = 0.3; mr.inputs["From Max"].default_value = 0.7
    L.new(nz.outputs["Fac"], mr.inputs["Value"])
    seen = N.new("ShaderNodeBackground")
    L.new(skc.outputs["Result"], seen.inputs["Color"]); L.new(mr.outputs["Result"], seen.inputs["Strength"])
    fill = N.new("ShaderNodeBackground")
    # 曇り空の明るさは天頂で高く地平で低い(CIE の曇天に近い分布)。水平な面の明るさは一様な空と同じで、鉛直な壁は 0.76 倍になる。
    # 色は写真(白が中性)に合わせて、空の見た目より暖かくする
    fill.inputs["Color"].default_value = (0.73, 0.72, 0.705, 1)
    g1 = N.new("ShaderNodeMath"); g1.operation = "MAXIMUM"; L.new(sep.outputs["Z"], g1.inputs[0]); g1.inputs[1].default_value = 0.0
    g2 = N.new("ShaderNodeMath"); g2.operation = "MULTIPLY_ADD"; L.new(g1.outputs[0], g2.inputs[0])
    g2.inputs[1].default_value = 0.47 * CLOUDY_FILL * GROUND; g2.inputs[2].default_value = 0.60 * CLOUDY_FILL * GROUND     # 水平な面は前と同じ、鉛直な壁は 1.15 倍(写真 EE・WS の壁)
    L.new(g2.outputs[0], fill.inputs["Strength"])
    lp = N.new("ShaderNodeLightPath")
    a = N.new("ShaderNodeMath"); a.operation = "MAXIMUM"
    L.new(lp.outputs["Is Camera Ray"], a.inputs[0]); L.new(lp.outputs["Is Glossy Ray"], a.inputs[1])
    b = N.new("ShaderNodeMath"); b.operation = "MAXIMUM"
    L.new(a.outputs[0], b.inputs[0]); L.new(lp.outputs["Is Transmission Ray"], b.inputs[1])
    ms = N.new("ShaderNodeMixShader")
    L.new(b.outputs[0], ms.inputs[0]); L.new(fill.outputs[0], ms.inputs[1]); L.new(seen.outputs[0], ms.inputs[2])
    out = N.new("ShaderNodeOutputWorld"); L.new(ms.outputs[0], out.inputs[0])
    _sun(sun_vector(az, max(el, 25.0)))
    ob = bpy.data.objects["day_sun"]
    ob.data.energy = GROUND                                              # 雲ごしの広い日の光。南向きの壁は写真で 1.5 倍明るい(写真 WS の端の壁と床の比)
    ob.data.angle = math.radians(70)
    ob.data.color = (1, 1, 1)
    _damp(True)
    _sun_nodes(0.0, 0.0)                                                 # 曇りでは向きによる差がない
    _set_night_collections(False)
    for m in bpy.data.materials:                                         # 屋根の奥のすき間: 晴れの日は空が明るく写るが、曇りの写真では暗い
        if m.name.startswith("clere_"):
            m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.03
        if m.name in ("press_soffit", "press_beam"):
            q = m.node_tree.nodes["Principled BSDF"].inputs
            q["Emission Color"].default_value = (0.013, 0.014, 0.015, 1) if m.name == "press_soffit" else (0.006, 0.006, 0.007, 1)
            q["Emission Strength"].default_value = 1.0
        if m.name in ("soffit_panel", "roof_black"):                     # 写真は暗い所を持ち上げる調子なので、軒の裏だけ少し足す(写真 EE・SS1 の画素で合わせた)
            q = m.node_tree.nodes["Principled BSDF"].inputs
            q["Emission Color"].default_value = (0.075, 0.083, 0.075, 1) if m.name == "soffit_panel" else (0.008, 0.009, 0.009, 1)
            q["Emission Strength"].default_value = 1.0
    if "mountains" in bpy.data.collections:
        bpy.data.collections["mountains"].hide_render = True
    _look(scene, DAY_VIEW, DAY_LOOK, DAY_EXPOSURE, None, shoulder=DAY_VIEW == "Standard")
    _glare(scene, False)


DUSK_LEVELS = ((0.045, 0.040, 0.022), (0.72, 0.72, 0.70))
# 写真 K25 の青い雲(向き、横の軸、縦の軸、横の半分の幅、縦の半分の幅、濃さ)。接線の軸で、角度の tan
DUSK_CLOUDS = [
    ((0.1833, 0.9477, 0.2611), (0.983, -0.1783, -0.0428), (-0.006, -0.2646, 0.9643), 0.1453, 0.0107, 1),
    ((0.1364, 0.9746, 0.1776), (0.9901, -0.1402, 0.0091), (-0.0337, -0.1746, 0.9841), 0.0922, 0.0227, 1),
    ((0.3253, 0.8901, 0.3192), (0.9373, -0.3481, 0.0155), (-0.1249, -0.2941, 0.9476), 0.0582, 0.0126, 1),
    ((0.678, 0.6319, 0.3756), (0.7257, -0.6568, -0.2049), (-0.1173, -0.4114, 0.9039), 0.1069, 0.0462, 0.6),
    ((0.8197, 0.4947, 0.2888), (0.5229, -0.8521, -0.0243), (-0.2341, -0.1709, 0.9571), 0.1514, 0.035, 0.65),
    ((0.8339, 0.4005, 0.3798), (0.4825, -0.8631, -0.1493), (-0.268, -0.3078, 0.9129), 0.109, 0.04, 0.5),
    ((0.8886, 0.4398, 0.1301), (0.4493, -0.8918, -0.0542), (-0.0922, -0.1066, 0.99), 0.099, 0.0144, 0.95),
    ((0.6936, 0.7111, 0.1151), (0.7176, -0.696, -0.0242), (-0.0629, -0.0994, 0.9931), 0.0254, 0.0089, 0.9),
    ((0.65, 0.7542, 0.0932), (0.7496, -0.6565, 0.0845), (-0.1248, -0.0149, 0.9921), 0.0604, 0.0089, 0.7),
    ((0.8509, 0.4818, 0.2095), (0.5013, -0.8639, -0.0492), (-0.1572, -0.1468, 0.9766), 0.0553, 0.0103, 0.6),
    ((0.8667, 0.468, 0.1727), (0.4805, -0.8763, -0.0363), (-0.1344, -0.1144, 0.9843), 0.0387, 0.0058, 0.5),
    ((0.0863, 0.9166, 0.3904), (0.946, -0.1983, 0.2564), (-0.3124, -0.3472, 0.8842), 0.0543, 0.0164, 0.4)]
DUSK_WARM = [((0.4967, 0.8463, 0.1927), (0.8622, -0.5065, 0.0021), (-0.0994, -0.1651, 0.9813), 0.155, 0.0128, 0.75), ((0.1409, 0.9807, 0.1357), (0.9897, -0.1432, 0.0074), (-0.0267, -0.1332, 0.9907), 0.1136, 0.0071, 0.8)]   # 日の沈む側の、橙に光る筋


def setup_dusk(scene, az=291.0):
    """夏の日没ごろ、照明がついた直後(写真 K25、2025-08-16 の試合開始)。影はなく、空は上が水色、低い所が桃色、日の沈む所が黄色。青い雲が浮かぶ。"""
    _sun_nodes(0.0, 0.0)
    _damp(False)
    w, nt = _world(scene)
    N, L = nt.nodes, nt.links
    from .materials import srgb
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = N.new("ShaderNodeValToRGB")
    E = ramp.color_ramp.elements
    E[0].position, E[0].color = 0.0, srgb(224, 208, 224)
    E[1].position, E[1].color = 1.0, srgb(120, 170, 226)
    for p, col in ((0.10, (238, 222, 228)), (0.15, (243, 234, 230)), (0.205, (228, 234, 243)), (0.28, (219, 233, 244)), (0.42, (204, 226, 244)), (0.55, (184, 214, 242))):
        E.new(p).color = srgb(*col)
    L.new(sep.outputs["Z"], ramp.inputs[0])

    def mth(op, a, b=None, clamp=False):
        n = N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                L.new(x, n.inputs[i])
        return n.outputs[0]

    def mix(f, a, col):
        m = N.new("ShaderNodeMix"); m.data_type = "RGBA"
        L.new(f, m.inputs["Factor"]); L.new(a, m.inputs["A"]); m.inputs["B"].default_value = srgb(*col)
        return m.outputs["Result"]
    v = (0.3177, 0.9344, 0.1614)                                         # 写真でいちばん黄色い所
    dt = N.new("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"
    L.new(tc.outputs["Generated"], dt.inputs[0]); dt.inputs[1].default_value = tuple(v)
    glow = mth("EXPONENT", mth("MULTIPLY", mth("SUBTRACT", dt.outputs["Value"], 1.0), 95.0))
    c = mix(mth("MULTIPLY", glow, 0.9), ramp.outputs[0], (255, 242, 196))
    # 青い雲: 写真 K25 で読んだ向きと大きさの、横に長いかたまり。縁は雑音でちぎれさせる
    def dot(vec):
        n = N.new("ShaderNodeVectorMath"); n.operation = "DOT_PRODUCT"
        L.new(tc.outputs["Generated"], n.inputs[0]); n.inputs[1].default_value = vec
        return n.outputs["Value"]
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (7.0, 7.0, 34.0)
    L.new(tc.outputs["Generated"], mp.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.6; nz.inputs["Detail"].default_value = 6.0; nz.inputs["Roughness"].default_value = 0.58
    L.new(mp.outputs[0], nz.inputs["Vector"])
    rag = mth("MULTIPLY", mth("SUBTRACT", nz.outputs["Fac"], 0.5), 3.4)
    for (d, r, u, wa, wb, st), tint in [(q, (255, 232, 206)) for q in DUSK_WARM] + [(q, (138, 178, 226)) for q in DUSK_CLOUDS]:
        dd = mth("MAXIMUM", dot(d), 0.05)
        a = mth("DIVIDE", mth("DIVIDE", dot(r), dd), wa)
        b_ = mth("DIVIDE", mth("DIVIDE", dot(u), dd), wb)
        e = mth("ADD", mth("ADD", mth("MULTIPLY", a, a), mth("MULTIPLY", b_, b_)), rag)
        k = N.new("ShaderNodeMapRange"); k.interpolation_type = "SMOOTHSTEP"
        k.inputs["From Min"].default_value = 1.5; k.inputs["From Max"].default_value = 0.1 if st > 0.8 else -0.9; k.inputs["To Max"].default_value = 0.95 * st
        L.new(e, k.inputs["Value"])
        c = mix(k.outputs["Result"], c, tint)
    lv = N.new("ShaderNodeVectorMath"); lv.operation = "MULTIPLY_ADD"        # 黒と白の合わせを打ち消す(空は写真の色のまま)
    L.new(c, lv.inputs[0]); lv.inputs[1].default_value = tuple(b - a for a, b in zip(*DUSK_LEVELS)); lv.inputs[2].default_value = DUSK_LEVELS[0]
    c = lv.outputs[0]
    seen = N.new("ShaderNodeBackground"); L.new(c, seen.inputs["Color"]); seen.inputs["Strength"].default_value = 1.0
    fill = N.new("ShaderNodeBackground"); fill.inputs["Color"].default_value = (0.62, 0.74, 0.92, 1); fill.inputs["Strength"].default_value = 1.55
    lp = N.new("ShaderNodeLightPath")
    b = mth("MAXIMUM", mth("MAXIMUM", lp.outputs["Is Camera Ray"], lp.outputs["Is Glossy Ray"]), lp.outputs["Is Transmission Ray"])
    ms = N.new("ShaderNodeMixShader")
    L.new(b, ms.inputs[0]); L.new(fill.outputs[0], ms.inputs[1]); L.new(seen.outputs[0], ms.inputs[2])
    out = N.new("ShaderNodeOutputWorld"); L.new(ms.outputs[0], out.inputs[0])
    _sun(sun_vector(az, 25.0))
    bpy.data.objects["day_sun"].data.energy = 0.0
    _set_night_collections(False)
    for m in bpy.data.materials:                                         # 照明はついている
        if m.name.startswith("lamp_lens"):
            m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 5.0
    if "mountains" in bpy.data.collections:
        bpy.data.collections["mountains"].hide_render = True
    _look(scene, "Standard", "None", DAY_EXPOSURE, None, DUSK_LEVELS)     # 携帯電話の写真の、くっきりした鮮やかな調子
    _glare(scene, True, 2.2, 0.35)


GROUND = 1.0                                         # 曇りの日の、空に対する地上の明るさ。写真ごと(compare.py が入れる)
CLOUDY_FILL = float(os.environ.get("HZ_CFILL", 1.26))


def set_season(winter, turf=(1.0, 1.0, 1.0)):
    """芝と落葉樹を冬の枯れた色(True)か、緑(False)にする。0〜1 の途中も可(写真 K07 は枯れ始めの黄緑)。"""
    for m in bpy.data.materials:
        for n in (m.node_tree.nodes if m.use_nodes else []):
            if n.type == "VALUE" and n.label == "winter":
                n.outputs[0].default_value = float(winter)
            elif n.type == "RGB" and n.label == "turf_gain":
                n.outputs[0].default_value = (*turf, 1.0)
    for ob in bpy.data.objects:                                      # 冬だけ・夏だけの物(葉のない木と落ち葉、葉のある木)
        if ob.name.startswith("winter_"):
            ob.hide_render = float(winter) < 0.5
        elif ob.name.startswith("summer_"):
            ob.hide_render = float(winter) >= 0.5


def sun_strength(el):
    """日の強さ: 低いほど空気を長く通って弱くなる(晴れの日の近似 0.7^(AM^0.678))。高さ 25° を 1 とする。"""
    f = lambda e: 0.7 ** ((1.0 / (math.sin(math.radians(e)) + 0.50572 * (e + 6.07995) ** -1.6364)) ** 0.678)
    return f(max(el, 1.0)) / f(25.0)


def _sun(v):
    from .util import coll
    ob = bpy.data.objects.get("day_sun")
    if ob is None:
        ld = bpy.data.lights.new("day_sun", "SUN")
        ob = bpy.data.objects.new("day_sun", ld)
        coll("day_sun").objects.link(ob)
    ob.data.energy = SUN_E * sun_strength(math.degrees(math.asin(v.z)))
    ob.data.angle = math.radians(0.6)
    e = max(0.0, min(1.0, (math.degrees(math.asin(v.z)) - 16.0) / 14.0))    # 日が低いほど暖かい色(1 月 19 日の 13 時台の 3 枚は中性、15 時台の 3 枚は橙がかる)
    ob.data.color = tuple(p + (q - p) * e for p, q in zip((1.04, 0.885, 0.755), (0.97, 0.90, 0.84)))
    ob.data.color = tuple(a * b for a, b in zip(ob.data.color, WB))
    ob.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
    _sun_nodes(v.x, v.y)


def _sun_nodes(x, y):
    """芝のマテリアルに日の水平の向きを教える(0, 0 なら効かない)。"""
    for m in bpy.data.materials:
        for n in (m.node_tree.nodes if m.use_nodes else []):
            if n.type == "VALUE" and n.label in ("sun_x", "sun_y"):
                n.outputs[0].default_value = x if n.label == "sun_x" else y


def setup_night(scene):
    _sun_nodes(0.0, 0.0)
    _damp(False)
    w, nt = _world(scene)
    # 日が落ちたあとの濃い青。地平線は街の明かりで少し明るく暖かい
    N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Generated"], sep.inputs[0])
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 0.35
    L.new(sep.outputs["Z"], mr.inputs["Value"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs["A"].default_value = (0.060, 0.050, 0.060, 1)
    mx.inputs["B"].default_value = (0.016, 0.026, 0.062, 1)
    L.new(mr.outputs["Result"], mx.inputs["Factor"])
    bg = N.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.8
    L.new(mx.outputs["Result"], bg.inputs["Color"])
    out = N.new("ShaderNodeOutputWorld")
    L.new(bg.outputs[0], out.inputs[0])
    _set_night_collections(True)
    _look(scene, "AgX", "AgX - Punchy", 0.0, None)
    _glare(scene, True)


CLOUD_BRIGHT = float(os.environ.get("HZ_CLOUD", 1.6))
CLOUD_COVER = float(os.environ.get("HZ_COVER", 0.42))


def _clouds(nt, sky_shader):
    """空に雲を足す。視線の向きを高さ一定の面に映して雲の模様を作る。地平線の近くは薄く消す。"""
    N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Generated"], sep.inputs[0])

    def mth(op, a, v=None, bs=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        L.new(a, n.inputs[0])
        if bs is not None:
            L.new(bs, n.inputs[1])
        elif v is not None:
            n.inputs[1].default_value = v
        return n.outputs[0]
    zc = mth("MAXIMUM", sep.outputs["Z"], 0.04)
    u = mth("DIVIDE", sep.outputs["X"], bs=zc)
    v = mth("DIVIDE", sep.outputs["Y"], bs=zc)
    cv = N.new("ShaderNodeCombineXYZ")                           # 西から東へ流れるすじ雲: 片方向に長く伸ばす
    L.new(mth("MULTIPLY", u, 1.15), cv.inputs[0]); L.new(mth("MULTIPLY", v, 0.30), cv.inputs[1])
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = "3D"
    nz.inputs["Scale"].default_value = 0.9
    nz.inputs["Detail"].default_value = 8.0
    nz.inputs["Roughness"].default_value = 0.58
    L.new(cv.outputs[0], nz.inputs["Vector"])
    cover = N.new("ShaderNodeMapRange")
    cover.inputs["From Min"].default_value = 1.0 - CLOUD_COVER * 0.9
    cover.inputs["From Max"].default_value = 1.0 - CLOUD_COVER * 0.9 + 0.30
    L.new(nz.outputs["Fac"], cover.inputs["Value"])
    fade = N.new("ShaderNodeMapRange")
    fade.inputs["From Min"].default_value = 0.02
    fade.inputs["From Max"].default_value = 0.22
    L.new(sep.outputs["Z"], fade.inputs["Value"])
    mask = mth("MULTIPLY", cover.outputs["Result"], bs=fade.outputs["Result"])
    mask = mth("MULTIPLY", mask, 0.55)
    # 雲の明るさにむら(下が少し灰色)
    shade = N.new("ShaderNodeMapRange")
    shade.inputs["To Min"].default_value = 0.62
    shade.inputs["To Max"].default_value = 1.0
    L.new(nz.outputs["Fac"], shade.inputs["Value"])
    cb = N.new("ShaderNodeBackground")
    col = N.new("ShaderNodeCombineColor")
    for i, k in enumerate((0.97, 0.98, 1.0)):
        mm = N.new("ShaderNodeMath"); mm.operation = "MULTIPLY"
        L.new(shade.outputs["Result"], mm.inputs[0]); mm.inputs[1].default_value = k
        L.new(mm.outputs[0], col.inputs[i])
    L.new(col.outputs[0], cb.inputs["Color"])
    cb.inputs["Strength"].default_value = CLOUD_BRIGHT
    ms = N.new("ShaderNodeMixShader")
    L.new(mask, ms.inputs[0])
    L.new(sky_shader, ms.inputs[1]); L.new(cb.outputs[0], ms.inputs[2])
    return ms.outputs[0]


def setup_render(scene, samples=64, res=(1600, 900)):
    scene.render.engine = "CYCLES"
    import os
    if os.environ.get("DEVICE", "GPU").upper() == "CPU":
        # ほかの描画が GPU を使っているとき(メモリ不足で止まる)は DEVICE=CPU で流す
        scene.cycles.device = "CPU"
        print("[render] CPU で描きます")
    else:
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            prefs.compute_device_type = "METAL"
            prefs.get_devices()
            for d in prefs.devices:
                d.use = True
            scene.cycles.device = "GPU"
        except Exception as e:  # GPU が使えなければ CPU で続ける
            print("GPU を使えません:", e)
    scene.cycles.samples = samples
    # 4K は画面を 1024 画素の区切りで描く(区切らないと 16 GB の Mac で GPU のメモリが足りず止まった。2026-11-19)
    scene.cycles.use_auto_tile = True
    scene.cycles.tile_size = 1024 if max(res) > 2048 else 2048        # 小さい絵は区切らない(1080p の 1 コマが 20 → 9.5 秒。2026-12-23)
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        scene.cycles.denoising_use_gpu = scene.cycles.device == "GPU"     # CPU だと 1080p で 1 枚 10 秒余計にかかる(2026-12-23 に測った。画質は同じ)
    except Exception:
        pass
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.sample_clamp_indirect = 8.0
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.use_persistent_data = True
    scene.render.image_settings.file_format = "PNG"


def _glare(scene, on, thr=6.0, strength=1.0):
    """夜だけ、投光器のまわりに光のにじみを足す(コンポジター)。使えなければ何もしない。"""
    try:
        if not on:
            scene.compositing_node_group = None
            return
        nt = bpy.data.node_groups.get("hz_glare")
        if nt is None:
            nt = bpy.data.node_groups.new("hz_glare", "CompositorNodeTree")
            nt.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
            rl = nt.nodes.new("CompositorNodeRLayers")
            gl = nt.nodes.new("CompositorNodeGlare")
            out = nt.nodes.new("NodeGroupOutput")
            for key, val in (("Type", "Fog Glow"), ("Quality", "High"), ("Threshold", float(os.environ.get("HZ_GT", 6.0))), ("Strength", float(os.environ.get("HZ_GS", 1.0))), ("Size", float(os.environ.get("HZ_GZ", 1.0)))):
                try:
                    gl.inputs[key].default_value = val
                except Exception as e:
                    print("[glare] 設定できない項目:", key, e)
            nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
            nt.links.new(gl.outputs["Image"], out.inputs[0])
        g = [n for n in nt.nodes if n.bl_idname == "CompositorNodeGlare"]
        if g and not os.environ.get("HZ_GT"):
            for key, val in (("Threshold", thr), ("Strength", strength)):
                try:
                    g[0].inputs[key].default_value = val
                except Exception:
                    pass
        scene.compositing_node_group = nt
        scene.render.use_compositing = True
    except Exception as e:
        print("[glare] 光のにじみは使えません:", e)
