import sys
import os
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textgeom import text_geom, fit_width
from geomlib import holes, thin_loss
from shapely import affinity
from shapely.ops import unary_union

F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts") + "/"
W, SIDE = 50.0, 2.0
MAXW = W - 2 * SIDE

def make_line(font, text, width=None, size=None, tracking=None):
    if tracking is None: tracking = 1.2 if font == CIN else 0.0
    g, _ = text_geom(F + font, text, size or 10, tracking)
    if width: g = fit_width(g, width)
    return g

def stack(lines, gaps):
    """lines: list of geoms; stack top->bottom, centred on W/2. Returns list positioned, y top = 0."""
    out, y = [], 0.0
    for i, g in enumerate(lines):
        b = g.bounds
        g = affinity.translate(g, W / 2 - (b[0] + b[2]) / 2, y - b[3])
        out.append(g); y = g.bounds[1] - (gaps[i] if i < len(gaps) else 0)
    return out

def harden(g, wmin=0.5):
    """smallest uniform offset so strokes are >= wmin, keeping counters."""
    h0 = holes(g)
    for off in [0, 0.03, 0.06, 0.09, 0.12, 0.15, 0.2, 0.25, 0.3]:
        t = g.buffer(off, join_style=1) if off else g
        if thin_loss(t, wmin) < 0.5:
            return t, off, h0, holes(t)
    return t, off, h0, holes(t)

CIN = "Montserrat-Bold.ttf"
LAYOUTS = {
    "A_pirata": dict(lines=[("PirataOne-Regular.ttf", "Rejoice", MAXW), ("PirataOne-Regular.ttf", "in Christ", MAXW),
                            (CIN, "PHILIPPIANS 4:4", MAXW)], gaps=[1.8, 2.4]),
    "B_fraktur": dict(lines=[("UnifrakturCook-Bold.ttf", "Rejoice", MAXW), ("UnifrakturCook-Bold.ttf", "in Christ", MAXW),
                             (CIN, "PHILIPPIANS 4:4", MAXW)], gaps=[1.8, 2.4]),
    "C_grenze": dict(lines=[("GrenzeGotisch-Black.ttf", "Rejoice", MAXW), ("GrenzeGotisch-Black.ttf", "in Christ", MAXW),
                            (CIN, "PHILIPPIANS 4:4", MAXW)], gaps=[1.8, 2.4]),
}

def build(name):
    L = LAYOUTS[name]
    geoms = [make_line(f, t, width=w) for f, t, w in L["lines"]]
    geoms = stack(geoms, L["gaps"])
    res = []
    for (f, t, w), g in zip(L["lines"], geoms):
        hg, off, h0, h1 = (g.buffer(0.05, join_style=1), 0.05, holes(g), holes(g.buffer(0.05))) if f == CIN else harden(g)
        b = hg.bounds
        res.append(dict(text=t, font=f, geom=hg, off=off, holes=(h0, h1), w=b[2]-b[0], h=b[3]-b[1],
                        thin=thin_loss(hg, 0.5)))
    return res

if __name__ == "__main__":
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from shapely.geometry import box
    fig, axes = plt.subplots(1, len(LAYOUTS), figsize=(4.2 * len(LAYOUTS), 3.6))
    for ax, name in zip(axes, LAYOUTS):
        res = build(name)
        allg = unary_union([r["geom"] for r in res]); b = allg.bounds
        for r in res:
            print(f"{name}: {r['text']:16s} {r['w']:4.1f}x{r['h']:4.1f}mm offset+{r['off']} holes {r['holes']} thin<0.5 {r['thin']:.2f}%")
        print(f"{name}: block height {b[3]-b[1]:.1f} mm")
        ax.add_patch(plt.Rectangle((0, b[1] - 3), W, b[3] - b[1] + 6, color="#3b2f5c"))
        for r in res:
            for pg in (r["geom"].geoms if hasattr(r["geom"], "geoms") else [r["geom"]]):
                x, y = pg.exterior.xy; ax.fill(x, y, color="#e8c766", lw=0)
                for i in pg.interiors:
                    x, y = i.xy; ax.fill(x, y, color="#3b2f5c", lw=0)
        ax.set_xlim(0, W); ax.set_ylim(b[1] - 3, b[3] + 3); ax.set_aspect("equal"); ax.axis("off")
        ax.set_title(name.split("_")[0] + ": " + res[0]["font"].split("-")[0], fontsize=11)
    plt.tight_layout(); plt.savefig("/home/claude/out/text_options.png", dpi=170)
