"""把遊戲的方塊狀態（樓梯、牆、柵欄、玻璃片…）照 jar 裡的 blockstates／models 做成網格。
座標：遊戲 (x 東, y 上, z 南) → Blender (z, x, y)，是純旋轉，不會左右相反。原點在方塊底面中心。"""
import io, json, math, os, zipfile
import bpy, numpy as np
import config, lib
JAR = config.jar()
RENAME = {"chain": "iron_chain"}; GLOW = {"lantern": 2.2, "soul_lantern": 1.8, "campfire_fire": 2.0, "campfire_log_lit": .8, "glowstone": 3}
_z = None; _c = {}
def _json(kind, name):
    global _z
    if _z is None: _z = zipfile.ZipFile(JAR)
    name = name.split(":")[-1]; k = (kind, name)
    if k not in _c: _c[k] = json.loads(_z.read(f"assets/minecraft/{kind}/{name}.json"))
    return _c[k]
def model(name):
    tex, el = {}, None
    while name and not name.split(":")[-1].startswith("builtin"):
        m = _json("models", name); tex = {**m.get("textures", {}), **tex}; el = el or m.get("elements"); name = m.get("parent")
    def res(t):
        while True:
            if isinstance(t, dict): t = t.get("sprite") or t.get("texture")
            if t is None or not t.startswith("#"): return t
            t = tex.get(t[1:])
    return el or [], res
def _match(w, p):
    if "OR" in w: return any(_match(q, p) for q in w["OR"])
    if "AND" in w: return all(_match(q, p) for q in w["AND"])
    return all(str(p.get(k, "false")) in str(v).lower().split("|") for k, v in w.items())
def applies(name, props):
    s = _json("blockstates", name); first = lambda v: v[0] if isinstance(v, list) else v
    if "multipart" in s: return [first(q["apply"]) for q in s["multipart"] if "when" not in q or _match(q["when"], props)]
    for k, v in s["variants"].items():
        if all(q.split("=")[1] == props.get(q.split("=")[0]) for q in k.split(",") if q): return [first(v)]
    return []
R = lambda a, ax: np.array(lib.Matrix.Rotation(math.radians(a), 3, ax))
def corners(face, a, b):
    """(su,sv) 四角的位置與預設 UV"""
    x0, y0, z0 = a; x1, y1, z1 = b; f = {"north": lambda u, v: ((x0 if u else x1), (y0 if v else y1), z0), "south": lambda u, v: ((x1 if u else x0), (y0 if v else y1), z1),
        "west": lambda u, v: (x0, (y0 if v else y1), (z1 if u else z0)), "east": lambda u, v: (x1, (y0 if v else y1), (z0 if u else z1)),
        "up": lambda u, v: ((x1 if u else x0), y1, (z1 if v else z0)), "down": lambda u, v: ((x1 if u else x0), y0, (z0 if v else z1))}[face]
    d = {"north": (16 - x1, 16 - y1, 16 - x0, 16 - y0), "south": (x0, 16 - y1, x1, 16 - y0), "west": (z0, 16 - y1, z1, 16 - y0), "east": (16 - z1, 16 - y1, 16 - z0, 16 - y0), "up": (x0, z0, x1, z1), "down": (x0, 16 - z1, x1, 16 - z0)}[face]
    return [f(*c) for c in ((0, 0), (1, 0), (1, 1), (0, 1))], d
def state_faces(name, props):
    """[(4 個角 (Blender 座標), 4 個 uv 0..1, 貼圖名)]"""
    out = []
    for ap in applies(RENAME.get(name, name), props):
        el, res = model(ap["model"]); M = R(-ap.get("y", 0), "Y") @ R(-ap.get("x", 0), "X")
        for e in el:
            for face, q in e["faces"].items():
                P, d = corners(face, e["from"], e["to"]); P = np.array(P, float); u = q.get("uv", d); t = res(q["texture"])
                if t is None: continue
                r = e.get("rotation")
                if r and "axis" in r:
                    o = np.array(r["origin"], float); Q = (P - o) @ R(r["angle"], r["axis"].upper()).T
                    if r.get("rescale"): s = 1 / math.cos(math.radians(r["angle"])); Q *= [1 if ax == r["axis"] else s for ax in "xyz"]
                    P = Q + o
                P = (P - 8) @ M.T + 8; k = q.get("rotation", 0) // 90; uv = [(u[0], u[1]), (u[2], u[1]), (u[2], u[3]), (u[0], u[3])]; uv = [uv[(i - k) % 4] for i in range(4)]
                if ap.get("uvlock"):
                    n = np.cross(P[1] - P[0], P[3] - P[0]); i = np.abs(n).argmax(); g = {0: ("west", "east"), 1: ("up", "down"), 2: ("south", "north")}[i]
                    uv = [{"north": (16 - p[0], 16 - p[1]), "south": (p[0], 16 - p[1]), "west": (p[2], 16 - p[1]), "east": (16 - p[2], 16 - p[1]), "up": (p[0], p[2]), "down": (p[0], 16 - p[2])}[g[1] if i == 0 and P[0][0] > 8 else g[0] if i == 0 else ("up" if P[0][1] > 8 else "down") if i == 1 else ("south" if P[0][2] > 8 else "north")] for p in P]
                out.append((np.stack([P[:, 2] / 16 - .5, P[:, 0] / 16 - .5, P[:, 1] / 16], 1), [(a / 16, b / 16) for a, b in uv], t.split(":")[-1], q.get("tintindex") is not None))
    return out
def build(states, tag, tint=None, glow={}):
    """states=[(名稱, 屬性)] → [mesh 或 None]，共用一張小圖集；另回傳 (圖集影像, {貼圖: 編號}, 欄, 列)"""
    F = [state_faces(n, p) if n not in ("jigsaw",) else [] for n, p in states]; names = sorted({f[2] for q in F for f in q}); I = {n: i for i, n in enumerate(names)}; C = 16; Rw = math.ceil(len(names) / C); A = np.zeros((Rw * 16, C * 16, 4), np.float32)
    for n, i in I.items():
        p = os.path.join(lib.GEN, "_tmp.png"); open(p, "wb").write(_z.read(f"assets/minecraft/textures/{n}.png")); im = bpy.data.images.load(p); w, h = im.size; px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(h, w, 4)[h - 16:, :16]; bpy.data.images.remove(im); os.remove(p)
        if tint is not None and any(f[2] == n and f[3] for q in F for f in q): px[..., :3] *= tint
        r, c = divmod(i, C); A[r * 16:r * 16 + 16, c * 16:c * 16 + 16] = px
    im = lib.new_image("atlas_" + tag, A); m, nt = lib._mat("MC_Model_" + tag); t = lib._tex(nt, im, nt.add("ShaderNodeUVMap", uv_map="UVMap").outputs[0]); e = nt.add("ShaderNodeAttribute", attribute_name="emit").outputs["Fac"]
    b = nt.add("ShaderNodeBsdfPrincipled", {"Base Color": t.outputs[0], "Roughness": .9, "Specular IOR Level": .3, "Emission Color": t.outputs[0], "Emission Strength": e})
    nt.add("ShaderNodeOutputMaterial", {0: nt.add("ShaderNodeMixShader", {0: nt.math("GREATER_THAN", t.outputs[1], .1), 1: nt.add("ShaderNodeBsdfTransparent").outputs[0], 2: b.outputs[0]}).outputs[0]}); out = []
    for i, q in enumerate(F):
        me = bpy.data.meshes.new(f"{tag}_{i:04d}"); V = [tuple(p) for f in q for p in f[0]]; me.from_pydata(V, [], [tuple(range(k * 4, k * 4 + 4)) for k in range(len(q))]); uv = []
        for f in q: r, c = divmod(I[f[2]], C); uv += [((c + min(max(u, .003), .997)) / C, (r + 1 - min(max(v, .003), .997)) / Rw) for u, v in f[1]]
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(uv, np.float32).ravel()) if uv else me.uv_layers.new(name="UVMap")
        if q: me.attributes.new("emit", "FLOAT", "FACE").data.foreach_set("value", np.array([{**GLOW, **glow}.get(f[2].split("/")[-1], .03) for f in q], np.float32))
        me.materials.append(m); out.append(me)
    return out, F, im, I, C, Rw
