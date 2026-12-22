"""refs/plateau/city/ の b3dm(Draco 圧縮)を Blender で読み、建物ごとに形をまとめて書き出す(city.py から分けて呼ぶ)。

  blender -b --factory-startup --python tools/plateau/city_dump.py -- bldg 番目 分ける数
出力: refs/plateau/city/種類_番目.json
"""
import glob
import json
import os
import struct
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from city import OUT, model  # noqa: E402

tag, part, of = sys.argv[-3], int(sys.argv[-2]), int(sys.argv[-1])
R = 2600.0
res = []
TMP = os.path.join(OUT, "_tmp_%s_%d.glb" % (tag, part))
for path in sorted(glob.glob(os.path.join(OUT, tag + "_*.b3dm")))[part::of]:
    b = open(path, "rb").read()
    _, _, L, fj, fb, bj, bb = struct.unpack("<4sIIIIII", b[:28])
    o = 28 + fj + fb
    bt = json.loads(b[o:o + bj] or b"{}")
    g = b[o + bj + bb:]
    n = struct.unpack("<I", g[12:16])[0]
    js = json.loads(g[20:20 + n])
    rtc = np.array(js.get("extensions", {}).get("CESIUM_RTC", {}).get("center", [0, 0, 0]), float)
    for k in ("extensionsRequired", "extensionsUsed"):
        js[k] = [x for x in js.get(k, []) if x == "KHR_draco_mesh_compression"]
    for k in ("images", "textures", "samplers", "materials"):          # 絵は要らない
        js.pop(k, None)
    for m in js["meshes"]:
        for p in m["primitives"]:
            p.pop("material", None)
    q = json.dumps(js).encode(); q += b" " * (-len(q) % 4)
    rest = g[20 + n:]
    open(TMP, "wb").write(b"glTF" + struct.pack("<II", 2, 20 + len(q) + len(rest)) + struct.pack("<I", len(q)) + b"JSON" + q + rest)
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    bpy.ops.import_scene.gltf(filepath=TMP)
    for ob in bpy.data.objects:
        if ob.type != "MESH":
            continue
        me = ob.data
        nm = next((x.name for x in me.attributes if x.name.lower().strip("_") in ("batchid", "feature_id_0")), None)
        V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V)
        W = np.array(ob.matrix_world)
        V = V.reshape(-1, 3).astype(float) @ W[:3, :3].T + W[:3, 3] + rtc
        X = model(V)
        kid = np.zeros(len(V)); 
        if nm:
            kid = np.empty(len(V), np.float32); me.attributes[nm].data.foreach_get("value", kid)
        kid = kid.astype(int)
        F = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", F); F = F.reshape(-1, 3)
        fk = kid[F[:, 0]]
        for k in np.unique(fk):
            f = F[fk == k]
            P = X[np.unique(f)]
            c = (P.min(0) + P.max(0)) / 2
            if np.hypot(c[0], c[1]) > R:
                continue
            at = lambda a: (bt.get(a) or [None] * (k + 1))[k] if isinstance(bt.get(a), list) else None
            gid = at("gml_id")
            # 屋根の面(上を向く三角形)の外周 = 外形
            T = X[f]
            nz = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
            nz = nz[:, 2] / (np.linalg.norm(nz, axis=1) + 1e-9)
            top = f[(np.abs(nz) > 0.7) & (T[:, :, 2].mean(1) > P[:, 2].min() + 0.6 * np.ptp(P[:, 2]))]
            key = {}
            def vid(i):
                return key.setdefault((round(X[i, 0], 2), round(X[i, 1], 2)), len(key))
            E = {}
            for a, bb_, cc in top:
                for u, v in ((a, bb_), (bb_, cc), (cc, a)):
                    u, v = vid(u), vid(v)
                    if (v, u) in E:
                        del E[(v, u)]
                    else:
                        E[(u, v)] = 1
            nx = {}
            for u, v in E:
                nx.setdefault(u, []).append(v)
            pts = {i: p for p, i in key.items()}
            best = []
            while nx:
                s = next(iter(nx)); loop = [s]; u = s
                while u in nx:
                    v = nx[u].pop()
                    if not nx[u]:
                        del nx[u]
                    if v == s:
                        break
                    loop.append(v); u = v
                    if len(loop) > 400:
                        break
                if len(loop) > len(best):
                    best = loop
            if len(best) < 3:
                continue
            res.append([gid, at("bldg:usage"), round(float(np.ptp(P[:, 2])), 1), round(float(P[:, 2].min()), 1), [c for i in best for c in (round(pts[i][0], 1), round(pts[i][1], 1))]])
if os.path.exists(TMP):
    os.remove(TMP)                                                    # 自分で作った一時ファイル
json.dump(res, open(os.path.join(OUT, "%s_%d.json" % (tag, part)), "w"), ensure_ascii=False)
print("PART", tag, part, len(res))
