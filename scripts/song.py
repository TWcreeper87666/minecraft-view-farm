"""換歌的設定。整條路徑、動畫、節拍格線都不變，只換影片、速度、起點、文字和音符盒的譜。
選歌：環境變數 SONG=名稱（預設 rickroll），設定在 songs/名稱/song.json。
場景永遠用模板時間（113.64 拍/分）做；新歌的速度不同時，畫面以 30×RATE fps 播放，拍子就對得上，影片本身維持原速。
python scripts/song.py → 印出給 shell 用的變數"""
import json, os
from beat import FIRST, P, SHORTS, SONG_BAR
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = os.environ.get("SONG") or "rickroll"; DEFAULT = NAME == "rickroll" and os.path.exists(os.path.join(ROOT, "mc_oneshot_v2.blend"))
DIR = os.path.join(ROOT, "songs", NAME); _j = os.path.join(DIR, "song.json")
if not os.path.exists(_j): raise SystemExit(f"No song called \"{NAME}\". Run: python make.py new {NAME} VIDEO")
C = json.load(open(_j, encoding="utf8"))
FADE = .9 if SHORTS else 2.0                                # 結尾畫面和音樂一起淡出幾秒
SRC = C["video"]; RATE = C["bpm"] * P / 60; FPS_OUT = 30 * RATE
OFFSET = C["first"] + (SONG_BAR * 4 * P - FIRST) / RATE        # 成品第 0 秒 = 原片第幾秒
if not SHORTS and OFFSET < -1: raise SystemExit(f"song.json was made for a Short that starts near the beginning. Run again without --shorts: python make.py new {NAME} VIDEO")
BLEND = os.path.join(ROOT, "mc_oneshot_v2.blend") if DEFAULT else os.path.join(DIR, "scene.blend")
SKIN = os.path.join(DIR, C["skin"]) if C.get("skin") else next(p for p in (os.path.join(ROOT, "assets", "skins", n) for n in ("player_slim.png", "default.png")) if os.path.exists(p))      # skin：png 檔（可放在歌的資料夾，或寫完整路徑）
SKIN_MODEL = C.get("skin_model", "auto")    # auto＝看圖判斷；slim＝細手臂（Alex）；classic＝粗手臂（Steve）
GEN = os.path.join(ROOT, "assets", "generated") if DEFAULT else os.path.join(DIR, "generated")          # 每首歌各自的影片貼圖
RENDERS = os.path.join(ROOT, "renders") if DEFAULT else os.path.join(DIR, "renders")
OUT = NAME + ("_shorts" if SHORTS else "")
if SHORTS: BLEND, GEN, RENDERS = (os.path.join(DIR, "shorts", n) for n in ("scene.blend", "generated", "renders"))
for d in (GEN, os.path.join(ROOT, "assets", "generated"), os.path.join(RENDERS, "draft"), os.path.join(RENDERS, "test")): os.makedirs(d, exist_ok=True)

def real(t):
    """模板時間（秒）→ 原片時間（秒）"""
    return t / RATE + OFFSET

if __name__ == "__main__":
    u = lambda p: p.replace("\\", "/")
    import beat; n = round(beat.station_start(beat.BARS) * 30); print(f"FRAMES={n} VFADE='fade=t=out:st={n / FPS_OUT - FADE:.3f}:d={FADE}' NAME='{NAME}' BLEND='{u(BLEND)}' RENDERS='{u(RENDERS)}' FPS_OUT={FPS_OUT:.6f}")
