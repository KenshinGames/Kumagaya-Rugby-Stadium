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


# 昼の色の出し方。写真(カメラの標準の色)に近いのは PBR Neutral。AgX は空も席も白っぽく眠くなる(10 回目の見比べ)
DAY_VIEW = os.environ.get("HZ_VT", "Khronos PBR Neutral")
DAY_LOOK = os.environ.get("HZ_LOOK", "None")
DAY_EXPOSURE = float(os.environ.get("HZ_EXP", 0.0))


def _look(scene, view, look, exposure, white):
    """色の出し方。white は白く写す光の色温度(K)。None なら合わせない。"""
    vs = scene.view_settings
    vs.view_transform = view
    try:
        vs.look = look
    except Exception as e:
        print("[look] 設定できません:", look, e)
    vs.exposure = exposure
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
SUN_E = float(os.environ.get("HZ_SUN", 6.0))
FILL = float(os.environ.get("HZ_FILL", 1.0))


# 晴れの空の色: 写真 K01・K02・K03・K04・K06・K08(2018-01-19)の空 1,677 点に合わせた式。log(色) = C0 + C1 z + C2 z^2 + C3 g + C4 g^2 + C5 exp(-z/0.06)
# (z は視線の上向きの成分、g は太陽との角度の cos。写真ごとの露出も一緒に解いた。残り 1.1〜1.3 倍は雲の筋)
CLEAR = ((-0.5199, -0.5229, -0.5669), (-6.2476, -2.1021, 0.7644), (2.5564, -0.5313, -2.3989), (0.1187, 0.1749, 0.1102), (0.3623, 0.7926, 0.9311), (-0.8638, -0.7334, -0.5628))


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
    lo = mth("MULTIPLY", mth("EXPONENT", mth("MULTIPLY", z, -1 / 0.07)), 0.42)     # 地平線の白み(写真 K01・K04 は式より 1.2〜1.5 倍明るい)
    terms = (None, z, mth("MULTIPLY", z, z), g, mth("MULTIPLY", g, g), mth("EXPONENT", mth("MULTIPLY", z, -1 / 0.06)))
    out = N.new("ShaderNodeCombineColor")
    for c in range(3):
        t = CLEAR[0][c]
        for k in range(1, 6):
            t = mth("ADD", mth("MULTIPLY", terms[k], CLEAR[k][c]), t)
        t = mth("ADD", t, mth("MULTIPLY", lo, (1.35, 1.1, 0.95)[c]))
        L.new(mth("EXPONENT", t), out.inputs[c])
    return out.outputs[0]


def setup_day(scene, az=DAY_SUN_AZIMUTH, el=DAY_SUN_ELEVATION):
    w, nt = _world(scene)
    N, L = nt.nodes, nt.links
    v = sun_vector(az, el)
    bg = N.new("ShaderNodeBackground")
    L.new(_clear_sky(nt, v), bg.inputs[0])
    seen = _clouds(nt, bg.outputs[0])
    # 照らす空: 上は薄い青、地平線は白
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Generated"], sep.inputs[0])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs["A"].default_value = (0.47, 0.52, 0.62, 1)                   # 写真 K01・K04・K08 の日なたと日かげの比から逆算(日かげは青く、日なたの 1/5〜1/8)
    mx.inputs["B"].default_value = (0.32, 0.385, 0.53, 1)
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
    _look(scene, DAY_VIEW, DAY_LOOK, DAY_EXPOSURE, None)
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
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.2, 1.2, 9.0)
    L.new(tc.outputs["Generated"], mp.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.6; nz.inputs["Detail"].default_value = 5.0
    L.new(mp.outputs[0], nz.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 1.36; mr.inputs["To Max"].default_value = 1.60
    mr.inputs["From Min"].default_value = 0.3; mr.inputs["From Max"].default_value = 0.7
    L.new(nz.outputs["Fac"], mr.inputs["Value"])
    seen = N.new("ShaderNodeBackground")
    L.new(ramp.outputs[0], seen.inputs["Color"]); L.new(mr.outputs["Result"], seen.inputs["Strength"])
    fill = N.new("ShaderNodeBackground")
    fill.inputs["Color"].default_value = (0.70, 0.72, 0.76, 1)
    fill.inputs["Strength"].default_value = CLOUDY_FILL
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
    ob.data.energy = 0.35
    ob.data.angle = math.radians(50)
    ob.data.color = (1, 1, 1)
    _set_night_collections(False)
    for m in bpy.data.materials:                                         # 屋根の奥のすき間: 晴れの日は空が明るく写るが、曇りの写真では暗い
        if m.name.startswith("clere_"):
            m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.12
        if m.name in ("soffit_panel", "roof_black"):                     # 写真は暗い所を持ち上げる調子なので、軒の裏だけ少し足す(写真 EE・SS1 の画素で合わせた)
            q = m.node_tree.nodes["Principled BSDF"].inputs
            q["Emission Color"].default_value = (0.095, 0.105, 0.095, 1) if m.name == "soffit_panel" else (0.008, 0.009, 0.009, 1)
            q["Emission Strength"].default_value = 1.0
    if "mountains" in bpy.data.collections:
        bpy.data.collections["mountains"].hide_render = True
    _look(scene, DAY_VIEW, DAY_LOOK, DAY_EXPOSURE, None)
    _glare(scene, False)


def setup_dusk(scene, az=291.0):
    """夏の日没ごろ、照明がついた直後(写真 K25、2025-08-16 の試合開始)。影はなく、空は上が水色、低い所が桃色、日の沈む所が黄色。青い雲が浮かぶ。"""
    w, nt = _world(scene)
    N, L = nt.nodes, nt.links
    from .materials import srgb
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = N.new("ShaderNodeValToRGB")
    E = ramp.color_ramp.elements
    E[0].position, E[0].color = 0.0, srgb(238, 218, 224)
    E[1].position, E[1].color = 1.0, srgb(120, 170, 226)
    for p, col in ((0.10, (240, 228, 228)), (0.18, (232, 233, 240)), (0.28, (216, 230, 243)), (0.42, (206, 225, 244)), (0.6, (178, 208, 240))):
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
    v = sun_vector(az, 5.5)
    dt = N.new("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"
    L.new(tc.outputs["Generated"], dt.inputs[0]); dt.inputs[1].default_value = tuple(v)
    glow = mth("EXPONENT", mth("MULTIPLY", mth("SUBTRACT", dt.outputs["Value"], 1.0), 55.0))
    c = mix(mth("MULTIPLY", glow, 0.9), ramp.outputs[0], (255, 244, 205))
    # 青い雲: 高さ一定の面に映した、横に長いかたまり
    zc = mth("ADD", mth("MAXIMUM", sep.outputs["Z"], 0.0), 0.10)
    cv = N.new("ShaderNodeCombineXYZ")
    L.new(mth("DIVIDE", sep.outputs["X"], zc), cv.inputs[0]); L.new(mth("DIVIDE", sep.outputs["Y"], zc), cv.inputs[1])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.62; nz.inputs["Detail"].default_value = 7.0; nz.inputs["Roughness"].default_value = 0.52
    L.new(cv.outputs[0], nz.inputs["Vector"])
    mk = N.new("ShaderNodeMapRange"); mk.interpolation_type = "SMOOTHSTEP"
    mk.inputs["From Min"].default_value = 0.54; mk.inputs["From Max"].default_value = 0.70; mk.inputs["To Max"].default_value = 0.85
    L.new(nz.outputs["Fac"], mk.inputs["Value"])
    c = mix(mk.outputs["Result"], c, (142, 178, 222))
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
            m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 30.0
    if "mountains" in bpy.data.collections:
        bpy.data.collections["mountains"].hide_render = True
    _look(scene, DAY_VIEW, "None", DAY_EXPOSURE, None)
    _glare(scene, True)


CLOUDY_FILL = float(os.environ.get("HZ_CFILL", 1.4))


def set_season(winter):
    """芝と落葉樹を冬の枯れた色(True)か、緑(False)にする。0〜1 の途中も可(写真 K07 は枯れ始めの黄緑)。"""
    for m in bpy.data.materials:
        for n in (m.node_tree.nodes if m.use_nodes else []):
            if n.type == "VALUE" and n.label == "winter":
                n.outputs[0].default_value = float(winter)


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
    ob.data.color = (1.0, 0.89, 0.80)
    ob.rotation_euler = v.to_track_quat("Z", "Y").to_euler()


def setup_night(scene):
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
    scene.cycles.tile_size = 1024
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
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


def _glare(scene, on):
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
        scene.compositing_node_group = nt
        scene.render.use_compositing = True
    except Exception as e:
        print("[glare] 光のにじみは使えません:", e)
