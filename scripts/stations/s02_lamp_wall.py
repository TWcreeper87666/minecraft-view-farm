"""第 2 站：用不同方塊播影片。同一段畫面逐級換成更大、更細的方塊牆，最後鏡頭直接穿過牆（像旁觀者模式），牆不做任何特效。"""
import math
import bpy
import numpy as np
import clip, lib, song
from beat import b as B_
from lib import rng
from stations.s01_sand_spiral import attr, cmp, instances

TITLE = "Video in\nBlocks"
BARS = 4; DUR = B_(BARS * 4); LEAD = 110 if song.SHORTS else 145      # 鏡頭低頭看地板、看不到出口的那一刻才換上（再早會從天空看到這站的外牆）
EXIT = (0, 56, 13, 0)
WY, ZC, STEP = 55, 15.5, 2               # 牆背面 y、牆中心 z、每 2 格換一張（15 fps）
T0 = .8
# (名稱, 寬, 高, 方塊邊長, 開始秒, 種類)
STAGES = [("Redstone Lamps", 32, 18, .75, T0, "lamp"), ("Redstone Lamps", 64, 36, .5, B_(4), "lamp"), ("Redstone Lamps", 128, 72, .3, B_(6), "lamp"),
          ("Shulker Boxes", 128, 72, .34, B_(8), "shulker"), ("All Blocks", 256, 144, .1875, B_(10), "full")]
OPEN = (12, 12.5, 13)                    # 牆分三下打開（拍）
CROP = "920:518:180:20"
if song.SHORTS:                          # 直式的牆
    BARS = 4; DUR = B_(BARS * 4); CROP = "388:690:420:0"; OPEN = (12, 12.5, 13)
    STAGES = [("Redstone Lamps", 18, 32, .66, T0, "lamp"), ("Redstone Lamps", 36, 64, .36, B_(3.5), "lamp"), ("Redstone Lamps", 72, 128, .2, B_(5.5), "lamp"), ("Shulker Boxes", 72, 128, .21, B_(7.5), "shulker"), ("All Blocks", 144, 256, .11, B_(9.5), "full")]
NO_BLUR = [t for st in STAGES[1:] for t in (st[4], st[4])]   # 換牆那一格不模糊，否則新舊兩面會疊影

def keys():
    if song.SHORTS: return [(0.0, (0, -.4, 2.5), 0, 14), (.7, (0, 2.6, 2.6), 0, 14), (1.2, (0, 8.0, 2.7), 0, 15), (1.8, (0, 18.6, 7.4), 0, 11), (2.6, (0, 31.0, 13.8), 0, 3), (3.6, (0, 36.5, 15.2), 0, 0), (5.0, (0, 38.8, 15.5), 0, 0), (6.3, (0, 40.5, 15.5), 0, 0), (7.2, (0, 45.0, 15.7), 0, 2), (8.0, (0, 52.0, 15.6), 0, 7)]
    return [(0.0, (0, -.4, 2.5), 0, 12), (0.9, (0, 2.7, 2.6), 0, 13), (1.6, (0, 8.6, 3.3), 0, 11),
            (2.4, (0, 19.0, 10.0), 0, 5), (3.7, (0, 25.2, 13.6), 0, 2), (5.2, (0, 30.0, 15.0), 0, 0),
            (6.4, (0, 35.5, 15.5), 0, 0), (7.2, (0, 41.0, 15.7), 0, 2), (8.0, (0, 50.0, 15.6), 0, 7)]

def shell(ctx):
    v = lib.Vox(2); R = v.r
    wall = lambda x, y, z: "polished_blackstone" if z % 8 == 0 else R.choice(["blackstone_bricks"] * 3 + ["deepslate_bricks"] * 3 + ["polished_deepslate"])
    floor = lambda x, y, z: "deepslate_tiles" if (x // 2 + y // 2) % 2 else "polished_deepslate"
    v.room(-3, 3, 0, 8, 0, 7, wall, floor, "deepslate_tiles", ends=(False, False))
    v.room(-27, 27, 10, 54, 0, 31, wall, floor, "deepslate_tiles")
    v.door(rng(-2, 2), 9, rng(0, 4), floor); v.door(rng(-2, 2), 55, rng(13, 17), "polished_blackstone")
    for y in (14, 23, 32, 41, 50):
        for x in (-27, 27):
            v.fill([x], [y], rng(0, 31), lambda x, y, z: "shroomlight" if z % 16 == 12 else "polished_blackstone")
    for x in (-11, 11) if song.SHORTS else (-21, 21):                                                          # 正面牆的燈柱：嵌在牆裡，後面的大牆出現時會蓋住
        v.fill([x], [55], rng(0, 31), lambda x, y, z: "shroomlight" if z % 16 == 12 else "gilded" if z % 16 in (11, 13) else "polished_deepslate")
    for y in (1, 6):
        v.fill([-3, 3], [y], rng(0, 7), lambda x, y, z: "glowstone" if z == 3 else "polished_blackstone")
    return v.build("s02_lamp_wall_shell", ctx["coll"], ctx["root"])

def wall_tiles(kind, big, w, h):
    a = clip.shrink(big, w, h); T = lib.TILE
    if kind == "lamp":
        on = clip.two_tone(a); return np.where(on, T["redstone_lamp_on"], T["redstone_lamp"]), on.mean((1, 2))
    a = np.clip((a - .02) * 1.12, 0, 1)
    if kind == "shulker":
        a = clip.dither(a, .11)
        names = lib.SHULKER; cols = [lib.tile_mean(n) for n in names]
    else:
        a = clip.dither(a, .05); names = list(lib.PALETTE); cols = list(lib.PALETTE.values())
    return np.array([T[n] for n in names])[clip.nearest(a, cols)], a.mean((1, 2, 3))

def walls(ctx):
    c, r = ctx["coll"], ctx["root"]; f0 = ctx["f0"]; total = math.ceil((DUR - T0 + 1) * lib.FPS / STEP)
    big = clip.frames(ctx["mv"] + T0, total, lib.FPS // STEP, *STAGES[-1][1:3], CROP)
    ekf, eva = [], []
    for i, (name, w, h, s, t, kind) in enumerate(STAGES):
        a = f0 + round(t * lib.FPS); b = f0 + round((STAGES[i + 1][4] if i + 1 < len(STAGES) else DUR + 1.5) * lib.FPS)
        j = (a - f0 - round(T0 * lib.FPS)) // STEP; n = min(total - j, math.ceil((b - a) / STEP))
        tl, lum = wall_tiles(kind, big[j:j + n], w, h)
        img = lib.new_image(f"wall_{i + 1}", np.stack([(tl % 256) / 255, (tl // 256) / 255, tl * 0.], -1).reshape(n * h, w, 3), noncolor=True)
        ix, iz = np.meshgrid(np.arange(w), np.arange(h)); ix, iz = ix.ravel(), iz.ravel()
        X, Z = (ix - (w - 1) / 2) * s, ZC + (iz - h / 2) * s
        o = lib.points(f"wall_{i + 1}_{kind}", np.stack([X, np.full(w * h, WY - s / 2 - .02), Z], 1), c, r, u=(ix + .5) / w, v=iz + .5)
        lib.show(o, a if i else f0 - 60, b)
        nt, geo, out = lib.geo_nodes(o, f"GN_Wall{i + 1}")
        fr = nt.add("GeometryNodeInputSceneTime").outputs["Frame"]
        fi = nt.math("MINIMUM", nt.math("MAXIMUM", nt.math("FLOOR", nt.math("DIVIDE", nt.math("SUBTRACT", nt.math("FLOOR", nt.math("ADD", fr, .5)), a), STEP)), 0), n - 1)
        uv = nt.add("ShaderNodeCombineXYZ", {0: attr(nt, "u"), 1: nt.math("DIVIDE", nt.math("ADD", nt.math("MULTIPLY", fi, h), attr(nt, "v")), n * h)}).outputs[0]
        tx = nt.add("ShaderNodeSeparateXYZ", {0: nt.add("GeometryNodeImageTexture", {"Image": img, "Vector": uv}, interpolation="Closest", extension="EXTEND").outputs[0]})
        tile = nt.math("ROUND", nt.math("ADD", nt.math("MULTIPLY", tx.outputs[0], 255), nt.math("MULTIPLY", nt.math("ROUND", nt.math("MULTIPLY", tx.outputs[1], 255)), 256)))
        glow = nt.math("MULTIPLY", nt.math("COMPARE", tile, lib.TILE["redstone_lamp_on"], .5), 1.5) if kind == "lamp" else .8
        for k, val in (("tile", tile), ("glow", glow)):
            geo = nt.add("GeometryNodeStoreNamedAttribute", {"Geometry": geo, "Name": k, "Value": val}, data_type="FLOAT", domain="POINT").outputs[0]
        if kind == "full":                                  # 最後整面牆從中間分兩半，分三下推開（活塞的節奏）
            t = (ctx["frames"] - f0) / 30; k = sum(np.clip((t - B_(q)) / .1, 0, 1) for q in OPEN) * 1.05
            sl = nt.add("ShaderNodeValue"); sl.name = "slide"; lib.bake(nt.t, 'nodes["slide"].outputs[0].default_value', 0, ctx["frames"], k)
            sg = nt.math("SUBTRACT", nt.math("MULTIPLY", nt.math("GREATER_THAN", attr(nt, "u"), .5), 2), 1)
            geo = nt.add("GeometryNodeSetPosition", {"Geometry": geo, "Offset": nt.add("ShaderNodeCombineXYZ", {0: nt.math("MULTIPLY", sg, sl.outputs[0])}).outputs[0]}).outputs[0]
        instances(nt, ctx, geo, out, lib.cube_mesh(), None, scale=s)
        # 計數器
        px, z_ = (.055, 5.4) if song.SHORTS else ((.1, .1, .1, .085, .06)[i], (6, 3.9, 2.4, 4, 6.4)[i])
        if song.SHORTS:                                     # 直式放不下一整行，名稱另外一行
            up = lib.text(c, r, f"count_name_{i + 1}", name, px, (0, WY - 2.5, z_ + 1.1)); hw = up.dimensions.x / 2 + .4
            for q in (up, lib.add_obj(f"count_name_board_{i + 1}", lib.boxes_mesh(f"count_name_board_{i + 1}", [(-hw, .12, -.1, hw, .3, 1.0)], "MC_TextShadow"), c, r, up.location)): lib.show(q, a if i else f0 - 60, min(b, f0 + round(B_(OPEN[0]) * 30)))
        tx = lib.text(c, r, f"count_{i + 1}", f"{w}x{h}={w * h:,} blocks" if song.SHORTS else f"{name} {w}x{h}={w * h:,} blocks", px, (0, WY - 2.5, z_))
        bw, bh = tx.dimensions.x / 2 + .4, tx.dimensions.z
        bd = lib.add_obj(f"count_board_{i + 1}", lib.boxes_mesh(f"count_board_{i + 1}", [(-bw, .12, -.35, bw, .3, bh + .35)], "MC_TextShadow"), c, r, tx.location)
        for q in (tx, bd): lib.show(q, a if i else f0 - 60, min(b, f0 + round(B_(OPEN[0]) * 30)))
        ekf += list(a + np.arange(n) * STEP); eva += list((900 if kind == "lamp" else 1500) + (12000 if kind == "lamp" else 9000) * lum)
    L = lib.light(c, r, "s2_wall_glow", "AREA", (0, WY - 1.2, ZC), 1000, (1, .8, .62), 40, 24, rot=(math.radians(-90), 0, 0))
    lib.bake(L.data, "energy", 0, ekf, eva)

def build(ctx):
    shell(ctx); walls(ctx)
    lib.sign(ctx["coll"], ctx["root"], ctx["no"], TITLE, 9)
    A = (ctx["coll"], ctx["root"])
    lib.light(*A, "s2_corridor", "POINT", (0, 4, 6), 260, (1, .75, .45))
    lib.light(*A, "s2_hall", "AREA", (0, 30, 30), 5200, (.62, .7, 1), 30, shadow=False)
    for x in (-24, 24):
        for z in (6, 20): lib.light(*A, f"s2_wash_{x}_{z}", "POINT", (x, 49, z), 480, (1, .7, .42), shadow=False)
