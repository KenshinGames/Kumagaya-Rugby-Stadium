"""refs/plateau/area.json(dump.py の出力)を、1 棟ずつの小さなメッシュの一覧 config/plateau_buildings.json にする。

- 1 棟の頂点を 1 cm でまとめ、足もと(いちばん低い点)を 0 にする(模型の地面は平ら)。
- 熊谷ラグビー場のスタンド(メインスタンドの箱、記者席)は自分で作っているので除く。半径 R m の外も除く。
"""
import json, math, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
R = 700.0
SKIP_GML = set()


def inside_chichibu(cx, cy):
    # 熊谷ラグビー場のスタンド(メインの箱 X −64.8〜63.6・Y −44〜−76.5、記者席 Y 63.9〜84)。裏の小さな棟(Y −88〜−76)は残す
    return -97.0 < cx < 100.0 and -80.0 < cy < 87.0


def main():
    D = json.load(open(os.path.join(ROOT, "refs", "plateau", "area.json")))
    out = []
    seen = set()
    for r in D:
        V = r["verts"]
        by = {}
        for k, f in r["faces"]:
            by.setdefault(k, []).append(f)
        A = r["attr"]
        for k, F in by.items():
            gid = (A.get("gml_id") or [None] * (k + 1))[k]
            if gid in SKIP_GML or (gid and gid in seen):
                continue
            idx = {}
            verts = []
            faces = []
            for f in F:
                ff = []
                for i in f:
                    x, y, z = V[i]
                    key = (round(x, 2), round(y, 2), round(z, 2))
                    if key not in idx:
                        idx[key] = len(verts)
                        verts.append(key)
                    ff.append(idx[key])
                if len(set(ff)) >= 3:
                    faces.append(ff)
            if not faces:
                continue
            cx = sum(v[0] for v in verts) / len(verts)
            cy = sum(v[1] for v in verts) / len(verts)
            if math.hypot(cx, cy) > R or inside_chichibu(cx, cy):
                continue
            z0 = min(v[2] for v in verts)
            g = lambda n: (A.get(n) or [None] * (k + 1))[k]
            out.append({"id": gid, "usage": g("bldg:usage"), "h": g("bldg:measuredHeight"), "st": g("bldg:storeysAboveGround"),
                        "v": [round(c, 2) for v in verts for c in (v[0], v[1], v[2] - z0)], "f": faces})
            if gid:
                seen.add(gid)
    json.dump({"_comment": "PLATEAU 2025 東京都(港区・新宿区・渋谷区)建築物 LOD2 の、秩父宮から半径 %d m の建物。座標は模型(m)、高さは各棟の足もとから。tools/plateau/buildings.py で作った。" % R,
               "buildings": out}, open(os.path.join(ROOT, "config", "plateau_buildings.json"), "w"), separators=(",", ":"))
    print(len(out), "棟")


main()
