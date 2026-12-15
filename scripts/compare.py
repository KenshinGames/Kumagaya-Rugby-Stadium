"""参考写真と同じ角度から描いて、左右に並べた比較画像を docs/compare/ に作る。

  blender -b build/kumagaya.blend -P scripts/compare.py -- [--only 01,05] [--samples 96]
左が参考写真(Wikimedia Commons)、右がこのモデル。refs/commons/ に写真がなければ描いた側だけを out/compare/ に残す。
"""
import argparse
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402

from kg import cameras, config, sky  # noqa: E402

# (番号と名前, 参考写真のファイル, 作者, ライセンス, 昼夜, カメラ位置, 見る先, 焦点距離 mm, 縦横比)
# 角度ごとの追加: roll(度、画像の傾き)、clip(手前を描かない距離 m。カメラが模型の段より下に入るとき)
EXTRA = {
    "01_south_center": {"roll": -0.91},
    "02_south_west": {"roll": 0.49},
    "03_south_east": {"roll": 3.17, "clip": 3.0},   # 解いたカメラは模型の南スタンドの席の中(実物は南東の角の最上段)
    "04_main_from_back": {"roll": 0.16, "clip": 1.5},   # 解いたカメラは記者席の箱の前面(Y 71)のすぐ内側(写真は箱の窓ぎわから)
    "05_main_south_2025": {"roll": 4.35, "clip": 8.0},   # 解いたカメラは模型のメイン下段の最上段の席の後ろ(手前の席を写さない)
}

ITEMS = [
    # カメラは tools/fitcam.py で芝のライン・ゴールポスト(高さ 13.6 m)・コーナーから解いたもの(tools/cams/*.json、平均の誤差を併記)
    ("01_south_center", "KumagayaRugbyStadium_-_ViewFromSouthStands_1.jpg", "Wakuna99", "CC BY-SA 4.0", "day",
     (-88.05, 0.2, 10.8), (10.7, 4.0, -4.6), 24.1, (4, 3)),       # 3.6 画素
    ("02_south_west", "KumagayaRugbyStadium_-_ViewFromSouthStands_2.jpg", "Wakuna99", "CC BY-SA 4.0", "day",
     (-90.44, 38.68, 11.23), (-4.1, -11.1, 3.3), 25.4, (4, 3)),   # 1.9 画素
    ("03_south_east", "KumagayaRugbyStadium_-_ViewFromSouthEastStands_2.jpg", "Wakuna99", "CC BY-SA 4.0", "day",
     (-91.03, -31.24, 11.4), (-10.1, 27.3, 6.35), 25.63, (4, 3)),  # 2.6 画素で解いた高さ 10.75 は最上段の踏み面(10.3)から 0.45 m で席の中。座った目の高さへ 0.65 m 上げ、見る先も同じだけ上げる
    ("04_main_from_back", "Kumagayarugby-01.JPG", "Waka77", "Public domain", "day",
     (0.73, 71.16, 12.51), (-1.4, -28.6, 5.6), 29.07, (3, 2)),     # 1.2 画素
    # サッカーの配置。記者席の屋根(PLATEAU)・ペナルティエリア・出入口 W1〜W6 から解いた(28 画素。切り抜かれた写真)
    ("05_main_south_2025", "Kumagaya_Rugby_Stadium_16-Aug-2025.jpg", "Kenkinau", "CC BY-SA 4.0", "day",
     (-44.55, -63.15, 8.18), (12.9, 18.0, 18.3), 31.81, (3840, 2715)),
    # バックスタンドの裏。柱の並び(6.33 m おき)の消失点と W8 の柱から解いた(±2 m。28 mm 相当、Canon G9 X II の広角端)
    ("06_back_outside", "Kumagayarugby-06.JPG", "Waka77", "Public domain", "day",
     (-67.8, 106.6, 1.5), (-7.7, 58.2, 22.6), 28.0, (3, 2)),
    # メインスタンドの裏(東の B グラウンドから)。帯の両端(PLATEAU)とガラスの妻壁の角から解いた(30 画素、±5 m)
    ("07_main_back", "KumagayaRugbyGround-B_03.jpg", "Wakuna99", "CC BY-SA 4.0", "day",
     (-148.0, -144.6, 1.6), (-65.6, -90.3, 17.8), 28.2, (4, 3)),
    # 南スタンドの裏(南の広場から)。柱 9 本の並び(9.5 m おき)・帯の上端・柱の上から解いた(10 画素、28 mm 相当に固定。tools/cams/p02.json)
    ("08_south_back", "Kumagayarugby-02.JPG", "Waka77", "Public domain", "day",
     (-143.6, 40.56, 0.58), (-56.9, -7.8, 12.8), 28.0, (3, 2)),
]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--samples", type=int, default=96)
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--blend", action="store_true", help="写真と描いた絵を半透明で重ねた画像も out/compare/ に作る(カメラ合わせ用)")
    a = ap.parse_args(argv)
    only = [s for s in a.only.split(",") if s]
    scene = bpy.context.scene
    out_r = os.path.join(config.ROOT, "out", "compare")
    out_d = os.path.join(config.ROOT, "docs", "compare")
    os.makedirs(out_r, exist_ok=True)
    os.makedirs(out_d, exist_ok=True)
    rows = []
    for (name, ref, author, lic, tm, loc, tgt, lens, asp) in ITEMS:
        rows.append((name, ref, author, lic))
        if only and not any(name.startswith(o) for o in only):
            continue
        w = a.width
        h = int(round(w * asp[1] / asp[0] / 2) * 2)
        sky.setup_render(scene, samples=a.samples, res=(w, h))
        scene.render.image_settings.file_format = "JPEG"
        scene.render.image_settings.quality = 92
        (sky.setup_day if tm == "day" else sky.setup_night)(scene)
        scene.camera = cameras.make(scene, "cmp_" + name, loc, tgt, lens)
        ex = EXTRA.get(name, {})
        if ex.get("roll"):
            from mathutils import Quaternion
            ob = scene.camera
            ob.rotation_euler = (ob.rotation_euler.to_quaternion() @ Quaternion((0, 0, 1), math.radians(ex["roll"]))).to_euler()
        if ex.get("clip"):
            scene.camera.data.clip_start = ex["clip"]
        rp = os.path.join(out_r, name + ".jpg")
        scene.render.filepath = rp
        bpy.ops.render.render(write_still=True)
        refp = os.path.join(config.ROOT, "refs", "commons", ref)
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
    with open(os.path.join(out_d, "README.md"), "w", encoding="utf-8") as f:
        f.write("# 参考写真との比較\n\n")
        f.write("左が参考写真、右がこのモデルを同じ角度から描いたもの。`./run.sh compare` で作り直せる(`--blend` で写真と半透明に重ねた絵も out/compare/ に出る)。\n")
        f.write("カメラの位置・向き・焦点距離は、写っている芝のライン、ゴールポスト(高さ 13.6 m)、コーナーの点から最小二乗で解いた(tools/fitcam.py、平均 1〜4 画素)。見つかった違いは [../remaining.md](../remaining.md)。\n\n")
        f.write("参考写真はすべて Wikimedia Commons のもので、下の作者とライセンスに従って使っている。\n")
        f.write("CC BY-SA の写真を含む比較画像は、同じ CC BY-SA 4.0 で公開する。写真は大きさだけを変えている。\n\n")
        f.write("| 比較画像 | 参考写真(Wikimedia Commons) | 作者 | ライセンス |\n|---|---|---|---|\n")
        for (name, ref, author, lic) in rows:
            f.write("| [%s.jpg](%s.jpg) | [File:%s](https://commons.wikimedia.org/wiki/File:%s) | %s | %s |\n"
                    % (name, name, ref, ref, author, lic))


main()
