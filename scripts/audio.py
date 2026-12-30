"""成品音軌：原曲裁到起點，音符盒站時原曲變小聲、每顆音符盒亮的那一刻真的發聲。
音色全部自己合成（不用遊戲音效）。SONG=名稱 python scripts/audio.py → renders/audio.wav"""
import json, os, subprocess, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import beat, song
SR = 48000; BARS_TOTAL, BAR_NOTES = beat.BARS, beat.BAR_S06                # 全片小節數、音符盒站從第幾小節開始
total = beat.station_start(BARS_TOTAL) / song.RATE; n = round(total * SR); T6 = beat.station_start(BAR_NOTES)
at = lambda b: (T6 + b * beat.P) / song.RATE              # 站內第 b 拍 → 成品秒數

def source():
    t = max(song.OFFSET, 0); r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.6f}", "-i", song.SRC, "-t", f"{total:.4f}", "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True)
    a = np.frombuffer(r.stdout, np.float32).reshape(-1, 2); k = round(max(-song.OFFSET, 0) * SR); out = np.zeros((n, 2)); m = min(len(a), n - k); out[k:k + m] = a[:m]
    if m < n - k - SR // 10: print("注意：原曲不夠長，結尾少", round((n - k - m) / SR, 1), "秒")
    return out

def tone(kind, pitch, cents):
    """音高照遊戲：0 = 升 Fa，每格半音；cents 跟著原曲的調音微調"""
    rng = np.random.default_rng(int(pitch)); f = 440 * 2**((66 + pitch - 69 + cents / 100) / 12); t = np.arange(int(SR * .9)) / SR; s = lambda q, a, d: a * np.sin(2 * np.pi * f * q * t) * np.exp(-t / d)
    if kind == "lead": y = s(1, 1, .28) + s(2, .55, .20) + s(3, .22, .12) + s(4, .25, .07) + s(7, .12, .03) + .10 * rng.normal(size=len(t)) * np.exp(-t / .004)
    elif kind == "bass": f /= 4; y = sum(np.sin(2 * np.pi * f * h * t) / h**1.1 * np.exp(-t * (3 + 2.2 * h)) for h in range(1, 9)) * 1.0
    elif kind == "kick": y = 1.3 * np.sin(2 * np.pi * (52 * t + 95 * .03 * (1 - np.exp(-t / .03)))) * np.exp(-t / .11)
    else: h = np.diff(rng.normal(size=len(t) + 1)); y = .28 * h * np.exp(-t / .07) + .5 * np.sin(2 * np.pi * 190 * t) * np.exp(-t / .05)
    return y * np.minimum(1, t / .0015) * np.minimum(1, (t[-1] - t) / .05)

def main():
    a = source(); ev = json.load(open(os.path.join(song.GEN, "notes.json"))); C = song.C; vol = dict(lead=.30, bass=.34, kick=.42, snare=.20); mix = np.zeros((n + SR, 2)); cache = {}
    for e in ev:
        q = (e["kind"], e["pitch"]); y = cache.setdefault(q, tone(*q, C.get("cents", 0))) * vol[e["kind"]]; i = round(at(e["beat"]) * SR); p = np.clip(e["x"] / 12, -1, 1) * .8       # 左右聲道照音符盒的位置
        mix[i:i + len(y)] += y[:, None] * np.sqrt([(1 - p) / 2, (1 + p) / 2]) * 1.41
    E = 13 if song.SHORTS else 17                             # 音符盒彈到第幾拍
    k = C.get("duck", .2); tt = np.arange(n) / SR; g = np.interp(tt, [at(1.5), at(2), at(E - .5), at(E + 1.5)], [0, 1, 1, 0]); g = g * g * (3 - 2 * g)
    ref = np.sqrt((a[round(at(2) * SR):round(at(E) * SR)]**2).mean()); m = np.sqrt((mix[round(at(2) * SR):round(at(E) * SR)]**2).mean()); mix *= C.get("notes_gain", .8) * ref / max(m, 1e-6)          # 音符盒的響度對齊原曲
    out = a * (1 - (1 - k) * g)[:, None] + mix[:n]; fade = np.sin(np.clip((total - tt) / song.FADE, 0, 1) * np.pi / 2); out *= fade[:, None]
    if song.SHORTS: out *= np.sin(np.clip(tt / .9, 0, 1) * np.pi / 2)[:, None]**2          # 從歌的中間切進來，開頭淡入
    pk = np.abs(out); lim = .97; out = np.where(pk > .8, np.sign(out) * (.8 + (lim - .8) * np.tanh((pk - .8) / (lim - .8))), out)
    p = os.path.join(song.RENDERS, "audio.wav")
    with wave.open(p, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    print("AUDIO", round(total, 2), "s notes", len(ev), "peak", pk.max().round(2), "station", round(at(0), 2), round(at(20), 2))
if __name__ == "__main__": main()
