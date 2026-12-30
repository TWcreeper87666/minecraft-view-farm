"""正式算圖（可續算，已存在的影格會跳過）：
blender -b mc_oneshot_v2.blend -P scripts/render_final.py -- 1 231 [force]"""
import bpy, os, sys, time
a = sys.argv[sys.argv.index("--") + 1:]
sc = bpy.context.scene; NB = list(sc.get("no_blur", [])); out = os.path.join(os.path.dirname(bpy.data.filepath), "renders", "final"); os.makedirs(out, exist_ok=True)
for f in range(int(a[0]), int(a[1]) + 1):
    p = os.path.join(out, f"f_{f:04d}.png")
    if os.path.exists(p) and "force" not in a: continue
    t = time.time(); sc.frame_set(f); sc.render.use_motion_blur = not any(a <= f <= b for a, b in zip(NB[::2], NB[1::2])); sc.render.filepath = p
    bpy.ops.render.render(write_still=True); print("FRAME", f, round(time.time() - t, 3), flush=True)
