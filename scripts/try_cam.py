"""試鏡頭：重算路徑後直接檢查標題，不重建、不存檔：blender -b mc_oneshot_v2.blend -P scripts/try_cam.py -- 0|1"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build
L, t = build.layout(); build.setup_camera(*build.camera_path(L, t))
exec(open(os.path.join(build.HERE, "check_titles.py"), encoding="utf8").read())
