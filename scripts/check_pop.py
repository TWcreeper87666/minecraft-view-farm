"""檢查有沒有東西在鏡頭看得到的時候才突然載入或消失：blender -b mc_oneshot_v2.blend -P scripts/check_pop.py [-- 起 迄]
對每個物件的出現／消失影格，從鏡頭打一張射線網格，列出看得到的物件和佔畫面多少。刻意出現的（字牌、TNT、爆炸）自己判斷。"""
import bpy, sys, collections, time
from mathutils import Vector
from mathutils.bvhtree import BVHTree
W, H = 112, 63; a = [int(x) for x in sys.argv[sys.argv.index("--") + 1:]] if "--" in sys.argv else [2, 10**6]
sc = bpy.context.scene; ev = collections.defaultdict(set); cam = sc.camera
def curves(o):
    ad = o.animation_data
    if not ad or not ad.action: return
    for l in ad.action.layers:
        for s in l.strips:
            for cb in s.channelbags:
                if cb.slot == ad.action_slot: yield from cb.fcurves
for o in sc.objects:
    if o.type != "MESH": continue
    for fc in curves(o):
        if fc.data_path != "hide_viewport": continue
        K = [(int(-(-k.co[0] // 1)), k.co[1]) for k in fc.keyframe_points]
        for (f0, v0), (f1, v1) in zip(K, K[1:]):
            if v0 != v1: ev[(f1, 1) if v1 < .5 else (f1 - 1, 0)].add(o.name)
B = {}; n = 0; T0 = time.time()
def bvh(o):
    m = o.data
    if m.name not in B: B[m.name] = BVHTree.FromPolygons([v.co for v in m.vertices], [tuple(p.vertices) for p in m.polygons]) if len(m.polygons) else None
    return B[m.name]
def cast(objs, c, d, far=1e9):
    """最近的命中：只用一般網格；方塊副本（instance）不當遮擋物，所以寧可多報"""
    best, who = far, None
    for o, t, mi, r in objs:
        x = mi @ c; y = r @ d; l = y.length; h = t.ray_cast(x, y / l, best * l)
        if h[0] is not None and h[3] / l < best - 1e-4: best, who = h[3] / l, o
    return best, who
meshes = [o for o in sc.objects if o.type == "MESH" and not o.name.startswith("src_") and "portal_overlay" not in o.name]
for (f, on), names in sorted(ev.items()):
    if not max(a[0], 2) <= f <= min(a[1], sc.frame_end - 1): continue
    sc.frame_set(f); n += 1; cam_i = cam.matrix_world.inverted(); c = cam.matrix_world.translation.copy(); R = cam.matrix_world.to_3x3(); q = [v.copy() for v in cam.data.view_frame(scene=sc)]
    def pack(L): return [(o, t, o.matrix_world.inverted(), o.matrix_world.inverted().to_3x3()) for o in L for t in [bvh(o)] if t]
    new = []
    for o in meshes:
        if o.name in names and not o.hide_viewport:
            P = [cam_i @ (o.matrix_world @ Vector(v)) for v in o.bound_box]; x, y = abs(q[0].x / q[0].z), abs(q[0].y / q[0].z)        # 完全在畫面外的先丟掉
            if all(p.z > 0 for p in P) or any(all(g(p) for p in P) for g in (lambda p: p.x > -p.z * x, lambda p: p.x < p.z * x, lambda p: p.y > -p.z * y, lambda p: p.y < p.z * y)): continue
            new.append(o)
    new = pack(new)
    if not new: continue
    old = pack([o for o in meshes if o.name not in names and not o.hide_viewport]); hit = collections.Counter()
    for i in range(W):
        for j in range(H):
            u, v = (i + .5) / W, (j + .5) / H; d = (R @ q[2].lerp(q[1], u).lerp(q[3].lerp(q[0], u), v)).normalized(); r, w = cast(new, c, d)
            if w and cast(old, c, d, r)[1] is None: hit[w.name] += 1
    if hit: print("POP", f, "appears" if on else "disappears", [(k, f"{v / W / H * 100:.2f}%") for k, v in hit.most_common(6)], flush=True)
print("CHECKED", n, "events", round(time.time() - T0), "s")
