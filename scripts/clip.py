"""畫面內容（Rickroll）。只讀取使用者自己的影片檔，裁切後縮小成方塊像素。
要換歌：見 song.py。"""
import subprocess
import numpy as np
import song
SRC = song.SRC

def recrop(crop):
    """各站的裁切是照 Rickroll 的 920x690 畫面寫的；別的影片用同樣比例，換算到它自己的有效畫面（song.json 的 area）"""
    if song.DEFAULT: return crop
    w, h, x, y = map(int, crop.split(":")); X, Y, W, H = song.C["area"]
    k = min(W / w, H / h) * (min(1, max(w / 920, h / 690)) if w < 900 else 1); a, b = w * k, h * k
    cx, cy = song.C.get("focus", [.5, .45]); x = min(max(X + W * cx - a / 2, X), X + W - a); y = min(max(Y + H * cy - b / 2, Y), Y + H - b)
    return f"{int(a) // 2 * 2}:{int(b) // 2 * 2}:{int(x)}:{int(y)}"

def frames(start, n, fps, w, h, crop):
    """回傳 (n,h,w,3) 0..1，第 0 列在最下面。start、fps 是模板時間；crop='寬:高:x:y'"""
    t = song.real(start); pad = 0
    if t < 0: pad = min(n - 1, int(np.ceil(-t * fps * song.RATE))); t += pad / (fps * song.RATE)      # 開頭早於原片：重複第一格
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(t, 0):.6f}", "-i", SRC, "-frames:v", str(n - pad), "-vf",
        f"fps={fps * song.RATE:.6f},crop={recrop(crop)},scale={w}:{h}:flags=area,format=rgb24", "-f", "rawvideo", "-"], capture_output=True, check=True)
    a = np.frombuffer(r.stdout, np.uint8).reshape(-1, h, w, 3)
    if pad: a = np.concatenate([a[:1].repeat(pad, 0), a])
    assert len(a) == n, (len(a), n)
    return a[:, ::-1].astype(np.float32) / 255

def shrink(a, w, h):
    n, H, W, _ = a.shape
    return a.reshape(n, h, H // h, w, W // w, 3).mean((2, 4))

def two_tone(a):
    """紅石燈只有亮/暗：用紅色通道，每段用固定門檻，避免閃爍"""
    r = a[..., 0]; w = r.shape[2]; q = lambda p: np.percentile(r, p, (1, 2), keepdims=True); lo, hi, x, y = q(30), q(97), q(.5), q(99.5)
    flat = np.where(y - x < .15, .5, .5 * (x + y))                    # 大片全白或全黑（剪影、動畫）：改看最亮和最暗的中間，整格同色就看亮不亮
    on = r > np.where((lo > .85) | (hi < .08), flat, .5 * (lo + hi))
    if w < 64: return on
    r = a[..., 1]                        # 綠色通道的五官對比比紅色清楚
    k = w // 9; p = np.pad(r, ((0, 0), (k, k), (k, k)), "edge").cumsum(1).cumsum(2); p = np.pad(p, ((0, 0), (1, 0), (1, 0)))
    d = 2 * k; H, W = r.shape[1:]; m = (p[:, d:d+H, d:d+W] - p[:, :H, d:d+W] - p[:, d:d+H, :W] + p[:, :H, :W]) / d**2
    return on & (r > .86 * m)             # 比周圍暗的地方熄燈，五官才看得出來

def dither(a, amount):
    """有序抖動，讓少少幾種顏色也能表現漸層"""
    b = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - .47
    H, W = a.shape[1:3]; return np.clip(a + amount * np.tile(b, (H // 4 + 1, W // 4 + 1))[:H, :W, None], 0, 1)

def oklab(c):
    c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055)**2.4)
    m = np.cbrt(c @ np.array([[.4122214708, .2119034982, .0883024619], [.5363325363, .6806995451, .2817188376], [.0514459929, .1073969566, .6299787005]]))
    return m @ np.array([[.2104542553, 1.9779984951, .0259040371], [.7936177850, -2.4285922050, .7827717662], [-.0040720468, .4505937099, -.8086757660]])

def nearest(a, pal):
    """a (...,3) -> 最接近的 pal 編號"""
    q = (a * 31).round().astype(int); key = q[..., 0] * 1024 + q[..., 1] * 32 + q[..., 2]
    u, inv = np.unique(key, return_inverse=True)
    c = np.stack([u // 1024, u // 32 % 32, u % 32], 1) / 31; L, P = oklab(c), oklab(np.asarray(pal))
    return ((L[:, None] - P[None])**2).sum(-1).argmin(1)[inv].reshape(a.shape[:-1])
