"""只重建指定的幾站：blender -b mc_oneshot_v2.blend -P scripts/rebuild.py -- s10_xxx s11_xxx（不可改到站長或 EXIT）"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build
i = build.main(sys.argv[sys.argv.index("--") + 1:])
print("REBUILD clip", i["clip"], i["frames"], i["objects"])
