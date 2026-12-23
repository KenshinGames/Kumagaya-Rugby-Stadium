"""決まった角度のカメラ。名前 → (位置, 見る先, 焦点距離 mm)。センサー幅は 36 mm。"""
import bpy
from mathutils import Vector

# 目盛りつきの空中写真(aerial_grid.py の grid10m.png)の長い辺の画素数と縮尺。重ねるときはここを写真に合わせる
MAP_LONG_SIDE_PX = 1100   # refs/z/aerial_core.png(grid10m.png の中心 220 m 四方)と同じ
MAP_PIXELS_PER_M = 5.0

# 座標: 原点=芝の中心、+X=北北西(北スタンド)、+Y=西(メインスタンド)。高さは芝の面から
VIEWS = {
    "broadcast": ((0.0, 68.0, 14.5), (0.0, -14.0, 0.0), 22),          # 中継風(バックスタンド上段の中央、記者席の前)
    "main_stand": ((0.0, 66.0, 11.5), (0.0, -60.0, 12.0), 24),        # 写真 p01 に近い: バックスタンドからメインスタンド
    "behind_goal": ((-84.0, 0.0, 8.5), (30.0, 0.0, 5.0), 26),         # 南スタンドの中ほどから北へ
    "from_main": ((-30.0, -61.6, 16.4), (40.0, 40.0, 4.0), 21),       # メイン上段の後ろから 2 列目(床 14.9 m)から北西(映像装置とバックスタンド)
    "aerial": ((-190.0, -150.0, 170.0), (0.0, 5.0, 0.0), 35),         # 空から(南東)
    "aerial_nw": ((190.0, 170.0, 150.0), (0.0, 0.0, 0.0), 32),        # 空から(北西)
    "aerial_east": ((0.0, -175.0, 120.0), (0.0, 22.0, 4.0), 30),      # 東の上から西のバックスタンドを見下ろす(本人がくれた空撮の向き。席の色の全体の確認)
    "aerial_wide": ((-420.0, -330.0, 300.0), (-10.0, 10.0, 0.0), 32),
    "top": ((0.0, 0.0, 330.0), (0.0, 0.01, 0.0), 50),
    "exterior_main": ((-112.0, -112.0, 1.7), (-45.0, -71.5, 11.6), 26),  # メインスタンドの裏を南東から(施設名の文字、妻のガラス、外階段、縦じま)
    "b03": ((-148.0, -144.6, 1.6), (-65.6, -90.3, 17.8), 28),          # 写真 KumagayaRugbyGround-B_03(東の B グラウンドから)
    "exterior_back": ((-15.0, 120.0, 1.6), (0.0, 80.0, 10.0), 22),    # バックスタンドの裏(西)から
    "exterior_south": ((-150.0, 12.0, 1.6), (-92.0, -4.0, 6.5), 24),  # 南の広場から(写真 Kumagayarugby-02 の向き)
    "south_field": ((-25.0, 25.0, 22.0), (-82.0, 0.0, 5.0), 30),       # 北の上から南スタンドの席の面(上段の出入口の溝の確認)
    "south_stair": ((-112.0, 30.0, 2.0), (-87.0, 19.0, 3.5), 28),     # 南の裏の S2 の鉄の階段の寄り(写真 02 の拡大と比べる)
    "stair_south": ((-118.0, -70.5, 1.6), (-84.0, -69.0, 4.0), 30),  # 南の大階段を正面(南)から(階段グラフィック、株式会社コアの事例写真の向き)
    "exterior_se": ((-126.0, -98.0, 1.6), (-72.0, -50.0, 14.0), 22),  # メインの南の端と大階段(写真 Kumagayarugby-03 の向き)
    "exterior_main_close": ((-70.0, -93.0, 1.6), (-50.0, -77.0, 14.0), 18),  # メインの裏を見上げる(写真 Facade_01 の向き)
    "corner_se": ((-128.0, -108.0, 42.0), (-76.0, -60.0, 6.0), 26),  # 南東の角を斜め上から(帯の回り込みと大階段の確認)
    "side_main": ((-120.0, -60.0, 12.0), (0.0, -60.0, 12.0), 30),     # メインスタンドを南の端から(断面の輪郭)
    "side_back": ((-130.0, 60.0, 10.0), (0.0, 60.0, 9.0), 30),        # バックスタンドを南から
    "screen": ((10.0, 0.0, 8.0), (90.0, 38.0, 16.0), 30),             # 北西の映像装置を芝の上から
    "letters": ((-5.0, -52.0, 10.0), (-2.0, 60.0, 9.0), 30),          # バックスタンドの文字を正面から(SAITAMA / KUMAGAYA が読めるか)
    "screen_close": ((58.0, 26.0, 9.0), (90.4, 37.4, 16.5), 42),      # 映像装置の正面に寄る(写真 LargeScaleVideoScreen 2 の向き)
    "screen_left": ((70.0, 52.0, 12.0), (90.4, 37.4, 15.5), 40),      # 左(西)から(写真 Kumagayarugby-09 の向き、左の側面が見える)
    "p06": ((-67.8, 106.6, 1.5), (-7.7, 58.2, 22.6), 28),   # 写真 Kumagayarugby-06: 柱の並び(6.33 m おき)の消失点と柱の向きから解いた位置(±2 m)
    "west_stair": ((-40.0, 125.0, 6.0), (-8.0, 84.0, 5.0), 26),   # 裏の大階段を正面の斜めから
    "exterior_west": ((-68.5, 107.5, 1.7), (-8.0, 60.0, 17.0), 21),   # バックスタンドの裏を南西から(大階段・柱・看板。仕上げ用)
    "west_south_end": ((-125.0, 112.0, 14.0), (-75.0, 70.0, 4.0), 24),   # バックスタンドの裏の南の端の階段
    "west_north_end": ((125.0, 112.0, 14.0), (75.0, 70.0, 4.0), 24),   # バックスタンドの裏の北の端の階段
    "monument": ((-104.3, 42.9, 1.5), (-29.0, 101.9, 30.7), 36),   # 写真「ラグビーワールドカップ開催記念のモニュメント」(縦長、tools/cams/mon.json。照明塔・帯の線・端の階段から ±1 m)
    "nw_buildings": ((200.0, 40.0, 45.0), (135.0, 80.0, 3.0), 30),   # 北西の白いかまぼこ屋根と青い屋根の建物(空中写真)
    "sw_corner": ((-140.0, 110.0, 30.0), (-80.0, 75.0, 5.0), 30),   # 南西の角を斜め上から(バックスタンドの南の端と照明塔、花壇)
}

CLIP_START = {}

# 仕上げの静止画だけの光。昼は日の(方位, 高さ)を場面ごとに選ぶ: 東を向く面(バックスタンドの席の文字、メインの裏)は朝の日で見せる
DAY_SUN = {"from_main": (122.0, 40.0), "aerial": (128.0, 42.0), "exterior_main": (118.0, 36.0), "orbit": (128.0, 44.0)}
# 夜の外観は、芝の上の明るさに合わせると真っ黒になるので、写真を撮るときと同じように露出を上げる(段)。芝の近くの 3 枚は、芝が白く飛ばないように少し下げる
NIGHT_EV = {"exterior_main": 1.9, "exterior_west": 1.6, "broadcast": -0.5, "behind_goal": -0.5, "from_main": -0.5}


def look_at(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def make(scene, name, loc=None, target=None, lens=None):
    if name == "map_jingu":
        # 神宮球場の真上(refs/map_jingu/grid10m.png、1500 画素・1 m = 5 画素、中心は模型の (253, 14))
        import math
        cam = bpy.data.cameras.new(name)
        cam.type = "ORTHO"
        cam.ortho_scale = 1500 / MAP_PIXELS_PER_M
        cam.clip_end = 3000.0
        ob = bpy.data.objects.new("cam_map_jingu", cam)
        ob.location = (253.0, 14.0, 500)
        ob.rotation_euler = (0, 0, -math.pi / 2)
        scene.collection.objects.link(ob)
        return ob
    if name == "map":
        # 空中写真(refs/map/grid10m.png、1 m = 5 画素)と重ねるための真上からの正射影
        import math
        cam = bpy.data.cameras.new(name)
        cam.type = "ORTHO"
        cam.ortho_scale = MAP_LONG_SIDE_PX / MAP_PIXELS_PER_M
        cam.clip_end = 3000.0
        ob = bpy.data.objects.new("cam_map", cam)
        ob.location = (0, 0, 500)
        ob.rotation_euler = (0, 0, -math.pi / 2)
        scene.collection.objects.link(ob)
        return ob
    if loc is None:
        loc, target, lens = VIEWS[name]
    cam = bpy.data.cameras.new(name)
    cam.lens = lens
    cam.sensor_width = 36.0
    cam.sensor_fit = "HORIZONTAL"   # 縦長の画像でも焦点距離は横 36 mm 換算(tools/fitcam.py と同じ)
    cam.clip_start = CLIP_START.get(name, 0.1)
    cam.clip_end = 200000.0
    ob = bpy.data.objects.new("cam_" + name, cam)
    ob.location = loc
    scene.collection.objects.link(ob)
    look_at(ob, target)
    return ob
