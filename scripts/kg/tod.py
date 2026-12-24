"""夕焼け・日暮れ・夜の光(ショート動画用)。花園のリールで本人が選んだ見た目を、熊谷の sky.py に合わせて移したもの。

  tod.setup(scene, "sunset")        # 空・雲・霞・窓の明かりをその時刻にする
  tod.floods(nw=1, sw=1, roof=1)    # 照明塔(北西・南西)と屋根の投光器を別々に点ける・消す

昼は sky.setup_day のまま使う。数字は試し描きを見て決めた見た目の値(実際の照度ではない)。
"""
import math

import bpy

from . import sky

# el: 太陽の高さ。az: 方位(10 月中ごろの日の入りは 259 度。メインスタンドから見て、バックスタンドのほぼ真後ろ)
# lights: 窓・街灯の点き具合。amb: 昼だけ光る面(屋根のすき間の空など)の残り。haze: 霞の色と濃さ、山の濃さ
TIMES = {
    "golden": dict(el=15.0, az=244.0, bg=0.12, exposure=0.25, clouds=dict(near=(1.0, 0.82, 0.62), far=(0.92, 0.88, 0.90), strength=1.3, power=3.0),
                   haze=(0.50, 0.49, 0.55), haze_max=0.88, mountain_haze=0.35, lights=0.0, amb=1.0),
    "sunset": dict(el=1.6, az=258.0, bg=0.15, exposure=0.0, glare=0.45, clouds=dict(near=(1.0, 0.47, 0.24), far=(0.44, 0.36, 0.48), strength=0.95, power=2.0),
                   haze=(0.30, 0.20, 0.17), haze_max=0.86, mountain_haze=0.60, lights=0.3, amb=0.25),
    "blue": dict(el=-3.5, az=262.0, bg=0.60, exposure=0.45, glare=0.55, flood=0.38, clouds=dict(near=(0.55, 0.22, 0.20), far=(0.07, 0.08, 0.14), strength=0.35, power=2.0),
                 haze=(0.030, 0.036, 0.075), haze_max=0.86, mountain_haze=0.70, lights=0.85, amb=0.05),
    "late_blue": dict(el=-4.6, az=264.0, bg=1.0, exposure=0.35, glare=0.6, flood=0.36, clouds=dict(near=(0.40, 0.17, 0.18), far=(0.05, 0.06, 0.12), strength=0.30, power=2.0),
                      haze=(0.022, 0.028, 0.062), haze_max=0.86, mountain_haze=0.90, lights=1.0, amb=0.0),
}
COVER = 0.5
FLOOD = [1.0]             # 投光器が照らす強さの倍率(空が明るい時刻の露出に合わせて、芝が白く飛ばないように下げる)


def setup(scene, name, **over):
    t = dict(TIMES[name], **over)
    w, nt = sky._world(scene)
    v = sky.sun_vector(t["az"], t["el"])
    N, L = nt.nodes, nt.links
    s = N.new("ShaderNodeTexSky")
    s.sky_type = "MULTIPLE_SCATTERING"
    s.sun_disc = True
    s.sun_elevation = math.radians(t["el"])
    s.sun_rotation = math.atan2(v.x, v.y)              # +Y から +X へ回る角
    s.sun_intensity, s.air_density, s.aerosol_density, s.ozone_density = 1.0, 1.0, 1.6, 1.0
    bg = N.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = t["bg"]
    L.new(s.outputs[0], bg.inputs[0])
    out = N.new("ShaderNodeOutputWorld")
    L.new(_clouds(nt, bg.outputs[0], t["clouds"], v), out.inputs[0])
    ob = bpy.data.objects.get("day_sun")
    if ob:
        ob.data.energy = 0.0                           # 日は空の絵の中の太陽だけ
    sky._sun_nodes(0.0, 0.0)
    sky._damp(False)
    sky._set_night_collections(False)
    if "mountains" in bpy.data.collections:
        bpy.data.collections["mountains"].hide_render = False
    f = t["lights"]
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        for n in m.node_tree.nodes:
            if n.type == "VALUE" and n.label.startswith("dn ") and "haze" not in n.label:
                p = n.label.split()
                n.outputs[0].default_value = float(p[1]) + (float(p[2]) - float(p[1])) * f
        if "emit_day" in m and not m.name.startswith("lamp_lens"):
            b = m.node_tree.nodes.get("Principled BSDF")
            if b:
                d = m["emit_day"] * (t["amb"] if m["emit_day"] > m["emit_night"] else 1.0)
                b.inputs["Emission Strength"].default_value = d + (m["emit_night"] - d) * f
    c = bpy.data.collections["night_lights"]
    c.hide_render = False
    for ob in c.objects:
        if ob.type == "LIGHT" and not ob.name.startswith(("tower_light_", "roof_light_")):
            if "e0" not in ob:
                ob["e0"] = ob.data.energy
            ob.data.energy = ob["e0"] * f
            ob.hide_render = f <= 0.0
    _haze(t["haze"], t["haze_max"], t["mountain_haze"])
    sky._look(scene, "AgX", "AgX - Medium High Contrast", t["exposure"], None)
    sky._glare(scene, f > 0.0, 6.0, t.get("glare", 1.0))
    FLOOD[0] = t.get("flood", 1.0)
    floods()


def _lens_of(ob_name, key):
    """照明塔ごとに点けられるよう、レンズの材質を分ける。"""
    ob = bpy.data.objects[ob_name]
    for i, sl in enumerate(ob.material_slots):
        if sl.material and sl.material.name.startswith("lamp_lens"):
            nm = "lamp_lens_" + key
            m = bpy.data.materials.get(nm)
            if m is None:
                m = sl.material.copy()
                m.name = nm
            sl.material = m
            return m


def floods(nw=0.0, sw=0.0, roof=0.0):
    """投光器の明るさ(0〜1)。"""
    for key, on, obn, lamps in (("nw", nw, "tower_nw", "tower_light_nw"), ("sw", sw, "tower_sw", "tower_light_sw"), ("roof", roof, "catwalk_lamps", "roof_light_")):
        m = _lens_of(obn, key)
        m.node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"].default_value = m["emit_night"] * on
        for ob in bpy.data.collections["night_lights"].objects:
            if ob.name.startswith(lamps):
                if "e0" not in ob:
                    ob["e0"] = ob.data.energy
                ob.data.energy = ob["e0"] * on * FLOOD[0]
                ob.hide_render = on <= 0.0


def _haze(color, vmax, mountain_max):
    for m in bpy.data.materials:
        if not m.get("hazed"):
            continue
        nt = m.node_tree
        for n in nt.nodes:
            if n.type != "VALUE" or not n.label.startswith("dn "):
                continue
            if n.label.endswith("haze_col"):
                n.outputs[0].default_value = 0.0
                for ln in nt.links:
                    if ln.from_node == n and ln.to_node.type == "MIX":
                        ln.to_node.inputs["A"].default_value = tuple(color) + (1.0,)
            elif n.label.endswith("haze_max"):
                n.outputs[0].default_value = mountain_max if m.name.startswith("mountain") else vmax


def _clouds(nt, sky_shader, tint, sun):
    """太陽に近い雲ほど near の色、遠い雲ほど far の色にした、ちぎれ雲。地平線の近くは薄く消す。"""
    N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Generated"], sep.inputs[0])

    def mth(op, a, b):
        n = N.new("ShaderNodeMath"); n.operation = op
        L.new(a, n.inputs[0])
        if isinstance(b, (int, float)):
            n.inputs[1].default_value = b
        else:
            L.new(b, n.inputs[1])
        return n.outputs[0]

    def ranged(a, **kw):
        n = N.new("ShaderNodeMapRange")
        for k, x in kw.items():
            n.inputs[k.replace("_", " ")].default_value = x
        L.new(a, n.inputs["Value"])
        return n.outputs["Result"]
    zc = mth("MAXIMUM", sep.outputs["Z"], 0.04)
    cv = N.new("ShaderNodeCombineXYZ")
    L.new(mth("DIVIDE", sep.outputs["X"], zc), cv.inputs[0]); L.new(mth("DIVIDE", sep.outputs["Y"], zc), cv.inputs[1])
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = "3D"
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value, nz.inputs["Roughness"].default_value = 0.9, 8.0, 0.58
    L.new(cv.outputs[0], nz.inputs["Vector"])
    a = 1.0 - COVER * 0.9
    mask = mth("MULTIPLY", ranged(nz.outputs["Fac"], From_Min=a, From_Max=a + 0.16), ranged(sep.outputs["Z"], From_Min=0.02, From_Max=0.22))
    mask = mth("MULTIPLY", mask, 0.95)
    dp = N.new("ShaderNodeVectorMath"); dp.operation = "DOT_PRODUCT"
    L.new(tc.outputs["Generated"], dp.inputs[0]); dp.inputs[1].default_value = tuple(sun)
    k = mth("POWER", mth("MULTIPLY", mth("ADD", dp.outputs["Value"], 1.0), 0.5), tint["power"])
    mc = N.new("ShaderNodeMix"); mc.data_type = "RGBA"
    L.new(k, mc.inputs["Factor"])
    mc.inputs["A"].default_value, mc.inputs["B"].default_value = tuple(tint["far"]) + (1.0,), tuple(tint["near"]) + (1.0,)
    mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    L.new(mc.outputs["Result"], mul.inputs["A"]); L.new(ranged(nz.outputs["Fac"], To_Min=0.62, To_Max=1.0), mul.inputs["B"])
    cb = N.new("ShaderNodeBackground")
    L.new(mul.outputs["Result"], cb.inputs["Color"])
    cb.inputs["Strength"].default_value = tint["strength"]
    ms = N.new("ShaderNodeMixShader")
    L.new(mask, ms.inputs[0]); L.new(sky_shader, ms.inputs[1]); L.new(cb.outputs[0], ms.inputs[2])
    return ms.outputs[0]
