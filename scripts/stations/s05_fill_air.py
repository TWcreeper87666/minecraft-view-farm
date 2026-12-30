"""指令站：/execute at @a run fill ~10 ~10 ~10 ~-10 ~-10 ~-10 air。
玩家飛過村莊，每一刻都把自己周圍 21x21x21 清成空氣；整條溝由玩家的實際路徑逐刻算出來。"""
import math, random
import bpy
import numpy as np
import clip, lib, mcmodel
from beat import b
from lib import rng
from player import Player
from stations.s01_sand_spiral import attr, cmp, instances
from stations.s09_texture_pack import instance_states, village

TITLE = "Insane Commands"
CMD = "/execute at @a run fill ~10 ~10 ~10 ~-10 ~-10 ~-10 air"
BARS = 5; DUR = b(BARS * 4); LEAD = 300
Y1 = 92                                  # 山谷盡頭的牆
EXIT = (0, Y1 + 1, 0, 0)
T_CMD, T_STOP = b(4), b(14)              # 指令生效、玩家停下
BOTTOM = -9

def ss(t, a, b_): x = np.clip((np.asarray(t, float) - a) / (b_ - a), 0, 1); return x * x * (3 - 2 * x)

_t = np.linspace(0, DUR + 4, 4001)
_v = 10.9 * ss(_t, T_CMD + .1, T_CMD + .9) * (1 - ss(_t, T_STOP - .7, T_STOP)); _y = 25 + np.concatenate([[0], np.cumsum(_v[:-1] * np.diff(_t))])   # 創造飛行最高每秒 10.9 格

def fly(t):
    """玩家位置：先站著，再飛起來，左右微微繞"""
    y = np.interp(t, _t, _y); return 3.2 * np.sin((y - 25) / 9.5), y, 4.0 * ss(t, b(2), b(4) - .1) + .5 * np.sin((y - 25) / 6)

Y_PIC = int(math.floor(fly(b(8))[1])) + 10   # 第 8 拍撞穿 MV 畫面

def keys():
    K = [(0.0, (0, 0, 2.5), 0, 11), (1.0, (0, 6.0, 3.0), 0, 7), (2.1, (0, 11.0, 5.2), 0, 2)]
    for t in (3.2, 4.2, 5.2, 6.2, 7.2):
        x, y, z = (float(v) for v in fly(t)); K.append((t, (x * .55 + 1.2, y - 10.5, 8.6), 2, -13))
    return K + [(8.4, (3.4, Y1 - 21, 7.8), 4, -9), (9.5, (1.2, Y1 - 8.5, 4.2), 3, -4), (10.2, (0, Y1 - 1.5, 2.7), 0, 2)]

# 遊戲裡的平原村莊建築（從使用者的 jar 讀）：(檔名, 門口的 x, 起點 y)；x<0 在路左邊
HOUSES = [("houses/plains_small_farm_1", -5, 15), ("houses/plains_small_house_5", -5, 27), ("houses/plains_library_1", 5, 25), ("houses/plains_temple_3", -5, 38), ("houses/plains_butcher_shop_2", -5, 55), ("houses/plains_medium_house_1", 5, 55), ("houses/plains_large_farm_1", -5, 65), ("houses/plains_small_house_8", 5, 68),
          ("houses/plains_small_house_1", 19, 24), ("houses/plains_small_house_3", -19, 21), ("houses/plains_small_house_2", 19, 38), ("houses/plains_small_house_7", -19, 36), ("houses/plains_weaponsmith_1", 20, 56), ("houses/plains_small_house_4", -21, 66)]
LAMPS = [(4, 20), (-6, 36), (4, 45), (4, 80)]

def ground(x, y):
    e = min(1, max(0, (y - 11) / 6), max(0, (Y1 - 4 - y) / 5))                # 出入口附近是平的
    return int(round(e * (1.3 * math.sin(x * .17 + 1) * math.cos(y * .13) + 1.1 * math.sin(x * .07 - y * .09)) * min(1, abs(x) / 5)))

def world():
    R = random.Random(11); W = {}; H = {}; M = []; VB = village(HOUSES, LAMPS); foot = {}
    for f, X0, Y_ in HOUSES + [("lamp", x, y) for x, y in LAMPS]:              # 每棟房子的地基整平到同一個高度
        q = [(b_[0], b_[1]) for b_ in VB if (X0 < 0) == (b_[0] < 0) and Y_ <= b_[1] < Y_ + 17 and abs(b_[0]) >= abs(X0) and b_[6] == (f if f != "lamp" else "plains_lamp_1", X0, Y_)]; h0 = max(ground(*k) for k in q)
        for x, y in q:
            for i in (-1, 0, 1):
                for j in (-1, 0, 1): foot[x + i, y + j] = max(foot.get((x + i, y + j), -9), h0) if (i or j) else h0
    for x in rng(-31, 31):
        for y in rng(9, Y1 - 1):
            h = H[x, y] = foot.get((x, y), ground(x, y)); deep = BOTTOM if abs(x) < 17 else h - 3
            for z in range(deep, h):
                d = h - 1 - z
                W[x, y, z] = "grass" if d == 0 else "dirt" if d < 3 else R.choices(["stone", "andesite", "coal_ore", "iron_ore", "gold_ore", "diamond_ore"], [80, 9, 5, 3, 1, .6])[0]
            if abs(x + round(2 * math.sin(y * .1))) < 2: W[x, y, h - 1] = "path"
    solid = set()
    for x, y, z, deg, n, p, _ in VB:
        k = (x, y, z + H[x, y]); solid.add((x, y))
        if n in ("grass_block", "dirt"):
            if z >= 0: W[k] = "grass" if n == "grass_block" else "dirt"
        elif n in ("water", "lava"): W.pop(k, None); M.append((*k, 0, "water", {}))
        else: W.pop(k, None); M.append((*k, deg, n, p))
    def tree(x, y):
        h = H.get((x, y), 0); n = R.randint(4, 6)
        for dz in rng(n - 2, n + 1):
            r = 2 if dz < n else 1
            for i in rng(-r, r):
                for j in rng(-r, r):
                    if abs(i) == r and abs(j) == r and (r == 1 or R.random() < .6): continue
                    if (x + i, y + j) in H: W.setdefault((x + i, y + j, h + dz), "leaves")
        for z in range(h, h + n): W[x, y, z] = "oak_log"
    for x, y in ((-17, 20), (18, 22), (-22, 31), (23, 31), (-7, 71), (12, 74), (-15, 77), (20, 79), (3, 53 + 1), (-17, 53), (25, 55), (-26, 58), (21, 14), (-24, 14), (8, 80), (-8, 82), (16, 84), (-20, 60), (26, 80)):
        if not any((x + i, y + j) in solid for i in rng(-3, 3) for j in rng(-3, 3)): tree(x, y)
    for x, y, k in ((-4, 25, 2), (-5, 25, 1), (4, 23, 1), (5, 23, 2), (4, 53, 2), (5, 53, 1), (-5, 63, 2), (-6, 63, 1), (4, 67, 1), (12, 22, 1)):
        for z in range(k):
            if (x, y) not in solid: W[x, y, H[x, y] + z] = "hay"
    for x, y in ((-6, 25), (4, 24), (-5, 53), (6, 53)):
        if (x, y) not in solid: W[x, y, H[x, y]] = "pumpkin"
    busy = {k for k in W} | {m[:3] for m in M}
    for (x, y), h in H.items():                                                # 野花野草
        if (x, y, h) not in busy and W.get((x, y, h - 1)) == "grass" and R.random() < .15 + .09 * math.sin(x * .4) * math.cos(y * .3) and not (abs(x) < 7 and y < 15): M.append((x, y, h, 0, R.choice(["short_grass"] * 9 + ["poppy", "dandelion", "oxeye_daisy", "cornflower"]), {}))
    return W, M

def build(ctx):
    c, r, f0 = ctx["coll"], ctx["root"], ctx["f0"]; T = lib.TILE
    # 山壁和走廊（不會被破壞）
    v = lib.Vox(12); q = v.r
    rock = lambda x, y, z: "grass" if z == 27 else "stone" if (z + int(1.5 * math.sin(x * .2 + y * .15))) % 9 < 6 else q.choice(["andesite", "stone", "cobblestone"])
    inner = lambda x, y, z: "oak_log" if z == 0 or abs(x) == 4 and y in (1, 6) else "oak_planks"
    v.room(-3, 3, 0, 7, 0, 7, inner, "cobblestone", "oak_planks", ends=(False, False))
    v.room(-31, 31, 9, Y1 - 1, 0, 27, rock, lambda x, y, z: None)
    for y in rng(9, Y1 - 1):
        for sx in (-1, 1):
            for z in rng(-4, -1):                                              # 山壁往地下延伸，低窪處才不會露出天空
                v.s[sx * 32, y, z] = "stone"; v.air.add((sx * 31, y, z))
            for z in rng(-3, 27):
                n = 1.6 + 1.5 * math.sin(y * .21 + sx) + 1.1 * math.sin(z * .35 + y * .11) + (z < 5) * 1.5
                for k in range(max(0, int(n))): v.s[sx * (31 - k), y, z] = rock(sx * 31, y, z)
    v.air.update({(sx * k, y, z) for sx in (-1, 1) for k in rng(24, 31) for y in rng(9, Y1 - 1) for z in rng(-4, -1)})       # 凸出的岩石在地面以下也要有面，不然會破洞
    v.door(rng(-2, 2), 8, rng(0, 4), "cobblestone"); v.door(rng(-2, 2), Y1, rng(0, 4), "cobblestone")
    v.fill([-4, 4], [1, 6], [3], "glowstone")
    for z in rng(-2, -1): v.s[3, 14, z] = "stone"
    v.s[3, 14, 0] = "repeat_cmd"; v.air.update({(x, y, z) for x in rng(1, 6) for y in rng(12, 14) for z in (0, 1, 2)})     # 重複型指令方塊（設成永遠啟動，不用紅石），在清除範圍外
    v.build("s05_fill_air_shell", c, r)
    # MV 畫面：用素色方塊蓋在路上，玩家直接穿過去
    W, M = world(); w, h = 32, 24
    pal = [n for n in lib.PALETTE if n.endswith(("_concrete", "_wool", "terracotta")) and not n.startswith(("magenta", "pink", "purple"))]
    a = clip.shrink(clip.frames(ctx["mv"] + b(8), 1, 30, w * 16, h * 16, "400:300:500:110"), w, h)
    pic = clip.nearest(np.clip((a - .5) * 1.15 + .52, 0, 1), [lib.PALETTE[n] for n in pal])[0]
    P = {(x - w // 2, Y_PIC, z): pal[pic[z, x]] for x in range(w) for z in range(h)}
    for k in [k for k in W if k[1] in (Y_PIC - 1, Y_PIC, Y_PIC + 1) and k[2] >= 0 and abs(k[0]) <= 17]: del W[k]
    W.update(P); M = [m for m in M if not (abs(m[1] - Y_PIC) <= 1 and abs(m[0]) <= 17)]
    # 每塊方塊第幾刻被清掉
    K = np.array(list(W)); tk = np.arange(0, int((DUR + 1.5 - T_CMD) * 20)); X, Y, Z = fly(T_CMD + tk / 20)
    px, py, pz = np.floor(X + .5), np.floor(Y), np.floor(Z + 1e-6)
    def when(K):
        g = np.full(len(K), 10**6)
        for n in tk[::-1]: g[(abs(K[:, 0] - px[n]) <= 10) & (abs(K[:, 1] - py[n]) <= 10) & (abs(K[:, 2] - pz[n]) <= 10)] = n
        return g
    WT = [m for m in M if m[4] == "water"]; M = [m for m in M if m[4] != "water"]
    gone = when(K); at = lambda g: np.where(g < 10**6, f0 + np.ceil((T_CMD + g / 20) * 30 - 1e-6), 1e7)
    key = lambda m: (m[4], tuple(sorted(m[5].items()))); ST = sorted({key(m) for m in M}); I = {k: i for i, k in enumerate(ST)}; mg = when(np.array([m[:3] for m in M]))
    for i in {i for i, m in enumerate(M) if m[4] in ("short_grass", "poppy", "dandelion", "oxeye_daisy", "cornflower", "tall_grass", "wheat", "torch")}: mg[i] = min(mg[i], when(np.array([[*M[i][:2], M[i][2] - 1]]))[0])      # 底下的方塊沒了，花草也會掉
    meshes, *_ = mcmodel.build([(n, dict(p)) for n, p in ST], "hamlet", tint=np.array([121, 192, 90]) / 255, glow={"torch": 1.1, "short_grass": .6, "wheat_stage7": .12})
    from kit import layer, quads
    from stations.s12_cathedral import water
    mw, nt = lib._mat("MC_FarmWater"); tx = lib._tex(nt, lib.new_image("pond", water()), nt.add("ShaderNodeUVMap", uv_map="UVMap").outputs[0]); lib._principled(nt, tx.outputs[0], .12, tx.outputs[0], .12)
    layer(ctx, "farm_water", [(m[0], m[1] + .5, m[2] + .88) for m in WT], quads("farm_water", [[(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)]], mw), off=at(when(np.array([m[:3] for m in WT]))))
    instance_states(ctx, "hamlet", meshes, [(m[0], m[1] + .5, m[2]) for m in M], [I[key(m)] for m in M], [m[3] for m in M], at(mg))
    G = dict(zip(W, gone)); keep = []
    for i, k in enumerate(W):                                                  # 只留看得到、或挖開後會看到的
        nb = [(k[0] + d[0][0], k[1] + d[0][1], k[2] + d[0][2]) for d in lib.DIRS]
        if gone[i] < 10**6 or any((m not in G and m[2] >= BOTTOM and m[1] > 8 and m[1] < Y1 and (k[2] >= -3 or abs(m[0]) < 17)) or G.get(m, 10**6) < 10**6 for m in nb): keep.append(i)
    names = list(W.values()); side = lambda n: T[lib.BLOCKS[n][1]] if n in lib.BLOCKS else T[n]; top = lambda n: T[lib.BLOCKS[n][0]] if n in lib.BLOCKS else T[n]
    glow = lambda n: 2.5 if n == "glowstone" else .12 if n in lib.PALETTE and n not in lib.BLOCKS else 0
    s_ = [names[i] for i in keep]; KK = K[keep]
    o = lib.points("village", KK + np.array([0, .5, 0]), c, r, tile=[side(n) for n in s_], dtop=[top(n) - side(n) for n in s_], glow=[glow(n) for n in s_],
                   gone=at(gone[keep]))
    nt, geo, out = lib.geo_nodes(o, "GN_Village"); fr = nt.math("FLOOR", nt.math("ADD", nt.add("GeometryNodeInputSceneTime").outputs["Frame"], .5))
    instances(nt, ctx, geo, out, lib.cube_mesh(), cmp(nt, "LESS_THAN", fr, attr(nt, "gone")))
    print("VILLAGE", len(W), "kept", len(keep), "removed", int((gone < 10**6).sum()), "pic y", Y_PIC)
    # 玩家：飛行時手腳照走路擺動
    fr = ctx["frames"]; t = (fr - f0) / lib.FPS; p = Player(ctx, (0, 0, 0), "flyer"); x, y, z = fly(np.clip(t, 0, None))
    for i, q_ in enumerate((x, y, z)): lib.bake(p.P, "location", i, fr, q_)
    sp = np.gradient(y, t); dx = np.gradient(x, t); amt = lib.smooth(np.clip(sp / 20 * 4, 0, 1), 3)
    lib.bake(p.P, "rotation_euler", 2, fr, math.pi - np.arctan2(dx, np.maximum(sp, 3)))
    p.pose(t, pitch=.08, limb=np.cumsum(amt) / lib.FPS * 20, amount=amt)
    # 指令
    tx = lib.text(c, r, "command", CMD, .04, (0, 20, 7.4)); hw, hh = tx.dimensions.x / 2 + .3, tx.dimensions.z
    bd = lib.add_obj("command_board", lib.boxes_mesh("command_board", [(-hw, .08, -.2, hw, .16, hh + .2)], "MC_TextShadow"), c, r, tx.location)
    for q_ in (tx, bd): lib.show(q_, f0 - LEAD, f0 + round(T_CMD * 30))
    lib.sign(c, r, ctx["no"], TITLE, 8)
    lib.light(c, r, "s5_corridor", "POINT", (0, 3, 6), 300, (1, .82, .58))
    lib.light(c, r, "s5_sky", "AREA", (0, 50, 40), 14000, (.75, .87, 1), 60, 90, shadow=False)
