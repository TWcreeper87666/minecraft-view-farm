"""綠幕展示框：玩家把綠色地圖貼滿一面牆，綠色再像去背一樣換成 MV。
去背先以鏡頭視角填入（畫面釘在螢幕上，和剪輯軟體一樣），鏡頭貼近時順勢變成釘在牆上，最後穿牆。"""
import math
import bpy
import numpy as np
import lib
from beat import b
from kit import Video, corridor, img, layer, quads, ss, value
from lib import rng
from player import Player, dig, item_mesh

TITLE = "Green Screen"
BARS = 6; DUR = b(BARS * 4); LEAD = 663
W, H, WY, Z0 = 17, 9, 31, 1               # 展示框牆：寬、高、所在 y、底部 z
EXIT = (0, WY + 1, 3, 0)
T0, T1, TK, TE = b(3), b(11), b(5.5), b(13)   # 開始貼、貼滿；玩家開始加速時綠色整體慢慢變淡，到 TE 完全變成 MV
K = np.arange(W * H); T_PLACE = T0 + (T1 - T0) * np.log1p(K / (W * H - 1) * (math.exp(3) - 1)) / 3     # 先照遊戲速度貼，越貼越快
CELL = np.array([((k % W) if (k // W) % 2 == 0 else W - 1 - k % W, k // W) for k in K])

def keys():
    c = Z0 + H / 2
    return [(0.0, (0, -1.4, 2.5), 0, 13), (.9, (0, 1.6, 2.7), 0, 13), (1.7, (0, 7.8, 3.0), 0, 5), (2.5, (-1.2, 12.0, 4.2), -3, 4), (4.2, (-2.2, 15.0, 5.4), -6, 0), (5.8, (-1.2, 17.0, 5.6), -4, 0),
            (7.4, (0, 20.0, c), 0, 0), (9.4, (0, WY - 9.0, c), 0, 0), (11.2, (0, WY - 5.0, c), 0, 0), (12.0, (0, WY - 1.7, 3.2), 0, 8)]

def frame_mesh():
    """遊戲的空物品展示框：12x12 像素、樺木邊、皮革底，貼在牆上（牆面 y=0，往 -Y 凸出 1 像素）"""
    lib.image_material("MC_FrameWood", img("block__birch_planks")); lib.image_material("MC_FrameBack", img("block__item_frame")); V, F, UV, M = [], [], [], []
    for x0, z0, x1, z1, d, m in ((2, 2, 14, 3, 1, 0), (2, 13, 14, 14, 1, 0), (2, 3, 3, 13, 1, 0), (13, 3, 14, 13, 1, 0), (3, 3, 13, 13, .5, 1)):
        for n, a, c in lib.DIRS:
            if n[1] > 0: continue
            k = len(V); o = ((x0 + x1) / 2 - 8, -d / 2, (z0 + z1) / 2); h = ((x1 - x0) / 2, d / 2, (z1 - z0) / 2)
            for u, w in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = [o[i] + (n[i] + a[i] * u + c[i] * w) * h[i] for i in range(3)]; V.append([q / 16 for q in p]); UV.append(((p[0] + 8 - .01 * u) / 16, (p[2] - .01 * w) / 16))
            F.append((k, k + 1, k + 2, k + 3)); M.append(m)
    me = bpy.data.meshes.new("item_frame"); me.from_pydata(V, [], F); me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(UV, np.float32).ravel())
    for q in ("MC_FrameWood", "MC_FrameBack"): me.materials.append(bpy.data.materials[q])
    me.polygons.foreach_set("material_index", M); return me

def map_item():
    """手上的地圖：遊戲的地圖物品貼圖，標記染成綠色（和牆上的綠色地圖同一張）"""
    def px(n): im = img(n); a = np.empty(1024, np.float32); im.pixels.foreach_get(a); return a.reshape(16, 16, 4)
    a, m = px("item__filled_map").copy(), px("item__filled_map_markings"); k = m[..., 3] > .5; a[k, :3] = m[k, :3] * [0, .75, .25]; path = lib.new_image("held_map", a)
    import shutil; shutil.copy(lib.os.path.join(lib.song.GEN, "held_map.png"), lib.os.path.join(lib.TEX, "gen__held_map.png")); return item_mesh("gen__held_map", "MC_HeldMap")

def build(ctx):
    c, r, f0 = ctx["coll"], ctx["root"], ctx["f0"]; F = lambda t: f0 + np.round(np.asarray(t) * 30)
    v = lib.Vox(31); R = v.r; wall = lambda x, y, z: "green_powder" if z % 6 == 5 else R.choice(["polished_deepslate"] * 4 + ["deepslate_bricks"]); fl = lambda x, y, z: "smooth_stone" if (x + y) % 2 else "polished_andesite"
    corridor(v, wall, fl, "froglight"); v.room(-13, 13, 8, WY - 1, 0, 12, wall, fl, "gray_c")
    v.door(rng(-2, 2), 7, rng(0, 4), fl); v.carve(rng(-2, 2), [WY], rng(3, 7))
    for x in (-13, 13): v.fill([x], [12, 20, 28], rng(0, 12), lambda x, y, z: "froglight" if z in (3, 9) else "polished_blackstone")
    v.fill(rng(-9, 9), [WY], [Z0 - 1, Z0 + H], "spruce_log"); v.fill([-9, 9], [WY], rng(Z0 - 1, Z0 + H), "spruce_log")
    for y in (13, 19, 25): v.fill([-9, -8, -3, -2, 2, 3, 8, 9], [y, y + 1], [13], "lamp_on")      # 天花板嵌燈（紅石燈）
    v.build("s07_green_screen_shell", c, r)
    pv = lib.Vox(32); pv.fill(rng(-2, 2), [WY], rng(3, 7), wall); plug = pv.build("wall_plug", c, r, all_faces=True); lib.show(plug, f0 - LEAD, int(F(T1 + .1)))
    # 材質：綠色地圖 → MV
    vid = Video(ctx, "green_video", TK, DUR + .6, 480, 254, 16, "920:487:180:30"); m, nt = lib._mat("MC_Green")
    win = nt.add("ShaderNodeSeparateXYZ", {0: nt.add("ShaderNodeTexCoord").outputs["Window"]}); pos = nt.add("ShaderNodeSeparateXYZ", {0: nt.add("ShaderNodeAttribute", attribute_name="cell", attribute_type="INSTANCER").outputs["Vector"]})
    uv = nt.add("ShaderNodeSeparateXYZ", {0: nt.add("ShaderNodeUVMap", uv_map="UVMap").outputs[0]})
    wu, wv = (nt.math("DIVIDE", nt.math("ADD", pos.outputs[i], uv.outputs[i]), n) for i, n in ((0, W), (1, H)))
    fr = ctx["frames"]; t = (fr - f0) / 30; lock = value(nt, ctx, "lock", ss(t, b(15), b(19)))
    mix = lambda a, z: nt.math("ADD", nt.math("MULTIPLY", a, nt.math("SUBTRACT", 1, lock)), nt.math("MULTIPLY", z, lock))
    col = vid.color(nt, mix(win.outputs[0], wu), mix(win.outputs[1], wv))
    k = value(nt, ctx, "fade", ss(t, TK, TE))
    cd = nt.add("ShaderNodeMix", {"Factor": k, 6: (.0, .42, .055, 1), 7: col}, data_type="RGBA").outputs[2]
    nt.add("ShaderNodeOutputMaterial", {0: nt.add("ShaderNodeEmission", {0: cd, 1: 1.0}).outputs[0]})
    q = quads("map_tile", [[(-.5, 0, 0), (.5, 0, 0), (.5, 0, 1), (-.5, 0, 1)]], m); rg = np.random.default_rng(5)
    P3 = np.stack([CELL[:, 0] - W // 2, np.full(len(K), WY - .068), Z0 + CELL[:, 1]], 1)
    layer(ctx, "green_maps", P3, q, on=F(T_PLACE), cell=np.concatenate([CELL, CELL[:, :1] * 0], 1))
    layer(ctx, "item_frames", P3 + [0, .068, 0], frame_mesh())
    # 玩家：飛著貼，貼完站到旁邊
    p = Player(ctx, (0, 0, 0), "placer"); i = np.interp(t, T_PLACE, K); done = ss(t, T1 + .1, T1 + 1.0)
    x = np.interp(i, K, P3[:, 0]); z = np.interp(i, K, P3[:, 2]) - 1.1; x = lib.smooth(np.where(t < T0, -W // 2 + 1., x), 4); z = lib.smooth(np.where(t < T0, 0, np.maximum(z, 0)), 5)
    x = x * (1 - done) + 5.2 * done; z = np.maximum(z * (1 - done), 0)
    lib.bake(p.P, "location", 0, fr, x); lib.bake(p.P, "location", 1, fr, np.full(len(t), WY - 2.6)); lib.bake(p.P, "location", 2, fr, z)
    amt = lib.smooth(np.clip(np.abs(np.gradient(x, t)) / 20 * 4, 0, 1), 3)                     # 手腳擺動照遊戲：看水平速度，最快每秒約兩步
    p.pose(t, limb=np.cumsum(amt) / lib.FPS * 20, amount=amt, pitch=-.12 * (1 - done), swing=np.where((t >= T0) & (t < T1), dig((t - T0) * 20), 0), holding=1. - (t > T1 + .3))
    p.hold(map_item(), (0, 0, 0), (0, 3, 1), .55, f0 - LEAD, int(F(T1 + .3)))
    lib.sign(c, r, ctx["no"], TITLE, 7)
    lib.light(c, r, "s7_corridor", "POINT", (0, 3, 6), 260, (.9, 1, .92)); lib.light(c, r, "s7_hall", "AREA", (0, 17, 12.5), 1700, (.95, 1, .97), 20, 16, shadow=True)
