"""紅石音符盒站：中繼器＋音符盒的接力線路，跟著 MV 副歌走。
主旋律的音高和節奏對照音軌確認過；貝斯與鼓是照和弦與拍子的簡化版。音高用遊戲的 0–24（0 = 升 Fa）。"""
import json, math, os
import bpy
import numpy as np
import lib, song
from beat import b, P
from lib import rng
from stations.s01_sand_spiral import attr, cmp, instances

TITLE = "Note Block Cover"
BARS = 4 if song.SHORTS else 5; DUR = b(BARS * 4); LEAD = 120
Y0, CELLS = 12, 23 if song.SHORTS else 31                       # 第一格中繼器的 y；每格 = 半拍 = 中繼器＋音符盒 2 格長
START = 2                                # 第幾拍通電
V = 2 / (P / 2)                          # 訊號前進速度（格/秒）
BACK = 8.6                               # 鏡頭落後訊號幾格
EXIT = (0, round(Y0 + V * (BARS * 4 - START) * P - BACK) + 1, 0, 0)
WALL = EXIT[1] - 1
# 譜在 songs/歌名/song.json：mel = [從通電算起第幾個 1/4 拍, 音高]，roots = 每兩拍一個根音
MEL, ROOT = song.C["mel"], song.C["roots"]

def lines():
    """每條線：(x, 起始延遲(拍), {格: 音高}, 樂器方塊)。主旋律拆成兩條，第二條晚一個 16 分音符，才接得到半格的音"""
    A, B = {}, {}
    for c, p in MEL:
        if c // 2 >= CELLS: continue
        (B if c % 2 else A)[c // 2] = p
    dr = {c: 0 for c in range(0, CELLS, 2)}; n = lambda c: c + START * 2
    bass = {c: ROOT[(c + START * 2) // 4 - 1] for c in range(CELLS) if n(c) % 4 in (0, 1, 3)}
    return [(-2, 0, A, "glowstone"), (-4, .25, B, "glowstone"), (2, 0, dr, None), (4, 0, bass, "oak_planks")]

def keys():
    if song.SHORTS: return [(0.0, (0, -1.4, 2.5), 0, 16), (.65, (0, .6, 2.6), 0, 15)] + [(b(n), (0, Y0 + V * (n - START) * P - BACK, z), 0, a) for n, z, a in ((2.3, 2.9, -4), (3.2, 3.9, -12), (5, 8.2, -32), (7.5, 9.0, -35), (9.5, 8.8, -34), (12.4, 6.0, -22), (14.8, 2.9, 0))]
    K = [(0.0, (0, -1.2, 2.6), 0, 13), (.6, (0, 1.4, 2.7), 0, 12)]
    return K + [(b(n), (0, Y0 + V * (n - START) * P - BACK, z), 0, a) for n, z, a in ((2.3, 3.0, -4), (3.2, 3.6, -8), (5, 6.4, -23), (8, 7.2, -25), (12, 7.2, -25), (16, 5.4, -17), (18.8, 2.9, 0))]

def quad_mesh(name, qs, mat):
    me = bpy.data.meshes.new(name); me.from_pydata([p for a in qs for p in a], [], [tuple(range(i * 4, i * 4 + 4)) for i in range(len(qs))])
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array([[0, 0], [1, 0], [1, 1], [0, 1]] * len(qs), np.float32).ravel()); me.materials.append(mat); return me

def img(n):
    im = bpy.data.images.load(os.path.join(lib.TEX, n + ".png"), check_existing=True); im.pack(); return im

def flat(name, col, emit):
    m, nt = lib._mat(name); lib._principled(nt, (*col, 1), .8, (*col, 1), emit); return m

def repeater_mesh(on):
    """遊戲的中繼器：2 像素厚的石板＋兩支紅石火把，輸出朝 +Y"""
    s = "on" if on else "off"; name = "repeater_" + s; stone = lib.image_material("MC_RepStone", img("block__smooth_stone"))
    top = lib.image_material("MC_Rep_" + s, img("block__repeater_on" if on else "block__repeater"), emit=.7 if on else .03)
    stem = flat("MC_RepStem", (.33, .22, .12), 0); tip = flat("MC_RepTip_" + s, (1, .16, .06) if on else (.22, .03, .02), 5 if on else 0)
    V_, F, M, UV = [], [], [], []
    def box(x0, y0, z0, x1, y1, z1, m, mt=None):
        for n, a, c in lib.DIRS:
            h = ((x1 - x0) / 32, (y1 - y0) / 32, (z1 - z0) / 32); k = len(V_); o = ((x0 + x1) / 32, (y0 + y1) / 32, (z0 + z1) / 32)
            for u, w in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                V_.append([o[i] + (n[i] + a[i] * u + c[i] * w) * h[i] for i in range(3)]); UV.append(((u + 1) / 2, (w + 1) / 2 if n[2] else (w + 1) / 16))
            F.append((k, k + 1, k + 2, k + 3)); M.append(mt if mt is not None and n[2] > 0 else m)
    box(-8, -8, 0, 8, 8, 2, 0, 1)
    for y in (5, 1): box(-1, y - 1, 2, 1, y + 1, 5, 2); box(-1, y - 1, 5, 1, y + 1, 7, 3)
    me = bpy.data.meshes.new(name); me.from_pydata(V_, [], F); me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(UV, np.float32).ravel())
    for m in (stone, top, stem, tip): me.materials.append(m)
    me.polygons.foreach_set("material_index", M); return me

def shell(ctx):
    v = lib.Vox(21); wall = lambda x, y, z: "purple_powder" if z % 5 == 4 else "deepslate_tiles"
    fl = lambda x, y, z: "polished_deepslate" if (x + y) % 2 else "polished_blackstone"
    v.room(-3, 3, 0, 6, 0, 7, wall, fl, "black_c", ends=(False, False))
    v.room(-11, 11, 8, WALL - 1, 0, 11, wall, fl, "black_c")
    v.door(rng(-2, 2), 7, rng(0, 4), fl); v.door(rng(-2, 2), WALL, rng(0, 4), fl)
    v.fill([-4, 4], [1, 5], [3], "shroomlight")
    for y in range(12, WALL, 8):
        for x in (-11, 11): v.fill([x], [y], rng(0, 11), lambda x, y, z: "shroomlight" if z == 6 else "polished_blackstone")
    for x, _, notes, ins in lines():                                           # 線路底座：音符盒下面的方塊決定樂器
        for y in rng(Y0 - 2, Y0 + CELLS * 2 - 1): v.s[x, y, 0] = "smooth_stone"
        for c in range(CELLS):
            y = Y0 + c * 2 + 1
            if c in notes: v.s[x, y, 0] = ins or ("sand" if (c + START * 2) % 4 == 2 else "stone")
            else: v.s[x, y, 1] = "gray_c"
    v.fill(rng(-4, 4), [Y0 - 2], [0], "smooth_stone")
    return v.build("s06_note_blocks_shell", ctx["coll"], ctx["root"])

def machine(ctx):
    c, r, f0 = ctx["coll"], ctx["root"], ctx["f0"]; F = lambda n: 1 + round((ctx["mv"] + n * P) * lib.FPS)     # 直接對整首歌的格線
    rep, rt, nb, nt_, ev = [], [], [], [], []
    for x, d, notes, _ in lines():
        for k in range(CELLS):
            t = F(START + d + k / 2); rep.append((x, Y0 + k * 2 + .5, 1)); rt.append(t)
            if k in notes: nb.append((x, Y0 + k * 2 + 1.5, 1)); nt_.append(t); ev.append((x, Y0 + k * 2 + 1.5, notes[k], t))
    kind = {"glowstone": "lead", "oak_planks": "bass", None: "drum"}                                              # 給 audio.py 配真的聲音用（beat = 站內第幾拍）
    json.dump([dict(beat=START + d + k / 2, x=x, pitch=p, kind=("snare" if (k + START * 2) % 4 == 2 else "kick") if ins is None else kind[ins]) for x, d, ns, ins in lines() for k, p in ns.items()], open(os.path.join(song.GEN, "notes.json"), "w"))
    def layer(name, pos, mesh, on, dur, inv=False, scale=None, **a):
        o = lib.points(name, pos, c, r, on=on, **a); nt, geo, out = lib.geo_nodes(o, "GN_" + name); fr = nt.math("FLOOR", nt.math("ADD", nt.add("GeometryNodeInputSceneTime").outputs["Frame"], .5))
        n = nt.math("SUBTRACT", fr, attr(nt, "on")); BM = lambda op, *q: nt.add("FunctionNodeBooleanMath", dict(enumerate(q)), operation=op).outputs[0]
        lit = BM("AND", cmp(nt, "GREATER_EQUAL", n, 0), cmp(nt, "LESS_THAN", n, dur)); return nt, geo, out, n, (BM("NOT", lit) if inv else lit)
    for s in (0, 1):
        nt, geo, out, n, sel = layer(f"repeaters_{s}", rep, None, rt, 9, inv=not s); instances(nt, ctx, geo, out, repeater_mesh(s), sel)
    T = lib.TILE["note_block"]; o = lib.points("notes_off", nb, c, r, tile=[T] * len(nb), glow=[.03] * len(nb)); nt, geo, out = lib.geo_nodes(o, "GN_notes_off"); instances(nt, ctx, geo, out, lib.cube_mesh(), None)
    nt, geo, out, n, sel = layer("notes_hit", [(x, y, z - .004) for x, y, z in nb], None, nt_, 6, tile=[T] * len(nb), glow=[1.1] * len(nb)); instances(nt, ctx, geo, out, lib.cube_mesh(), sel, scale=1.008)
    # 音符粒子：顏色照遊戲公式；為了看得清楚，停留比遊戲久
    m, nt = lib._mat("MC_Note"); tx = lib._tex(nt, img("particle__note"), nt.add("ShaderNodeUVMap", uv_map="UVMap").outputs[0]); col = nt.add("ShaderNodeAttribute", attribute_name="col", attribute_type="INSTANCER").outputs["Color"]
    nt.add("ShaderNodeOutputMaterial", {0: nt.add("ShaderNodeMixShader", {0: tx.outputs[1], 1: nt.add("ShaderNodeBsdfTransparent").outputs[0], 2: nt.add("ShaderNodeEmission", {0: col, 1: 1.5}).outputs[0]}).outputs[0]})
    hue = lambda p: [max(0, math.sin((p / 24 + o) * math.tau) * .65 + .35) for o in (0, 1 / 3, 2 / 3)]
    qm = quad_mesh("note_quad", [[(-.5, 0, -.5), (.5, 0, -.5), (.5, 0, .5), (-.5, 0, .5)]], m)
    nt, geo, out, n, sel = layer("note_fx", [(x, y, 2.45) for x, y, *_ in ev], None, [e[3] for e in ev], 26, col=[hue(e[2] + 12 * (abs(e[0]) == 4 and e[0] > 0)) for e in ev])
    up = nt.math("MULTIPLY", nt.math("SUBTRACT", 1, nt.math("POWER", .9, nt.math("MAXIMUM", n, 0))), 1.9)
    instances(nt, ctx, geo, out, qm, sel, nt.add("ShaderNodeCombineXYZ", {2: up}).outputs[0], scale=.95)
    # 起點的紅石粉
    for s, (cl, e) in enumerate((((.3, 0, 0), .05), ((1, .12, .05), 2.2))):
        m, nt = lib._mat(f"MC_Dust{s}"); tx = lib._tex(nt, img("block__redstone_dust_line0"), nt.add("ShaderNodeUVMap", uv_map="UVMap").outputs[0])
        nt.add("ShaderNodeOutputMaterial", {0: nt.add("ShaderNodeMixShader", {0: tx.outputs[1], 1: nt.add("ShaderNodeBsdfTransparent").outputs[0], 2: nt.add("ShaderNodeEmission", {0: (*cl, 1), 1: 1.0 if s else .8}).outputs[0]}).outputs[0]})
        z = 1.015; Q = [[(x - .5, Y0 - 1, z), (x - .5, Y0 - 2, z), (x + .5, Y0 - 2, z), (x + .5, Y0 - 1, z)] for x in rng(-4, 4)] + [[(x - .5, Y0 - 1, z), (x + .5, Y0 - 1, z), (x + .5, Y0, z), (x - .5, Y0, z)] for x in (-4, -2, 2, 4)]
        o = lib.add_obj(f"dust_{s}", quad_mesh(f"dust_{s}", Q, m), c, r); a = F(START) - 2; lib.show(o, a if s else f0 - LEAD, a + 14 if s else a)
        if not s: lib.show(o, f0 - LEAD, a)
    # 跟著訊號走的光
    fr = ctx["frames"]; y = Y0 + 1 + V * ((fr - 1) / 30 - ctx["mv"] - START * P); on = np.clip((y - Y0) * 2, 0, 1) * np.clip(Y0 + CELLS * 2 - y, 0, 1)
    ev.sort(key=lambda e_: e_[3])
    for x, cl, e in ((-3, (1, .55, .3), 520), (3, (1, .3, .2), 420)):
        L = lib.light(c, r, f"pulse_{x}", "POINT", (x, 0, 3.6), e, cl); sd = [e_ for e_ in ev if e_[0] * x > 0 and abs(e_[0]) != 2 or e_[0] * x > 0 and x < 0]; k_ = np.clip(np.searchsorted([e_[3] for e_ in sd], fr, "right") - 1, 0, None); C_ = np.array([hue(e_[2] + 12 * (e_[0] == 4)) for e_ in sd]) * .6 + .4; [lib.bake(L.data, "color", q, fr, C_[k_, q], "CONSTANT") for q in range(3)]     # 顏色跟著剛彈到的音; lib.bake(L, "location", 1, fr, np.clip(y, Y0, Y0 + CELLS * 2)); beat = np.exp(-np.mod((fr - 1) / 30 - ctx["mv"], P) / .16); lib.bake(L.data, "energy", 0, fr, e * on * (.55 + beat))
    print("NOTES", len(nb), "repeaters", len(rep), "exit", EXIT)

def build(ctx):
    shell(ctx); machine(ctx); c, r = ctx["coll"], ctx["root"]; lib.sign(c, r, ctx["no"], TITLE, 7)
    lib.light(c, r, "s6_corridor", "POINT", (0, 3, 6), 240, (1, .75, .6))
    lib.light(c, r, "s6_hall", "AREA", (0, WALL / 2 + 4, 10.8), 8500, (.78, .76, 1), 14, WALL - 8, shadow=False)
