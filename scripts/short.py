"""縦のショート動画(1080×1920、24 コマ/秒)のコマを描く。まとめるのは scripts/short_assemble.py(文字と音もそこで付ける)。

  blender -b build/kumagaya.blend -P scripts/short.py -- [--shots 1,2] [--test [--at 0,0.5,1]] [--preview] [--samples 24]

コマは build/short/sNN/f%04d.jpg(--preview は build/short_preview/)に 1 枚ずつ書く。途中で止まっても続きから描ける。
--test は各カットの --at の位置だけを小さく描いて build/short_test/ に置く(構図の確認用)。

決まり(花園のリールで本人が選んだ作り): カメラはどのカットも一定の速さでゆっくり動かし続け、止めない・緩急を付けない。
切り替えは拍の上(96 BPM、1 拍 = 15 コマ)。時刻は 朝 → 昼 → 夕方 → 夕焼け → 日暮れ(点灯)→ 夜 と進む。
カット 1 だけは、芝しかない所からスタジアムが組み上がる(assemble)。
"""
import argparse
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

from kg import config, materials, sky, tod  # noqa: E402

FPS = 24
BEAT = 15                # 1 拍のコマ数(96 BPM)


def lerp(a, b, s):
    if isinstance(a, tuple):
        return tuple(x + (y - x) * s for x, y in zip(a, b))
    return a + (b - a) * s


def orbit(centre, r, deg, h):
    a = math.radians(deg)
    return (centre[0] + r * math.cos(a), centre[1] + r * math.sin(a), h)


# ---------------------------------------------------------------- カット。path(s) は s=0〜1 で (位置, 見る点)
def s1(s):   # 朝: 南東の空からゆっくり回り込む。芝だけの所に、スタジアムが組み上がる
    return orbit((0.0, 2.0), lerp(236.0, 226.0, s), lerp(208.0, 224.0, s), lerp(158.0, 146.0, s)), (-16.0, -9.0, 0.0)


def s2(s):   # 朝: メインスタンドの裏の広場を横へ。ガラスの妻と施設名を見上げる
    loc = lerp((-91.0, -101.0, 1.7), (-86.0, -103.0, 1.8), s)
    return loc, (loc[0] + 33.0, loc[1] + 27.5, 15.5)


def s3(s):   # 昼: メインスタンドの上の席から、バックスタンドの文字 SAITAMA / KUMAGAYA へ
    loc = lerp((-6.0, -57.0, 16.5), (2.0, -57.0, 17.2), s)
    return loc, (loc[0] + 2.0, 60.0, 9.5)


def s4(s):   # 夕方: 芝の上を低く横へ。ゴールポストの間に、映像装置と照明塔
    loc = lerp((38.0, -9.0, 0.8), (40.0, -11.0, 0.8), s)
    return loc, (loc[0] + 42.0, loc[1] + 40.0, 13.5)


def s5(s):   # 夕焼け: メインの前で上がっていくと、記者席の屋根の上に夕日が出る
    loc = lerp((3.0, -38.0, 16.0), (2.0, -38.0, 25.0), s)
    return loc, (loc[0] - 9.0, 80.0, loc[2] + 6.0)


def s6(s):   # 日暮れ: 照明塔を見上げていく。3 拍目で点く
    loc = lerp((44.0, 6.0, 1.7), (46.0, 9.0, 1.7), s)
    return loc, lerp((90.0, 45.0, 17.0), (90.0, 48.0, 27.0), s)


def s7(s):   # 夜: 光るスタジアムから、上がりながら離れていく
    return orbit((0.0, 4.0), lerp(232.0, 300.0, s), lerp(206.0, 217.0, s), lerp(112.0, 158.0, s)), lerp((0.0, 4.0, 4.0), (0.0, 4.0, 14.0), s)


# id: (光, 拍の数, レンズ mm(縦 36 mm に対して), path, ぼけ(距離, F 値) か None)
SHOTS = {
    1: (("day", 116.0, 27.0), 12, 27, s1, None),
    2: (("day", 118.0, 36.0), 6, 20, s2, None),
    3: (("day", 140.0, 44.0), 6, 34, s3, None),
    4: (("tod", "golden"), 6, 20, s4, (16.0, 2.8)),
    5: (("tod", "sunset"), 6, 24, s5, None),
    6: (("tod", "blue"), 6, 22, s6, None),
    7: (("tod", "late_blue"), 12, 26, s7, None),
}


def frames_of(sid):
    return SHOTS[sid][1] * BEAT


# ---------------------------------------------------------------- 照明(カット 6・7。拍の単位)
def flick(b, t0):
    """t0 拍で点き、一瞬消えて、また点く。"""
    if b < t0:
        return 0.0
    if 0.125 <= b - t0 < 0.25:
        return 0.12
    return 1.0


def lights_at(sid, f):
    b = f / BEAT
    if sid == 6:
        return dict(nw=flick(b, 2.0), sw=flick(b, 2.5), roof=flick(b, 3.0))
    return dict(nw=1.0, sw=1.0, roof=1.0)


# ---------------------------------------------------------------- 組み上げ(カット 1)
def ease_out(u):
    u = min(1.0, max(0.0, u))
    return 1.0 - (1.0 - u) ** 3


def fall(u):
    """重さのある落ち方: だんだん速くなって着く。"""
    u = min(1.0, max(0.0, u))
    return u * u


# 出てくる順: 名前 → (始まりの拍, かかる拍)。下からせり上がる物は着いた瞬間を拍に合わせる
RISE = {"south": (0.6, 1.4), "west": (1.0, 2.0), "north": (1.6, 1.9), "east": (2.0, 2.0), "main_up": (4.6, 1.9), "press": (5.4, 1.6), "screens": (6.4, 1.6), "towers": (7.6, 2.4)}
ROOF = (5.4, 2.6, 210.0)         # 屋根は 8 拍目に上から載る。210 m 上(画面の外)から降りてくる
SEATS = (3.4, 4.0, 0.95)         # 座席の波: 始まりの拍、一周にかかる拍、1 席が落ちるのにかかる拍
UNDER_ROOF = (5.7, 0.9)          # 屋根の下の席: 始まりの拍、ばらつき。7.55 拍までに着く
SEAT_H = 26.0
TREES = (9.4, 1.9, 0.5)          # 木: 始まり、外へ広がるのにかかる拍、1 本が伸びる拍
TREE_R = (95.0, 520.0)


class Assembly:
    def __init__(self):
        C = bpy.data.collections
        self.parts = {}
        self.top = {}

        def side(o):
            c = [o.matrix_world @ Vector(v) for v in o.bound_box] if o.type in ("MESH", "FONT") else [o.matrix_world.translation]
            x, y = sum(p.x for p in c) / len(c), sum(p.y for p in c) / len(c)
            top = max(p.z for p in c)
            a = x / 78.0, y / 60.0
            k = ("north" if a[0] > 0 else "south") if abs(a[0]) > abs(a[1]) else ("west" if a[1] > 0 else "east")
            return k, top

        def put(k, o, top):
            self.parts.setdefault(k, []).append(o)
            self.top[k] = max(self.top.get(k, 0.0), top)
        for cn, fixed in (("stands", None), ("front", None), ("details", None), ("end_back", None), ("west_back", None), ("main", "main_up"), ("main_back", "main_up"),
                          ("press", "press"), ("screen", "screens"), ("since_2019", "screens"), ("lights", None), ("roof", "roof")):
            for o in C[cn].objects:
                if o.parent and o.parent.name in C[cn].objects:
                    continue
                if o.name.startswith(("west_road", "plaza_lids", "winter_", "summer_")):
                    continue                                                 # 地面の物はそのまま
                k, top = side(o)
                if cn == "lights":
                    put("towers" if o.name.startswith("tower") else "roof", o, top)
                else:
                    put(fixed or k, o, top)
        for o in C["seats"].objects:
            if o.name.startswith("seat_hw_"):
                k, top = side(o)
                put("main_up" if "_main_" in o.name else k, o, top)
        for o in C["exterior"].objects:                                      # 南の広場の赤い花壇も、南スタンドと一緒に出す
            if o.name.startswith("leaf_red_pts"):
                put("south", o, 1.0)
        # 座席: 点の高さを 1 席ずつ動かす。順番はピッチの中心から見た角度(南 → 西 → 北 → 東)に、少しのばらつき
        rng, rng2 = np.random.default_rng(11), np.random.default_rng(12)
        rb = [o.matrix_world @ Vector(v) for o in C["roof"].objects if o.type == "MESH" for v in o.bound_box]
        rx0, rx1, ry0, ry1 = min(p.x for p in rb) - 1, max(p.x for p in rb) + 1, min(p.y for p in rb) - 1, max(p.y for p in rb) + 1
        print("[short] 屋根の範囲 x %.0f〜%.0f y %.0f〜%.0f" % (rx0, rx1, ry0, ry1))
        self.seats = []
        for o in C["seats"].objects:
            if o.name.startswith("seatpts_"):
                n = len(o.data.vertices)
                co = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
                w = co + np.array(o.matrix_world.translation, np.float32)
                ang = (np.arctan2(-w[:, 1], -w[:, 0]) * -1.0) % (2 * math.pi)          # 南=0、西=π/2、北=π、東=3π/2
                ang = np.where(ang > 2 * math.pi - 0.75, ang - 2 * math.pi, ang)
                u = (ang + 0.75) / (2 * math.pi)
                late = 0.9 if "_main_" in o.name else 0.0                              # メインの上の席は、上の階ができてから
                t0 = SEATS[0] + SEATS[1] * u + rng.random(n) * 0.75 + late
                M = np.array(o.matrix_world, np.float32)                               # w は回転を入れていない(波の順番にはそれで足りる)。屋根の下かどうかは正しい位置で見る
                q = co @ M[:3, :3].T + M[:3, 3]
                under = (q[:, 0] > rx0) & (q[:, 0] < rx1) & (q[:, 1] > ry0) & (q[:, 1] < ry1)
                t0 = np.where(under, np.minimum(t0, UNDER_ROOF[0] + UNDER_ROOF[1] * rng2.random(n)), t0)   # 屋根の下の席は、屋根が載る前に着く
                self.seats.append((o, co, t0))
        late = sum(int((t0 + SEATS[2] > ROOF[0] + ROOF[1]).sum()) for _, _, t0 in self.seats)
        print("[short] 屋根が載ったあとに着く席", late)
        self.trees = []
        for o in C["trees"].objects:
            r = math.hypot(o.location.x, o.location.y)
            self.trees.append((o, tuple(o.scale), TREES[0] + TREES[1] * min(1.0, max(0.0, (r - TREE_R[0]) / (TREE_R[1] - TREE_R[0]))) + rng.random() * 0.15))
        self.tstate = {}
        print("[short] 部品", {k: len(v) for k, v in self.parts.items()}, "席", sum(len(s[2]) for s in self.seats), "木", len(self.trees))

    def at(self, b):
        """b 拍目の形にする。"""
        for k, obs in self.parts.items():
            if k == "roof":
                u = (b - ROOF[0]) / ROOF[1]
                dz, hide = ROOF[2] * (1.0 - min(1.0, max(0.0, u)) ** 1.5), u <= 0.0
            else:
                t0, d = RISE[k]
                u = (b - t0) / d
                dz, hide = -(self.top[k] + 7.0) * (1.0 - ease_out(u)), u <= 0.0
            for o in obs:
                o.delta_location.z = dz
                if o.hide_render != hide:
                    o.hide_render = hide
        for o, co, t0 in self.seats:
            u = (b - t0) / SEATS[2]
            dz = np.where(u <= 0.0, -80.0, SEAT_H * (1.0 - np.clip(u, 0, 1) ** 2))
            c = co.copy(); c[:, 2] += dz
            o.data.vertices.foreach_set("co", c.ravel())
            o.data.update()
        for i, (o, sc, t0) in enumerate(self.trees):
            k = round(ease_out((b - t0) / TREES[2]), 3)
            if self.tstate.get(i) == k:
                continue
            self.tstate[i] = k
            if o.hide_render != (k <= 0.0):
                o.hide_render = k <= 0.0
            if k > 0.0:
                o.scale = (sc[0] * k, sc[1] * k, sc[2] * k)


def far_ground():
    """模型の地面(4 km 四方)の先を、遠くの山の足もとまで延ばす。山は地上から見る前提の切り絵なので、空からだと根元が切れて見えるため。"""
    m = materials.bpy.data.materials.new("far_ground")
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (0.10, 0.12, 0.08, 1), 1.0
    materials.add_haze(m)
    V, F, n = [], [], 96
    for r in (3600.0, 9000.0, 60000.0):
        V += [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), -6.0) for k in range(n)]
    for q in (0, n):
        F += [(q + k, q + n + k, q + n + (k + 1) % n, q + (k + 1) % n) for k in range(n)]
    me = bpy.data.meshes.new("far_ground"); me.from_pydata(V, [], F); me.materials.append(m)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("far_ground", me))


# ---------------------------------------------------------------- カメラ
def cam_quat(loc, target):
    f = (Vector(target) - Vector(loc)).normalized()
    r = f.cross(Vector((0.0, 0.0, 1.0))).normalized()
    return Matrix((r, r.cross(f), -f)).transposed().to_quaternion()


def set_cam(cam, sid, f):
    path = SHOTS[sid][3]
    s = f / frames_of(sid)                       # 最後のコマの次が s=1(動きは切れ目まで一定)
    loc, tgt = path(s)
    cam.location, cam.rotation_quaternion = loc, cam_quat(loc, tgt)


def key_cam(cam, sid):
    """動きのぶれのために、コマごとのキーを打つ。"""
    cam.animation_data_clear()
    prev = None
    for f in range(-1, frames_of(sid) + 1):
        set_cam(cam, sid, f)
        q = cam.rotation_quaternion.copy()
        if prev is not None and q.dot(prev) < 0:
            q.negate(); cam.rotation_quaternion = q
        prev = q
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion", frame=f)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="")
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--res", default="1080x1920")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--at", default="0,0.5,0.98")
    ap.add_argument("--big", action="store_true", help="--test を本番の大きさ・サンプル数で描く(時間の見積もり)")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--step", type=int, default=1)
    ap.add_argument("--limit", type=int, default=0, help="このコマ数を描いたら終わる。長く動かすとメモリがたまって遅くなるので、scripts/short_render.sh が起動し直しながら使う")
    ap.add_argument("--blur", type=int, default=0, help="1 で動きのぶれを付ける。16 GB の Mac ではメモリが足りず 1 コマ 1〜5 分かかる(付けなければ約 13 秒)")
    a = ap.parse_args(argv)
    scene = bpy.context.scene
    res = tuple(int(v) for v in a.res.split("x"))
    small = (a.test or a.preview) and not a.big
    if small:
        res = (res[0] // 3, res[1] // 3)
        a.samples = min(a.samples, 12)
    sky.setup_render(scene, samples=a.samples, res=res)
    c = scene.cycles
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces = 3, 2, 2, 4   # orbit.py と同じ軽くする設定
    for d in bpy.context.preferences.addons["cycles"].preferences.devices:
        d.use = d.type != "CPU"
    c.seed, c.use_animated_seed = 7, False
    scene.render.fps = FPS
    scene.render.use_motion_blur = bool(a.blur) and not small
    scene.render.motion_blur_shutter = 0.5
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 95
    cd = bpy.data.cameras.new("short")
    cd.sensor_width, cd.sensor_fit, cd.clip_start, cd.clip_end = 36.0, "AUTO", 0.1, 60000.0
    cam = bpy.data.objects.new("cam_short", cd)
    scene.collection.objects.link(cam)
    cam.rotation_mode = "QUATERNION"
    scene.camera = cam
    root = os.path.join(config.ROOT, "build", "short_test" if a.test else "short_preview" if a.preview else "short")
    ids = [int(v) for v in a.shots.split(",")] if a.shots else sorted(SHOTS)
    far_ground()
    asm = None
    if 1 in ids:
        asm = Assembly()
    t0, done = time.time(), 0
    for sid in ids:
        light, beats, lens, path, dof = SHOTS[sid]
        n = frames_of(sid)
        fdir = root if a.test else os.path.join(root, "s%02d" % sid)
        os.makedirs(fdir, exist_ok=True)
        todo = [min(n - 1, int(round(float(v) * n))) for v in a.at.split(",")] if a.test else range(0, n, a.step)
        todo = [(f, os.path.join(fdir, ("s%02d_" % sid if a.test else "") + ("big_" if a.big else "") + "f%04d.jpg" % f)) for f in todo]
        if not a.test:
            todo = [t for t in todo if not os.path.exists(t[1])]
            if a.limit:
                todo = todo[:max(0, a.limit - done)]
        if not todo:
            continue
        cd.lens = lens
        cd.dof.use_dof = dof is not None
        if dof:
            cd.dof.focus_distance, cd.dof.aperture_fstop = dof
        if light[0] == "day":
            sky.setup_day(scene, light[1], light[2])
        else:
            tod.setup(scene, light[1])
        key_cam(cam, sid)
        scene.render.use_persistent_data = sid != 1        # 部品を出したり動かしたりするカット 1 で使い回すと、一部の物が真っ黒になるコマが出る
        if asm and sid != 1:
            asm.at(99.0)
        last = None
        for f, p in todo:
            if sid == 1:
                asm.at(f / BEAT)
            if light[0] == "tod" and sid >= 6:
                L = lights_at(sid, f)
                if L != last:
                    tod.floods(**L)
                    last = L
            scene.frame_set(f)
            scene.render.filepath = p + ".part.jpg"
            bpy.ops.render.render(write_still=True)
            os.replace(p + ".part.jpg", p)
            done += 1
            if done % 15 == 0 or a.test:
                print("[short] カット %d %d / %d(1 コマ %.1f 秒)" % (sid, f + 1, n, (time.time() - t0) / done), flush=True)
    print("[short] 終わり %d コマ %.0f 秒" % (done, time.time() - t0))


main()
