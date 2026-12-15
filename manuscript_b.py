"""Manuscript-style text panel: illuminated drop-cap R in a patterned box,
import os
'ejoice' / 'in Christ' in blackletter beside it, red capitals, spaced reference line.
Returns geometry split by print height: 'mid' (text colour) and 'top' (red/accent colour)."""
import sys, numpy as np
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textgeom import text_geom
from geomlib import holes, thin_loss
from shapely import affinity
from shapely.geometry import box, Polygon, LineString
from shapely.ops import unary_union

F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts") + "/"
BL = F + "UnifrakturCook-Bold.ttf"       # body blackletter (Option B)
CAP = F + "UnifrakturCook-Bold.ttf"      # initial (Option B)
W, SIDE = 50.0, 2.0
MAXW = W - 2 * SIDE
LINE_GAP, BOX_GAP = 1.6, 1.4             # between the two lines; box -> text
FRAME, LATTICE, HALO = 0.7, 0.6, 0.8    # mm widths

def tg(font, text, tracking=0.0):
    return text_geom(font, text, 10, tracking)[0]

def scale_to(g, width=None, height=None):
    b = g.bounds
    s = width / (b[2] - b[0]) if width else height / (b[3] - b[1])
    return affinity.scale(g, s, s, origin=(0, 0))

def place(g, x0=None, xc=None, ytop=None, ybot=None):
    b = g.bounds
    dx = (x0 - b[0]) if x0 is not None else (xc - (b[0] + b[2]) / 2)
    dy = (ytop - b[3]) if ytop is not None else (ybot - b[1])
    return affinity.translate(g, dx, dy)

def diamond(cx, cy, r):
    return Polygon([(cx, cy + r), (cx + r * 0.7, cy), (cx, cy - r), (cx - r * 0.7, cy)])

def two_lines(text_w):
    """'ejoice' over 'in Christ', both text_w wide; C of Christ split out as accent. y top = 0."""
    l1 = scale_to(tg(BL, "ejoice"), width=text_w)
    s1 = text_w / (tg(BL, "ejoice").bounds[2] - tg(BL, "ejoice").bounds[0])
    # 'in Christ' at same scale as line 1 so letters match, then fit if wider
    full = tg(BL, "in Christ"); cap_c = tg(BL, "in C").difference(tg(BL, "in "))
    b = full.bounds; s2 = min(s1, text_w / (b[2] - b[0]))
    full = affinity.scale(full, s2, s2, origin=(0, 0)); cap_c = affinity.scale(cap_c, s2, s2, origin=(0, 0))
    l1 = place(l1, x0=0, ytop=0)
    dy = l1.bounds[1] - LINE_GAP - full.bounds[3]
    dx = -full.bounds[0]
    full = affinity.translate(full, dx, dy); cap_c = affinity.translate(cap_c, dx, dy)
    return l1, full.difference(cap_c.buffer(0.01)), cap_c

def build():
    # solve for box size S so that S + BOX_GAP + text_w = MAXW and box height = text block height
    S = 16.0
    for _ in range(30):
        tw = MAXW - S - BOX_GAP
        l1, l2, c = two_lines(tw)
        h = unary_union([l1, l2, c]).bounds
        S = 0.5 * S + 0.5 * (h[3] - h[1])
    tw = MAXW - S - BOX_GAP
    l1, l2, c = two_lines(tw)
    blk = unary_union([l1, l2, c]).bounds
    shift = lambda g: affinity.translate(g, SIDE + S + BOX_GAP, -blk[3])
    l1, l2, c = shift(l1), shift(l2), shift(c)
    top_y, bot_y = 0.0, -(blk[3] - blk[1])

    # --- illuminated initial box
    bx = box(SIDE, bot_y, SIDE + S, top_y)
    frame = bx.difference(bx.buffer(-FRAME, join_style=2))
    inner = bx.buffer(-(FRAME + 0.5), join_style=2)
    R = scale_to(tg(CAP, "R"), height=S * 0.70)
    R = place(R, xc=SIDE + S / 2, ybot=bot_y + S * 0.15)
    # diagonal lattice (diamond trellis) behind the R, knocked out around it
    pitch, lines = 2.6, []
    for k in np.arange(-2 * S, 2 * S, pitch):
        lines.append(LineString([(SIDE + k, bot_y), (SIDE + k + S, top_y)]))
        lines.append(LineString([(SIDE + k + S, bot_y), (SIDE + k, top_y)]))
    lattice = unary_union(lines).buffer(LATTICE / 2, cap_style=2).intersection(inner)
    lattice = lattice.difference(R.buffer(HALO, join_style=1))
    # small diamonds at the frame corners (accent colour)
    corners = unary_union([diamond(x, y, 1.0) for x in (SIDE + FRAME * 2.2, SIDE + S - FRAME * 2.2)
                           for y in (bot_y + FRAME * 2.2, top_y - FRAME * 2.2)])
    lattice = lattice.difference(corners.buffer(0.45))
    # drop slivers that would not print
    keep = [p for p in (lattice.geoms if hasattr(lattice, "geoms") else [lattice])
            if p.area > 0.25 and not p.buffer(-0.25).is_empty]
    lattice = unary_union(keep)

    # --- reference line, spaced, with diamond ornaments
    ref = tg(BL, "Philippians 4:4", tracking=0.8)
    ref = scale_to(ref, width=MAXW - 9)
    ref = place(ref, xc=W / 2, ytop=bot_y - 3.2).buffer(0.08, join_style=1)
    rb = ref.bounds; cy = (rb[1] + rb[3]) / 2 - 0.4
    orn = unary_union([diamond(SIDE + 1.2, cy, 1.1), diamond(W - SIDE - 1.2, cy, 1.1)])
    # thin rule between block and reference
    rule_y = (bot_y + rb[3]) / 2
    rule = unary_union([box(SIDE + 4, rule_y - 0.25, W / 2 - 2.2, rule_y + 0.25),
                        box(W / 2 + 2.2, rule_y - 0.25, W - SIDE - 4, rule_y + 0.25)])
    rule_d = diamond(W / 2, rule_y, 1.0)

    from layouts import harden
    l1 = harden(l1)[0]; l2 = harden(l2)[0]; c = harden(c)[0]; R = harden(R)[0]
    body = unary_union([l1, l2])
    mid = unary_union([body, frame, lattice, ref, rule])
    top = unary_union([R, c, corners, orn, rule_d])
    parts = dict(R=R, ejoice=l1, in_Christ=l2, C=c, frame=frame, lattice=lattice, ref=ref)
    return mid, top, parts

if __name__ == "__main__":
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    mid, top, parts = build()
    for n, g in parts.items():
        b = g.bounds
        print(f"{n:10s} {b[2]-b[0]:5.1f} x {b[3]-b[1]:4.1f} mm  holes={holes(g)}  <0.45: {thin_loss(g,0.45):.2f}%  <0.5: {thin_loss(g,0.5):.2f}%")
    b = unary_union([mid, top]).bounds
    print("block", round(b[2]-b[0],1), "x", round(b[3]-b[1],1))
    fig, ax = plt.subplots(figsize=(5, 4.5))
    ax.add_patch(plt.Rectangle((0, b[1] - 3), W, b[3] - b[1] + 6, color="#f1e6c8"))
    for g, col in [(mid, "#1d1a1a"), (top, "#a3232a")]:
        for pg in (g.geoms if hasattr(g, "geoms") else [g]):
            x, y = pg.exterior.xy; ax.fill(x, y, color=col, lw=0)
            for i in pg.interiors:
                x, y = i.xy; ax.fill(x, y, color="#f1e6c8", lw=0)
    ax.set_xlim(0, W); ax.set_ylim(b[1] - 3, b[3] + 3); ax.set_aspect("equal"); ax.axis("off")
    plt.tight_layout(); plt.savefig("/home/claude/out/manuscript_text_b.png", dpi=220)
