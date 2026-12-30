"""換一首歌：自動量速度、第一拍、黑邊、調音和音符盒的譜，寫出 songs/名稱/song.json（之後可手改）。
python scripts/new_song.py 名稱 影片路徑 [從原片第幾秒開始]"""
import json, os, re, shutil, subprocess, sys, warnings; warnings.filterwarnings("ignore")
import librosa, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import beat
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); BASE = 60 / beat.P; SR, HOP = 22050, 256; TOTAL = beat.station_start(beat.BARS); T6 = round((19 * 4 * beat.P + beat.FIRST0) * 30) / 30 - beat.FIRST0          # 音符盒站在歌的第 19 小節（長短版一樣）

def tempo_grid(y):
    """固定速度的拍子格線：先粗估，再同時微調速度和相位，讓格線踩到最多起音"""
    on = librosa.onset.onset_strength(y=y, sr=SR, hop_length=HOP); fps = SR / HOP; idx = np.arange(len(on))
    g = float(np.atleast_1d(librosa.beat.beat_track(onset_envelope=on, sr=SR, hop_length=HOP)[0])[0])
    while g < BASE * .75: g *= 2
    while g > BASE * 1.5: g /= 2
    def best(bpms):
        out = (-1, 0, 0)
        for q in bpms:
            p = 60 / q * fps; ph = np.arange(0, p, .5); k = np.arange(int(len(on) / p) - 1); s = np.interp((ph[:, None] + k * p), idx, on).mean(1); i = int(s.argmax())
            if s[i] > out[0]: out = (s[i], q, ph[i] / fps)
        return out
    _, g, _ = best(np.arange(g * .96, g * 1.04, .05)); s, g, ph = best(np.arange(g - .08, g + .08, .005))
    half = len(y) // 2; d = []                                                   # 前後半段的相位差：太大代表歌的速度會變
    for a, off in ((on[:len(on) // 2], 0), (on[len(on) // 2:], len(on) // 2)):
        p = 60 / g * fps; e = np.arange(-p / 2, p / 2); k = np.arange(1, int(len(a) / p) - 1); first = ph * fps + np.ceil((off - ph * fps) / p) * p - off; d.append(e[np.interp(first + e[:, None] + k * p, np.arange(len(a)), a).mean(1).argmax()] / fps)
    return g, ph, d[1] - d[0], s / on.mean()

def downbeat(y, g, ph):
    """四拍裡哪一拍是第一拍：低音變化和和弦變化最大的那一拍"""
    C = librosa.util.normalize(librosa.feature.chroma_cqt(y=librosa.effects.harmonic(y), sr=SR, hop_length=512), axis=0); T = np.arange(ph, len(y) / SR - 61 / g, 60 / g); f = lambda t: C[:, int(t * SR / 512):max(int((t + 60 / g) * SR / 512), int(t * SR / 512) + 1)].mean(1)
    B = np.array([f(t) for t in T]); ch = np.r_[0, np.linalg.norm(np.diff(B, axis=0), axis=1)]; return int(np.argmax([ch[i::4].mean() for i in range(4)]))

def transcribe(y, t0, r):
    """從 t0 秒（音符盒通電那一刻）抓主旋律（每 1/4 拍一格，共 62 格）和每兩拍的根音。音高 0 = 升 Fa，超出範圍就移八度"""
    q = beat.P / 4 / r; seg = y[max(0, int((t0 - .5) * SR)):int((t0 + 62 * q + 1) * SR)]; lead = min(.5, t0); cents = float(librosa.estimate_tuning(y=seg, sr=SR)) * 100; at = lambda c, hop: int(round((lead + c * q) * SR / hop))
    f, _, vp = librosa.pyin(librosa.effects.harmonic(seg, margin=1.5), fmin=110, fmax=880, sr=SR, frame_length=2048, hop_length=HOP); m = librosa.hz_to_midi(f) - cents / 100          # 人聲／主奏的音高曲線
    N = [None] * 62
    for c in range(62):
        a = m[at(c, HOP):max(at(c + 1, HOP), at(c, HOP) + 3)]; a = a[~np.isnan(a)]
        if len(a) >= 3: N[c] = int(round(np.median(a)))
    v = [p for p in N if p is not None]
    if v: sh = min(range(-36, 37, 12), key=lambda k: abs(np.median(v) + k - 73)); N = [None if p is None else p + sh - 66 for p in N]; N = [None if p is None else p + 12 * (p < 0) - 12 * (p > 24) for p in N]; N = [p if p is not None and 0 <= p <= 24 else None for p in N]
    on = librosa.onset.onset_strength(y=librosa.effects.harmonic(seg), sr=SR, hop_length=HOP, fmin=200, fmax=3000); o = np.array([on[max(at(c, HOP) - 2, 0):at(c, HOP) + 4].max() for c in range(62)]); th = np.percentile(o, 70); mel = []; last = None
    for c, p in enumerate(N):
        nxt = N[c + 1] if c < 61 else None
        if p is not None and (p != last or (o[c] > th and c % 2 == 0)) and (p == nxt or c % 2 == 0): mel.append([c, p]); last = p          # 換音或重新起音才響；一閃而過的滑音略過
        elif p is None: last = None
    C = np.abs(librosa.cqt(seg, sr=SR, hop_length=512, fmin=librosa.midi_to_hz(24), n_bins=60, tuning=cents / 100)); R = []
    for i in range(8):                                                             # 根音：低音區最強，再加上和弦三音五音的佐證
        x = C[:, at(i * 8, 512):at(i * 8 + 8, 512)].mean(1); ch = lambda lo, hi: np.array([x[[k for k in range(lo, hi) if k % 12 == pc]].sum() for pc in range(12)]); b, c = ch(4, 30), ch(24, 60); b, c = b / b.max(), c / c.max()
        R.append(int(np.argmax([b[k] + .35 * c[k] + .35 * c[(k + 7) % 12] + .25 * max(c[(k + 4) % 12], c[(k + 3) % 12]) for k in range(12)])))
    R = [(k - 6) % 12 for k in R]; return mel, R + R[-1:], cents

def main(name, video, start=None):
    y, _ = librosa.load(video, sr=SR, mono=True); dur = len(y) / SR; g, ph, drift, conf = tempo_grid(y); r = g / BASE; ph -= .02; first = ph + downbeat(y, g, ph) * 60 / g; bar = 240 / g; skip = (beat.SONG_BAR * 4 * beat.P - beat.FIRST) / r; lo = beat.FIRST0 / r if start is None else float(start) - skip          # skip＝成品開頭比 first 晚幾秒
    first += np.ceil((lo - first) / bar - .02) * bar if start is not None or first < lo - .02 * bar else 0; off = first + skip; need = TOTAL / r
    if off + need > dur: raise SystemExit(f"✖ 長度不夠：需要到第 {off + need:.0f} 秒，這個檔案只有 {dur:.0f} 秒 / Too short: {off + need:.0f} s needed, the file has {dur:.0f} s")
    j = subprocess.run(["ffmpeg", "-ss", str(dur * .3), "-t", "20", "-i", video, "-vf", "cropdetect=24:2:0", "-an", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr; w, h, x, z = map(int, re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", j)[-1])
    mel, roots, cents = transcribe(y, first + (T6 + 2 * beat.P) / r, r)
    d = dict(video=os.path.abspath(video), bpm=round(g, 3), first=round(first, 4), area=[x, z, w, h], focus=[.5, .45], cents=round(cents, 1), duck=.2, mel=mel, roots=roots); p = os.path.join(ROOT, "songs", name); os.makedirs(p, exist_ok=True)
    f = os.path.join(p, "song.json"); old = json.load(open(f, encoding="utf8")) if os.path.exists(f) else {}; d.update({k: old[k] for k in ("skin", "skin_model", "focus", "duck", "notes_gain") if k in old})      # 手動設定的不蓋掉
    if os.environ.get("SKIN"): d["skin"] = "skin.png"; shutil.copy(os.environ["SKIN"], os.path.join(p, "skin.png"))
    json.dump(d, open(os.path.join(p, "song.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print(f"{name}: {g:.2f} 拍/分，成品 {need:.1f} 秒（原片 {off:.2f} → {off + need:.2f}，原片長 {dur:.1f}），輸出 {30 * r:.2f} fps，畫面範圍 {d['area']}，旋律 {len(mel)} 音")
    if beat.SHORTS and need > 60: print(f"⚠ 這首歌比較慢，短版會有 {need:.0f} 秒，超過 60 秒 / Slow song: the Short will be {need:.0f} s, over 60 s")
    if abs(drift) > .06: print(f"⚠ 前後半段拍子差 {drift:.2f} 秒，這首歌速度可能會變，拍子會慢慢跑掉")
    return d
if __name__ == "__main__": sys.stdout.reconfigure(encoding="utf8"); main(*sys.argv[1:4])
