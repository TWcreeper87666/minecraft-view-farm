"""MV 的節拍格線（從音軌量出來：113.64 拍/分，第一個小節的第 1 拍在 1.46 秒（用副歌旋律比對音軌確認），整首不漂移）。
第 1 站長度 = FIRST + 整數小節，其他站 = 整數小節，所以每一站都從小節第 1 拍開始。"""
FPS = 30
P = 60 / 113.64; FIRST = .4 + 2 * P

BARS, BAR_S06, BAR_S11 = 66, 19, 55        # 全片小節數、第 5 站（音符盒）和第 11 站（影格疊塊）前面有幾小節；build.py 會核對

def b(n, first=False):
    """站內第 n 拍的秒數，對齊到影格；first=True 給全片第一站（開頭多 1.46 秒）"""
    return round((n * P + (FIRST if first else 0)) * FPS) / FPS

def station_start(bars):
    """前面已經過 bars 個小節時，下一站的開始秒數（直接從整首算，不累積誤差）"""
    return b(bars * 4, True) if bars else 0.0
