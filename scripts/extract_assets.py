"""Copy the needed textures out of YOUR installed Minecraft Java Edition into assets/textures (never redistribute them).
python scripts/extract_assets.py [output folder]"""
import os, re, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(config.ROOT, "assets", "textures"); P = "assets/minecraft/textures/"
NEED = ["entity/bed/red", "entity/boat/spruce", "entity/signs/oak"] + ["item/" + i for i in ("coal", "diamond", "diamond_pickaxe", "emerald", "filled_map", "filled_map_markings", "golden_pickaxe", "iron_pickaxe", "lapis_lazuli", "netherite_pickaxe", "oak_sign", "raw_gold", "raw_iron", "redstone")] + ["particle/note"] + [f"particle/explosion_{i}" for i in range(16)]
j = config.jar(); z = zipfile.ZipFile(j); N = set(z.namelist()); os.makedirs(OUT, exist_ok=True)
L = [n for n in N if re.fullmatch(P + r"block/[^/]+\.png", n)] + [P + n + ".png" for n in NEED]; miss = [n for n in L if n not in N]
for n in L:
    if n in N: open(os.path.join(OUT, n[len(P):].replace("/", "__")), "wb").write(z.read(n))
print(f"{len(L) - len(miss)} textures from {os.path.basename(j)}" + (f"; MISSING (tested with 26.1.2): {miss}" if miss else ""))
