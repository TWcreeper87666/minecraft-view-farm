"""預先算好一種格數的被子（改了 cloth.py 才要重算）：python scripts/sim_quilts.py 格數 [wide]。wide = 粗手臂 skin 用的那套。五種可同時跑。"""
import os, sys, site; sys.path.append(site.getusersitepackages()); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["OPENBLAS_NUM_THREADS"] = "1"
import cloth
W = "wide" in sys.argv
if W: cloth.wide_arms()
n = int(sys.argv[1]); a = cloth.simulate(n); d = cloth.depth(a, n); c = a.mean(1); print("QUILT", n, a.shape, "penetration %.4f at frame %d, %d frames" % d, "center", c[60].round(2), c[-1].round(2), "maxz", a[25:, :, 2].max().round(2), "end motion", abs(a[-1] - a[-6]).max().round(4))
cloth.write_pc2(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "generated", f"quilt_{n}{'_wide' if W else ''}.pc2"), a)
