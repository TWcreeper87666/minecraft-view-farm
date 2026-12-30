"""第 1 站：沙子螺旋墜落拼圖片。告示牌貼在前一塊沙側面、撐住下一塊沙，敲掉最低一塊後依序斷開。
落下照遊戲公式（每秒 20 刻，見 sand_plan.py），沙子只垂直掉。"""
import math, os
import bpy
import numpy as np
import clip, lib, song
from beat import b
from player import item_mesh
from lib import rng
from sand_plan import four_arm, fall_ticks

TITLE = "Falling Sand Art"
BARS = 6; DUR = b(BARS * 4)
LEAD = 420                               # 上一站的門洞一開始就看得到這裡
EXIT = (11.5, 46.5, 12, -90)
N, X0, Y0 = 24, -12, 15                 # 圖片邊長、左下角方塊座標
T_HIT, T_REAL, T_DONE = b(4), 1.2, b(17)   # 敲掉告示牌的時間、原速多久、全部落地的時間（秒）
CROP = "620:620:390:10"                  # 依 MV 當下那一格的人物位置裁切
T_SEE = T_DONE                           # 拼 MV 的哪一刻
LONG = 0                                 # 大廳加長幾格
if song.SHORTS:                          # 圖加大才認得出臉；落下的速度要和長版差不多，不可壓縮
    BARS = 5; DUR = b(BARS * 4); N, X0, Y0, LONG = 28, -14, 17, 8; EXIT = (11.5, 46.5 + LONG, 12, -90)
    T_HIT, T_REAL, T_DONE = 0, 0, b(13.5); T_SEE, CROP = 2.92, "690:690:290:0"      # 鏡頭一到門口就打掉
SANDS = [c + "_powder" for c in lib.COLORS] + ["sand", "red_sand"]

def picture(n, shot, crop=CROP):
    """真實畫面縮成 n x n，換成最接近的沙子／混凝土粉末；第 0 列在下"""
    a = clip.shrink(clip.frames(shot, 1, 30, n * 16, n * 16, crop), n, n); g = a.mean(-1, keepdims=True)
    if song.SHORTS: lo, hi = np.percentile(g, (3, 97)); a = np.clip((a - lo) / (hi - lo) + .02, 0, 1)      # 不加飽和度，膚色才不會變紅
    else: a = np.clip((g + (a - g) * 1.35 - .5) * 1.25 + .53, 0, 1)
    return clip.nearest(a, [lib.tile_mean(lib.BLOCKS[b][0]) for b in SANDS])[0]

def keys():
    if song.SHORTS: return [(0.0, (0, 0, 2.5), 0, 5), (.95, (0, 7.6, 2.7), 0, 3), (1.6, (-.6, 13.6, 3.2), 0, 8), (2.4, (-.8, 15.6, 4.6), 0, 26), (3.4, (-.8, 14.8, 8.5), 0, 36), (4.5, (-.7, 13.8, 16), 0, 4), (5.5, (-.6, 13.5, 23.5), 0, -42), (6.3, (-.5, 13.8, 27.5), 0, -60),
        (7.45, (-.5, 14.2, 28), 0, -61), (8.1, (.8, 21.5, 26), -5, -50), (8.7, (3.0, 32, 21), -20, -28), (9.25, (5.8, 42.6, 16.6), -44, -8), (9.7, (8.1, 48.3, 14.9), -72, 6)]
    return [(0.0, (0, 0, 2.5), 0, 5), (1.1, (0, 7.4, 2.7), 0, 2), (2.1, (-.5, 15.2, 3.2), 0, -2), (3.1, (-.5, 17.0, 4.2), 0, 16),
            (4.1, (-.5, 16.4, 6.6), 0, 46), (5.3, (-.5, 13.4, 11.2), 0, 34), (6.6, (-.5, 10.8, 17.0), 0, -22),
            (7.5, (-.5, 10.4, 20.0), 0, -53), (9.1, (-.4, 12.0, 20.2), 0, -55), (10.7, (3.2, 25.0, 18.2), -14, -32), (11.5, (5.6, 34.6, 16.2), -40, -10), (12.05, (8.1, 40.4, 14.9), -66, 2)]

def lens():
    if song.SHORTS: return [(0, 20), (.3, 20), (1.0, 27), (1.7, 26), (2.8, 20), (5.2, 16), (7.6, 16), (9.0, 20)]
    return [(0, 20), (1.4, 20), (2.3, 32), (3.0, 31), (3.8, 18), (9, 19), (10.5, 20)]

def ticks(ctx):
    """影格 -> 遊戲刻：先原速，再平順加速，讓最後一塊準時落地"""
    s = four_arm(N); end = max(2 * (k + 1) + fall_ticks(1 + k) for k in s.values()) / 20
    t = (ctx["frames"] - ctx["f0"]) / lib.FPS - T_HIT; rest = T_DONE - T_HIT - T_REAL; need = end - T_REAL; ramp = .8
    if song.SHORTS: return np.cumsum(np.where(t < 0, 0, 1 + 2 * (end / rest - 1) * np.clip(t / rest, 0, 1))) / lib.FPS * 20      # 從原速開始，全程慢慢變快
    top = (need - ramp / 2) / (rest - ramp / 2)
    rate = np.where(t < 0, 0, np.where(t < T_REAL, 1, 1 + (top - 1) * np.clip((t - T_REAL) / ramp, 0, 1)))
    return np.cumsum(rate) / lib.FPS * 20

def shell(ctx):
    v = lib.Vox(1)
    wall = lambda x, y, z: "spruce_log" if z in (0, 11, 25) else "dark_oak_planks"
    floor = lambda x, y, z: "polished_andesite" if (x + y) % 2 else "stone_bricks"
    v.room(-3, 3, 0, 7, 0, 7, wall, floor, "dark_oak_planks", ends=(False, False))
    v.room(-17, 16, 9, 41 + LONG, 0, 25, wall, floor, None)
    v.room(5, 11, 43 + LONG, 49 + LONG, 12, 19, wall, floor, "dark_oak_planks", ends=(False, True), sides=(True, False))
    ins = lambda x, y, m=0: X0 - m <= x < X0 + N + m and Y0 - m <= y < Y0 + N + m
    v.fill(rng(-17, 16), rng(9, 41 + LONG), [0], lambda x, y, z: None if ins(x, y) else "polished_blackstone" if ins(x, y, 1) else floor(x, y, z))
    for y in rng(9, 41 + LONG)[::8]:
        for x in (-17, 16):
            v.fill([x], [y], rng(1, 25), lambda x, y, z: "shroomlight" if z in (6, 16) else "spruce_log")
    for y in (1, 6):
        v.fill([-3, 3], [y], rng(0, 7), lambda x, y, z: "shroomlight" if z == 3 else "spruce_log")
    v.door(rng(-2, 2), 8, rng(0, 4), floor); v.door(rng(6, 10), 42 + LONG, rng(12, 16), floor)
    v.fill([5], [49 + LONG], rng(12, 19), lambda x, y, z: "shroomlight" if z == 15 else "spruce_log")
    return v.build("s01_sand_spiral_shell", ctx["coll"], ctx["root"])

def tex_image(name):
    im = bpy.data.images.load(os.path.join(lib.TEX, name + ".png"), check_existing=True); im.pack(); return im

def sign_mesh(name, dy, dz, post=False):
    """遊戲的告示牌模型：木板 24x12x2 像素、柱子 2x14x2，再縮成 2/3；用遊戲的 64x32 貼圖，正面朝 -Y"""
    V, F, UV = [], [], []; s = 1 / 24
    def box(u, v, w, h, d, z):                             # z：底部高度（像素）
        x, y = w / 2, d / 2
        for c, fu, fv, a, b in ((((-x, -y), (x, -y)), u + d, v + d, w, h), (((x, y), (-x, y)), u + 2 * d + w, v + d, w, h),
                                (((-x, y), (-x, -y)), u, v + d, d, h), (((x, -y), (x, y)), u + d + w, v + d, d, h)):
            (x0, y0), (x1, y1) = c; quad([(x0, y0, z), (x1, y1, z), (x1, y1, z + h), (x0, y0, z + h)], fu, fv, a, b)
        quad([(-x, -y, z + h), (x, -y, z + h), (x, y, z + h), (-x, y, z + h)], u + d, v, w, d)
        quad([(-x, y, z), (x, y, z), (x, -y, z), (-x, -y, z)], u + d + w, v, w, d)
    def quad(p, u, v, a, b):
        k = len(V); V.extend((q[0] * s, q[1] * s + dy, q[2] * s + dz) for q in p); F.append((k, k + 1, k + 2, k + 3)); e = .02
        UV.extend(((u + (a - e if q in (1, 2) else e)) / 64, 1 - (v + (b - e if q < 2 else e)) / 32) for q in range(4))
    box(0, 0, 24, 12, 2, 14 if post else 0)
    if post: box(0, 14, 2, 14, 2, 0)
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(UV, np.float32).ravel()); me.materials.append(bpy.data.materials["MC_Sign"])
    return me

def tick_node(nt, ctx, step=False):
    """step=True：在兩格之間才跳值，方塊消失的瞬間才不會被動態模糊算成半透明"""
    v = nt.add("ShaderNodeValue"); v.name = "tick"
    lib.bake(nt.t, 'nodes["tick"].outputs[0].default_value', 0, ctx["frames"] - .5 * step, ctx["ticks"], "CONSTANT" if step else "LINEAR")
    return v.outputs[0]

def fall(nt, n):                        # 遊戲的重力與阻力，封閉式：2n - 98(1 - 0.98^n)
    return nt.math("SUBTRACT", nt.math("MULTIPLY", n, 2.0), nt.math("MULTIPLY", 98.0, nt.math("SUBTRACT", 1.0, nt.math("POWER", .98, n))))

def attr(nt, name, kind="FLOAT"):
    return nt.add("GeometryNodeInputNamedAttribute", {"Name": name}, data_type=kind).outputs[0]

def instances(nt, ctx, geo, out, mesh, sel, off=None, rot=None, scale=None):
    if off is not None: geo = nt.add("GeometryNodeSetPosition", {"Geometry": geo, "Offset": off}).outputs[0]
    pts = nt.add("GeometryNodeMeshToPoints", {"Mesh": geo}).outputs[0]
    src = nt.add("GeometryNodeObjectInfo", {"Object": lib.source(ctx, mesh)}, transform_space="ORIGINAL").outputs["Geometry"]
    i = nt.add("GeometryNodeInstanceOnPoints", {"Points": pts, "Instance": src})
    if sel is not None: nt.set(i.inputs["Selection"], sel)
    if rot is not None: nt.set(i.inputs["Rotation"], nt.add("ShaderNodeCombineXYZ", dict(enumerate(rot))).outputs[0])
    if scale: i.inputs["Scale"].default_value = (scale,) * 3
    nt.l.new(i.outputs[0], out)

def cmp(nt, op, a, b):
    return nt.add("FunctionNodeCompare", {0: a, 1: b}, data_type="FLOAT", operation=op).outputs[0]

def spiral(ctx):
    c, r = ctx["coll"], ctx["root"]; S = four_arm(N); R = np.random.default_rng(7)
    ctx["ticks"] = ticks(ctx); P = sorted(S.items(), key=lambda a: a[1])
    # 沙
    pos = [(X0 + x, Y0 + y + .5, 0) for (x, y), k in P]; ks = np.array([k for _, k in P], float)
    pic = picture(N, ctx["mv"] + T_SEE); tile = [lib.TILE[lib.BLOCKS[SANDS[pic[y, x]]][0]] for (x, y), _ in P]
    o = lib.points("sand_spiral", pos, c, r, k=ks, tile=tile)
    nt, geo, out = lib.geo_nodes(o, "GN_Sand"); tk = tick_node(nt, ctx); k = attr(nt, "k")
    n = nt.math("MAXIMUM", nt.math("SUBTRACT", tk, nt.math("MULTIPLY", nt.math("ADD", k, 1), 2)), 0)
    z = nt.math("MAXIMUM", nt.math("SUBTRACT", nt.math("ADD", k, 1), fall(nt, n)), 0)
    instances(nt, ctx, geo, out, lib.cube_mesh(), None, nt.add("ShaderNodeCombineXYZ", {2: z}).outputs[0])
    # 告示牌：第 k 塊在第 2k 刻碎掉
    sp, yaw, sk = [], [], []
    for (x, y), k in P:
        if k == 0: continue
        dx, dy = next((dx, dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if S.get((x + dx, y + dy)) == k - 1)
        sp.append((X0 + x, Y0 + y + .5, k)); yaw.append(math.atan2(-dx, dy)); sk.append(k)
    oak = lib.TILE["oak_planks"]; sm = sign_mesh("wall_sign", .4375, .2708)
    o = lib.points("signs", sp, c, r, k=sk, yaw=yaw, tile=[oak] * len(sp))
    nt, geo, out = lib.geo_nodes(o, "GN_Signs"); tk = tick_node(nt, ctx, True)
    instances(nt, ctx, geo, out, sm, cmp(nt, "LESS_THAN", tk, nt.math("MULTIPLY", attr(nt, "k"), 2)), rot=(0, 0, attr(nt, "yaw")))
    # 最低那塊：立在地上的告示牌，撐住第 0 塊沙
    x, y = P[0][0]; hit = ctx["f0"] + round(T_HIT * lib.FPS)
    q = lib.add_obj("first_sign", sign_mesh("standing_sign", 0, 0, True), c, r, (X0 + x, Y0 + y + .5, 0))
    lib.show(q, ctx["f0"] - LEAD, hit - .5)
    ev = [((X0 + x, Y0 + y + .5, 0), .01, oak)] + [(p, 2 * k, oak) for p, k in zip(sp, sk)]
    debris(ctx, "sign_chips", ev, 9, lib.cube_mesh(), .1, 11, .07, .16, 0)
    debris(ctx, "sign_items", ev, 1, item_mesh("item__oak_sign", "MC_SignItem"), .5, 0, .04, .2, .16)

def debris(ctx, name, events, per, mesh, scale, life, vxy, vz, spin, floor=0.0):
    """碎屑／小掉落物。events: [(方塊底面中心, 開始刻, 貼圖編號)]；life=0 表示落地後 16 刻消失"""
    R = np.random.default_rng(len(name)); pp, t0, vel, lf, tl, ph = [], [], [], [], [], []
    for b, t, tile in events:
        for _ in range(per):
            pp.append((b[0] + R.uniform(-.4, .4), b[1] + R.uniform(-.4, .4), b[2] + R.uniform(.3, .75)))
            t0.append(t); a = R.uniform(0, math.tau); v = R.uniform(.3, 1) * vxy
            vel.append((v * math.cos(a), v * math.sin(a), R.uniform(.5, 1) * vz)); tl.append(tile); ph.append(R.uniform(0, 6))
            lf.append(life * R.uniform(.7, 1.2) if life else fall_ticks(max(pp[-1][2] - floor, .1)) + 16)
    o = lib.points(name, pp, ctx["coll"], ctx["root"], t0=t0, vel=vel, life=lf, tile=tl, ph=ph, h=[p[2] - floor for p in pp])
    nt, geo, out = lib.geo_nodes(o, "GN_" + name); n = nt.math("SUBTRACT", tick_node(nt, ctx), attr(nt, "t0"))
    m = nt.math("MAXIMUM", n, 0); ve = nt.add("ShaderNodeSeparateXYZ", {0: attr(nt, "vel", "FLOAT_VECTOR")})
    f = nt.math("MINIMUM", m, 14)                             # 水平速度很快被阻力吃掉
    dz = nt.math("SUBTRACT", nt.math("MULTIPLY", ve.outputs[2], m), fall(nt, m))
    dz = nt.math("MAXIMUM", dz, nt.math("SUBTRACT", .05, attr(nt, "h")))
    off = nt.add("ShaderNodeCombineXYZ", {0: nt.math("MULTIPLY", ve.outputs[0], f), 1: nt.math("MULTIPLY", ve.outputs[1], f), 2: dz}).outputs[0]
    sel = nt.add("FunctionNodeBooleanMath", {0: cmp(nt, "GREATER_THAN", n, 0), 1: cmp(nt, "LESS_THAN", n, attr(nt, "life"))}, operation="AND").outputs[0]
    instances(nt, ctx, geo, out, mesh, sel, off, (0, 0, nt.math("ADD", attr(nt, "ph"), nt.math("MULTIPLY", m, spin))), scale)

def build(ctx):
    m, nt = lib._mat("MC_Boards"); lib._principled(nt, (.42, .28, .12, 1), .9)
    lib.image_material("MC_Sign", tex_image("entity__signs__oak"), emit=.08)
    shell(ctx); n0 = set(ctx["coll"].objects); spiral(ctx)
    for o in set(ctx["coll"].objects) - n0:                 # 沙柱很高，太早出現會從上一站的天空露出來；等門口被樹擋住時才換上
        if o.type == "MESH" and "own_vis" not in o: lib.show(o, ctx["f0"] - (LEAD if song.SHORTS else 190), ctx["f0"] + round(DUR * 30) + 45)
    # 下一站換上之前，先遮住轉角，免得從門洞看到天空
    pl = lib.add_obj("corner_plug", lib.boxes_mesh("corner_plug", [(11.6, 42 + LONG, 11, 11.8, 51 + LONG, 21)], "MC_TextShadow"), ctx["coll"], ctx["root"])
    lib.show(pl, ctx["f0"] - LEAD, ctx["f0"] + round(DUR * 30) - (110 if song.SHORTS else 145))
    lib.sign(ctx["coll"], ctx["root"], ctx["no"], TITLE, -1)
    A = (ctx["coll"], ctx["root"]); warm = (1, .78, .5)
    lib.light(*A, "s1_corridor", "POINT", (0, 3, 6), 320, warm)
    lib.light(*A, "s1_fill", "AREA", (0, 10, 24), 2400, (1, .93, .82), 14, rot=(math.radians(50), 0, 0), shadow=False)
    lib.light(*A, "s1_corner", "POINT", (7, 46 + LONG, 18), 420, warm)
