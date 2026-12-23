"""写真の画素(割合)に写っている部品と材料の名前をまとめて出す。
  blender -b build/kumagaya.blend -P tools/pick17.py -- 12:.77,.57 04:.13,.385 …
"""
import os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(R)
sys.path[:0] = [os.path.join(R, "tools"), os.path.join(R, "scripts")]
import bpy
from mathutils import Vector
from px3d import Cam
K = dict(re.findall(r'\("(\d\d)_[^"]+", "[^"]+", \w+, "(\w+)"', open("scripts/compare.py", encoding="utf-8").read()))
dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
for t in sys.argv[sys.argv.index("--") + 1:]:
    k, b = t.split(":"); x, y = map(float, b.split(","))
    c = Cam(K[k]); r = c.ray(x * c.W, y * c.H)
    r = r[1] if isinstance(r, tuple) else r
    o, d = Vector([float(v) for v in c.loc]), Vector([float(v) for v in r]).normalized()
    o = o + d * 1.2
    for _ in range(3):
        ok, p, n, i, ob, m = sc.ray_cast(dg, o, d)
        if not ok: print("PICK", t, "なし"); break
        me = ob.data; mat = me.materials[me.polygons[i].material_index].name if me.materials else "-"
        print("PICK", t, ob.name, mat, [round(v, 2) for v in p], "面", [round(v, 2) for v in n])
        if "glass" not in mat and "net" not in mat: break
        o = p + d * 0.02
