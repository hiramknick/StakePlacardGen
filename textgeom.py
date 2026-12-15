"""Shape text with HarfBuzz and turn the glyph outlines into shapely geometry (units: mm)."""
import numpy as np, uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely import affinity

class _Pen(BasePen):
    def __init__(self, gs):
        super().__init__(gs); self.rings = []; self.cur = []
    def _moveTo(self, p): self.cur = [p]
    def _lineTo(self, p): self.cur.append(p)
    def _curveToOne(self, a, b, c):
        p0 = np.array(self.cur[-1]); a, b, c = map(np.array, (a, b, c))
        for t in np.linspace(0, 1, 13)[1:]:
            self.cur.append(tuple((1-t)**3*p0 + 3*(1-t)**2*t*a + 3*(1-t)*t**2*b + t**3*c))
    def _qCurveToOne(self, a, b):
        p0 = np.array(self.cur[-1]); a, b = np.array(a), np.array(b)
        for t in np.linspace(0, 1, 9)[1:]:
            self.cur.append(tuple((1-t)**2*p0 + 2*(1-t)*t*a + t**2*b))
    def _closePath(self):
        if len(self.cur) > 2: self.rings.append(self.cur)
        self.cur = []
    _endPath = _closePath

_cache = {}
def text_geom(font_path, text, size_mm, tracking=0.0, features=None, glyphs=False):
    """Return (geometry, advance_width_mm). size_mm = em size. Baseline at y=0."""
    if font_path not in _cache:
        blob = hb.Blob.from_file_path(font_path)
        _cache[font_path] = (hb.Font(hb.Face(blob)), TTFont(font_path))
    hbf, tt = _cache[font_path]
    upem = tt["head"].unitsPerEm; gs = tt.getGlyphSet(); order = tt.getGlyphOrder()
    buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties()
    hb.shape(hbf, buf, features or {"kern": True, "liga": True})
    k = size_mm / upem; x = 0.0; out = []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        pen = _Pen(gs); gs[order[info.codepoint]].draw(pen)
        # nonzero fill: contours wound like the biggest one are outer, the rest are holes
        g = None
        if pen.rings:
            polys = [Polygon(r) for r in pen.rings]
            sa = [p.exterior.is_ccw for p in polys]
            ref = sa[max(range(len(polys)), key=lambda i: polys[i].area)]
            outer = unary_union([p.buffer(0) for p, c in zip(polys, sa) if c == ref])
            inner = unary_union([p.buffer(0) for p, c in zip(polys, sa) if c != ref])
            g = outer.difference(inner) if not inner.is_empty else outer
        if g is not None and not g.is_empty:
            out.append((info.cluster, affinity.translate(affinity.scale(g, k, k, origin=(0, 0)), x + pos.x_offset * k, pos.y_offset * k)))
        x += pos.x_advance * k + tracking
    if glyphs:
        return out, x - tracking          # [(index into text, geometry), ...]
    return unary_union([g for _, g in out]), x - tracking

def fit_width(g, width):
    b = g.bounds; s = width / (b[2] - b[0])
    return affinity.scale(g, s, s, origin=(b[0], b[1]))
