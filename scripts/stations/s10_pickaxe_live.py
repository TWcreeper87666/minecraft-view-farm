"""留言控制的挖礦直播：2D 直井，鎬子靠物理往下敲；觀眾留言生出 TNT、換鑽石鎬、變大。方塊挖開後露出 MV。"""
import math
import bpy
import numpy as np
import lib, pick_sim, song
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
SEED, I_BIG, T_END, T_UI, FALL = 13, 3, b(25.8), b(26.2), 10     # 第幾則是 BIG、挖到什麼時候、字牌收掉、地板離下一站多高
VIDEO = (384, 216, 20, "920:518:180:20")
if song.SHORTS:                          # 5 小節：井比較淺；炸開地板後掉出去是天空，穿過一朵雲落到下一站
    BARS = 5; DUR = b(BARS * 4); LEAD = 640; D, SEED, I_BIG, FALL = 17, 7, 2, 42; EXIT = (0, 12, -D - FALL, 0); T0 = b(1.6); T_HOLE = b(16); T_END = b(13); T_UI = b(15.8)
    CHAT = [(b(3.5), "Viewer A: TNT"), (b(6), "Viewer B: DIAMOND"), (b(8.5), "Viewer C: BIG!"), (b(10.8), "Viewer D: TNT x3")]
    TNT = [(CHAT[0][0], 1), (CHAT[3][0], -1), (CHAT[3][0] + .2, 2)]; VIDEO = (216, 384, 34, "388:690:420:0")
SIM = pick_sim.run(D, CAVE, DUR + 1.5, TNT, CHAT[1][0], CHAT[I_BIG][0], seed=SEED, start=T0 - .75)
_z = np.array([p[1] for p in SIM["pose"]]); _low = np.minimum.accumulate(_z); _cz = lib.smooth(np.minimum(np.maximum(_low + 1.2, -D + 4.2), 2.2), 13)

def keys():
    K = [(0.0, (0, 0, 2.5), 0, 0), (1.0, (0, 7.2, 2.6), 0, 0)]
    for t in np.arange(1.9, T_END, .5): K.append((float(t), (0, 8.9, float(_cz[min(len(_cz) - 1, int(t * 30))])), 0, 0))
    if song.SHORTS: return K + [(b(13.8), (0, 8.9, -D + 4.8), 0, -14), (b(15.8), (0, 9.0, -D + 4.8), 0, -24), (b(16.4), (0, 9.4, -D + 4.6), 0, -30), (b(17.4), (0, 10.8, -D + 4.3), 0, -58), (b(18.2), (0, 11.9, -D + 1.0), 0, -64), (b(19), (0, 12, -D - 9), 0, -56)]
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
    if song.SHORTS:                      # 三顆裡的最後一顆：掉到地板上，閃幾下、脹大，再把地板炸開
        t_l = b(14); dt = (ff_ - f0) / 30 - (t_l - math.sqrt(12 / 14)); q_.animation_data_clear(); glow("MC_White", (1, 1, 1)); w_ = lib.add_obj("live_floor_flash", lib.boxes_mesh("live_floor_flash", [(-.505, -.505, -.005, .505, .505, 1.005)], "MC_White"), c, r, (0, 13, -D))
        big = 1 + .3 * ss(ff_, int(F(T_HOLE)) - 7, int(F(T_HOLE)))
        for o in (q_, w_):
            o.location.y = 13; lib.bake(o, "location", 2, ff_, -D + np.maximum(0, 12 - 14 * np.maximum(dt, 0)**2))
            for i in range(3): lib.bake(o, "scale", i, ff_, big)
        s0 = int(F(t_l)); e0 = int(F(T_HOLE)); lib.show(q_, int(F(t_l - math.sqrt(12 / 14))), e0); w_["own_vis"] = 1; k_ = np.arange(s0, e0); on_ = ((k_ - s0) // 5 % 2 == 1)
        for p_ in ("hide_render", "hide_viewport"): lib.bake(w_, p_, 0, np.concatenate([[-1], k_ - .5, [e0 - .5]]), np.concatenate([[1], np.where(on_, 0, 1), [1]]), "CONSTANT")
    # 井底露出的 MV（釘在螢幕上）
    vid = Video(ctx, "live_video", -2, DUR + .6, *VIDEO); pre = Video(ctx, "live_video_far", -LEAD / 30, -2, VIDEO[0] // 2, VIDEO[1] // 2, 32, VIDEO[3]); m, nt = lib._mat("MC_LiveTV"); w = nt.add("ShaderNodeSeparateXYZ", {0: nt.add("ShaderNodeTexCoord").outputs["Window"]})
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
    cam = ctx["camobj"]; rot = (-math.pi / 2, 0, 0); end = T_UI; glow("MC_White", (1, 1, 1)); glow("MC_LiveRed", (.95, .06, .05))
    K = 1.35 if song.SHORTS else 1           # 直式在手機上看，字放大
    def ui(name, s, px, x, y, t0, mat="MC_White"):
        px *= K
        o = board(ctx, name, s, px, (0, 0, 0), t0, end, True, mat, cam, rot, .016); w_ = -min(v[0] for v in o[1].bound_box)      # 對齊底色的左邊
        for q_ in o: q_.location = (x + w_, y, -1.2)
    X, Y, X2, Y2 = (-.54, .80, -.54, .665) if song.SHORTS else (-1.03, .50, .56, .24)      # 左上：指令；聊天：直式放左下（避開 Shorts 自己的按鈕）
    ui("ui_live", "● LIVE", .0038, X, Y, b(2), "MC_LiveRed")
    for i, s in enumerate(() if song.SHORTS else ("Chat controls the game:", "TNT → drop TNT", "DIAMOND → upgrade", "BIG → giant pickaxe")): ui(f"ui_cmd{i}", s, .0031, X, Y - (.10 + i * .075) * K, b(2))
    for i, (t, s) in enumerate(CHAT): ui(f"ui_chat{i}", s, .0034, X2, Y2 - i * .085 * K, t - .25)
    if song.SHORTS:                      # 雲：鏡頭在雲裡的那幾格把這一站換成下一站
        from kit import flat
        ctx["swap"] = int(fr[np.nonzero((ctx["cam"][:, 2] < -D - 7) & (fr > f0))[0][0]]); q = lib.add_obj("fall_cloud", lib.boxes_mesh("fall_cloud", [(-15, 2, -D - 9, 9, 26, -D - 5), (-23, 10, -D - 9, -15, 18, -D - 5), (9, 2, -D - 9, 17, 10, -D - 5), (1, 26, -D - 9, 9, 34, -D - 5)], flat("MC_FallCloud", (.9, .93, .97), .62).name), c, r); q.visible_shadow = False
        lib.show(q, int(F(T_HOLE)) - 1, ctx["swap"] + 12); ctx["vis"] = (f0 - LEAD, ctx["swap"])
        for o in c.all_objects:
            if "MC_LivePick2" in o.name: lib.show(o, t_d, ctx["swap"])
    if song.SHORTS:                      # 留言像聊天室往上捲：最多留兩則，不擋畫面
        for i, (t, s) in enumerate(CHAT):
            up = f0 + round((CHAT[i + 1][0] - .25) * 30) if i + 1 < len(CHAT) else 10**6; out = f0 + round((CHAT[i + 2][0] - .25) * 30) if i + 2 < len(CHAT) else f0 + round(end * 30)
            for q in [o for o in c.all_objects if o.name in (f"ui_chat{i}", f"ui_chat{i}_b")]:
                lib.bake(q, "location", 1, [f0, up - .5], [Y2 - .115 * (i > 0), Y2], "CONSTANT"); lib.show(q, f0 + round((t - .25) * 30), out)
        # 白色淡入淡出：進雲時變全白，換站後淡出（使用者不要有紋理的霧，不像 Minecraft）
        m, nt = lib._mat("MC_White_Fade"); m.surface_render_method = "BLENDED"; s_ = ctx["swap"]; al = value(nt, ctx, "fade", ss(fr, s_ - 12, s_ - 2) * (1 - ss(fr, s_ + 1, s_ + 30)))
        nt.add("ShaderNodeOutputMaterial", {0: nt.add("ShaderNodeMixShader", {0: al, 1: nt.add("ShaderNodeBsdfTransparent").outputs[0], 2: nt.add("ShaderNodeEmission", {0: (1, 1, 1, 1), 1: 1.0}).outputs[0]}).outputs[0]})
        q = lib.add_obj("portal_overlay_fog", quads("portal_overlay_fog", [[(-.4, -.4, 0), (.4, -.4, 0), (.4, .4, 0), (-.4, .4, 0)]], m), c, cam, (0, 0, -.3)); lib.show(q, s_ - 12, s_ + 31)
    lib.sign(c, r, ctx["no"], TITLE, 7 if song.SHORTS else -1); lib.light(c, r, "s10_corridor", "POINT", (0, 3, 6), 260, (.95, .95, 1))
    L = lib.light(c, r, "s10_key", "AREA", (0, 9, 0), 620, (1, .97, .92), 9, 7, rot=(math.radians(80), 0, 0), shadow=False); lib.bake(L, "location", 2, fr, ctx["cam"][:, 2] + 3)
