"""参考写真と同じ角度から描いて、左右に並べた比較画像を docs/compare/ に作る。

  blender -b build/kumagaya.blend -P scripts/compare.py -- [--only 01,05] [--samples 96]
左が参考写真(Wikimedia Commons)、右がこのモデル。refs/commons/ に写真がなければ描いた側だけを out/compare/ に残す。
"""
import argparse
import json
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402

from kg import cameras, config, sky  # noqa: E402

# カメラは tools/bundle.py で、15 枚の写真と建物の点を同時に解いたもの(tools/cams/bundle.json の solved)。
# (番号と名前, 参考写真のファイル, 作者, ライセンス, bundle.json の写真の名前, 縦横比)
# clip: 手前を描かない距離 m(カメラが模型の席や柵に重なるとき)
WAKUNA, WAKA, KENKI = ("Wakuna99", "CC BY-SA 4.0"), ("Waka77", "Public domain"), ("Kenkinau", "CC BY-SA 4.0")
CLIP = {"03_south_east": 1.2, "04_main_from_back": 1.5, "05_main_south_2025": 6.0, "12_main_from_corner": 1.0}
ITEMS = [
    ("01_south_center", "KumagayaRugbyStadium_-_ViewFromSouthStands_1.jpg", WAKUNA, "SS1", (4, 3)),
    ("02_south_west", "KumagayaRugbyStadium_-_ViewFromSouthStands_2.jpg", WAKUNA, "SS2", (4, 3)),
    ("03_south_east", "KumagayaRugbyStadium_-_ViewFromSouthEastStands_2.jpg", WAKUNA, "SE2", (4, 3)),
    ("04_main_from_back", "Kumagayarugby-01.JPG", WAKA, "K01", (3, 2)),
    ("05_main_south_2025", "Kumagaya_Rugby_Stadium_16-Aug-2025.jpg", KENKI, "K25", (3840, 2715)),
    ("06_back_outside", "Kumagayarugby-06.JPG", WAKA, "K06", (3, 2)),
    ("07_main_back", "KumagayaRugbyGround-B_03.jpg", WAKUNA, "B03", (4, 3)),
    ("08_south_back", "Kumagayarugby-02.JPG", WAKA, "K02", (3, 2)),
    ("09_main_from_southwest", "Kumagayarugby-04.JPG", WAKA, "K04", (3, 2)),
    ("10_from_back_corner", "Kumagayarugby-07.JPG", WAKA, "K07", (3, 2)),
    ("11_press_box", "Kumagayarugby-08.JPG", WAKA, "K08", (3, 2)),
    ("12_main_from_corner", "KumagayaRugbyStadium_EastStands_-_ViewFromSouthEastStands.jpg", WAKUNA, "EE", (4, 3)),
    ("13_main_end_outside", "Kumagayarugby-03.JPG", WAKA, "K03", (3, 2)),
    ("14_west_from_corner", "KumagayaRugbyStadium_-_ViewFromSouthEastStands_1.jpg", WAKUNA, "SE1", (4, 3)),
    ("15_press_box_far", "KumagayaRugbyStadium_WestStands_-_ViewFromSouthStands.jpg", WAKUNA, "WS", (4, 3)),
    ("16_main_back_close", "KumagayaRugbyStadium_Facade_01.jpg", WAKUNA, "F1", (4, 3)),
    ("17_south_from_corner", "KumagayaRugbyStadium_SouthStands_-_ViewFromSouthEastStands.jpg", WAKUNA, "SSs", (4, 3)),
    ("18_b_ground_east", "KumagayaRugbyGround-B_06.jpg", WAKUNA, "B06", (4, 3)),
    ("19_b_ground_south", "KumagayaRugbyGround-B_02.jpg", WAKUNA, "B02", (4, 3)),
    ("20_b_ground_goal", "KumagayaRugbyGround-B_01.jpg", WAKUNA, "B01", (4, 3)),
    ("21_c_ground", "Kumagaya_Rugby_Ground_C_-_Aug_8__2026.jpg", ("Nori Norisa", "CC BY 4.0"), "C1", (4, 3)),
]
# 撮った日時(写真の Exif、Commons の記録。月, 日, 時, 分)。太陽をこの向きにして描く。Waka77 さんの 1 月 19 日の写真は、06 の石の柱の影と 08 の柱の影が時計の時刻そのままで合った。05 は影から、10 は前後の写真から推定
WHEN = {"18": (12, 23, 14, 1), "19": (12, 23, 11, 46), "20": (12, 23, 11, 46), "21": (8, 8, 11, 30),
        "01": (12, 23, 12, 26), "02": (12, 23, 12, 26), "03": (12, 23, 12, 25), "04": (1, 19, 15, 15), "05": (8, 16, 16, 30), "06": (1, 19, 15, 8), "07": (12, 23, 11, 47), "08": (1, 19, 13, 37), "09": (1, 19, 14, 52), "10": (1, 19, 15, 10), "11": (1, 19, 15, 19), "12": (12, 23, 12, 25), "13": (1, 19, 13, 39), "14": (12, 23, 12, 25), "15": (12, 23, 12, 26), "16": (12, 23, 11, 58), "17": (12, 23, 12, 25)}
# 曇りの日の写真(2018-12-23)。冬の枯れた芝は 05(8 月)のほか全部
CLOUDY = {"18", "19", "20", "01", "02", "03", "07", "12", "14", "15", "16", "17"}
EXPO = {"18": 0.52, "19": 0.95, "20": 0.95, "21": 0.80, "07": 0.80, "04": 1.02, "06": 0.95, "08": 0.78, "10": 0.88, "09": 0.65, "11": 1.5, "13": 1.0, "16": 1.2}     # 写真ごとの露出の違い(空と、同じ素材の明るさから解いた)
TOE_W = {"08": 0.2}
TOE = {"08": 0.70, "10": 0.5, "06": 0.35, "13": 0.1, "11": 0.0, "04": 0.2, "09": 0.3}     # 晴れの写真ごとの、暗い所の沈み方(日かげの同じ場所の明るさから。カメラの自動の明暗補正の差)
WB = {"06": (1.08, 1.17, 1.24)}                     # 晴れの写真ごとの白の合わせ方(日なたの同じコンクリートの色から)
GROUND = {"18": 2.1, "19": 1.35, "20": 1.35, "02": 0.85, "03": 0.75, "14": 0.65, "17": 0.72}     # 曇りの写真ごとの、空に対する地上の明るさ(カメラの自動の明暗補正の差)
SKY_GAIN = {"04": (0.98, 0.98, 1.02), "06": (0.8, 1.25, 1.42), "08": (0.9, 0.9, 1.0), "09": (1.0, 1.12, 1.6), "10": (1.02, 1.03, 1.10), "11": (1.0, 0.92, 0.88), "13": 0.95, "16": 0.86}                     # 晴れの写真ごとの空の明るさ(空の式と一緒に解いた)
FILL_C = {"06": (0.95, 0.80, 0.65), "11": (1.7, 1.4, 1.2)}   # 写真ごとの日かげの色(カメラの自動の色合わせの差)
TURF = {"05": (1.0, 1.0, 0.45), "10": (1.35, 1.40, 2.0)}                             # 写真ごとの芝の色の倍率(07 の芝は季節の途中で、ほかの写真にない明るい黄緑)
DUSK = {"05"}                                                # 日没ごろ、照明がついた直後
SINCE = {"05", "21"}                                               # 2021 年より後の写真
GREEN = {"05", "10", "21"}                                         # 写真の芝が緑の季節のもの


if os.environ.get("HZ_WHEN"):                              # 試しに時刻を変える: HZ_WHEN=08:1,19,13,37
    _k, _v = os.environ["HZ_WHEN"].split(":")
    WHEN[_k] = tuple(int(q) for q in _v.split(","))


def camera_of(name, key):
    """(位置, 見る先, 焦点距離, roll 度)"""
    cams = json.load(open(os.path.join(config.ROOT, "tools", "cams", "bundle.json"), encoding="utf-8"))["solved"]["cams"]
    if key not in cams:                                         # 周りのグラウンドの写真は別に解いた
        cams = json.load(open(os.path.join(config.ROOT, "tools", "cams", "grounds.json"), encoding="utf-8"))["cams"]
    c = cams[key]
    return c["loc"], c["target"], c["lens"], c["roll"], c["k1"]


OVER = 1.10                                                  # レンズのゆがみをかけるぶん、少し広く描く


def shoot(scene, W, H, lens, k1, box, path):
    """写真の画素の範囲 box = (x0, y0, x1, y1)(全体が W × H のとき)を描く。解いたレンズのゆがみ k1 をかけて、写真とそのまま重なる絵にする。"""
    import numpy as np
    g = lens / 36.0 * W
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    X, Y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
    xd, yd = (X - W / 2) / g, (Y - H / 2) / g
    x, y = xd, yd
    for _ in range(8):
        k = 1 + k1 * (x * x + y * y)
        x, y = xd / k, yd / k
    RW, RH = int(round(W * OVER / 2) * 2), int(round(H * OVER / 2) * 2)
    U, V = RW / 2 + g * x, RH / 2 + g * y                    # ゆがみのない絵の中の画素
    a, b = max(0, int(U.min()) - 2), min(RW, int(U.max()) + 3)
    c, d = max(0, int(V.min()) - 2), min(RH, int(V.max()) + 3)
    r = scene.render
    r.resolution_x, r.resolution_y = RW, RH
    scene.camera.data.lens = lens * W / RW
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x = (a + 0.01) / RW, (b + 0.01) / RW
    r.border_min_y, r.border_max_y = 1 - (d - 0.01) / RH, 1 - (c - 0.01) / RH
    tmp = path + ".tmp.png"
    r.image_settings.file_format = "PNG"
    r.filepath = tmp
    bpy.ops.render.render(write_still=True)
    r.use_border = r.use_crop_to_border = False
    q = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", tmp], capture_output=True, text=True).stdout.strip().split(",")
    w, h = int(q[0]), int(q[1])
    im = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", tmp, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout, np.uint8).reshape(h, w, 3).astype(np.float32)
    os.remove(tmp)
    u, v = np.clip(U - a - 0.5, 0, w - 1.001), np.clip(V - c - 0.5, 0, h - 1.001)
    i, j = u.astype(int), v.astype(int)
    fu, fv = (u - i)[..., None], (v - j)[..., None]
    o = (im[j, i] * (1 - fu) + im[j, i + 1] * fu) * (1 - fv) + (im[j + 1, i] * (1 - fu) + im[j + 1, i + 1] * fu) * fv
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (x1 - x0, y1 - y0), "-i", "-", "-q:v", "2", path], input=np.clip(o + 0.5, 0, 255).astype(np.uint8).tobytes(), check=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--samples", type=int, default=96)
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--blend", action="store_true", help="写真と描いた絵を半透明で重ねた画像も out/compare/ に作る(カメラ合わせ用)")
    ap.add_argument("--crop", default="", help="x,y,w,h(0〜1)。その範囲だけを --width の幅で細かく描いて out/pair/<番号><名前>.jpg に写真と並べる(細部の見比べ用。docs は変えない)。「;」で区切って何か所でも")
    ap.add_argument("--tag", default="_c")
    ap.add_argument("--dir", default="compare", help="描いた絵の置き場所(out/ の下)")
    a = ap.parse_args(argv)
    only = [s for s in a.only.split(",") if s]
    scene = bpy.context.scene
    out_r = os.path.join(config.ROOT, "out", a.dir)
    out_d = os.path.join(config.ROOT, "docs", "compare")
    os.makedirs(out_r, exist_ok=True)
    os.makedirs(out_d, exist_ok=True)
    rows = []
    for (name, ref, (author, lic), key, asp) in ITEMS:
        rows.append((name, ref, author, lic))
        if only and not any(name.startswith(o) for o in only):
            continue
        w = a.width
        h = int(round(w * asp[1] / asp[0] / 2) * 2)
        sky.setup_render(scene, samples=a.samples, res=(w, h))
        scene.render.image_settings.file_format = "JPEG"
        scene.render.image_settings.quality = 92
        az, el = sky.sun_at(*WHEN[name[:2]])
        sky.SKY_EXPO = EXPO.get(name[:2], 1.0)
        sky.TOE = TOE.get(name[:2], 0.0)
        sky.TOE_W = TOE_W.get(name[:2], 0.12)
        sky.WB = WB.get(name[:2], (1.0, 1.0, 1.0))
        sky.SKY_GAIN = SKY_GAIN.get(name[:2], 1.0)
        sky.GROUND = GROUND.get(name[:2], 1.0)
        sky.FILL_C = FILL_C.get(name[:2], (1.0, 1.0, 1.0))
        if name[:2] in DUSK:
            sky.setup_dusk(scene)
        else:
            (sky.setup_cloudy if name[:2] in CLOUDY else sky.setup_day)(scene, az, el)
        sky.set_season({"05": 0.0, "21": 0.0, "10": 0.5}.get(name[:2], 1.0 if name[:2] in CLOUDY else 2.0), TURF.get(name[:2], (1.0, 1.0, 1.0)))     # 2 は 1 月の白っぽい枯れ芝
        scene.view_settings.exposure += math.log2(EXPO.get(name[:2], 1.0))
        ev = bpy.data.collections.get("event_signs")            # 試合の日の看板は写真 05 だけ
        if ev:
            ev.hide_render = name[:2] != "05"
        for ob in bpy.data.objects:                             # 旗は 2018 年と 2019 年の写真で違う。出入口の奥の壁の番号は 2025 年の写真だけ
            if ob.name.startswith("west_flags"):
                ob.hide_render = (ob.name == "west_flags_2018") != (name[:2] in CLOUDY)
            elif ob.name.startswith("gate_back_"):
                ob.hide_render = name[:2] != "05"
        for n, new in (("since_2019", True), ("since_2021", True), ("before_2021", False)):    # 南の映像装置(2019 年 8 月)、D グラウンドと宿泊棟(2021 年)と、その前にあった林
            v = bpy.data.collections.get(n)
            if v:
                v.hide_render = (name[:2] in SINCE) != new
        for n in ("kg_vault",):                              # 北西の白いかまぼこ屋根も 2021 年から。2018・2019 年の写真にはまだない
            v = bpy.data.objects.get(n)
            if v:
                v.hide_render = name[:2] not in GREEN
        print("[compare] %s 太陽の方位 %.0f 高さ %.0f" % (name, az, el))
        loc, tgt, lens, roll, k1 = camera_of(name, key)
        scene.camera = cameras.make(scene, "cmp_" + name, loc, tgt, lens)
        if roll:
            from mathutils import Quaternion
            ob = scene.camera
            ob.rotation_euler = (ob.rotation_euler.to_quaternion() @ Quaternion((0, 0, 1), math.radians(roll))).to_euler()
        if name in CLIP:
            scene.camera.data.clip_start = CLIP[name]
        refp = os.path.join(config.ROOT, "refs", "commons", ref)
        if a.crop:
            for k, c in enumerate(a.crop.split(";")):
                x, y, cw, ch = [float(t) for t in c.split(",")]
                S = a.width / cw
                rp = os.path.join(config.ROOT, "out", "pair", "_crop.jpg")
                T = S * asp[1] / asp[0]
                shoot(scene, S, T, lens, k1, (x * S, y * T, (x + cw) * S, (y + ch) * T), rp)
                op = os.path.join(config.ROOT, "out", "pair", "%s%s%d.jpg" % (name[:2], a.tag, k))
                stack = "hstack" if ch * asp[1] > cw * asp[0] else "vstack"
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", refp, "-i", rp, "-filter_complex",
                                "[0]crop=iw*%f:ih*%f:iw*%f:ih*%f[c];[c][1]scale2ref[a][b];[a]setsar=1[a1];[b]setsar=1[b1];[a1][b1]%s" % (cw, ch, x, y, stack),
                                "-q:v", "3", op], check=False)
                print("[compare]", op)
            continue
        rp = os.path.join(out_r, name + ".jpg")
        shoot(scene, w, h, lens, k1, (0, 0, w, h), rp)
        if a.samples < 40 and not a.blend:                       # 試しの粗い絵では docs を変えない
            continue
        if os.path.exists(refp):
            H = 640
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", refp, "-i", rp, "-filter_complex",
                            "[0]scale=-2:%d,setsar=1[a];[1]scale=-2:%d,setsar=1[b];[a][b]hstack=inputs=2" % (H, H),
                            "-q:v", "4", os.path.join(out_d, name + ".jpg")], check=False)
            print("[compare] docs/compare/%s.jpg" % name)
            if a.blend:
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", refp, "-i", rp, "-filter_complex",
                                "[0]scale=%d:%d[a];[1]format=rgba,colorchannelmixer=aa=0.5[b];[a][b]overlay" % (w, h),
                                "-q:v", "4", os.path.join(out_r, name + "_blend.jpg")], check=False)
                print("[compare] out/compare/%s_blend.jpg" % name)
        else:
            print("[compare] 参考写真がないので並べません:", ref)
    if a.crop:
        return
    with open(os.path.join(out_d, "README.md"), "w", encoding="utf-8") as f:
        f.write("# 参考写真との比較\n\n")
        f.write("左が参考写真、右がこのモデルを同じ角度から描いたもの。`./run.sh compare` で作り直せる(`--blend` で写真と半透明に重ねた絵も out/compare/ に出る)。\n")
        f.write("カメラの位置・向き・焦点距離は、芝のライン・ゴールポスト(高さ 13.6 m)・建物の角を 15 枚の写真で共有して、まとめて最小二乗で解いた(06 と 16 は同じ座標であとから)(tools/bundle.py、平均 1〜4 画素、10 だけ 7 画素)。見つかった違いは [../remaining.md](../remaining.md)。\n\n")
        f.write("参考写真はすべて Wikimedia Commons のもので、下の作者とライセンスに従って使っている。\n")
        f.write("CC BY-SA の写真を含む比較画像は、同じ CC BY-SA 4.0 で公開する。写真は大きさだけを変えている。\n\n")
        f.write("| 比較画像 | 参考写真(Wikimedia Commons) | 作者 | ライセンス |\n|---|---|---|---|\n")
        for (name, ref, author, lic) in rows:
            f.write("| [%s.jpg](%s.jpg) | [File:%s](https://commons.wikimedia.org/wiki/File:%s) | %s | %s |\n"
                    % (name, name, ref, ref, author, lic))


main()
