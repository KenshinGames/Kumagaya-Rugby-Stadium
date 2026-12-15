"""tools/trace_seats.py が写真から拾った席の色を 紺(N)・青(B)・水色(S)・白(W) に分け、data/seat_colors.json に書く。

  /Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 tools/seat_classify.py

分け方(写真ごと・スタンドごとに、明るさを上から 3 % の値で割ってそろえる。彩度 = (最大 − 最小) / 最大):
  彩度 < 0.22: 明るさ ≥ 0.80 なら白、それより暗いものは席ではない(通路のコンクリート・影・人)ので捨てる
  彩度 ≥ 0.22: 明るさ < 0.36 は影で捨てる。彩度 < 0.40 かつ明るさ ≥ 0.62 なら水色、明るさ < 0.50 なら紺、ほかは青
1 席を何枚かが写していれば、捨てなかったうちで最も大きく写る写真の色を使う。
写っていない席: 同じスタンドの同じ段で u が 1.5 m 以内の写った席の色、なければ同じ段の写った席の色の割合から選ぶ(種は固定)。
南スタンドは写す写真がほとんどないので、北の席を X 軸で鏡に映して使う(推定)。
"""
import json
import os
import random

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def classify(rgb, vref=None):
    """vref は使わない(互換のため)。明るさの基準は、この写真・このスタンドの青い席(彩度 > 0.35)の明るさの中央値 vb。"""
    mx, mn = rgb.max(1), rgb.min(1)
    S = (mx - mn) / np.maximum(mx, 1e-3)
    vb = np.median(mx[S > 0.35]) if (S > 0.35).sum() > 10 else np.median(mx)
    V = mx / vb
    c = np.full(len(rgb), "", dtype="<U1")
    lo = S < 0.22
    c[lo & (V >= WHITE_V)] = "W"
    hi = ~lo & (V >= 0.45)
    c[hi] = "B"
    c[hi & (S < 0.42) & (V >= 1.0)] = "S"
    c[hi & (V < 0.78)] = "N"
    return c


WHITE_V = 1.05


def main():
    d = np.load(os.path.join(ROOT, "out", "trace", "raw.npz"))
    keys, o = d["keys"], d["obs"]
    st = np.array([k.split("|")[0] for k in keys])
    idx = o[:, 0].astype(int)
    cls = np.full(len(o), "", dtype="<U1")
    for ci in np.unique(o[:, 1]):
        for s in np.unique(st):
            m = (o[:, 1] == ci) & (st[idx] == s)
            if m.sum() < 30:
                continue
            rgb = o[m, 2:5]
            cls[m] = classify(rgb)
    best = {}
    for j in np.argsort(o[:, 5]):            # 小さく写るほうから、大きく写る写真で上書き
        if cls[j]:
            best[int(idx[j])] = cls[j]
    out = {}
    stats = {}
    seats = [k.split("|") for k in keys]
    by_row = {}
    for i, (s, dd, uu) in enumerate(seats):
        by_row.setdefault((s, dd), []).append((float(uu), i))
    rng = random.Random(5)
    for (s, dd), lst in sorted(by_row.items()):
        seen = [(u, best[i]) for (u, i) in lst if i in best]
        for (u, i) in lst:
            k = "%s|%s|%.2f" % (s, dd, u)
            if i in best:
                out[k] = best[i]
                tag = "traced"
            else:
                near = [(abs(u2 - u), c) for (u2, c) in seen if abs(u2 - u) <= 1.5]
                if near:
                    out[k] = min(near)[1]
                    tag = "near"
                elif len(seen) >= 8:
                    out[k] = rng.choice(seen)[1]
                    tag = "row"
                else:
                    tag = "none"
            stats.setdefault(s, {}).setdefault(tag, 0)
            stats[s][tag] += 1
    # 南は北の鏡(南の u = +Y、北の u = −Y なので、同じ Y の席は u の符号が逆)
    north = {}
    for k, c in out.items():
        s, dd, uu = k.split("|")
        if s == "north":
            north.setdefault(dd, []).append((-float(uu), c))
    nm = 0
    for (s, dd), lst in by_row.items():
        if s != "south" or dd not in north:
            continue
        for (u, i) in lst:
            k = "%s|%s|%.2f" % (s, dd, u)
            if best.get(i):
                continue
            cand = min(north[dd], key=lambda t: abs(t[0] - u))
            if abs(cand[0] - u) <= 0.6:
                out[k] = cand[1]
                nm += 1
    stats.setdefault("south", {})["mirror_north"] = nm
    counts = {}
    for k, c in out.items():
        s = k.split("|")[0]
        counts.setdefault(s, {}).setdefault(c, 0)
        counts[s][c] += 1
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    meta = {"_comment": "席の色を写真から 1 席ずつ写した結果(tools/trace_seats.py → tools/seat_classify.py)。鍵は スタンド|段の d|席の u。"
                        "N 紺・B 青・S 水色・W 白。写真は Wikimedia Commons の Wakuna99(CC BY-SA 4.0)と Waka77(パブリックドメイン)",
            "photos": list(d["cams"]), "stats": stats, "counts": counts}
    with open(os.path.join(ROOT, "data", "seat_colors.json"), "w") as f:
        json.dump(dict(meta, seats=out), f, ensure_ascii=False, separators=(",", ":"))
    print(json.dumps(stats, ensure_ascii=False))
    print(json.dumps(counts, ensure_ascii=False))


if __name__ == "__main__":
    main()
