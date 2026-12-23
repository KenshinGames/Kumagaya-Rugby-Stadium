"""遠くの景色(10 回目): 熊谷の町の建物、林、地面の色、山並み。どれも実物のデータから。

- 建物: PLATEAU LOD1(熊谷市、2025 年度)の外形と高さ、半径 2.6 km の約 18,000 棟(tools/plateau/city.py)。屋根の色は空中写真の画素から
  (tools/around.py)。家の屋根の形(寄せ棟)と壁の色は推定
- 林: 空中写真の色とざらつきから拾った場所。高さは推定(9〜19 m。写真 K07 で縁の上に見える高さから)
- 地面: 空中写真の色(建物と林は消して埋めた)
- 山: 標高データから計算した稜線(tools/skyline.py)。距離の帯ごとに 1 枚の立て板で、本当の距離に置く
"""
import json
import math
import os
import random

import bpy

from . import config, materials as M, terrain
from .util import MB, coll

HALF = 2900.0


def _load(name):
    p = os.path.join(config.ROOT, "config", name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def ground_mat():
    """遠くの地面: 空中写真の色(±2.9 km)。その外は平均の色。スタジアムのすぐまわりは舗装の灰色。"""
    if "ground_photo" in M._cache:
        return M._cache["ground_photo"]
    p = os.path.join(config.ROOT, "config", "ground_far.jpg")
    if not os.path.exists(p):
        return M.get("ground_far")
    m = M._principled("ground_photo", M.srgb(150, 144, 122), rough=0.95, spec=0.1)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N.get("Principled BSDF")
    geo = N.new("ShaderNodeNewGeometry")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])

    def lin(o, a, c):
        n = N.new("ShaderNodeMath"); n.operation = "MULTIPLY_ADD"
        n.inputs[1].default_value = a; n.inputs[2].default_value = c
        L.new(o, n.inputs[0])
        return n.outputs[0]
    cv = N.new("ShaderNodeCombineXYZ")                                   # 絵の右 = −Y、上 = +X
    L.new(lin(sep.outputs["Y"], -0.5 / HALF, 0.5), cv.inputs[0]); L.new(lin(sep.outputs["X"], 0.5 / HALF, 0.5), cv.inputs[1])
    im = N.new("ShaderNodeTexImage")
    im.image = bpy.data.images.load(p, check_existing=True)
    im.image.pack()
    im.extension = "CLIP"
    L.new(cv.outputs[0], im.inputs["Vector"])
    out = N.new("ShaderNodeMix"); out.data_type = "RGBA"
    out.inputs["A"].default_value = M.srgb(150, 144, 122)
    L.new(im.outputs["Alpha"], out.inputs["Factor"]); L.new(im.outputs["Color"], out.inputs["B"])
    dk = N.new("ShaderNodeMix"); dk.data_type = "RGBA"; dk.blend_type = "MULTIPLY"
    dk.inputs["Factor"].default_value = 1.0
    dk.inputs["B"].default_value = (0.78, 0.78, 0.78, 1)                 # 空中写真の色は日なたの明るさなので、材料の色としては少し下げる
    L.new(out.outputs["Result"], dk.inputs["A"])
    L.new(dk.outputs["Result"], b.inputs["Base Color"])
    M._cache["ground_photo"] = m
    return m


def _roof_mats(cols):
    out = []
    for i, c in enumerate(cols):
        n = "city_roof_%d" % i
        if n not in M._cache:
            M._cache[n] = M._principled(n, M.srgb(*[v * 0.92 for v in c]), rough=0.8, spec=0.3)
        out.append(M._cache[n])
    return out


def _hip(mb, P, z0, z1, ridge, wall, roof):
    """寄せ棟の家: 壁を軒まで立て、長い向きの棟へ屋根をかける。"""
    n = len(P)
    cx, cy = sum(p[0] for p in P) / n, sum(p[1] for p in P) / n
    L, k = max((math.dist(P[i], P[(i + 1) % n]), i) for i in range(n))
    ax, ay = (P[(k + 1) % n][0] - P[k][0]) / L, (P[(k + 1) % n][1] - P[k][1]) / L
    u = [(p[0] - cx) * ax + (p[1] - cy) * ay for p in P]
    v = [-(p[0] - cx) * ay + (p[1] - cy) * ax for p in P]
    a = max(0.0, (max(u) - min(u)) / 2 - (max(v) - min(v)) / 2)
    R = [(cx - ax * a, cy - ay * a, ridge), (cx + ax * a, cy + ay * a, ridge)]
    for i in range(n):
        p, q = P[i], P[(i + 1) % n]
        mb.face(((p[0], p[1], z0), (q[0], q[1], z0), (q[0], q[1], z1), (p[0], p[1], z1)), wall)
        e, f = R[u[i] > 0], R[u[(i + 1) % n] > 0]
        A, B = (p[0], p[1], z1), (q[0], q[1], z1)
        if e is f:
            mb.face((A, B, e), roof)
        else:
            mb.face((A, B, f, e), roof)


def city(c):
    from . import grounds, park, surround
    D, A = _load("city.json"), _load("around.json")
    if not D or not A:
        return []
    roofs = _roof_mats(A["colors"])
    near, far = MB(), MB()
    boxes = []
    for i, (poly, h, use) in enumerate(D["buildings"]):
        P = list(zip(poly[0::2], poly[1::2]))
        ar = 0.5 * sum(P[k][0] * P[(k + 1) % len(P)][1] - P[(k + 1) % len(P)][0] * P[k][1] for k in range(len(P)))
        if abs(ar) < 6:
            continue
        if ar < 0:
            P = P[::-1]
        ar = abs(ar)
        cx, cy = sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P)
        if park.skip(cx, cy, ar) or grounds.gone(cx, cy):
            continue
        d = math.hypot(cx, cy)
        mb = near if d < 700 else far
        z = terrain.gz(cx, cy)
        wall = surround._wall_for(h, "%.1f_%.1f" % (cx, cy), use or "")
        roof = roofs[A["roof"][i]]
        r = surround._h01("r%.1f_%.1f" % (cx, cy))
        if ar < 260 and h < 11 and r < 0.85:
            _hip(mb, P, z, z + h * 0.70, z + h * 1.04, wall, roof)
        else:
            n = len(P)
            for k in range(n):
                p, q = P[k], P[(k + 1) % n]
                mb.face(((p[0], p[1], z), (q[0], q[1], z), (q[0], q[1], z + h), (p[0], p[1], z + h)), wall)
            mb.face([(p[0], p[1], z + h) for p in P], roof)
        if d < 700:
            xs, ys = [p[0] for p in P], [p[1] for p in P]
            boxes.append((min(xs) - 1, max(xs) + 1, min(ys) - 1, max(ys) + 1))
    near.build("city_near", c)
    far.build("city_far", c)
    print("[around] 町の建物 %d 棟" % len(D["buildings"]))
    return boxes


def far_trees():
    """[(x, y, kind)]、[高さ]: trees.build_trees に渡す。"""
    A = _load("around.json")
    if not A:
        return [], []
    rnd = random.Random(88)
    return [(x, y, "far") for x, y in A["trees"]], [rnd.uniform(9.0, 19.0) for _ in A["trees"]]


def _mountain_mat(i, day, night=(8, 12, 24)):
    n = "mountain_%d" % i
    m = bpy.data.materials.new(n)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    for q in list(N):
        N.remove(q)
    out = N.new("ShaderNodeOutputMaterial")
    em = N.new("ShaderNodeEmission")
    L.new(em.outputs[0], out.inputs[0])
    geo = N.new("ShaderNodeNewGeometry")
    at = N.new("ShaderNodeAttribute"); at.attribute_name = "snow"
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.0012; nz.inputs["Detail"].default_value = 6.0
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 2.2)
    L.new(geo.outputs["Position"], mp.inputs[0]); L.new(mp.outputs[0], nz.inputs["Vector"])
    # 山ひだの明暗(ごく弱く)
    sh = N.new("ShaderNodeMix"); sh.data_type = "RGBA"
    c = M.srgb(*day)
    sh.inputs["A"].default_value = tuple(v * 0.90 for v in c[:3]) + (1,)
    sh.inputs["B"].default_value = tuple(v * 1.10 for v in c[:3]) + (1,)
    L.new(nz.outputs["Fac"], sh.inputs["Factor"])
    # 高い所の雪
    sn = N.new("ShaderNodeMix"); sn.data_type = "RGBA"
    sn.inputs["B"].default_value = M.srgb(*[v + (214 - v) * 0.55 for v in day])
    mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"
    st = N.new("ShaderNodeMapRange"); st.inputs["From Min"].default_value = 0.42; st.inputs["From Max"].default_value = 0.62
    L.new(nz.outputs["Fac"], st.inputs["Value"])
    L.new(at.outputs["Fac"], mu.inputs[0]); L.new(st.outputs["Result"], mu.inputs[1])
    L.new(sh.outputs["Result"], sn.inputs["A"]); L.new(mu.outputs[0], sn.inputs["Factor"])
    dn = N.new("ShaderNodeMix"); dn.data_type = "RGBA"
    dn.inputs["B"].default_value = M.srgb(*night)
    L.new(sn.outputs["Result"], dn.inputs["A"])
    L.new(M.dn_value(m.node_tree, 0.0, 1.0, "mountain"), dn.inputs["Factor"])
    L.new(dn.outputs["Result"], em.inputs["Color"])
    return m


def mountains():
    """北の日光・足尾・赤城、西の榛名・浅間・秩父(写真 K04・K07・K08 の地平線)。day_ で始まる集まりではなく、夜も暗い影として残す。"""
    D = _load("skyline.json")
    if not D:
        return
    c = coll("mountains")
    ax = math.radians(config.load()["site"]["x_axis_azimuth_deg"])
    DAY = [(98, 144, 190), (110, 153, 197), (128, 168, 208), (150, 186, 217)]          # 帯ごとの色(写真 K04・K07 の画素)
    n = len(D["bands"][0]["r"])
    for i, B in enumerate(D["bands"]):
        V, F, S = [], [], []
        for k in range(n):
            a = math.radians(k * D["step"]) - ax
            r, z = B["r"][k], B["z"][k]
            x, y = r * math.cos(a), -r * math.sin(a)
            V += [(x, y, -900.0), (x, y, z * 0.72), (x, y, float(z))]
            hh = B["h"][k]
            S += [0.0, max(0.0, min(1.0, (hh * 0.72 - 1250) / 500)), max(0.0, min(1.0, (hh - 1250) / 500))]
        for k in range(n):
            j = (k + 1) % n
            if B["z"][k] < 0 and B["z"][j] < 0:
                continue
            for q in (0, 1):
                F.append((3 * k + q, 3 * j + q, 3 * j + q + 1, 3 * k + q + 1))
        me = bpy.data.meshes.new("mountains_%d" % i)
        me.from_pydata(V, [], F)
        at = me.attributes.new("snow", "FLOAT", "POINT")
        at.data.foreach_set("value", S)
        me.materials.append(_mountain_mat(i, DAY[i]))
        ob = bpy.data.objects.new(me.name, me)
        ob.visible_diffuse = False
        ob.visible_shadow = False
        c.objects.link(ob)


def build():
    c = coll("around")
    city(c)
    from . import park
    park.build()
    mountains()
