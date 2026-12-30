"""材質包比對：同一個平原村莊（房子、農田、馬廄直接讀使用者自己的遊戲 jar），畫面中間一條線左右移動，左邊原版、右邊是程式自製的高清卡通包。"""
import math, zipfile
import bpy
import numpy as np
import config, lib, mcmodel, nbt
from beat import b
from kit import Video, attr, cmp, corridor, flat, frame, quads, ss, value
from lib import rng

TITLE = "Texture Pack\nComparison"
BARS = 5; DUR = b(BARS * 4); LEAD = 663      # 從 08 站一進門就看得到這裡
Y1 = 60; EXIT = (0, Y1 + 1, 0, 0)

def keys():
    return [(0.0, (0, 0, 2.5), 0, 12), (1.0, (0, 5.6, 2.9), 0, 8), (2.6, (-1.5, 17, 4.4), -7, -5), (4.4, (1.5, 28, 4.8), 7, -5), (6.4, (-.6, 39, 4.6), -3, 2),
            (8.4, (0, 49, 4.0), 0, 6), (10.2, (0, Y1 - 1.6, 2.6), 0, 2)]

def tween(t, k):
    T, V = (np.array(q, float) for q in zip(*k)); i = np.clip(np.searchsorted(T, t, "right") - 1, 0, len(T) - 2); return V[i] + (V[i + 1] - V[i]) * ss((t - T[i]) / (T[i + 1] - T[i]), 0, 1)

def split(t):
    """分隔線離畫面中央多遠（以畫面高為 1）與角度：先左右掃，再原地轉一圈，最後掃出畫面"""
    return tween(t, [(-2, 1.15), (b(2), 1.15), (b(3.8), 0), (b(5), -.5), (b(6.3), .5), (b(7.5), 0), (b(16), 0), (b(18), -1.1), (99, -1.1)]), tween(t, [(-2, 0), (b(7.5), 0), (b(15.5), 2 * math.pi), (99, 2 * math.pi)])

def atlas_b(src="atlas"):
    """自製材質包：每張原圖平滑放大 4 倍、加飽和、深色描邊與左上亮邊；透明的地方保持透明"""
    im = bpy.data.images[src]; w, h = im.size; p = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(p); p = p.reshape(h, w, 4); al = p[..., 3:].repeat(4, 0).repeat(4, 1); T_ = p.reshape(h // 16, 16, w // 16, 16, 4).transpose(0, 2, 1, 3, 4).copy(); k = T_[..., 3:] > .1
    mean = (T_[..., :3] * k).sum((2, 3), keepdims=True) / np.maximum(k.sum((2, 3), keepdims=True), 1); T_[..., :3] = np.where(k, T_[..., :3], mean); p = T_.transpose(0, 2, 1, 3, 4).reshape(h, w, 4)[..., :3]
    t = p.reshape(h // 16, 16, w // 16, 16, 3).transpose(0, 2, 1, 3, 4).reshape(-1, 16, 16, 3)
    t = t.repeat(4, 1).repeat(4, 2)
    for _ in range(4):
        q = np.pad(t, ((0, 0), (2, 2), (2, 2), (0, 0)), "edge"); t = sum(q[:, i:i + 64, j:j + 64] for i in (0, 2, 4) for j in (0, 2, 4)) / 9
    m = t.mean((1, 2), keepdims=True); t = m + (t - m) * 1.5; g = t.mean(-1, keepdims=True); t = np.clip(g + (t - g) * 1.45, 0, 1) * 1.06
    i = np.arange(64); d = np.minimum(np.minimum.outer(i, i), np.minimum.outer(63 - i, 63 - i)); e = np.where(d < 3, .55, 1.0); hi = np.zeros((64, 64)); hi[57:60, 4:60] = .16; hi[4:60, 4:7] = .10
    t = np.clip(t * e[None, ..., None] + hi[None, ..., None], 0, 1)
    return lib.new_image(src + "_b", np.concatenate([t.reshape(h // 16, w // 16, 64, 64, 3).transpose(0, 2, 1, 3, 4).reshape(h * 4, w * 4, 3), al], 2))

# 村莊：(jar 裡的檔名, 門口的 x, 起點 y)；x<0 在路左邊、門朝右，x>0 相反
HOUSES = [("houses/plains_small_farm_1", 5, 11), ("houses/plains_medium_house_1", -5, 12), ("houses/plains_big_house_1", 5, 22), ("houses/plains_large_farm_1", -5, 25), ("houses/plains_stable_1", 5, 34), ("houses/plains_library_2", -5, 36), ("houses/plains_butcher_shop_1", -5, 46), ("houses/plains_temple_4", 5, 51),
          ("houses/plains_small_house_5", 20, 14), ("houses/plains_small_house_2", -22, 15), ("houses/plains_weaponsmith_1", -22, 32), ("houses/plains_small_house_1", 19, 27), ("houses/plains_shepherds_house_1", 19, 40), ("houses/plains_small_house_8", -20, 47)]
LAMPS = [(-6, 10), (4, 20), (-6, 23), (4, 32), (-6, 45), (4, 49)]
PATH = lambda y: round(1.6 * math.sin(y * .16))
def ground(x, y):
    """路和房子附近是平的，外圍是草丘，兩側往後墊高成山坡，把盡頭那面牆包起來"""
    n = math.sin(x * .19 + 1) + math.cos(y * .17 + x * .07); a = max(0, abs(x) - 31) / 14; b_ = max(0, y - 57) / 6 * min(1, max(0, abs(x) - 15) / 3); e = max(a, b_); return int(min(18, e * 13 + min(1, e * 2) * n * 1.7)) if e > 0 else 0

def village(houses=HOUSES, lamps=LAMPS):
    """讀房子，回傳 [(x, y, z, 轉幾度, 名稱, 屬性)]；z=0 是地面上第一格"""
    z = zipfile.ZipFile(config.jar()); out = []; rg = np.random.default_rng(9)
    for f, X0, Y_ in list(houses) + [("plains_lamp_1", x, y) for x, y in lamps]:
        d = nbt.parse(z.read(f"data/minecraft/structure/village/plains/{f}.nbt")); pal = [(p["Name"].split(":")[1], {k: str(q).lower() for k, q in p.get("Properties", {}).items()}) for p in d["palette"]]; W = d["size"][2]
        e = next((b_["pos"][1] for b_ in d["blocks"] if pal[b_["state"]][0] == "jigsaw" and "entrance" in b_["nbt"].get("name", "")), 0)
        for b_ in d["blocks"]:
            n, p = pal[b_["state"]]; gx, gy, gz = b_["pos"]
            if n == "jigsaw": q = b_["nbt"]["final_state"].split(":")[-1]; n = q.split("[")[0]; p = dict(a.split("=") for a in q.split("[")[1][:-1].split(",")) if "[" in q else {}
            if n in ("air", "structure_void", "cave_air"): continue
            if n == "oak_log": p = p or {"axis": "y"}
            if n == "wheat": p = {"age": str(rg.choice([5, 6, 7, 7, 7]))}
            out.append((X0 - gx, Y_ + gz, gy - e, 90, n, p, (f, X0, Y_)) if X0 < 0 else (X0 + gx, Y_ + W - 1 - gz, gy - e, -90, n, p, (f, X0, Y_)))
    return out

def instance_states(ctx, name, meshes, pos, st, deg, gone=None):
    """每塊方塊一個點，放上對應狀態的網格；gone = 第幾格起消失"""
    c = ctx["coll"]; src = bpy.data.collections.new(name + "_src"); c.children.link(src); src.hide_render = src.hide_viewport = True
    for m in meshes: q = lib.add_obj(m.name, m, src, None); q["own_vis"] = 1
    a = {} if gone is None else dict(gone=np.asarray(gone, float)); o = lib.points(name, np.array(pos, float), c, ctx["root"], st=st, ry=np.radians(deg), **a); nt, geo, out = lib.geo_nodes(o, "GN_" + name)
    ci = nt.add("GeometryNodeCollectionInfo", {"Collection": src, "Separate Children": True, "Reset Children": True}, transform_space="ORIGINAL").outputs[0]
    i = nt.add("GeometryNodeInstanceOnPoints", {"Points": nt.add("GeometryNodeMeshToPoints", {"Mesh": geo}).outputs[0], "Instance": ci, "Pick Instance": True, "Instance Index": nt.add("FunctionNodeFloatToInt", {0: attr(nt, "st")}, rounding_mode="ROUND").outputs[0]})
    if gone is not None: nt.set(i.inputs["Selection"], cmp(nt, "LESS_THAN", frame(nt), attr(nt, "gone")))
    nt.set(i.inputs["Rotation"], nt.add("ShaderNodeCombineXYZ", {2: attr(nt, "ry")}).outputs[0]); nt.l.new(i.outputs[0], out); return o

def build(ctx):
    c, r, f0 = ctx["coll"], ctx["root"], ctx["f0"]; fr = ctx["frames"]; t = (fr - f0) / 30
    v = lib.Vox(51); R = v.r
    corridor(v, "stone_bricks", "polished_andesite", "glowstone")
    v.fill(rng(-16, 16), [7], rng(0, 9), lambda x, y, z: "cobblestone"); XX, YY = rng(-50, 50), rng(8, 74); H = {(x, y): ground(x, y) for x in XX for y in YY if not (y > Y1 and abs(x) < 17)}
    VB = [q for q in village() if (q[0], q[1]) in H]; own = {(x, y) for x, y, z, _, n, *_p in VB if z == -1 and n not in ("grass_block", "dirt")}; used = {(x, y) for x, y, *_ in VB}
    doors = [(X0, y) for (f, X0, _y), y in ((h_, next(q[1] for q in VB if q[4] == "oak_door" and abs(q[0] - h_[1]) < 6 and h_[2] <= q[1] < h_[2] + 17)) for h_ in HOUSES[:8] if "farm" not in h_[0] and "stable" not in h_[0])]      # 從路接一小段到門口
    spur = {(x, y) for X0, y in doors for x in rng(min(PATH(y), X0), max(PATH(y), X0)) if (x, y) not in own}
    for (x, y), h in H.items():
        if (x, y) not in own: v.s[x, y, h - 1] = "path" if abs(x - PATH(y)) < 2 or (x, y) in spur else R.choice(["stone", "stone", "andesite"]) if h > 9 + R.random() * 3 else "grass"
        if (x, y) in own: v.s[x, y, -2] = "dirt"; v.air.add((x, y, -1)); continue      # 農田、小路比地面矮一點，下面和旁邊要有土才不會透出天空
        v.air.add((x, y, h))
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            for k in range(H.get(q, h), h): v.air.add((*q, k)); v.s[x, y, k] = v.s.get((x, y, k), "stone" if k > 5 else "dirt")
    v.fill(rng(-16, 16), [Y1], rng(0, 15), lambda x, y, z: "stone_bricks" if (x + z) % 7 else "mossy_stone_bricks"); v.fill(rng(-17, 17), [Y1], [16], "stone_bricks")
    v.door(rng(-2, 2), 7, rng(0, 4), "polished_andesite"); v.door(rng(-2, 2), Y1, rng(0, 4), "polished_andesite")
    for x, y, z, _, n, *_p in VB:
        if n in ("grass_block", "dirt") and z >= 0: v.s[x, y, z] = "grass" if n == "grass_block" else "dirt"
    for x, y in ((-28, 25), (27, 22), (-30, 42), (30, 36), (28, 52), (-29, 55), (-27, 10), (33, 12), (-38, 33), (38, 28), (-36, 18), (37, 46), (16, 57), (-17, 58), (-41, 50), (42, 60)):
        h = H[x, y]; n = R.randint(5, 7)
        for dz in rng(n - 3, n + 1):
            w = 2 if dz < n else 1
            for i in rng(-w, w):
                for j in rng(-w, w):
                    if not (abs(i) == w and abs(j) == w and (w == 1 or R.random() < .5)): v.s[x + i, y + j, h + dz] = "leaves"
        v.fill([x], [y], rng(h, h + n - 1), "oak_log")
    prop = [(-5, 22, 0, "hay"), (-6, 22, 0, "hay"), (-5, 22, 1, "hay"), (-5, 11, 0, "hay"), (5, 33, 0, "hay"), (6, 33, 0, "hay"), (6, 33, 1, "hay"), (7, 33, 0, "hay"), (-6, 35, 0, "hay"), (-7, 35, 0, "hay"), (-6, 35, 1, "hay"), (6, 21, 0, "hay"), (7, 21, 0, "hay"), (4, 50, 0, "hay"), (-6, 58, 0, "hay"), (-5, 58, 0, "hay"), (-5, 58, 1, "hay"),
            (5, 21, 0, "pumpkin"), (-5, 34, 0, "pumpkin"), (4, 58, 0, "pumpkin"), (5, 58, 0, "pumpkin"), (-7, 22, 0, "pumpkin"), (-5, 45, 0, "pumpkin")]
    bz = {(x, y, z) for x, y, z, *_ in VB if z >= 0}
    for x, y, z, n in prop:
        if (x, y, z) not in bz: v.s[x, y, z] = n
    for x, y, z in list(v.s):
        if z >= H.get((x, y), 99):
            for d_ in lib.DIRS: q = (x + d_[0][0], y + d_[0][1], z + d_[0][2]); q in v.s or v.air.add(q)
    o = v.build("s09_texture_pack_shell", c, r)
    rg = np.random.default_rng(10)                                                # 野花野草
    for (x, y), h in H.items():
        if h < 9 and (x, y) not in used and (x, y, h) not in v.s and v.s.get((x, y, h - 1)) == "grass" and rg.random() < .16 + .1 * math.sin(x * .4) * math.cos(y * .3): VB.append((x, y, h, 0, str(rg.choice(["short_grass"] * 9 + ["poppy", "dandelion", "oxeye_daisy", "cornflower"])), {}))
    # 依螢幕位置選圖集的材質
    S, TH = split(t)
    def material(name, a, bimg, cut):
        m, nt = lib._mat(name); uv = nt.add("ShaderNodeUVMap", uv_map="UVMap").outputs[0]
        w = nt.add("ShaderNodeSeparateXYZ", {0: nt.add("ShaderNodeTexCoord").outputs["Window"]}); px, py = nt.math("MULTIPLY", nt.math("SUBTRACT", w.outputs[0], .5), 16 / 9), nt.math("SUBTRACT", w.outputs[1], .5)
        k = nt.math("GREATER_THAN", nt.math("ADD", nt.math("MULTIPLY", px, value(nt, ctx, "ca", np.cos(TH))), nt.math("MULTIPLY", py, value(nt, ctx, "sa", np.sin(TH)))), value(nt, ctx, "split", S))
        A, B = lib._tex(nt, a, uv), lib._tex(nt, bimg, uv); col = nt.add("ShaderNodeMix", {"Factor": k, 6: A.outputs[0], 7: B.outputs[0]}, data_type="RGBA").outputs[2]
        base = col if cut else nt.add("ShaderNodeVectorMath", {0: col, 1: nt.add("ShaderNodeAttribute", attribute_name="ao").outputs["Color"]}, operation="MULTIPLY").outputs[0]
        ro = nt.math("SUBTRACT", .9 if cut else nt.add("ShaderNodeAttribute", attribute_name="rough").outputs["Fac"], nt.math("MULTIPLY", k, .5)); em = nt.math("ADD", nt.add("ShaderNodeAttribute", attribute_name="emit").outputs["Fac"], nt.math("MULTIPLY", k, .06))
        lib._principled(nt, base, ro, col, em)
        if cut:
            q = next(n for n in nt.n if n.type == "OUTPUT_MATERIAL"); s_ = q.inputs[0].links[0].from_socket; nt.l.new(nt.add("ShaderNodeMixShader", {0: nt.math("GREATER_THAN", A.outputs[1], .1), 1: nt.add("ShaderNodeBsdfTransparent").outputs[0], 2: s_}).outputs[0], q.inputs[0])
        return m
    o.data.materials[0] = material("MC_Split", bpy.data.images["atlas"], atlas_b(), False)
    # 房子和植物：每種方塊狀態一個來源網格
    B_ = [q for q in VB if q[4] not in ("grass_block", "dirt", "water", "lava")]; key = lambda q: (q[4], tuple(sorted(q[5].items()))); ST = sorted({key(q) for q in B_}); I = {k: i for i, k in enumerate(ST)}
    meshes, F, atlas, *_ = mcmodel.build([(n, dict(p)) for n, p in ST], "village", tint=np.array([121, 192, 90]) / 255, glow={"torch": 1.1, "short_grass": .6, "wheat_stage7": .12}); material("MC_Model_village", atlas, atlas_b(atlas.name), True)
    instance_states(ctx, "village", meshes, [(q[0], q[1] + .5, q[2]) for q in B_], [I[key(q)] for q in B_], [q[3] for q in B_])
    from stations.s12_cathedral import water
    W_ = [q for q in VB if q[4] == "water"]; wi = lib.new_image("pond", water()); me = quads("village_water", [[(x - .5, y, z + .88), (x + .5, y, z + .88), (x + .5, y + 1, z + .88), (x - .5, y + 1, z + .88)] for x, y, z, *_ in W_], material("MC_SplitWater", wi, atlas_b(wi.name), True)); me.attributes.new("emit", "FLOAT", "FACE").data.foreach_set("value", np.full(len(W_), .1, np.float32)); lib.add_obj("village_water", me, c, r)
    print("VILLAGE09", len(B_), "blocks", len(ST), "states, no model:", sorted({k[0] for k, f in zip(ST, F) if not f}))
    # 分隔線與標籤：固定在鏡頭前
    cam = ctx["camobj"]; H = 1.0125; ln = lib.add_obj("split_line", lib.boxes_mesh("split_line", [(-.0022, -1.4, -.001, .0022, 1.4, .001)], "MC_Text"), c, cam, (0, 0, -1)); n = np.stack([np.cos(TH), np.sin(TH)], 1)
    for i in (0, 1): lib.bake(ln, "location", i, fr, n[:, i] * S * H)
    lib.bake(ln, "rotation_euler", 2, fr, TH)
    flat("MC_White", (1, 1, 1), 1.0); ln.data.materials[0] = bpy.data.materials["MC_White"]; a, e = f0 + round(b(2) * 30), f0 + round(b(18) * 30); lib.show(ln, a, e)
    for s, side in (("Vanilla", -1), ("HD Pack", 1)):                              # 標籤永遠是正的，繞著線走
        q = lib.text(c, cam, "pack_" + s, s, .0030, (0, 0, -1), "MC_White"); q.rotation_euler = (-math.pi / 2, 0, 0); hw = q.dimensions.x / 2 + .015
        h = lib.add_obj("pack_bg_" + s, lib.boxes_mesh("pack_bg_" + s, [(-hw, -.012, -.004, hw, .058, -.003)], "MC_UIBoard"), c, cam, (0, 0, -1)); d = side * (.05 + hw * abs(n[:, 0]) + .05 * abs(n[:, 1]))
        for o_ in (q, h):
            lib.show(o_, a, e); lib.bake(o_, "location", 0, fr, n[:, 0] * (S * H + d) + n[:, 1] * .30); lib.bake(o_, "location", 1, fr, n[:, 1] * (S * H + d) - n[:, 0] * .30 - .025)
    # 盡頭牆上的 MV
    vid = Video(ctx, "pack_video", -4.5, DUR + .6, 320, 180, 16); mt, n2 = lib._mat("MC_PackTV"); u = n2.add("ShaderNodeSeparateXYZ", {0: n2.add("ShaderNodeUVMap", uv_map="UVMap").outputs[0]})
    n2.add("ShaderNodeOutputMaterial", {0: n2.add("ShaderNodeEmission", {0: vid.color(n2, u.outputs[0], u.outputs[1])}).outputs[0]})
    lib.add_obj("pack_tv", quads("pack_tv", [[(-6.8, Y1 - .05, 8), (6.8, Y1 - .05, 8), (6.8, Y1 - .05, 15.65), (-6.8, Y1 - .05, 15.65)]], mt), c, r)
    lib.sign(c, r, ctx["no"], TITLE, 7); lib.light(c, r, "s9_corridor", "POINT", (0, 3, 6), 260, (1, .85, .65)); lib.light(c, r, "s9_sky", "AREA", (0, 34, 30), 5200, (.8, .9, 1), 60, 56, shadow=False)
