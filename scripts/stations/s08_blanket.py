"""物理模擬比較：同一條被子切成 2x2、4x4 … 32x32 格，每小節落下一條。"""
import math, os
import bpy
import numpy as np
from mathutils import Matrix
import cloth, lib
from beat import b
from kit import board, corridor, img
from lib import rng
from player import Player

TITLE = "Physics\nSimulation"
BARS = 8; DUR = b(BARS * 4); LEAD = 150
GRID = [2, 4, 8, 16, 32]; S, X0, Y0, DY = 3.0, -13.0, 14.5, 7.0     # 放大倍率、床頭 x、第一張床 y、間距
YEND = 56; EXIT = (0, YEND + 1, 0, 0)
DROP = [b(5 + 4 * i) for i in range(5)]   # 放手的時間；約 0.5 秒後落在身上

def keys():
    K = [(0.0, (0, -.7, 2.9), 0, 17), (1.0, (0, .1, 3.1), 0, 18), (1.7, (0, 4.2, 3.0), 0, 14), (b(5) - .1, (-.2, Y0 - 3.4, 5.4), 66, -14)]
    for i, t in enumerate(DROP): K.append((t + .55, (-.6 + .15 * i, Y0 + DY * i - 1.5, 6.6), 78, -18))
    return K + [(b(24.8), (-.2, Y0 + DY * 4 - .7, 6.4), 78, -18), (b(28), (.6, YEND - 7.0, 4.0), 14, -4), (b(30.8), (0, YEND - 1.5, 2.6), 0, 1)]

def build(ctx):
    c, r, f0 = ctx["coll"], ctx["root"], ctx["f0"]
    v = lib.Vox(41); wall = lambda x, y, z: "spruce_planks" if z < 3 else "white_powder" if z < 12 else "oak_planks"; fl = lambda x, y, z: "oak_planks" if (y // 2) % 2 else "birch_planks"
    corridor(v, lambda x, y, z: "spruce_planks", fl, "glowstone"); v.room(-14, 7, 8, YEND - 1, 0, 12, wall, fl, "spruce_planks")
    v.door(rng(-2, 2), 7, rng(0, 4), fl); v.door(rng(-2, 2), YEND, rng(0, 4), fl)
    for i in range(6): v.fill([-14], [round(Y0 + DY * (i - .5))], rng(0, 12), lambda x, y, z: "glowstone" if z == 6 else "oak_log")
    yc = [round(Y0 + DY * i) for i in range(5)]                                       # 每張床：地毯、木桶床頭櫃
    for y in yc:
        v.fill(rng(-12, -5), rng(y - 3, y + 2), [-1], lambda x, y_, z, y=y: "white_wool" if x in (-12, -5) or y_ in (y - 3, y + 2) else "blue_wool")
    for i in range(6): v.fill([-13], [round(Y0 + DY * (i - .5))], [0], "barrel")
    shelf = lambda x, y, z: "spruce_planks" if z == 4 else "bookshelf"
    v.fill(rng(-13, -6), [YEND - 1], rng(0, 4), shelf); v.fill([4, 5, 6, 7], [YEND - 1], rng(0, 4), shelf)
    v.build("s08_blanket_shell", c, r)
    # 床（貼圖用遊戲的紅床，但拿掉原本印在上面的被子）
    lib.image_material("MC_Bed", img("entity__bed__red"), emit=.06); red = np.empty(64 * 64 * 4, np.float32); img("entity__bed__red").pixels.foreach_get(red); red = red.reshape(64, 64, 4)[::-1]
    q = np.concatenate([red[14:22, 2:26, :3], red[28:44, 2:26, :3]], 0); mq = lib.image_material("MC_Quilt", lib.new_image("quilt", q[::-1]), emit=.08)
    mat = bpy.data.materials["MC_Bed"]; V, F, UV = [], [], []
    def quad(p, u0, v0, u1, v1):
        k = len(V); V.extend(p); F.append((k, k + 1, k + 2, k + 3)); UV.extend([(u / 64, 1 - w / 64) for u, w in ((u0, v1), (u1, v1), (u1, v0), (u0, v0))])
    z1, z2 = 3 / 16, 9 / 16
    for x in (0, 1): quad([(x, -.5, z2), (x + 1, -.5, z2), (x + 1, .5, z2), (x, .5, z2)], 9, 4, 19, 8)                         # 白床墊
    quad([(.05, -.42, z2 + .004), (.5, -.42, z2 + .004), (.5, .42, z2 + .004), (.05, .42, z2 + .004)], 8, 7, 20, 13)            # 枕頭
    for y, s in ((-.5, 1), (.5, -1)):
        for x in (0, 1):
            a, e = (x, x + 1) if s > 0 else (x + 1, x); quad([(a, y, z1), (e, y, z1), (e, y, z2 - .19), (a, y, z2 - .19)], 28, 30, 44, 33); quad([(a, y, z2 - .19), (e, y, z2 - .19), (e, y, z2), (a, y, z2)], 9, 4, 19, 7)
    for x, s in ((0, -1), (2, 1)):
        a, e = (-.5, .5) if s > 0 else (.5, -.5); quad([(x, a, z1), (x, e, z1), (x, e, z2 - .19), (x, a, z2 - .19)], 28, 30, 44, 33); quad([(x, a, z2 - .19), (x, e, z2 - .19), (x, e, z2), (x, a, z2)], 9, 4, 19, 7)
    d = 3 / 16
    for x in (0, 2 - d):
        for y in (-.5, .5 - d):
            for p in ([(x, y), (x + d, y)], [(x + d, y), (x + d, y + d)], [(x + d, y + d), (x, y + d)], [(x, y + d), (x, y)]): quad([(*p[0], 0), (*p[1], 0), (*p[1], z1), (*p[0], z1)], 50, 3, 53, 6)
    bed = bpy.data.meshes.new("bed"); bed.from_pydata(V, [], F); bed.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(UV, np.float32).ravel()); bed.materials.append(mat)
    fr = ctx["frames"]; t = (fr - f0) / 30
    for i, n in enumerate(GRID):
        g = lib.add_obj(f"bed_root_{i}", None, c, r, (X0, Y0 + DY * i, 0)); g.scale = (S,) * 3; lib.add_obj(f"bed_{i}", bed, c, g)
        p = Player(ctx, (0, 0, 0), f"sleeper{i}"); p.P.parent = g; p.P.rotation_euler = (0, 0, 0)
        p.P.matrix_basis = Matrix(((0, 0, -1, 1.93), (1, 0, 0, 0), (0, -1, 0, cloth.Z + .118), (0, 0, 0, 1))); p.pose(t + i); T_ = (fr - f0 - round(DROP[i] * 30)) / 30          # 躺著亂踢，被子軟了才睡著
        for k, a_ in cloth.moves(n, np.minimum(T_, (cloth.FRAMES - 1) / 30)).items():
            q_ = getattr(p, k)
            for x in range(3): lib.bake(q_, "rotation_euler", x, fr, a_ * ((k == "head" and x == 2) - (k != "head" and x == 0)))
        path = os.path.join(lib.GEN, f"quilt_{n}{'' if p.slim else '_wide'}.pc2"); m = n + 1; a = np.fromfile(path, "<f4", offset=32).reshape(-1, m * m, 3)     # 由 scripts/sim_quilts.py 算好
        me = bpy.data.meshes.new(f"quilt_{n}"); me.from_pydata(a[0].tolist(), [], cloth.tris(n).tolist()); me.materials.append(mq)
        uv = np.array([(y / n, 1 - x / n) for x in range(m) for y in range(m)], np.float32); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li); me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv[li].ravel())
        o = lib.add_obj(f"quilt_{n}", me, c, g); mc = o.modifiers.new("cache", "MESH_CACHE"); mc.cache_format = "PC2"; mc.filepath = "//" + os.path.relpath(path, os.path.dirname(lib.song.BLEND)).replace("\\", "/"); mc.interpolation = "LINEAR"; mc.frame_start = f0 + round(DROP[i] * 30)
        so = o.modifiers.new("thick", "SOLIDIFY"); so.thickness = .022; so.offset = 0
        board(ctx, f"grid_{n}", f"{n}×{n}", .11, (X0 - .3, Y0 + DY * i, 6.85), rot=(0, 0, math.radians(90)))
    lib.sign(c, r, ctx["no"], TITLE, 7)
    lib.light(c, r, "s8_corridor", "POINT", (0, 3, 6), 260, (1, .85, .65))
    lib.light(c, r, "s8_hall", "AREA", (1, 32, 12.3), 4300, (1, .93, .82), 7, 46, rot=(0, math.radians(-25), 0)); lib.light(c, r, "s8_fill", "AREA", (4, 32, 8), 700, (.8, .88, 1), 8, 46, rot=(0, math.radians(60), 0), shadow=False)
