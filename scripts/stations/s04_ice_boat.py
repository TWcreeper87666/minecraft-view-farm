"""第 4 站：冰＋船＋地圖播影片。牆上每格一張靜止地圖；船速鎖定每影格剛好前進一張時，牆就變成影片。"""
import math, os
import bpy
import numpy as np
import clip, lib, song
from beat import b
from lib import rng

TITLE = "Ice Boat Video"
BARS = 4; DUR = b(BARS * 4)
GO, A, B = b(4), b(10), b(13)                 # 開始加速、完全鎖定每秒 30 格、開始減速（秒）
OUT = 12 if song.SHORTS else 0              # 直式看得窄：提早轉回正面、出口走廊加長，才讀得到下一站的牌子
LEAD = 480 if song.SHORTS else 400                               # 上一站的門一開始就看得到冰道
if song.SHORTS: GO, A, B = b(3.5), b(9), b(12)
NO_BLUR = (.9, DUR)                     # 遊戲沒有動態模糊：整段都不加，清楚全靠船速自己對上
LANE0, CX = 9, .5                        # 冰道起訖、兩格寬冰道的中心 x

STEADY = [(A, B)]                         # 每格剛好一張地圖，鏡頭平滑時不能動到

def ss(t, a, b):
    x = np.clip((t - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)

def speed(t):
    """和遊戲一樣：推力固定、阻力隨速度變大，所以起步慢、中段快、接近極速又變慢，先看得出是一張張地圖，再滑成影片"""
    top = 30 * (1 - np.exp(-(np.maximum(t - GO, 0) / 1.6)**2))
    v = 6.9 * (1 - ss(t, .8, 2.0)) + top     # 走到船邊停下，上船，再慢慢滑出去
    if song.SHORTS: return v + (30 - v) * ss(t, A - .5, A) - 21 * ss(t, B, B + .9)
    return v + (30 - v) * ss(t, A - .5, A) - 22 * ss(t, B, DUR + .1)

def travel(t):
    """積分車速；整體微調，讓鎖定的第一格正對某張地圖中央，之後每格剛好 +1"""
    d = np.linspace(0, DUR + .2, 11201); y = np.concatenate([[0], np.cumsum((speed(d)[1:] + speed(d)[:-1]) / 2 * np.diff(d))])
    ya = np.interp(A, d, y); goal = round(ya) + .5
    y = y + (goal - ya) * ss(d, .6, GO + .5)
    out = np.interp(t, d, y); k = (np.abs((t - A) * 30 - np.round((t - A) * 30)) < 1e-3) & (t >= A - 1e-6) & (t <= B + 1e-6); yb = goal + 30 * (B - A)
    out = np.where(t > B, out + yb - np.interp(B, d, y), out)
    return np.where(k, goal + np.round((t - A) * 30), out), goal

def motion(t):                           # y, x, z, 左右角, 上下角, 焦距
    if song.SHORTS: return (travel(t)[0], CX * ss(t, .2, 1.0) + .5 * ss(t, B, B + .5) - 1.0 * ss(t, DUR - .9, DUR), 2.6 - 1.1 * ss(t, 1.35, 2.2) + ss(t, B, B + 1.2), ss(t, b(4), b(7)) * 90 - ss(t, B - .4, B + .45) * 90,
        2 - 24 * ss(t, .5, 1.6) + 22 * ss(t, 2.1, 3.1) + 14 * ss(t, B + .2, B + 1.1), 20 - 6 * ss(t, 2.4, 4.2) + 6 * ss(t, B, B + 1.0))
    turn = ss(t, b(4), b(7)) * 90 - ss(t, B - .45, B + .85) * 90
    pitch = 2 - 24 * ss(t, .5, 1.6) + 22 * ss(t, 2.1, 3.1) + 11 * ss(t, B + .2, DUR - .1)
    return travel(t)[0], CX * ss(t, .2, 1.0) + .5 * ss(t, B, B + .5) - 1.0 * ss(t, DUR - .3, DUR), 2.6 - 1.1 * ss(t, 1.35, 2.2) + ss(t, B, DUR), turn, pitch, 20 - 6 * ss(t, 2.4, 4.2) + 5 * ss(t, B, DUR)

_y = float(travel(np.array([DUR]))[0][0]); LANE1 = int(_y) - 5 - OUT; EXIT = (0, LANE1 + 5 + OUT, 0, 0)       # 冰道長度由船實際跑多遠決定

def keys():                              # 平滑用的底稿：取樣自 motion，頭尾和鄰站接得起來
    K = [(0.0, (0, 0, 2.5), 0, 2)]
    for t in np.arange(.45, DUR - .15, .35): y, x, z, yaw, pi, _ = motion(np.array([t])); K.append((float(t), (float(x[0]), float(y[0]), float(z[0])), float(yaw[0]), float(pi[0])))
    return K

def shell(ctx):
    v = lib.Vox(3); R = v.r
    wall = lambda x, y, z: "dark_prismarine" if z % 7 == 0 else R.choice(["prismarine_bricks"] * 3 + ["packed_ice"])
    ice = lambda x, y, z: "blue_ice" if x in (0, 1) else "snow"
    v.room(-3, 3, 0, 6, 0, 7, wall, ice, "dark_prismarine", ends=(False, False))
    # 牆紋每 1 格重複，鎖定時牆才會看起來靜止
    side = lambda x, y, z: "dark_prismarine" if z in (0, 3) else "sea_lantern" if z == 4 else "prismarine_bricks"
    v.room(0, 6, 8, LANE1, 0, 5, side, ice, lambda x, y, z: "sea_lantern" if x == 3 else "dark_prismarine")
    v.fill(rng(2, 6), rng(8, LANE1), [0], "snow")
    v.fill(rng(-3, 3), [7], rng(0, 7), wall); v.door(rng(0, 2), 7, rng(0, 3), ice)
    v.door(rng(0, 2), LANE1 + 1, rng(0, 3), ice)
    v.room(-3, 3, LANE1 + 2, LANE1 + 4 + OUT, 0, 7, wall, ice, "dark_prismarine", ends=(True, False)); v.door(rng(0, 2), LANE1 + 1, rng(0, 4), ice)
    for y in (1, 5): v.fill([-3, 3], [y], rng(0, 7), lambda x, y, z: "sea_lantern" if z == 3 else "dark_prismarine")
    return v.build("s04_ice_boat_shell", ctx["coll"], ctx["root"])

def maps(ctx):
    """每格一張 128x128 靜止地圖，相鄰無縫、單排；內容 = 鏡頭經過它時 MV 的那一格"""
    n = LANE1 - LANE0 + 1; d = np.linspace(0, DUR, 33001); yc = LANE0 + np.arange(n) + .5
    tt = np.interp(yc, travel(d)[0], d) + np.maximum(yc - travel(np.array([DUR]))[0], 0) / 30
    k = np.round((ctx["mv"] + tt) * 30).astype(int)            # 鏡頭經過這張地圖的那一刻，MV 播到第幾格
    f = clip.frames(k[0] / 30, k[-1] - k[0] + 1, 30, 128, 128, "700:700:290:10")[k - k[0]]
    C, Rw = 16, math.ceil(n / 16); a = np.zeros((Rw * 128, C * 128, 3))
    for i in range(n):
        r, c = divmod(i, C); a[r * 128:r * 128 + 128, c * 128:c * 128 + 128] = np.round(f[i] * 20) / 20     # 地圖顏色有限
    mat = lib.image_material("MC_Maps", lib.new_image("map_frames", a), .75)
    V, UV = [], []; x = -.5 + .0625; e = 2e-4
    for i in range(n):
        y = LANE0 + i; r, c = divmod(i, C)
        V += [(x, y, 1), (x, y + 1, 1), (x, y + 1, 2), (x, y, 2)]
        UV += [((c + u) / C, (r + w) / Rw) for u, w in ((e, e), (1 - e, e), (1 - e, 1 - e), (e, 1 - e))]
    me = bpy.data.meshes.new("map_row"); me.from_pydata(V, [], np.arange(len(V)).reshape(-1, 4).tolist())
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(UV, np.float32).ravel()); me.materials.append(mat)
    lib.add_obj("map_row", me, ctx["coll"], ctx["root"])
    lib.add_obj("map_frames_back", lib.boxes_mesh("map_frames_back", [(-.5, LANE0, 1, x - .002, LANE0 + n, 2)], "MC_Boards"), ctx["coll"], ctx["root"])

def boat_mesh():
    """照遊戲船模型的尺寸做的木船（像素單位 /16），船頭朝 +Y"""
    im = bpy.data.images.load(os.path.join(lib.TEX, "entity__boat__spruce.png"), check_existing=True); im.pack()
    mat = lib.image_material("MC_Boat", im, emit=.05); V, F, UV = [], [], []
    def box(size, uv0, M):
        w, h, d = size; u0, v0 = uv0; X, Y, Z = w / 2, h / 2, d / 2
        for *c, u, v, a, b in (((-X, -Y, Z), (X, -Y, Z), (X, Y, Z), (-X, Y, Z), u0 + d, v0 + d, w, h),
                 ((X, -Y, -Z), (-X, -Y, -Z), (-X, Y, -Z), (X, Y, -Z), u0 + 2 * d + w, v0 + d, w, h),
                 ((-X, -Y, -Z), (-X, -Y, Z), (-X, Y, Z), (-X, Y, -Z), u0, v0 + d, d, h),
                 ((X, -Y, Z), (X, -Y, -Z), (X, Y, -Z), (X, Y, Z), u0 + d + w, v0 + d, d, h),
                 ((-X, Y, Z), (X, Y, Z), (X, Y, -Z), (-X, Y, -Z), u0 + d, v0, w, d),
                 ((-X, -Y, -Z), (X, -Y, -Z), (X, -Y, Z), (-X, -Y, Z), u0 + d + w, v0, w, d)):
            k = len(V); V.extend(tuple((M @ lib.Vector(p)) / 16) for p in c); F.append((k, k + 1, k + 2, k + 3))
            UV.extend(((u + (.02 if q in (0, 3) else a - .02)) / 128, 1 - (v + (b - .02 if q < 2 else .02)) / 64) for q in range(4))
    T, Q = lib.Matrix.Translation, lambda a, ax: lib.Matrix.Rotation(math.radians(a), 4, ax); up = Q(90, "X")
    box((28, 16, 3), (0, 0), T((0, 0, 1.5)) @ Q(90, "Z"))
    box((18, 6, 2), (0, 19), T((0, -15, 6)) @ up); box((16, 6, 2), (0, 27), T((0, 15, 6)) @ Q(180, "Z") @ up)
    box((28, 6, 2), (0, 35), T((9, 0, 6)) @ Q(90, "Z") @ up); box((28, 6, 2), (0, 43), T((-9, 0, 6)) @ Q(-90, "Z") @ up)
    me = bpy.data.meshes.new("boat"); me.from_pydata(V, [], F)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(UV, np.float32).ravel()); me.materials.append(mat)
    return me

def build(ctx):
    c, r, f, cam = ctx["coll"], ctx["root"], ctx["frames"], ctx["cam"]
    shell(ctx); maps(ctx); lib.sign(c, r, ctx["no"], TITLE, -1)
    # 船停在冰道口，鏡頭上船後一起走
    want, rest = np.minimum(cam[:, 1] + .45, LANE1 - 1), 10.2; y = np.where(want > rest + 4, want, rest + np.logaddexp(0, (want - rest) * 2.5) / 2.5)
    b = lib.add_obj("boat", boat_mesh(), c, r, (CX, rest, 0)); lib.bake(b, "location", 1, f, y)
    lib.light(c, r, "s4_corridor", "POINT", (0, 3, 6), 220, (.75, .92, 1))
    # 一條連續的長燈，亮度沿冰道完全一致（否則鎖定時牆會閃）
    lib.light(c, r, "s4_strip", "AREA", (3, (LANE1 + 9) / 2, 4.9), 47.4 * (LANE1 + 12), (.85, .96, 1), 2, LANE1 + 12, shadow=False)
