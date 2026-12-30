"""留言控制的挖礦直播：2D 直井，鎬子靠物理往下敲；觀眾留言生出 TNT、換鑽石鎬、變大。方塊挖開後露出 MV。"""
import math
import bpy
import numpy as np
import lib, pick_sim
from beat import b
from kit import Video, attr, board, corridor, glow, layer, quads, sprite, ss, value
from lib import rng
from player import item_mesh

TITLE = "Chat Controls"
BARS = 8; DUR = b(BARS * 4); LEAD = 983      # 從 08 站的門就一路看得到這裡
D, CAVE, WY = 28, 7, 19                  # 井深、底部空洞高度、方塊所在 y
EXIT = (0, 12, -D - 10, 0); T_HOLE = b(26.5)     # 地板炸開的時間；從洞掉到下一站
T0 = b(3)
CHAT = [(b(5), "Viewer A: TNT"), (b(9), "Viewer B: DIAMOND"), (b(12), "Viewer C: TNT TNT"), (b(16), "Viewer D: BIG!"), (b(20), "Viewer E: TNT x3")]
TNT = [(CHAT[0][0], 1), (CHAT[2][0], -2), (CHAT[2][0] + .25, 2), (CHAT[4][0], -3), (CHAT[4][0] + .2, 0), (CHAT[4][0] + .4, 3)]
SIM = pick_sim.run(D, CAVE, DUR + 1.5, TNT, CHAT[1][0], CHAT[3][0], seed=13, start=T0 - .75)
_z = np.array([p[1] for p in SIM["pose"]]); _low = np.minimum.accumulate(_z); _cz = lib.smooth(np.minimum(np.maximum(_low + 1.2, -D + 4.2), 2.2), 13)

def keys():
    K = [(0.0, (0, 0, 2.5), 0, 0), (1.0, (0, 7.2, 2.6), 0, 0)]
    for t in np.arange(1.9, b(25.8), .5): K.append((float(t), (0, 8.9, float(_cz[min(len(_cz) - 1, int(t * 30))])), 0, 0))
    return K + [(b(26.8), (0, 9.1, -D + 4.3), 0, -20), (b(28), (0, 10.4, -D + 4.5), 0, -50), (b(29.2), (0, 11.8, -D + 2.0), 0, -46), (b(30.5), (0, 12, -D - 5.2), 0, -8)]

def build(ctx):
    c, r, f0 = ctx["coll"], ctx["root"], ctx["f0"]; F = lambda t: f0 + np.round(np.asarray(t) * 30); fr = ctx["frames"]
    v = lib.Vox(61); R = v.r; wl = lambda x, y, z: "deepslate_tiles" if z % 8 else "polished_blackstone"
    corridor(v, "deepslate_bricks", "polished_andesite", "froglight"); v.room(-10, 10, 8, WY - 1, -D, 9, wl, "polished_andesite", "deepslate_tiles")
    v.door(rng(-2, 2), 7, rng(0, 4), "polished_andesite"); v.carve(rng(-4, 4), [WY], rng(-D, 9)); v.fill(rng(-4, 4), [WY], [-D - 1], "polished_andesite")
    v.fill([-5, 5], [WY], rng(-D, 9), "bedrock"); v.fill(rng(-5, 5), [WY + 1], rng(-D, 9), "deepslate_tiles"); v.carve(rng(-2, 2), rng(10, 14), [-D - 1])
    for z in range(-D + 5, 8, 8): v.fill([-7, 7], [WY], [z], "glowstone")
    v.build("s10_pickaxe_live_shell", c, r)
    pv = lib.Vox(62); pv.fill(rng(-2, 2), rng(10, 14), [-D - 1], "polished_andesite"); plug = pv.build("live_floor", c, r, all_faces=True); lib.show(plug, f0 - LEAD, int(F(T_HOLE)))
    q_ = lib.add_obj("live_floor_tnt", lib.cube_mesh("tnt_cube", ("tnt_side", "tnt_side", "tnt_top")), c, r, (0, 12.5, -D)); ff_ = f0 + np.arange(int(T_HOLE * 30) + 1); lib.bake(q_, "location", 2, ff_, -D + np.maximum(0, 12 - 14 * np.maximum((ff_ - f0) / 30 - b(24.3), 0)**2)); lib.show(q_, int(F(b(24.3))), int(F(T_HOLE)))
    # 井底露出的 MV（釘在螢幕上）
    vid = Video(ctx, "live_video", -2, DUR + .6, 384, 216, 20); pre = Video(ctx, "live_video_far", -LEAD / 30, -2, 192, 108, 32); m, nt = lib._mat("MC_LiveTV"); w = nt.add("ShaderNodeSeparateXYZ", {0: nt.add("ShaderNodeTexCoord").outputs["Window"]})
    nt.add("ShaderNodeOutputMaterial", {0: nt.add("ShaderNodeEmission", {0: nt.add("ShaderNodeMix", {"Factor": value(nt, ctx, "near", (fr >= vid.a).astype(float), "CONSTANT"), 6: pre.color(nt, w.outputs[0], w.outputs[1], name="vfar"), 7: vid.color(nt, w.outputs[0], w.outputs[1])}, data_type="RGBA").outputs[2], 1: .85}).outputs[0]})
    lib.add_obj("live_tv", quads("live_tv", [[(-4.5, WY + .98, -D), (4.5, WY + .98, -D), (4.5, WY + .98, 10), (-4.5, WY + .98, 10)]], m), c, r)
    # 方塊、裂痕、碎屑
    T = lib.TILE; W = SIM["world"]; K = list(W); pos = np.array([(i, WY + .5, j) for i, j in K], float); off = F([SIM["broke"].get(k, 1e4) for k in K])
    layer(ctx, "live_blocks", pos, lib.cube_mesh(), off=off, tile=[T[lib.BLOCKS[W[k]][1]] for k in K], glow=np.full(len(K), .1))
    ev = {}
    for k, t, s in SIM["crack"]: ev.setdefault(k, []).append((t, s))
    q = [[(-.5, -.01, 0), (.5, -.01, 0), (.5, -.01, 1), (-.5, -.01, 1)]]
    for st in (3, 6, 8):
        P, on, of = [], [], []
        for k, L in ev.items():
            for i, (t, s) in enumerate(L):
                if (3 if s < .4 else 6 if s < .6 else 8) == st: P.append((k[0], WY, k[1])); on.append(t); of.append(L[i + 1][0] if i + 1 < len(L) else SIM["broke"].get(k, 1e4))
        if P: im = bpy.data.images.load(lib.os.path.join(lib.TEX, f"block__destroy_stage_{st}.png"), check_existing=True); im.pack(); layer(ctx, f"live_crack{st}", P, quads(f"crack{st}", q, sprite(f"MC_Crack{st}", im, .12)), on=F(on), off=F(of))
    rg = np.random.default_rng(3); P, vel, on, tl = [], [], [], []
    for k, t in SIM["broke"].items():
        for _ in range(7): P.append((k[0] + rg.uniform(-.4, .4), WY + .3, k[1] + rg.uniform(.1, .9))); vel.append((rg.uniform(-2.5, 2.5), rg.uniform(-3, 0), rg.uniform(0, 4))); on.append(t); tl.append(T[lib.BLOCKS[W[k]][1]])
    def fly(nt, age):
        s = nt.math("DIVIDE", age, 30); a = nt.add("ShaderNodeVectorMath", {0: attr(nt, "vel", "FLOAT_VECTOR"), "Scale": s}, operation="SCALE").outputs[0]
        return nt.add("ShaderNodeVectorMath", {0: a, 1: nt.add("ShaderNodeCombineXYZ", {2: nt.math("MULTIPLY", nt.math("MULTIPLY", s, s), -11)}).outputs[0]}, operation="ADD").outputs[0]
    layer(ctx, "live_bits", P, lib.cube_mesh(), on=F(on), off=F(on) + rg.integers(12, 24, len(on)), scale=.13, move=fly, tile=tl, vel=vel)
    P, vel = rg.uniform((-2.4, 10.1, -D - .8), (2.4, 14.9, -D), (90, 3)), rg.uniform((-3, -3, -1), (3, 3, 6), (90, 3)); on = np.full(90, float(F(T_HOLE)))
    layer(ctx, "floor_bits", P, lib.cube_mesh(), on=on, off=on + 28, scale=.18, move=fly, tile=[T["polished_andesite"]] * 90, vel=vel)
    # 鎬子
    n = min(len(fr), f0 + len(SIM["pose"])) ; a = np.array(SIM["pose"]); ff = f0 + np.arange(len(a)); t_d = f0 + round(CHAT[1][0] * 30)
    for tex, mat, s, e in (("item__iron_pickaxe", "MC_LivePick1", f0 - LEAD, t_d), ("item__diamond_pickaxe", "MC_LivePick2", t_d, f0 + round(DUR * 30) + 45)):
        me = item_mesh(tex, mat); me.transform(lib.Matrix.Translation((0, 0, -.5))); o = lib.add_obj(mat, me, c, r, (0, WY + .1, 0)); lib.show(o, s, e)
        lib.bake(o, "location", 0, ff, a[:, 0]); lib.bake(o, "location", 2, ff, a[:, 1]); lib.bake(o, "rotation_euler", 1, ff, -a[:, 2])
        for i in range(3): lib.bake(o, "scale", i, ff, a[:, 3])
    cube = lib.cube_mesh("tnt_cube", ("tnt_side", "tnt_side", "tnt_top"))
    for i, q_ in enumerate(SIM["tnt"]):
        p = np.array(q_["p"]); o = lib.add_obj(f"live_tnt{i}", cube, c, r, (q_["x"], WY + .35, 0)); lib.bake(o, "location", 2, f0 + q_["f"] + np.arange(len(p)), p[:, 1]); lib.show(o, f0 + q_["f"], f0 + q_["end"])
    E = SIM["boom"]; hp = rg.uniform(-2, 2, (14, 2)); rp = rg.uniform(-1.6, 1.6, (len(E), 9, 2)); dl = rg.integers(0, 6, (len(E), 9))
    for s in range(0, 16, 2):
        im = bpy.data.images.load(lib.os.path.join(lib.TEX, f"particle__explosion_{s}.png"), check_existing=True); im.pack()
        P = [(e[0] + rp[i, j, 0], WY - .3 - .05 * j, e[1] + rp[i, j, 1] - 1.4) for i, e in enumerate(E) for j in range(9)] + [(hp[j, 0], 12.5 + hp[j, 1], -D - .6 + .1 * j) for j in range(14)]; on = np.array([F(e[2]) + dl[i, j] + s for i, e in enumerate(E) for j in range(9)] + [F(T_HOLE) + (j % 6) + s for j in range(14)])
        layer(ctx, f"live_boom{s}", P, quads(f"boom{s}", [[(-1.4, 0, 0), (1.4, 0, 0), (1.4, 0, 2.8), (-1.4, 0, 2.8)]], sprite(f"MC_Boom{s}", im, 1.1)), on=on, off=on + 2)
    # 直播介面（固定在鏡頭前）
    cam = ctx["camobj"]; rot = (-math.pi / 2, 0, 0); end = b(26.2); glow("MC_White", (1, 1, 1)); glow("MC_LiveRed", (.95, .06, .05))
    def ui(name, s, px, x, y, t0, mat="MC_White"):
        o = board(ctx, name, s, px, (0, 0, 0), t0, end, True, mat, cam, rot, .016); w_ = -min(v[0] for v in o[1].bound_box)      # 對齊底色的左邊
        for q_ in o: q_.location = (x + w_, y, -1.2)
    ui("ui_live", "● LIVE", .0038, -1.03, .50, b(2), "MC_LiveRed")
    for i, s in enumerate(("Chat controls the game:", "TNT → drop TNT", "DIAMOND → upgrade", "BIG → giant pickaxe")): ui(f"ui_cmd{i}", s, .0031, -1.03, .40 - i * .075, b(2))
    for i, (t, s) in enumerate(CHAT): ui(f"ui_chat{i}", s, .0034, .56, .24 - i * .085, t - .25)
    lib.sign(c, r, ctx["no"], TITLE, -1); lib.light(c, r, "s10_corridor", "POINT", (0, 3, 6), 260, (.95, .95, 1))
    L = lib.light(c, r, "s10_key", "AREA", (0, 9, 0), 620, (1, .97, .92), 9, 7, rot=(math.radians(80), 0, 0), shadow=False); lib.bake(L, "location", 2, fr, ctx["cam"][:, 2] + 3)
