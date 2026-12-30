"""各站共用的小工具：走廊、字牌、影片圖集、依時間出現的 instance。"""
import math, os
import bpy, numpy as np
import clip, lib
from beat import P
from lib import rng

def attr(nt, name, kind="FLOAT"): return nt.add("GeometryNodeInputNamedAttribute", {"Name": name}, data_type=kind).outputs[0]
def cmp(nt, op, a, b): return nt.add("FunctionNodeCompare", {0: a, 1: b}, data_type="FLOAT", operation=op).outputs[0]
def frame(nt): return nt.math("FLOOR", nt.math("ADD", nt.add("GeometryNodeInputSceneTime").outputs["Frame"], .5))
def ss(t, a, b): x = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)

def corridor(v, wall, floor, lamp, y=6):
    """每站開頭的走廊和門洞（門在 y+1）；門牆由大廳的 room 產生"""
    v.room(-3, 3, 0, y, 0, 7, wall, floor, wall, ends=(False, False)); v.fill([-4, 4], [1, y - 1], [3], lamp)      # 燈嵌在牆裡，不凸出來

def img(n):
    im = bpy.data.images.load(os.path.join(lib.TEX, n + ".png"), check_existing=True); im.pack(); return im

def quads(name, qs, mat, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata([p for a in qs for p in a], [], [tuple(range(i * 4, i * 4 + 4)) for i in range(len(qs))])
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(uv if uv is not None else [[0, 0], [1, 0], [1, 1], [0, 1]] * len(qs), np.float32).ravel()); me.materials.append(mat); return me

def sprite(name, tex, emit=1.0, tint=(1, 1, 1)):
    """有透明的平面貼圖，自己發光"""
    m, nt = lib._mat(name); tx = lib._tex(nt, tex, nt.add("ShaderNodeUVMap", uv_map="UVMap").outputs[0])
    c = nt.add("ShaderNodeVectorMath", {0: tx.outputs[0], 1: tint}, operation="MULTIPLY").outputs[0]
    nt.add("ShaderNodeOutputMaterial", {0: nt.add("ShaderNodeMixShader", {0: tx.outputs[1], 1: nt.add("ShaderNodeBsdfTransparent").outputs[0], 2: nt.add("ShaderNodeEmission", {0: c, 1: emit}).outputs[0]}).outputs[0]})
    return m

def flat(name, col, emit=0.):
    m, nt = lib._mat(name); lib._principled(nt, (*col, 1), .85, (*col, 1), emit); return m

def glow(name, col, e=1.):
    """純發光，不受場景燈光影響"""
    m, nt = lib._mat(name); nt.add("ShaderNodeOutputMaterial", {0: nt.add("ShaderNodeEmission", {0: (*col, 1), 1: e}).outputs[0]}); return m

def board(ctx, name, s, px, loc, a=None, b=None, back=True, mat="MC_Text", parent=None, rot=(0, 0, 0), pad=None):
    """像素字牌；a、b 是站內秒數（None = 整站）。parent 可給鏡頭，變成畫面上的字"""
    c, r = ctx["coll"], parent or ctx["root"]; o = [lib.text(c, r, name, s, px, loc, mat)]
    X = [v[0] for v in o[0].bound_box]; pad = px * 5 if pad is None else pad          # 底色照字真正的左右邊緣留白，高度固定一行
    if back: o.append(lib.add_obj(name + "_b", lib.boxes_mesh(name + "_b", [(min(X) - pad, px * 1.5, -px * 2, max(X) + pad, px * 2.5, px * 18)], "MC_UIBoard" if parent and parent.type == "CAMERA" else "MC_TextShadow"), c, r, loc))
    for q in o:
        q.rotation_euler = rot
        if a is not None or b is not None: lib.show(q, ctx["f0"] + round((a if a is not None else -3) * 30), ctx["f0"] + round((b if b is not None else 99) * 30))
    return o

def layer(ctx, name, pos, mesh, on=None, off=None, scale=None, rot=None, move=None, grow=0, **a):
    """instance 層：on <= 影格 < off 才出現；grow>0 時在這麼多格內從 0 長到 1"""
    n = len(pos); on = np.full(n, -1e6) if on is None else np.asarray(on, float); off = np.full(n, 1e7) if off is None else np.asarray(off, float)
    o = lib.points(name, pos, ctx["coll"], ctx["root"], on=on, off=off, **a); nt, geo, out = lib.geo_nodes(o, "GN_" + name); fr = frame(nt)
    sel = nt.add("FunctionNodeBooleanMath", {0: cmp(nt, "GREATER_EQUAL", fr, attr(nt, "on")), 1: cmp(nt, "LESS_THAN", fr, attr(nt, "off"))}, operation="AND").outputs[0]
    age = nt.math("SUBTRACT", fr, attr(nt, "on"))
    if move: geo = nt.add("GeometryNodeSetPosition", {"Geometry": geo, "Offset": move(nt, age)}).outputs[0]
    pts = nt.add("GeometryNodeMeshToPoints", {"Mesh": geo}).outputs[0]
    src = nt.add("GeometryNodeObjectInfo", {"Object": lib.source(ctx, mesh)}, transform_space="ORIGINAL").outputs["Geometry"]
    i = nt.add("GeometryNodeInstanceOnPoints", {"Points": pts, "Selection": sel, "Instance": src})
    if rot: nt.set(i.inputs["Rotation"], rot(nt, age))
    if grow:
        x = nt.math("MINIMUM", nt.math("DIVIDE", nt.math("ADD", age, 1), grow), 1); k = nt.math("SUBTRACT", nt.math("MULTIPLY", x, 1.6), nt.math("MULTIPLY", nt.math("MULTIPLY", x, x), .6))
        nt.set(i.inputs["Scale"], nt.add("ShaderNodeCombineXYZ", {0: k, 1: k, 2: k}).outputs[0])
    elif scale is not None: i.inputs["Scale"].default_value = (scale,) * 3 if np.isscalar(scale) else scale
    nt.l.new(i.outputs[0], out); return o

class Video:
    """MV 片段圖集：場景影格 f 顯示 MV 第 (f-1)/30 秒"""
    def __init__(s, ctx, name, a, b, w, h, cols, crop="920:518:180:20"):
        s.ctx = ctx; s.a = ctx["f0"] + round(a * 30); s.n = round((b - a) * 30) + 1; s.cols = cols; s.rows = math.ceil(s.n / cols)
        v = clip.frames((s.a - 1) / 30, s.n, 30, w, h, crop); A = np.zeros((s.rows * h, cols * w, 3), np.float32)
        for i in range(s.n): r, c = divmod(i, cols); A[r * h:(r + 1) * h, c * w:(c + 1) * w] = v[i]
        s.img = lib.new_image(name, A)
    def color(s, nt, u, v, interp="Linear", name="vf"):
        val = nt.add("ShaderNodeValue"); val.name = name; f = s.ctx["frames"]
        lib.bake(nt.t, f'nodes["{name}"].outputs[0].default_value', 0, f - .5, np.clip(f - s.a, 0, s.n - 1), "CONSTANT"); q = val.outputs[0]
        cl = lambda x: nt.math("MINIMUM", nt.math("MAXIMUM", x, .003), .997)
        U = nt.math("DIVIDE", nt.math("ADD", nt.math("MODULO", q, s.cols), cl(u)), s.cols); V = nt.math("DIVIDE", nt.math("ADD", nt.math("FLOOR", nt.math("DIVIDE", nt.math("ADD", q, .01), s.cols)), cl(v)), s.rows)
        return nt.add("ShaderNodeTexImage", {"Vector": nt.add("ShaderNodeCombineXYZ", {0: U, 1: V}).outputs[0]}, image=s.img, interpolation=interp, extension="EXTEND").outputs[0]

def value(nt, ctx, name, vals, interp="LINEAR"):
    # 跳變的值要在兩格中間換，否則會落在快門打開時，方塊變半透明（看起來閃白）
    v = nt.add("ShaderNodeValue"); v.name = name; lib.bake(nt.t, f'nodes["{name}"].outputs[0].default_value', 0, ctx["frames"] - (.5 if interp == "CONSTANT" else 0), vals, interp); return v.outputs[0]
