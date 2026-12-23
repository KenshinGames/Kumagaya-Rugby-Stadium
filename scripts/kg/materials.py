"""マテリアル。名前で取り出す。色はリニア RGB。"""
import math

import bpy

_defs = {}
_cache = {}


def srgb(r, g, b):
    """sRGB(0-255) をリニアに直す。"""
    def f(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (f(r), f(g), f(b), 1.0)


def _principled(name, color, rough=0.6, metal=0.0, emit=None, emit_strength=0.0,
                alpha=1.0, transmission=0.0, spec=0.5, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = color
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Specular IOR Level"].default_value = spec
    if coat:
        b.inputs["Coat Weight"].default_value = coat
    if emit is not None:
        b.inputs["Emission Color"].default_value = emit
        b.inputs["Emission Strength"].default_value = emit_strength
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
    if transmission:
        b.inputs["Transmission Weight"].default_value = transmission
    m.diffuse_color = color
    return m


def _clear_glass(name, tint, spec_tint=(1, 1, 1, 1), base_mix=0.06, gloss=0.9, rough=0.02, veil=None):
    """透けるガラス板(厚みなし)。奥は色つきで透け、浅い角度ほど空や向かいを映す。影は薄い(透明シェーダーなので光が通る)。"""
    def build():
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        N, L = nt.nodes, nt.links
        for n in list(N):
            N.remove(n)
        out = N.new("ShaderNodeOutputMaterial")
        tr = N.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = tint
        gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Color"].default_value = spec_tint; gl.inputs["Roughness"].default_value = rough
        fr = N.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.5
        geo = N.new("ShaderNodeNewGeometry")                       # 裏から見ても同じに映るよう、屈折率の向きをそろえる
        flip = N.new("ShaderNodeMix"); flip.data_type = "FLOAT"
        flip.inputs["A"].default_value = 1.5; flip.inputs["B"].default_value = 1 / 1.5
        L.new(geo.outputs["Backfacing"], flip.inputs["Factor"]); L.new(flip.outputs["Result"], fr.inputs["IOR"])
        ma = N.new("ShaderNodeMath"); ma.operation = "MULTIPLY_ADD"; ma.use_clamp = True
        ma.inputs[1].default_value = gloss; ma.inputs[2].default_value = base_mix
        L.new(fr.outputs[0], ma.inputs[0])
        mx = N.new("ShaderNodeMixShader")
        L.new(ma.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(gl.outputs[0], mx.inputs[2])
        last = mx.outputs[0]
        if veil:                                                   # 日の当たるガラスは、膜と汚れで少し白く霞む((割合, 色))
            df = N.new("ShaderNodeBsdfDiffuse"); df.inputs["Color"].default_value = veil[1]
            m2 = N.new("ShaderNodeMixShader"); m2.inputs[0].default_value = veil[0]
            L.new(last, m2.inputs[1]); L.new(df.outputs[0], m2.inputs[2]); last = m2.outputs[0]
        L.new(last, out.inputs["Surface"])
        m.diffuse_color = tint
        return m
    return build


def emissive(name, color, day, night, base=None):
    """昼と夜で光の強さを切り替える面(sky.py が切り替える)。"""
    if name in _cache:
        return _cache[name]
    m = _principled(name, base or color, rough=0.3, emit=color, emit_strength=day)
    m["emit_day"] = float(day)
    m["emit_night"] = float(night)
    _cache[name] = m
    return m


def dn_value(nt, day, night, tag=""):
    """昼と夜で値が変わる Value ノードを作り、出力を返す。sky.py がラベル "dn 昼 夜" を見て切り替える。"""
    v = nt.nodes.new("ShaderNodeValue")
    v.label = "dn %g %g %s" % (day, night, tag)
    v.outputs[0].default_value = day
    return v.outputs[0]


def _rainbow(name, base, night=1.1):
    """スクラムスクリーンの斜めの帯。夜は位置ごとに色の変わる虹色に光る(写真から)。"""
    def build():
        m = _principled(name, base, rough=0.5)
        nt = m.node_tree
        N, L = nt.nodes, nt.links
        b = N.get("Principled BSDF")
        geo = N.new("ShaderNodeNewGeometry")
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(geo.outputs["Position"], sep.inputs[0])
        # 南の弧の中心(-66, 0)から見た角度で色相を決める。正面の 70° ほどで虹を 1 周弱
        dx = N.new("ShaderNodeMath"); dx.operation = "SUBTRACT"
        dx.inputs[0].default_value = -66.0
        L.new(sep.outputs["X"], dx.inputs[1])            # -66 - x (外側が正)
        at = N.new("ShaderNodeMath"); at.operation = "ARCTAN2"
        L.new(sep.outputs["Y"], at.inputs[0]); L.new(dx.outputs[0], at.inputs[1])
        hu = N.new("ShaderNodeMath"); hu.operation = "MULTIPLY_ADD"
        hu.inputs[1].default_value = 0.015 * 57.29578
        hu.inputs[2].default_value = 0.30
        L.new(at.outputs[0], hu.inputs[0])
        # 高さでも少し色をずらす(帯の中で色がにじんで見える)
        hz_ = N.new("ShaderNodeMath"); hz_.operation = "MULTIPLY_ADD"
        hz_.inputs[1].default_value = 0.006
        L.new(sep.outputs["Z"], hz_.inputs[0]); L.new(hu.outputs[0], hz_.inputs[2])
        fr = N.new("ShaderNodeMath"); fr.operation = "FRACT"
        L.new(hz_.outputs[0], fr.inputs[0])
        cc = N.new("ShaderNodeCombineColor"); cc.mode = "HSV"
        cc.inputs[1].default_value = 1.0
        cc.inputs[2].default_value = 1.0
        L.new(fr.outputs[0], cc.inputs[0])
        L.new(cc.outputs[0], b.inputs["Emission Color"])
        L.new(dn_value(nt, 0.0, night, "rainbow"), b.inputs["Emission Strength"])
        return m
    return build


def _house_wall(name, color, rough=0.9, metal=0.0, spec=0.5, fl=3.0, ww=2.6, wx=(0.25, 0.75), wz=(0.35, 0.78),
                shop=False, dirt=0.12):
    """家やマンションの壁。窓の格子を描き、夜は 3 割ほどの窓に明かりがともる。
    rough を小さくするとガラスの外壁(空を映す)。fl = 階の高さ、ww = 窓の間隔、wx・wz = 窓の幅と高さの範囲(比)。
    wx が (0, 1) なら横に続く窓(事務所の連続窓)。shop = 1 階を暗いガラスの店先に。dirt = 雨だれのむら。"""
    def build():
        m = _principled(name, color, rough=rough, metal=metal, spec=spec)
        nt = m.node_tree
        N, L = nt.nodes, nt.links
        b = N.get("Principled BSDF")
        geo = N.new("ShaderNodeNewGeometry")
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(geo.outputs["Position"], sep.inputs[0])

        def mth(op, a, v=None, bs=None):
            n = N.new("ShaderNodeMath"); n.operation = op
            L.new(a, n.inputs[0])
            if bs is not None:
                L.new(bs, n.inputs[1])
            elif v is not None:
                n.inputs[1].default_value = v
            return n.outputs[0]
        h = mth("DIVIDE", mth("ADD", sep.outputs["X"], bs=sep.outputs["Y"]), ww)
        zz = mth("DIVIDE", sep.outputs["Z"], fl)
        fh, fz = mth("FRACT", h), mth("FRACT", zz)
        inside = mth("MULTIPLY", mth("MULTIPLY", mth("GREATER_THAN", fh, wx[0]), bs=mth("LESS_THAN", fh, wx[1])),
                     bs=mth("MULTIPLY", mth("GREATER_THAN", fz, wz[0]), bs=mth("LESS_THAN", fz, wz[1])))
        if wx[1] - wx[0] >= 0.99:
            # 連続窓の縦の桟(細い線)
            mu = mth("FRACT", mth("MULTIPLY", h, 2.0))
            inside = mth("MULTIPLY", inside, bs=mth("GREATER_THAN", mu, 0.06))
        z0 = (fl + 0.8) if shop else 0.8
        win = mth("MULTIPLY", inside, bs=mth("GREATER_THAN", sep.outputs["Z"], z0))
        if shop:
            # 1 階の店先: 暗いガラスと、柱の間隔ごとの白い枠
            g = mth("LESS_THAN", sep.outputs["Z"], fl * 0.95)
            g = mth("MULTIPLY", g, bs=mth("GREATER_THAN", sep.outputs["Z"], 0.25))
            g = mth("MULTIPLY", g, bs=mth("GREATER_THAN", mth("FRACT", mth("DIVIDE", h, 2.0)), 0.06))
            win = mth("MAXIMUM", win, bs=g)
        comb = N.new("ShaderNodeCombineXYZ")
        L.new(mth("FLOOR", h), comb.inputs[0]); L.new(mth("FLOOR", zz), comb.inputs[1])
        L.new(mth("FLOOR", mth("DIVIDE", mth("SUBTRACT", sep.outputs["X"], bs=sep.outputs["Y"]), 7.0)), comb.inputs[2])
        wn = N.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "3D"
        L.new(comb.outputs[0], wn.inputs["Vector"])
        lit = mth("MULTIPLY", win, bs=mth("LESS_THAN", wn.outputs["Value"], 0.32))
        # 昼: 窓は暗いガラスに
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
        mx.inputs["B"].default_value = (0.05, 0.06, 0.07, 1)
        if dirt:
            # 雨だれ: 縦に伸ばしたむらで壁の色を少し暗く(上ほど強い汚れは省略)
            sc = N.new("ShaderNodeMapping")
            sc.inputs["Scale"].default_value = (0.35, 0.35, 0.04)
            L.new(geo.outputs["Position"], sc.inputs["Vector"])
            dn = N.new("ShaderNodeTexNoise")
            dn.inputs["Scale"].default_value = 3.0
            dn.inputs["Detail"].default_value = 6.0
            L.new(sc.outputs["Vector"], dn.inputs["Vector"])
            dm = N.new("ShaderNodeMapRange")
            dm.inputs["To Min"].default_value = 1.0 - dirt
            dm.inputs["To Max"].default_value = 1.0 + dirt * 0.4
            L.new(dn.outputs["Fac"], dm.inputs["Value"])
            wc0 = N.new("ShaderNodeMix"); wc0.data_type = "RGBA"; wc0.blend_type = "MULTIPLY"
            wc0.inputs["Factor"].default_value = 1.0
            wc0.inputs["A"].default_value = color
            L.new(dm.outputs["Result"], wc0.inputs["B"])
            L.new(wc0.outputs["Result"], mx.inputs["A"])
        else:
            mx.inputs["A"].default_value = color
        L.new(mth("MULTIPLY", win, 0.75), mx.inputs["Factor"])
        L.new(mx.outputs["Result"], b.inputs["Base Color"])
        # 夜: 暖かい色と白っぽい色の明かり
        wc = N.new("ShaderNodeMix"); wc.data_type = "RGBA"
        wc.inputs["A"].default_value = (1.0, 0.72, 0.42, 1)
        wc.inputs["B"].default_value = (0.92, 0.95, 1.0, 1)
        L.new(mth("GREATER_THAN", wn.outputs["Value"], 0.2), wc.inputs["Factor"])
        ec = N.new("ShaderNodeMix"); ec.data_type = "RGBA"
        ec.inputs["A"].default_value = (0, 0, 0, 1)
        L.new(lit, ec.inputs["Factor"]); L.new(wc.outputs["Result"], ec.inputs["B"])
        L.new(ec.outputs["Result"], b.inputs["Emission Color"])
        L.new(dn_value(nt, 0.0, 3.0, "windows"), b.inputs["Emission Strength"])
        return m
    return build


HAZE_START = 220.0      # ここまでは霞まない(スタジアムのまわり)
HAZE_SCALE = 2600.0     # これだけ離れると 6 割ほど霞む


def add_haze(m):
    """遠くの物ほど空の色に溶かす(空気遠近)。マテリアルの出力の手前に混ぜる。"""
    if not m.use_nodes or m.get("hazed"):
        return
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    out = next((n for n in N if n.type == "OUTPUT_MATERIAL"), None)
    if out is None or not out.inputs["Surface"].links:
        return
    src = out.inputs["Surface"].links[0].from_socket
    cam = N.new("ShaderNodeCameraData")
    d = N.new("ShaderNodeMath"); d.operation = "SUBTRACT"
    L.new(cam.outputs["View Distance"], d.inputs[0]); d.inputs[1].default_value = HAZE_START
    d2 = N.new("ShaderNodeMath"); d2.operation = "MAXIMUM"
    L.new(d.outputs[0], d2.inputs[0]); d2.inputs[1].default_value = 0.0
    d3 = N.new("ShaderNodeMath"); d3.operation = "DIVIDE"
    L.new(d2.outputs[0], d3.inputs[0]); d3.inputs[1].default_value = -HAZE_SCALE
    e = N.new("ShaderNodeMath"); e.operation = "EXPONENT"
    L.new(d3.outputs[0], e.inputs[0])
    f = N.new("ShaderNodeMath"); f.operation = "SUBTRACT"
    f.inputs[0].default_value = 1.0; L.new(e.outputs[0], f.inputs[1])
    f2 = N.new("ShaderNodeMath"); f2.operation = "MULTIPLY"
    L.new(f.outputs[0], f2.inputs[0])
    L.new(dn_value(nt, 0.92, 0.85, "haze_max"), f2.inputs[1])
    col = N.new("ShaderNodeMix"); col.data_type = "RGBA"
    col.inputs["A"].default_value = HAZE_DAY
    col.inputs["B"].default_value = HAZE_NIGHT
    L.new(dn_value(nt, 0.0, 1.0, "haze_col"), col.inputs["Factor"])
    em = N.new("ShaderNodeEmission")
    L.new(col.outputs["Result"], em.inputs["Color"])
    em.inputs["Strength"].default_value = 1.0
    ms = N.new("ShaderNodeMixShader")
    L.new(f2.outputs[0], ms.inputs[0])
    L.new(src, ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2])
    L.new(ms.outputs[0], out.inputs["Surface"])
    m["hazed"] = 1


import os as _os
HAZE_DAY = tuple(float(v) for v in _os.environ.get("HZ_HAZE", "0.50,0.58,0.70").split(",")) + (1.0,)
HAZE_NIGHT = (0.018, 0.028, 0.062, 1.0)


def haze_all():
    for m in list(_cache.values()):
        add_haze(m)


def define(name, **kw):
    _defs[name] = kw


def get(name):
    if name in _cache:
        return _cache[name]
    if name in _builders:
        m = _builders[name]()
    else:
        m = _principled(name, **_defs[name])
    _cache[name] = m
    return m


def clear():
    _cache.clear()


# ---- 手続きで作るもの ----

def _grass():
    m = bpy.data.materials.new("grass")
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N.get("Principled BSDF")
    geo = N.new("ShaderNodeNewGeometry")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Position"], sep.inputs[0])

    def stripe(axis_out, width, offset):
        a = N.new("ShaderNodeMath"); a.operation = "ADD"
        a.inputs[1].default_value = 1000.0 + offset
        L.new(axis_out, a.inputs[0])
        d = N.new("ShaderNodeMath"); d.operation = "DIVIDE"
        d.inputs[1].default_value = width
        L.new(a.outputs[0], d.inputs[0])
        fl = N.new("ShaderNodeMath"); fl.operation = "FLOOR"
        L.new(d.outputs[0], fl.inputs[0])
        mo = N.new("ShaderNodeMath"); mo.operation = "MODULO"
        mo.inputs[1].default_value = 2.0
        L.new(fl.outputs[0], mo.inputs[0])
        return mo.outputs[0]

    from . import config
    t = config.load()["turf"]
    # ゴールラインに平行な帯(幅 5 m)。22 m ラインなどと境目が合うよう 0 を境にする
    s_cross = stripe(sep.outputs["X"], t["stripe_width_cross"], 0.0)
    s_long = stripe(sep.outputs["Y"], t["stripe_width_long"], 0.0)
    mix = N.new("ShaderNodeMath"); mix.operation = "MULTIPLY_ADD"
    mix.inputs[1].default_value = 0.85
    L.new(s_cross, mix.inputs[0])
    m2 = N.new("ShaderNodeMath"); m2.operation = "MULTIPLY"
    m2.inputs[1].default_value = 0.15
    L.new(s_long, m2.inputs[0])
    L.new(m2.outputs[0], mix.inputs[2])

    # むら
    noise = N.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.12
    noise.inputs["Detail"].default_value = 6.0
    L.new(geo.outputs["Position"], noise.inputs["Vector"])
    fine = N.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 18.0
    fine.inputs["Detail"].default_value = 3.0
    L.new(geo.outputs["Position"], fine.inputs["Vector"])

    ramp = N.new("ShaderNodeMix"); ramp.data_type = "RGBA"
    ramp.inputs["A"].default_value = srgb(98, 142, 46)         # 写真 K25(夏): 刈り込みの帯はかすかにしか見えない
    ramp.inputs["B"].default_value = srgb(105, 150, 50)
    L.new(mix.outputs[0], ramp.inputs["Factor"])
    # 冬の枯れた芝(写真は 12 月・1 月のものが多い)。sky.set_season で切り替える
    winter = _winter_grass(N, L, geo, sep, fine)
    var = N.new("ShaderNodeMix"); var.data_type = "RGBA"; var.blend_type = "MULTIPLY"
    var.inputs["Factor"].default_value = 0.16
    L.new(ramp.outputs["Result"], var.inputs["A"])
    L.new(noise.outputs["Fac"], var.inputs["B"])
    cr = N.new("ShaderNodeMix"); cr.data_type = "RGBA"; cr.blend_type = "OVERLAY"
    cr.inputs["Factor"].default_value = 0.25
    L.new(var.outputs["Result"], cr.inputs["A"])
    L.new(fine.outputs["Fac"], cr.inputs["B"])
    sel = N.new("ShaderNodeMix"); sel.data_type = "RGBA"
    sv = N.new("ShaderNodeValue"); sv.label = "winter"; sv.outputs[0].default_value = 0.0
    L.new(sv.outputs[0], sel.inputs["Factor"])
    L.new(cr.outputs["Result"], sel.inputs["A"]); L.new(winter, sel.inputs["B"])
    # winter が 1 を超える分: 1 月の、もっと乾いて白っぽい芝(写真 K01・K04・K08。12 月の 1.2 倍、少し桃色)
    def mth(op, a_, b_):
        n_ = N.new("ShaderNodeMath"); n_.operation = op
        for i_, x_ in enumerate((a_, b_)):
            if isinstance(x_, (int, float)):
                n_.inputs[i_].default_value = x_
            else:
                L.new(x_, n_.inputs[i_])
        return n_.outputs[0]
    jan = N.new("ShaderNodeMix"); jan.data_type = "RGBA"; jan.blend_type = "MULTIPLY"; jan.clamp_result = False
    L.new(mth("SUBTRACT", sv.outputs[0], 1.0), jan.inputs["Factor"])
    L.new(sel.outputs["Result"], jan.inputs["A"]); jan.inputs["B"].default_value = (1.0, 1.05, 1.52, 1)
    # 斜めから見ると葉の先が光り、上から見ると葉の間の影が見える(写真 SS2・K04: 手前ほど暗い)
    dt = N.new("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"
    L.new(geo.outputs["Incoming"], dt.inputs[0]); dt.inputs[1].default_value = (0, 0, 1)
    # 夏の芝は、浅い角度では葉の面が空を映して白っぽい(写真 K25: 奥は手前の 2 倍明るい)
    sh = N.new("ShaderNodeMix"); sh.data_type = "RGBA"
    L.new(mth("MULTIPLY", mth("MULTIPLY", mth("POWER", mth("SUBTRACT", 1.0, dt.outputs["Value"]), 6.0), 0.42), mth("MAXIMUM", mth("SUBTRACT", 1.0, sv.outputs[0]), 0.0)), sh.inputs["Factor"])
    L.new(jan.outputs["Result"], sh.inputs["A"]); sh.inputs["B"].default_value = (0.26, 0.52, 0.15, 1)
    # 冬は葉が寝ずに隙間が見えるぶん、角度の差が夏より大きい(写真 SS2・SE1・K01・K04 の手前と奥の比)
    wn = mth("MINIMUM", sv.outputs[0], 1.0)
    q = mth("MULTIPLY", mth("SUBTRACT", mth("MINIMUM", dt.outputs["Value"], 0.45), mth("ADD", mth("MULTIPLY", wn, 0.07), 0.13)), mth("SUBTRACT", -1.05, mth("MULTIPLY", wn, 1.45)))
    # 1 月の低い日では、刈り込みの帯がかすかに見える(写真 K01)
    q = mth("ADD", q, mth("MULTIPLY", mth("SUBTRACT", s_cross, 0.5), mth("MULTIPLY", mth("MAXIMUM", mth("SUBTRACT", sv.outputs[0], 1.0), 0.0), 0.11)))
    vm = N.new("ShaderNodeVectorMath"); vm.operation = "SCALE"
    L.new(sh.outputs["Result"], vm.inputs[0]); L.new(mth("EXPONENT", q, 0.0), vm.inputs["Scale"])
    tg = N.new("ShaderNodeRGB"); tg.label = "turf_gain"; tg.outputs[0].default_value = (1, 1, 1, 1)     # 写真ごとの芝の色の差(sky.set_season)
    tm = N.new("ShaderNodeVectorMath"); tm.operation = "MULTIPLY"
    L.new(vm.outputs[0], tm.inputs[0]); L.new(tg.outputs[0], tm.inputs[1])
    L.new(tm.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.9
    b.inputs["Specular IOR Level"].default_value = 0.04
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.03
    L.new(fine.outputs["Fac"], bump.inputs["Height"])
    # 立った葉は、日を背にして見ると正面から日を受けて明るい(低い日の写真 K07 で芝だけが 3 倍明るい)。面の向きを見る側へ傾けて表す。日の向きは sky._sun が入れる
    sn = N.new("ShaderNodeCombineXYZ")
    for i_, lab in enumerate(("sun_x", "sun_y")):
        v_ = N.new("ShaderNodeValue"); v_.label = lab; v_.outputs[0].default_value = 0.0
        L.new(v_.outputs[0], sn.inputs[i_])
    flat = N.new("ShaderNodeVectorMath"); flat.operation = "MULTIPLY"
    L.new(geo.outputs["Incoming"], flat.inputs[0]); flat.inputs[1].default_value = (1, 1, 0)
    ds = N.new("ShaderNodeVectorMath"); ds.operation = "DOT_PRODUCT"
    L.new(flat.outputs[0], ds.inputs[0]); L.new(sn.outputs[0], ds.inputs[1])
    tl = N.new("ShaderNodeVectorMath"); tl.operation = "SCALE"
    L.new(flat.outputs[0], tl.inputs[0]); L.new(mth("MULTIPLY", mth("MAXIMUM", ds.outputs["Value"], 0.0), BLADE), tl.inputs["Scale"])
    ad = N.new("ShaderNodeVectorMath"); ad.operation = "ADD"
    L.new(tl.outputs[0], ad.inputs[0]); ad.inputs[1].default_value = (0, 0, 1)
    nm = N.new("ShaderNodeVectorMath"); nm.operation = "NORMALIZE"; L.new(ad.outputs[0], nm.inputs[0])
    L.new(nm.outputs[0], bump.inputs["Normal"])
    L.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


BLADE = 0.75                                          # 芝の葉の立ち具合(上の、面の傾きの強さ)


def _winter_grass(N, L, geo, sep, fine):
    """枯れた芝(写真 SS1 の拡大): 黄みの茶。長手方向のかすかな縞、緑の残る暗い斑、ゴール前の小さな傷。刈り込みの帯は見えない。"""
    def noise(sx, sy, detail=3.0, seed=0.0):
        mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (sx, sy, 1.0); mp.inputs["Location"].default_value = (seed, seed * 0.7, seed)
        L.new(geo.outputs["Position"], mp.inputs[0])
        n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.0; n.inputs["Detail"].default_value = detail
        L.new(mp.outputs[0], n.inputs["Vector"])
        return n.outputs["Fac"]

    def rng(v, a, b, c, d):
        r = N.new("ShaderNodeMapRange"); r.interpolation_type = "SMOOTHSTEP"
        for k, x in (("From Min", a), ("From Max", b), ("To Min", c), ("To Max", d)):
            r.inputs[k].default_value = x
        L.new(v, r.inputs["Value"])
        return r.outputs["Result"]

    def math2(op, a, b):
        m = N.new("ShaderNodeMath"); m.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                m.inputs[i].default_value = v
            else:
                L.new(v, m.inputs[i])
        return m.outputs[0]

    def blend(f, a, b):
        m = N.new("ShaderNodeMix"); m.data_type = "RGBA"
        L.new(f, m.inputs["Factor"])
        for k, v in (("A", a), ("B", b)):
            if isinstance(v, tuple):
                m.inputs[k].default_value = v
            else:
                L.new(v, m.inputs[k])
        return m.outputs["Result"]

    base = blend(rng(noise(0.035, 0.55, 2.0), 0.35, 0.65, 0.0, 1.0), srgb(176, 142, 97), srgb(190, 154, 107))        # 長手の縞
    base = blend(rng(noise(0.9, 0.9, 6.0, 7.0), 0.35, 0.7, 0.0, 0.55), base, srgb(168, 134, 90))                    # 1 m ほどのむら
    base = blend(rng(noise(0.16, 0.22, 8.0, 3.0), 0.54, 0.74, 0.0, 0.62), base, srgb(138, 122, 78))                 # 緑の残る斑
    # ゴールの前(ゴールラインから内へ 14 m、幅 24 m)に多い、黒っぽい小さな傷
    ax = math2("ABSOLUTE", sep.outputs["X"], 0.0); ay = math2("ABSOLUTE", sep.outputs["Y"], 0.0)
    near = math2("MULTIPLY", rng(ax, 34.0, 45.0, 0.25, 1.0), rng(ay, 10.0, 26.0, 1.0, 0.3))
    near = math2("MULTIPLY", near, rng(ax, 50.0, 52.0, 1.0, 0.1))
    div = math2("MULTIPLY", rng(noise(3.2, 6.5, 2.0, 11.0), 0.70, 0.76, 0.0, 0.7), near)
    base = blend(div, base, srgb(88, 76, 50))
    return blend(rng(fine.outputs["Fac"], 0.3, 0.7, 0.0, 0.5), base, srgb(158, 126, 80))


def _line_paint():
    """芝のラインの塗料。冬の写真では芝になじんで薄い。芝の葉のむらを少しだけ混ぜる。"""
    m = _principled("line_white", srgb(238, 240, 236), rough=0.85)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N.get("Principled BSDF")
    sv = N.new("ShaderNodeValue"); sv.label = "winter"; sv.outputs[0].default_value = 0.0
    geo = N.new("ShaderNodeNewGeometry")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 9.0; nz.inputs["Detail"].default_value = 4.0
    L.new(geo.outputs["Position"], nz.inputs["Vector"])
    f = N.new("ShaderNodeMath"); f.operation = "MULTIPLY_ADD"; f.use_clamp = True
    L.new(sv.outputs[0], f.inputs[0]); f.inputs[1].default_value = 0.26         # 冬は半分ほど薄れている(写真 SS2・SE2・K08)
    g = N.new("ShaderNodeMath"); g.operation = "MULTIPLY"; g.inputs[1].default_value = 0.36
    L.new(nz.outputs["Fac"], g.inputs[0]); L.new(g.outputs[0], f.inputs[2])
    c = N.new("ShaderNodeMix"); c.data_type = "RGBA"                      # 下の芝の色(季節で変わる)
    c.inputs["A"].default_value = srgb(88, 126, 46); c.inputs["B"].default_value = srgb(172, 140, 98)
    L.new(sv.outputs[0], c.inputs["Factor"])
    x = N.new("ShaderNodeMix"); x.data_type = "RGBA"
    x.inputs["A"].default_value = srgb(238, 240, 236)
    L.new(f.outputs[0], x.inputs["Factor"]); L.new(c.outputs["Result"], x.inputs["B"])
    L.new(x.outputs["Result"], b.inputs["Base Color"])
    return m


def _damp(nt, color, label="damp"):
    """湿ると暗くなる色。ラベル "damp" の RGB ノードを掛ける(sky._damp が曇りの日だけ変える)。色の出口を返す。"""
    N, L = nt.nodes, nt.links
    d = N.new("ShaderNodeRGB"); d.label = label; d.outputs[0].default_value = (1, 1, 1, 1)
    m = N.new("ShaderNodeMix"); m.data_type = "RGBA"; m.blend_type = "MULTIPLY"
    m.inputs["Factor"].default_value = 1.0
    m.inputs["A"].default_value = color
    L.new(d.outputs[0], m.inputs["B"])
    return m.outputs["Result"]


def _noisy(name, color, rough, scale=1.5, amount=0.25, bump=0.0, metal=0.0):
    """色にゆるいむらを入れたマテリアル(コンクリートや舗装)。"""
    def build():
        m = _principled(name, color, rough=rough, metal=metal)
        nt = m.node_tree
        N, L = nt.nodes, nt.links
        b = N.get("Principled BSDF")
        geo = N.new("ShaderNodeNewGeometry")
        noise = N.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = scale
        noise.inputs["Detail"].default_value = 8.0
        noise.inputs["Roughness"].default_value = 0.65
        L.new(geo.outputs["Position"], noise.inputs["Vector"])
        mp = N.new("ShaderNodeMapRange")
        mp.inputs["To Min"].default_value = 1.0 - amount
        mp.inputs["To Max"].default_value = 1.0 + amount
        L.new(noise.outputs["Fac"], mp.inputs["Value"])
        mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        mul.inputs["A"].default_value = color
        if name == "paving_light":
            L.new(_damp(nt, color), mul.inputs["A"])
        L.new(mp.outputs["Result"], mul.inputs["B"])
        L.new(mul.outputs["Result"], b.inputs["Base Color"])
        if bump:
            bp = N.new("ShaderNodeBump")
            bp.inputs["Strength"].default_value = bump
            bp.inputs["Distance"].default_value = 0.01
            n2 = N.new("ShaderNodeTexNoise")
            n2.inputs["Scale"].default_value = 60.0
            L.new(geo.outputs["Position"], n2.inputs["Vector"])
            L.new(n2.outputs["Fac"], bp.inputs["Height"])
            L.new(bp.outputs["Normal"], b.inputs["Normal"])
        return m
    return build


def _concrete(name, color, rough=0.85, bump=0.15, patch=0.14, streak=0.16):
    """古いコンクリート(1947 年開場、何度も直した躯体)。大きなまだら、細かいむら、縦の雨だれの 3 つを重ねる。"""
    def build():
        m = _principled(name, color, rough=rough)
        nt = m.node_tree
        N, L = nt.nodes, nt.links
        b = N.get("Principled BSDF")
        geo = N.new("ShaderNodeNewGeometry")

        def noise(scale, vec=None, detail=6.0):
            n = N.new("ShaderNodeTexNoise")
            n.inputs["Scale"].default_value = scale
            n.inputs["Detail"].default_value = detail
            n.inputs["Roughness"].default_value = 0.6
            L.new(vec if vec is not None else geo.outputs["Position"], n.inputs["Vector"])
            return n.outputs["Fac"]

        def rng(v, lo, hi, f0=0.3, f1=0.7):
            r = N.new("ShaderNodeMapRange")
            r.inputs["From Min"].default_value = f0
            r.inputs["From Max"].default_value = f1
            r.inputs["To Min"].default_value = lo
            r.inputs["To Max"].default_value = hi
            L.new(v, r.inputs["Value"])
            return r.outputs["Result"]

        def mul(a, bb):
            n = N.new("ShaderNodeMath"); n.operation = "MULTIPLY"
            L.new(a, n.inputs[0]); L.new(bb, n.inputs[1])
            return n.outputs[0]
        big = rng(noise(0.06), 1.0 - patch, 1.0 + patch * 0.5)
        mid = rng(noise(0.9), 0.93, 1.05)
        mp = N.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (0.6, 0.6, 0.05)
        L.new(geo.outputs["Position"], mp.inputs["Vector"])
        st = rng(noise(4.0, mp.outputs["Vector"], 4.0), 1.0 - streak, 1.0, 0.45, 0.75)
        f = mul(mul(big, mid), st)
        c = N.new("ShaderNodeMix"); c.data_type = "RGBA"; c.blend_type = "MULTIPLY"
        c.inputs["Factor"].default_value = 1.0
        L.new(_damp(nt, color, "dry" if name in ("concrete_step", "concrete_floor", "concrete_strip", "concrete_nose", "floor_west", "step_west") else "damp"), c.inputs["A"])
        L.new(f, c.inputs["B"])
        L.new(c.outputs["Result"], b.inputs["Base Color"])
        rr = rng(noise(0.9), rough - 0.08, rough + 0.08)
        L.new(rr, b.inputs["Roughness"])
        bp = N.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.01
        L.new(noise(40.0), bp.inputs["Height"])
        L.new(bp.outputs["Normal"], b.inputs["Normal"])
        return m
    return build


def _seat(name, color):
    """座席。1 脚ごとに色を少し変える(日焼けと取り替えの差。Object Info の Random は点に並べた 1 脚ごとに変わる)。"""
    def build():
        m = _principled(name, color, rough=0.5, spec=0.25)
        nt = m.node_tree
        N, L = nt.nodes, nt.links
        b = N.get("Principled BSDF")
        oi = N.new("ShaderNodeObjectInfo")
        r = N.new("ShaderNodeMapRange")
        r.inputs["To Min"].default_value = 0.86
        r.inputs["To Max"].default_value = 1.06
        L.new(oi.outputs["Random"], r.inputs["Value"])
        c = N.new("ShaderNodeMix"); c.data_type = "RGBA"; c.blend_type = "MULTIPLY"
        c.inputs["Factor"].default_value = 1.0
        c.inputs["A"].default_value = color
        L.new(r.outputs["Result"], c.inputs["B"])
        L.new(c.outputs["Result"], b.inputs["Base Color"])
        return m
    return build


def _scrum_tiles():
    """スクラムスクリーンの下地。菱形のタイルを灰色の濃淡とガラスで塗り分ける(面は X 一定)。"""
    m = _principled("scrum_tiles", (0.4, 0.4, 0.4, 1), rough=0.45)
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N.get("Principled BSDF")
    geo = N.new("ShaderNodeNewGeometry")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Position"], sep.inputs[0])

    def math(op, a, bval=None, b_sock=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        L.new(a, n.inputs[0])
        if b_sock is not None:
            L.new(b_sock, n.inputs[1])
        elif bval is not None:
            n.inputs[1].default_value = bval
        return n.outputs[0]
    yy = math("DIVIDE", sep.outputs["Y"], 0.8)
    zz = math("DIVIDE", sep.outputs["Z"], 1.6)
    a = math("ADD", yy, b_sock=zz)
    bb = math("SUBTRACT", yy, b_sock=zz)
    fa, fb = math("FLOOR", a), math("FLOOR", bb)
    comb = N.new("ShaderNodeCombineXYZ")
    L.new(fa, comb.inputs[0]); L.new(fb, comb.inputs[1])
    wn = N.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "2D"
    L.new(comb.outputs[0], wn.inputs["Vector"])
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    els = ramp.color_ramp.elements
    els[0].position = 0.0; els[0].color = (0.035, 0.045, 0.055, 1)
    els[1].position = 0.26; els[1].color = srgb(96, 102, 110)
    for pos, col in ((0.5, srgb(132, 136, 140)), (0.74, srgb(166, 168, 170)), (0.92, srgb(200, 200, 198))):
        e = els.new(pos); e.color = col
    # 白い乱数に高さを混ぜて、下ほど暗いガラス・上ほど明るいタイルが規則的に並ぶようにする
    zn = math("DIVIDE", sep.outputs["Z"], 23.6)
    mix_v = N.new("ShaderNodeMix"); mix_v.data_type = "FLOAT"
    mix_v.inputs["Factor"].default_value = 0.5
    L.new(wn.outputs["Value"], mix_v.inputs["A"])
    L.new(zn, mix_v.inputs["B"])
    # 階の高さ(4.5〜8.5 m、11〜14 m)はガラスの帯
    b1 = math("MULTIPLY", math("GREATER_THAN", sep.outputs["Z"], 4.5), b_sock=math("LESS_THAN", sep.outputs["Z"], 8.5))
    b2 = math("MULTIPLY", math("GREATER_THAN", sep.outputs["Z"], 11.0), b_sock=math("LESS_THAN", sep.outputs["Z"], 14.0))
    band = math("MULTIPLY", math("ADD", b1, b_sock=b2), 0.22)
    vv = math("SUBTRACT", mix_v.outputs["Result"], b_sock=band)
    L.new(vv, ramp.inputs["Fac"])
    # 夜はガラスのタイルに中の明かりがともる
    glass = math("MULTIPLY", math("LESS_THAN", vv, 0.26), b_sock=math("ADD", b1, b_sock=b2))
    em = N.new("ShaderNodeMix"); em.data_type = "RGBA"
    em.inputs["A"].default_value = (0, 0, 0, 1)
    em.inputs["B"].default_value = (0.95, 0.92, 0.85, 1)
    L.new(glass, em.inputs["Factor"])
    L.new(em.outputs["Result"], b.inputs["Emission Color"])
    L.new(dn_value(nt, 0.0, 1.3, "tiles"), b.inputs["Emission Strength"])
    # 目地
    fra, frb = math("FRACT", a), math("FRACT", bb)
    mn = math("MINIMUM", fra, b_sock=frb)
    joint = math("GREATER_THAN", mn, 0.035)
    mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    L.new(ramp.outputs["Color"], mul.inputs["A"])
    jc = N.new("ShaderNodeMapRange")
    jc.inputs["To Min"].default_value = 0.45
    L.new(joint, jc.inputs["Value"])
    L.new(jc.outputs["Result"], mul.inputs["B"])
    L.new(mul.outputs["Result"], b.inputs["Base Color"])
    rr = N.new("ShaderNodeMapRange")
    rr.inputs["From Max"].default_value = 0.26
    rr.inputs["To Min"].default_value = 0.08
    rr.inputs["To Max"].default_value = 0.5
    L.new(vv, rr.inputs["Value"])
    L.new(rr.outputs["Result"], b.inputs["Roughness"])
    return m


def _brick_paving():
    m = _principled("paving_brick", srgb(140, 92, 76), rough=0.9)
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N.get("Principled BSDF")
    geo = N.new("ShaderNodeNewGeometry")
    br = N.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = srgb(146, 96, 78)
    br.inputs["Color2"].default_value = srgb(126, 82, 70)
    br.inputs["Mortar"].default_value = srgb(96, 78, 70)
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.012
    br.inputs["Brick Width"].default_value = 0.42
    br.inputs["Row Height"].default_value = 0.21
    L.new(geo.outputs["Position"], br.inputs["Vector"])
    noise = N.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.08
    L.new(geo.outputs["Position"], noise.inputs["Vector"])
    mp = N.new("ShaderNodeMapRange")
    mp.inputs["To Min"].default_value = 0.8
    mp.inputs["To Max"].default_value = 1.15
    L.new(noise.outputs["Fac"], mp.inputs["Value"])
    mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    L.new(br.outputs["Color"], mul.inputs["A"])
    L.new(mp.outputs["Result"], mul.inputs["B"])
    L.new(mul.outputs["Result"], b.inputs["Base Color"])
    return m


# 正面入場口と大階段の中央(entrance.py)。色は写真 70564・724・Captain 12259 で測った
define("gate_block", color=srgb(70, 70, 72), rough=0.6, metal=0.2)       # 門の柱の四角い塊(焦げ茶がかった濃い灰色)
define("gate_letters", color=srgb(64, 58, 54), rough=0.5, metal=0.5)     # 梁の浮き文字
define("stainless", color=srgb(196, 198, 200), rough=0.25, metal=1.0)
define("fence_brown", color=srgb(66, 54, 46), rough=0.6, metal=0.4)      # 門の両脇の鉄の柵(写真 724)
define("hedge", color=srgb(56, 90, 46), rough=0.9)
define("sign_teal", color=srgb(32, 160, 160), rough=0.5)                 # 銘板の台・案内板の見出し
define("plaque_metal", color=srgb(170, 170, 166), rough=0.4, metal=0.8)  # 銘板(へアラインの金属)
define("emblem_brown", color=srgb(48, 30, 24), rough=0.6, metal=0.15)     # 英文の浮き文字(写真 Captain 12259)
define("bronze", color=srgb(60, 56, 50), rough=0.45, metal=0.8)          # 殿下の像
define("lamp_pole", color=srgb(230, 216, 214), rough=0.5)                # 曲がった街灯(白に少し桃色)
define("sconce_salmon", color=srgb(222, 136, 112), rough=0.6)            # 柱の半円筒の壁灯
define("sign_blue", color=srgb(30, 70, 150), rough=0.5)                  # 案内の札の青
define("barrier_green", color=srgb(66, 150, 116), rough=0.5, metal=0.4)  # 広場の緑の仮柵

def _tile_wall(name, tile, joint, tw=0.226, th=0.075):
    """小さなタイル張り(写真 Captain 12259 の板: 横長の小さなタイルが目地をそろえて並ぶ)。位置から作る。"""
    def build():
        m = _principled(name, tile, rough=0.45, spec=0.5)
        nt = m.node_tree
        N, L = nt.nodes, nt.links
        b = N.get("Principled BSDF")
        geo = N.new("ShaderNodeNewGeometry")
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(geo.outputs["Position"], sep.inputs[0])
        def frac_dist(inp, size, w):
            d = N.new("ShaderNodeMath"); d.operation = "DIVIDE"; d.inputs[1].default_value = size
            L.new(inp, d.inputs[0])
            fr = N.new("ShaderNodeMath"); fr.operation = "FRACT"
            L.new(d.outputs[0], fr.inputs[0])
            st = N.new("ShaderNodeMath"); st.operation = "LESS_THAN"; st.inputs[1].default_value = w / size
            L.new(fr.outputs[0], st.inputs[0])
            return st.outputs[0]
        hx = N.new("ShaderNodeMath"); hx.operation = "ADD"
        L.new(sep.outputs["X"], hx.inputs[0]); L.new(sep.outputs["Y"], hx.inputs[1])
        j1 = frac_dist(hx.outputs[0], tw, 0.012)
        j2 = frac_dist(sep.outputs["Z"], th, 0.010)
        mx = N.new("ShaderNodeMath"); mx.operation = "MAXIMUM"
        L.new(j1, mx.inputs[0]); L.new(j2, mx.inputs[1])
        mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
        L.new(mx.outputs[0], mix.inputs["Factor"])
        mix.inputs["A"].default_value = tile
        mix.inputs["B"].default_value = joint
        L.new(mix.outputs["Result"], b.inputs["Base Color"])
        return m
    return build


_builders = {
    "scrum_tiles": _scrum_tiles,
    "scrum_dark": _rainbow("scrum_dark", srgb(62, 70, 84)),
    "scrum_light": _rainbow("scrum_light", srgb(196, 199, 202), night=0.0),
    "house_a": _house_wall("house_a", srgb(168, 162, 150)),
    "house_b": _house_wall("house_b", srgb(146, 144, 138)),
    "house_c": _house_wall("house_c", srgb(182, 176, 164)),
    "apart_a": _house_wall("apart_a", srgb(198, 194, 184), fl=2.9, ww=3.4, wx=(0.12, 0.88), wz=(0.12, 0.80)),
    "apart_b": _house_wall("apart_b", srgb(156, 150, 140), fl=2.9, ww=3.0, wx=(0.2, 0.8), wz=(0.3, 0.8), shop=True),
    "apart_c": _house_wall("apart_c", srgb(222, 216, 204), fl=2.9, ww=3.6, wx=(0.1, 0.9), wz=(0.15, 0.78)),
    # 秩父宮のまわり(北青山)の事務所ビル。窓の格子は家と同じ仕組み
    "office_a": _house_wall("office_a", srgb(188, 190, 192), fl=3.8, wx=(0.0, 1.0), wz=(0.30, 0.82), shop=True),
    "office_b": _house_wall("office_b", srgb(120, 132, 146), fl=3.8, ww=1.8, wx=(0.18, 0.82), wz=(0.25, 0.85), shop=True),
    "office_c": _house_wall("office_c", srgb(200, 190, 172), fl=3.6, ww=3.2, wx=(0.2, 0.8), wz=(0.3, 0.8), shop=True),
    "office_e": _house_wall("office_e", srgb(214, 212, 206), fl=3.8, wx=(0.0, 1.0), wz=(0.42, 0.85), shop=True),
    "office_f": _house_wall("office_f", srgb(150, 140, 128), fl=3.6, ww=1.5, wx=(0.22, 0.78), wz=(0.2, 0.86), shop=True),
    "office_d": _house_wall("office_d", srgb(92, 84, 80)),
    # 高層のガラスの外壁(写真 05 の青山OM-SQUARE、写真 02 の左の塔): 暗い青緑のガラス、空を映す
    # 階ごとの白っぽい帯(床の位置)と、そのあいだの暗いガラス。縦の桟は 1.3 m おき
    "office_glass": _house_wall("office_glass", srgb(150, 162, 170), rough=0.12, metal=0.35, spec=0.8,
                                fl=4.0, ww=2.6, wx=(0.0, 1.0), wz=(0.0, 0.78), dirt=0.0),
    "office_glass2": _house_wall("office_glass2", srgb(168, 170, 172), rough=0.18, metal=0.25, spec=0.7,
                                 fl=4.0, ww=3.0, wx=(0.0, 1.0), wz=(0.0, 0.72), dirt=0.0),
    "roof_flat_a": _noisy("roof_flat_a", srgb(150, 150, 148), 0.9, scale=0.3, amount=0.15),
    "roof_flat_b": _noisy("roof_flat_b", srgb(118, 122, 124), 0.9, scale=0.3, amount=0.15),
    "court": _noisy("court", srgb(150, 158, 128), 0.85, scale=0.5, amount=0.08),   # 砂入り人工芝(空中写真のコートの中は (168,174,158)〜(182,174,162) の色みの薄い灰緑・灰ベージュ)
    "paving_light": _noisy("paving_light", srgb(216, 214, 209), 0.9, scale=0.6, amount=0.08),
    "paving_red": _noisy("paving_red", srgb(122, 78, 66), 0.9, scale=0.6, amount=0.10),   # 西の道路ぞいの赤茶の帯(空中写真)
    "brick_wall": _noisy("brick_wall", srgb(150, 86, 66), 0.9, scale=0.8, amount=0.15),
    "ground_far": _noisy("ground_far", srgb(104, 110, 102), 0.95, scale=0.004, amount=0.2),
    "turf2": _noisy("turf2", srgb(84, 106, 56), 0.95, scale=0.06, amount=0.32),   # 練習場の芝(空中写真では冬の枯れ色。季節を夏に合わせ、すり切れた緑)
    "hockey": _noisy("hockey", srgb(96, 160, 150), 0.85, scale=0.2, amount=0.06),
    "asphalt_dark": _noisy("asphalt_dark", srgb(66, 66, 70), 0.95, scale=0.5, amount=0.15),
    "leaf_a": _noisy("leaf_a", srgb(52, 92, 40), 0.9, scale=1.5, amount=0.35),
    "leaf_b": _noisy("leaf_b", srgb(70, 108, 46), 0.9, scale=1.5, amount=0.35),
    "mountain": _noisy("mountain", srgb(44, 64, 66), 1.0, scale=0.004, amount=0.15),
    "grass": _grass,
    "line_white": _line_paint,
    "concrete": _concrete("concrete", srgb(142, 143, 146)),
    "concrete_dark": _concrete("concrete_dark", srgb(72, 72, 74), rough=0.9),
    "concrete_band": _concrete("concrete_band", srgb(194, 193, 192), rough=0.75, bump=0.04, patch=0.04, streak=0.02),
    "concrete_light": _concrete("concrete_light", srgb(186, 185, 183), rough=0.8, patch=0.05, streak=0.03),
    "stair_wall": _concrete("stair_wall", srgb(174, 179, 180), rough=0.8, patch=0.05, streak=0.03),                  # 大階段の両脇の壁。少し青みの灰色(写真 K03・B_03)
    "seat_blue": _seat("seat_blue", srgb(70, 150, 212)),
    "seat_yellow": _seat("seat_yellow", srgb(206, 186, 104)),
    "asphalt": _noisy("asphalt", srgb(92, 92, 94), 0.95, scale=0.5, amount=0.15, bump=0.2),
    "paving_brick": _brick_paving,
    "paving_brick_plain": _noisy("paving_brick", srgb(140, 92, 76), 0.9, scale=0.6, amount=0.12, bump=0.15),
    "paving_grey": _noisy("paving_grey", srgb(170, 168, 162), 0.9, scale=0.6, amount=0.10, bump=0.15),
    "apron": _noisy("apron", srgb(18, 55, 12), 0.9, scale=2.0, amount=0.10, bump=0.3),
    "lawn": _noisy("lawn", srgb(74, 110, 52), 0.95, scale=0.3, amount=0.25, bump=0.3),
    "dirt": _noisy("dirt", srgb(170, 150, 118), 0.95, scale=0.3, amount=0.15),
}
_builders.update({
    "gate_plate": _noisy("gate_plate", srgb(110, 106, 100), 0.6, scale=0.8, amount=0.25, metal=0.3),   # 梁の灰色の鋼板(下の縁がさびる)
    "corten": _noisy("corten", srgb(114, 70, 52), 0.8, scale=0.5, amount=0.3, metal=0.2),             # 門の上の看板のさびた鋼板
    "granite_red": _noisy("granite_red", srgb(132, 78, 66), 0.5, scale=40.0, amount=0.35),            # 像の台(赤い御影石の粒)
    "seatmap": _noisy("seatmap", srgb(110, 170, 150), 0.6, scale=3.0, amount=0.6),                     # 座席表の板(色分けした座席図。写真で細部は読めない)
    # 神宮球場(写真 040・060・068・064 の色)
    "jingu_turf": _noisy("jingu_turf", srgb(58, 116, 62), 0.9, scale=0.15, amount=0.10),
    "jingu_turf_dark": _noisy("jingu_turf_dark", srgb(44, 96, 54), 0.9, scale=0.3, amount=0.10),
    "jingu_clay": _noisy("jingu_clay", srgb(184, 98, 74), 0.95, scale=0.4, amount=0.12),           # アンツーカー(赤土)
    "jingu_terracotta": _noisy("jingu_terracotta", srgb(150, 84, 78), 0.85, scale=0.6, amount=0.12),  # 外壁の赤茶の塗り壁(写真 068)
    "jingu_terracotta_dark": _noisy("jingu_terracotta_dark", srgb(96, 52, 48), 0.9, scale=0.6, amount=0.12),
    "jingu_seat_in": _seat("jingu_seat_in", srgb(36, 82, 178)),
    "jingu_seat_out": _seat("jingu_seat_out", srgb(46, 98, 188)),
    "tile_cream": _tile_wall("tile_cream", srgb(226, 220, 200), srgb(150, 146, 136)),                 # 英文の板の小さな白いタイル
})

# ---- 単色のもの ----
define("white_paint", color=srgb(236, 236, 232), rough=0.45)
define("line_yellow", color=srgb(196, 158, 78), rough=0.85)
_builders["asphalt_entry"] = lambda: _noisy("asphalt_entry", srgb(80, 74, 67), 0.95, scale=0.9, amount=0.14, bump=0.2)()
_builders["ground_wall"] = lambda: _concrete("ground_wall", srgb(168, 162, 152), rough=0.8, bump=0.04, patch=0.05, streak=0.03)()
_builders["asphalt_road"] = lambda: _noisy("asphalt_road", srgb(132, 118, 98), 0.95, scale=0.9, amount=0.14, bump=0.2)()
_builders["shop_wall"] = lambda: _concrete("shop_wall", srgb(178, 176, 174), rough=0.75, bump=0.04, patch=0.04, streak=0.02)()        # 道路の黄色い線(写真 06)
define("white_steel", color=srgb(228, 230, 230), rough=0.4, metal=0.0)
define("grey_steel", color=srgb(140, 144, 148), rough=0.45, metal=0.6)
define("dark_steel", color=srgb(38, 40, 44), rough=0.5, metal=0.3)
define("stair_steel", color=srgb(94, 102, 112), rough=0.6, metal=0.2)   # 南の裏の鉄の階段(写真 02 の日陰で 70〜85)
define("black", color=srgb(16, 16, 18), rough=0.6)
define("flag_pole", color=srgb(206, 206, 200), rough=0.5)
define("pad_white", color=srgb(240, 240, 240), rough=0.55)
define("pad_red", color=srgb(196, 28, 48), rough=0.5)
define("flag_red", color=srgb(214, 36, 40), rough=0.7)
define("seat_red", color=srgb(200, 22, 16), rough=0.6, spec=0.3)
# 秩父宮: 水色寄りの青と、からし色の黄(写真の日なたの青は sRGB で約 (119,175,219))
define("vom_blue", color=srgb(118, 168, 204), rough=0.6)     # 写真 023・025 の箱の空色(座席より少し灰色)
define("vom_inner", color=srgb(52, 78, 104), rough=0.8)      # 箱の内側の天井(影の濃い青)
define("vom_yellow", color=srgb(222, 204, 128), rough=0.7)
define("vom_red", color=srgb(196, 44, 40), rough=0.6)
define("jingu_seats", color=srgb(46, 92, 168), rough=0.6)
define("jingu_fence_blue", color=srgb(22, 62, 150), rough=0.6)       # 外野フェンスと内野の前の壁の青(写真 040)
define("jingu_facade_grey", color=srgb(150, 150, 146), rough=0.8)    # 正面の外壁の灰色の格子(写真 064)
define("jingu_facade_brick", color=srgb(118, 64, 54), rough=0.85)    # れんがの板
define("jingu_signboard", color=srgb(32, 32, 33), rough=0.85)
define("jingu_board_back", color=srgb(118, 116, 112), rough=0.6, metal=0.3)   # スコアボードの裏の灰色の箱(写真 068)
define("jingu_ad_red", color=srgb(200, 30, 36), rough=0.5)
define("jingu_ad_yellow", color=srgb(244, 206, 40), rough=0.5)
define("shutter_white", color=srgb(226, 228, 228), rough=0.5, metal=0.3)
define("jingu_net", color=srgb(90, 96, 92), rough=0.7, alpha=0.10)
define("jingu_cladding", color=srgb(124, 110, 102), rough=0.6, metal=0.2)      # 外野中央の棟のこげ茶の板張り(写真 070・072)
define("jingu_cladding_dark", color=srgb(84, 62, 56), rough=0.6, metal=0.3)
define("jingu_tower_grey", color=srgb(128, 124, 120), rough=0.7)            # 外野の外の階段の塔の灰色の板(写真 068)
define("jingu_navy", color=srgb(26, 40, 118), rough=0.75)                    # 正面の TICKETS の紺(写真 064)
define("jingu_backscreen", color=srgb(20, 24, 22), rough=0.9)
define("jingu_pole_yellow", color=srgb(232, 192, 40), rough=0.5)
define("facade_beige", color=srgb(200, 196, 182), rough=0.8)    # メインの裏の明るい板と帯の四角(写真 413・048・005)
define("facade_grey", color=srgb(140, 140, 130), rough=0.85)    # メインの裏の帯と部屋の階の外壁(写真 413 の緑がかった灰色)
define("concourse_dark", color=srgb(46, 48, 50), rough=0.9)     # スタンドの下の暗い吹き抜け
define("gate_grey", color=srgb(104, 98, 92), rough=0.7)          # 正面入場口の角柱(写真 031・724 の焦げ茶がかった灰色)
define("gate_red", color=srgb(196, 72, 44), rough=0.6)          # 角柱の外の角の赤い縦の線(写真 724・45)
define("gate_board", color=srgb(84, 70, 60), rough=0.75)        # 門の上の看板の枠の板(行事のない日の焦げ茶。写真 724)
define("gate_bronze", color=srgb(92, 84, 72), rough=0.6, metal=0.3)  # 門の梁(施設名の板)
define("gate_letters", color=srgb(176, 168, 150), rough=0.5, metal=0.4)
define("nat_seats", color=srgb(112, 118, 96), rough=0.7)        # 国立競技場の客席(白・黄緑・深緑・茶のまだら。遠目の平均)
define("wood_louver", color=srgb(146, 108, 72), rough=0.8)      # 国立競技場の外の軒(木のルーバー)
define("ath_deck", color=srgb(100, 99, 94), rough=0.9)          # 公園の灰色の舗装・屋上
define("ath_apron", color=srgb(58, 122, 96), rough=0.9)          # 陸上競技場の緑の床
define("ath_steel", color=srgb(150, 160, 170), rough=0.5)
define("ath_seat_blue", color=srgb(104, 122, 146), rough=0.7)
define("ath_seat_beige", color=srgb(150, 138, 118), rough=0.8)
define("ath_seat_green", color=srgb(88, 108, 98), rough=0.8)
define("track_red", color=srgb(168, 74, 56), rough=0.85)        # 陸上のトラック
define("water", color=srgb(48, 88, 112), rough=0.08, spec=0.6)
define("seat_grey", color=srgb(150, 152, 156), rough=0.42)
define("glass", color=srgb(150, 175, 185), rough=0.06, metal=0.0, transmission=0.0, alpha=1.0, spec=1.0, coat=1.0)
define("glass_dark", color=srgb(34, 44, 52), rough=0.05, spec=1.0, coat=1.0)
define("poly_clear", color=srgb(225, 235, 240), rough=0.15, alpha=0.35)
define("bench_blue", color=srgb(30, 60, 130), rough=0.5)
define("fence_mesh", color=srgb(96, 112, 104), rough=0.6, metal=0.3, alpha=0.38)   # 網の柵(写真 018・025。目の細かい金網を半透明で)
define("coping_metal", color=srgb(196, 202, 206), rough=0.22, metal=1.0)      # 西の出入口の笠木(空を映して水色、屋根を映して黒く見える)
define("galv_w", color=srgb(158, 163, 162), rough=0.6)             # バックスタンドのもの(写真 K08・WS では床と同じくらいの明るさ)
define("galv", color=srgb(200, 206, 208), rough=0.6)               # 席の下の亜鉛めっきの梁と受け
define("grating", color=srgb(70, 68, 68), rough=0.8)                            # 横通路の排水の格子
define("aluminium", color=srgb(190, 192, 194), rough=0.35, metal=0.9)
define("roof_sheet", color=srgb(196, 198, 196), rough=0.55, metal=0.2)
define("roof_under", color=srgb(214, 214, 210), rough=0.6)
define("screen_frame", color=srgb(50, 54, 58), rough=0.45)    # 箱(晴れの写真 09 で濃い灰色)
define("screen_clock", color=srgb(58, 62, 67), rough=0.5)     # 時計の板(枠よりわずかに明るい、細い升目)
define("screen_leg", color=srgb(128, 132, 136), rough=0.5)    # 脚(写真 09・2 で明るめの灰色)
define("lamp_off", color=srgb(74, 78, 84), rough=0.12, spec=1.0)
define("tower_pole", color=srgb(58, 56, 58), rough=0.45, metal=0.2)   # 記念碑の写真: こげ茶
define("flag_a", color=srgb(240, 240, 240), rough=0.7)
define("flag_b", color=srgb(30, 70, 160), rough=0.7)
define("flag_c", color=srgb(150, 30, 50), rough=0.7)
define("flag_d", color=srgb(40, 130, 70), rough=0.7)
define("sign_white", color=srgb(240, 240, 236), rough=0.5)
define("sign_blue", color=srgb(20, 90, 170), rough=0.5)
define("sign_green", color=srgb(30, 120, 80), rough=0.5)
define("sign_yellow", color=srgb(240, 200, 40), rough=0.5)
define("sign_red", color=srgb(200, 40, 40), rough=0.5)
define("sign_navy", color=srgb(20, 30, 70), rough=0.5)
define("sign_gold", color=srgb(176, 142, 78), rough=0.5)
define("sign_pink", color=srgb(222, 60, 130), rough=0.5)
define("text_dark", color=srgb(20, 22, 30), rough=0.6)
define("text_white", color=srgb(245, 245, 245), rough=0.6)
define("text_red", color=srgb(200, 30, 36), rough=0.6)
define("trunk", color=srgb(80, 62, 48), rough=0.9)
define("roof_a", color=srgb(62, 66, 74), rough=0.8)
define("roof_membrane", color=srgb(232, 234, 232), rough=0.45)
define("roof_gear", color=srgb(176, 178, 176), rough=0.5, metal=0.3)
define("roof_b", color=srgb(58, 76, 104), rough=0.8)
define("roof_c", color=srgb(98, 80, 72), rough=0.8)
define("aisle_dark", color=srgb(46, 46, 50), rough=0.9)
define("factory_roof", color=srgb(120, 132, 140), rough=0.5, metal=0.4)
define("factory_wall", color=srgb(176, 178, 176), rough=0.8)
define("rail", color=srgb(120, 110, 100), rough=0.4, metal=0.8)
define("ballast", color=srgb(110, 104, 96), rough=1.0)
define("train_body", color=srgb(220, 222, 224), rough=0.4)

# ---- 熊谷 ----
# 座席は 紺・青・水色・白 の 4 色(コトブキの事例)。写真 SE2・SS2 の日なたの青は sRGB で約 (60,120,180)
_builders.update({
    "kseat_navy": _seat("kseat_navy", srgb(44, 75, 129)),
    "kseat_blue": _seat("kseat_blue", srgb(58, 99, 158)),
    "kseat_sky": _seat("kseat_sky", srgb(78, 134, 185)),
    "kseat_white": _seat("kseat_white", srgb(208, 207, 206)),
})
# 10 回目に足した素材(写真の日なた・日かげの色から)
_builders.update({
    "concrete_step": _concrete("concrete_step", srgb(200, 199, 191), rough=0.85, patch=0.08, streak=0.05),
    "floor_west": _concrete("floor_west", srgb(158, 160, 162), rough=0.6, patch=0.08, streak=0.0),        # 西(1991 年の古いスタンド)の床は灰色の塗り(写真 K08)
    "step_west": _concrete("step_west", srgb(166, 168, 170), rough=0.6, patch=0.06, streak=0.0),
    "concrete_floor": _concrete("concrete_floor", srgb(164, 162, 156), rough=0.85, patch=0.10, streak=0.0),
    "concrete_strip": _concrete("concrete_strip", srgb(180, 178, 170), rough=0.9, patch=0.12, streak=0.0),
    "strip_green": _concrete("strip_green", srgb(150, 152, 138), rough=0.9, patch=0.10, streak=0.0),        # バックスタンドの前の犬走り(写真 WS)
    "paver_light": _concrete("paver_light", srgb(172, 171, 163), rough=0.9, patch=0.10, streak=0.0),
    "concrete_wall_base": _concrete("concrete_wall_base", srgb(158, 157, 152), rough=0.85, patch=0.06, streak=0.03),
    "concrete_nose": _concrete("concrete_nose", srgb(188, 186, 180), rough=0.85, patch=0.06, streak=0.03),
    "coping": _concrete("coping", srgb(212, 210, 203), rough=0.7, bump=0.05, patch=0.06, streak=0.03),
    "coping_brown": _concrete("coping_brown", srgb(186, 174, 156), rough=0.8, patch=0.10, streak=0.05),
    "press_wall": _concrete("press_wall", srgb(161, 156, 149), rough=0.75, bump=0.05, patch=0.04, streak=0.04),
    "glass_rail": _clear_glass("glass_rail", (0.80, 0.90, 0.92, 1.0), base_mix=0.03),
    "glass_gable": _clear_glass("glass_gable", (0.46, 0.64, 0.67, 1.0), spec_tint=(0.80, 0.96, 0.98, 1), base_mix=0.02, gloss=0.6, veil=(0.13, (0.33, 0.55, 0.62, 1.0))),
})
define("recess_dark", color=srgb(66, 67, 68), rough=0.95)
_builders["under_stair"] = lambda: emissive("under_stair", srgb(200, 198, 190), 0.008, 0.0, base=srgb(124, 121, 116))
define("paving_mauve", color=srgb(122, 119, 124), rough=0.9)
define("cap_metal", color=srgb(184, 184, 184), rough=0.38, metal=0.7)   # 端の壁の金属の笠木(写真 K07: 空を映して水色)
define("sign_black", color=srgb(22, 22, 24), rough=0.5)
define("text_gate", color=srgb(52, 54, 56), rough=0.7)
define("gable_frame", color=srgb(92, 98, 101), rough=0.42, metal=0.5, spec=0.5)      # 日なたで白く光り、かげで暗い金属(写真 K03 と EE)
define("gable_tube", color=srgb(176, 172, 162), rough=0.6)
define("gable_board", color=srgb(172, 174, 172), rough=0.7)
def _dome_skin():
    """熊谷ドームの屋根。場所(park.MEMB の楕円の内か外か)で、白い膜と灰色がかった白の金属を塗り分ける(写真 B06・K01)。"""
    from . import park
    m = _principled("dome_skin", srgb(186, 184, 174), rough=0.5)
    N, L = m.node_tree.nodes, m.node_tree.links
    geo, sep = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Position"], sep.inputs[0])

    def mt(op, a, b):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]
    (cx, cy), a, b = park.MEMB["c"], park.MEMB["a"], park.MEMB["b"]
    import math
    dx, dy, r = mt("SUBTRACT", sep.outputs[0], cx), mt("SUBTRACT", sep.outputs[1], cy), math.radians(park.MEMB["rot"])
    u = mt("DIVIDE", mt("ADD", mt("MULTIPLY", dx, math.cos(r)), mt("MULTIPLY", dy, math.sin(r))), a)
    v = mt("DIVIDE", mt("SUBTRACT", mt("MULTIPLY", dy, math.cos(r)), mt("MULTIPLY", dx, math.sin(r))), b)
    f = mt("LESS_THAN", mt("ADD", mt("MULTIPLY", u, u), mt("MULTIPLY", v, v)), 1.0)
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
    L.new(f, mx.inputs["Factor"])
    mx.inputs["A"].default_value, mx.inputs["B"].default_value = srgb(186, 184, 174), srgb(236, 238, 240)
    L.new(mx.outputs["Result"], N.get("Principled BSDF").inputs["Base Color"])
    return m


_builders["dome_skin"] = _dome_skin
define("dome_white", color=srgb(236, 238, 240), rough=0.5)
define("stad_seat", color=srgb(138, 150, 164), rough=0.6)
define("stad_lamp", color=srgb(66, 78, 82), rough=0.3)
define("seat_frame", color=srgb(60, 62, 66), rough=0.55, spec=0.35)  # 席の間の黒い板(写真では真っ黒でなく濃い灰)
define("seat_tag", color=srgb(196, 200, 202), rough=0.5)
define("seat_no", color=srgb(124, 133, 146), rough=0.6)          # 背の裏の楕円の番号札(写真 SE2 の寄り: 白い席の上でも灰色に見える)
define("cup_black", color=srgb(30, 31, 33), rough=0.45)
define("kerb_dark", color=srgb(120, 126, 126), rough=0.8)                                  # バックスタンドの両端の壁の土台(写真 WS)
define("cap_fascia", color=srgb(112, 116, 120), rough=0.5, metal=0.25)                      # 笠木の垂れ(写真 K07: 上の面より暗い)
define("band_glass", color=srgb(30, 32, 36), rough=0.30, spec=0.4)                         # バックスタンドの前の帯のガラス(写真 K07・WS: ほとんど黒い)
define("band_wall", color=srgb(82, 85, 88), rough=0.8)
define("grate_grey", color=srgb(140, 145, 148), rough=0.6, metal=0.3)
define("glass_vip", color=srgb(22, 32, 36), rough=0.04, spec=0.8, coat=0.6)
define("frame_dark", color=srgb(40, 45, 50), rough=0.45, metal=0.3)
define("fin_teal", color=srgb(150, 188, 182), rough=0.3)
define("fin_side", color=srgb(112, 120, 124), rough=0.6, metal=0.05)
define("panel_end", color=srgb(76, 80, 88), rough=0.7)
define("concrete_deep", color=srgb(120, 124, 126), rough=0.9)
define("lamp_head", color=srgb(66, 76, 84), rough=0.4, metal=0.3)
_builders["street_lens"] = lambda: emissive("street_lens", (1.0, 0.93, 0.80, 1.0), 0.0, 14.0, base=srgb(206, 210, 208))      # 街灯の下の面(夜に光る。色と強さは推定)
_builders["tube_lamp"] = lambda: emissive("tube_lamp", (1.0, 0.95, 0.86, 1.0), 0.0, 9.0, base=srgb(236, 236, 232))           # 白い棒の灯り(昼は白い塗装に見える)
define("shutter_black", color=srgb(54, 54, 59), rough=0.6)


def _slot_end():
    """縦の格子の奥の、素通しの窓。斜めから見ると建物の角を抜けて空が見え(写真 B_03 は明るい)、正面からは暗い部屋が見える(写真 K03)。"""
    m = emissive("slot_end", srgb(176, 192, 200), 0.42, 0.03, base=srgb(92, 106, 110))
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    geo = N.new("ShaderNodeNewGeometry")
    dot = N.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    L.new(geo.outputs["Incoming"], dot.inputs[0]); L.new(geo.outputs["Normal"], dot.inputs[1])
    ab = N.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"
    L.new(dot.outputs["Value"], ab.inputs[0])
    mr = N.new("ShaderNodeMapRange")
    for k, v in (("From Min", 0.68), ("From Max", 0.84), ("To Min", 1.0), ("To Max", 0.18)):
        mr.inputs[k].default_value = v
    L.new(ab.outputs[0], mr.inputs["Value"])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (0, 0, 0, 1)
    mix.inputs["B"].default_value = srgb(176, 192, 200)
    L.new(mr.outputs["Result"], mix.inputs["Factor"])
    L.new(mix.outputs["Result"], N.get("Principled BSDF").inputs["Emission Color"])
    return m


_builders["slot_end"] = _slot_end
_builders["soffit_end"] = lambda: emissive("soffit_end", srgb(160, 168, 172), 0.17, 0.04)
_builders["concrete_eave"] = lambda: emissive("concrete_eave", srgb(150, 160, 160), 0.018, 0.03, base=srgb(170, 171, 166))
_builders["ceiling_light"] = lambda: emissive("ceiling_light", srgb(200, 196, 184), 0.010, 0.05, base=srgb(96, 97, 94))
define("fin_light", color=srgb(172, 175, 175), rough=0.45, metal=0.2)
define("lounge_grey", color=srgb(120, 122, 120), rough=0.8)
define("wood_light", color=srgb(196, 150, 92), rough=0.6)
define("roof_white", color=srgb(224, 227, 228), rough=0.45, metal=0.1)
define("soffit_panel", color=srgb(196, 196, 190), rough=0.7)
define("turf_seam", color=srgb(156, 128, 84), rough=0.95)
define("beam_black", color=srgb(44, 45, 48), rough=0.6)
define("roof_black", color=srgb(64, 63, 62), rough=0.8)
_builders["press_soffit"] = lambda: emissive("press_soffit", srgb(196, 200, 212), 0.010, 0.0, base=srgb(92, 92, 94))
define("press_gutter", color=srgb(186, 187, 190), rough=0.5)          # 記者席の屋根の裏(写真 K08・SSs: 真っ黒でなく、梁が見える濃い灰)
_builders["press_beam"] = lambda: emissive("press_beam", srgb(196, 200, 212), 0.012, 0.0, base=srgb(66, 67, 70))
define("press_edge", color=srgb(172, 172, 170), rough=0.5, metal=0.2)   # 記者席の屋根の縁(写真 K08: 白ではなく明るい灰)
define("grating", color=srgb(150, 152, 152), rough=0.6, metal=0.4, alpha=0.5)
define("spandrel", color=srgb(112, 128, 136), rough=0.6)
define("door_grey", color=srgb(170, 172, 170), rough=0.6)
define("glass_blue", color=srgb(16, 24, 28), rough=0.1, spec=0.6, coat=0.3)   # メインの妻壁のガラス(写真 p01・B_03・04 で暗い緑がかった灰色。4 回目に暗く)
define("corrugated", color=srgb(150, 152, 150), rough=0.55, metal=0.4)                       # 記者席の屋根の縁の波板(写真 SE2)
define("rib_white", color=srgb(232, 234, 234), rough=0.45, metal=0.2)                        # メインの裏の白い波板の帯
define("louver_grey", color=srgb(120, 124, 128), rough=0.5, metal=0.4)
define("riser_green", color=srgb(60, 150, 90), rough=0.6)
define("riser_blue", color=srgb(40, 110, 190), rough=0.6)
# スタンドの外側(写真 Kumagayarugby-02・03、Facade_01)
_builders.update({
    "asphalt": lambda: _noisy("asphalt", srgb(90, 87, 83), 0.95, scale=0.9, amount=0.12)(),             # 南と東の広場の黒いアスファルト(写真 K02 は 78、K03 は 101 が合う。間を取る)
    "bed_dry": lambda: _noisy("bed_dry", srgb(96, 84, 68), 0.95, scale=40.0, amount=0.8, bump=1.0)(),   # 11 月の枯れた植え込み(記念碑の写真)
    "flowers_red": lambda: _noisy("flowers_red", srgb(76, 27, 30), 0.9, scale=22.0, amount=0.6, bump=1.0)(),   # 写真 02 の日なたで (112, 37, 40)
    "shrub_red": lambda: _noisy("shrub_red", srgb(64, 22, 19), 0.95, scale=16.0, amount=0.55, bump=1.0)(),   # バックスタンドの裏の赤い葉の植え込み(写真 06、冬の暗い赤)   # 植え込みの赤い花(写真 02・03)
    "band_white": lambda: _concrete("band_white", srgb(206, 208, 206), rough=0.7, bump=0.05, patch=0.06, streak=0.05)(),  # 北南の上の縁の帯
})
define("joint_dark", color=srgb(120, 122, 122), rough=0.8)
define("seal_dark", color=srgb(74, 72, 84), rough=0.7)              # 太い目地の詰め物(写真 SSs)
define("coping_metal", color=srgb(206, 210, 214), rough=0.42, metal=0.35)   # 南北の縁の金属の笠
define("joint_brown", color=srgb(138, 126, 110), rough=0.9)          # 床の目地のよごれ(写真 SSs)
define("wall_grey", color=srgb(112, 116, 120), rough=0.8)                                   # 通路の奥の壁(写真 02 の暗い灰色)
define("door_red", color=srgb(204, 34, 44), rough=0.5)
define("door_green", color=srgb(96, 200, 146), rough=0.5)
define("door_blue", color=srgb(24, 98, 214), rough=0.5)

define("stone_pink", color=srgb(154, 139, 130), rough=0.75)   # ラグビーボールの石の柱(写真 06 の淡い桃色の石)
define("stone_grey", color=srgb(150, 150, 146), rough=0.8)    # 石の柱の上のボール、植え込みの縁石(写真 06)
define("mon_pole", color=srgb(66, 40, 34), rough=0.55, metal=0.2)        # 記念碑の道しるべの柱(写真の茶色)
define("sign_maroon", color=srgb(130, 26, 58), rough=0.75)
define("sign_sa_green", color=srgb(26, 66, 36), rough=0.75)
define("sign_sky", color=srgb(104, 192, 218), rough=0.75)
define("sign_usa", color=srgb(218, 222, 228), rough=0.75)
define("glass_teal", color=srgb(96, 130, 128), rough=0.15, metal=0.3)   # 外の通路の奥の小窓(写真 06)
define("soil_dark", color=srgb(48, 40, 34), rough=1.0)   # 植え込みの根元の土
define("wall_dark", color=srgb(34, 36, 44), rough=0.85)   # 南の裏の部屋の上の暗い奥(写真 02)
define("membrane_white", color=srgb(232, 232, 226), rough=0.6)   # 北西の膜の屋根(空中写真)
define("roof_blue", color=srgb(48, 70, 100), rough=0.95, spec=0.1)   # 北西の青い屋根(空中写真)
define("text_navy", color=srgb(24, 34, 62), rough=0.5)       # 帯の施設名の文字(写真 06 の濃い紺)


def _stair_graphic(name, y_left=-62.0, width=13.2, height=5.632, z0=-1.222):
    """南の大階段の蹴上げの絵(assets/stair_graphic.png、tools/make_stair_graphic.py)。絵の左(西)の端が Y = y_left、
    下の端が Z = z0、幅 width・高さ height(階段の上り切る高さ)。世界の位置から絵の座標を計算するので、段ごとに絵の続きが貼られる。"""
    def build():
        import os
        m = _principled(name, srgb(80, 170, 90), rough=0.55)
        nt = m.node_tree
        N, L = nt.nodes, nt.links
        b = N.get("Principled BSDF")
        geo = N.new("ShaderNodeNewGeometry")
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(geo.outputs["Position"], sep.inputs[0])
        u = N.new("ShaderNodeMath"); u.operation = "MULTIPLY_ADD"
        u.inputs[1].default_value = -1.0 / width
        u.inputs[2].default_value = y_left / width
        L.new(sep.outputs["Y"], u.inputs[0])
        v = N.new("ShaderNodeMath"); v.operation = "MULTIPLY_ADD"
        v.inputs[1].default_value = 1.0 / height
        v.inputs[2].default_value = -z0 / height
        L.new(sep.outputs["Z"], v.inputs[0])
        cmb = N.new("ShaderNodeCombineXYZ")
        L.new(u.outputs[0], cmb.inputs[0]); L.new(v.outputs[0], cmb.inputs[1])
        tex = N.new("ShaderNodeTexImage")
        p = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets", "stair_graphic.png")
        tex.image = bpy.data.images.load(p, check_existing=True)
        tex.extension = "EXTEND"
        L.new(cmb.outputs[0], tex.inputs["Vector"])
        L.new(tex.outputs["Color"], b.inputs["Base Color"])
        return m
    return build


_builders["stair_graphic"] = _stair_graphic("stair_graphic")

define("tower_dark", color=srgb(48, 50, 54), rough=0.55, metal=0.3)
define("grating_dark", color=srgb(40, 42, 44), rough=0.7, metal=0.2, alpha=0.6)
define("lamp_body", color=srgb(120, 122, 122), rough=0.5, metal=0.5)

# メインの裏(写真 Facade_01・B_03・K03。10 回目)
define("rim_joint", color=srgb(196, 194, 190), rough=0.6)
define("rib_shade", color=srgb(150, 150, 146), rough=0.7)
define("panel_dark", color=srgb(74, 80, 88), rough=0.7)                      # 1 階の青みの濃い灰色の壁
define("panel_tri", color=srgb(50, 53, 57), rough=0.75)                      # 東の壁の三角の濃い板(写真 K03・B_03)
define("panel_mid", color=srgb(83, 89, 98), rough=0.6)
define("pipe_white", color=srgb(226, 230, 232), rough=0.5)
define("joint_soft", color=srgb(158, 160, 160), rough=0.8)
define("panel_side", color=srgb(143, 147, 152), rough=0.7)                   # 縦じまの張り出しの側面
def _glass_back():
    """メインの裏の 3 階の窓。昼は空を映す不透明な面、夜は室内の明かりの色に光る(明るさは推定)。"""
    m = _principled("glass_back", srgb(120, 140, 146), rough=0.05, metal=0.55, spec=1.0, coat=1.0, emit=(1.0, 0.88, 0.68, 1.0), emit_strength=0.0)
    m["emit_day"], m["emit_night"] = 0.0, 0.42
    return m


_builders["glass_back"] = _glass_back
define("mullion_navy", color=srgb(40, 48, 66), rough=0.5, metal=0.3)
define("siding_dark", color=srgb(38, 39, 41), rough=0.65)
define("stripe_white", color=srgb(230, 233, 236), rough=0.6)
define("stripe_grey", color=srgb(185, 188, 194), rough=0.6)
define("stripe_mid", color=srgb(156, 157, 158), rough=0.6)
define("stripe_dark", color=srgb(94, 96, 98), rough=0.6)
define("stripe_rib", color=srgb(106, 108, 111), rough=0.6)
define("stripe_line", color=srgb(146, 148, 151), rough=0.5)
define("stripe_joint", color=srgb(60, 62, 66), rough=0.8)
define("stair_black", color=srgb(48, 52, 56), rough=0.6, metal=0.1)
define("stair_plate", color=srgb(84, 90, 98), rough=0.55, metal=0.1)         # 階段の縁の板と梁(縦棒より明るい青みの灰色)
define("board_white", color=srgb(214, 214, 214), rough=0.5)
define("room_slat", color=srgb(84, 84, 80), rough=0.8)
define("rim_joint_dark", color=srgb(206, 204, 198), rough=0.7)


def _band_metal():
    """白い波板の帯(真珠のような薄い灰色)。写真 Facade_01 では、曲がり始め(Z 15.6)の横の折れと、その下の小さなへこみが 1 枚ごとに見える。"""
    m = _principled("band_metal", srgb(226, 230, 232), rough=0.42, metal=0.10)
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N.get("Principled BSDF")
    sep = N.new("ShaderNodeSeparateXYZ")
    geo = N.new("ShaderNodeNewGeometry")
    L.new(geo.outputs["Position"], sep.inputs[0])

    def op(kind, a, bb=None, cc=None):
        n = N.new("ShaderNodeMath"); n.operation = kind
        for i, v in enumerate((a, bb, cc)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]
    X, Z = sep.outputs["X"], sep.outputs["Z"]
    cell = op("FLOOR", op("DIVIDE", op("ADD", X, 62.62), 125.24 / 302))
    wn = N.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "1D"
    L.new(cell, wn.inputs["W"])
    r = wn.outputs["Value"]
    fr = op("FRACT", op("DIVIDE", op("ADD", X, 62.62), 125.24 / 302))
    mid = op("SINE", op("MULTIPLY", fr, 3.14159))
    t = op("DIVIDE", op("SUBTRACT", Z, op("ADD", 15.58, op("MULTIPLY", r, 0.07))), 0.05)
    crease = op("MULTIPLY", op("EXPONENT", op("MULTIPLY", op("MULTIPLY", t, t), -1.0)), op("MULTIPLY", mid, op("ADD", 0.004, op("MULTIPLY", r, 0.007))))
    vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 3.2
    L.new(geo.outputs["Position"], vo.inputs["Vector"])
    d = op("DIVIDE", vo.outputs["Distance"], 0.16)
    dent = op("MULTIPLY", op("EXPONENT", op("MULTIPLY", op("MULTIPLY", d, d), -1.0)), 0.0034)
    below = op("MULTIPLY", op("LESS_THAN", Z, 15.55), dent)
    ns = N.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 1.6; ns.inputs["Detail"].default_value = 1.0
    L.new(geo.outputs["Position"], ns.inputs["Vector"])
    wave = op("MULTIPLY", ns.outputs["Fac"], 0.006)
    h = op("ADD", op("SUBTRACT", crease, below), wave)
    bp = N.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 1.0
    bp.inputs["Distance"].default_value = 1.0
    L.new(h, bp.inputs["Height"])
    L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


_builders["band_metal"] = _band_metal

def _leaf(name, cols, spec=None):
    """小さな葉。房ごとの乱数で色を選び、裏からの光を少し通す。"""
    def build():
        m = _principled(name, cols[0][1], rough=0.55)
        N, L = m.node_tree.nodes, m.node_tree.links
        b = N.get("Principled BSDF")
        if spec is not None:
            b.inputs["Specular IOR Level"].default_value = spec
        oi = N.new("ShaderNodeObjectInfo")
        geo = N.new("ShaderNodeNewGeometry")
        add = N.new("ShaderNodeMath"); add.operation = "ADD"
        L.new(oi.outputs["Random"], add.inputs[0]); L.new(geo.outputs["Random Per Island"], add.inputs[1])
        fr = N.new("ShaderNodeMath"); fr.operation = "FRACT"
        L.new(add.outputs[0], fr.inputs[0])
        r = N.new("ShaderNodeValToRGB")
        e = r.color_ramp.elements
        while len(e) < len(cols):
            e.new(0.5)
        for el, (p, c) in zip(e, cols):
            el.position = p; el.color = c
        L.new(fr.outputs[0], r.inputs[0]); L.new(r.outputs[0], b.inputs["Base Color"])
        try:
            b.inputs["Transmission Weight"].default_value = 0.0
            b.inputs["Subsurface Weight"].default_value = 0.0
        except KeyError:
            pass
        return m
    return build


# 冬のオタフクナンテンの赤い葉(写真 K02・K03: 暗い赤 → 深紅 → 明るい赤、ところどころ橙)
_builders["leaf_red"] = _leaf("leaf_red", [(0.0, srgb(112, 40, 44)), (0.35, srgb(176, 56, 62)), (0.7, srgb(214, 74, 80)), (0.93, srgb(228, 108, 92)), (1.0, srgb(222, 150, 84))])

# 南北の裏(写真 K02・K03)
define("siding_grey", color=srgb(118, 127, 141), rough=0.6)
define("line_ochre", color=srgb(196, 160, 82), rough=0.8)
define("siding_mid", color=srgb(150, 154, 160), rough=0.6)
define("siding_light", color=srgb(180, 182, 184), rough=0.6)
for _i, _c in enumerate(((210, 213, 216), (168, 174, 181), (142, 149, 158), (101, 111, 118), (85, 101, 118))):    # 真ん中の棟の壁(下から上へ濃くなる。写真 K02)
    define("siding_s%d" % _i, color=srgb(*_c), rough=0.6)
    define("siding_sj%d" % _i, color=srgb(*(round(q * 0.88) for q in _c)), rough=0.7)
define("bed_soil", color=srgb(92, 74, 62), rough=1.0)
define("dry_stem_a", color=srgb(148, 84, 66), rough=0.9)
define("dry_stem_b", color=srgb(176, 132, 104), rough=0.9)
define("bush_green_a", color=srgb(74, 98, 48), rough=0.8)
define("bush_green_b", color=srgb(96, 118, 62), rough=0.8)
define("fence_frame", color=srgb(62, 66, 72), rough=0.5)
define("fence_louver", color=srgb(118, 122, 128), rough=0.5)
define("screen_mesh", color=srgb(24, 25, 28), rough=0.9)
define("lid_frame", color=srgb(186, 182, 170), rough=0.9)
define("lid_iron", color=srgb(74, 70, 66), rough=0.85)
define("lid_patch", color=srgb(118, 112, 104), rough=0.9)
define("siding_joint", color=srgb(102, 108, 118), rough=0.8)
define("door_white", color=srgb(226, 228, 226), rough=0.5)
define("lamp_navy", color=srgb(40, 46, 56), rough=0.45, metal=0.3)
define("stair_white", color=srgb(222, 222, 218), rough=0.8)
define("stair_nose", color=srgb(214, 214, 210), rough=0.7)

# 西の裏(写真 06)
define("joint_band", color=srgb(150, 150, 147), rough=0.8)
define("coping_blue", color=srgb(71, 89, 109), rough=0.45, metal=0.2)      # 帯の上の青みの灰色の金属板
define("coping_grey", color=srgb(166, 160, 150), rough=0.7)
define("rail_grey", color=srgb(150, 148, 146), rough=0.45, metal=0.35)
define("lamp_grey", color=srgb(120, 124, 128), rough=0.5, metal=0.3)
define("lamp_brown", color=srgb(62, 46, 40), rough=0.6)
define("beige_post", color=srgb(206, 192, 164), rough=0.6)
define("frosted_panel", color=srgb(70, 75, 80), rough=0.5)
define("panel_text", color=srgb(44, 48, 56), rough=0.6)
define("post_brown", color=srgb(112, 102, 92), rough=0.6)
define("gate_white", color=srgb(140, 134, 122), rough=0.7)
define("steel_dark_plate", color=srgb(74, 82, 96), rough=0.35, metal=0.4)
define("steel_shiny", color=srgb(226, 226, 224), rough=0.34, metal=0.35)
define("stair_line", color=srgb(112, 100, 92), rough=0.9)
define("flag_green", color=srgb(18, 104, 62), rough=0.8)
define("flag_white", color=srgb(226, 226, 222), rough=0.8)
define("flag_orange", color=srgb(222, 104, 40), rough=0.8)
# 2018 年の旗: 薄い布で、空の光が透ける(写真 WS の拡大)
for _n, _c in (("white", (226, 226, 230)), ("pink", (226, 176, 196)), ("lilac", (196, 200, 226)), ("orange", (230, 140, 96)), ("black", (70, 72, 80))):
    _builders["flag18_" + _n] = lambda n=_n, c=_c: emissive("flag18_" + n, srgb(*c), 0.55, 0.0, base=srgb(*c))
define("flag_black", color=srgb(26, 27, 32), rough=0.8)
_builders["stair_stone"] = lambda: _noisy("stair_stone", srgb(152, 145, 138), 0.85, scale=1.6, amount=0.12)()
_builders["gravel"] = lambda: _noisy("gravel", srgb(184, 170, 154), 0.95, scale=14.0, amount=0.25, bump=0.4)()
_builders["leaf_hedge"] = _leaf("leaf_hedge", [(0.0, srgb(42, 24, 21)), (0.4, srgb(67, 30, 26)), (0.75, srgb(92, 40, 33)), (0.95, srgb(119, 57, 43)), (1.0, srgb(114, 92, 55))], spec=0.08)
_builders["leaf_hedge_green"] = _leaf("leaf_hedge_green", [(0.0, srgb(42, 37, 27)), (0.5, srgb(65, 58, 37)), (0.9, srgb(88, 75, 47)), (1.0, srgb(111, 83, 52))], spec=0.08)
define("sign_char", color=srgb(54, 58, 66), rough=0.5)
_builders["stone_kerb"] = lambda: _noisy("stone_kerb", srgb(126, 125, 122), 0.9, scale=9.0, amount=0.4, bump=0.8)()
_builders["leaf_hedge_near"] = _leaf("leaf_hedge_near", [(0.0, srgb(24, 32, 16)), (0.5, srgb(44, 58, 28)), (0.9, srgb(70, 86, 42)), (1.0, srgb(104, 92, 54))], spec=0.08)      # B グラウンドの西の生け垣の北の端(写真 B_06 の手前)
_builders["leaf_hedge_lawn"] = _leaf("leaf_hedge_lawn", [(0.0, srgb(56, 62, 24)), (0.45, srgb(82, 84, 38)), (0.75, srgb(112, 100, 58)), (1.0, srgb(148, 126, 86))], spec=0.05)      # 南の柵の外の芝の葉
_builders["leaf_dark"] = _leaf("leaf_dark", [(0.0, srgb(56, 66, 58)), (0.5, srgb(84, 96, 78)), (1.0, srgb(124, 120, 98))])
define("stone_ball", color=srgb(129, 132, 123), rough=0.65)


# ------------------------------------------------------------------ 東の練習グラウンド(bground.py)
def _season_noisy(name, summer, winter, spots=None, scale=0.12, amount=0.22, spot_scale=0.6, spot_at=(0.55, 0.68)):
    """夏と冬で色が変わる地面。spots は冬のまだらの色(緑の残り、土)。"""
    def build():
        m = _noisy(name, summer, 0.95, scale=scale, amount=amount, bump=0.35)()
        N, L = m.node_tree.nodes, m.node_tree.links
        b = N.get("Principled BSDF")
        mul = b.inputs["Base Color"].links[0].from_node
        geo = N.new("ShaderNodeNewGeometry")
        win = N.new("ShaderNodeMix"); win.data_type = "RGBA"
        win.inputs["A"].default_value = winter
        win.inputs["B"].default_value = spots or winter
        n1 = N.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = spot_scale; n1.inputs["Detail"].default_value = 6.0
        L.new(geo.outputs["Position"], n1.inputs["Vector"])
        r = N.new("ShaderNodeMapRange"); r.interpolation_type = "SMOOTHSTEP"
        r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = spot_at
        L.new(n1.outputs["Fac"], r.inputs["Value"]); L.new(r.outputs["Result"], win.inputs["Factor"])
        sel = N.new("ShaderNodeMix"); sel.data_type = "RGBA"
        sv = N.new("ShaderNodeValue"); sv.label = "winter"; sv.outputs[0].default_value = 0.0
        L.new(sv.outputs[0], sel.inputs["Factor"])
        sel.inputs["A"].default_value = summer
        L.new(win.outputs["Result"], sel.inputs["B"])
        L.new(sel.outputs["Result"], mul.inputs["A"])
        return m
    return build


def _grass_ground(name, summer, W, patch, at=(0.42, 0.62), near=0.58, span=(0.13, 0.05), fine=0.30, S=None, spec=0.5, soil=None):
    """近くで見る枯れた芝。W: 冬の色 3 つ(むらの低い所・中・高い所)。細かい葉のざらつきと、浅い角度ほど葉だけが見えて明るくなる差(near = 見下ろしたときの比)を入れる。"""
    def build():
        m = _principled(name, summer, rough=0.95, spec=spec)
        N, L = m.node_tree.nodes, m.node_tree.links
        b = N.get("Principled BSDF")
        geo = N.new("ShaderNodeNewGeometry")

        def noise(scale, detail=4.0, rough=0.6):
            n = N.new("ShaderNodeTexNoise")
            n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = scale, detail, rough
            L.new(geo.outputs["Position"], n.inputs["Vector"])
            return n.outputs["Fac"]

        def rng(v, a, c, p, q, smooth=False):
            n = N.new("ShaderNodeMapRange")
            if smooth:
                n.interpolation_type = "SMOOTHSTEP"
            for k, x in zip(("From Min", "From Max", "To Min", "To Max"), (a, c, p, q)):
                n.inputs[k].default_value = x
            L.new(v, n.inputs["Value"])
            return n.outputs["Result"]

        def mul(a, c):
            n = N.new("ShaderNodeMath"); n.operation = "MULTIPLY"
            L.new(a, n.inputs[0]); L.new(c, n.inputs[1])
            return n.outputs[0]
        r = N.new("ShaderNodeValToRGB")
        e = r.color_ramp.elements
        e.new(0.5)
        for el, (p, c) in zip(e, ((at[0], W[0]), ((at[0] + at[1]) / 2, W[1]), (at[1], W[2]))):
            el.position, el.color = p, c
        L.new(noise(patch, 6.0), r.inputs[0])
        win = r.outputs[0]
        if soil:                                                     # (X の始め, 終わり, 色): 木の下の土。境目はまだら(写真 B_01・B_02 の手前)
            px = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], px.inputs[0])
            ma = N.new("ShaderNodeMath"); ma.operation = "MULTIPLY_ADD"
            L.new(noise(0.9, 6.0, 0.7), ma.inputs[0]); ma.inputs[1].default_value = 7.0; L.new(px.outputs[0], ma.inputs[2])
            sm = N.new("ShaderNodeMix"); sm.data_type = "RGBA"
            L.new(rng(ma.outputs[0], soil[0] + 3.5, soil[1] + 3.5, 1.0, 0.0, True), sm.inputs["Factor"])
            L.new(win, sm.inputs["A"]); sm.inputs["B"].default_value = soil[2]
            win = sm.outputs["Result"]
        sel = N.new("ShaderNodeMix"); sel.data_type = "RGBA"
        sv = N.new("ShaderNodeValue"); sv.label = "winter"; sv.outputs[0].default_value = 0.0
        L.new(sv.outputs[0], sel.inputs["Factor"])
        sel.inputs["A"].default_value = summer
        L.new(win, sel.inputs["B"])
        if S:                                                        # 夏も、乾いた所と緑の所のまだら(色 3 つ)
            r2 = N.new("ShaderNodeValToRGB")
            e = r2.color_ramp.elements
            e.new(0.5)
            for el, (p, c) in zip(e, ((at[0], S[0]), ((at[0] + at[1]) / 2, S[1]), (at[1], S[2]))):
                el.position, el.color = p, c
            L.new(noise(patch, 6.0), r2.inputs[0])
            L.new(r2.outputs[0], sel.inputs["A"])
        n1, n2 = noise(26.0), noise(90.0, 2.0)
        g = mul(rng(n1, 0.3, 0.7, 1 - fine, 1 + fine), rng(n2, 0.3, 0.7, 1 - fine * 0.7, 1 + fine * 0.7))
        sp = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Incoming"], sp.inputs[0])
        g = mul(g, rng(sp.outputs[2], span[1], span[0], 1.0, near, True))
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0
        L.new(sel.outputs["Result"], mx.inputs["A"]); L.new(g, mx.inputs["B"])
        L.new(mx.outputs["Result"], b.inputs["Base Color"])
        bp = N.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.5, 0.02
        L.new(n1, bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
        return m
    return build


def _paver(name, a, b_, mortar, size=(0.2, 0.1)):
    """れんがの敷石。"""
    def build():
        m = _principled(name, a, rough=0.9)
        N, L = m.node_tree.nodes, m.node_tree.links
        geo = N.new("ShaderNodeNewGeometry")
        t = N.new("ShaderNodeTexBrick")
        L.new(geo.outputs["Position"], t.inputs["Vector"])
        t.inputs["Color1"].default_value, t.inputs["Color2"].default_value, t.inputs["Mortar"].default_value = a, b_, mortar
        t.inputs["Scale"].default_value, t.inputs["Mortar Size"].default_value = 1.0, 0.005
        t.inputs["Brick Width"].default_value, t.inputs["Row Height"].default_value = size
        L.new(t.outputs["Color"], N.get("Principled BSDF").inputs["Base Color"])
        return m
    return build


_builders["bg_turf"] = _grass_ground("bg_turf", srgb(114, 142, 74), (srgb(163, 131, 72), srgb(154, 123, 69), srgb(142, 111, 58)), 0.11, at=(0.36, 0.70))
_builders["park_field"] = _season_noisy("park_field", srgb(108, 122, 68), srgb(168, 148, 112), srgb(156, 138, 104), scale=0.25, amount=0.2, spot_scale=0.08)     # 公園の広場の芝(冬は枯れて薄茶)
_builders["park_floor"] = _season_noisy("park_floor", srgb(96, 104, 62), srgb(128, 112, 88), srgb(112, 98, 78), scale=0.4, amount=0.3, spot_scale=0.15)        # 林の下
_builders["lawn"] = _season_noisy("lawn", srgb(92, 108, 58), srgb(112, 104, 62), srgb(98, 104, 56), scale=0.3, amount=0.25, spot_scale=0.15)
_builders["bg_lawn"] = _grass_ground("bg_lawn", srgb(88, 106, 56), (srgb(70, 74, 24), srgb(80, 76, 32), srgb(92, 76, 42)), 0.9, at=(0.40, 0.66), near=0.78, span=(0.35, 0.10), fine=0.55, spec=0.12, soil=(-135.6, -133.2, srgb(72, 57, 42)))
_builders["bg_lawn_dry"] = _grass_ground("bg_lawn_dry", srgb(78, 108, 54), (srgb(96, 85, 55), srgb(88, 77, 53), srgb(77, 72, 47)), 0.2, near=0.8)
_builders["bg_brick"] = _paver("bg_brick", srgb(118, 84, 78), srgb(108, 78, 74), srgb(84, 66, 62))
_builders["bg_slab"] = _noisy("bg_slab", srgb(76, 75, 65), 0.95, scale=1.6, amount=0.25, bump=0.4)
_builders["bg_step"] = _noisy("bg_step", srgb(96, 96, 94), 0.95, scale=1.0, amount=0.2)
define("bg_green", color=srgb(48, 108, 110), rough=0.45)                      # 網の柵の緑の塗装


def _net():
    """ひし形の金網: 線の所だけ不透明(目 5 cm、線 5 mm。被覆の太さ込み)。"""
    m = _principled("bg_net", srgb(22, 48, 44), rough=0.55)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N.get("Principled BSDF")
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Position"], sep.inputs[0])

    def mt(op, a, c=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]
    hv = mt("ADD", mt("MULTIPLY", sep.outputs[1], 1.0), sep.outputs[0])
    w = []
    for sg in (1.0, -1.0):
        t = mt("ADD", mt("MULTIPLY", hv, 1.0 / 0.055), mt("MULTIPLY", sep.outputs[2], sg * 0.62 / 0.055))
        w.append(mt("LESS_THAN", mt("FRACT", t), 0.24))
    L.new(mt("MAXIMUM", w[0], w[1]), b.inputs["Alpha"])
    return m


_builders["bg_net"] = _net
define("bg_turquoise", color=srgb(96, 158, 160), rough=0.45)
define("bg_bench", color=srgb(66, 122, 172), rough=0.5)
define("bg_pad", color=srgb(20, 84, 62), rough=0.6)
define("bg_white", color=srgb(226, 226, 222), rough=0.5)
define("bg_hedge_core", color=srgb(48, 54, 44), rough=0.95)
_builders["bg_fallen"] = _leaf("bg_fallen", [(0.0, srgb(58, 38, 30)), (0.35, srgb(92, 58, 42)), (0.65, srgb(118, 80, 56)), (0.9, srgb(142, 106, 78)), (1.0, srgb(168, 136, 104))])
_builders["ramp_deck"] = _noisy("ramp_deck", srgb(196, 195, 190), 0.9, scale=0.6, amount=0.10)

# ------------------------------------------------------------------ メインスタンドの裏(写真 Facade_01 の画素から)
_builders["soffit_back"] = lambda: emissive("soffit_back", srgb(128, 134, 122), 0.09, 0.04)
define("lintel_white", color=srgb(214, 216, 216), rough=0.5)
define("room_wall", color=srgb(60, 63, 64), rough=0.9)
_builders["room_ceiling"] = lambda: emissive("room_ceiling", srgb(200, 196, 184), 0.004, 0.05, base=srgb(56, 57, 53))      # 部屋の天井。明るさは写真の画素(44 前後)から、足りない照り返しを足す
define("stair_under", color=srgb(46, 48, 50), rough=0.8)
_builders["blind_back"] = lambda: emissive("blind_back", srgb(168, 184, 186), 0.28, 0.5, base=srgb(170, 180, 180))
define("rail_white", color=srgb(228, 230, 230), rough=0.35, metal=0.2)
define("glass_end", color=srgb(116, 128, 136), rough=0.4, metal=0.1, spec=0.8)      # 縦の格子の奥のガラス
define("ticket_glass", color=srgb(92, 94, 90), rough=0.08, metal=0.1, spec=0.9)

# ------------------------------------------------------------------ 周りのグラウンドと、さくらオーバルフォートの建物(grounds.py・ovalfort.py)
def _sport_turf(name, a, b_, winter, ang=0.0, period=0.0, wear=None, amount=0.14):
    """縞のある芝。a・b_ は縞の 2 色、ang は縞の並ぶ向き(度)、period は 2 本で 1 組の幅(m、0 なら縞なし)。
    wear: [(x, y, 半径 x, 半径 y, 色, 濃さ)] すり切れた所。winter は冬の色。"""
    def build():
        m = _principled(name, a, rough=0.95)
        N, L = m.node_tree.nodes, m.node_tree.links
        geo = N.new("ShaderNodeNewGeometry")
        sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])

        def mt(op, x, y=None):
            n = N.new("ShaderNodeMath"); n.operation = op
            for i, v in enumerate((x, y)):
                if v is None:
                    continue
                if isinstance(v, (int, float)):
                    n.inputs[i].default_value = v
                else:
                    L.new(v, n.inputs[i])
            return n.outputs[0]

        def noise(scale, detail=4.0):
            n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
            L.new(geo.outputs["Position"], n.inputs["Vector"])
            return n.outputs["Fac"]

        def rng(v, p, q, r, s):
            n = N.new("ShaderNodeMapRange"); n.interpolation_type = "SMOOTHSTEP"
            for k, x in zip(("From Min", "From Max", "To Min", "To Max"), (p, q, r, s)):
                n.inputs[k].default_value = x
            L.new(v, n.inputs["Value"])
            return n.outputs["Result"]

        def mix(f, x, y, mode="MIX"):
            n = N.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = mode
            for k, v in (("Factor", f), ("A", x), ("B", y)):
                if hasattr(v, "links"):
                    L.new(v, n.inputs[k])
                else:
                    n.inputs[k].default_value = v
            return n.outputs["Result"]
        col = a
        if period:
            d = mt("ADD", mt("MULTIPLY", sep.outputs[0], math.cos(math.radians(ang))), mt("MULTIPLY", sep.outputs[1], math.sin(math.radians(ang))))
            col = mix(rng(mt("SINE", mt("MULTIPLY", d, 2 * math.pi / period)), -0.25, 0.25, 0.0, 1.0), a, b_)
        for (cx, cy, rx, ry, cw, k) in (wear or []):
            dx, dy = mt("DIVIDE", mt("SUBTRACT", sep.outputs[0], cx), rx), mt("DIVIDE", mt("SUBTRACT", sep.outputs[1], cy), ry)
            rr = mt("ADD", mt("SQRT", mt("ADD", mt("MULTIPLY", dx, dx), mt("MULTIPLY", dy, dy))), mt("MULTIPLY", mt("SUBTRACT", noise(0.12, 6.0), 0.5), 1.3))
            col = mix(rng(rr, 0.35, 1.05, k, 0.0), col, cw)
        sv = N.new("ShaderNodeValue"); sv.label = "winter"; sv.outputs[0].default_value = 0.0
        col = mix(sv.outputs[0], col, winter)
        for sc, am in ((0.09, amount), (1.7, amount * 0.7), (22.0, amount * 0.9)):
            col = mix(1.0, col, rng(noise(sc), 0.3, 0.7, 1 - am, 1 + am), "MULTIPLY")
        L.new(col, N.get("Principled BSDF").inputs["Base Color"])
        return m
    return build


def _bars(name, color, pitch, w, rough=0.5):
    """縦格子の面: 線の所だけ不透明。面の向き(法線)から横の位置を出すので、どの向きの柵にも使える。"""
    def build():
        m = _principled(name, color, rough=rough)
        N, L = m.node_tree.nodes, m.node_tree.links
        geo = N.new("ShaderNodeNewGeometry")
        c = N.new("ShaderNodeVectorMath"); c.operation = "CROSS_PRODUCT"
        L.new(geo.outputs["True Normal"], c.inputs[0]); c.inputs[1].default_value = (0.0, 0.0, 1.0)
        d = N.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"
        L.new(c.outputs[0], d.inputs[0]); L.new(geo.outputs["Position"], d.inputs[1])
        t = N.new("ShaderNodeMath"); t.operation = "MULTIPLY"; L.new(d.outputs["Value"], t.inputs[0]); t.inputs[1].default_value = 1.0 / pitch
        n = N.new("ShaderNodeMath"); n.operation = "FRACT"; L.new(t.outputs[0], n.inputs[0])
        k = N.new("ShaderNodeMath"); k.operation = "LESS_THAN"; L.new(n.outputs[0], k.inputs[0]); k.inputs[1].default_value = w
        L.new(k.outputs[0], N.get("Principled BSDF").inputs["Alpha"])
        return m
    return build


def _veil(name, color, alpha):
    """遠くから見る細い網: うすい一様な幕。"""
    def build():
        m = _principled(name, color, rough=0.8)
        m.node_tree.nodes.get("Principled BSDF").inputs["Alpha"].default_value = alpha
        return m
    return build


def _ribbed(name, color, pitch, depth=0.35, rough=0.5, metal=0.2):
    """縦の波板: 横の位置で明るさを波打たせる。"""
    def build():
        m = _principled(name, color, rough=rough, metal=metal)
        N, L = m.node_tree.nodes, m.node_tree.links
        geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ")
        L.new(geo.outputs["Position"], sep.inputs[0])
        a = N.new("ShaderNodeMath"); a.operation = "ADD"; L.new(sep.outputs[0], a.inputs[0]); L.new(sep.outputs[1], a.inputs[1])
        s = N.new("ShaderNodeMath"); s.operation = "MULTIPLY"; L.new(a.outputs[0], s.inputs[0]); s.inputs[1].default_value = 2 * math.pi / pitch
        w = N.new("ShaderNodeMath"); w.operation = "SINE"; L.new(s.outputs[0], w.inputs[0])
        r = N.new("ShaderNodeMapRange")
        for k, x in zip(("From Min", "From Max", "To Min", "To Max"), (-1.0, 1.0, 1 - depth, 1 + depth * 0.3)):
            r.inputs[k].default_value = x
        L.new(w.outputs[0], r.inputs["Value"])
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
        mx.inputs["A"].default_value = color; L.new(r.outputs["Result"], mx.inputs["B"])
        L.new(mx.outputs["Result"], N.get("Principled BSDF").inputs["Base Color"])
        return m
    return build


_WORN = srgb(128, 120, 84)
_builders["gd_turf_d"] = _sport_turf("gd_turf_d", srgb(88, 122, 56), srgb(80, 113, 52), srgb(168, 146, 100), ang=0.0, period=5.0,
                                     wear=[(144.0, 180.0, 24.0, 42.0, _WORN, 0.45), (144.0, 229.0, 6.0, 5.0, _WORN, 0.4), (144.0, 130.0, 6.0, 5.0, _WORN, 0.4)])
_builders["gd_turf_c"] = _sport_turf("gd_turf_c", srgb(88, 101, 49), srgb(75, 89, 42), srgb(206, 186, 150), ang=241.9, period=4.4, amount=0.10)
_builders["gd_turf_w"] = _sport_turf("gd_turf_w", srgb(92, 118, 60), srgb(86, 112, 56), srgb(190, 168, 126), amount=0.16)
_builders["gd_sb_grass"] = _sport_turf("gd_sb_grass", srgb(92, 118, 60), srgb(84, 111, 55), srgb(200, 182, 146), ang=45.0, period=8.0, amount=0.10)
_builders["gd_clay"] = _noisy("gd_clay", srgb(146, 134, 112), 0.95, scale=0.35, amount=0.12)
_builders["gd_track"] = _noisy("gd_track", srgb(118, 100, 82), 0.95, scale=0.6, amount=0.2)
_builders["gd_green_floor"] = _noisy("gd_green_floor", srgb(84, 128, 104), 0.9, scale=0.8, amount=0.12)
_builders["gd_path_red"] = _noisy("gd_path_red", srgb(172, 92, 72), 0.9, scale=0.7, amount=0.14)
_builders["gd_deck"] = _noisy("gd_deck", srgb(70, 72, 74), 0.9, scale=1.2, amount=0.15)
_builders["gd_step"] = _concrete("gd_step", srgb(176, 174, 168), rough=0.9, patch=0.12, streak=0.18)
_builders["bg_stand"] = _concrete("bg_stand", srgb(150, 147, 134), rough=0.92, patch=0.30, streak=0.55)      # 写真 B06: 黒い雨だれの多い古いコンクリート
_builders["gd_picket"] = _bars("gd_picket", srgb(58, 128, 100), 0.13, 0.26)
_builders["gd_rail"] = _bars("gd_rail", srgb(190, 192, 194), 0.13, 0.22)
_builders["gd_net"] = _veil("gd_net", srgb(40, 56, 50), 0.13)
_builders["bg_backnet"] = _bars("bg_backnet", srgb(64, 52, 46), 0.06, 0.42)
_builders["club_blue_mesh"] = _bars("club_blue_mesh", srgb(36, 92, 186), 0.09, 0.62)
define("gd_green_post", color=srgb(62, 126, 102), rough=0.5)
define("gd_net_pole", color=srgb(120, 126, 130), rough=0.45, metal=0.4)
define("gd_pad_navy", color=srgb(28, 42, 104), rough=0.55)
define("gd_white_wall", color=srgb(214, 213, 208), rough=0.7)
define("gd_cream", color=srgb(196, 190, 170), rough=0.7)
define("gd_window", color=srgb(38, 44, 50), rough=0.1, spec=0.8)
_builders["gd_roof_grey"] = _noisy("gd_roof_grey", srgb(150, 164, 176), 0.6, scale=0.2, amount=0.06)
define("gd_roof_red", color=srgb(112, 74, 66), rough=0.6)
define("gd_roof_brown", color=srgb(122, 112, 96), rough=0.7)
define("gd_dug_blue", color=srgb(52, 108, 190), rough=0.35)
define("gd_bench_wood", color=srgb(120, 104, 90), rough=0.8)
define("gd_box_brown", color=srgb(92, 80, 70), rough=0.6)
define("gd_board", color=srgb(34, 58, 52), rough=0.6)
define("gd_board_line", color=srgb(120, 140, 134), rough=0.6)
define("bg_clock_blue", color=srgb(48, 112, 190), rough=0.45)
define("bg_bench_teal", color=srgb(78, 140, 134), rough=0.5)
define("bg_panel_cream", color=srgb(196, 186, 156), rough=0.7)
define("bg_board_green", color=srgb(24, 66, 58), rough=0.5)
define("bg_num_green", color=srgb(38, 128, 66), rough=0.5)
_builders["bg_shingle"] = _noisy("bg_shingle", srgb(104, 116, 126), 0.85, scale=2.5, amount=0.22)
_builders["oval_band"] = _ribbed("oval_band", srgb(158, 160, 158), 0.26)
define("oval_wall", color=srgb(150, 144, 148), rough=0.75)
define("oval_wall_light", color=srgb(206, 202, 194), rough=0.75)
define("oval_soffit", color=srgb(96, 96, 98), rough=0.8)
define("oval_column", color=srgb(92, 93, 96), rough=0.7)
define("oval_fin", color=srgb(206, 200, 200), rough=0.7)
define("oval_glass", color=srgb(40, 46, 52), rough=0.08, spec=0.9)
define("oval_curtain", color=srgb(196, 194, 188), rough=0.5)
_builders["oval_roof_white"] = _noisy("oval_roof_white", srgb(222, 222, 220), 0.7, scale=0.3, amount=0.05)
_builders["oval_roof_green"] = _noisy("oval_roof_green", srgb(198, 206, 180), 0.8, scale=0.3, amount=0.06)
define("oval_solar", color=srgb(34, 40, 58), rough=0.2, spec=0.8)
_builders["club_metal"] = _ribbed("club_metal", srgb(196, 198, 198), 0.45, depth=0.07, rough=0.45)
define("club_frame", color=srgb(30, 31, 34), rough=0.5)
define("club_blue", color=srgb(32, 86, 178), rough=0.45)
define("screen_back", color=srgb(92, 94, 106), rough=0.5)                # 南の映像装置の裏の板(写真 C)
define("shutter_grey", color=srgb(204, 206, 204), rough=0.5)
_builders["gd_bank"] = _grass_ground("gd_bank", srgb(120, 112, 72), (srgb(120, 108, 74), srgb(108, 94, 66), srgb(96, 84, 58)), 0.45, near=0.85, fine=0.4, S=(srgb(92, 98, 50), srgb(126, 114, 74), srgb(148, 126, 90)), spec=0.12)      # C グラウンドの南西の土手(写真: 枯れ草と緑のまだら)
_builders["gd_rock"] = _noisy("gd_rock", srgb(120, 114, 106), 0.9, scale=3.0, amount=0.35, bump=0.5)
define("gd_rod", color=srgb(196, 178, 150), rough=0.6)
_builders["bg_line"] = _season_noisy("bg_line", srgb(206, 210, 196), srgb(186, 166, 124), srgb(170, 146, 100), scale=0.8, amount=0.12, spot_scale=0.6)      # 消えかけた線(写真 B06)
_builders["gd_conc"] = _noisy("gd_conc", srgb(176, 172, 160), 0.9, scale=0.5, amount=0.07)               # D グラウンドのまわりの明るいコンクリート(空中写真)
_builders["gd_path_grey"] = _noisy("gd_path_grey", srgb(162, 156, 146), 0.92, scale=0.6, amount=0.10)
_builders["bg_roof_green"] = _noisy("bg_roof_green", srgb(138, 158, 140), 0.7, scale=0.8, amount=0.12)      # B の観客席の屋根(空中写真で薄い緑)
_builders["park_hut"] = _noisy("park_hut", srgb(188, 180, 162), 0.85, scale=0.8, amount=0.08)               # 公園の便所・倉庫など
