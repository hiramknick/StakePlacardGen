"""Landscape sign: manuscript text panel on the left, temple in its arch on the right.
Sized to 85% of a Qidi Q1 Pro bed (245 mm -> 208 mm wide)."""
import sys, trimesh, manifold3d  # noqa
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geomlib import Doc, holes, thin_loss
from manuscript_b import build as build_ms
from shapely import affinity
from shapely.geometry import box
from shapely.ops import unary_union

import argparse
ap = argparse.ArgumentParser(description="Rejoice in Christ sign")
ap.add_argument("svg", nargs="?", default=None, help="temple artwork (default: temple.svg next to this script)")
ap.add_argument("--dest", default=".", help="folder to save the STL in (created if missing)")
ap.add_argument("--name", default=None, help="file name override (default: built from --text)")
ap.add_argument("--text", default="Your Text Here",
                help='custom text under the reference; use "|" for a second line, "" for none')
ap.add_argument("--text-height", type=float, default=None,
                help="max letter height in mm (default: same size as the Philippians line)")
ap.add_argument("--width", type=float, default=195.0,
                help="plaque width in mm (default 195: leaves ~40 mm of a 245 mm bed for a purge/prime tower)")
ap.add_argument("--text-red", action="store_true", help="print all of the custom text in the 3rd colour (top layer)")
ap.add_argument("--no-cap-highlight", action="store_true",
                help="don't print the custom text's capital letters in the 3rd colour")
args = ap.parse_args()
import os, re
SVG_FILE = args.svg or os.path.join(os.path.dirname(os.path.abspath(__file__)), "temple.svg")
def _fname(t):
    t = " - ".join(x.strip() for x in t.split("|") if x.strip()) or "Rejoice in Christ"
    t = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", t).strip(" .")
    return re.sub(r"\s+", " ", t) or "Rejoice in Christ"
_base = args.name or _fname(args.text)
if not _base.lower().endswith(".stl"): _base += ".stl"
DEST = os.path.expanduser(args.dest)
os.makedirs(DEST, exist_ok=True)
OUT = os.path.join(DEST, _base)
SIGN_W = args.width
SIGN_H = 115.0                         # two plaques fit on a 245 mm bed with ~5 mm between
MARGIN, CORNER = 10.0, 6.5
BORDER_INSET, BORDER_W = 4.5, 1.3      # decorative frame rule around the sign
LAYER = 0.2
BASE_LV, MID_LV, TOP_LV = 15, 3, 5     # 3.0 mm base, +0.6 mm black, +1.0 mm red

# --- temple, scaled so its arch fills the right side top-to-bottom
ARCH_X0, ARCH_W, ARCH_H, VB_H = 138.54, 439.53, 905.96, 1338.07
arch_h = SIGN_H - 2 * MARGIN
K = arch_h / ARCH_H
arch_w = ARCH_W * K
d = Doc(SVG_FILE, K, VB_H)
ARCH_RIGHT = 20.0                      # keeps the arch clear of the top-right mounting hole
ax0 = SIGN_W - ARCH_RIGHT - arch_w
def tpl(g):  # move from SVG position into the sign
    g = affinity.translate(g, -ARCH_X0 * K + ax0, 0)
    return affinity.translate(g, 0, MARGIN - (VB_H - ARCH_H) * K)
arch_full = tpl(d.geom(0))                                        # thin arch outline ring
arch_ring = tpl(d.geom(0, outer_only=True))
arch_ring = arch_ring.difference(arch_ring.buffer(-1.0, join_style=1))  # 1.0 mm raised arch outline
temple = tpl(d.union(list(range(2, 60)) + [66])).buffer(0.15, join_style=1)
door = tpl(d.union([60, 61]))
angel = tpl(d.union([62, 63, 64, 65]))

# --- manuscript panel (same design as the bookmark), scaled up to fill the left side
ms_mid, ms_top, _parts = build_ms()
allb = unary_union([ms_mid, ms_top]).bounds
TEXT_LEFT = 22.0                       # keeps the text clear of the top-left mounting hole
avail_w = ax0 - TEXT_LEFT - 8.0          # 8 mm breathing room before the arch
f = avail_w / (allb[2] - allb[0])
def ms(g):
    g = affinity.scale(g, f, f, origin=(allb[0], allb[1]))
    blk_h = (allb[3] - allb[1]) * f
    return affinity.translate(g, TEXT_LEFT - allb[0], -allb[1])
ms_mid, ms_top, ms_parts = ms(ms_mid), ms(ms_top), {k: ms(v) for k, v in _parts.items()}

# --- custom text, same Fraktur + tracking as the scripture reference
import manuscript_b as MB
from layouts import harden
ref_g = ms_parts["ref"]; rb = ref_g.bounds
ref_h = rb[3] - rb[1]
panel_l, panel_r = unary_union([ms_mid, ms_top]).bounds[0], unary_union([ms_mid, ms_top]).bounds[2]
cx = (panel_l + panel_r) / 2
custom, custom_caps = [], []
if args.text.strip():
    max_h = args.text_height or ref_h
    y = rb[1] - ref_h * 0.9                       # gap below the reference line
    for line in [t.strip() for t in args.text.split("|") if t.strip()]:
        from textgeom import text_geom
        gl, _ = text_geom(MB.BL, line, 10, 0.8, glyphs=True)
        g = unary_union([x for _, x in gl])
        caps_g = unary_union([x for i, x in gl if line[i].isupper()])
        b = g.bounds; s_ = min(max_h / (b[3] - b[1]), (panel_r - panel_l) / (b[2] - b[0]))
        g = affinity.scale(g, s_, s_, origin=(0, 0)); b = g.bounds
        dx_, dy_ = cx - (b[0] + b[2]) / 2, y - b[3]
        g = affinity.translate(g, dx_, dy_)
        g, off_, _, _ = harden(g)
        if not caps_g.is_empty:
            caps_g = affinity.translate(affinity.scale(caps_g, s_, s_, origin=(0, 0)), dx_, dy_)
            caps_g = caps_g.buffer(off_, join_style=1) if off_ else caps_g
            custom_caps.append(caps_g)
        custom.append(g); y = g.bounds[1] - ref_h * 0.45
custom = unary_union(custom) if custom else None
if custom is not None:
    caps = unary_union(custom_caps) if custom_caps else None
    if args.text_red:
        ms_top = unary_union([ms_top, custom])
    elif caps is not None and not args.no_cap_highlight:
        ms_top = unary_union([ms_top, caps])                  # capitals in the 3rd colour
        ms_mid = unary_union([ms_mid, custom.difference(caps)])
    else:
        ms_mid = unary_union([ms_mid, custom])

# --- shrink the whole text block if it is taller than the sign allows
AVAIL_H = SIGN_H - 2 * MARGIN
tb = unary_union([ms_mid, ms_top]).bounds
if tb[3] - tb[1] > AVAIL_H:
    sh = AVAIL_H / (tb[3] - tb[1]); org = ((tb[0] + tb[2]) / 2, (tb[1] + tb[3]) / 2)
    ms_mid = affinity.scale(ms_mid, sh, sh, origin=org); ms_top = affinity.scale(ms_top, sh, sh, origin=org)
    if custom is not None: custom = affinity.scale(custom, sh, sh, origin=org)
    print(f"text block scaled x{sh:.2f} to fit {AVAIL_H:.0f} mm height")
# --- recentre the whole text block vertically (and in the space left of the arch)
tb = unary_union([ms_mid, ms_top]).bounds
dx = (TEXT_LEFT + ax0 - 8.0) / 2 - (tb[0] + tb[2]) / 2
ms_mid, ms_top = affinity.translate(ms_mid, dx, 0), affinity.translate(ms_top, dx, 0)
dy = SIGN_H / 2 - (tb[1] + tb[3]) / 2
ms_mid, ms_top = affinity.translate(ms_mid, 0, dy), affinity.translate(ms_top, 0, dy)

# --- plaque + frame rule
plaque = box(CORNER, CORNER, SIGN_W - CORNER, SIGN_H - CORNER).buffer(CORNER, join_style=1)
outer = plaque.buffer(-BORDER_INSET, join_style=1)
border = outer.difference(outer.buffer(-BORDER_W, join_style=1))

# --- mounting holes (top-left, top-right): 4.5 mm through, 90-degree countersink on the front
from shapely.geometry import Point
HOLE_D, CSK_D, HOLE_IN = 4.5, 9.0, 13.5
holes_xy = [(HOLE_IN, SIGN_H - HOLE_IN), (SIGN_W - HOLE_IN, SIGN_H - HOLE_IN)]
hole_rings = unary_union([Point(p).buffer(CSK_D / 2 + 1.6).difference(Point(p).buffer(CSK_D / 2 + 0.4)) for p in holes_xy])

top = unary_union([door, angel, ms_top])
mid = unary_union([temple, arch_ring, ms_mid, border, hole_rings]).difference(top)

for n, g in [("temple", temple), ("text (black)", ms_mid), ("red", ms_top)]:
    print(f"{n:13s} holes={holes(g)}  <0.5mm: {thin_loss(g,0.5):.2f}%")
if custom is not None: print(f"custom text: {args.text!r}  {custom.bounds[2]-custom.bounds[0]:.0f} x {custom.bounds[3]-custom.bounds[1]:.1f} mm  holes={holes(custom)}  <0.5mm: {thin_loss(custom,0.5):.2f}%")
print(f"text panel scale x{f:.2f}, block {(allb[2]-allb[0])*f:.0f} x {(allb[3]-allb[1])*f:.0f} mm; arch {arch_w:.0f} x {arch_h:.0f} mm")

def extrude(g, z0, h):
    ms_ = []
    for pg in (g.geoms if hasattr(g, "geoms") else [g]):
        if pg.geom_type == "Polygon" and pg.area > 1e-3:
            m = trimesh.creation.extrude_polygon(pg, h); m.apply_translation([0, 0, z0]); ms_.append(m)
    return trimesh.util.concatenate(ms_)

zb, e = BASE_LV * LAYER, 0.01
combined = trimesh.boolean.union([extrude(plaque, 0, zb),
                                  extrude(mid, zb - e, MID_LV * LAYER + e),
                                  extrude(top, zb - e, TOP_LV * LAYER + e)], engine="manifold", check_volume=False)
# cut the holes
cut = []
for (x, y) in holes_xy:
    c = trimesh.creation.cylinder(radius=HOLE_D / 2, height=zb * 3, sections=64); c.apply_translation([x, y, zb / 2]); cut.append(c)
    depth = (CSK_D - HOLE_D) / 2                       # 90-degree countersink
    cone = trimesh.creation.cone(radius=CSK_D / 2 + 0.05 , height=CSK_D / 2 + 0.05, sections=64)
    cone.apply_transform(trimesh.transformations.rotation_matrix(3.14159265, [1, 0, 0]))  # point down
    cone.apply_translation([x, y, zb + 0.05])          # wide end at the top face of the base
    cut.append(cone)
combined = trimesh.boolean.difference([combined] + cut, engine="manifold", check_volume=False)
combined.apply_translation(-combined.bounds[0])
print("watertight:", combined.is_watertight, "extents mm:", combined.extents.round(1))
combined.export(OUT)
print("saved:", os.path.abspath(OUT))
