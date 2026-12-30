"""玩家模型與動作。姿勢公式照遊戲的人形模型：走路擺動、揮手（攻擊／挖／放共用同一個揮手）、手持物品位置。
遊戲模型座標（x 右、y 向下、z 向後）換到 Blender：(x, z, -y)。"""
import math, os
import bpy, numpy as np
from mathutils import Matrix, Vector
import lib
import song
PX1 = .9375 / 16                         # 遊戲裡玩家 skin 一個像素的大小（總高 1.875 格）

def load_skin():
    """讀 skin → (64,64,RGBA，第 0 列在上), 是否細手臂。支援 64x64、舊版 64x32（左手左腳用右邊鏡射）、高清（縮成 64）"""
    if not os.path.exists(song.SKIN): raise SystemExit("找不到 skin：" + song.SKIN)
    im = bpy.data.images.load(song.SKIN); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[::-1]; bpy.data.images.remove(im); k = w // 64
    if w % 64 or h not in (w, w // 2) or k < 1: raise SystemExit(f"skin 要是 64x64 或 64x32（或等比放大），這張是 {w}x{h}")
    if k > 1: a = a[k // 2::k, k // 2::k]
    if h == w // 2:
        a = np.concatenate([a, np.zeros((32, 64, 4), np.float32)])
        for (sx, sy), (dx, dy) in (((0, 16), (16, 48)), ((40, 16), (32, 48))):      # 四個側面左右翻，左右側互換；上下面也翻
            for s, d, m, y0, y1 in ((0, 8, 4, 4, 16), (4, 4, 4, 4, 16), (8, 0, 4, 4, 16), (12, 12, 4, 4, 16), (4, 4, 4, 0, 4), (8, 8, 4, 0, 4)): a[dy + y0:dy + y1, dx + d:dx + d + m] = a[sy + y0:sy + y1, sx + s:sx + s + m][:, ::-1]
    if a[0:16, 32:64, 3].min() > .5: a[0:16, 32:64, 3] = 0                          # 舊 skin 沒畫帽子時整塊不透明，遊戲也會當作沒有
    slim = bool(a[20:32, 54:56, 3].max() < .5 and h == w) if song.SKIN_MODEL == "auto" else song.SKIN_MODEL == "slim"
    a[..., :3][a[..., 3] < .5] = 0; return a, slim

def skin_mesh(name, px, parts):
    """parts: [(貼圖左上角 u,v, 寬,高,深, 相對關節的左前下角 x,y,z, 外層膨脹)]，單位都是 skin 像素，正面朝 -Y。
    每個不透明像素一個面，所以外層（帽子、外套）的透明處自然是空的。"""
    V, F, UV = [], [], []
    for u, v, w, h, d, x, y, z, g in parts:
        lo = np.array([x - g, y - g, z - g], float); sz = np.array([w, d, h]) + 2 * g
        faces = [(u, v + d, d, h, (0, 1, 1), (0, -1, 0), (0, 0, -1)), (u + d, v + d, w, h, (0, 0, 1), (1, 0, 0), (0, 0, -1)),
                 (u + d + w, v + d, d, h, (1, 0, 1), (0, 1, 0), (0, 0, -1)), (u + 2 * d + w, v + d, w, h, (1, 1, 1), (-1, 0, 0), (0, 0, -1)),
                 (u + d, v, w, d, (0, 1, 1), (1, 0, 0), (0, -1, 0)), (u + d + w, v, w, d, (0, 1, 0), (1, 0, 0), (0, -1, 0))]
        for fu, fv, a, b, o, r, dn in faces:
            o, r, dn = lo + np.array(o) * sz, np.array(r) * sz / a, np.array(dn) * sz / b
            for i in range(a):
                for j in range(b):
                    if px[fv + j, fu + i, 3] < .5: continue
                    k = len(V); V += [tuple((o + r * p + dn * q) * PX1) for p, q in ((i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j))]
                    F.append((k, k + 1, k + 2, k + 3)); UV += [((fu + i + .5) / 64, 1 - (fv + j + .5) / 64)] * 4
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(UV, np.float32).ravel())
    me.materials.append(bpy.data.materials["MC_Player"]); return me

def item_mesh(tex, mat):
    """遊戲的平面物品：一個像素厚的立體薄片；x -0.5..0.5，z 0..1，正面 -Y"""
    im = bpy.data.images.load(os.path.join(lib.TEX, tex + ".png"), check_existing=True); im.pack(); lib.image_material(mat, im, emit=.08)
    px = np.empty(1024, np.float32); im.pixels.foreach_get(px); on = np.pad(px.reshape(16, 16, 4)[..., 3] > .5, 1); V, F, UV = [], [], []
    for z in range(16):
        for x in range(16):
            if not on[z + 1, x + 1]: continue
            for n, a, c in lib.DIRS:
                if n[1] == 0 and on[z + 1 + n[2], x + 1 + n[0]]: continue
                k = len(V); F.append((k, k + 1, k + 2, k + 3)); UV += [((x + .5) / 16, (z + .5) / 16)] * 4
                for sa, sc in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    q = [(n[i] + a[i] * sa + c[i] * sc) / 2 for i in range(3)]; V.append(((x - 7.5 + q[0]) / 16, q[1] / 16, (z + .5 + q[2]) / 16))
    me = bpy.data.meshes.new(mat); me.from_pydata(V, [], F)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(UV, np.float32).ravel()); me.materials.append(bpy.data.materials[mat]); return me

def dig(tick):
    """按住左鍵：揮到一半（3 刻）就重新開始，每 4 刻一輪"""
    p = np.mod(tick, 4); return np.where(p < 3, p / 6, .5 + .5 * (p - 3))

def once(tick):
    """點一下：完整揮手 6 刻"""
    return np.where((tick >= 0) & (tick < 6), tick / 6, 0)

class Player:
    def __init__(s, ctx, loc, name="player"):
        c, r = ctx["coll"], ctx["root"]; s.ctx = ctx
        px, s.slim = load_skin(); im = bpy.data.images.get("player_skin") or lib.new_image("player_skin", px[::-1]); lib.image_material("MC_Player", im, emit=.12); A = 3 if s.slim else 4
        s.P = lib.add_obj(name, None, c, r, loc, (0, 0, math.pi))            # 轉 180 度，面向 +Y
        def part(n, joint, *parts):
            o = lib.add_obj(f"{name}_{n}", skin_mesh(f"{name}_{n}", px, parts), c, s.P, [k * PX1 for k in joint]); o.rotation_mode = "XZY"; return o
        s.body = part("body", (0, 0, 24), (16, 16, 8, 12, 4, -4, -2, -12, 0), (16, 32, 8, 12, 4, -4, -2, -12, .25))
        s.leg_r = part("leg_r", (-1.9, 0, 12), (0, 16, 4, 12, 4, -2, -2, -12, 0), (0, 32, 4, 12, 4, -2, -2, -12, .25))
        s.leg_l = part("leg_l", (1.9, 0, 12), (16, 48, 4, 12, 4, -2, -2, -12, 0), (0, 48, 4, 12, 4, -2, -2, -12, .25))
        s.head = part("head", (0, 0, 24), (0, 0, 8, 8, 8, -4, -4, 0, 0), (32, 0, 8, 8, 8, -4, -4, 0, .5))
        s.arm_r = part("arm_r", (-5, 0, 22), (40, 16, A, 12, 4, 1 - A, -2, -10, 0), (40, 32, A, 12, 4, 1 - A, -2, -10, .25))
        s.arm_l = part("arm_l", (5, 0, 22), (32, 48, A, 12, 4, -1, -2, -10, 0), (48, 48, A, 12, 4, -1, -2, -10, .25))

    def hold(s, mesh, rot, move, scale, a, b):
        """右手拿東西；rot/move/scale 是遊戲模型檔 thirdperson_righthand 的數字"""
        R, T, d = Matrix.Rotation, Matrix.Translation, math.radians
        A = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
        H = R(d(-90), 4, "X") @ R(d(180), 4, "Y") @ T((1 / 16, 2 / 16, -10 / 16))
        D = T(Vector(move) / 16) @ R(d(rot[0]), 4, "X") @ R(d(rot[1]), 4, "Y") @ R(d(rot[2]), 4, "Z") @ Matrix.Scale(scale, 4)
        C = Matrix(((1, 0, 0, 0), (0, 0, 1, -.5), (0, -1, 0, 0), (0, 0, 0, 1)))
        o = lib.add_obj(mesh.name + "_held", mesh, s.ctx["coll"], s.arm_r); o.matrix_basis = Matrix.Scale(.9375, 4) @ A @ H @ D @ C
        lib.show(o, a, b); return o

    def pose(s, t, pitch=0., yaw=0., swing=0., limb=0., amount=0., holding=0.):
        """t 秒；pitch 低頭為正、yaw 頭相對身體（Blender 方向）；swing 0..1 揮手進度；limb 走路相位（刻）；amount 走路幅度"""
        z = np.zeros(len(t)); pitch, yaw, f, limb, amount, holding = (z + v for v in (pitch, yaw, swing, limb, amount, holding)); age = t * 20
        w = limb * .6662; cos, sin = np.cos, np.sin
        rx, lx = cos(w + math.pi) * amount, cos(w) * amount; ry, rz, ly, lz = z.copy(), z.copy(), z.copy(), z.copy()
        rx = np.where(holding > 0, rx * .5 - math.pi / 10, rx)
        b = np.where(f > 0, sin(np.sqrt(f) * math.tau) * .2, 0)                # 身體跟著扭
        ry += b; ly += b; lx = lx + b
        k = sin((1 - (1 - f)**4) * math.pi); k2 = sin(f * math.pi) * -(pitch - .7) * .75
        rx = rx - np.where(f > 0, k * 1.2 + k2, 0); ry += b * 2; rz += np.where(f > 0, sin(f * math.pi) * -.4, 0)
        bz, bx = cos(age * .09) * .05 + .05, sin(age * .067) * .05             # 站著時手的微微晃動
        rz += bz; lz -= bz; rx += bx; lx -= bx
        fr = s.ctx["frames"]
        def rot(o, x, y, zz):
            for i, v in enumerate((x, zz, -y)): lib.bake(o, "rotation_euler", i, fr, v)
        rot(s.arm_r, rx, ry, rz); rot(s.arm_l, lx, ly, lz); rot(s.head, pitch, -yaw, z); rot(s.body, z, b, z)
        rot(s.leg_r, cos(w) * 1.4 * amount, z, z); rot(s.leg_l, cos(w + math.pi) * 1.4 * amount, z, z)
        for o, sg in ((s.arm_r, -1), (s.arm_l, 1)):                            # 肩膀跟著身體扭
            lib.bake(o, "location", 0, fr, sg * cos(b) * 5 * PX1); lib.bake(o, "location", 1, fr, -sg * sin(b) * 5 * PX1)
