"""共用工具：貼圖圖集、方塊網格、材質、牌子、鏡頭曲線。1 方塊 = 1 公尺。

座標慣例（每站的區域座標）：入口在原點、往 +Y 前進、地板頂面 z=0。
方塊 (i,j,k) 佔據 x:[i-.5,i+.5]  y:[j,j+1]  z:[k,k+1]。
"""
import json, math, os, random
import bpy
import numpy as np
import song
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, "assets", "textures")
GEN = os.path.join(ROOT, "assets", "generated")
FONT = os.path.join(ROOT, "assets", "font", "unifont_subset.hex")                    # 完整版太大，只留英文、西歐字母和幾個符號；要別的文字就換成 Unifont 的完整 .hex
FPS = 30

# ---------------------------------------------------------------- 方塊定義
# 名稱: (頂面, 側面, 底面, 自發光, 粗糙度)
def _b(top, side=None, bottom=None, emit=0.0, rough=0.9):
    side = side or top
    return (top, side, bottom or top, emit, rough)

COLORS = ["white", "light_gray", "gray", "black", "brown", "red", "orange", "yellow",
          "lime", "green", "cyan", "light_blue", "blue", "purple", "magenta", "pink"]
BLOCKS = {
    "sand": _b("sand"), "red_sand": _b("red_sand"),
    "sandstone": _b("sandstone_top", "sandstone", "sandstone_bottom"),
    "cut_sandstone": _b("sandstone_top", "cut_sandstone"),
    "chiseled_sandstone": _b("sandstone_top", "chiseled_sandstone"),
    "smooth_sandstone": _b("sandstone_top"),
    "terracotta": _b("terracotta"), "orange_terracotta": _b("orange_terracotta"),
    "cyan_terracotta": _b("cyan_terracotta"),
    "deepslate_bricks": _b("deepslate_bricks"), "deepslate_tiles": _b("deepslate_tiles", rough=0.45),
    "polished_deepslate": _b("polished_deepslate", rough=0.4),
    "blackstone_bricks": _b("polished_blackstone_bricks"),
    "polished_blackstone": _b("polished_blackstone", rough=0.4),
    "gilded": _b("gilded_blackstone"),
    "redstone_block": _b("redstone_block"),
    "lamp_off": _b("redstone_lamp"), "lamp_on": _b("redstone_lamp_on", emit=2.5),
    "snow": _b("snow"), "packed_ice": _b("packed_ice", rough=0.25),
    "blue_ice": _b("blue_ice", rough=0.12),
    "prismarine_bricks": _b("prismarine_bricks"), "dark_prismarine": _b("dark_prismarine"),
    "sea_lantern": _b("sea_lantern", emit=1.2), "shroomlight": _b("shroomlight", emit=3.0),
    "glowstone": _b("glowstone", emit=3.0),
    "froglight": _b("pearlescent_froglight_top", "pearlescent_froglight_side", emit=.75),
    "spruce_planks": _b("spruce_planks"), "dark_oak_planks": _b("dark_oak_planks"),
    "spruce_log": _b("spruce_log_top", "spruce_log"),
    "stone_bricks": _b("stone_bricks"), "mossy_stone_bricks": _b("mossy_stone_bricks"),
    "cracked_stone_bricks": _b("cracked_stone_bricks"),
    "polished_andesite": _b("polished_andesite"),
    "birch_planks": _b("birch_planks"), "oak_planks": _b("oak_planks"), "bricks": _b("bricks"), "cobblestone": _b("cobblestone"),
    "grass": _b("g_top", "g_side", "dirt"), "dirt": _b("dirt"), "path": _b("dirt_path_top", "dirt_path_side", "dirt"), "stone": _b("stone"), "andesite": _b("andesite"),
    "oak_log": _b("oak_log_top", "oak_log"), "leaves": _b("g_leaf"), "hay": _b("hay_block_top", "hay_block_side"), "coal_ore": _b("coal_ore"), "iron_ore": _b("iron_ore"),
    "repeat_cmd": _b("repeating_command_block_front", "repeating_command_block_side", "repeating_command_block_back", emit=.5), "obsidian": _b("obsidian"), "tnt": _b("tnt_top", "tnt_side", "tnt_bottom"), "bedrock": _b("bedrock"),
    "gold_block": _b("gold_block"), "diamond_block": _b("diamond_block"), "iron_block": _b("iron_block"), "emerald_ore": _b("emerald_ore"), "lapis_ore": _b("lapis_ore"), "redstone_ore": _b("redstone_ore"),
    "gold_ore": _b("gold_ore"), "diamond_ore": _b("diamond_ore"), "note_block": _b("note_block"), "smooth_stone": _b("smooth_stone"), "bookshelf": _b("oak_planks", "bookshelf"), "pumpkin": _b("pumpkin_top", "pumpkin_side"), "barrel": _b("barrel_top", "barrel_side", "barrel_bottom"), "blue_wool": _b("blue_wool"), "white_wool": _b("white_wool"), "black_c": _b("black_concrete"), "gray_c": _b("gray_concrete"),
}
for _c in COLORS:
    BLOCKS[_c + "_glass"] = _b(_c + "_stained_glass", emit=1.1)
    BLOCKS[_c + "_powder"] = _b(_c + "_concrete_powder")

TILES = []
for _v in BLOCKS.values():
    for _t in _v[:3]:
        if _t not in TILES:
            TILES.append(_t)
def _palette():
    """全彩方塊用的色盤：挑不透明、顏色單純的整塊方塊，記錄平均色（只算一次，存檔）"""
    path = os.path.join(GEN, "palette.json")
    if os.path.exists(path): return json.load(open(path))
    skip = ("destroy", "debug", "_glass", "leaves", "ice", "water", "lava", "_stage", "command", "structure", "jigsaw", "portal", "shulker",
            "rail", "door", "torch", "powder_snow", "_ore", "front", "back", "bottom", "campfire", "flame", "fire", "redstone_lamp", "sculk", "observer",
            "glazed", "_shelf", "farmland", "cauldron", "inner", "lit", "active", "honey", "slime", "spawner", "vault", "bookshelf", "table", "_top", "chiseled", "trapdoor", "bulb", "grate", "shelf", "loom", "beehive", "bee_nest", "tnt", "cactus", "melon", "pumpkin",
            "dried_ghast", "hopper", "anvil", "brewing", "dragon_egg", "lightning_rod", "daylight", "particle")   # 後面這行不是完整方塊
    out = {}
    for f in sorted(os.listdir(TEX)):
        n = f[7:-4]
        if not f.startswith("block__") or any(k in n for k in skip): continue
        im = bpy.data.images.load(os.path.join(TEX, f)); w, h = im.size
        if (w, h) == (16, 16):
            p = np.empty(1024, np.float32); im.pixels.foreach_get(p); p = p.reshape(-1, 4)
            if p[:, 3].min() > .99 and p[:, :3].std(0).max() < .06:
                out[n] = [round(float(v), 4) for v in np.sqrt((p[:, :3]**2).mean(0))]
        bpy.data.images.remove(im)
    json.dump(out, open(path, "w")); return out

SHULKER = ["shulker_box"] + [c + "_shulker_box" for c in COLORS]
PALETTE = _palette()
for _t in SHULKER + list(PALETTE) + ["oak_planks"]:
    if _t not in TILES: TILES.append(_t)
TILES += ["buddy_face", "buddy_side", "buddy_top"]      # 原創角色，程式畫的
TILE = {n: i for i, n in enumerate(TILES)}
AC = 16                                                  # 圖集每列幾格
AR = math.ceil(len(TILES) / AC)

# ---------------------------------------------------------------- 影像
def new_image(name, arr, noncolor=False):
    """arr: (h,w,3|4) float 0..1，第 0 列在最下面。存進 generated 並載入。"""
    h, w = arr.shape[:2]
    if arr.shape[2] == 3:
        arr = np.concatenate([arr, np.ones((h, w, 1))], axis=2)
    old = bpy.data.images.get(name)
    if old: old.name = name + "_old"
    im = bpy.data.images.new(name, w, h, alpha=True)
    im.pixels.foreach_set(arr.astype(np.float32).ravel())
    path = os.path.join(song.GEN, name + ".png")
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)
    im = bpy.data.images.load(path)
    if old: old.user_remap(im); bpy.data.images.remove(old)      # 其他材質也在用同名的圖時，換成新的，不能變成空的
    im.name = name
    if noncolor:
        im.colorspace_settings.name = "Non-Color"
    im.pack()
    return im

def hexc(s):
    return np.array([int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)])

Y, O, K, W, P, G, DG = (hexc(c) for c in
    ("f6c945", "d98a2b", "2b2233", "ffffff", "f08aa0", "7bc950", "3f8f3a"))

def buddy_tiles():
    side = np.zeros((16, 16, 3)); side[:] = Y
    side[0, :] = side[-1, :] = O; side[:, 0] = side[:, -1] = O
    face = side.copy()
    for x in (3, 10):
        face[7:11, x:x + 3] = K
        face[9:11, x] = W
    face[5:7, 2:4] = P; face[5:7, 12:14] = P
    face[4, 6:10] = K; face[5, 5] = K; face[5, 10] = K
    top = side.copy(); top[6:10, 6:10] = G; top[7:9, 7:9] = DG
    return {"buddy_face": face, "buddy_side": side, "buddy_top": top}

def tinted_tiles():
    """遊戲裡草和樹葉是灰階貼圖再染色"""
    def rd(n):
        im = bpy.data.images.load(os.path.join(TEX, f"block__{n}.png")); px = np.empty(1024, np.float32); im.pixels.foreach_get(px); bpy.data.images.remove(im); return px.reshape(16, 16, 4)
    g = np.array([121, 192, 90]) / 255; lf = np.array([89, 174, 48]) / 255
    side, ov, leaf = rd("grass_block_side")[..., :3], rd("grass_block_side_overlay"), rd("oak_leaves")
    return {"g_top": rd("grass_block_top")[..., :3] * g, "g_side": np.where(ov[..., 3:] > .5, ov[..., :3] * g, side),
            "g_leaf": np.where(leaf[..., 3:] > .5, leaf[..., :3] * lf, lf * .22)}

def build_atlas():
    a = np.zeros((AR * 16, AC * 16, 4)); a[..., 3] = 1
    own = {**buddy_tiles(), **tinted_tiles()}
    for i, n in enumerate(TILES):
        if n in own:
            t = np.concatenate([own[n], np.ones((16, 16, 1))], 2)
        else:
            im = bpy.data.images.load(os.path.join(TEX, f"block__{n}.png"))
            w, h = im.size
            px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px)
            t = px.reshape(h, w, 4)[h - 16:h, :16]         # 動態貼圖取第一格
            bpy.data.images.remove(im)
        r, c = divmod(i, AC)
        a[r * 16:r * 16 + 16, c * 16:c * 16 + 16] = t
    a[..., 3] = 1
    return new_image("atlas", a)

# ---------------------------------------------------------------- 材質
class NT:
    """節點小幫手"""
    def __init__(self, tree):
        self.t = tree; self.n = tree.nodes; self.l = tree.links
    def add(self, kind, inputs=None, **props):
        nd = self.n.new(kind)
        for k, v in props.items():
            setattr(nd, k, v)
        for k, v in (inputs or {}).items():
            self.set(nd.inputs[k], v)
        return nd
    def set(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.l.new(v, sock)
        else:
            sock.default_value = v
    def math(self, op, a, b=0.0, c=0.0, clamp=False):
        kind = "FunctionNodeInputVector"
        nd = self.n.new("ShaderNodeMath"); nd.operation = op; nd.use_clamp = clamp
        for s, v in zip(nd.inputs, (a, b, c)):
            self.set(s, v)
        return nd.outputs[0]

def _mat(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; m.use_fake_user = True
    m.node_tree.nodes.clear()
    return m, NT(m.node_tree)

def _principled(nt, color, rough, emit_color=None, emit=0.0):
    b = nt.add("ShaderNodeBsdfPrincipled", {"Base Color": color, "Roughness": rough,
                                            "Specular IOR Level": 0.3})
    if emit_color is not None:
        nt.set(b.inputs["Emission Color"], emit_color)
        nt.set(b.inputs["Emission Strength"], emit)
    o = nt.add("ShaderNodeOutputMaterial"); nt.l.new(b.outputs[0], o.inputs[0])

def _tex(nt, image, vec):
    return nt.add("ShaderNodeTexImage", {"Vector": vec}, image=image, interpolation="Closest",
                  extension="EXTEND")

def build_materials():
    atlas = build_atlas()
    # 靜態方塊：UV 已直接指到圖集，頂點色帶 AO
    m, nt = _mat("MC_Static")
    t = _tex(nt, atlas, nt.add("ShaderNodeUVMap", uv_map="UVMap").outputs[0])
    ao = nt.add("ShaderNodeAttribute", attribute_name="ao")
    mul = nt.add("ShaderNodeVectorMath", {0: t.outputs[0], 1: ao.outputs["Color"]}, operation="MULTIPLY")
    e = nt.add("ShaderNodeAttribute", attribute_name="emit")
    r = nt.add("ShaderNodeAttribute", attribute_name="rough")
    _principled(nt, mul.outputs[0], r.outputs["Fac"], t.outputs[0], e.outputs["Fac"])
    # instance 方塊：每個 instance 帶 tile（圖集編號）與 glow（發光）
    m, nt = _mat("MC_Instance")
    uv = nt.add("ShaderNodeSeparateXYZ", {0: nt.add("ShaderNodeUVMap", uv_map="UVMap").outputs[0]})
    tile = nt.add("ShaderNodeAttribute", attribute_name="tile", attribute_type="INSTANCER").outputs["Fac"]
    glow = nt.add("ShaderNodeAttribute", attribute_name="glow", attribute_type="INSTANCER").outputs["Fac"]
    # 頂面可用另一張貼圖（草地、原木）：dtop = 頂面編號 - 側面編號
    up = nt.math("GREATER_THAN", nt.add("ShaderNodeSeparateXYZ", {0: nt.add("ShaderNodeNewGeometry").outputs["Normal"]}).outputs[2], .5)
    tile = nt.math("ADD", tile, nt.math("MULTIPLY", up, nt.add("ShaderNodeAttribute", attribute_name="dtop", attribute_type="INSTANCER").outputs["Fac"]))
    tile = nt.math("ROUND", tile)
    col = nt.math("MODULO", tile, AC)
    row = nt.math("FLOOR", nt.math("DIVIDE", nt.math("ADD", tile, 0.01), AC))
    u = nt.math("DIVIDE", nt.math("ADD", col, uv.outputs[0]), AC)
    v = nt.math("DIVIDE", nt.math("ADD", row, uv.outputs[1]), AR)
    t = _tex(nt, atlas, nt.add("ShaderNodeCombineXYZ", {0: u, 1: v}).outputs[0])
    _principled(nt, t.outputs[0], 0.85, t.outputs[0], glow)
    # 牌子上的字
    m, nt = _mat("MC_Text")
    _principled(nt, (1, .93, .7, 1), 0.8, (1, .9, .6, 1), 1.6)
    m, nt = _mat("MC_UIBoard"); nt.add("ShaderNodeOutputMaterial", {0: nt.add("ShaderNodeEmission", {0: (.012, .012, .014, 1), 1: 1.0}).outputs[0]})      # 畫面上的字的底板：不受場景燈光影響
    m, nt = _mat("MC_TextShadow")
    _principled(nt, (.05, .035, .03, 1), 0.9)

def image_material(name, image, emit=0.7, rows=1, step=1, f0=0):
    """一般 UV 貼圖；rows>1 時圖片由多格動畫直向堆疊，每 step 格換一張。"""
    m, nt = _mat(name)
    uv = nt.add("ShaderNodeUVMap", uv_map="UVMap").outputs[0]
    if rows > 1:
        s = nt.add("ShaderNodeSeparateXYZ", {0: uv})
        val = nt.add("ShaderNodeValue", label="anim_row")
        d = val.outputs[0].driver_add("default_value").driver
        d.expression = f"min({rows - 1}, max(0, floor((frame - {f0}) / {step})))"
        v = nt.math("DIVIDE", nt.math("ADD", val.outputs[0], s.outputs[1]), rows)
        uv = nt.add("ShaderNodeCombineXYZ", {0: s.outputs[0], 1: v}).outputs[0]
    t = _tex(nt, image, uv)
    _principled(nt, t.outputs[0], 0.8, t.outputs[0], emit)
    return m

# ---------------------------------------------------------------- 方塊網格
DIRS = [((1, 0, 0), (0, 1, 0), (0, 0, 1)), ((-1, 0, 0), (0, -1, 0), (0, 0, 1)),
        ((0, 1, 0), (-1, 0, 0), (0, 0, 1)), ((0, -1, 0), (1, 0, 0), (0, 0, 1)),
        ((0, 0, 1), (1, 0, 0), (0, 1, 0)), ((0, 0, -1), (1, 0, 0), (0, -1, 0))]
AO = (0.38, 0.6, 0.8, 1.0)

def rng(a, b):
    return range(a, b + 1)

class Vox:
    """只產生「面向室內空氣」的面，所以外牆不會有多餘的面，也不會和鄰站重疊閃爍。"""
    def __init__(self, seed=0):
        self.s = {}; self.air = set(); self.r = random.Random(seed)
    def _pick(self, block, p):
        return block(*p) if callable(block) else block
    def fill(self, xs, ys, zs, block):
        for x in xs:
            for y in ys:
                for z in zs:
                    b = self._pick(block, (x, y, z))
                    if b:
                        self.s[x, y, z] = b
    def carve(self, xs, ys, zs):
        for x in xs:
            for y in ys:
                for z in zs:
                    self.s.pop((x, y, z), None); self.air.add((x, y, z))
    def door(self, xs, y, zs, floor):
        """在牆上開門洞並補上門檻地板"""
        self.carve(xs, [y], zs); self.fill(xs, [y], [min(zs) - 1], floor)
    def room(self, x0, x1, y0, y1, z0, z1, wall, floor, ceil=None, ends=(True, True), sides=(True, True)):
        """參數是室內範圍；ends=(前牆,後牆) sides=(左牆,右牆)"""
        X, Yy, Z = rng(x0 - 1, x1 + 1), rng(y0 - (1 if ends[0] else 0), y1 + (1 if ends[1] else 0)), rng(z0, z1)
        if sides[0]: self.fill([x0 - 1], Yy, Z, wall)
        if sides[1]: self.fill([x1 + 1], Yy, Z, wall)
        if ends[0]: self.fill(X, [y0 - 1], Z, wall)
        if ends[1]: self.fill(X, [y1 + 1], Z, wall)
        self.fill(rng(x0, x1), rng(y0, y1), [z0 - 1], floor)
        if ceil: self.fill(rng(x0, x1), rng(y0, y1), [z1 + 1], ceil)
        for x in rng(x0, x1):
            for y in rng(y0, y1):
                for z in Z:
                    self.air.add((x, y, z))
    def build(self, name, coll, parent, scale=1.0, loc=(0, 0, 0), all_faces=False):
        V, UV, AOc, EM, RO = [], [], [], [], []
        s, air = self.s, self.air
        for (x, y, z), b in s.items():
            top, side, bot, em, ro = BLOCKS[b]
            for n, a, c in DIRS:
                q = (x + n[0], y + n[1], z + n[2])
                if q in s or not (all_faces or q in air):
                    continue
                ti = TILE[top if n[2] > 0 else bot if n[2] < 0 else side]
                r, cc = divmod(ti, AC)
                ctr = (x + n[0] * .5, y + .5 + n[1] * .5, z + .5 + n[2] * .5)
                for sa, sc in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    V.append([ctr[i] + a[i] * sa * .5 + c[i] * sc * .5 for i in range(3)])
                    UV.append(((cc + (.999 if sa > 0 else .001)) / AC, (r + (.999 if sc > 0 else .001)) / AR))
                    e1 = tuple(q[i] + a[i] * sa for i in range(3)) in s
                    e2 = tuple(q[i] + c[i] * sc for i in range(3)) in s
                    e3 = tuple(q[i] + a[i] * sa + c[i] * sc for i in range(3)) in s
                    k = AO[0 if e1 and e2 else 3 - e1 - e2 - e3]
                    if em: k = 1.0
                    AOc.append((k, k, k, 1))
                EM.append(em); RO.append(ro)
        nf = len(EM)
        me = bpy.data.meshes.new(name)
        me.from_pydata((np.array(V) * scale).tolist(), [], np.arange(nf * 4).reshape(-1, 4).tolist())
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(UV, np.float32).ravel())
        me.attributes.new("ao", "FLOAT_COLOR", "CORNER").data.foreach_set("color", np.array(AOc, np.float32).ravel())
        me.attributes.new("emit", "FLOAT", "FACE").data.foreach_set("value", np.array(EM, np.float32))
        me.attributes.new("rough", "FLOAT", "FACE").data.foreach_set("value", np.array(RO, np.float32))
        me.materials.append(bpy.data.materials["MC_Static"])
        return add_obj(name, me, coll, parent, loc)

def add_obj(name, data, coll, parent, loc=(0, 0, 0), rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, data)
    coll.objects.link(o)
    o.parent = parent; o.location = loc; o.rotation_euler = rot
    return o

def cube_mesh(name="MC_Cube", tiles=None):
    """單位方塊，原點在底面中心。tiles=None 給 instance 用（UV 0..1）；
    給 (正面-Y, 側面, 頂面) 則直接烘圖集 UV。"""
    me = bpy.data.meshes.get(name)
    if me: return me
    V, UV = [], []
    for n, a, c in DIRS:
        ctr = (n[0] * .5, n[1] * .5, .5 + n[2] * .5)
        if tiles:
            t = TILE[tiles[2] if n[2] else tiles[0] if n[1] < 0 else tiles[1]]
            r, cc = divmod(t, AC)
        for sa, sc in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            V.append([ctr[i] + a[i] * sa * .5 + c[i] * sc * .5 for i in range(3)])
            u, v = (.999 if sa > 0 else .001), (.999 if sc > 0 else .001)
            UV.append(((cc + u) / AC, (r + v) / AR) if tiles else (u, v))
    me = bpy.data.meshes.new(name)
    me.from_pydata(V, [], np.arange(24).reshape(-1, 4).tolist())
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(UV, np.float32).ravel())
    if tiles:
        me.attributes.new("ao", "FLOAT_COLOR", "CORNER").data.foreach_set("color", np.ones(96, np.float32))
        me.attributes.new("emit", "FLOAT", "FACE").data.foreach_set("value", np.full(6, .15, np.float32))
        me.attributes.new("rough", "FLOAT", "FACE").data.foreach_set("value", np.full(6, .9, np.float32))
    me.materials.append(bpy.data.materials["MC_Static" if tiles else "MC_Instance"])
    return me

def boxes_mesh(name, boxes, mat):
    """boxes: [(x0,y0,z0,x1,y1,z1)] 合成一個 mesh"""
    V, F = [], []
    for x0, y0, z0, x1, y1, z1 in boxes:
        b = len(V)
        V += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        F += [[b + i for i in f] for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    me.materials.append(bpy.data.materials[mat])
    return me

# ---------------------------------------------------------------- 牌子（遊戲內建 Unifont 像素字）
_glyphs = {}
def glyph(ch):
    if not _glyphs:
        with open(FONT, encoding="ascii") as f:
            for line in f:
                k, v = line.strip().split(":")
                _glyphs[int(k, 16)] = v
    h = _glyphs[ord(ch)]; w = len(h) // 4
    n = int(h, 16); tot = w * 16
    return [[(n >> (tot - 1 - (r * w + c))) & 1 for c in range(w)] for r in range(16)]

def sign(coll, parent, number, text, y, z=5.0):
    """掛在門洞上方的牌子，y = 門牆的前表面，z = 牌子底部。每個像素是一顆小方塊。"""
    v = Vox()
    v.fill(rng(-6, 6), [0], rng(0, 4), "dark_oak_planks")
    v.fill(rng(-6, 6), [0], [0, 4], "spruce_log")
    v.fill([-6, 6], [0], rng(0, 4), "spruce_log")
    v.build(f"sign_board_{number:02d}", coll, parent, scale=.5, loc=(0, y - .5, z), all_faces=True)
    def line(rows, px, tag):                               # rows: [(字, 中心高度)]
        fr, bk = [], []
        for s, zc in rows:
            g = [glyph(c) for c in s]; cx = -sum(len(a[0]) for a in g) * px / 2
            for a in g:
                for r in range(16):
                    for c in range(len(a[0])):
                        if a[r][c]:
                            x, zz = cx + c * px, zc + (7 - r) * px
                            fr.append((x, y - .58, zz, x + px, y - .5, zz + px))
                            bk.append((x + px * .8, y - .52, zz - px * .8, x + px * 1.8, y - .5, zz + px * .2))
                cx += len(a[0]) * px
        add_obj(f"sign_text_{number:02d}_{tag}", boxes_mesh(f"sign_text_{number:02d}_{tag}", fr, "MC_Text"), coll, parent)
        add_obj(f"sign_shadow_{number:02d}_{tag}", boxes_mesh(f"sign_shadow_{number:02d}_{tag}", bk, "MC_TextShadow"), coll, parent)
    T = text.split("\n"); w = max(sum(len(glyph(c)[0]) for c in t) for t in T); two = len(T) > 1      # 標題太長就用 \n 分兩行
    line([(t, z + ((1.38, .74)[k] if two else 1.12)) for k, t in enumerate(T)], min(.042 if two else .058, 5.45 / w), "name")
    line([(f"No.{number:02d}", z + (1.88 if two else 1.80))], .021 if two else .025, "no")

def text(coll, parent, name, string, px, loc, mat="MC_Text"):
    """像素字，loc = 文字中央底部，面向 -Y"""
    g = [glyph(c) for c in string]; w = sum(len(a[0]) for a in g); b = []; cx = -w * px / 2
    for a in g:
        b += [(cx + c * px, 0, (15 - r) * px, cx + (c + 1) * px, px, (16 - r) * px) for r in range(16) for c in range(len(a[0])) if a[r][c]]
        cx += len(a[0]) * px
    return add_obj(name, boxes_mesh(name, b, mat), coll, parent, loc)

def geo_nodes(obj, name):
    """新的 Geometry Nodes 修改器；回傳 (NT, 輸入幾何, 輸出 socket)"""
    g = bpy.data.node_groups.new(name, "GeometryNodeTree"); g.is_modifier = True
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    nt = NT(g); gi = nt.add("NodeGroupInput"); go = nt.add("NodeGroupOutput")
    obj.modifiers.new(name, "NODES").node_group = g
    return nt, gi.outputs[0], go.inputs[0]

def points(name, pos, coll, parent, loc=(0, 0, 0), **attrs):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, p)) for p in pos], [], [])
    for k, v in attrs.items():
        v = np.asarray(v, np.float32); vec = v.ndim == 2
        me.attributes.new(k, "FLOAT_VECTOR" if vec else "FLOAT", "POINT").data.foreach_set("vector" if vec else "value", v.ravel())
    return add_obj(name, me, coll, parent, loc)

def source(ctx, mesh):
    """instance 的來源物件（本身不算圖）"""
    o = add_obj("src_" + mesh.name + "_" + ctx["coll"].name, mesh, ctx["coll"], ctx["root"])
    o.hide_render = o.hide_viewport = True; o["own_vis"] = 1
    return o

def show(obj, a, b):
    """只在 a <= 影格 < b 顯示（算圖與視窗）"""
    obj["own_vis"] = 1
    for p in ("hide_render", "hide_viewport"):
        bake(obj, p, 0, [min(a, 0) - 1, a - .5, b - .5], [1, 0, 1], "CONSTANT")      # 在兩格中間切換，才不會被動態模糊混成半透明

# ---------------------------------------------------------------- 燈
def light(coll, parent, name, kind, loc, energy, color=(1, 1, 1), size=.5, size_y=None, rot=(0, 0, 0), shadow=True):
    L = bpy.data.lights.new(name, kind); L.energy = energy; L.color = color; L.use_shadow = shadow
    if kind == "AREA":
        L.size = size
        if size_y: L.shape = "RECTANGLE"; L.size_y = size_y
    elif kind in ("POINT", "SPOT"):
        L.shadow_soft_size = size
        L.use_custom_distance = True; L.cutoff_distance = 30
    return add_obj(name, L, coll, parent, loc, rot)

# ---------------------------------------------------------------- 曲線
def cubic(ts, ps):
    """自然三次樣條，回傳取樣函式（位置用，速度與加速度連續）"""
    t = np.array(ts, float); p = np.array(ps, float); n = len(t); h = np.diff(t)
    A = np.zeros((n, n)); B = np.zeros_like(p); A[0, 0] = A[-1, -1] = 1
    for i in range(1, n - 1):
        A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        B[i] = 6 * ((p[i + 1] - p[i]) / h[i] - (p[i] - p[i - 1]) / h[i - 1])
    M = np.linalg.solve(A, B)
    def f(x):
        x = np.asarray(x, float); i = np.clip(np.searchsorted(t, x) - 1, 0, n - 2)
        a = (t[i + 1] - x)[:, None]; b = (x - t[i])[:, None]; H = h[i][:, None]
        return M[i] * a**3 / (6 * H) + M[i + 1] * b**3 / (6 * H) + (p[i] / H - M[i] * H / 6) * a + (p[i + 1] / H - M[i + 1] * H / 6) * b
    return f

def smooth(a, sigma):
    r = int(sigma * 3); k = np.exp(-np.arange(-r, r + 1)**2 / (2 * sigma**2)); k /= k.sum()
    # 兩端用線性外插，避免開頭結尾變慢
    pre = a[0] + (a[1] - a[0]) * np.arange(-r, 0); post = a[-1] + (a[-1] - a[-2]) * np.arange(1, r + 1)
    return np.convolve(np.concatenate([pre, a, post]), k, "valid")

def steady(x, tau, w):
    """讓「加速度的變化」盡量小、又貼著原路徑的曲線（w 越大越不能偏）。tau = 平滑多寬（影格）"""
    n = len(x); k = [-1., 3., -3., 1.]; B = np.zeros((4, n)); B[0] = w          # B[d,i] = 矩陣 (i, i+d)
    for d in range(4):
        for a in range(4 - d): B[d, a:a + n - 3] += tau**6 * k[a] * k[a + d]
    L = np.zeros((n, 4)); y = w[:, None] * x                                     # 帶狀 Cholesky
    for i in range(n):
        for d in range(min(3, i), -1, -1):
            j = i - d; s = B[d, j] - sum(L[i, i - q] * L[j, j - q] for q in range(max(0, i - 3), j))
            L[i, d] = s / L[j, 0] if d else s**.5
        y[i] = (y[i] - sum(L[i, d] * y[i - d] for d in range(1, min(3, i) + 1))) / L[i, 0]
    for i in range(n - 1, -1, -1): y[i] = (y[i] - sum(L[i + d, d] * y[i + d] for d in range(1, min(3, n - 1 - i) + 1))) / L[i, 0]
    return y

def bake(obj, path, index, frames, values, interp="LINEAR"):
    """逐格關鍵影格（快速寫入）"""
    if index < 0:
        obj.driver_remove(path)
    ad = obj.animation_data_create()
    if not ad.action:
        ad.action = bpy.data.actions.new(obj.name + "_act")
    fc = ad.action.fcurve_ensure_for_datablock(obj, path, index=max(index, 0))
    fc.keyframe_points.clear(); fc.keyframe_points.add(len(frames))
    co = np.empty(len(frames) * 2, np.float32); co[0::2] = frames; co[1::2] = values
    fc.keyframe_points.foreach_set("co", co)
    for k in fc.keyframe_points: k.interpolation = interp
    fc.update()

# ---------------------------------------------------------------- 貼圖平均色
def tile_mean(name):
    r, c = divmod(TILE[name], AC); im = bpy.data.images["atlas"]; w = im.size[0]
    if not hasattr(tile_mean, "a") or tile_mean.n != len(TILES):
        p = np.empty(w * im.size[1] * 4, np.float32); im.pixels.foreach_get(p); tile_mean.a = p.reshape(im.size[1], w, 4); tile_mean.n = len(TILES)
    return np.sqrt((tile_mean.a[r * 16:r * 16 + 16, c * 16:c * 16 + 16, :3]**2).mean((0, 1)))
