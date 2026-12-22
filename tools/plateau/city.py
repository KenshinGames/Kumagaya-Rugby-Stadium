"""PLATEAU(熊谷市、2025 年度)の建物 LOD1(市全体、箱の形)の区画を取り出し、スタジアムのまわりの町並みの一覧にする。単独木のデータは駅の近くだけで、公園にはなかった。

  $P tools/plateau/city.py fetch
  for i in 0 1 2 3; blender -b --factory-startup --python tools/plateau/city_dump.py -- bldg $i 4 &
  $P tools/plateau/city.py merge    → config/city.json(建物 = 外形と高さ。LOD2 のある建物とスタジアムは除く)
生データは refs/plateau/city/(git に入れない)。
出典: 国土交通省 PLATEAU 3D都市モデル(熊谷市、2025 年度)。CC BY 4.0 互換。
"""
import json
import math
import os
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "refs", "plateau", "city")
A = "https://assets.cms.plateau.reearth.io/assets/"
SETS = {
    "bldg": (A + "10/bb795f-408c-488b-93e9-ebfc61b1e3c8/11202_kumagaya-shi_pref_2025_citygml_1_op_bldg_3dtiles_lod1/", 2600.0),
}
SITE = json.load(open(os.path.join(ROOT, "config", "dimensions.json"), encoding="utf-8"))["site"]
LAT0, LON0, AZ = SITE["latitude"], SITE["longitude"], math.radians(SITE["x_axis_azimuth_deg"])


def get(url):
    return subprocess.run(["curl", "-sfL", "--max-time", "120", url], capture_output=True, check=True).stdout


def hits(bv, R):
    if "region" not in bv:
        return True
    w, s, e, n = [math.degrees(v) for v in bv["region"][:4]]
    dl, dn = R / 110574.0, R / (111320 * math.cos(math.radians(LAT0)))
    return not (LON0 + dn < w or LON0 - dn > e or LAT0 + dl < s or LAT0 - dl > n)


def leaves(base, R):
    ts = json.loads(get(base + "tileset.json"))
    out = []

    def walk(n):
        if not hits(n["boundingVolume"], R):
            return
        kids = n.get("children", [])
        if kids:
            for k in kids:
                walk(k)
        elif "content" in n:
            out.append(n["content"].get("uri") or n["content"].get("url"))
    walk(ts["root"])
    return out


def model(V):
    """地心座標 → 模型の X, Y, 楕円体高"""
    a, f = 6378137.0, 1 / 298.257222101
    e2 = f * (2 - f)
    lon = np.arctan2(V[:, 1], V[:, 0]); p = np.hypot(V[:, 0], V[:, 1])
    lat = np.arctan2(V[:, 2], p * (1 - e2))
    for _ in range(4):
        N = a / np.sqrt(1 - e2 * np.sin(lat) ** 2)
        h = p / np.cos(lat) - N
        lat = np.arctan2(V[:, 2], p * (1 - e2 * N / (N + h)))
    e = (np.degrees(lon) - LON0) * math.cos(math.radians(LAT0)) * 111320.0
    n = (np.degrees(lat) - LAT0) * 110574.0
    return np.stack([e * math.sin(AZ) + n * math.cos(AZ), -e * math.cos(AZ) + n * math.sin(AZ), h], 1)


def load(tag):
    base, R = SETS[tag]
    os.makedirs(OUT, exist_ok=True)
    L = leaves(base, R)
    print(tag, len(L), "区画")

    def one(u):
        p = os.path.join(OUT, tag + "_" + os.path.basename(u))
        if not os.path.exists(p):
            open(p, "wb").write(get(base + u))
        return p
    with ThreadPoolExecutor(6) as ex:
        return list(ex.map(one, L)), R


def merge(tag):
    seen, out = set(), []
    for i in range(16):
        p = os.path.join(OUT, "%s_%d.json" % (tag, i))
        if os.path.exists(p):
            for r in json.load(open(p)):
                if r[0] in seen:
                    continue
                seen.add(r[0]); out.append(r)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        for tag in SETS:
            ps, R = load(tag)
            print(tag, len(ps), "個", sum(os.path.getsize(p) for p in ps) / 1e6, "MB")
    else:
        src = "国土交通省 PLATEAU 3D都市モデル 熊谷市 2025 年度(CC BY 4.0 互換)。座標は模型(m)。tools/plateau/city.py"
        near = {b["id"] for b in json.load(open(os.path.join(ROOT, "config", "plateau_buildings.json"), encoding="utf-8"))["buildings"]}
        B = []
        for gid, use, h, z, poly in merge("bldg"):
            cx, cy = sum(poly[0::2]) / (len(poly) / 2), sum(poly[1::2]) / (len(poly) / 2)
            if gid in near or (-100 < cx < 100 and -100 < cy < 90) or h < 2.0:
                continue
            B.append([poly, h, use])
        json.dump(dict(source=src, buildings=B), open(os.path.join(ROOT, "config", "city.json"), "w"), ensure_ascii=False, separators=(",", ":"))
        print("建物", len(B))
