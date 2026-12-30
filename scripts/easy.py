"""start.bat 執行的一鍵流程：檢查工具 → 第一次的準備 → 拖入影片或音樂 → 草稿 → 問要不要算 1080p。
python scripts/easy.py [影片或音樂] [skin.png]"""
import ctypes, glob, hashlib, json, locale, os, re, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); J = lambda *a: os.path.join(ROOT, *a); WIN = sys.platform == "win32"
if WIN: ZH = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3ff == 4
else: ZH = (locale.getlocale()[0] or "").startswith("zh")
if os.environ.get("MC_LANG"): ZH = os.environ["MC_LANG"].startswith("zh")
T = lambda zh, en: zh if ZH else en
IMG = (".png",)

def say(zh, en): print("\n" + T(zh, en), flush=True)
def stop(zh, en): raise SystemExit("\n✖ " + T(zh, en))
def yes(zh, en, default=True):
    a = input("\n" + T(zh, en) + (" [Y/n] " if default else " [y/N] ")).strip().lower(); return default if not a else a[0] == "y"
def clean(s):
    """拖進視窗的路徑：去掉引號和 PowerShell 的 & """
    s = s.strip(); s = s[1:].strip() if s.startswith("& ") else s; return os.path.abspath(s.strip("\"'")) if s.strip("\"' ") else ""
def drag(zh, en, ok, empty=False):
    while True:
        p = clean(input("\n" + T(zh, en) + "\n> "))
        if (not p and empty) or (p and os.path.isfile(p) and ok(p)): return p
        if p: print(T("這個檔案不能用，請再拖一次。", "That file cannot be used, please try again."))
def call(c, keys=False, **k): return subprocess.run([str(x) for x in c], cwd=ROOT, stdin=None if keys else subprocess.DEVNULL, **k).returncode          # 子程式不能搶鍵盤（ffmpeg 按到 q 會中斷）

def venv():
    """套件裝在專案自己的 .venv，不影響電腦上其他 Python。mediapipe 不支援中文路徑，所以路徑有中文時改裝到純英文的位置"""
    V = next((p for p in [J(".venv")] + [os.path.join(os.environ[k], "minecraft-view-farm", "venv") for k in ("LOCALAPPDATA", "PROGRAMDATA") if os.environ.get(k)] if p.isascii()), J(".venv"))
    py = os.path.join(V, "Scripts", "python.exe") if WIN else os.path.join(V, "bin", "python"); req = open(J("requirements.txt"), "rb").read(); mark = os.path.join(V, "installed.txt"); h = hashlib.md5(req).hexdigest()
    if not (os.path.exists(mark) and open(mark).read() == h):
        say("第一次使用：安裝需要的 Python 套件（幾分鐘）…", "First run: installing Python packages (a few minutes)...")
        if (not os.path.exists(py) and call([sys.executable, "-m", "venv", V])) or call([py, "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r", J("requirements.txt")]): stop("套件安裝失敗，請確認網路後再試一次。", "Installing packages failed. Check your connection and try again.")
        open(mark, "w").write(h)
    if os.path.normcase(sys.prefix) != os.path.normcase(V): sys.exit(call([py, os.path.abspath(__file__), *sys.argv[1:]], keys=True))

def winget(pid, *extra): return shutil.which("winget") and call(["winget", "install", "-e", "--id", pid, *extra], keys=True) == 0

def tools():
    if WIN: os.environ["PATH"] += os.pathsep + os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Links")
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        if WIN and yes("找不到 ffmpeg（處理影片用），要現在自動安裝嗎？", "ffmpeg is missing. Install it now?"): winget("Gyan.FFmpeg")
        if not (shutil.which("ffmpeg") and shutil.which("ffprobe")): stop("還是找不到 ffmpeg。請到 https://ffmpeg.org/download.html 安裝，再重新開啟這個程式。", "ffmpeg was not found. Get it from https://ffmpeg.org/download.html, then start again.")
    import config
    def save(k, p): config.C[k] = p; json.dump(config.C, open(J("config.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
    def find(f):
        try: p = f(); return p if os.path.exists(p) else None
        except SystemExit: return None
    if not find(config.blender):
        if WIN and yes("找不到 Blender，要現在自動安裝 5.2 版嗎？（已經有的話選 n）", "Blender was not found. Install 5.2 now? (choose n if you have it)"): winget("BlenderFoundation.Blender", "--version", BLENDER)
        if not find(config.blender): save("blender", drag("請把 blender.exe 拖進這個視窗，按 Enter：", "Drag blender.exe into this window and press Enter:", lambda p: "blender" in os.path.basename(p).lower()))
    v = re.search(r"Blender (\d+)\.(\d+)", subprocess.run([config.blender(), "--version"], stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace").stdout)
    if not v or tuple(map(int, v.groups())) < (5, 2): stop("需要 Blender 5.2 以上：https://www.blender.org/download/", "Blender 5.2 or newer is needed: https://www.blender.org/download/")
    if not find(config.jar):
        say("找不到 Minecraft Java 版。請先安裝並開啟過一次遊戲，貼圖會從你自己的遊戲讀取。", "Minecraft Java Edition was not found. Install it and start the game once: textures are read from your own copy.")
        save("minecraft_jar", drag("如果裝在別的地方，請把 versions 資料夾裡的 .jar 拖進來：", "If it is somewhere else, drag the .jar from its versions folder here:", lambda p: p.lower().endswith(".jar")))

def probe(p):
    """(長度秒, 有沒有影片, 有沒有封面, 有沒有聲音)"""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type:stream_disposition=attached_pic", "-of", "json", p], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf8", errors="replace")
    try: d = json.loads(r.stdout); S = d["streams"]; n = float(d["format"]["duration"])
    except Exception: return 0, False, False, False
    pic = [bool(s.get("disposition", {}).get("attached_pic")) for s in S if s["codec_type"] == "video"]; return n, False in pic, True in pic, any(s["codec_type"] == "audio" for s in S)

def visualise(src, out, cover):
    """只有音樂：用封面（沒有就用頻譜）做出畫面"""
    say("這是音樂檔，先幫它做畫面…", "This is audio only, making a picture for it..."); tmp = out[:-4] + "_part.mp4"; bg = "color=0x24345c:s=1280x720:r=30"
    if cover:
        png = out[:-4] + "_cover.png"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-map", "0:v:0", "-frames:v", "1", png], check=True, stdin=subprocess.DEVNULL)
        inp = ["-loop", "1", "-framerate", "30", "-i", png, "-i", src]; f = "[0:v]split[a][b];[a]scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,boxblur=30,eq=brightness=0.05[bg];[b]scale=560:560:force_original_aspect_ratio=decrease[c];[1:a]showfreqs=s=1280x200:r=30:mode=bar:ascale=sqrt:fscale=log:colors=white|white,format=rgba,colorkey=black:0.1:0.1[w];[bg][w]overlay=0:H-h[d];[d][c]overlay=(W-w)/2:(H-h)/2-40,format=yuv420p[v]"; a = "1:a:0"
    else: inp = ["-i", src]; a = "0:a:0"; f = "[0:a:0]showcqt=s=1280x720:r=30:axis=0:bar_g=2,format=gbrp,colorlevels=romin=0.14:gomin=0.2:bomin=0.36,format=yuv420p[v]"
    if subprocess.run(["ffmpeg", "-v", "error", "-stats", "-y", *inp, "-filter_complex", f, "-map", "[v]", "-map", a, "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "aac", "-b:a", "256k", "-shortest", tmp], stdin=subprocess.DEVNULL).returncode: stop("做畫面時出錯。", "Could not make the picture.")
    os.replace(tmp, out); return out

def jobs():
    """可用記憶體不到 10 GB 就只開一個 Blender（一個約 4 GB）"""
    if not WIN: return 1
    class M(ctypes.Structure): _fields_ = [("n", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in ("total", "avail", "a", "b", "c", "d", "e")]
    m = M(); m.n = ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return 2 if m.avail > 10 * 2**30 else 1

def make(*a):
    if call([sys.executable, J("make.py"), *a], env={**os.environ, "PYTHONIOENCODING": "utf8"}): stop("中途停止了，上面有原因。算好的 1080p 影格會保留，再開一次就能接著算。", "It stopped, see the reason above. Finished 1080p frames are kept: start again to continue.")
def show(p):
    if WIN and not os.environ.get("MC_NO_OPEN"): os.startfile(p)

def main():
    print("=" * 50 + "\n  Minecraft View Farm\n" + "=" * 50); venv(); sys.path.insert(0, J("scripts")); tools()
    ready = J("assets", "generated", "ready.txt")
    if not os.path.exists(ready): say("第一次使用：準備素材（約 5 分鐘，只需要一次）…", "First run: preparing assets (about 5 minutes, only once)..."); make("setup"); open(ready, "w").write("ok")
    A = [clean(a) for a in sys.argv[1:]]; skin = next((a for a in A if a.lower().endswith(IMG)), ""); src = next((a for a in A if a and not a.lower().endswith(IMG)), "")
    media = lambda p: probe(p)[3]
    if not (src and os.path.isfile(src) and media(src)): src = drag("請把影片或音樂檔拖進這個視窗，然後按 Enter：", "Drag a video or music file into this window and press Enter:", media)
    n, vid, cover, _ = probe(src); st = os.path.splitext(os.path.basename(src))[0]; name = (re.sub(r"[^A-Za-z0-9]+", "_", st).strip("_")[:24] or "song") + "_" + hashlib.md5(os.path.normcase(src).encode("utf8")).hexdigest()[:4]
    short = yes("要做直式 Shorts 嗎？（約 1 分鐘、7 站；n = 橫式完整版，約 2 分半、12 站）", "Make a vertical Short? (about 1 minute, 7 stations; n = the full 2.5-minute version, 12 stations)", False); S = ["--shorts"] if short else []; o = name + "_shorts" * short
    if short and n < 50: stop(f"太短了（{n:.0f} 秒），直式版大約需要 75 秒以上。", f"Too short ({n:.0f} s). A Short needs about 75 seconds or more.")
    if not short and n < 95: stop(f"太短了（{n:.0f} 秒），大約需要 2 分半以上。", f"Too short ({n:.0f} s). About 2.5 minutes or more is needed.")
    draft, final = J("out", o + "_draft.mp4"), J("out", o + "_final.mp4"); again = os.path.exists(draft) and yes("這首已經做過草稿了，直接用它算 1080p 嗎？（n = 重做草稿）", "A draft of this already exists. Use it for the 1080p version? (n = make it again)")
    if not again:
        if not A: skin = drag("想用自己的 Minecraft skin 就把 .png 拖進來；不用的話直接按 Enter：", "To use your own Minecraft skin, drag the .png here. Otherwise just press Enter:", lambda p: p.lower().endswith(IMG), True)
        if not vid: os.makedirs(J("songs", name), exist_ok=True); v = J("songs", name, "source.mp4"); src = v if os.path.exists(v) else visualise(src, v, cover)
        old = J("songs", name, *(["shorts"] if short else []), "renders", "final")
        if os.path.isdir(old): shutil.rmtree(old)          # 重做草稿：舊的 1080p 影格不能混進來
        m1 = 10 if short else 20; say(f"開始製作草稿（約 {m1} 分鐘，視顯示卡而定）…", f"Making the draft (about {m1} minutes, depending on your graphics card)..."); make("new", name, src, *S, *(["--skin", skin] if skin else []), "--jobs", str(jobs()))
        say(f"草稿完成：{draft}", f"Draft finished: {draft}"); show(draft)
        if not yes("看完草稿，要算 1080p 正式版嗎？（約 " + ("30 分鐘" if short else "2 小時") + "，可以中途關掉，下次接著算）", "Render the 1080p version now? (about " + ("30 minutes" if short else "2 hours") + "; you can close it and continue later)", False): say("好，之後再拖同一個檔案進來就能接著做。", "OK. Drop the same file again whenever you want to continue."); return
    make("final", name, *S, "--jobs", str(jobs())); say(f"完成：{final}", f"Finished: {final}"); show(final)

BLENDER = "5.2.3"          # winget 上有的 5.2 最新版
if __name__ == "__main__":
    try: main()
    except (KeyboardInterrupt, EOFError): print("\n" + T("已停止。", "Stopped."))
