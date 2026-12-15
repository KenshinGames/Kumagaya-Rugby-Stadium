"""バックスタンドの席の文字を写真から 1 席ずつ読む(2026-12-15)。

2025-08-16 の写真(refs/commons/Kumagaya_Rugby_Stadium_16-Aug-2025.jpg、Kenkinau、CC BY-SA 4.0)を、
縦通路の間のブロックごとに真っすぐに直し(左右の通路の中心線 + 段の向き k)、12 席 × 段 の升目で白い席の割合を出す。
  - 通路の中心線は原寸の写真を目盛りつきで拡大して 2 点ずつ読み、灰色の階段に合わせて少し動かした(LINES)。
  - 段の向き k は、段の縞がいちばんはっきりする傾き。段の境目は明るさの谷を 2 次式でならした。
  - 列の位置は、白い字の中の席と席の暗い切れ目から(phase)。
読んだ結果は scripts/kg/seats.py の GLYPHS に手で写した(遠いブロックの Y は傾きを戻して左右をそろえた)。
写真は refs/ にあり git には入れない。

  PY=/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13
  $PY tools/trace_letters.py out/trace     # 直したブロックの絵(赤い点が白と読んだ席)と升目の文字を出す
"""
import json, os, subprocess, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PHOTO = os.path.join(ROOT, "refs", "commons", "Kumagaya_Rugby_Stadium_16-Aug-2025.jpg")
# 通路の中心線(原寸の画素、2 点)。下段 a〜i は u = -22.33 〜 28.33、上段 a〜h は u = -22.33 〜 22.0
LINES = {"lower": {"a": [[201, 1600], [274, 1780]], "b": [[423, 1600], [519, 1780]], "c": [[626, 1600], [743, 1780]], "d": [[812, 1610], [954, 1785]], "e": [[969, 1605], [1147, 1785]], "f": [[1178, 1652], [1323, 1785]], "g": [[1325, 1650], [1484, 1782]], "h": [[1473, 1660], [1636, 1780]], "i": [[1652, 1692], [1752, 1780]]},
         "upper": {"a": [[149, 1410], [194, 1610]], "b": [[388, 1410], [435, 1610]], "c": [[559, 1460], [620, 1630]], "d": [[725, 1495], [817, 1630]], "e": [[884, 1500], [995, 1630]], "f": [[1059, 1510], [1158, 1620]], "g": [[1184, 1500], [1274, 1590]], "h": [[1301, 1492], [1436, 1625]]}}
WORDS = {"lower": ("KUMAGAYA", (1630, 1790), (1660, 1775)), "upper": ("SAITAMA", (1410, 1610), (1450, 1560))}
def load(path):
    out = subprocess.run(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height","-of","json",path],capture_output=True,text=True).stdout
    s = json.loads(out)["streams"][0]; w,h = s["width"], s["height"]
    raw = subprocess.run(["ffmpeg","-loglevel","error","-i",path,"-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
    return np.frombuffer(raw,np.uint8).reshape(h,w,3).copy()
def save(a, path):
    a = np.ascontiguousarray(a.astype(np.uint8)); h,w,_ = a.shape
    subprocess.run(["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{w}x{h}","-i","-",path],input=a.tobytes(),check=True)
def zoom_grid(img, x0,y0,x1,y1, s=4, step=10, lab=50):
    c = img[y0:y1, x0:x1].repeat(s,0).repeat(s,1)
    for x in range((x0//step+1)*step, x1, step):
        col = (255,0,0) if x%lab==0 else (255,255,0)
        c[:, (x-x0)*s, :] = col if x%lab==0 else (c[:, (x-x0)*s,:]*0.5+np.array(col)*0.5)
    for y in range((y0//step+1)*step, y1, step):
        col = (255,0,0) if y%lab==0 else (255,255,0)
        c[(y-y0)*s, :, :] = col if y%lab==0 else (c[(y-y0)*s,:,:]*0.5+np.array(col)*0.5)
    return c


# ---- rect ----
def bil(x, y):
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx = x - x0; fy = y - y0
    a = im[y0, x0]; b = im[y0, x0+1]; c = im[y0+1, x0]; d = im[y0+1, x0+1]
    return (a*(1-fx)[...,None]*(1-fy)[...,None] + b*fx[...,None]*(1-fy)[...,None] + c*(1-fx)[...,None]*fy[...,None] + d*fx[...,None]*fy[...,None])
def lx(L, y):
    (x0, y0), (x1, y1) = L
    return x0 + (x1 - x0) * (y - y0) / (y1 - y0)
def rect(La, Lb, ya, yb, sx=40, sy=6, ncol=12, edge=0.45/6.3333):
    ys = np.arange(ya, yb, 1.0/sy)
    S = np.arange(-1.0, ncol+1.0, 1.0/sx)       # seat units, -1..ncol+1 (show aisles)
    Y, Sg = np.meshgrid(ys, S, indexing='ij')
    xl = lx(La, Y); xr = lx(Lb, Y)
    frac = edge + (Sg / ncol) * (1 - 2*edge)
    X = xl + frac * (xr - xl)
    out = bil(X, Y)
    for c in range(0, ncol+1):
        i = int(round((c + 1.0) * sx)); out[:, i] = out[:, i]*0.3 + np.array([255,255,0])*0.7
    for y in range(int(np.ceil(ya)), int(yb)):
        if y % 10 == 0:
            j = int(round((y - ya) * sy)); out[j, :] = out[j, :]*0.5 + np.array([255,0,0])*0.5
    return out

def sample(La, Lb, ya, yb, ncol=12, edge=0.45/6.3333, sy=8, sx=8):
    """rectified raw (no grid) at sx px per seat, sy px per image px"""
    ys = np.arange(ya, yb, 1.0/sy)
    S = np.arange(0, ncol, 1.0/sx) + 0.5/sx
    Y, Sg = np.meshgrid(ys, S, indexing='ij')
    xl = lx(La, Y); xr = lx(Lb, Y)
    X = xl + (edge + (Sg/ncol)*(1-2*edge)) * (xr - xl)
    return bil(X, Y), ys
def whiteness(a):
    mn = a.min(-1); mx = a.max(-1)
    return ((mn > 135) & (mx - mn < 80)).astype(float)
def rows_from_profile(a, ys, sy):
    lum = a.mean(-1).mean(1)
    k = np.ones(sy)/sy
    # find local minima of lum (dark gaps) with min spacing 3.5 px
    m = []
    for i in range(2, len(lum)-2):
        w = int(1.8*sy)
        if lum[i] == lum[max(0,i-w):i+w+1].min():
            m.append(ys[i])
    return m

def coords(La, Lb, ya, yb, k, sx, sy, s0=-1.0, s1=13.0, ncol=12, edge=0.45/6.3333):
    ys = np.arange(ya, yb, 1.0/sy)
    S = np.arange(s0, s1, 1.0/sx)
    Yp, Sg = np.meshgrid(ys, S, indexing='ij')
    Y = Yp.copy()
    for _ in range(3):
        xl = lx(La, Y); xr = lx(Lb, Y)
        X = xl + (edge + (Sg/ncol)*(1-2*edge)) * (xr - xl)
        x0 = lx(La, Yp)
        Y = Yp + k * (X - x0)
    return X, Y, ys, S
def rect2(La, Lb, ya, yb, k, sx=30, sy=5, grid=True):
    X, Y, ys, S = coords(La, Lb, ya, yb, k, sx, sy)
    out = bil(X, Y)
    if grid:
        for c in range(0, 13):
            i = int(round((c + 1.0) * sx)); out[:, i] = out[:, i]*0.4 + np.array([255,255,0])*0.6
    return out
def best_k(La, Lb, ya, yb):
    best = None
    for k in np.arange(-0.03, 0.10, 0.005):
        X, Y, ys, S = coords(La, Lb, ya, yb, k, 4, 4, 0.5, 11.5)
        lum = bil(X, Y).mean(-1)
        # exclude letter (bright) pixels
        m = lum < 150
        prof = np.array([lum[i][m[i]].mean() if m[i].sum() > 5 else np.nan for i in range(len(ys))])
        prof = prof[~np.isnan(prof)]
        v = np.var(prof - np.convolve(prof, np.ones(25)/25, 'same'))
        if best is None or v > best[0]: best = (v, k)
    return best[1]


# ---- cells ----
def row_bounds(a, b, ya, yb, k, sy=8):
    X, Y, ys, S = coords(a, b, ya, yb, k, 4, sy, 0.5, 11.5)
    A = bil(X, Y); lum = A.mean(-1)
    m = lum < 150
    prof = np.array([lum[i][m[i]].mean() if m[i].sum() > 4 else np.nan for i in range(len(ys))])
    # fill nan
    idx = np.arange(len(prof)); ok = ~np.isnan(prof)
    prof = np.interp(idx, idx[ok], prof[ok])
    prof = np.convolve(prof, np.ones(9)/9, 'same')
    w = int(3.5*sy)
    mins = [ys[i] for i in range(w, len(prof)-w) if prof[i] == prof[i-w:i+w+1].min()]
    return mins
def grid(a, b, bounds, k, sx=8, sy=8):
    G = []
    for y0, y1 in zip(bounds, bounds[1:]):
        X, Y, ys, S = coords(a, b, y0 + 0.15*(y1-y0), y1 - 0.1*(y1-y0), k, sx, sy, 0.0, 12.0)
        A = bil(X, Y)
        wv = whiteness(A)
        row = [wv[:, j*sx+1:(j+1)*sx-1].mean() for j in range(12)]
        G.append(row)
    return np.array(G)

def fit_rows(bd, ya, yb):
    """段の境目の候補から、近すぎる谷を落とし、番号に対して 2 次式でならす(手前ほど段が大きく写る)。"""
    bd = np.array(bd)
    med = np.median(np.diff(bd))
    keep = [bd[0]]
    for y in bd[1:]:
        if y - keep[-1] > 0.65 * med:
            keep.append(y)
    keep = np.array(keep)
    n = np.round((keep - keep[0]) / med).astype(int)
    c = np.polyfit(n, keep, 2)
    ys = np.polyval(c, np.arange(-3, n.max() + 4))
    return ys[(ys > ya) & (ys < yb)]


def show(a, b, k, bounds, G, ya, yb, sx=30, sy=6, thr=0.35):
    out = rect2(a, b, ya, yb, k, sx, sy, grid=True)
    for y in bounds:
        j = int(round((y - ya) * sy))
        if 0 <= j < out.shape[0]: out[j, :] = out[j, :]*0.3 + np.array([255,0,0])*0.7
    for r, (y0, y1) in enumerate(zip(bounds, bounds[1:])):
        for c in range(12):
            if G[r, c] > thr:
                yy = int(round(((y0+y1)/2 - ya) * sy)); xx = int(round((c + 1.5) * sx))
                if 0 <= yy < out.shape[0]: out[yy-2:yy+3, xx-2:xx+3] = (255, 0, 0)
    return out

def phase(a, b, k, ya=1640, yb=1740):
    from numpy.lib.stride_tricks import sliding_window_view as sw
    X, Y, ys, S = coords(a, b, ya, yb, k, 20, 3, -0.5, 12.5)
    A = bil(X, Y); lum = A.mean(-1); wv = whiteness(A)
    dens = sw(np.pad(wv, ((2,2),(10,10))), (5,21)).mean((-1,-2))
    m = (dens > 0.6) & (lum < 140)
    sv = S[np.where(m)[1]] % 1.0
    if len(sv) < 30: return 0.0, len(sv)
    ang = np.angle(np.exp(2j*np.pi*sv).mean())
    f = (ang/(2*np.pi)) % 1.0
    return (f if f <= 0.5 else f - 1.0), len(sv)
def grid2(a, b, bounds, k, off, sx=10, sy=8, ncol=12):
    G = []
    for y0, y1 in zip(bounds, bounds[1:]):
        X, Y, ys, S = coords(a, b, y0 + 0.15*(y1-y0), y1 - 0.1*(y1-y0), k, sx, sy, off, off + ncol)
        wv = whiteness(bil(X, Y))
        G.append([wv[:, j*sx+2:(j+1)*sx-2].mean() for j in range(ncol)])
    return np.array(G)
def show2(a, b, k, bounds, G, ya, yb, off, sx=30, sy=6, thr=0.4):
    out = rect2(a, b, ya, yb, k, sx, sy, grid=False)
    for c in range(13):
        i = int(round((c + off + 1.0) * sx))
        if 0 <= i < out.shape[1]: out[:, i] = out[:, i]*0.4 + np.array([255,255,0])*0.6
    for y in bounds:
        j = int(round((y - ya) * sy))
        if 0 <= j < out.shape[0]: out[j, :] = out[j, :]*0.3 + np.array([255,0,0])*0.7
    for r, (y0, y1) in enumerate(zip(bounds, bounds[1:])):
        for c in range(G.shape[1]):
            if G[r, c] > thr:
                yy = int(round(((y0+y1)/2 - ya) * sy)); xx = int(round((c + off + 1.5) * sx))
                if 0 <= yy < out.shape[0]: out[yy-2:yy+3, xx-2:xx+3] = (255, 0, 0)
    return out


def main():
    global im
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "out", "trace")
    os.makedirs(out, exist_ok=True)
    im = load(PHOTO).astype(float)
    for tier, (word, (ya, yb), (ka, kb)) in WORDS.items():
        L = LINES[tier]
        ks = sorted(L)
        for i, ch in enumerate(word):
            a, b = L[ks[i]], L[ks[i + 1]]
            k = best_k(a, b, ka, kb)
            off, n = phase(a, b, k, ka, kb)
            rows = fit_rows(row_bounds(a, b, ya, yb, k), ya - 5, yb + 5)
            G = grid2(a, b, rows, k, off)
            save(show2(a, b, k, rows, G, ya, yb, off), os.path.join(out, "%s_%d_%s.png" % (tier, i, ch)))
            print("%s %d %s  k %.3f  列のずれ %.2f" % (tier, i, ch, k, off))
            for r, row in enumerate(G):
                if row.max() > 0.3:
                    print("  %2d " % r + "".join("#" if v > 0.5 else ("+" if v > 0.3 else ".") for v in row))


if __name__ == "__main__":
    main()
