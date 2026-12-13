# Omniwall deep Gridfinity drawer: the drawer for one bay height, and a stand-in
# bay (floor with its stop bumps, walls, roof) to check how it slides, stops and
# lifts out. The case (sleeve or cabinet) with its hook pockets is built round
# the same bay. Run it from this folder with a plain build123d Python:
#     uv run --no-project --python 3.12 --with build123d --with pyyaml python build.py <rows>
# rows = drawer height in panel rows (1, 2 or 3). Writes <rows>-row/step, print and report.txt.
# Coordinates: x across from the case's left outer face, y out from the panel
# face, z up from the bay floor.
import math
import sys
from pathlib import Path

import yaml
from build123d import *  # noqa: F403

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
ROWS = int(sys.argv[1]) if len(sys.argv) > 1 else 2
HERE = SRC / f"{ROWS}-row"
P = yaml.safe_load((SRC / "params.yaml").read_text())
ARC = yaml.safe_load((ROOT / "arc-drawer" / "params.yaml").read_text())   # scoop pull, snap pins, label holder
panel = yaml.safe_load((ROOT / "panel.yaml").read_text())
exec((ROOT / "arc-drawer" / "handle_geometry.py").read_text())

U, GF, BAY, DR, ST = (P[k] for k in ("unit", "gridfinity", "bay", "drawer", "stop"))
PT = {**ARC["handle"], **ARC["scoop_pins"]}          # the arc drawer's scoop on snap pins
LB = ARC["label"]
NAME = f"{U['file_prefix']}_{ROWS}row"
pitch = panel["pitch"]

W = U["cells"] * pitch - U["gap"]                    # case width
BAY_H = ROWS * pitch - BAY["cut"]                    # bay floor to roof
PLATE_T = 10.2                                       # back plate (hook pockets); the case build derives it from the pocket
x0, x1 = BAY["side"] + DR["side_clearance"], W - BAY["side"] - DR["side_clearance"]
y_back = PLATE_T + BAY["back_clearance"]             # closed drawer's rear face
GX, GY = GF["across"] * GF["pitch"], GF["deep"] * GF["pitch"]
gx0, gy0 = x0 + DR["wall"], y_back + DR["rear_wall"]  # grid origin (rear left corner)
y_plate = gy0 + GY                                   # back of the front plate
D = y_plate + DR["front_thickness"]                  # case depth = drawer front face, closed
HT = BAY_H - DR["top_gap"]                           # drawer height
PROF = GF["bottom_chamfer"] + GF["straight"] + GF["top_chamfer"] - GF["ridge_flat"] / 2   # baseplate profile height
z_grid = DR["floor_skin"] + PROF                     # top of the ridges
TRAVEL = D - y_back - ST["inside"]                   # pull to the stop
assert abs((x1 - x0) - (GX + 2 * DR["wall"])) < 1e-6, "the grid must fill the drawer from wall to wall"


def solid(s):
    """One shape from whatever the algebra returned."""
    if isinstance(s, ShapeList):
        return s[0] if len(s) == 1 else Compound(list(s))
    return s


def box(xa, ya, za, xb, yb, zb):
    return Pos(xa, ya, za) * Box(xb - xa, yb - ya, zb - za, align=Align.MIN)


def pocket():
    """One baseplate pocket, centred on (0, 0), its flat bottom at z = 0: 45 deg, straight, 45 deg."""
    a0, r0 = GF["pocket_bottom"], GF["corner_radius"] - GF["top_chamfer"] - GF["bottom_chamfer"]
    z1, z2 = GF["bottom_chamfer"], GF["bottom_chamfer"] + GF["straight"]
    a1, r1 = a0 + 2 * z1, r0 + z1
    a3, r3 = GF["pitch"] - GF["ridge_flat"], GF["corner_radius"] - GF["ridge_flat"] / 2
    sq = lambda a, r, z: Pos(0, 0, z) * RectangleRounded(a, a, r)
    low = loft([sq(a0, r0, 0), sq(a1, r1, z1)])
    mid = Pos(0, 0, z1 - 0.001) * extrude(RectangleRounded(a1, a1, r1), z2 - z1 + 0.002)
    top = loft([sq(a1, r1, z2), sq(a3, r3, PROF + 0.001)])
    return solid(low + mid + top)


def body():
    """Walls, front plate and the floor with its baseplate pockets."""
    b = box(x0, y_back, 0, x1, D, HT)
    b -= box(gx0, gy0, z_grid, gx0 + GX, y_plate, HT + 1)
    pk = pocket()
    cells = [Pos(gx0 + (i + 0.5) * GF["pitch"], gy0 + (j + 0.5) * GF["pitch"], DR["floor_skin"]) * pk
             for i in range(GF["across"]) for j in range(GF["deep"])]
    for c in cells:
        b -= c
    # side walls lower than the roof in front of the full-height rear part, with a 45 deg step down
    wd, yr = DR["wall_drop"], y_back + DR["rear_wall"] + DR["rear_full"]
    cut = Polygon((yr, HT), (yr + wd, HT - wd), (y_plate, HT - wd), (y_plate, HT + 1), (yr, HT + 1), align=None)
    b -= extrude(Plane.YZ.offset(x0 - 1) * cut, x1 - x0 + 2, dir=(1, 0, 0))
    return solid(b)


def label_holder(xm):
    """The arc drawer's U label holder on the front face, open at the top: a bottom rail with a
    45 deg underside and two side rails that wrap over the label's edges."""
    rail, ret = LB["rail"], LB["return"]
    hd = rail + LB["thickness"] + LB["thickness_clearance"]
    inner = LB["width"] + 2 * LB["side_clearance"]
    za = LB["bottom_clear"]
    z_seat = za + hd + rail
    z_top = z_seat + LB["height"] + LB["top_clear"]
    half = inner / 2 + rail
    prof = Polygon((D - 1, za), (D, za), (D + hd, za + hd), (D + hd, z_seat), (D - 1, z_seat), align=None)
    bottom = extrude(Plane.YZ.offset(xm - half) * prof, 2 * half, dir=(1, 0, 0))
    post = box(xm - half, D - 1, z_seat - 0.1, xm - half + rail, D + hd, z_top)
    wrap = box(xm - half + rail - 0.01, D + hd - rail, z_seat - 0.1, xm - half + rail + ret, D + hd, z_top)
    side = post + wrap
    return solid(bottom + side + mirror(side, Plane.YZ.offset(xm))), z_top


RIDGES = [gx0 + i * GF["pitch"] for i in range(1, GF["across"])]     # inner ridge lines: a stop groove under each
y_bump = D - ST["bump_from_front"]                                   # bump's nose tip, bay coordinates
y_tooth = y_bump - TRAVEL                                            # tooth's V apex, drawer closed
BUMP_END = y_bump + ST["bump_length"] + ST["bump_height"]             # foot of the bump's front ramp


def stop_groove(xc):
    """What to cut from the drawer's underside along one ridge line: a groove with a 45 deg gable
    ceiling, open at the rear, closed just past the bump. A tooth is left standing in it: its
    front is a V notch that takes the bump's nose, its rear a 45 deg ramp."""
    hw, gd, tl = ST["groove_width"] / 2, ST["groove_depth"], ST["tooth_length"]
    sec = Polygon((-hw, -1), (hw, -1), (hw, gd), (0, gd + hw), (-hw, gd), align=None)
    y_end = BUMP_END + ST["groove_past_bump"]
    g = extrude(Plane.XZ.offset(-(y_back - 1)) * Pos(xc, 0) * sec, -(y_end - y_back + 1))
    e = 0.1
    plan = Polygon((-hw - e, y_tooth - tl), (hw + e, y_tooth - tl), (hw + e, y_tooth + hw + e), (0, y_tooth),
                   (-hw - e, y_tooth + hw + e), align=None)
    tooth = Pos(xc, 0, -1) * extrude(plan, gd + hw + 2)
    top = gd + hw + 1
    ramp = Polygon((y_tooth - tl + e, -e), (y_tooth - tl + e, top), (y_tooth - tl - top, top), align=None)
    tooth += extrude(Plane.YZ.offset(xc - hw - e) * ramp, 2 * (hw + e), dir=(1, 0, 0))
    return solid(g - tooth)


def drawer():
    """The drawer, closed."""
    d = body()
    xm = (x0 + x1) / 2
    r = DR["corner_radius"]                         # the front plate's top corners, cut along the whole drawer
    L = D - y_back + 2
    for xc, sx in ((x0 + r, -1), (x1 - r, 1)):
        blk = Pos(xc + sx * (r + 1) / 2, y_back - 1 + L / 2, HT - r + (r + 1) / 2) * Box(r + 1, L, r + 1)
        arc = Pos(xc, y_back - 1 + L / 2, HT - r) * Rot(90, 0, 0) * Cylinder(r, L + 2)
        d = solid(d - (blk - arc))
    d = solid(d - Pos(xm, D, HT - PT["below_top"]) * pull_face_cut(PT, DR["front_thickness"]))
    scoop_bottom = HT - PT["below_top"] - PT["height"]
    lab, lab_top = label_holder(xm)
    if scoop_bottom < lab_top + LB["height"] + 0.5:  # no room to drop a label in under the scoop: holder beside it
        lab, lab_top = label_holder(xm - PT["width"] / 2 - 8.0 - (LB["width"] / 2 + LB["side_clearance"] + LB["rail"]))
    d = solid(d + lab)
    c = DR["bed_chamfer"]                           # 45 deg on the outside bottom edges
    for xa, sx in ((x0, 1), (x1, -1)):
        tri = Polygon((xa - sx, -1), (xa + sx * c, -0.001), (xa, c), (xa - sx, c), align=None)
        d -= extrude(Plane.XZ.offset(-(y_back - 1)) * tri, -(D - y_back + 2))
    for ya, sy, c in ((y_back, 1, c), (D, -1, min(c, LB["bottom_clear"]))):   # the front one stops under the label holder's rail
        tri = Polygon((ya - sy, -1), (ya + sy * c, -0.001), (ya, c), (ya - sy, c), align=None)
        d -= extrude(Plane.YZ.offset(x0 - 1) * tri, x1 - x0 + 2, dir=(1, 0, 0))
    for xc in RIDGES:
        d -= stop_groove(xc)
    d = solid(d)
    d.label = "drawer"
    return d


def bump(xc):
    """Stop bump on the bay floor: a 90 deg V nose toward the back, a 45 deg ramp toward the front."""
    hw, h, L = ST["bump_width"] / 2, ST["bump_height"], ST["bump_length"]
    plan = Polygon((0, y_bump), (hw, y_bump + hw), (hw, BUMP_END), (-hw, BUMP_END), (-hw, y_bump + hw), align=None)
    side = Polygon((y_bump - 1, -0.5), (y_bump - 1, h), (y_bump + L, h), (BUMP_END, 0), (BUMP_END, -0.5), align=None)
    return (Pos(xc, 0, -0.5) * extrude(plan, h + 0.5)) & extrude(Plane.YZ.offset(xc - hw - 1) * side, 2 * hw + 2, dir=(1, 0, 0))


def bay(slab=1.6):
    """Stand-in for one bay of the case: back plate, side walls, floor with the bumps, roof with its front relief."""
    s = BAY["side"]
    b = box(0, 0, -slab, W, D, BAY_H + slab) - box(s, PLATE_T, 0, W - s, D + 1, BAY_H)
    rh, rl = BAY["roof_relief_height"], BAY["roof_relief_length"]
    rel = Polygon((D - rl, BAY_H - 0.001), (D + 0.001, BAY_H - 0.001), (D + 0.001, BAY_H + rh), align=None)
    b -= extrude(Plane.YZ.offset(s) * rel, W - 2 * s, dir=(1, 0, 0))
    for xc in RIDGES:
        b += bump(xc)
    b = solid(b)
    b.label = "bay"
    return b


def bin_standin(units, lip=True):
    """Envelope of a 1 x 1 Gridfinity bin `units` tall standing in a pocket (spec foot, then a plain block)."""
    a, c0, c1, st = GF["pitch"] - GF["bin_clearance"], 0.8, 2.15, 1.8
    sq = lambda w, r, z: Pos(0, 0, z) * RectangleRounded(w, w, r)
    a0 = a - 2 * (c0 + c1)
    foot = loft([sq(a0, 0.8, 0), sq(a0 + 2 * c0, 1.6, c0)]) + Pos(0, 0, c0 - 0.001) * extrude(RectangleRounded(a0 + 2 * c0, a0 + 2 * c0, 1.6), st + 0.002) \
        + loft([sq(a0 + 2 * c0, 1.6, c0 + st), sq(a, 3.75, c0 + st + c1)])
    top = units * GF["height_unit"] + (GF["lip"] if lip else 0)
    return solid(foot + Pos(0, 0, c0 + st + c1 - 0.001) * extrude(RectangleRounded(a, a, 3.75), top - (c0 + st + c1) + 0.001))


def overlap(a, b):
    """Volume shared by a and b, solid by solid."""
    v = 0.0
    for sa in a.solids():
        for sb in b.solids():
            r = sa & sb
            v += sum(s.volume for s in (r if isinstance(r, (list, ShapeList)) else [r]) if s is not None)
    return v


def moved(s, travel, lift_deg=0.0):
    """The drawer (or anything riding in it) pulled out by `travel`, its front lifted about its rear bottom edge."""
    return Pos(0, y_back + travel, 0) * Rot(lift_deg, 0, 0) * Pos(0, -y_back, 0) * s


def bad_faces(part, limit=45.0):
    """Faces of a print-orientation part that face down flatter than `limit` degrees from
    vertical and are not on the bed: (deg from vertical, area, point)."""
    lim = -math.cos(math.radians(limit)) - 1e-3
    out = []
    for f in part.faces():
        worst, where = 1.0, None
        for u in (0.1, 0.5, 0.9):
            for w in (0.1, 0.5, 0.9):
                n, p = f.normal_at(u, w), f.position_at(u, w)
                if p.Z > 0.05 and n.Z < worst:
                    worst, where = n.Z, p
        if worst < lim:
            out.append((round(90 - math.degrees(math.acos(min(1, -worst))), 1), round(f.area, 2), where))
    return out


if __name__ == "__main__":
    lines = []

    def log(s):
        lines.append(s)
        print(s, flush=True)

    d, by = drawer(), bay()
    bb = d.bounding_box()
    log(f"{NAME}: drawer {bb.size.X:.2f} x {bb.size.Y:.2f} x {bb.size.Z:.2f} mm, volume {d.volume / 1000:.1f} cm3, solids {len(d.solids())}, valid {d.is_valid}")
    log(f"case {W:.1f} wide x {D:.1f} deep; bay {BAY_H:.2f} tall; drawer {HT:.2f} tall, {x1 - x0:.2f} wide, inside {GX:.0f} x {GY:.0f}; "
        f"travel {TRAVEL:.1f} ({TRAVEL / (D - y_back) * 100:.0f} %), {ST['inside']} stays in; tooth {y_tooth - y_back:.1f} from the rear")
    # the tallest bins this drawer takes, as stand-ins in the back row (under the roof at the stop)
    room = BAY_H - DR["floor_skin"]
    u_lip = int((room - GF["lip"] - 0.3) // GF["height_unit"])
    u_no = int((room - 0.3) // GF["height_unit"])
    log(f"bins: {u_lip}U with lip ({u_lip * 7 + 4.4:.1f}) or {u_no}U without ({u_no * 7}) under a roof {room:.2f} above the pocket floor")
    b1 = bin_standin(u_lip) if u_lip * 7 + 4.4 >= u_no * 7 else bin_standin(u_no, lip=False)   # the taller of the two
    back_row = [Pos(gx0 + (i + 0.5) * GF["pitch"], gy0 + 0.5 * GF["pitch"], DR["floor_skin"]) * b1 for i in range(GF["across"])]
    log(f"bin in a pocket: overlap with the drawer {overlap(back_row[0], d):.3f} mm3, standing on the pocket floor")
    load = Compound(children=[d, *back_row])
    log("sliding, level (travel: mm3): " + ", ".join(f"{t:.0f}: {overlap(by, moved(load, t)):.3f}" for t in (0, 40, 90, 140, TRAVEL - 0.05)))
    log("past the stop, level (mm past: mm3): " + ", ".join(f"{e}: {overlap(by, moved(d, TRAVEL + e)):.3f}" for e in (0.2, 0.5, 1.0)))
    for ang in (1.8, 2.0, 2.2, 2.5):
        log(f"front lifted {ang} deg (front edge up {math.sin(math.radians(ang)) * (D - y_back):.1f}), pulled on (mm past the stop: mm3): " + ", ".join(
            f"{e}: {overlap(by, moved(load, TRAVEL + e, ang)):.3f}" for e in (-1, 0, 2, 4, 6, 9, 12, 20, 40)))
    tip = math.degrees(math.atan(DR["top_gap"] / ST["inside"]))
    log(f"open and tipped nose-down {tip:.2f} deg about the front edge (rear top on the roof): pulling 0.3 further overlaps "
        f"{overlap(by, Pos(0, D, 0) * Rot(-tip, 0, 0) * Pos(0, -D, 0) * moved(d, TRAVEL + 0.3)):.3f} mm3 (the stop still holds if > 0)")
    dp = Pos(-(x0 + x1) / 2, -(y_back + D) / 2, 0) * d
    bad = bad_faces(Rot(0, 0, 180) * dp)
    log(f"drawer upright on its floor: overhangs flatter than 45 deg: {len(bad)}")
    for q in sorted(bad, key=lambda t: -t[1])[:10]:
        log(f"    {q[0]:.1f} deg from vertical, area {q[1]} mm2, at ({q[2].X:.1f}, {q[2].Y:.1f}, {q[2].Z:.1f})")
    for sub in ("step",):
        (HERE / sub).mkdir(parents=True, exist_ok=True)
    export_step(d, str(HERE / "step" / f"{NAME}.step"))
    export_step(Compound(children=[by, moved(load, TRAVEL)]), str(HERE / "step" / f"{NAME}_at_stop_in_test_bay.step"))
    (HERE / "report.txt").write_text("\n".join(lines) + "\n")
