import struct,gzip,zipfile
def parse(b):
    if b[:2]==b"\x1f\x8b": b=gzip.decompress(b)
    p=[0]
    def u(f):
        v=struct.unpack_from(">"+f,b,p[0])[0]; p[0]+=struct.calcsize(f); return v
    def s():
        n=u("H"); v=b[p[0]:p[0]+n].decode("utf8","replace"); p[0]+=n; return v
    def val(t):
        if t<7: return u("xbhiqfd"[t])
        if t==7: n=u("i"); v=b[p[0]:p[0]+n]; p[0]+=n; return v
        if t==8: return s()
        if t==9: q=u("b"); n=u("i"); return [val(q) for _ in range(n)]
        if t==10:
            d={}
            while (q:=u("b")): k=s(); d[k]=val(q)
            return d
        n=u("i"); f="i" if t==11 else "q"; v=struct.unpack_from(f">{n}{f}",b,p[0]); p[0]+=n*struct.calcsize(f); return v
    u("b"); s(); return val(10)
