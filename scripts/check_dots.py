"""找算圖壞點：python scripts/check_dots.py 資料夾 起 迄。壞點是一小撮純紅／純綠／純藍／洋紅的像素，前一格和後一格附近都沒有。可分段同時跑。"""
import sys, site, os; sys.path.append(site.getusersitepackages())
import cv2, numpy as np
cv2.setNumThreads(1); d = sys.argv[1]; a, b = int(sys.argv[2]), int(sys.argv[3]); M = {}
def mask(f):
    p = os.path.join(d, f"f_{f:04d}.png")
    if f not in M: im = cv2.imread(p) if os.path.exists(p) else None; M[f] = None if im is None else (((im > 250) | (im < 5)).all(2) & (im > 250).any(2) & (im < 5).any(2)).astype(np.uint8)
    return M[f]
for f in range(a, b + 1):
    m = mask(f)
    if m is None: break
    if m.any():
        o = [cv2.dilate(q, np.ones((25, 25))) for q in (mask(f - 1), mask(f + 1)) if q is not None]; x = m & ~np.maximum.reduce(o) & 1; n = int(x.sum())
        if n > 2: y, k = np.argwhere(x)[0]; print("DOT", f, n, "px near", k, y)
    M.pop(f - 1, None)
print("done", a, b)
