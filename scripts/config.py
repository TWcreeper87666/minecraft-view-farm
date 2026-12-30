"""Machine settings: config.json in the project root (optional), otherwise auto-detected.
{"blender": "path to blender", "minecraft_jar": "path to client .jar", "u2netp": "optional background-removal model (.onnx)"}"""
import glob, json, os, re, shutil, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); _p = os.path.join(ROOT, "config.json")
C = json.load(open(_p, encoding="utf8")) if os.path.exists(_p) else {}
_ver = lambda p: [int(x) for x in re.findall(r"\d+", p)]

def blender():
    if C.get("blender"): return C["blender"]
    c = shutil.which("blender") or max(glob.glob(r"C:\Program Files\Blender Foundation\Blender*\blender.exe") + glob.glob("/Applications/Blender*.app/Contents/MacOS/Blender"), key=_ver, default=None)
    if not c: raise SystemExit('Blender not found. Put {"blender": "path"} in config.json')
    return c

def jar():
    if C.get("minecraft_jar"): return C["minecraft_jar"]
    d = os.path.join(os.environ["APPDATA"], ".minecraft") if sys.platform == "win32" else os.path.expanduser("~/Library/Application Support/minecraft" if sys.platform == "darwin" else "~/.minecraft")
    J = [j for j in glob.glob(os.path.join(d, "versions", "*", "*.jar")) if re.fullmatch(r"[\d.]+\.jar", os.path.basename(j))]          # releases only
    if not J: raise SystemExit('Minecraft Java Edition client jar not found. Launch the game once, or put {"minecraft_jar": "path"} in config.json')
    return max(J, key=lambda j: _ver(os.path.basename(j)))
