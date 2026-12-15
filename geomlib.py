import numpy as np
from svgelements import SVG, Path, Circle
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely.validation import make_valid

class Doc:
    def __init__(self, f, mm_per_unit, H):
        self.s=[e for e in SVG.parse(f).elements() if isinstance(e,(Path,Circle))]
        self.k=mm_per_unit; self.H=H
    def ring(self, sub):
        pts=[]
        for seg in sub:
            if seg.start is None or seg.end is None: continue
            n = 1 if type(seg).__name__ in ("Line","Close","Move") else 16
            ts = np.linspace(0,1,n+1)
            for t in (ts[1:] if pts else ts):
                p=seg.point(t); pts.append((p.x*self.k,(self.H-p.y)*self.k))
        return pts
    def geom(self, idx, outer_only=False):
        e=self.s[idx]; p=Path(e) if isinstance(e,Circle) else e
        subs=list(p.as_subpaths())
        if outer_only: subs=subs[-1:]
        out=None
        for sub in subs:
            pts=self.ring(Path(sub))
            if len(pts)<3: continue
            g=make_valid(Polygon(pts)).buffer(0)
            out=g if out is None else out.symmetric_difference(g)
        return out
    def union(self, idxs): return unary_union([self.geom(i) for i in idxs])

def holes(g):
    gs = g.geoms if hasattr(g,'geoms') else [g]
    return sum(len(p.interiors) for p in gs if p.geom_type=='Polygon')

def thicken(g, wmin=0.6, iters=3):
    for _ in range(iters):
        thin = g.difference(g.buffer(-wmin/2, join_style=2).buffer(wmin/2, join_style=2)).buffer(0)
        if thin.area < 1e-4: break
        g = g.union(thin.buffer(wmin/4, join_style=1)).buffer(0)
    return g

def thin_loss(g, w):
    return g.difference(g.buffer(-w/2).buffer(w/2)).area/g.area*100
