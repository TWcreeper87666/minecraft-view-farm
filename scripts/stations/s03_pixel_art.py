"""開場站：圖片貼成像素畫。整面牆是指令一瞬間生成的，玩家只挖掉幾塊再補回去，假裝是自己蓋的。"""
import math
import bpy
import numpy as np
import clip, lib, song
from beat import b as B_
from lib import rng
from player import Player, once
from stations.s01_sand_spiral import attr, cmp, debris, instances

TITLE = "Pixel Art"
BARS = 4; b = lambda n: B_(n, True); DUR = b(BARS * 4)
EXIT = (12, 39, 0, 0)
W, H, X0, Z0, WY = 32, 24, -24, 1, 37    # 圖寬、高、左下角、所在 y
T_GEN = b(2)                              # 指令執行的時間；整面約 0.4 秒長完
# 挖掉的方塊 (欄, 列, 挖掉秒, 補回秒)，都在玩家伸手可及的地方
HOLES = [(27, 1, b(5), b(12)), (28, 1, b(6), b(11)), (27, 2, b(7), b(10)), (28, 2, b(8), b(9))]   # 都在拍子上
CROP, SEE, H_ROOM = "920:690:180:0", 6.0, 28      # 裁切、拼哪一秒的畫面、房間高度
if song.SHORTS:                          # 直式的圖；3 小節
    BARS = 3; DUR = b(BARS * 4); T_GEN = b(3); HOLES = [(c, r, b(p), b(q)) for (c, r, *_), p, q in zip(HOLES, (6, 6.5, 7, 7.5), (9.5, 9, 8.5, 8))]
    W, H, X0, CROP, SEE, H_ROOM = 21, 28, -13, "516:690:265:0", 6.46, 32; HOLES = [(c - 11, *q) for c, *q in HOLES]
PX, PY = X0 + HOLES[1][0] + .1, WY - 1.7             # 玩家站的位置

def keys():
    if song.SHORTS: return [(0.0, (0, -3.0, 2.5), 0, 13), (.7, (0, 1.2, 2.7), 0, 16), (1.5, (-.3, 6.6, 2.9), 1, 18), (2.0, (-.9, 10.0, 3.5), 2, 18), (2.8, (-1.6, 14.6, 8.2), 1, 13), (3.6, (2.4, 20.0, 6.6), -4, -1),
        (4.4, (4.9, 24.0, 4.1), -8, -1), (5.1, (7.4, 25.6, 3.5), -13, 1), (5.8, (10.8, 29.6, 3.0), -7, 5), (6.15, (11.8, 33.6, 2.7), 0, 4), (6.5, (12, 37.6, 2.6), 0, 4)]
    return [(0.0, (0, -6.8, 2.4), 0, 10), (1.2, (0, -1.0, 2.6), 0, 13), (2.0, (0, 7.6, 2.8), 2, 8), (2.7, (-1.5, 13.0, 6.0), 14, 9), (3.6, (-1.0, 17.0, 7.6), 16, 6),
            (4.8, (2.2, 23.0, 5.0), 3, -3), (6.4, (5.0, 28.2, 3.4), 7, -4), (7.4, (6.8, 30.4, 2.9), 20, -2),
            (8.0, (7.6, 31.4, 2.8), 14, -1), (8.8, (10.9, 34.8, 2.7), 0, 1), (9.45, (12, 38.4, 2.6), 0, 4)]

def shell(ctx):
    v = lib.Vox(4); R = v.r
    wall = lambda x, y, z: "polished_andesite" if z % 9 == 0 else R.choice(["stone_bricks"] * 7 + ["cracked_stone_bricks", "mossy_stone_bricks"])
    floor = lambda x, y, z: "spruce_planks" if (x // 2 + y // 2) % 2 else "dark_oak_planks"
    v.room(-3, 3, -9, 7, 0, 7, wall, floor, "spruce_planks", ends=(True, False))
    v.room(-28, 17, 9, 37, 0, H_ROOM, wall, floor, "spruce_planks")
    v.door(rng(-2, 2), 8, rng(0, 4), floor); v.door(rng(10, 14), 38, rng(0, 4), floor)
    v.fill(rng(X0 - 1, X0 + W), [WY], [0, Z0 + H], "spruce_log"); v.fill([X0 - 1, X0 + W], [WY], rng(0, Z0 + H), "spruce_log")
    for y in (12, 20, 28):
        for x in (-28, 17): v.fill([x], [y], rng(0, H_ROOM), lambda x, y, z: "glowstone" if z in (5, 14, 23) else "spruce_log")
    for y in (-4, 1, 6): v.fill([-3, 3], [y], rng(0, 7), lambda x, y, z: "glowstone" if z == 3 else "spruce_log")
    return v.build("s03_pixel_art_shell", ctx["coll"], ctx["root"])

def picture(ctx):
    a = clip.shrink(clip.frames(ctx["mv"] + SEE, 1, 30, W * 16, H * 16, CROP), W, H)
    names = [n for n in lib.PALETTE if n.endswith(("_concrete", "_powder", "_wool", "terracotta")) or n in ("clay", "snow")]   # 只用素色方塊
    p = clip.nearest(np.clip((a - .5) * 1.12 + .52, 0, 1), [lib.PALETTE[n] for n in names])[0]
    f = lambda t: ctx["f0"] + t * lib.FPS
    ix, iz = np.meshgrid(np.arange(W), np.arange(H)); ix, iz = ix.ravel(), iz.ravel()
    tile = np.array([lib.TILE[names[k]] for k in p.ravel()])
    br, pl = np.full(W * H, 1e6), np.full(W * H, 1e6); ev = []
    for c, r, b, q in HOLES:
        k = r * W + c; br[k], pl[k] = f(b), f(q); ev.append(((X0 + c, WY + .2, Z0 + r), b * 20, tile[k]))
    o = lib.points("pixel_art", np.stack([X0 + ix, np.full(W * H, WY + .5), Z0 + iz], 1), ctx["coll"], ctx["root"], tile=tile,
                   glow=np.full(W * H, .22), gen=f(T_GEN) + np.floor(iz / 2), br=br, pl=pl)
    nt, geo, out = lib.geo_nodes(o, "GN_PixelArt"); fr = nt.math("FLOOR", nt.math("ADD", nt.add("GeometryNodeInputSceneTime").outputs["Frame"], .5))
    B = lambda op, a, b: nt.add("FunctionNodeBooleanMath", {0: a, 1: b}, operation=op).outputs[0]
    there = B("OR", cmp(nt, "LESS_THAN", fr, attr(nt, "br")), cmp(nt, "GREATER_EQUAL", fr, attr(nt, "pl")))
    instances(nt, ctx, geo, out, lib.cube_mesh(), B("AND", cmp(nt, "GREATER_EQUAL", fr, attr(nt, "gen")), there))
    ctx["ticks"] = (ctx["frames"] - ctx["f0"]) / lib.FPS * 20
    debris(ctx, "dig_chips", ev, 16, lib.cube_mesh(), .1, 12, .06, .15, 0)
    return tile

def player(ctx, tile):
    """創造模式空手：每挖一塊揮一下（方塊立刻消失），每放一塊揮一下"""
    t = (ctx["frames"] - ctx["f0"]) / lib.FPS; p = Player(ctx, (PX, PY, 0)); sw = np.zeros(len(t))
    ev = sorted([(h[2], h) for h in HOLES] + [(h[3], h) for h in HOLES], key=lambda e: e[0])
    for a, _ in ev: sw = np.maximum(sw, once((t - a) * 20))
    kt, yaw, pit = [ev[0][0] - 1.2], [0], [-.3]
    for a, h in ev:
        yw = math.atan2(PX - (X0 + h[0]), WY - PY); pt = -math.atan2(Z0 + h[1] + .5 - 1.62, WY - PY); kt += [a - .22, a - .04]; yaw += [yaw[-1], yw]; pit += [pit[-1], pt]
    p.pose(t, np.interp(t, kt, pit), np.interp(t, kt, yaw), sw, holding=(t > max(h[2] for h in HOLES) + .2) * 1.)
    q = sorted(HOLES, key=lambda h: h[3]); a = max(h[2] for h in HOLES) + .2                    # 補的時候手上拿著要放的那一塊
    for i, h in enumerate(q):
        n = lib.TILES[int(tile[h[1] * W + h[0]])]; e = h[3] + .25 if i + 1 < len(q) else DUR + 1
        p.hold(lib.cube_mesh("held_" + n, (n, n, n)), (75, 45, 0), (0, 2.5, 0), .375, ctx["f0"] + round(a * 30), ctx["f0"] + round(e * 30)); a = e

def label(ctx, name, s, px, loc, a, b):
    c, r = ctx["coll"], ctx["root"]; tx = lib.text(c, r, name, s, px, loc); w, h = tx.dimensions.x / 2 + px * 5, tx.dimensions.z
    bd = lib.add_obj(name + "_board", lib.boxes_mesh(name + "_board", [(-w, px * 1.5, -px * 4, w, px * 3, h + px * 4)], "MC_TextShadow"), c, r, loc)
    for o in (tx, bd): lib.show(o, ctx["f0"] + round(a * 30) if a else ctx["f0"] - 60, ctx["f0"] + round(b * 30))

def build(ctx):
    shell(ctx); player(ctx, picture(ctx)); c, r = ctx["coll"], ctx["root"]
    lib.sign(c, r, ctx["no"], TITLE, 8)
    mid = X0 + W / 2 - .5
    label(ctx, "cmd_1", "/function test:" + song.NAME, .08 if song.SHORTS else .11, (mid, WY - .6, 12), 0, T_GEN)
    lib.light(c, r, "s3_corridor", "POINT", (0, 3, 6), 300, (1, .82, .58)); lib.light(c, r, "s3_c0", "POINT", (0, -5, 6), 200, (1, .82, .58))
    lib.light(c, r, "s3_front", "AREA", (-6, 16, 25), 5200, (1, .95, .88), 22, 8, rot=(math.radians(55), 0, 0))
    lib.light(c, r, "s3_fill", "AREA", (-5, 22, 28), 1800, (.85, .92, 1), 30, shadow=False)
