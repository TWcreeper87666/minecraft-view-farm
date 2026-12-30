"""鏡頭穿牆檢查（只算路徑，不重建）：blender -b mc_oneshot_v2.blend -P scripts/check_clip.py [-- 路徑.npz]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np, build
from mathutils.bvhtree import BVHTree
L, t = build.layout(); fr, pos, ang, lens = build.camera_path(L, t)
if "--" in sys.argv: np.savez(sys.argv[-1], fr=fr, pos=pos, ang=ang, lens=lens, st=[round(s["t0"] * 30) + 1 for s in L], names=[s["name"] for s in L])
R = []
for s in L:
    me = bpy.data.objects[s["name"] + "_shell"].data; inv = s["M"].inverted(); T = BVHTree.FromPolygons([v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    for f, p in zip(fr, pos):
        h = T.find_nearest(inv @ build.lib.Vector(p), .35)
        if h[0]: R.append((int(f), s["name"][:3], tuple(round(v, 1) for v in inv @ build.lib.Vector(p)), round(h[3], 2)))
g = []
for r in R:
    if g and g[-1][1] == r[0] - 1 and g[-1][2][1] == r[1]: g[-1][1] = r[0]
    else: g.append([r[0], r[0], r])
print("CLIP", len(R)); [print("CLIP", a, b, r) for a, b, r in g]
