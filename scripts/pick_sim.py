"""挖礦直播的 2D 物理：鎬子是剛體（幾個圓），掉下去撞方塊、彈起、旋轉；方塊有耐久，TNT 會炸出圓洞。
座標 (x, z)，方塊 (i, j) 佔 x:[i-.5,i+.5] z:[j,j+1]。不需要 numpy。"""
import math, random
PTS = [(-.17, .36, .09), (.10, .37, .08), (.34, .34, .09), (.37, .10, .08), (.36, -.17, .09), (.04, .04, .07), (-.18, -.18, .07), (-.38, -.38, .09)]
ORES = ["stone", "cobblestone", "andesite", "coal_ore", "iron_ore", "gold_ore", "diamond_ore", "emerald_ore", "redstone_ore", "lapis_ore", "dirt"]
WGT = [46, 14, 8, 8, 7, 6, 4, 3, 6, 5, 6]

def run(depth, cave, secs, tnt, diamond, big, seed=1, start=.0):
    """tnt=[(生成秒, x)]；回傳方塊、每格姿勢、事件"""
    R = random.Random(seed); W = {(i, -1 - j): R.choices(ORES, WGT)[0] for i in range(-4, 5) for j in range(depth - cave)}
    hp0 = {k: 1 if n == "dirt" else 2 if n in ("stone", "cobblestone", "andesite") else 3 for k, n in W.items()}; hp = dict(hp0)
    x, z, a, vx, vz, w = .6, 7.5, .5, .5, 0., -5.; sub = 12; h = 1 / 30 / sub; pose, crack, broke, boom, T = [], [], {}, [], [dict(t=t, x=tx, z=None, v=0., p=[]) for t, tx in tnt]
    solid = lambda i, j: i < -4 or i > 4 or j < -depth or (i, j) in hp
    last = {}
    def smash(k, t):
        hp.pop(k); broke[k] = t
    for f in range(int(secs * 30) + 1):
        t = f / 30; sc = 2.5 if t < big else 2.5 + 1.5 * min(1, (t - big) / .3); pose.append((x, z, a, sc))
        for q in T:
            if q["z"] is None and t >= q["t"]: q["z"] = z + 5.5; q["f"] = f
            if q["z"] is not None and "end" not in q: q["p"].append((q["x"], q["z"]))
        for s in range(sub):
            tt = t + s * h
            if tt < start: continue
            vz -= 38 * h; w *= .9995; x += vx * h; z += vz * h; a += w * h; ca, sa = math.cos(a), math.sin(a); I = .11 * sc * sc
            for px, pz, pr in PTS:
                rx, rz, rr = (px * ca - pz * sa) * sc, (px * sa + pz * ca) * sc, pr * sc; cx, cz = x + rx, z + rz
                for i in range(math.floor(cx - rr + .5), math.floor(cx + rr + .5) + 1):
                    for j in range(math.floor(cz - rr), math.floor(cz + rr) + 1):
                        if not solid(i, j): continue
                        qx, qz = min(max(cx, i - .5), i + .5), min(max(cz, j), j + 1.); dx, dz = cx - qx, cz - qz; d = math.hypot(dx, dz)
                        if d >= rr: continue
                        if d < 1e-6: dx, dz, d = 0., 1., 1.; pen = rr
                        else: pen = rr - d
                        nx, nz = dx / d, dz / d; ux, uz = vx - w * rz, vz + w * rx; un = ux * nx + uz * nz; x += nx * pen * .5; z += nz * pen * .5; cx, cz = x + rx, z + rz
                        if un >= 0: continue
                        rn = rx * nz - rz * nx; J = -(1.38 if un < -2 else 1.) * un / (1 + rn * rn / I); ut = -ux * nz + uz * nx; Jt = max(-.3 * J, min(.3 * J, -ut / (1 + (rx * nx + rz * nz)**2 / I)))
                        fx, fz = J * nx - Jt * nz, J * nz + Jt * nx; vx += fx; vz += fz; w += (rx * fz - rz * fx) / I
                        k = (i, j)
                        if un < -1.6 and k in hp and tt - last.get(k, -9) > .06:
                            last[k] = tt; hp[k] -= 1 if t < diamond else 2 if t < big else 3
                            if hp[k] <= 0: smash(k, tt)
                            else: crack.append((k, tt, 1 - hp[k] / hp0[k]))
                            if abs(vz) < 5: vz += 1.2 * nz; w += R.uniform(-3, 3)      # 遊戲裡鎬子永遠不會停住
            w = max(-13, min(13, w)); vx = max(-9, min(9, vx)); vz = max(-19, min(14, vz))
        for q in T:
            if q["z"] is None or "end" in q: continue
            q["v"] -= 24 / 30; nz = q["z"] + q["v"] / 30
            while solid(round(q["x"]), math.floor(nz)) and nz < q["z"] + 1: nz = math.floor(nz) + 1.; q["v"] = 0.
            q["z"] = nz
            if t >= q["t"] + 1.0:
                q["end"] = f + 1; bz = q["z"] + .5; boom.append((q["x"], bz, t + 1 / 30))
                for k in list(hp):
                    if math.hypot(k[0] - q["x"], k[1] + .5 - bz) < 2.9: smash(k, t + 1 / 30)
                d = math.hypot(x - q["x"], z - bz); g = 9 / max(1, d * .6); vx += (x - q["x"]) / max(d, .3) * g * .5; vz += max(.35, (z - bz) / max(d, .3)) * g; w += R.uniform(-6, 6)
    return dict(world=W, hp=hp, pose=pose, crack=crack, broke=broke, boom=boom, tnt=T)
