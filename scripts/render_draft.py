"""快速草稿：640x360、少量取樣。
blender -b mc_oneshot_v2.blend -P scripts/render_final.py -- 1 231 [force]"""
import bpy, os, sys, time
a = sys.argv[sys.argv.index("--") + 1:]
sc = bpy.context.scene; V = sc.render.resolution_y > sc.render.resolution_x; sc.render.resolution_x, sc.render.resolution_y = (450, 800) if V else (640, 360); sc.eevee.taa_render_samples = 8; sc.eevee.motion_blur_steps = 2; NB = list(sc.get("no_blur", [])); out = os.path.join(os.path.dirname(bpy.data.filepath), "renders", "draft")
for f in range(int(a[0]), int(a[1]) + 1):
    p = os.path.join(out, f"f_{f:04d}.png")
    if os.path.exists(p) and "force" not in a: continue
    t = time.time(); sc.frame_set(f); sc.render.use_motion_blur = not any(a <= f <= b for a, b in zip(NB[::2], NB[1::2])); sc.render.filepath = p
    bpy.ops.render.render(write_still=True); print("FRAME", f, round(time.time() - t, 3), flush=True); time.sleep((time.time() - t) * float(os.environ.get("REST", 0)))      # REST=3：算 1 秒休息 3 秒，風扇比較安靜
