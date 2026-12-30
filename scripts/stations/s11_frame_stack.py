"""影格疊塊：把人物去背，每一格變成一層方塊往後疊，從最前面一層一層消失，人就動起來了。沒有背景方塊。
去背資料先用 scripts/matte.py 產生（改了站的時間要重跑）。"""
import math, os
import bpy
import numpy as np
import clip, lib, song
from beat import b
from lib import rng

TITLE = "Frame Stacking"
BARS = 6; DUR = b(BARS * 4); LEAD = 150
NO_BLUR = (b(3), b(20.5))              # 每兩格換一層，不加動態模糊才不會糊成一團
W, H, S, STEP = 64, 36, .25, 2           # 每格畫面的方塊數、方塊大小、幾個影格消一層
T0, T1 = b(4), b(20); N = round((T1 - T0) * 30 / STEP)
Y0, Z0 = 24, 1; Y1 = Y0 + math.ceil(N * S) + 1; EXIT = (0, Y1 + 1, 0, 0)
front = lambda t: Y0 + S * np.clip((t - T0) * 30 / STEP, 0, N)

def keys():                              # 從天花板的洞掉進來，落地後抬頭看標題
    K = [(0.0, (0, -.1, 2.6), 0, 12), (.6, (0, .1, 2.4), 0, 16), (1.4, (0, .7, 2.5), 0, 14), (2.0, (0, 3.0, 2.7), 0, 10), (2.6, (0, 8.2, 3.6), -4, 3)]
    for t, x, d, z, yaw, pt in ((3.4, -7.5, 12.5, 7.2, -27, -6), (5.0, -12.6, 11.5, 9.0, -44, -10), (6.6, -12.2, 12.5, 8.6, -39, -9), (8.2, -5, 13.0, 6.6, -17, -3), (9.6, -.5, 12.5, 5.4, -2, 0)): K.append((t, (x, float(front(t)) - d, z), yaw, pt))
    return K + [(b(20.5), (0, Y1 - 11.0, 4.0), 0, 3), (b(23), (0, Y1 - 2.4, 2.3), 0, 2)]

def slice_mesh(k, tl, on):
    """一層：正面，加上左右和上面沒有鄰居的側面（都是遊戲方塊貼圖）"""
    V, UV, AO = [], [], []; P = np.pad(on, 1)
    for z, x in zip(*np.nonzero(on)):
        r, c = divmod(int(tl[z, x]), lib.AC); a, h = (x - W / 2) * S, z * S; q = [[(a, 0, h), (a + S, 0, h), (a + S, 0, h + S), (a, 0, h + S)]]
        if not P[z + 1, x]: q.append([(a, S, h), (a, 0, h), (a, 0, h + S), (a, S, h + S)])
        if not P[z + 1, x + 2]: q.append([(a + S, 0, h), (a + S, S, h), (a + S, S, h + S), (a + S, 0, h + S)])
        if not P[z + 2, x + 1]: q.append([(a, 0, h + S), (a + S, 0, h + S), (a + S, S, h + S), (a, S, h + S)])
        for f in q: V += f; AO += [1. if f is q[0] else .62 if f[1][2] == f[2][2] else .42] * 4; UV += [((c + u) / lib.AC, (r + w) / lib.AR) for u, w in ((.001, .001), (.999, .001), (.999, .999), (.001, .999))]
    n = len(V) // 4; me = bpy.data.meshes.new(f"stack_{k:03d}"); me.from_pydata(V, [], np.arange(n * 4).reshape(-1, 4).tolist())
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(UV, np.float32).ravel()); me.attributes.new("ao", "FLOAT_COLOR", "CORNER").data.foreach_set("color", np.repeat(np.array(AO, np.float32)[:, None], 4, 1).ravel())
    for nm, val in (("emit", .42), ("rough", .9)): me.attributes.new(nm, "FLOAT", "FACE").data.foreach_set("value", np.full(n, val, np.float32) * (np.where(np.array(AO[::4]) == 1, 1, .12) if nm == "emit" else 1))
    me.materials.append(bpy.data.materials["MC_Stack"]); return me

def build(ctx):
    c, r, f0 = ctx["coll"], ctx["root"], ctx["f0"]
    v = lib.Vox(71); wl = lambda x, y, z: "polished_blackstone" if z == 0 else "polished_deepslate" if z in (1, 11, 14) else "sea_lantern" if z == 12 else "deepslate_tiles" if z == 13 else "cyan_terracotta"; fl = lambda x, y, z: "smooth_stone" if (x // 2 + y // 2) % 2 else "polished_andesite"
    v.room(-3, 3, -3, 6, 0, 7, "deepslate_bricks", fl, "deepslate_bricks", ends=(True, False)); v.carve(rng(-2, 2), rng(-2, 2), [8]); v.fill([-4, 4], [-2, 5], [3], "shroomlight")
    v.room(-15, 15, 8, Y1 - 1, 0, 14, wl, fl, "smooth_stone"); v.door(rng(-2, 2), 7, rng(0, 4), fl); v.door(rng(-1, 1), Y1, rng(0, 3), "obsidian")
    v.fill([-2, 2], [Y1], rng(0, 4), "obsidian"); v.fill(rng(-1, 1), [Y1], [4], "obsidian")                       # 地獄傳送門
    pil = lambda x, y, z: "polished_blackstone" if z in (0, 14) else "polished_deepslate"                          # 牆上是一整條嵌進去的光帶，每 9 格一根柱子
    for x in (-15, 15): v.fill([x], range(9, Y1 - 1, 9), rng(0, 14), pil)
    v.fill([-15, -8, 8, 15], [Y1 - 1], rng(0, 14), pil)
    v.build("s11_frame_stack_shell", c, r)
    a = np.load(os.path.join(song.GEN, "matte.npy")); assert len(a) == N, (len(a), N, "先重跑 scripts/matte.py")
    names = [n for n in lib.PALETTE if n.endswith(("_concrete", "_powder", "_wool", "terracotta"))]; ids = np.array([lib.TILE[n] for n in names]); tl = ids[clip.nearest(np.clip((a[..., :3] / 255. - .5) * 1.12 + .53, 0, 1), [lib.PALETTE[n] for n in names])]
    m = bpy.data.materials["MC_Static"].copy(); m.name = "MC_Stack"; from kit import value          # 最前面那層最亮，越後面越暗，才看得清楚現在播到哪一格
    nt = lib.NT(m.node_tree); cur = value(nt, ctx, "cur", np.clip(np.floor((ctx["frames"] - f0 - round(T0 * 30)) / STEP), 0, N - 1), "CONSTANT")
    dk = nt.math("MAXIMUM", nt.math("SUBTRACT", 1, nt.math("MULTIPLY", nt.math("SUBTRACT", nt.add("ShaderNodeObjectInfo").outputs["Object Index"], cur), .09)), .3)
    bs = next(q for q in nt.n if q.type == "BSDF_PRINCIPLED")
    for s in ("Base Color", "Emission Color"): nt.set(bs.inputs[s], nt.add("ShaderNodeVectorMath", {0: bs.inputs[s].links[0].from_socket, "Scale": dk}, operation="SCALE").outputs[0])
    n = 0
    for k in range(N):
        o = lib.add_obj(f"stack_{k:03d}", slice_mesh(k, tl[k], a[k, ..., 3] > 0), c, r, (0, Y0 + k * S, Z0)); o.pass_index = k; lib.show(o, f0 - LEAD, f0 + round(T0 * 30) + (k + 1) * STEP); n += len(o.data.polygons)
    print("STACK", N, "layers", n, "faces"); portal(ctx, Y1 + .5)
    lib.sign(c, r, ctx["no"], TITLE, 7); lib.light(c, r, "s11_corridor", "POINT", (0, 3, 6), 260, (1, .8, .6)); lib.light(c, r, "s11_hall", "AREA", (0, (Y1 + 8) / 2, 14.6), 5600, (1, .96, .92), 24, Y1 - 10); lib.light(c, r, "s11_side", "AREA", (-14, (Y1 + 8) / 2, 7), 1700, (.85, .9, 1), Y1 - 10, 10, rot=(math.radians(90), 0, math.radians(-90)), shadow=False)
    lib.light(c, r, "s11_portal", "POINT", (0, Y1 - 1.5, 2), 160, (.6, .2, 1))

def portal_material(ctx, name, fade=None, tile=(3, 4)):
    """遊戲的傳送門動態貼圖（32 張）"""
    from kit import img, value
    m, nt = lib._mat(name); m.surface_render_method = "BLENDED"; uv = nt.add("ShaderNodeSeparateXYZ", {0: nt.add("ShaderNodeUVMap", uv_map="UVMap").outputs[0]}); k = value(nt, ctx, "tick", np.floor(ctx["frames"] / 2) % 32, "CONSTANT"); fx = lambda s, n: nt.math("DIVIDE", nt.math("ADD", nt.math("FLOOR", nt.math("MULTIPLY", nt.math("FRACT", nt.math("MULTIPLY", s, n)), 16)), .5), 16)     # 對到像素中心，不會有細紋
    t = nt.add("ShaderNodeTexImage", {"Vector": nt.add("ShaderNodeCombineXYZ", {0: fx(uv.outputs[0], tile[0]), 1: nt.math("DIVIDE", nt.math("ADD", k, fx(uv.outputs[1], tile[1])), 32)}).outputs[0]}, image=img("block__nether_portal"), interpolation="Closest")
    al = nt.math("MULTIPLY", t.outputs[1], 1.25, clamp=True) if fade is None else nt.math("MULTIPLY", value(nt, ctx, "fade", fade), .92)
    nt.add("ShaderNodeOutputMaterial", {0: nt.add("ShaderNodeMixShader", {0: al, 1: nt.add("ShaderNodeBsdfTransparent").outputs[0], 2: nt.add("ShaderNodeEmission", {0: t.outputs[0], 1: 1.3}).outputs[0]}).outputs[0]}); return m

def portal(ctx, y):
    from kit import quads
    lib.add_obj("portal_sheet", quads("portal_sheet", [[(-1.5, y, 0), (1.5, y, 0), (1.5, y, 4), (-1.5, y, 4)]], portal_material(ctx, "MC_Portal")), ctx["coll"], ctx["root"])
