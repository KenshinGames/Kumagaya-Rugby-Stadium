"""写真のカメラ全部から見える所で、同じ場所に重なっている 2 つの面(描くと黒くなったり、ちらついたりする)を探す。

  blender -b build/kumagaya.blend -P tools/coplanar.py -- [--grid 160] [--cams K03,F1]
席・木などの並べた物を除いた全部のメッシュを 1 つの木(BVH)にして、見えている点から 0.5 mm 以内に、平行な別の面が 2 枚以上あれば数える。
結果は多い順: 回数、物と素材、もう一方、場所の例、写真の画素。
"""
import collections
import json
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from px3d import Cam  # noqa: E402

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda k, d: a[a.index(k) + 1] if k in a else d
G = int(opt("--grid", 160))
allk = list(json.load(open(os.path.join(ROOT, "tools", "cams", "bundle.json"), encoding="utf-8"))["solved"]["cams"])
keys = opt("--cams", "").split(",") if opt("--cams", "") else allk
V, F, own = [], [], []
for o in bpy.context.scene.objects:
    if o.type != "MESH" or o.instance_type != "NONE" or (o.parent and o.parent.instance_type != "NONE") or o.hide_render or len(o.data.polygons) > 400000:
        continue
    if o.name.startswith(("winter_", "summer_", "kseat", "seat", "tree", "tuft", "leaf", "jingu", "grass", "sign_", "gate_")):
        continue
    me, mw = o.data, o.matrix_world
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3) @ np.array(mw.to_3x3(), np.float32).T + np.array(mw.translation, np.float32)
    b = len(V); V.extend(map(tuple, co.tolist()))
    for p in me.polygons:
        F.append([b + i for i in p.vertices]); own.append((o.name, me.materials[p.material_index].name if me.materials and me.materials[p.material_index] else "-"))
print("面", len(F))
T = BVHTree.FromPolygons(V, F)


def inside(f, p):
    """点 p が面 f の縁から 1 cm より内にあるか(隣どうしの面の境目を数えないため)。"""
    q = [Vector(V[i]) for i in F[f]]
    for s, e in zip(q, q[1:] + q[:1]):
        L = e - s
        t = max(0.0, min(1.0, (p - s).dot(L) / max(L.length_squared, 1e-12)))
        if (p - s - L * t).length < 0.01:
            return False
    return True


found = collections.defaultdict(list)
for k in keys:
    c = Cam(k)
    for i in range(G):
        for j in range(int(G * c.H / c.W)):
            x, y = (i + 0.5) * c.W / G, (j + 0.5) * c.W / G
            d = Vector(c.ray(x, y)).normalized()
            p, n, fi, dist = T.ray_cast(Vector(c.loc), d)
            if p is None or dist > 400:
                continue
            near = {f for (_, m, f, _) in T.find_nearest_range(p, 0.0005) if abs(m.dot(n)) > 0.999 and inside(f, p)}
            if len(near) > 1:
                A = sorted({own[f] for f in near})
                found[tuple(A if len(A) > 1 else A * 2)].append((k, int(x), int(y), tuple(round(v, 2) for v in p)))
for q, L in sorted(found.items(), key=lambda t: -len(t[1])):
    print("重なり %4d  %s  例 %s" % (len(L), " / ".join("%s [%s]" % t for t in q), "  ".join("%s %d,%d (%.1f %.1f %.1f)" % (t[0], t[1], t[2], *t[3]) for t in (L[0], L[len(L) // 2]))))
print("重なり 合計", sum(len(v) for v in found.values()))
