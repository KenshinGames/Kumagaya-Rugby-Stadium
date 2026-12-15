"""OpenStreetMap(refs/osm/map_core.json、api.openstreetmap.org の map 呼び出しの形)から、道路・公園・運動場・木を
模型の座標に直して config/surroundings.json に書く。建物は PLATEAU(tools/plateau/buildings.py)を使うので入れない。

  python3 tools/osm_kg.py
© OpenStreetMap contributors(ODbL)
"""
import json, math, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "config", "dimensions.json")))
LAT0, LON0 = CFG["site"]["latitude"], CFG["site"]["longitude"]
AZ = math.radians(CFG["site"]["x_axis_azimuth_deg"])
UX = (math.sin(AZ), math.cos(AZ))
UY = (-UX[1], UX[0])
ROAD_W = {"trunk": 30.0, "primary": 16.0, "primary_link": 8.0, "secondary": 12.0, "secondary_link": 7.0,
          "tertiary": 9.0, "tertiary_link": 6.0, "unclassified": 6.0, "residential": 5.0, "living_street": 5.0,
          "service": 4.5, "pedestrian": 6.0, "footway": 2.5, "path": 2.0, "cycleway": 2.0, "steps": 2.5}


def xy(lat, lon):
    e = (lon - LON0) * math.cos(math.radians(LAT0)) * 111320.0
    n = (lat - LAT0) * 110574.0
    return (round(e * UX[0] + n * UX[1], 2), round(e * UY[0] + n * UY[1], 2))


def in_zone(p):
    return -97 < p[0] < 100 and -80 < p[1] < 87      # スタジアムは自分で作る


def main():
    E = json.load(open(os.path.join(ROOT, "refs", "osm", "map_core.json")))["elements"]
    nodes = {e["id"]: e for e in E if e["type"] == "node"}
    out = {"_comment": "OpenStreetMap(refs/osm/map_core.json)から作った道路・公園・運動場・木。座標は模型の X, Y(m)。"
                       "© OpenStreetMap contributors(ODbL)。作り直し: python3 tools/osm_kg.py",
           "buildings": [], "roads": [], "areas": [], "trees": [], "tree_rows": [], "stadiums": []}
    for e in E:
        t = e.get("tags", {})
        if e["type"] == "node":
            if t.get("natural") == "tree":
                p = xy(e["lat"], e["lon"])
                if not in_zone(p):
                    out["trees"].append(p)
            continue
        if e["type"] != "way":
            continue
        pts = [xy(nodes[i]["lat"], nodes[i]["lon"]) for i in e["nodes"] if i in nodes]
        if len(pts) < 2:
            continue
        k = t.get("highway")
        if k in ROAD_W:
            if t.get("tunnel") == "yes" or t.get("layer", "0").startswith("-"):
                continue
            out["roads"].append({"id": e["id"], "kind": k, "w": ROAD_W[k], "line": pts})
            continue
        if t.get("natural") == "tree_row":
            out["tree_rows"].append(pts)
            continue
        closed = e["nodes"][0] == e["nodes"][-1]
        if not closed or len(pts) < 4:
            continue
        poly = pts[:-1]
        kind = None
        if t.get("leisure") == "pitch" or t.get("leisure") == "track":
            kind = "court" if t.get("sport") in ("tennis", "basketball") else "pitch"
            if t.get("leisure") == "track":
                kind = "track"
        elif t.get("amenity") == "parking":
            kind = "parking"
        elif t.get("leisure") in ("park", "garden") or t.get("landuse") in ("grass", "recreation_ground", "meadow"):
            kind = "lawn"
        elif t.get("landuse") == "forest" or t.get("natural") in ("wood", "scrub"):
            kind = "wood"
        elif t.get("landuse") in ("farmland", "orchard"):
            kind = "farm"
        elif t.get("natural") == "water" or t.get("leisure") == "swimming_pool":
            kind = "water"
        if kind is None:
            continue
        cx = sum(p[0] for p in poly) / len(poly)
        cy = sum(p[1] for p in poly) / len(poly)
        if in_zone((cx, cy)) and kind not in ("wood", "lawn"):
            continue
        out["areas"].append({"id": e["id"], "kind": kind, "poly": poly, "name": t.get("name", "")})
    # 大きな公園の芝は小さな面の下に敷く(先に描く)
    order = {"lawn": 0, "farm": 0, "wood": 1, "parking": 2, "pitch": 3, "track": 3, "court": 4, "water": 5}
    out["areas"].sort(key=lambda a: order[a["kind"]])
    with open(os.path.join(ROOT, "config", "surroundings.json"), "w") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    from collections import Counter
    print("道路 %d、面 %s、木 %d" % (len(out["roads"]), dict(Counter(a["kind"] for a in out["areas"])), len(out["trees"])))
    for a in out["areas"]:
        if a["name"]:
            print("  ", a["kind"], a["name"])


main()
