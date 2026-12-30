"""房子自己長出來：照 Axiom 模組 Animated Rebuild 的做法（建築縮時影片常用），從最後面沿著相鄰方塊往前擴散，方塊原地出現；中間像按復原一樣倒退一次。
建築：Moog's Voyager Structures（作者 FinnDog，出處見 assets/structures/SOURCE.txt）。"""
import heapq, math, os
import bpy
import numpy as np
import lib, mcmodel, nbt, song
from beat import b
from kit import attr, layer, quads, ss, value
from lib import rng

TITLE = "Building\nAnimation"
BARS = 5; DUR = b(BARS * 4); LEAD = 140
NO_BLUR = (-.6, 1.1)
YC, XC = 26, 17                          # 教堂正面離傳送門多遠、教堂中線在檔案裡的 z
SIGN_LEAD = 560                          # 牌子從 11 站一進門就看得到，要比整站早出現
# (拍, 蓋到多少)：一路長，第 6.5 拍倒退一拍，再長到完
STEPS = [(3, 0), (4, .13), (5, .29), (6, .47), (6.5, .55), (7.5, .20), (8.5, .42), (9.5, .66), (10.5, .87), (11.5, 1.)]
if song.SHORTS: BARS = 3; DUR = b(BARS * 4); LEAD = 60; STEPS = [((q - 2) * .86, v) for q, v in STEPS]
def front(t):
    """第 t 秒蓋到多少：速度連續（單調三次曲線），不會一頓一頓"""
    T, V = (np.array(q, float) for q in zip(*STEPS)); X = np.array([b(q) for q in T]); h = np.diff(X); s = np.diff(V) / h; m = np.zeros(len(X))
    for i in range(1, len(s)): m[i] = 0 if s[i - 1] * s[i] <= 0 else 2 * s[i - 1] * s[i] / (s[i - 1] + s[i])
    i = np.clip(np.searchsorted(X, t, "right") - 1, 0, len(h) - 1); u = np.clip((t - X[i]) / h[i], 0, 1)
    return (2 * u**3 - 3 * u**2 + 1) * V[i] + (u**3 - 2 * u**2 + u) * h[i] * m[i] + (3 * u**2 - 2 * u**3) * V[i + 1] + (u**3 - u**2) * h[i] * m[i + 1]
# 擴散到下一格要多久：同種方塊、不同方塊、空氣、隨機加多少；往上再乘 UP
SAME, DIFF, AIR, RAND, UP = .35, .8, 1.3, .9, 1.3
def spread(P, kind, start, rg):
    """從 start 一格一格擴散到整棟，回傳每塊輪到的時間"""
    Q = P.astype(int); lo = Q.min(0) - 1; n = np.ptp(Q, axis=0) + 3; g = np.full(n, -1); g[tuple((Q - lo).T)] = kind; rnd = rg.random(n) * RAND; D = np.full(n, np.inf); a = tuple(np.clip(np.array(start) - lo, 0, n - 1)); D[a] = 0; H = [(0., a)]
    while H:
        d, p = heapq.heappop(H)
        if d > D[p]: continue
        for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            q = (p[0] + dx, p[1] + dy, p[2] + dz)
            if min(q) < 0 or q[0] >= n[0] or q[1] >= n[1] or q[2] >= n[2]: continue
            e = d + ((AIR if g[q] < 0 else SAME if g[q] == g[p] else DIFF) + rnd[q]) * (UP if dz else 1)
            if e < D[q]: D[q] = e; heapq.heappush(H, (e, q))
    return D[tuple((Q - lo).T)]
MID = (0, YC + 21, 11)
EXIT = (0, 110, 0, 0)

def look(p, q=MID): d = [q[i] - p[i] for i in range(3)]; return math.degrees(math.atan2(-d[0], d[1])), math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))
def keys():
    if song.SHORTS: return [(t, p, *look(p, (0, y, z))) for t, p, y, z in ((0.0, (0, -1, 21), 24, 0), (.8, (-1, -5, 16.5), 40, 3), (1.8, (-4, -8, 14.5), 47, 8), (3.2, (-8, -9, 15.5), 47, 12), (4.7, (-3, -11, 16.5), 47, 14), (6.3, (3, -13, 17.5), 47, 15))]
    K = [(0.0, (0, .3, 2.3), 0, 2), (.7, (0, 3.0, 2.7), 0, 3)]
    for t, p, z in ((1.9, (-8, 5, 6), 5), (3.2, (-20, 5, 12), 8), (5.0, (-20, -2, 17), 11), (7.2, (-9, -8, 19), 14), (10.4, (5, -10, 19), 15)): K.append((t, p, *look(p, (*MID[:2], z))))
    y = [k[2] for k in K]                                                     # 角度連續，不會繞遠路
    for i in range(1, len(y)):
        while y[i] - y[i - 1] > 180: y[i] -= 360
        while y[i] - y[i - 1] < -180: y[i] += 360
    return [(k[0], k[1], a, k[3]) for k, a in zip(K, y)]

def water():
    """遊戲的水是灰階貼圖再染色；取第一格"""
    im = bpy.data.images.load(os.path.join(lib.TEX, "block__water_still.png"), check_existing=True); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[h - 16:, :16].copy(); a[..., :3] *= np.array([63, 118, 228]) / 255 * 1.25; a[..., 3] = 1; return np.clip(a, 0, 1)

def cathedral():
    d = nbt.parse(open(os.path.join(lib.ROOT, "assets", "structures", "mvs_cathedral.nbt"), "rb").read()); pal = d["palette"]; nm = [q["Name"].split(":")[1] for q in pal]
    skip = {i for i, n in enumerate(nm) if n in ("air", "cave_air", "structure_void", "jigsaw", "structure_block", "cobweb")}
    B = [(q["pos"], q["state"]) for q in d["blocks"] if q["state"] not in skip]; used = sorted({s for _, s in B}); I = {s: i for i, s in enumerate(used)}
    return np.array([p for p, _ in B]), np.array([I[s] for _, s in B]), [(nm[s], {k: str(v).lower() for k, v in pal[s].get("Properties", {}).items()}) for s in used]

def build(ctx):
    c, r, f0 = ctx["coll"], ctx["root"], ctx["f0"]; rg = np.random.default_rng(4)
    # 草地與四周小山
    on_ = f0 + 12
    if song.SHORTS: on_ = int(ctx["frames"][np.nonzero((ctx["cam"][:, 2] < 35) & (ctx["frames"] > f0 - 90))[0][0]]); ctx["vis"] = (on_, f0 + round(DUR * 30) + 45)      # 和上一站在雲裡交接
    v = lib.Vox(81); X, Y = 92, (-14, 142); cx, cy = 0, YC + 21
    def h(x, y):
        """中間平地、外圈一階一階的丘陵，最外面是山；門口那一帶保持平的"""
        if y <= 12 and abs(x) <= 10: return 0
        d = math.hypot(x - cx, (y - cy) / 1.05); n = math.sin(x * .11 + 1) + math.cos(y * .13 + x * .05) + .6 * math.sin(x * .27 - y * .19); e = max(0, d - 42) / 18; m = max(0, d - 62) / 30
        return int(min(6, e * 3 + min(e, 1) * n * 1.3) + m * m * 9 + min(m, 1) * (n * 3.2 + 3 * math.sin(x * .41 + y * .33)) + min(m, 1) * 5)
    def pond(x, y): return ((x - 29) / 9) ** 2 + ((y - 23) / 7.5) ** 2 + .12 * math.sin(x * 1.3 + y) < 1
    H = {(x, y): -2 if pond(x, y) else max(0, h(x, y)) for x in rng(-X, X) for y in rng(*Y)}
    back = lib.Vox(82)                       # 傳送門後面的地：鏡頭出來之後才出現，免得和上一站的地板重疊
    for (x, y), z in H.items():
        path = abs(x) < 2 and 1 <= y < YC + 1; g = back if y < 0 else v; g.s[x, y, z - 1] = "path" if path else "sand" if z < 0 or any(H.get((x + i, y + j), 0) < 0 for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))) else "snow" if z > 17 + v.r.random() * 3 else v.r.choice(["stone", "stone", "andesite"]) if z > 12 + v.r.random() * 3 else "grass"; g.air.add((x, y, z))
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            for k in range(H.get(q, z), z): g.air.add((*q, k)); g.s[x, y, k] = g.s.get((x, y, k), "stone" if k > 5 else "dirt")
    tr = v.r
    for x, y in ((-46, 20), (-52, 44), (-47, 70), (-34, 92), (-10, 101), (18, 100), (44, 84), (52, 58), (48, 30), (36, 8), (-34, 4), (-22, 3), (24, 3), (55, 74), (-56, 60), (-40, 33), (-44, 57), (-24, 88), (6, 104), (31, 92), (48, 71), (43, 45), (50, 18), (-58, 32), (-50, 82), (60, 40), (-38, 14), (36, 100), (-22, 104)):
        z = H[x, y]; n = tr.randint(5, 7)
        for dz in rng(n - 3, n + 1):
            w = 2 if dz < n else 1
            for i in rng(-w, w):
                for j in rng(-w, w):
                    if not (abs(i) == w and abs(j) == w and (w == 1 or tr.random() < .5)): v.s[x + i, y + j, z + dz] = "leaves"
        for k in range(z, z + n): v.s[x, y, k] = "oak_log"
    for x in rng(-2, 2) if not song.SHORTS else ():
        for z in rng(-1, 4):
            if abs(x) == 2 or z in (-1, 4): back.s[x, -1, z] = "obsidian"
    back.air.update({(x + d[0][0], -1 + d[0][1], z + d[0][2]) for x in rng(-2, 2) for z in rng(0, 4) for d in lib.DIRS}); bk = back.build("cath_back", c, r); lib.show(bk, on_, f0 + round(DUR * 30) + 45)
    solid = set(v.s)
    for (x, y, z) in list(solid):
        if z > H[x, y] - 1:
            for d in lib.DIRS: q = (x + d[0][0], y + d[0][1], z + d[0][2]); q in solid or v.air.add(q)
    sh = v.build("s12_cathedral_shell", c, r)
    for k_, m0 in enumerate(sh.data.materials):                               # 遠處的霧：和遊戲一樣，越遠越接近天空的顏色，山才不會和教堂混在一起
        m = m0.copy(); m.name = "MC_Fog_" + m0.name; sh.data.materials[k_] = m; nt = lib.NT(m.node_tree); o_ = next(q for q in nt.n if q.type == "OUTPUT_MATERIAL"); src_ = o_.inputs[0].links[0].from_socket
        fog = nt.math("MULTIPLY", nt.math("DIVIDE", nt.math("SUBTRACT", nt.add("ShaderNodeCameraData").outputs["View Distance"], 72), 110, clamp=True), .75)
        nt.l.new(nt.add("ShaderNodeMixShader", {0: fog, 1: src_, 2: nt.add("ShaderNodeEmission", {0: (.6, .77, 1, 1), 1: 1.0}).outputs[0]}).outputs[0], o_.inputs[0])
    # 水池、花草、方塊雲
    from kit import flat, img, sprite; pr = np.random.default_rng(12); show = lambda o_: lib.show(o_, on_ if song.SHORTS else f0 - 10, f0 + round(DUR * 30) + 45)
    m, nt = lib._mat("MC_PondWater"); tx = lib._tex(nt, lib.new_image("pond", water()), nt.add("ShaderNodeUVMap", uv_map="UVMap").outputs[0]); lib._principled(nt, tx.outputs[0], .12, tx.outputs[0], .12)
    show(lib.add_obj("pond", quads("pond", [[(x - .5, y - .5, -.12), (x + .5, y - .5, -.12), (x + .5, y + .5, -.12), (x - .5, y + .5, -.12)] for (x, y), z in H.items() if z < 0], m), c, r))
    free = [(x, y, z) for (x, y), z in H.items() if 0 <= z < 9 and y > -12 and (x, y, z) not in v.s and v.s.get((x, y, z - 1), back.s.get((x, y, z - 1))) == "grass" and math.hypot(x, y - cy) < 66]
    free = np.array(free, float); patch = np.sin(free[:, 0] * .31 + 2) + np.cos(free[:, 1] * .27) + .5 * np.sin(free[:, 0] * .13 - free[:, 1] * .17); u = pr.random(len(free)); g_ = np.array([105, 200, 70]) / 255
    cross = [[(-.35, -.35, 0), (.35, .35, 0), (.35, .35, 1), (-.35, -.35, 1)], [(-.35, .35, 0), (.35, -.35, 0), (.35, -.35, 1), (-.35, .35, 1)]]
    pick = [("short_grass", u < np.where(patch > .3, .30, .08), g_)]; w_ = pr.random(len(free)); fl = (u >= .30) & (patch > .9) & (w_ < .22); kd = np.floor((free[:, 0] // 9 * 7 + free[:, 1] // 9 * 3) % 4)
    pick += [(n, fl & (kd == q), (1, 1, 1)) for q, n in enumerate(("poppy", "dandelion", "cornflower", "oxeye_daisy"))]
    cl = [(x, y, 56, x + 8, y + 8, 59) for x in range(-176, 176, 8) for y in range(8, 184, 8) if math.sin(x * .045 + 1.3) + math.sin(y * .06 + x * .02) + .8 * math.sin(x * .11 - y * .09) > .95]
    flat("MC_Cloud", (.9, .93, .97), .62); o_ = lib.add_obj("clouds", lib.boxes_mesh("clouds", cl, "MC_Cloud"), c, r); o_.visible_shadow = False; show(o_); lib.bake(o_, "location", 0, ctx["frames"], (ctx["frames"] - f0) / 30 * .6)
    # 教堂：每種方塊狀態一個來源網格，一塊一塊出現（沒有縮放）
    P, st, states = cathedral(); P = P[:, [2, 0, 1]].astype(float); P[:, 0] -= XC; P[:, 1] += YC; meshes, F, atlas, TI, AC, AR = mcmodel.build(states, "cath")
    names = {n: i for i, n in enumerate(dict.fromkeys(q[0] for q in states))}; d = spread(P, np.array([names[states[i][0]] for i in st]), (0, int(P[:, 1].max()), 0), rg)      # 從最後面開始，往鏡頭這邊長，才不會被正面擋住
    d = d / d.max(); rk = np.searchsorted(np.sort(d), d) / len(d); th = .02 + .97 * (d + rk) / 2
    fr = ctx["frames"]; ft = front((fr - f0) / 30)
    # 草和花：方塊蓋到哪裡，那一格的草才消失；倒退時跟著回來
    top = {}
    for (x, y, z), q in zip(P.astype(int).tolist(), th): top[x, y] = min(top.get((x, y), 9), q)
    for n, k, tint in pick:
        Q, on, off = [], [], []
        for x, y, z in free[k]:
            q = top.get((int(x), int(y))); w = np.concatenate([[False], np.ones(len(fr), bool) if q is None else ft < q, [False]]); e = np.nonzero(np.diff(w.astype(np.int8)))[0]; jit = pr.uniform(-.2, .2, 2)
            for a_, b_ in zip(e[::2], e[1::2]): Q.append((x + jit[0], y + .5 + jit[1], z)); on.append(fr[a_] if a_ else -1e6); off.append(fr[b_] if b_ < len(fr) else 1e7)
        o_ = layer(ctx, "plant_" + n, np.array(Q), quads("plant_" + n, cross, sprite("MC_Plant_" + n, img("block__" + n), 1.15 if n == "short_grass" else .85, tuple(tint))), on=on, off=off); o_.visible_shadow = False; show(o_)
    src = bpy.data.collections.new("cath_src"); c.children.link(src); src.hide_render = True; src.hide_viewport = True
    for m in meshes: q = lib.add_obj(m.name, m, src, None); q["own_vis"] = 1
    o = lib.points("cathedral", P + [0, .5, 0], c, r, th=th, st=st); nt, geo, out = lib.geo_nodes(o, "GN_Cathedral"); from kit import cmp
    ci = nt.add("GeometryNodeCollectionInfo", {"Collection": src, "Separate Children": True, "Reset Children": True}, transform_space="ORIGINAL").outputs[0]
    i = nt.add("GeometryNodeInstanceOnPoints", {"Points": nt.add("GeometryNodeMeshToPoints", {"Mesh": geo}).outputs[0], "Selection": cmp(nt, "GREATER_EQUAL", value(nt, ctx, "front", ft, "CONSTANT"), attr(nt, "th")), "Instance": ci, "Pick Instance": True, "Instance Index": nt.add("FunctionNodeFloatToInt", {0: attr(nt, "st")}, rounding_mode="ROUND").outputs[0]}); nt.l.new(i.outputs[0], out)
    print("CATHEDRAL", len(P), "blocks", len(states), "states, no model:", sorted({s[0] for s, f in zip(states, F) if not f}))
    if song.SHORTS:                      # 沒有傳送門；牌子放大兩倍（一格就是一個方塊），立在草地上
        q = lib.add_obj("sign_root", None, c, r, (0, 10, 1)); q.scale = (2, 2, 2); q["f0"] = f0; lib.sign(c, q, ctx["no"], TITLE, 0, 0)
        g = lib.Vox(83); g.fill([-5, 5], [10], [0], "spruce_log"); g.build("sign_posts", c, r, all_faces=True); lib.light(c, r, "s12_sky", "AREA", (-30, 10, 70), 30000, (.85, .92, 1), 70, 70, rot=(math.radians(25), math.radians(-25), 0), shadow=False); return
    # 穿過傳送門時畫面蓋上一層紫色漩渦
    from stations.s11_frame_stack import portal_material, portal
    n0 = set(c.objects); portal(ctx, -.5); [lib.show(o_, f0 + 12, f0 + round(DUR * 30) + 45) for o_ in set(c.objects) - n0]
    t_ = (ctx["frames"] - f0) / 30; q = lib.add_obj("portal_overlay", quads("portal_overlay", [[(-.32, -.18, 0), (.32, -.18, 0), (.32, .18, 0), (-.32, .18, 0)]], portal_material(ctx, "MC_PortalOverlay", ss(t_, -.55, -.12) * (1 - ss(t_, .1, 1.0)), (8, 4.5))), c, ctx["camobj"], (0, 0, -.3)); lib.show(q, f0 - 17, f0 + 31)
    n0 = set(c.objects); lib.sign(c, r, ctx["no"], TITLE, -1); [lib.show(o_, f0 - SIGN_LEAD, f0 + 5) for o_ in set(c.objects) - n0]; lib.light(c, r, "s12_sky", "AREA", (-30, 10, 70), 30000, (.85, .92, 1), 70, 70, rot=(math.radians(25), math.radians(-25), 0), shadow=False)
