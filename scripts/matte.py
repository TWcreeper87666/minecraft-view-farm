"""人物去背（mediapipe，加上 config.json 指定的 u2netp 模型取平均；都沒裝就用整個畫面）。
python scripts/matte.py [起始秒 張數 fps 寬 高] → assets/generated/matte.npy（張,高,寬,RGBA；第 0 列在最下面）"""
import os, sys, warnings; warnings.filterwarnings("ignore"); os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
import cv2, numpy as np
try: import mediapipe as mp; S_ = mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=0)
except Exception: S_ = None; print("mediapipe not available: station 11 will stack whole frames")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import clip, config, song
import beat
t, n, fps, W, H = (float(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (beat.station_start(beat.BAR_S11) + beat.b(4), 127, 15, 64, 36)      # 預設 = 第 11 站
v = (clip.frames(t, n, fps, W * 8, H * 8, "920:518:180:20")[:, ::-1] * 255).round().astype(np.uint8)
o = None
if S_ and config.C.get("u2netp"): import onnxruntime as ort; o = ort.InferenceSession(config.C["u2netp"], providers=["CPUExecutionProvider"]); nm = o.get_inputs()[0].name
out = np.zeros((n, H, W, 4), np.uint8)
for i, f in enumerate(v):
    f = np.ascontiguousarray(f); a = S_.process(f).segmentation_mask if S_ else np.zeros(f.shape[:2]); x = ((cv2.resize(f, (320, 320)) / 255. - [.485, .456, .406]) / [.229, .224, .225]).transpose(2, 0, 1)[None].astype(np.float32)
    if o: u = o.run(None, {nm: x})[0][0, 0]; a = (a + cv2.resize((u - u.min()) / (np.ptp(u) + 1e-6), (W * 8, H * 8))) / 2
    m = a > .5
    k, L, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8)); m = np.isin(L, [q for q in range(1, k) if st[q, 4] > .01 * m.size]).astype(float)
    g = m.reshape(H, 8, W, 8).mean((1, 3)); c = (f * m[..., None]).reshape(H, 8, W, 8, 3).sum((1, 3)) / np.maximum(m.reshape(H, 8, W, 8).sum((1, 3)), 1)[..., None]
    if m.mean() < .06: c = cv2.resize(f, (W, H), interpolation=cv2.INTER_AREA); g = np.ones((H, W))      # 這一格沒有人：整個畫面都疊
    out[i] = np.concatenate([c, (g > .5)[..., None] * 255], -1)[::-1]
np.save(os.path.join(song.GEN, "matte.npy"), out); print("MATTE", out.shape, "coverage", (out[..., 3] > 0).mean((1, 2)).round(2)[::8])
