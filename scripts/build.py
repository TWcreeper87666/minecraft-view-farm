"""組裝整條長廊。
  全部重建：blender -b -P scripts/build.py -- all
  只重建一站：blender -b mc_oneshot_v2.blend -P scripts/build.py -- s02_lamp_wall
新增一站：在 stations/ 加檔案（NAME/TITLE/BARS（小節數）/DUR/EXIT/keys()/build()），再把名稱加進 ORDER。
"""
import importlib, math, os, sys
import bpy
import numpy as np
from mathutils import Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import beat, lib, song

ORDER = ["s03_pixel_art", "s05_fill_air", "s01_sand_spiral", "s02_lamp_wall", "s06_note_blocks", "s04_ice_boat", "s07_green_screen", "s08_blanket", "s09_texture_pack", "s10_pickaxe_live", "s11_frame_stack", "s12_cathedral"]
if song.SHORTS: ORDER = ["s03_pixel_art", "s01_sand_spiral", "s02_lamp_wall", "s06_note_blocks", "s04_ice_boat", "s10_pickaxe_live", "s12_cathedral"]      # 直式短版
BLEND = song.BLEND

def layout():
    """每站的世界變換與開始時間，全部由前一站的 EXIT 推出來"""
    M, t, bars, out = Matrix.Identity(4), 0.0, 0, []
    for i, n in enumerate(ORDER):
        mod = importlib.reload(importlib.import_module("stations." + n))
        out.append(dict(name=n, mod=mod, M=M.copy(), t0=t, no=i + 1))
        x, y, z, head = mod.EXIT
        M = M @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(head), 4, "Z")
        bars += mod.BARS; t = beat.station_start(bars)
    at = {s["name"]: s["t0"] for s in out}; assert (bars, at["s06_note_blocks"]) == (beat.BARS, beat.station_start(beat.BAR_S06)) and (song.SHORTS or at["s11_frame_stack"] == beat.station_start(beat.BAR_S11)), "站長改了，beat.py 的 BARS… 也要改"
    return out, t

def camera_path(L, total):
    T, P, YP = [], [], []
    for s in L:
        head = math.degrees(math.atan2(s["M"][1][0], s["M"][0][0]))
        for t, p, yaw, pitch in s["mod"].keys():
            T.append(s["t0"] + t); P.append(tuple(s["M"] @ lib.Vector(p))); YP.append((head + yaw, pitch))
    n = round(total * lib.FPS); fr = np.arange(1, n + 1); ts = (fr - 1) / lib.FPS
    # 路徑形狀照 keys，速度另外平滑：沿弧長做高斯平滑，再反查參數。最後一個 key 之後先等速外插
    cs = lib.cubic(T, P); end = T[-1]; v = (cs([end]) - cs([end - .02]))[0] / .02
    f = lambda x: np.where((x > end)[:, None], cs(np.full(len(x), end)) + v * (x - end)[:, None], cs(np.minimum(x, end)))
    d = np.linspace(0, ts[-1], n * 10); p = f(d)
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    s = np.clip(lib.smooth(np.interp(ts, d, arc), 14), 0, arc[-1]); tau = np.interp(s, arc, d)
    pos = f(tau)
    ang = np.stack([lib.smooth(np.interp(tau, T, [a[i] for a in YP]), 7) for i in (0, 1)], 1)
    LT = [(st["t0"] + t, v) for st in L for t, v in getattr(st["mod"], "lens", lambda: [(0, 20)])()]
    lens = lib.smooth(np.interp(ts, *zip(*LT)), 6)
    # 需要精準控制每格位置的站（例如船）可以自己接手
    for st in L:
        if hasattr(st["mod"], "motion"):
            M = np.array(st["M"]); Mi = np.linalg.inv(M); head = math.degrees(math.atan2(M[1][0], M[0][0]))
            k = (ts >= st["t0"]) & (ts < st["t0"] + st["mod"].DUR); t = ts[k] - st["t0"]
            y, x, z, yaw, pitch, le = st["mod"].motion(t); q = np.stack([x, y, z], 1) @ M[:3, :3].T + M[:3, 3]
            w = np.clip((t - .1) / .8, 0, 1); w = w * w * (3 - 2 * w); o = np.clip((st["mod"].DUR - t) / .8, 0, 1); w = w * o * o * (3 - 2 * o); W = w[:, None]
            pos[k] = pos[k] * (1 - W) + q * W; lens[k] = lens[k] * (1 - w) + le * w
            ang[k] = ang[k] * (1 - W) + np.stack([head + yaw, pitch], 1) * W
    # 最後整條一起平滑，站與站之間才不會頓、甩、點頭；STEADY（站內秒數）是位置不能動的段落
    w = np.ones(n)
    for st in L:
        for a, b in getattr(st["mod"], "STEADY", ()): w[(ts >= st["t0"] + a - 1e-6) & (ts <= st["t0"] + b + 1e-6)] = 1e7
    return fr, lib.steady(pos, 15, w), lib.steady(ang, 17, np.ones(n)), lib.steady(lens[:, None], 20, w)[:, 0]

def purge(name):
    c = bpy.data.collections.get(name)
    if c:
        for o in list(c.all_objects): bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
    for _ in range(3): bpy.data.orphans_purge(do_local_ids=True, do_recursive=True)

def build_station(s, fr, pos):
    purge(s["name"])
    c = bpy.data.collections.new(s["name"]); bpy.context.scene.collection.children.link(c)
    root = bpy.data.objects.new(s["name"] + "_root", None); c.objects.link(root); root.matrix_world = s["M"]; root["f0"] = round(s["t0"] * lib.FPS) + 1
    inv = np.array(s["M"].inverted())
    cam_local = pos @ inv[:3, :3].T + inv[:3, 3]
    ctx = dict(coll=c, root=root, f0=round(s["t0"] * lib.FPS) + 1, no=s["no"], mv=s["t0"], camobj=bpy.data.objects["OneShotCam"], frames=fr, cam=cam_local)
    s["mod"].build(ctx)
    # 整站只在需要的時段出現：畫面乾淨，之後 23 站也不會越算越慢
    a, b = ctx["f0"] - getattr(s["mod"], "LEAD", 60), ctx["f0"] + round(s["mod"].DUR * lib.FPS) + 45
    a, b = ctx.get("vis", (a, b))
    for o in c.all_objects:
        if o.type == "LIGHT" and "own_vis" not in o and not o.data.animation_data and a > 0:      # 燈光淡入淡出，換站時亮度不會突然跳
            e = o.data.energy; lib.bake(o.data, "energy", 0, [a, a + 30, b - 32, b - 2], [0, e, e, 0])
        if o.type != "EMPTY" and "own_vis" not in o: lib.show(o, a, b)

def setup_scene(n):
    sc = bpy.context.scene; r = sc.render
    r.engine = "BLENDER_EEVEE"; r.resolution_x, r.resolution_y, r.resolution_percentage = *((1080, 1920) if song.SHORTS else (1920, 1080)), 100
    r.fps = lib.FPS; sc.frame_start, sc.frame_end = 1, n
    r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"; r.image_settings.compression = 15
    r.filepath = "//renders/frames_v2/f_"
    for a in dir(r):                                       # 圖檔裡不寫任何中繼資料
        if a.startswith("use_stamp"): setattr(r, a, False)
    e = sc.eevee
    e.taa_render_samples = 32; e.taa_samples = 4
    e.use_raytracing = True; e.ray_tracing_options.resolution_scale = "2"
    e.shadow_pool_size = "512"
    r.use_motion_blur = True; r.motion_blur_shutter = .35; e.motion_blur_steps = 4
    sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
    w = sc.world or bpy.data.worlds.new("World"); sc.world = w; w.use_nodes = True
    # 全片共用一個太陽，方向和亮度從頭到尾一樣
    c = bpy.data.collections.new("sun"); sc.collection.children.link(c); lib.light(c, None, "sun", "SUN", (0, 0, 80), 3.9, (1, .945, .85), rot=(math.radians(15), math.radians(13), 0)).data.angle = .02
    nt = lib.NT(w.node_tree); nt.n.clear()
    z = nt.add("ShaderNodeSeparateXYZ", {0: nt.add("ShaderNodeTexCoord").outputs["Generated"]})
    ramp = nt.add("ShaderNodeValToRGB", {0: z.outputs[2]})
    ramp.color_ramp.elements[0].color = (.75, .86, 1, 1); ramp.color_ramp.elements[1].color = (.18, .42, .95, 1)
    a = nt.add("ShaderNodeBackground", {0: (.6, .72, 1, 1), 1: .22}); b = nt.add("ShaderNodeBackground", {0: ramp.outputs[0], 1: 1.0})
    mix = nt.add("ShaderNodeMixShader", {0: nt.add("ShaderNodeLightPath").outputs["Is Camera Ray"], 1: a.outputs[0], 2: b.outputs[0]})
    nt.l.new(mix.outputs[0], nt.add("ShaderNodeOutputWorld").inputs[0])

def setup_camera(fr, pos, ang, lens):
    o = bpy.data.objects.get("OneShotCam")                  # 沿用同一台鏡頭：有些站的介面掛在它下面
    if not o:
        c = bpy.data.collections.new("camera"); bpy.context.scene.collection.children.link(c)
        o = lib.add_obj("OneShotCam", bpy.data.cameras.new("OneShotCam"), c, None); bpy.context.scene.camera = o
    cam = o.data; cam.lens = 20; cam.clip_start = .05; cam.clip_end = 200
    for i in range(3): lib.bake(o, "location", i, fr, pos[:, i])
    lib.bake(cam, "lens", 0, fr, lens)
    lib.bake(o, "rotation_euler", 0, fr, np.radians(90 + ang[:, 1]))
    lib.bake(o, "rotation_euler", 1, fr, np.zeros(len(fr)))
    lib.bake(o, "rotation_euler", 2, fr, np.radians(ang[:, 0]))

def check_path(L, fr, pos):
    """鏡頭穿牆檢查：半徑 0.35 內不能有方塊網格"""
    from mathutils.bvhtree import BVHTree
    bad = []
    for s in L:
        me = bpy.data.objects[s["name"] + "_shell"].data; inv = s["M"].inverted()
        t = BVHTree.FromPolygons([v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
        bad += [int(f) for f, p in zip(fr, pos) if t.find_nearest(inv @ lib.Vector(p), .35)[0]]
    return bad

def main(which="all"):
    if which == "all":
        for x in list(bpy.data.collections): purge(x.name)
        for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
        for _ in range(3): bpy.data.orphans_purge(do_local_ids=True, do_recursive=True)
    L, total = layout(); fr, pos, ang, lens = camera_path(L, total)
    if which == "all":
        setup_scene(len(fr))
        lib.build_materials()
    setup_camera(fr, pos, ang, lens)
    bpy.context.scene["no_blur"] = [f for s in L if hasattr(s["mod"], "NO_BLUR") for f in (round((s["t0"] + t) * lib.FPS) + 1 for t in s["mod"].NO_BLUR)]
    for s in L:
        if which == "all" or s["name"] in which: build_station(s, fr, pos)
    bpy.context.view_layer.update()
    sp = np.linalg.norm(np.diff(pos, axis=0), axis=1) * lib.FPS
    info = dict(frames=len(fr), speed=[round(float(v), 1) for v in sp[::15]], clip=check_path(L, fr, pos),
                stations=[(s["name"], round(s["t0"] * lib.FPS) + 1) for s in L], objects=len(bpy.data.objects), faces=sum(len(m.polygons) for m in bpy.data.meshes))
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, relative_remap=True)
    return info

if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["all"]
    print("BUILD", main(*a[:1]))
