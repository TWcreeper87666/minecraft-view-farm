"""被子的布料模擬（自己寫的 PBD）。座標：床頭 x=0、床尾 x=2，寬 y=±0.5，單位是方塊。
碰撞是對整個布面取樣（不只頂點），所以格數再少，硬硬的大板子也會架在人身上，不會穿過去。
玩家會亂踢：手腳和頭是會轉的盒子，角度由 moves() 決定，模擬和畫面用同一組數字。"""
import numpy as np
K = .9375 / 16; Z = .5625; TH = .036                       # TH：布面和身體的間隔（含外層皮膚與布厚）
FRAMES = 190; ARM = 7                                      # 手臂外側離身體中線幾像素：7 = 細手臂 skin，8 = 粗手臂
# 名稱: (關節位置, 盒子下角, 上角（相對關節）, 轉軸, 不可以往哪幾面推（0-5 = -x -y -z +x +y +z）)
PARTS = {"leg_r": ((1.227, 0, Z + 2 * K), (0, -4 * K, -2 * K), (12 * K, 0, 2 * K), "y", (0, 2, 4)), "leg_l": ((1.227, 0, Z + 2 * K), (0, 0, -2 * K), (12 * K, 4 * K, 2 * K), "y", (0, 1, 2)),
         "arm_r": ((.641, 0, Z + 2 * K), (-2 * K, -7 * K, -2 * K), (10 * K, -4 * K, 2 * K), "y", (0, 2, 4)), "arm_l": ((.641, 0, Z + 2 * K), (-2 * K, 4 * K, -2 * K), (10 * K, 7 * K, 2 * K), "y", (0, 1, 2)),
         "head": ((.29, 0, Z + 2 * K), (-4 * K, -4 * K, -4 * K), (4 * K, 4 * K, 4 * K), "x", (2, 3))}
FIXED = [((0, 0, 0), (0, -.5, 0), (2, .5, Z), None, (2,)), ((0, 0, 0), (.524, -4 * K, 0), (1.227, 4 * K, Z + 4 * K), None, (2,))]     # 床、身體
CALM = {2: (4.7, 5.6), 4: (4.7, 5.6), 8: (4.7, 5.6), 16: (1.7, 2.9), 32: (.4, 1.15)}      # 放手後幾秒開始安靜、完全不動：布夠軟才睡得著
def wide_arms():
    """改成粗手臂 skin 的碰撞盒"""
    for k, s in (("arm_r", -1), ("arm_l", 1)): c, l, h, ax, f = PARTS[k]; PARTS[k] = (c, (l[0], min(s * 4, s * 8) * K, l[2]), (h[0], max(s * 4, s * 8) * K, h[2]), ax, f)

AMP = {2: 1., 4: 1., 8: .9, 16: .8, 32: .8}

def moves(n, t):
    """各部位的角度（弧度，抬起為正）；t = 放手後的秒數，放手前就在踢"""
    t = np.asarray(t, float); a, b = CALM[n]; x = np.clip((t - a) / (b - a), 0, 1); e = AMP[n] * (1 - x * x * (3 - 2 * x)); ph = n * .37; s2 = lambda f, p: np.sin(np.pi * (f * t + p)) ** 2
    m = .72 + .28 * np.sin(2.1 * t + ph)
    return {"leg_r": .80 * e * m * s2(2.4, ph), "leg_l": .80 * e * (1.44 - m) * s2(2.4, ph + .5), "arm_r": .5 * e * s2(1.9, ph + .3), "arm_l": .5 * e * s2(1.9, ph + .8), "head": .42 * e * np.sin(2 * np.pi * 1.2 * t + ph)}

def boxes(n, t):
    """(關節, 下角, 上角, 盒子三軸 3x3（列）, 不推的面)"""
    a = moves(n, t); B = [(np.array(c, float), np.array(l), np.array(h), np.eye(3), f) for c, l, h, _, f in FIXED]
    for k, (c, l, h, ax, f) in PARTS.items():
        s, o = np.sin(a[k]), np.cos(a[k]); B.append((np.array(c), np.array(l), np.array(h), np.array([(o, 0, s), (0, 1, 0), (-s, 0, o)] if ax == "y" else [(1, 0, 0), (0, o, s), (0, -s, o)]), f))
    return B

def tris(n):
    i, j = np.meshgrid(np.arange(n), np.arange(n), indexing="ij"); a = (i * (n + 1) + j).ravel(); b, c, d = a + n + 1, a + n + 2, a + 1
    return np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])

def samples(n, m):
    """布面上均勻的點 → (三個頂點編號, 三個權重)"""
    u = np.linspace(0, n, m); U, V = (q.ravel() for q in np.meshgrid(u, u, indexing="ij")); i, j = np.minimum(U.astype(int), n - 1), np.minimum(V.astype(int), n - 1); a, b = U - i, V - j; o = i * (n + 1) + j; lo = a >= b
    return np.stack([o, np.where(lo, o + n + 1, o + n + 2), np.where(lo, o + n + 2, o + 1)], 1), np.stack([np.where(lo, 1 - a, 1 - b), np.where(lo, a - b, a), np.where(lo, b, b - a)], 1)

def push(p, I, w, ww, B, th=TH):
    """把陷進盒子的取樣點推出去，位移按權重分給三個頂點；每個頂點取最大的那次。回傳碰到的頂點"""
    hit = np.zeros(len(p), bool)
    for c, l, h, A, no in B:
        q = ((p[I] * w[..., None]).sum(1) - c) @ A.T; lo, hi = l - th, h + th; ins = ((q > lo) & (q < hi)).all(1)
        if not ins.any(): continue
        x = q[ins]; dd = np.concatenate([x - lo, hi - x], 1); dd[:, 5] *= .55; dd[:, list(no)] = 9; ax = dd.argmin(1); r = np.arange(len(x)); amt = np.where(ax < 3, lo[ax % 3], hi[ax % 3]) - x[r, ax % 3]
        J, k = I[ins], w[ins] / ww[ins, None]; d = (k[..., None] * (amt[:, None] * A[ax % 3])[:, None, :]).reshape(-1, 3); v = J.ravel()
        up = np.zeros_like(p); dn = np.zeros_like(p); np.maximum.at(up, v, d); np.minimum.at(dn, v, d); p += up + dn; hit[v[np.abs(d).max(1) > 1e-5]] = True
    f = p[:, 2] < TH; p[f, 2] = TH; hit |= f; return hit

def simulate(n, frames=FRAMES, size=(1.62, 1.74), center=1.42, z0=2.1, sub=8, it=8):
    """n x n 格的布從 z0 落下，回傳 (frames, (n+1)^2, 3)"""
    a = np.linspace(-.5, .5, n + 1); X, Y = np.meshgrid(center + a * size[0], a * size[1], indexing="ij"); s0 = np.stack([X, Y, np.full_like(X, z0)], -1).reshape(-1, 3)
    m = n + 1; g = np.arange(m * m).reshape(m, m); E = []
    for A, B, k in ((g[:-1], g[1:], 1.), (g[:, :-1], g[:, 1:], 1.), (g[:-1, :-1], g[1:, 1:], 1.), (g[1:, :-1], g[:-1, 1:], .5)):
        ij = np.indices(A.shape)
        for par in range(4):                                # 分批，批內不共用頂點
            s = (ij[0] % 2 + 2 * (ij[1] % 2)) == par
            if s.any(): x, y = A[s], B[s]; E.append((x, y, np.linalg.norm(s0[x] - s0[y], axis=1)[:, None], k))
    I, w = samples(n, max(56, min(64, 2 * n + 1))); ww = (w**2).sum(1); p = s0.copy(); p[:, 2] += .03 * np.sin(p[:, 0] * 5 + 1) * np.cos(p[:, 1] * 4); v = np.zeros_like(p); h = 1 / 30 / sub; out = []; hot = z0 - .7
    for f in range(frames):
        out.append(p.copy())
        for u in range(sub):
            v[:, 2] -= 9.8 * h; v[:, :2] += (np.array([center, 0]) - p[:, :2].mean(0)) * 14 * h; v *= .9985; q = p + v * h; near = q[:, 2].min() < hot; hit = np.zeros(len(q), bool); B = boxes(n, (f + (u + 1) / sub) / 30)
            for r in range(it):
                for A, C, L, k in E:
                    d = q[A] - q[C]; l = np.linalg.norm(d, axis=1, keepdims=True); c = d * (.5 * k * (l - L) / np.maximum(l, 1e-6)); q[A] -= c; q[C] += c
                if near and r % 2: hit |= push(q, I, w, ww, B)
            if near:
                for _ in range(4): hit |= push(q, I, w, ww, B)
            v = np.clip((q - p) / h, -8, 8); v[hit] = np.clip(v[hit] * .72, -2.2, 2.2); p = q
    return np.array(out, np.float32)

def depth(a, n):
    """檢查：整段動畫裡布面陷進身體或床最深多少（方塊），以及那一格"""
    I, w = samples(n, 90); D = []
    for f, p in enumerate(a):
        q = (p[I] * w[..., None]).sum(1); D.append(max(np.minimum(x - l, h - x).min(1).max() for c, l, h, A, _ in boxes(n, f / 30) for x in [(q - c) @ A.T]))
    return max(D), int(np.argmax(D)), int((np.array(D) > 1e-3).sum())

def write_pc2(path, a):
    import struct
    with open(path, "wb") as f: f.write(struct.pack("<12siiffi", b"POINTCACHE2\0", 1, a.shape[1], 0.0, 1.0, a.shape[0])); f.write(a.astype("<f4").tobytes())
