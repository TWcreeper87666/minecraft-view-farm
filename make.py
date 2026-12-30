"""One command for everything. See README.md.
  python make.py setup                                  copy textures from your Minecraft, simulate the blankets
  python make.py new NAME VIDEO [--start S] [--skin P]  analyse the song, build the scene, render a 640x360 draft
  python make.py build NAME                             rebuild after editing songs/NAME/song.json
  python make.py draft NAME [--frames A B]              render the draft again
  python make.py final NAME                             render 1920x1080 (can be stopped and resumed)
Options: --shorts (with new, build, draft or final: vertical 1080x1920 version, 7 stations, about 60 s), --jobs N (parallel Blender processes, default 2), --no-render"""
import argparse, glob, os, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.abspath(__file__)); S = lambda n: os.path.join(ROOT, "scripts", n); sys.path.insert(0, os.path.join(ROOT, "scripts"))
import config

def run(*c, **k):
    if subprocess.run([str(x) for x in c], cwd=ROOT, **k).returncode: raise SystemExit("FAILED: " + " ".join(map(str, c))[:200])

def blender(log, *c):
    """Blender 出錯也會回傳 0，所以看記錄檔裡有沒有 Traceback"""
    with open(log, "w", encoding="utf8", errors="replace") as f: r = subprocess.run([config.blender(), *map(str, c)], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT).returncode
    t = open(log, encoding="utf8", errors="replace").read()
    if r or "Traceback" in t: raise SystemExit(t[-2500:] + f"\nFAILED, full log: {log}")

def progress(d, lo, hi, t0, final, done):
    """每 10 秒更新一次進度和剩餘時間"""
    n = hi - lo + 1; F = [os.path.join(d, f"f_{f:04d}.png") for f in range(lo, hi + 1)]; ok = lambda p: os.path.exists(p) and (final or os.path.getmtime(p) >= t0); k0 = sum(map(ok, F))
    while not done.wait(10):
        k = sum(map(ok, F)); left = f"about {(n - k) * (time.time() - t0) / (k - k0) / 60:.0f} min left" if k > k0 + 5 else "..."; print(f"\r  {k}/{n} ({100 * k // n}%)  {left}      ", end="", flush=True)
    print()

def setup(a):
    os.makedirs(os.path.join(ROOT, "assets", "generated"), exist_ok=True); run(sys.executable, S("extract_assets.py")); print("Simulating blankets (a few minutes)...", flush=True)
    with ThreadPoolExecutor(a.jobs) as ex: list(ex.map(lambda c: run(sys.executable, S("sim_quilts.py"), *c), [(n, *w) for n in (32, 16, 8, 4, 2) for w in ((), ("wide",))]))
    print("Ready. Next: python make.py new NAME VIDEO")

def build(a):
    import song
    if not song.SHORTS: run(sys.executable, S("matte.py"))
    print("Building the scene...", flush=True); blender(os.path.join(song.RENDERS, "build.txt"), "-b", "-P", S("build.py"), "--", "all")
    if not os.path.exists(song.BLEND): raise SystemExit("The scene was not saved")

def render(a, final):
    import beat, song
    n = round(beat.station_start(beat.BARS) * 30); lo, hi = a.frames or (1, n); d = os.path.join(song.RENDERS, "final" if final else "draft"); os.makedirs(d, exist_ok=True); step = -(-(hi - lo + 1) // a.jobs); parts = [(i, min(i + step - 1, hi)) for i in range(lo, hi + 1, step)]
    print(f"Rendering {hi - lo + 1} frames to {d}", flush=True)
    done = threading.Event(); th = threading.Thread(target=progress, args=(d, lo, hi, time.time(), final, done), daemon=True); th.start()
    with ThreadPoolExecutor(a.jobs) as ex: list(ex.map(lambda q: blender(os.path.join(song.RENDERS, f"log{q[0]}.txt"), "-b", song.BLEND, "-P", S("render_final.py" if final else "render_draft.py"), "--", *q[1], *([] if final else ["force"])), enumerate(parts)))
    done.set(); th.join(); run(sys.executable, S("audio.py")); miss = [f for f in range(1, n + 1) if not os.path.exists(os.path.join(d, f"f_{f:04d}.png"))]
    if miss: print(f"{len(miss)} frames are still missing (first: {miss[0]}), so no video was made"); return
    os.makedirs(os.path.join(ROOT, "out"), exist_ok=True); o = os.path.join(ROOT, "out", f"{song.OUT}_{'final' if final else 'draft'}.mp4")
    run("ffmpeg", "-v", "error", "-y", "-framerate", f"{song.FPS_OUT:.6f}", "-start_number", 1, "-i", os.path.join(d, "f_%04d.png"), "-i", os.path.join(song.RENDERS, "audio.wav"), "-map", "0:v", "-map", "1:a", "-vf", f"fade=t=out:st={n / song.FPS_OUT - song.FADE:.3f}:d={song.FADE},scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-c:v", "libx264", "-crf", 16 if final else 20, "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", "-map_metadata", -1, o); print("DONE", o)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("command", choices=["setup", "new", "build", "draft", "final"]); p.add_argument("name", nargs="?"); p.add_argument("video", nargs="?")
    p.add_argument("--start", type=float); p.add_argument("--skin"); p.add_argument("--frames", type=int, nargs=2); p.add_argument("--jobs", type=int, default=2); p.add_argument("--shorts", action="store_true"); p.add_argument("--no-render", action="store_true"); a = p.parse_args(); os.environ["PYTHONIOENCODING"] = "utf8"
    if a.command == "setup": setup(a); sys.exit()
    if not a.name or not all(c.isascii() and (c.isalnum() or c in "_-") for c in a.name): p.error("NAME must use letters, digits, _ or -")
    os.environ["SONG"] = a.name
    if a.shorts: os.environ["SHORTS"] = "1"
    if a.command == "new":
        if not a.video or not os.path.exists(a.video): p.error("VIDEO not found")
        if a.skin and not os.path.exists(a.skin): p.error("skin not found")
        if a.skin: os.environ["SKIN"] = os.path.abspath(a.skin)
        run(sys.executable, S("new_song.py"), a.name, os.path.abspath(a.video), *([a.start] if a.start is not None else []))
    if a.command in ("new", "build"): build(a)
    if a.command in ("new", "draft") and not a.no_render: render(a, False)
    if a.command == "final": render(a, True)
