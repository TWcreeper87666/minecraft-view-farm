"""標題可見度：每站牌子的整行字在畫面內、沒被擋、字高夠大的影格數（以 30fps 計）。
blender -b mc_oneshot_v2.blend -P scripts/check_titles.py -- [奇偶 0/1]"""
import bpy, sys
from bpy_extras.object_utils import world_to_camera_view as w2c
from mathutils import Vector
sc = bpy.context.scene; cam = sc.camera; a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
T = sorted((o for o in bpy.data.objects if o.name.startswith("sign_text_") and o.name.endswith("_name")), key=lambda o: o.name)
if a: T = T[int(a[0])::2]
root = {}
for o in T:
    bb = [Vector(v) for v in o.bound_box]; lo = Vector(map(min, zip(*bb))); hi = Vector(map(max, zip(*bb)))
    C = [Vector((x, lo.y, z)) for x in (lo.x, (lo.x + hi.x) / 2, hi.x) for z in (lo.z, hi.z)]
    f0 = int(o.parent.get("f0", 0)); ok, big, why = [], 0, {}
    for f in range(max(1, f0 - 75), f0 + 90, 3):
        sc.frame_set(f)
        if o.hide_render: continue
        M = o.matrix_world; P = [M @ c for c in C]; V = [w2c(sc, cam, p) for p in P]; h = (V[1].y - V[0].y) * sc.render.resolution_y
        if min(v.z for v in V) <= 0: why["behind"] = why.get("behind", 0) + 1; continue
        if not all(.01 < v.x < .99 and .01 < v.y < .99 for v in V): why["cut"] = why.get("cut", 0) + 1; continue
        e = cam.matrix_world.translation; dg = bpy.context.evaluated_depsgraph_get(); hid = 0
        for p in P:
            d = p - e; r = sc.ray_cast(dg, e, d.normalized(), distance=d.length - .15)
            hid += bool(r[0]) and not r[4].name.startswith("sign_")
        if hid: why["hidden"] = why.get("hidden", 0) + 1; continue
        big = max(big, h)
        if h >= 34: ok.append(f)
        else: why["small"] = why.get("small", 0) + 1
    print(f"TITLE {o.name[10:12]} readable {len(ok) * 3 / 30:.1f}s max_h {big:.0f}px", (ok[0] - f0, ok[-1] - f0) if ok else "", why, flush=True)
