# Omniwall support bracket: separate arms that hang under any Omniwall part, one
# in a slot column on a Slot hook 2U, and hold its bottom up (params.yaml says
# why and what each number is). The arm itself is arm_geometry.py, which other
# builders use too. Run it from this folder with a plain build123d Python:
#     uv run --no-project --python 3.12 --with build123d --with pyyaml python build.py <size folder>
# params.yaml here holds the shared defaults; each size is a folder (such as
# 2x120) whose params.yaml overrides them section by section, key by key.
# It writes the folder's step/ (the arm, and the arm on its hook), print/ (STEP
# and STL of the arm as it lies on the bed, one all-parts 3MF with every arm a
# separate object) and report.txt.
# Coordinates: x across (the hook column at x = 0), y out from the panel face
# (back face at y = 0), z up from the arm's bottom edge. Arms print top down.
import math
import sys
from pathlib import Path

import yaml
from build123d import *  # noqa: F403

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
if len(sys.argv) < 2:
    sys.exit("usage: build.py <size folder>, one of: " + ", ".join(sorted(p.parent.name for p in SRC.glob("*/params.yaml"))))
HERE = SRC / sys.argv[1]
P = yaml.safe_load((SRC / "params.yaml").read_text(encoding="utf-8"))
for k, v in (yaml.safe_load((HERE / "params.yaml").read_text(encoding="utf-8")) or {}).items():
    if isinstance(v, dict) and isinstance(P.get(k), dict):
        P[k].update(v)
    else:
        P[k] = v
panel = yaml.safe_load((ROOT / "panel.yaml").read_text(encoding="utf-8"))
exec((ROOT / "hook_geometry.py").read_text(encoding="utf-8"))
exec((ROOT / "core_3mf.py").read_text(encoding="utf-8"))
exec((ROOT.parent / "bambu" / "bambu_project.py").read_text(encoding="utf-8"))
exec((SRC / "arm_geometry.py").read_text(encoding="utf-8"))
TEMPLATE = ROOT.parent / "bambu" / "project_settings.config"   # printer, filament, process as saved from Bambu Studio

_export_step = export_step
U, A, PK, LD = P["unit"], P["arm"], P["pocket"], P["load"]
NAME = U["file_prefix"]
HOOK = P.get("hook_parts") or "slot_hook_2u"          # the hook it is checked on, and printed with when hook_parts names it
assert HOOK == "slot_hook_2u", "the arm hangs on a Slot hook 2U (a 1U holds one slot and would let it swing)"
assert int(A["rows"]) in (2, 3), f"arm.rows {A['rows']}: 2 or 3"
assert int(A["count"]) >= 1, "arm.count: at least 1"

lines = []


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


def export_step(shape, path):
    """build123d refuses to write some labelled shapes to STEP; retry as a plain solid."""
    try:
        return _export_step(shape, str(path))
    except RuntimeError:
        return _export_step(Solid(shape.wrapped), str(path))


def overlap(a, b):
    """Volume shared by a and b, solid by solid."""
    v = 0.0
    for sa in a.solids():
        for sb in b.solids():
            r = sa & sb
            v += sum(s.volume for s in (r if isinstance(r, (list, ShapeList)) else [r]) if s is not None)
    return v


def tolerance(s):
    """largest edge tolerance in s: SolidCraft opens a solid with loose edges as an open body"""
    from OCP.BRep import BRep_Tool
    return max((BRep_Tool.Tolerance_s(e.wrapped) for e in s.edges()), default=0.0)


def bad_faces(part, limit=45.0):
    """Faces of a print-orientation part that face down flatter than `limit`
    degrees from vertical and are not on the bed: (deg from vertical, area, point)."""
    lim = -math.cos(math.radians(limit)) - 1e-3
    out = []
    for f in part.faces():
        worst, where = 1.0, None
        for u in (0.0, 0.1, 0.5, 0.9, 1.0):
            for w in (0.0, 0.1, 0.5, 0.9, 1.0):
                n = f.normal_at(u, w)
                p = f.position_at(u, w)
                if p.Z > 0.05 and n.Z < worst:
                    worst, where = n.Z, p
        if worst < lim:
            out.append((round(90 - math.degrees(math.acos(min(1, -worst))), 1), round(f.area, 2), where))
    return out


# ---------------------------------------------------------------- build
arm, F = arm_solid(panel, A, PK)
arm.label = "arm"
dv = F["dm"]["dovetail"]
top, seat, R = F["top"], F["seat"], float(A["reach"])
for sub in ("step", "print"):
    (HERE / sub).mkdir(exist_ok=True)
bb = arm.bounding_box()
tol = tolerance(arm)
assert tol < 1e-3, f"arm: edge tolerance {tol:.4f} (SolidCraft opens it as an open body)"
STYLE = A.get("style", "solid")
assert STYLE in ("solid", "honeycomb"), f"arm.style {STYLE}: solid or honeycomb"
log(f"{NAME}: an arm {F['rows']} rows tall, top {top:.2f} above its bottom edge ({A['rest_gap']} under the part above), "
    f"reach {R:g}, {A['width']:g} wide, {A['tip']:g} thick at the tip; hook seat z {seat:.2f}, {top - seat:.2f} of arm over it")
if STYLE == "honeycomb":
    LT = A["light"]
    log(f"style honeycomb: a T-beam, flange {LT['flange']:g} thick and {A['width']:g} wide, web {LT['web']:g} with {len(F['hex_cells'])} hexagons, "
        f"bead {LT['bead_width']:g} wide along the slant, back block {A['foot'] + LT['block_front']:g} deep")
log(f"arm: {bb.size.X:.2f} x {bb.size.Y:.2f} x {bb.size.Z:.2f} mm, volume {arm.volume:.1f} mm3, "
    f"{len(arm.faces())} faces, solids {len(arm.solids())}, valid {arm.is_valid}, max edge tolerance {tol:.1e}")
export_step(arm, HERE / "step" / f"{NAME}.step")

# The hook, seated: one Slot hook 2U, its top on the seat in the arm's top row.
cx = dv["block_width"] / 2
hk = placed_hooks(panel, ROOT, HOOK, [0.0], [seat], cx)[0]
interf, raised = overlap(arm, hk), overlap(arm, Pos(0, 0, 0.1) * hk)
log(f"hooks vs arm: {interf:.3f} mm3 over 1 {HOOK_NAMES[HOOK]} (ridges {F['dm']['pocket']['ridge']['height']:.2f} tall, room for "
    f"{dv['notch']['depth'] + F['dm']['pocket']['side_clearance']:.2f} in a seated hook's notch: overlap only if taller); "
    f"with the hook 0.1 higher {raised:.3f} mm3 (more: the hook's top bears on the seat)")
hb = hk.bounding_box()
log(f"hook in the arm: z {hb.min.Z:.2f} to {hb.max.Z:.2f} of the arm's {top:.2f} (the finger behind the panel reaches highest)")
export_step(Compound(children=[arm, hk], label=NAME), HERE / "step" / f"{NAME}_assembly.step")

# Load, as a rough sum (no hook has been pull-tested): a loaded arm turns on its
# bottom edge against the panel, and its hook holds it `lever` above that edge.
lever = arm_lever(panel, A, LD["top_arm"])
per_kg = 9.81 * R / lever
cap = LD["hook_pull_caution"] / per_kg
log(f"arm load (estimate): the hook holds the panel {lever:.1f} mm above the arm's bottom edge; a weight resting on the tip, {R:g} mm out, "
    f"pulls it {per_kg:.0f} N per kg, so {LD['hook_pull_caution']:g} N (my caution line) is {cap:.1f} kg on one arm's tip or {2 * cap:.1f} kg spread evenly along it; "
    f"under a part that tips forward on its own hooks, one arm takes up to {LD['hook_pull_caution'] * lever / 1000:.1f} N m of that turning at {LD['hook_pull_caution']:g} N")

# Print orientation: top face on the bed.
p = arm_print(arm, F)
stem = f"{NAME}_arm_print"
export_step(p, HERE / "print" / f"{stem}.step")
export_stl(p, str(HERE / "print" / f"{stem}.stl"))
bad = bad_faces(p)
pb = p.bounding_box()
tops, bad, span = arm_bridges(bad, A, F)
if F["hex_cells"]:
    assert len(tops) == len(F["hex_cells"]), f"{len(tops)} bridges found for {len(F['hex_cells'])} hexagons"
    log(f"{stem}: web honeycomb: {len(tops)} tops are flat bridges of {span:.1f} mm ({len(F['hex_cells'])} hexagons {A['light']['hex']:g} across flats "
        f"through the {A['light']['web']:g} web)")
log(f"{stem}: {pb.size.X:.1f} x {pb.size.Y:.1f} x {pb.size.Z:.1f}, top face on the bed, faces {len(p.faces())}, overhangs flatter than 45 deg: {len(bad)}")
for b in sorted(bad, key=lambda t: -t[1])[:10]:
    log(f"    {b[0]:.1f} deg from vertical, area {b[1]} mm2, at ({b[2].X:.1f}, {b[2].Y:.1f}, {b[2].Z:.1f})")

# One Bambu Studio project: every arm a separate object, its length along the
# bed's depth, one arm to a plate (arm_plates says why).
gap = bambu_object_gap(TEMPLATE)
CONFIG = bambu_config(TEMPLATE)
bed_w, bed_d = bambu_bed(CONFIG)
rod = float(CONFIG["extruder_clearance_height_to_rod"]) if CONFIG["print_sequence"] == "by object" else None
own = {k: str(v) for k, v in P.get("print", {}).get("arm", {}).items()}
n = int(A["count"])
plates = arm_plates(NAME, p, n, gap, bed_w, own, rod)
if P.get("hook_parts"):
    plates.append(hook_plate(panel, ROOT, HOOK, n))
for pname, pobjs in plates:      # Bambu Studio silently drops objects off the plate when slicing
    bbs = [o[1].bounding_box() for o in pobjs]
    span = (max(b.max.X for b in bbs) - min(b.min.X for b in bbs), max(b.max.Y for b in bbs) - min(b.min.Y for b in bbs))
    assert span[0] <= bed_w - 10 and span[1] <= bed_d - 10, f"{pname}: {span[0]:.1f} x {span[1]:.1f} doesn't fit the {bed_w:g} x {bed_d:g} bed"
    log(f"plate {pname}: {len(pobjs)} object{'s' * (len(pobjs) > 1)}, {span[0]:.1f} x {span[1]:.1f} on the {bed_w:g} x {bed_d:g} bed")
write_bambu_project(plates, HERE / "print" / f"{NAME}_all_parts.3mf", template=TEMPLATE)
log(f"{NAME}_all_parts.3mf: {n} arm{'s' * (n > 1)} as separate objects on {len(plates) - bool(P.get('hook_parts'))} plate{'s' * (len(plates) - bool(P.get('hook_parts')) > 1)} (own settings {own})"
    + (f", {n} {HOOK_NAMES[HOOK]}{'s' * (n > 1)} on a plate of their own" if P.get("hook_parts") else ""))
(HERE / "report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
result = Compound(children=[arm, hk])
