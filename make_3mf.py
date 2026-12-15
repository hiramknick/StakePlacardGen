"""Pack plaque STLs into one OrcaSlicer project (.3mf): two plaques per plate, with the
filament changes for the three colours already set on every plate.

    python make_3mf.py --out PowderSprings.3mf plaque1.stl plaque2.stl ...
    python make_3mf.py --out PowderSprings.3mf --from-dir ./usage/Plaques/PowderSprings

Colour changes (manual swap, Qidi Q1 Pro):
    filament 1 (white)  from the bed          up to the top of the base (3.0 mm)
    filament 2 (black)  from the next layer   (3.2 mm) up to 3.6 mm
    filament 3 (gold)   from the next layer   (3.8 mm) to the top
At each change the printer runs PAUSE so you can swap the spool, then purges into the
prime tower and carries on.
"""
import argparse, glob, json, os, sys, uuid, zipfile
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
BED = 245.0                  # Q1 Pro bed (mm)
PLATE_GAP = 1.0 / 5.0        # Orca lays plates out with a 20 % gap between them
APP_TAG = "OrcaSlicer-2.3.0" # read by Orca as a project file it can open

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("stl", nargs="*", help="plaque STL files, in plate order")
ap.add_argument("--from-dir", help="use every .stl in this folder (sorted by name)")
ap.add_argument("--out", required=True, help="output .3mf path")
ap.add_argument("--per-plate", type=int, default=2, help="plaques per plate (default 2)")
ap.add_argument("--base-top", type=float, default=3.0, help="top of the base layer in mm (default 3.0)")
ap.add_argument("--black-top", type=float, default=3.6, help="top of the black layer in mm (default 3.6)")
ap.add_argument("--layer", type=float, default=0.2, help="layer height in mm (default 0.2)")
ap.add_argument("--colors", default="#FFFFFF,#1A1A1A,#D4AF37", help="preview colours: base,black,gold")
ap.add_argument("--filament-names", default="White ABS,Black ABS,Gold ABS",
                help="labels shown in the change prompts: base,black,gold")
ap.add_argument("--change-gcode", default="PAUSE",
                help='G-code run at each filament change (default PAUSE; use M600 if your printer has it)')
ap.add_argument("--brim", type=float, default=3.0, help="brim width in mm, 0 for none (default 3)")
ap.add_argument("--tower", default="206.4,159.6",
                help="prime tower position X,Y on every plate (default 206.4,159.6: right of the plaques)")
ap.add_argument("--settings-from", metavar="PROJECT.3mf",
                help="copy printer/process/filament settings from a project you saved in Orca "
                     "(e.g. one set up with your own printer preset); only the plate count and "
                     "prime tower position are changed")
args = ap.parse_args()

# ---------------------------------------------------------------- inputs
files = list(args.stl)
if args.from_dir:
    files += sorted(glob.glob(os.path.join(os.path.expanduser(args.from_dir), "*.stl")))
files = [os.path.abspath(os.path.expanduser(f)) for f in files]
if not files:
    sys.exit("No STL files given (pass them, or use --from-dir).")
for f in files:
    if not os.path.isfile(f):
        sys.exit(f"STL not found: {f}")
colors = [c.strip() for c in args.colors.split(",")]
fnames = [n.strip() for n in args.filament_names.split(",")]
if len(colors) != 3 or len(fnames) != 3:
    sys.exit("--colors and --filament-names need exactly three comma-separated values")

base = json.load(open(os.path.join(HERE, "orca", "q1pro_base.json")))

# ---------------------------------------------------------------- layout
TOWER_W = float(base["process"].get("prime_tower_width", 35))
MARGIN = max(args.brim, 0) + 0.5           # keep brims on the bed
meshes = []
for f in files:
    m = trimesh.load(f, force="mesh")
    m.merge_vertices()
    lo, hi = m.bounds
    m.apply_translation([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])   # centre on origin, sit on z=0
    meshes.append((os.path.splitext(os.path.basename(f))[0], m))

w = max(m.extents[0] for _, m in meshes)
h = max(m.extents[1] for _, m in meshes)
gap = max(args.brim, 0)                      # brims of neighbours may just touch
usable_y = BED - 5.0                         # the Q1 Pro's back 5 mm is partly excluded
stack_h = args.per_plate * h + (args.per_plate - 1) * gap
if stack_h + 2 * MARGIN > usable_y:
    sys.exit(f"{args.per_plate} plaques of {h:.1f} mm don't fit on one plate ({stack_h + 2*MARGIN:.1f} > {usable_y:.1f} mm). "
             "Use --per-plate 1 or a smaller --brim.")
tower_x, tower_y = (float(v) for v in args.tower.split(","))
if MARGIN + w + max(args.brim, 0) + 3.0 > tower_x:
    print(f"warning: plaques ({w:.1f} mm wide) leave little room for the {TOWER_W:.0f} mm prime tower; "
          "rebuild them with a smaller --width if Orca reports an overlap.", file=sys.stderr)
y0 = MARGIN + (usable_y - 2 * MARGIN - stack_h) / 2   # centre the stack in the usable depth
x0 = MARGIN
n_plates = (len(meshes) + args.per_plate - 1) // args.per_plate

def columns(count):                          # PartPlateList's compute_colum_count()
    v = count ** 0.5
    r = round(v)
    return int(r + 1 if v > r else r)
cols = columns(n_plates)
stride = BED * (1 + PLATE_GAP)

placements = []                              # (name, mesh, plate_index, world translation)
for i, (name, m) in enumerate(meshes):
    plate, slot = divmod(i, args.per_plate)
    row, col = divmod(plate, cols)
    ox, oy = col * stride, -row * stride
    # first plaque at the back of the plate, next below it
    cy = y0 + stack_h - (slot * (h + gap)) - h / 2
    placements.append((name, m, plate, (ox + x0 + w / 2, oy + cy, 0.0)))

# ---------------------------------------------------------------- 3D/3dmodel.model
def fmt(v):
    return f"{v:.6f}".rstrip("0").rstrip(".") or "0"

model = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
         'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
         'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">',
         f' <metadata name="Application">{APP_TAG}</metadata>',
         ' <metadata name="BambuStudio:3mfVersion">1</metadata>',
         ' <metadata name="Title">Rejoice in Christ plaques</metadata>',
         ' <resources>']
for oid, (name, m, _, _) in enumerate(placements, start=1):
    model.append(f'  <object id="{oid}" p:UUID="{uuid.uuid4()}" type="model">')
    model.append('   <mesh>\n    <vertices>')
    model += [f'     <vertex x="{fmt(x)}" y="{fmt(y)}" z="{fmt(z)}"/>' for x, y, z in m.vertices]
    model.append('    </vertices>\n    <triangles>')
    model += [f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in m.faces]
    model.append('    </triangles>\n   </mesh>\n  </object>')
model.append(' </resources>')
model.append(f' <build p:UUID="{uuid.uuid4()}">')
for oid, (_, _, _, (tx, ty, tz)) in enumerate(placements, start=1):
    model.append(f'  <item objectid="{oid}" p:UUID="{uuid.uuid4()}" '
                 f'transform="1 0 0 0 1 0 0 0 1 {fmt(tx)} {fmt(ty)} {fmt(tz)}" printable="1"/>')
model += [' </build>', '</model>']

# ---------------------------------------------------------------- Metadata/model_settings.config
esc = lambda s: (s.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;"))
ms = ['<?xml version="1.0" encoding="UTF-8"?>', '<config>']
for oid, (name, m, _, _) in enumerate(placements, start=1):
    ms += [f'  <object id="{oid}">',
           f'    <metadata key="name" value="{esc(name)}"/>',
           '    <metadata key="extruder" value="1"/>']
    if args.brim > 0:
        ms += ['    <metadata key="brim_type" value="outer_only"/>',
               f'    <metadata key="brim_width" value="{fmt(args.brim)}"/>']
    else:
        ms += ['    <metadata key="brim_type" value="no_brim"/>']
    ms += [f'    <part id="{oid}" subtype="normal_part">',
           f'      <metadata key="name" value="{esc(name)}"/>',
           '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>',
           '    </part>', '  </object>']
for p in range(n_plates):
    ms += ['  <plate>', f'    <metadata key="plater_id" value="{p + 1}"/>',
           f'    <metadata key="plater_name" value="Plate {p + 1}"/>',
           '    <metadata key="locked" value="false"/>']
    for oid, (_, _, plate, _) in enumerate(placements, start=1):
        if plate == p:
            ms += ['    <model_instance>', f'      <metadata key="object_id" value="{oid}"/>',
                   '      <metadata key="instance_id" value="0"/>',
                   f'      <metadata key="identify_id" value="{1000 + oid}"/>', '    </model_instance>']
    ms.append('  </plate>')
ms.append('</config>')

# ---------------------------------------------------------------- Metadata/project_settings.config
META = {"name", "inherits", "from", "setting_id", "instantiation", "type", "version", "is_custom_defined",
        "filament_id", "compatible_printers", "compatible_printers_condition", "compatible_prints",
        "compatible_prints_condition", "renamed_from", "description"}
cfg = {}
for section in ("process", "printer"):
    cfg.update({k: v for k, v in base[section].items() if k not in META})
for k, v in base["filament"].items():
    if k in META:
        continue
    cfg[k] = (v * 3) if isinstance(v, list) and len(v) == 1 else v
n = base["names"]
printer_name = n["printer"] + " - manual swap"
cfg.update({
    "print_settings_id": n["process"],
    "printer_settings_id": printer_name,
    "filament_settings_id": [n["filament"]] * 3,
    "inherits_group": ["", "", "", "", n["printer"]],
    "different_settings_to_system": ["", "", "", "", "change_filament_gcode;manual_filament_change"],
    "filament_ids": [base["filament"].get("filament_id", "")] * 3,
    "filament_colour": colors,
    "default_filament_colour": ["", "", ""],
    "single_extruder_multi_material": "1",
    "manual_filament_change": "1",
    "change_filament_gcode": "; swap to filament {next_extruder + 1}\n" + args.change_gcode,
    "enable_prime_tower": "1",
    "wipe_tower_x": [fmt(tower_x)] * n_plates,
    "wipe_tower_y": [fmt(tower_y)] * n_plates,
    "filament_vendor": ["Generic"] * 3,
    "filament_notes": fnames,
})
cfg["name"] = "project_settings"
cfg["from"] = "project"
cfg["version"] = "2.3.0.0"

if args.settings_from:
    # reuse a project saved by Orca: keep all its settings, fix up plate count and tower position
    src = os.path.abspath(os.path.expanduser(args.settings_from))
    try:
        with zipfile.ZipFile(src) as zsrc:
            cfg = json.loads(zsrc.read("Metadata/project_settings.config"))
    except (OSError, KeyError, zipfile.BadZipFile, json.JSONDecodeError) as e:
        sys.exit(f"Can't read settings from {src}: {e}")
    if len(cfg.get("filament_colour", [])) != 3:
        sys.exit(f"{src} has {len(cfg.get('filament_colour', []))} filaments; the plaques need exactly 3.")
    cfg["wipe_tower_x"] = [fmt(tower_x)] * n_plates
    cfg["wipe_tower_y"] = [fmt(tower_y)] * n_plates
    colors = cfg["filament_colour"]
    print(f"settings copied from {src} (printer: {cfg.get('printer_settings_id', '?')})")

# warn if the printer settings won't stop for a manual swap
if str(cfg.get("manual_filament_change", "0")) != "1" or not str(cfg.get("change_filament_gcode", "")).strip():
    print("warning: the printer settings don't pause for a manual filament swap "
          "(Manual filament change is off or the Change filament G-code is empty). "
          "Orca will send T1/T2 tool commands instead of stopping for you to swap the spool.",
          file=sys.stderr)

# ---------------------------------------------------------------- Metadata/custom_gcode_per_layer.xml
z_black = round(args.base_top + args.layer, 3)       # first black layer (top z)
z_gold = round(args.black_top + args.layer, 3)       # first gold layer (top z)
cg = ['<?xml version="1.0" encoding="utf-8"?>', '<custom_gcodes_per_layer>']
for p in range(n_plates):
    cg += ['<plate>', f'<plate_info id="{p + 1}"/>',
           f'<layer top_z="{z_black}" type="2" extruder="2" color="{colors[1]}" extra="" gcode="tool_change"/>',
           f'<layer top_z="{z_gold}" type="2" extruder="3" color="{colors[2]}" extra="" gcode="tool_change"/>',
           '<mode value="MultiAsSingle"/>', '</plate>']
cg.append('</custom_gcodes_per_layer>')

# ---------------------------------------------------------------- package
content_types = ('<?xml version="1.0" encoding="UTF-8"?>\n'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
    ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
    ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
    ' <Default Extension="png" ContentType="image/png"/>\n'
    ' <Default Extension="gcode" ContentType="text/x.gcode"/>\n'
    '</Types>\n')
rels = ('<?xml version="1.0" encoding="UTF-8"?>\n'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
    ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
    '</Relationships>\n')

out = os.path.abspath(os.path.expanduser(args.out))
os.makedirs(os.path.dirname(out), exist_ok=True)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml", content_types)
    z.writestr("_rels/.rels", rels)
    z.writestr("3D/3dmodel.model", "\n".join(model) + "\n")
    z.writestr("Metadata/model_settings.config", "\n".join(ms) + "\n")
    z.writestr("Metadata/custom_gcode_per_layer.xml", "\n".join(cg) + "\n")
    z.writestr("Metadata/project_settings.config", json.dumps(cfg, indent=4))

print(f"saved: {out}")
print(f"  {len(placements)} plaques on {n_plates} plate(s), {args.per_plate} per plate")
print(f"  filament 1 {fnames[0]} -> filament 2 {fnames[1]} at {z_black} mm -> filament 3 {fnames[2]} at {z_gold} mm")
