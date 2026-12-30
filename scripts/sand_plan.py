"""第 1 站重做用：四臂螺旋排法 + 遊戲落沙公式（每秒 20 刻）。直接執行會做驗算。"""
def four_arm(n):
    c = n // 2
    def ring(r):
        lo, hi = c - r, c + r - 1
        return ([(x, lo) for x in range(lo, hi)] + [(hi, y) for y in range(lo, hi)]
              + [(x, hi) for x in range(hi, lo, -1)] + [(lo, y) for y in range(hi, lo, -1)])
    path = [(c - 1, c - 1)]
    for r in range(2, c + 1):
        R = ring(r); x, y = path[-1]
        s = max(R.index(q) for q in [(x+1,y),(x-1,y),(x,y+1),(x,y-1)] if q in R)
        path += [R[(s + i) % len(R)] for i in range(2*r - 1)]
    step = {}
    for arm, off in enumerate([0, 1, 2, 1]):
        for i, (x, y) in enumerate(path):
            for _ in range(arm): x, y = n - 1 - y, x
            step[x, y] = off + i
    return step

def fall_ticks(h):
    v = d = 0.0; t = 0
    while d < h - 1e-9:
        v += .04; d += v; v *= .98; t += 1
    return t

if __name__ == "__main__":
    s = four_arm(16)
    assert set(s) == {(x, y) for x in range(16) for y in range(16)}
    ok = all(k == 0 or any(s.get(q) == k - 1 for q in ((x+1,y),(x-1,y),(x,y+1),(x,y-1))) for (x, y), k in s.items())
    end = max(2 * (k + 1) + fall_ticks(3 + k) for k in s.values())
    print("cells", len(s), "support ok", ok, "max step", max(s.values()), "last start s", (max(s.values()) + 1) / 10, "all landed s", end / 20)
    print({h: fall_ticks(h) / 20 for h in (1, 2, 3, 5, 10, 20, 34, 68)})
