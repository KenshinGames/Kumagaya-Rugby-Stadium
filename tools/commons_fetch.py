"""Wikimedia Commons の写真を、作者・ライセンス・撮影日と一緒に refs/commons/ に落とす(git に入れない)。

  python3 tools/commons_fetch.py titles.txt [--width 2400]

titles.txt は 1 行に 1 つ "File:..."。meta.json に出どころをためる。続けて呼ぶと 429 になるので 1 秒あける。
"""
import json, os, re, sys, time, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "refs", "commons")
UA = {"User-Agent": "kumagaya-model-research/1.0 (personal 3D modelling)"}
API = "https://commons.wikimedia.org/w/api.php?"


def get(url):
    for k in range(6):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
        except Exception as e:  # 429 など
            time.sleep(60 + 60 * k)
    raise RuntimeError(url)


def strip(s):
    return re.sub(r"<[^>]+>", "", s or "").strip()


def main():
    titles = [l.strip() for l in open(sys.argv[1]) if l.strip()]
    width = int(sys.argv[sys.argv.index("--width") + 1]) if "--width" in sys.argv else 2400
    os.makedirs(OUT, exist_ok=True)
    mp = os.path.join(OUT, "meta.json")
    meta = json.load(open(mp)) if os.path.exists(mp) else {}
    for t in titles:
        name = t.split(":", 1)[1]
        if name in meta and os.path.exists(os.path.join(OUT, meta[name]["local"])):
            continue
        q = API + urllib.parse.urlencode({"action": "query", "titles": t, "prop": "imageinfo", "format": "json",
                                          "iiprop": "url|size|extmetadata", "iiurlwidth": width})
        d = json.loads(get(q))
        pg = next(iter(d["query"]["pages"].values()))
        if "imageinfo" not in pg:
            print("なし", t); continue
        ii = pg["imageinfo"][0]
        em = ii.get("extmetadata", {})
        url = (ii.get("thumburl") or ii["url"]).split("?")[0]
        local = re.sub(r"[^A-Za-z0-9._-]", "_", name)
        if not local.lower().endswith((".jpg", ".jpeg", ".png")):
            local += ".jpg"
        open(os.path.join(OUT, local), "wb").write(get(url))
        meta[name] = {"local": local, "w": ii["width"], "h": ii["height"], "url": ii["descriptionurl"],
                      "artist": strip(em.get("Artist", {}).get("value")), "license": strip(em.get("LicenseShortName", {}).get("value")),
                      "date": strip(em.get("DateTimeOriginal", {}).get("value")), "desc": strip(em.get("ImageDescription", {}).get("value"))[:200]}
        print("ok", name, flush=True) or None
        _ = (name, meta[name]["date"], meta[name]["license"], ii["width"])
        json.dump(meta, open(mp, "w"), ensure_ascii=False, indent=1)
        time.sleep(20)


main()
