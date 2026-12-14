# Omniwall deep Gridfinity drawer: a case with one drawer (a sleeve) or several
# on fixed shelves (a cabinet), and a drawer for each bay. The drawers do not
# tilt; a Gridfinity baseplate is moulded into each drawer floor. Hook pockets
# come from ../hook_geometry.py and ../panel.yaml, the scoop pull, its pins and
# the label holder from ../arc-drawer. Run it from this folder with a plain
# build123d Python:
#     uv run --no-project --python 3.12 --with build123d --with pyyaml python build.py <size folder>
# params.yaml here holds the shared values; each size is a folder (such as
# 1-1-2-2) whose params.yaml sets unit.bays, the drawers from the top down, and
# overrides anything else section by section, key by key.
# It writes the size folder's step/ (the assembly), print/ (STEP and STL per
# part, one all-parts 3MF), test-prints/ (the stop test) and report.txt, and
# leaves the closed assembly in `result`.
# Case coordinates: x across from the left outer face, y out from the panel
# face (the case's back face at y = 0), z up from the case's bottom edge.
# A drawer is built with z up from its own bay's floor and moved up to it.
import copy
import math
import sys
from pathlib import Path

import yaml
from build123d import *  # noqa: F403

SRC = Path(__file__).resolve().parent                # this folder: the shared params.yaml
ROOT = SRC.parent
if len(sys.argv) < 2:
    sys.exit("usage: build.py <size folder>, one of: " + ", ".join(sorted(p.parent.name for p in SRC.glob("*/params.yaml"))))
HERE = SRC / sys.argv[1]                             # size folder: its params and outputs
P = yaml.safe_load((SRC / "params.yaml").read_text(encoding="utf-8"))
for k, v in yaml.safe_load((HERE / "params.yaml").read_text(encoding="utf-8")).items():
    if isinstance(v, dict) and isinstance(P.get(k), dict):
        P[k].update(v)
    else:
        P[k] = v
ARC = yaml.safe_load((ROOT / "arc-drawer" / "params.yaml").read_text(encoding="utf-8"))   # housing pocket, hull slot, scoop pull, snap pins, label holder
panel = yaml.safe_load((ROOT / "panel.yaml").read_text(encoding="utf-8"))
exec((ROOT / "hook_geometry.py").read_text(encoding="utf-8"))
exec((ROOT.parent / "bambu" / "bambu_project.py").read_text(encoding="utf-8"))
TEMPLATE = ROOT.parent / "bambu" / "project_settings.config"   # printer, filament, process as saved from Bambu Studio
exec((ROOT / "arc-drawer" / "handle_geometry.py").read_text(encoding="utf-8"))

_export_step = export_step


def export_step(shape, path):
    """STEP without pcurves (the curves' copies in each face's own coordinates, which a reader
    works out again): a case with hexagon side walls is 6.5 MB this way instead of 18.
    build123d 0.13 refuses to write some labelled shapes to STEP; retry as a plain solid."""
    try:
        return _export_step(shape, path, write_pcurves=False)
    except RuntimeError:
        return _export_step(Solid(shape.wrapped), path, write_pcurves=False)


U, GF, BAY, DR, ST, FT = (P[k] for k in ("unit", "gridfinity", "bay", "drawer", "stop", "fit_test"))
HS = ARC["housing"]                                  # the arc drawer housing's print-tested pocket, back plate and hull slot (it prints on its back too)
assert DR["handle"] in ("scoop", "u"), f"drawer.handle {DR['handle']}: scoop or u"
if DR["handle"] == "u":                              # the curved U handle on a flat front, on the arc drawer plate handle's pins and sockets
    PT = {**ARC["handle"], **P["u_handle"], "kind": "u_handle"}
    PT.update(width=2 * PT["boss_x"] + PT["thick"], height=PT["boss_height"])
else:
    PT = {**ARC["handle"], **ARC["scoop_pins"]}      # the arc drawer's scoop on snap pins, its back plate in a recess
PULL = "handle" if DR["handle"] == "u" else "scoop"  # what the pull is called in names and in the report
LB = ARC["label"]
pitch = panel["pitch"]
hook = panel["bridge_hook"]
dm = copy.deepcopy(panel["dovetail_mount"])
dv, pk = dm["dovetail"], dm["pocket"]
pk["spine_clearance"] = HS["pocket"]["spine_clearance"]
pk["flank_gap"] = HS["pocket"]["flank_gap"]
pk["ridge"]["height"] = HS["pocket"]["ridge_height"]

BAYS_ROWS = [int(r) for r in U["bays"]]              # drawer heights in panel rows, from the top down
assert BAYS_ROWS and all(1 <= r <= 3 for r in BAYS_ROWS), f"bays {U['bays']}: each drawer is 1 to 3 rows tall"
ROWS = sum(BAYS_ROWS)                                # the case's height in panel rows
assert ROWS <= U["max_rows"], f"bays {U['bays']}: {ROWS} rows, over the {U['max_rows']} this builder goes to"
NAME = U["file_prefix"]                              # start of every output file name
W = U["cells"] * pitch - U["gap"]                    # case width
H = ROWS * pitch - U["gap"]                          # case height
edge = U["gap"] / 2                                  # the case's inset from its nominal cells on every side

# Hook pockets, as the arc drawer housing's.
hook_z0 = (pitch - panel["slot"]["length"] / 2) - hook["bar_bottom"] - edge
hook_cols = pocket_columns(U["cells"], pitch, edge, U.get("channels"))
hook_rows = [hook_z0 + r * pitch for r in range(ROWS)]
HH = hook["height"]
# The case hangs on Slot hook 2Us (Zeid, 2026-12-13: "we should be relying on the 2u hook, not the 1u").
# 1 row: too short for a 2U (it is 2 rows tall), a 1U in a channel. 2 rows: one channel, a 2U in it.
# From 3 rows: seats the hooks go into from the back (segmented), with windows a 2U's head fits:
# the top row, and from 5 rows the last row but one, so a second 2U fills the bottom two rows;
# at 4 rows the second seat is the bottom row, which has room for a Slot hook 1U only.
# unit.channel_rows lists the heights that get one channel down each column instead (the case is
# lifted its own height and slid down over a 2U in every two rows; it rests on the top one).
# unit.hook_rows picks 1U seats by hand instead (the other parts' rule, no room for a 2U's head).
CHANNEL = ROWS in U["channel_rows"]
if U.get("hook_rows"):
    SEAT_R = seat_rows(dm, ROWS, U["hook_rows"])     # rows with a seat, from the bottom
    SEGMENTED, LONG_HEAD = len(SEAT_R) > 1, 0.0
elif ROWS >= dm["segmented"]["min_rows"] and not CHANNEL:
    SEAT_R, SEGMENTED, LONG_HEAD = seat_rows_2u(dm, ROWS), True, pitch
else:
    SEAT_R, SEGMENTED, LONG_HEAD = [ROWS - 1], False, 0.0
TAKES_2U = LONG_HEAD > 0 or (not SEGMENTED and ROWS % 2 == 0)   # in a channel the 2Us stack, so an even height
HOOK_KIND = P.get("hook_parts") or ("slot_hook_2u" if TAKES_2U else "slot_hook_1u")   # the hooks it is checked on (and printed with, when hook_parts names one)
assert HOOK_KIND != "slot_hook_2u" or TAKES_2U, \
    f"{ROWS} row{'s' * (ROWS > 1)} with hook rows {U.get('hook_rows')}: a Slot hook 2U is 2 rows tall and does not fit; set hook_parts to slot_hook_1u"
seats = [hook_z0 + r * pitch + HH + pk["top_clearance"] for r in SEAT_R]   # hook tops, the top one first
seat_z = seats[0]
cx = dv["block_width"] / 2
hh = dv["head_width"] / 2 + pk["side_clearance"]     # half width of the pocket's head slot
bw = dv["block_width"] / 2 + pk["side_clearance"]    # half width of the spine channel
yb = dv["block_depth"] + pk["spine_clearance"]       # back of the lips
yf = dv["block_depth"] + dv["depth"] + pk["depth_clearance"]   # pocket floor (at its edges)
PLATE_T = yf + hh + HS["back_front_wall"]            # back plate: the pocket floor's gable rises hh at its centre

# Bays, from the bottom up: (floor z, height, rows). A sleeve keeps a thicker roof
# and floor; in a cabinet every bay is rows x pitch - cut and what is left over
# after the shelves is split between the roof and the floor.
N = len(BAYS_ROWS)
SHELF = BAY["shelf"]
if N == 1:
    SLAB = BAY["sleeve_wall"]
    bay_h = lambda rows: H - 2 * SLAB
else:
    bay_h = lambda rows: rows * pitch - BAY["cut"]
    SLAB = (H - sum(bay_h(r) for r in BAYS_ROWS) - (N - 1) * SHELF) / 2
assert SLAB >= 1.2, f"roof and floor {SLAB:.2f}: too thin"
BAYS, _z = [], SLAB
for rows in reversed(BAYS_ROWS):
    BAYS.append((_z, bay_h(rows), rows))
    _z += bay_h(rows) + SHELF
assert abs(_z - SHELF + SLAB - H) < 1e-6
KINDS = sorted({(rows, bh) for _, bh, rows in BAYS})  # the different drawers: (rows, bay height)

# Gridfinity units across: as many as fit between the thinnest side walls, unless
# params.yaml names a count. Spare width goes into the case's side walls.
ACROSS = GF["across"] or int((W - 2 * (BAY["side"] + DR["side_clearance"] + DR["wall"]) + 1e-6) // GF["pitch"])
assert ACROSS >= 2, f"{U['cells']} cells: no room for 2 Gridfinity units across"
SIDE = (W - ACROSS * GF["pitch"]) / 2 - DR["side_clearance"] - DR["wall"]   # case side wall
assert SIDE >= BAY["side"] - 1e-6, f"{ACROSS} Gridfinity units leave {SIDE:.2f} side walls on {U['cells']} cells, under {BAY['side']}"
x0, x1 = SIDE + DR["side_clearance"], W - SIDE - DR["side_clearance"]
y_back = PLATE_T + BAY["back_clearance"]             # closed drawer's rear face
FLAT = DR["floor"] == "flat"                         # a flat drawer floor in place of the moulded baseplate (Zeid, 2026-12-13)
assert DR["floor"] in ("gridfinity", "flat"), f"drawer.floor {DR['floor']}: gridfinity or flat"
gx0, gy0 = x0 + DR["wall"], y_back + DR["rear_wall"]  # grid origin (rear left corner)
# Depth (Zeid, 2026-12-14: "control the depth by # of grid finity squares or by mm"): gridfinity.deep
# squares, or unit.depth, the furthest the case may reach from the panel in mm. A Gridfinity floor
# takes as many squares as fit in that and the case ends where they end, so nothing is spare; a
# flat floor makes the case exactly that deep.
ENDS = gy0 + DR["front_thickness"]                   # what the case is deeper than the drawer's inside: back plate, gap, rear wall, front plate
if U.get("depth") and FLAT:
    GY = float(U["depth"]) - ENDS
elif U.get("depth"):
    GY = int((float(U["depth"]) - ENDS + 1e-6) // GF["pitch"]) * GF["pitch"]
else:
    GY = GF["deep"] * GF["pitch"]
DEEP = GY / GF["pitch"]                              # Gridfinity squares from back to front (a whole number unless the floor is flat)
GX = ACROSS * GF["pitch"]
y_plate = gy0 + GY                                   # back of the front plate
D = y_plate + DR["front_thickness"]                  # case depth = drawer front face, closed
assert GY >= U["min_deep"] * GF["pitch"] - 1e-6, f"depth {D:.1f}: the drawer needs {U['min_deep']} Gridfinity squares of depth ({U['min_deep'] * GF['pitch'] + ENDS:.1f} mm) for its stop and its travel"
assert D <= U["max_depth"] + 1e-6, f"depth {D:.1f}: over {U['max_depth']}, the tallest the printer builds (the case prints on its back)"
PROF = GF["bottom_chamfer"] + GF["straight"] + GF["top_chamfer"] - GF["ridge_flat"] / 2   # baseplate profile height
# Top of the drawer floor: the baseplate's ridge tops, or a flat floor just thick enough for the
# stop grooves under it (groove, its 45 deg gable, then the floor skin). Width, depth and the
# grooves stay the same either way, so both kinds of drawer fit the same case.
z_grid = DR["floor_skin"] + (ST["groove_depth"] + ST["groove_width"] / 2 if FLAT else PROF)
TRAVEL = D - y_back - ST["inside"]                   # pull to the stop
assert abs((x1 - x0) - (GX + 2 * DR["wall"])) < 1e-6, "the grid must fill the drawer from wall to wall"


def solid(s):
    """One shape from whatever the algebra returned."""
    if isinstance(s, ShapeList):
        return s[0] if len(s) == 1 else Compound(list(s))
    return s


def box(xa, ya, za, xb, yb, zb):
    return Pos(xa, ya, za) * Box(xb - xa, yb - ya, zb - za, align=Align.MIN)


def grid_pocket():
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


_FLOOR = []


def floor_block():
    """The bottom of every drawer up to the ridge tops (or the flat floor's top), built once: floor
    skin, baseplate pockets unless the floor is flat, the stop grooves with their teeth and the
    45 deg bed chamfers."""
    if _FLOOR:
        return _FLOOR[0]
    b = box(x0, y_back, 0, x1, D, z_grid)
    pkt = None if FLAT else grid_pocket()
    for i in range(ACROSS if pkt else 0):
        for j in range(round(DEEP)):
            b -= Pos(gx0 + (i + 0.5) * GF["pitch"], gy0 + (j + 0.5) * GF["pitch"], DR["floor_skin"]) * pkt
    c = DR["bed_chamfer"]                           # 45 deg on the outside bottom edges
    for xa, sx in ((x0, 1), (x1, -1)):
        tri = Polygon((xa - sx, -1), (xa + sx * c, -0.001), (xa, c), (xa - sx, c), align=None)
        b -= extrude(Plane.XZ.offset(-(y_back - 1)) * tri, -(D - y_back + 2))
    for ya, sy, c in ((y_back, 1, c), (D, -1, min(c, LB["bottom_clear"]))):   # the front one stops under the label holder's rail
        tri = Polygon((ya - sy, -1), (ya + sy * c, -0.001), (ya, c), (ya - sy, c), align=None)
        b -= extrude(Plane.YZ.offset(x0 - 1) * tri, x1 - x0 + 2, dir=(1, 0, 0))
    for xc in RIDGES:
        b -= stop_groove(xc)
    _FLOOR.append(solid(b))
    return _FLOOR[0]


def body(ht):
    """A drawer `ht` tall: the floor block, the walls and the front plate."""
    e = 0.01
    b = box(x0, y_back, z_grid - e, x1, D, ht) - box(gx0, gy0, z_grid - 2 * e, gx0 + GX, y_plate, ht + 1)
    # side walls lower than the roof in front of the full-height rear part, with a 45 deg step down
    wd, yr = DR["wall_drop"], y_back + DR["rear_wall"] + DR["rear_full"]
    cut = Polygon((yr, ht), (yr + wd, ht - wd), (y_plate, ht - wd), (y_plate, ht + 1), (yr, ht + 1), align=None)
    b -= extrude(Plane.YZ.offset(x0 - 1) * cut, x1 - x0 + 2, dir=(1, 0, 0))
    return solid(floor_block() + b)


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


RIDGES = [gx0 + i * GF["pitch"] for i in range(1, ACROSS)]     # inner ridge lines: a stop groove under each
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


LB_GAP = 8.0                                         # the pull's side to a label holder beside it
NO_LABEL = []                                        # drawer heights whose front has no room for a label holder


def drawer(ht):
    """A drawer `ht` tall, closed, z up from its bay floor: (drawer, scoop in place, its two pins in place)."""
    d = body(ht)
    xm = (x0 + x1) / 2
    r = DR["corner_radius"]                         # the front plate's top corners, cut along the whole drawer
    L = D - y_back + 2
    for xc, sx in ((x0 + r, -1), (x1 - r, 1)):
        blk = Pos(xc + sx * (r + 1) / 2, y_back - 1 + L / 2, ht - r + (r + 1) / 2) * Box(r + 1, L, r + 1)
        arc = Pos(xc, y_back - 1 + L / 2, ht - r) * Rot(90, 0, 0) * Cylinder(r, L + 2)
        d = solid(d - (blk - arc))
    zh = ht - PT["below_top"]                       # the scoop's top
    d = solid(d - Pos(xm, D, zh) * pull_face_cut(PT, DR["front_thickness"]))
    scoop_bottom = zh - PT["height"]
    lab, lab_top = label_holder(xm)
    if scoop_bottom < lab_top + LB["height"] + 0.5:  # no room to drop a label in under the scoop: holder beside it
        half = LB["width"] / 2 + LB["side_clearance"] + LB["rail"]
        xl = xm - PT["width"] / 2 - LB_GAP - half
        lab = label_holder(xl)[0] if xl - half >= x0 + 1.0 else None   # a narrow front has no room beside the scoop either
        if lab is None and f"{ht:.2f}" not in NO_LABEL:
            NO_LABEL.append(f"{ht:.2f}")
    if lab is not None:
        d = solid(d + lab)
    d.label = "drawer"
    sc = Pos(xm, D, zh) * pull_part(PT)
    sc.label = PULL
    pin = handle_pin(PT, DR["front_thickness"] - PT.get("recess", 0), PT["barb"])
    pins = [Pos(xm + sx * PT["boss_x"], D - DR["front_thickness"], zh - PT["socket_down"]) * Rot(0, 90, 0) * pin for sx in (-1, 1)]
    return d, sc, pins


def bump(xc):
    """Stop bump on the bay floor: a 90 deg V nose toward the back, a 45 deg ramp toward the front."""
    hw, h, L = ST["bump_width"] / 2, ST["bump_height"], ST["bump_length"]
    plan = Polygon((0, y_bump), (hw, y_bump + hw), (hw, BUMP_END), (-hw, BUMP_END), (-hw, y_bump + hw), align=None)
    side = Polygon((y_bump - 1, -0.5), (y_bump - 1, h), (y_bump + L, h), (BUMP_END, 0), (BUMP_END, -0.5), align=None)
    return (Pos(xc, 0, -0.5) * extrude(plan, h + 0.5)) & extrude(Plane.YZ.offset(xc - hw - 1) * side, 2 * hw + 2, dir=(1, 0, 0))


def pocket(xc):
    """Pocket for one hook column, as the arc drawer housing's (the case prints on its back
    too): up to 2 rows one channel open at the bottom, seated on the top hook, with a ridge
    pair at every row and 45 deg gables on the spine channel and the pocket floor; from
    3 rows seats the hooks go into from the back (segmented), their windows one pitch
    longer for a Slot hook 2U's head (SEAT_R above)."""
    if SEGMENTED:
        return Pos(xc - cx, 0, 0) * segmented_pocket_void(dm, seats, back=True, z_bottom=0.0, long_head=LONG_HEAD)
    zl = -(seat_z - HH) - 1
    zt = HH + pk["top_clearance"]
    v = pocket_void(dm, HH, 0.0, zl)
    r = pk["ridge"]
    y_ridge_end = dv["block_depth"] + dv["depth"] - dv["notch"]["front_land"] - r["front_gap"]
    for k in range(1, SEAT_R[0] + 1 if HS["ridges_every_row"] else 1):
        zc = zt - r["below_top"] - k * pitch
        for x_face, inward in ((cx + hh, -1), (cx - hh, 1)):
            v = v - v_groove_prism(x_face, inward, zc, yb, y_ridge_end, r["height"], r["flank_angle"], r["tip_radius"])
    e = 0.02   # gables start a hair wider than the channel, so no flat strip is left at the corners
    chan = Polygon((cx - bw - e, yb), (cx + bw + e, yb), (cx, yb + bw + e), align=None)
    floor = Polygon((cx - hh - e, yf), (cx + hh + e, yf), (cx, yf + hh + e), align=None)
    v = v + Pos(0, 0, zl) * extrude(chan, zt + pk.get("tooth_notch", 0.0) - zl) + Pos(0, 0, zl) * extrude(floor, zt - zl)
    return Pos(xc - cx, 0, seat_z - HH) * solid(v)


def hull_slot(pockets):
    """The arc drawer housing's hull slot (Zeid, 2026-10-27): an empty 0.4 slot just inside
    all four outer walls where the back plate ends, so the plate's solid top layers do not
    show as a line round the outside. It breaks round any pocket it would cut into."""
    sl = HS["hull_slot"]
    a, w = sl["inset"], sl["width"]
    ya, yz = PLATE_T - sl["below_plate"], PLATE_T + sl["past_plate"]
    ring = Pos(a, ya, a) * Box(W - 2 * a, yz - ya, H - 2 * a, align=Align.MIN)
    ring = ring - Pos(a + w, ya - 1, a + w) * Box(W - 2 * (a + w), yz - ya + 2, H - 2 * (a + w), align=Align.MIN)
    for pv in pockets:
        pb = pv.bounding_box()
        if pb.max.Y + sl["pocket_margin"] <= ya:     # the slot starts above the pocket
            continue
        ring = ring - Pos(pb.min.X - sl["pocket_margin"], ya - 1, -1) * Box(pb.size.X + 2 * sl["pocket_margin"], yz - ya + 2, a + w + sl["pocket_margin"] + 1, align=Align.MIN)
    return ring


def hex_cells(y0, y1, z0, z1, a, rib):
    """Centres (y, z) of hexagons `a` across their flats, `rib` apart, filling the box y0..y1,
    z0..z1 as a honeycomb centred in it. Flats face -y and +y: printed on its back the case
    grows along y, so every hexagon has upright sides, 30 deg slopes and one short bridge."""
    py, r = a + rib, a / math.sqrt(3)
    pz = py * math.sqrt(3) / 2
    if z1 - z0 < 2 * r or y1 - y0 < a:
        return []
    nz, ny = int((z1 - z0 - 2 * r) // pz) + 1, int((y1 - y0 - a) // py) + 1
    zc0 = (z0 + z1) / 2 - (nz - 1) * pz / 2
    out = []
    for i in range(nz):
        n = ny - (i % 2)
        yc0 = (y0 + y1) / 2 - (n - 1) * py / 2
        out += [(yc0 + j * py, zc0 + i * pz) for j in range(n)]
    return out


SD = P["sides"]
assert SD["pattern"] in ("none", "bays", "whole"), f"sides.pattern {SD['pattern']}: none, bays or whole"
HEX_A = SD["hex_whole"] if SD["pattern"] == "whole" else SD["hex"]
HEX_CELLS = []                                       # hexagon centres (y, z) on each side wall
if SD["pattern"] == "bays":
    for _zb, _bh, _ in BAYS:
        HEX_CELLS += hex_cells(PLATE_T + SD["edge_depth"], D - SD["edge_depth"], _zb + SD["edge_bay"], _zb + _bh - SD["edge_bay"], HEX_A, SD["rib"])
elif SD["pattern"] == "whole":
    HEX_CELLS = hex_cells(PLATE_T + SD["edge_depth"], D - SD["edge_depth"], SD["edge_whole"], H - SD["edge_whole"], HEX_A, SD["rib_whole"])


def side_hexagons():
    """The hexagon cut-outs of both side walls as prisms, through the wall thickness only
    (a shelf behind a hexagon of pattern whole keeps its end)."""
    r = HEX_A / math.sqrt(3)
    unit = Polygon(*[(r * math.cos(math.radians(90 + 60 * k)), r * math.sin(math.radians(90 + 60 * k))) for k in range(6)], align=None)
    one = extrude(Plane.YZ.offset(-1) * unit, SIDE + 1, dir=(1, 0, 0))      # x -1 .. SIDE, centred on y = z = 0
    left = [Pos(0, y, z) * one for y, z in HEX_CELLS]
    return left + [Pos(W - SIDE + 1, y, z) * one for y, z in HEX_CELLS]


def case_body():
    """The case before its side walls' hexagons are cut: back plate with the hook pockets, side
    walls, roof, floor and a shelf between bays. Every bay floor carries the stop bumps; every
    bay ceiling rises toward its front edge."""
    s = SIDE
    b = Box(W, D, H, align=Align.MIN)
    rh, rl = BAY["roof_relief_height"], BAY["roof_relief_length"]
    for zb, bh, _ in BAYS:
        b -= box(s, PLATE_T, zb, W - s, D + 1, zb + bh)
        rel = Polygon((D - rl, zb + bh - 0.001), (D + 0.001, zb + bh - 0.001), (D + 0.001, zb + bh + rh), align=None)
        b -= extrude(Plane.YZ.offset(s) * rel, W - 2 * s, dir=(1, 0, 0))
    for zb, _, _ in BAYS:
        for xc in RIDGES:
            b += Pos(0, 0, zb) * bump(xc)
    pockets = [pocket(xc) for xc in hook_cols]
    for pv in pockets:
        b -= pv
    return solid(b - hull_slot(pockets))


def case(body):
    """The case as printed: case_body with the hexagons cut through its side walls."""
    b = body
    if HEX_CELLS:
        b = kept(("side hexagons", shape_sig(body), HEX_A, SIDE, W, tuple(HEX_CELLS)), lambda: solid(body.cut(*side_hexagons())), big=True)
    b = Pos(0, 0, 0) * b                             # a copy to label: the kept one stays as it is
    b.label = "case"
    return b


def hook_sets(kind=None):
    """[(hook kind, hook tops z)] down one column: hook_parts' kind (when params.yaml names
    one), else Slot hook 2Us (a Slot hook 1U on a 1-row case). One on each seat of a segmented
    case, where a seat on the bottom row takes a Slot hook 1U in place of a 2U (no room below
    it); in a channel one in every row, a 2U taking two."""
    kind = kind or HOOK_KIND
    if not SEGMENTED:
        return [(kind, hook_tops(kind, seats, [z + HH for z in hook_rows[:SEAT_R[0] + 1]]))]
    low = [z for r, z in zip(SEAT_R, seats) if r == 0 and kind == "slot_hook_2u"]
    return [(kind, [z for z in seats if z not in low])] + ([("slot_hook_1u", low)] if low else [])


def hooks(kind=None, cols=None):
    """Every hook of hook_sets in place (in the columns `cols`, else all of them)."""
    return [h for k, tops in hook_sets(kind) for h in placed_hooks(panel, ROOT, k, hook_cols if cols is None else cols, tops, cx)]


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
        if f.geom_type == GeomType.PLANE and f.normal_at().Z >= lim:   # a flat face has one normal: no need to sample it
            continue
        worst, where = 1.0, None
        for u in (0.1, 0.5, 0.9):
            for w in (0.1, 0.5, 0.9):
                n, p = f.normal_at(u, w), f.position_at(u, w)
                if p.Z > 0.05 and n.Z < worst:
                    worst, where = n.Z, p
        if worst < lim:
            out.append((round(90 - math.degrees(math.acos(min(1, -worst))), 1), round(f.area, 2), where))
    return out


def to_bed(s):
    bb = s.bounding_box()
    return Pos(-bb.center().X, -bb.center().Y, -bb.min.Z) * s


def faces_at_z(part, z, tol=0.05):
    return [f for f in part.faces() if abs(f.center().Z - z) < tol and abs(f.normal_at().Z) > 0.99]


def describe(part):
    """Logs the part's size and validity; returns its signature (see kept)."""
    bb, sig = part.bounding_box(), shape_sig(part)
    valid = kept(("valid", sig), lambda: part.is_valid)       # the case with its hexagons takes a quarter of a minute to check
    log(f"{part.label}: {bb.size.X:.2f} x {bb.size.Y:.2f} x {bb.size.Z:.2f} mm, volume {part.volume:.0f} mm3, "
        f"solids {len(part.solids())}, valid {valid}")
    return sig


lines = []


def log(s):
    lines.append(s)
    print(s, flush=True)


# ---------------------------------------------------------------- the case
# The checks below (hooks, sliding, the stop, lifting out) run against the case before its
# hexagons are cut. The hexagons only take material out of the side walls, where no hook or
# drawer reaches, so every overlap is the same; the shapes intersected are far simpler.
cb = case_body()
cb_sig = shape_sig(cb)
c = case(cb)
c_sig = describe(c)
log(f"bays from the top: {BAYS_ROWS} rows; case {W:.1f} wide x {H:.1f} tall x {D:.2f} deep; back plate {PLATE_T:.3f}; "
    + ("sleeve: " if N == 1 else f"cabinet: {N - 1} shelves of {SHELF}, ") + f"roof and floor {SLAB:.3f}; side walls {SIDE:g}")
log("bay floors z " + ", ".join(f"{zb:.3f} (+{bh:.2f}, {rows} row{'s' * (rows > 1)})" for zb, bh, rows in BAYS)
    + f"; hook columns {[round(x, 2) for x in hook_cols]}; "
    + (f"segmented, seats (hook tops) z {[round(z, 2) for z in seats]}" if SEGMENTED else f"hook bottoms {[round(z, 2) for z in hook_rows]}, seat z {seat_z:.2f}"))
for sz in seats:
    sf = [f for f in faces_at_z(c, sz) if f.normal_at().Z < 0]
    log(f"measured: pocket seats at z {sorted(round(f.center().Z, 3) for f in sf)} (expect {sz:.3f} x{len(hook_cols)}, either side of the tooth notch)")
hks = hooks()
for k, tops in hook_sets():
    hk = placed_hooks(panel, ROOT, k, hook_cols, tops, cx)
    in_case = kept(("hooks vs case", cb_sig, tuple(shape_sig(h) for h in hk)), lambda: sum(overlap(cb, h) for h in hk))
    log(f"hooks vs case: {in_case:.3f} mm3 total over {len(hk)} {HOOK_NAMES[k]}s"
        + (f" (seats on rows {[ROWS - r for r, z in zip(SEAT_R, seats) if z in tops]} from the top)" if SEGMENTED else "")
        + f" (ridges reach {pk['ridge']['height'] - pk['side_clearance']:.3f} past the hook flank into its {dv['notch']['depth']} notches: a small overlap is expected)")
if SEGMENTED:
    back = cb & Pos(hook_cols[0], (yf + 3) / 2, H / 2) * Box(20, yf + 3, H + 2)
    kinds = (["slot_hook_2u"] if LONG_HEAD else []) + ["slot_hook_1u", "bridge_hook_1u"]
    for l in segmented_lines(dm, back, [(HOOK_NAMES[k], hooks(k, hook_cols[:1])) for k in kinds]):
        log(l)

# ---------------------------------------------------------------- the drawers, one of each height
if U.get("depth") and not FLAT:                     # a limit in mm: whole squares only, so the case usually ends short of it
    log(f"depth limit {float(U['depth']):g}: {DEEP:g} squares fit, the case is {D:.2f} deep ({float(U['depth']) - D:.1f} to spare)")
log(f"drawers {x1 - x0:.2f} wide x {D - y_back:.2f} long, inside {GX:.0f} x {GY:.0f} ({ACROSS} x {DEEP:g} Gridfinity); "
    f"travel {TRAVEL:.1f} ({TRAVEL / (D - y_back) * 100:.0f} %), {ST['inside']} stays in; tooth {y_bump - TRAVEL - y_back:.1f} from the rear")
DRAWERS = {}                                         # (rows, bay height): (drawer, scoop, pins)
for rows, bh in KINDS:
    tag = f"{rows}-row drawer"
    ht = bh - DR["top_gap"]
    d, sc, pins = drawer(ht)
    d.label = tag
    d_sig = describe(d)
    DRAWERS[(rows, bh)] = (d, sc, pins)
    if f"{ht:.2f}" in NO_LABEL:
        log(f"{tag}: no label holder (the {PULL} takes the front's height and there is no room beside it on a {x1 - x0:.0f} mm front)")
    zb = next(z for z, h_, r_ in BAYS if (r_, h_) == (rows, bh))
    # the bay this drawer rides in: the case round it, without the pockets behind the back plate
    probe = solid(cb & box(-1, PLATE_T - 1, zb - 1.5, W + 1, D + 1, zb + bh + 1.5))
    # the tallest bins it takes, as stand-ins in the back row (still under the roof at the stop)
    room = bh - DR["floor_skin"]
    u_lip = int((room - GF["lip"] - 0.3) // GF["height_unit"])
    u_no = int((room - 0.3) // GF["height_unit"])
    b1 = bin_standin(u_lip) if u_lip * GF["height_unit"] + GF["lip"] >= u_no * GF["height_unit"] else bin_standin(u_no, lip=False)   # the taller of the two
    spots = [] if FLAT else [(gx0 + (i + 0.5) * GF["pitch"], gy0 + 0.5 * GF["pitch"], DR["floor_skin"]) for i in range(ACROSS)]
    back_row = [Pos(*q) * b1 for q in spots]
    tip = math.degrees(math.atan(DR["top_gap"] / ST["inside"]))
    at = lambda s_, t, a=0.0: Pos(0, 0, zb) * moved(s_, t, a)

    def ride():
        """The drawer in its bay: (a bin in a pocket against the drawer, sliding, pulled past the stop,
        tipped past the stop, {lift angle: worst overlap pulled out}), each an overlap in mm3."""
        load = Compound(children=[d, *back_row])
        in_pocket = overlap(back_row[0], d) if back_row else 0.0
        slide = [overlap(probe, at(load, t)) for t in (*(t for t in (0, 40, 90, 140, 190, 240, 290) if t < TRAVEL - 1), TRAVEL - 0.05)]   # every 50 or so up to the stop, whatever the depth
        past = [overlap(probe, at(d, TRAVEL + e)) for e in (0.2, 0.5, 1.0)]
        tipped = overlap(probe, Pos(0, 0, zb) * Pos(0, D, 0) * Rot(-tip, 0, 0) * Pos(0, -D, 0) * moved(d, TRAVEL + 0.3))
        lifts = {ang: max(overlap(probe, at(load, TRAVEL + e, ang)) for e in (-1, 0, 2, 4, 6, 9, 12, 20, 40)) for ang in ST["lift_check"]}
        return in_pocket, slide, past, tipped, lifts

    # kept between builds under everything it uses: the bay, the drawer, the bin, where they stand and how they are moved
    in_pocket, slide, past, tipped, lifts = kept(
        ("drawer in its bay", shape_sig(probe), d_sig, shape_sig(b1), tuple(spots), zb, y_back, D, TRAVEL, tip, tuple(ST["lift_check"])), ride)
    if FLAT:
        log(f"{tag}: {ht:.2f} tall in a {bh:.2f} bay; flat floor {z_grid:.2f} thick, {ht - z_grid - DR['wall_drop']:.2f} deep inside to the top of "
            f"the side walls, {bh - z_grid:.2f} from the floor to the roof")
    else:
        log(f"{tag}: {ht:.2f} tall in a {bh:.2f} bay; takes bins {u_lip}U with lip ({u_lip * GF['height_unit'] + GF['lip']:.1f}) or {u_no}U without ({u_no * GF['height_unit']:g}), "
            f"{room:.2f} from pocket floor to roof; a bin in a pocket overlaps the drawer {in_pocket:.3f} mm3")
    free = [a for a, v in lifts.items() if v < 0.01]
    log(f"{tag} {'empty' if FLAT else 'with the tallest bins in its back row'}, level, closed to the stop: worst overlap {max(slide):.3f} mm3")
    log(f"{tag} pulled level 0.2 to 1.0 past the stop: least overlap with the bumps {min(past):.3f} mm3; "
        f"tipped nose-down {tip:.2f} deg and pulled 0.3 past: {tipped:.3f} mm3 (the stop holds while these are over 0)")
    log(f"{tag} front lifted at the stop and pulled out (deg: worst mm3): " + ", ".join(f"{a}: {v:.3f}" for a, v in lifts.items())
        + (f"; comes out lifted {min(free)} to {max(free)} deg, the front edge up {math.sin(math.radians(min(free))) * (D - y_back):.1f} to "
           f"{math.sin(math.radians(max(free))) * (D - y_back):.1f} mm" if free else "; does not come out"))

# ---------------------------------------------------------------- everything in place
placed = []                                          # per bay from the top: (number, rows, drawer, scoop, pins) in case coordinates
for n, (zb, bh, rows) in enumerate(reversed(BAYS), 1):
    d, sc, pins = DRAWERS[(rows, bh)]
    up = Pos(0, 0, zb)
    placed.append((n, rows, up * d, up * sc, [up * q for q in pins]))
for a, b in zip(placed, placed[1:]):                 # a lifted drawer against the closed one above it
    n, rows, d, sc, pins = b
    zb = d.bounding_box().min.Z
    ang = max(ST["lift_check"][1:3])
    lifted = [Pos(0, 0, zb) * moved(Pos(0, 0, -zb) * d, TRAVEL + e, ang) for e in (0, 6, 20, 40)]
    above = Compound(children=[a[2], a[3]])
    log(f"drawer {n} lifted {ang} deg and pulled out under drawer {a[0]} (closed, with its {PULL} and label holder): worst overlap "
        f"{max(overlap(above, l_) for l_ in lifted):.3f} mm3")
stacked = [(a[0], b[0], overlap(a[3], b[3]), a[3].distance_to(b[3])) for a, b in zip(placed, placed[1:])]
if stacked:
    log(f"{PULL}s, one drawer over the next (overlap mm3, gap mm): " + ", ".join(f"{i} over {j}: {v:.3f}, {g:.1f}" for i, j, v, g in stacked))

# Wall load, as a rough sum (no measured hook strength yet): the pull on the top hook row
# with every drawer loaded, closed, and with the tallest drawer out at its stop.
LD = P["load"]
grams = lambda s_: s_.volume / 1000 * LD["density"] * LD["solid_share"]
per_row = round(LD["contents_per_unit"] * ACROSS * DEEP, 2)   # kg in a drawer per row of its height
arm = (ROWS - 1) * pitch + LD["top_arm"]             # top hooks above the case's bottom back edge, which it turns on
moment = grams(c) / 1000 * 9.81 * c.center().Y
worst_n = max(placed, key=lambda t: t[1])[0]
extra = 0.0
for n, rows, d, sc, pins in placed:
    kg = per_row * rows + grams(d) / 1000
    moment += kg * 9.81 * d.center().Y
    if n == worst_n:
        extra = kg * 9.81 * TRAVEL
top_hooks = len(hook_cols)
log(f"wall load (estimate, {per_row:g} kg of contents per row of drawer height): pull on each of the {top_hooks} top hooks "
    f"{moment / arm / top_hooks:.0f} N with every drawer closed, {(moment + extra) / arm / top_hooks:.0f} N with drawer {worst_n} open at its stop")

# Support arms under the case (../bracket): one per slot column, each on a Slot hook 2U in the
# two rows below, their flat tops just under the case's floor, reaching to behind its front.
SA = P["support_arms"]
N_ARMS = int(SA.get("count") or 0)
arms, arm_hooks, arm_p = [], [], None
if N_ARMS:
    BR = yaml.safe_load((ROOT / "bracket" / "params.yaml").read_text(encoding="utf-8"))
    exec((ROOT / "bracket" / "arm_geometry.py").read_text(encoding="utf-8"))
    BA = {**BR["arm"], "reach": round(D - SA["setback"], 3), "count": N_ARMS, **({"rows": SA["rows"]} if SA.get("rows") else {}),
          **({"style": SA["style"]} if SA.get("style") else {})}
    arm1, AF = kept(("support arm", repr(sorted(BA.items())), tuple(sorted(BR["pocket"].items()))),
                    lambda: arm_solid(panel, BA, BR["pocket"]))
    drop = AF["rows"] * pitch                         # the arm's bottom edge below the case's
    arm_cols = arm_columns(pocket_columns(U["cells"], pitch, edge), N_ARMS)
    arms = [Pos(xc, 0, -drop) * arm1 for xc in arm_cols]
    for a_ in arms:
        a_.label = "support arm"
    arm_hooks = placed_hooks(panel, ROOT, "slot_hook_2u", arm_cols, [AF["seat"] - drop], cx)
    arm_p = arm_print(arm1, AF)
    lever_a = arm_lever(panel, BA, LD["top_arm"])
    ab = arm1.bounding_box()
    log(f"support arm ({BA.get('style', 'solid')}): {ab.size.X:.2f} x {ab.size.Y:.2f} x {ab.size.Z:.2f} mm, volume {arm1.volume:.0f} mm3, solids {len(arm1.solids())}, valid {arm1.is_valid}; "
        f"hooks vs arm {overlap(arm1, Pos(0, 0, drop) * placed_hooks(panel, ROOT, 'slot_hook_2u', [0.0], [AF['seat'] - drop], cx)[0]):.3f} mm3")
    m_open = moment + extra
    sum_h2 = top_hooks * (drop + arm) ** 2 + N_ARMS * lever_a ** 2
    log(f"support arms: {N_ARMS} under the case in the slot columns x {[round(x, 2) for x in arm_cols]}, {AF['rows']} rows tall, reach {BA['reach']:g} "
        f"({SA['setback']:g} behind the case's front), tops {BA['rest_gap']:g} under the case's floor (measured {-max(a_.bounding_box().max.Z for a_ in arms):.2f}); "
        f"arms vs case {sum(overlap(cb, a_) for a_ in arms):.3f} mm3")
    log(f"wall load with the arms (estimate, drawer {worst_n} open at its stop): {m_open / lever_a / N_ARMS:.0f} N on each arm's hook if the arms take all the tipping "
        f"(likely under a 1-row case, whose own hooks hold only {arm:.0f} mm above its bottom edge), or {m_open * (drop + arm) / sum_h2:.0f} N on each top hook and "
        f"{m_open * lever_a / sum_h2:.0f} N on each arm's hook if they share as one body turning on the arms' bottom edge; without arms "
        f"{m_open / arm / top_hooks:.0f} N on each top hook")

for sub in ("step", "print", "test-prints"):
    (HERE / sub).mkdir(parents=True, exist_ok=True)
closed = [c, *hks, *arms, *arm_hooks]
for n, rows, d, sc, pins in placed:
    closed += [d, sc, *pins]
# One assembly file: everything in place on its hooks, the bottom drawer out at its stop.
# (The parts on their own are in print/; a drawer's STEP is over 2 MB, so step/ holds no second copy.)
n, rows, d, sc, pins = placed[-1]
opened = [x for x in closed if not any(x is y for y in (d, sc, *pins))] + [Pos(0, TRAVEL, 0) * x for x in (d, sc, *pins)]
export_step(Compound(children=opened), str(HERE / "step" / f"{NAME}_assembly.step"))

# ---------------------------------------------------------------- print parts
# The case on its back (back face on the bed, front up), as the arc drawer housing.
# Drawers upright, turned so the front faces the plate's front (Bambu Studio's seam
# at "back" is the plate's back). Scoop on its back, pins lying on a flat.
own = lambda part: {k: str(v) for k, v in (P.get("print", {}).get(part) or {}).items()}
centred = lambda s_: Pos(-s_.bounding_box().center().X, -s_.bounding_box().center().Y, 0) * s_
cp = to_bed(Rot(90, 0, 0) * c)
scp = to_bed(pull_print_rot(PT) * pull_part(PT))
pnp = to_bed(handle_pin(PT, DR["front_thickness"] - PT.get("recess", 0), PT["barb"]))
parts = [(cp, f"{NAME}_case_print", HERE / "print")]
drawer_prints = {}
for (rows, bh), (d, sc, pins) in DRAWERS.items():
    drawer_prints[(rows, bh)] = to_bed(Rot(0, 0, 180) * d)
    parts.append((drawer_prints[(rows, bh)], f"{NAME}_{rows}row_drawer_print", HERE / "print"))
parts += [(scp, f"{NAME}_{PULL}_print", HERE / "print"), (pnp, f"{NAME}_{PULL}_pin_print", HERE / "print")]
if N_ARMS:
    parts.append((arm_p, f"{NAME}_support_arm_print", HERE / "print"))
# The stop test: the front of the lowest bay and the rear of its drawer.
zb, bh, rows = BAYS[0]
z_top = H if N == 1 else zb + bh + SHELF
ct = kept(("stop test case front", c_sig, W, D, FT["case_front"], z_top), lambda: solid(c & box(-1, D - FT["case_front"], -1, W + 1, D + 1, z_top)), big=True)
dt = solid(DRAWERS[(rows, bh)][0] & box(-1, y_back - 1, -1, W + 1, y_back + FT["drawer_rear"], bh + 1))
ctp, dtp = to_bed(Rot(90, 0, 0) * ct), to_bed(Rot(0, 0, 180) * dt)
TEST = HERE / "test-prints"                          # local only (git-ignored)
parts += [(ctp, f"{NAME}_stop_test_case_front_print", TEST), (dtp, f"{NAME}_stop_test_drawer_rear_print", TEST)]
def part_files(part, stem, out):
    """Writes the part's STEP and STL; returns (STEP bytes, STL bytes, its overhanging faces)."""
    export_step(part, str(out / f"{stem}.step"))
    export_stl(part, str(out / f"{stem}.stl"))
    return (out / f"{stem}.step").read_bytes(), (out / f"{stem}.stl").read_bytes(), bad_faces(part)


for part, stem, out in parts:
    # kept between builds under the part's signature: an unchanged part gets the files it had
    step_bytes, stl_bytes, bad = kept(("print part", shape_sig(part)), lambda: part_files(part, stem, out), big=True)
    (out / f"{stem}.step").write_bytes(step_bytes)
    (out / f"{stem}.stl").write_bytes(stl_bytes)
    bb = part.bounding_box()
    if HEX_CELLS and (part is cp or part is ctp):              # the hexagons' tops as printed: short bridges, counted apart
        span = HEX_A / math.sqrt(3)
        tops = [q for q in bad if q[0] > 89 and abs(q[1] - span * SIDE) < 0.02 * span * SIDE]
        bad = [q for q in bad if q not in tops]
        log(f"{stem}: side wall hexagons: {len(tops)} tops are flat bridges of {span:.1f} mm ({2 * len(HEX_CELLS)} hexagons {HEX_A:g} across flats in the case, pattern {SD['pattern']})")
    if N_ARMS and part is arm_p and AF["hex_cells"]:           # the arm's web honeycomb, the same way
        tops, bad, span = arm_bridges(bad, BA, AF)
        log(f"{stem}: web honeycomb: {len(tops)} tops are flat bridges of {span:.1f} mm ({len(AF['hex_cells'])} hexagons {BA['light']['hex']:g} across flats "
            f"through the {BA['light']['web']:g} web)")
    log(f"{stem}: {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f}, faces {len(part.faces())}, overhangs flatter than 45 deg: {len(bad)}")
    for q in sorted(bad, key=lambda t: -t[1])[:10]:
        log(f"    {q[0]:.1f} deg from vertical, area {q[1]} mm2, at ({q[2].X:.1f}, {q[2].Y:.1f}, {q[2].Z:.1f})")

# Every part in one Bambu Studio project with the template's settings (it prints by
# object): the case on a plate of its own, each drawer on its own, then the scoops
# with their two pins each, a row per drawer and up to three rows on a plate, far
# enough apart (bambu_object_gap). Every part is its own object (Zeid, 2026-12-06).
gap = bambu_object_gap(TEMPLATE)
bed_w, bed_d = bambu_bed(bambu_config(TEMPLATE))
plates = [("case", [("case", centred(cp), own("case"))])]
for n, rows, d, sc, pins in placed:
    bh = next(h_ for _, h_, r_ in BAYS if r_ == rows)
    plates.append((f"drawer {n}", [(f"drawer {n} ({rows} row{'s' * (rows > 1)})", centred(drawer_prints[(rows, bh)]), own("drawer"))]))
sw, sd, pw = scp.bounding_box().size.X, scp.bounding_box().size.Y, pnp.bounding_box().size.X
row_w = sw + 2 * (gap + pw)
PER_PLATE = 3
for k in range(0, N, PER_PLATE):
    group = placed[k:k + PER_PLATE]
    objs = []
    for i, (n, rows, d, sc, pins) in enumerate(group):
        y = ((len(group) - 1) / 2 - i) * (sd + gap)
        xa = -row_w / 2
        objs += [(f"{PULL} {n}", Pos(xa + sw / 2, y, 0) * centred(scp)),
                 (f"pin {n}a", Pos(xa + sw + gap + pw / 2, y, 0) * centred(pnp)),
                 (f"pin {n}b", Pos(xa + sw + 2 * gap + 1.5 * pw, y, 0) * centred(pnp))]
    plates.append((f"{PULL}s and pins" + (f" {k // PER_PLATE + 1}" if N > PER_PLATE else ""), objs))
if N_ARMS:                                           # the support arms, separate objects, one to a plate (arm_plates says why)
    CONFIG = bambu_config(TEMPLATE)
    plates += arm_plates("support", arm_p, N_ARMS, gap, bed_w, {k: str(v) for k, v in BR.get("print", {}).get("arm", {}).items()},
                         float(CONFIG["extruder_clearance_height_to_rod"]) if CONFIG["print_sequence"] == "by object" else None)
if P.get("hook_parts"):                              # the hooks as parts, when params.yaml asks
    plates += [hook_plate(panel, ROOT, k, len(hook_cols) * len(tops)) for k, tops in hook_sets()]
    if N_ARMS:                                       # and a Slot hook 2U for each arm
        an, aobjs = hook_plate(panel, ROOT, "slot_hook_2u", N_ARMS)
        plates.append((an + " for the arms", aobjs))
for pname, pobjs in plates:                          # Bambu Studio silently drops objects that are off the plate
    bbs = [o[1].bounding_box() for o in pobjs]
    span = (max(b.max.X for b in bbs) - min(b.min.X for b in bbs), max(b.max.Y for b in bbs) - min(b.min.Y for b in bbs))
    assert span[0] <= bed_w - 10 and span[1] <= bed_d - 10, f"plate {pname}: {span[0]:.1f} x {span[1]:.1f} doesn't fit the {bed_w:g} x {bed_d:g} bed"
# an unchanged part keeps its mesh between builds (and one mesh serves every copy of a part in a project)
same_mesh = lambda shape, make: kept(("3mf mesh", shape_sig(shape, about=shape.bounding_box().center())), make, big=True)
write_bambu_project(plates, HERE / "print" / f"{NAME}_all_parts.3mf", template=TEMPLATE, keep=same_mesh)
log(f"{NAME}_all_parts.3mf: {len(plates)} plates: " + ", ".join(f"{n_} ({len(o)})" for n_, o in plates))
write_bambu_project([("case front", [("case front", centred(ctp), own("case"))]), ("drawer rear", [("drawer rear", centred(dtp), own("drawer"))])],
                    TEST / f"{NAME}_stop_test.3mf", template=TEMPLATE, keep=same_mesh)
(HERE / "report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
result = Compound(children=closed)
