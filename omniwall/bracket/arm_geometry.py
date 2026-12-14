# The support bracket's arm, shared by build.py here and by builders that add arms
# to their own 3MF (../gridfinity-drawer/build.py). Read with exec() after
# `from build123d import *` and ../hook_geometry.py, as the other shared files.
import copy
import math


def arm_frame(panel, A, PK):
    """Numbers every user of the arm needs, from panel.yaml, the bracket's `arm`
    and `pocket` settings: dm (the dovetail mount with the arm's pocket values),
    the arm's height, the hook's seat and the lever its hook holds it by."""
    pitch = panel["pitch"]
    dm = copy.deepcopy(panel["dovetail_mount"])
    dv, pk = dm["dovetail"], dm["pocket"]
    pk["spine_clearance"] = PK["spine_clearance"]
    pk["flank_gap"] = PK["flank_gap"]
    pk["ridge"]["height"] = PK["ridge_height"]
    hook = panel["bridge_hook"]                       # every pocket's heights are set out from it, whichever hook goes in
    edge = A["gap"] / 2
    rows = int(A["rows"])
    hook_z0 = (pitch - panel["slot"]["length"] / 2) - hook["bar_bottom"] - edge   # as every Omniwall part
    HH = hook["height"]
    return {
        "dm": dm, "pitch": pitch, "rows": rows, "edge": edge, "HH": HH,
        "top": rows * pitch - A["rest_gap"],          # the part above has its bottom at rows x pitch in this frame
        "seat": hook_z0 + (rows - 1) * pitch + HH + pk["top_clearance"],
        "floor": dv["block_depth"] + dv["depth"] + pk["depth_clearance"],   # the pocket's floor, out from the panel
    }


def arm_solid(panel, A, PK, reach=None):
    """One arm as it hangs: its hook column at x = 0, back face on the panel at
    y = 0, z up from its bottom edge. A wedge: the top flat from the panel out to
    `reach`, `tip` thick at its end, the underside slanting back to a foot on the
    panel, and a dovetail pocket up its back, open at the bottom, for one Slot
    hook 2U seated in the top row."""
    F = arm_frame(panel, A, PK)
    dm, pitch, top, seat, HH = F["dm"], F["pitch"], F["top"], F["seat"], F["HH"]
    dv, pk = dm["dovetail"], dm["pocket"]
    R = float(A["reach"] if reach is None else reach)
    w = A["width"]
    assert A["foot"] >= F["floor"] + 2.0, f"foot {A['foot']} leaves under 2 mm in front of the pocket floor ({F['floor']:.2f})"
    assert R >= A["foot"] + A["foot_round"] + A["tip_round"], f"reach {R:g} is too short for a {A['foot']} foot"
    assert top - seat >= 2.0, f"only {top - seat:.2f} over the hook's seat"

    # side view (y, z)
    side = Polygon((0, 0), (A["foot"], 0), (R, top - A["tip"]), (R, top), (0, top), align=None)
    vs = side.vertices()
    pick = lambda y, z: [v for v in vs if abs(v.X - y) < 1e-6 and abs(v.Y - z) < 1e-6]
    side = fillet(pick(R, top - A["tip"]), A["tip_round"])
    vs = side.vertices()
    side = fillet(pick(A["foot"], 0), A["foot_round"])
    body = extrude(Plane.YZ.offset(-w / 2) * side, w).solids()[0]

    # one round along each side of the underside: the foot, the slant, round the tip's bottom corner and up the tip's end
    # (a chain of tangent edges, so it runs through cleanly); then a 45 deg chamfer round the top, which lies on the bed
    def on_side(e):
        b = e.bounding_box()
        return b.size.X < 1e-6 and abs(abs(b.min.X) - w / 2) < 1e-6
    under = [e for e in body.edges() if on_side(e) and not (e.bounding_box().min.Z > top - 1e-3 or e.bounding_box().max.Y < 1e-3)]
    done = body.fillet(A["edge_round"], under)
    assert done.is_valid and len(done.faces()) > len(body.faces()), "edge round failed"
    body = done.solids()[0]
    bed = [e for e in body.edges() if e.bounding_box().min.Z > top - 1e-3]
    body = body.chamfer(A["bed_chamfer"], None, bed).solids()[0]

    # the pocket: one channel from the open bottom up to the seat, a ridge pair in each of the hook's two rows
    cx = dv["block_width"] / 2
    hh = dv["head_width"] / 2 + pk["side_clearance"]
    yb = dv["block_depth"] + pk["spine_clearance"]
    zl = -(seat - HH) - 1
    v = pocket_void(dm, HH, 0.0, zl)                  # noqa: F405 (hook_geometry)
    r = pk["ridge"]
    y_ridge_end = dv["block_depth"] + dv["depth"] - dv["notch"]["front_land"] - r["front_gap"]
    zc = HH + pk["top_clearance"] - r["below_top"] - pitch
    for x_face, inward in ((cx + hh, -1), (cx - hh, 1)):
        v = v - v_groove_prism(x_face, inward, zc, yb, y_ridge_end, r["height"], r["flank_angle"], r["tip_radius"])   # noqa: F405
    cut = body - Pos(-cx, 0, seat - HH) * v
    assert len(cut.solids()) == 1 and cut.volume < body.volume - 100, "pocket cut failed"
    return cut.solids()[0], F


def arm_print(arm, F):
    """The arm as it prints: top face down on the bed, its back toward the plate's
    back (Bambu's seam at "back" then lands on the back face, against the panel),
    centred on the origin. Nothing overhangs this way up: the pocket's seat is a
    floor, the slant faces up, and the layers run along the arm."""
    p = Rot(0, 180, 0) * arm                          # top down; x mirrors, y (out from the panel) stays
    p = Rot(0, 0, 180) * p                            # back face to +y, the plate's back
    bb = p.bounding_box()
    return Pos(-bb.center().X, -bb.center().Y, -bb.min.Z) * p


def arm_lever(panel, A, top_arm):
    """mm from the arm's bottom edge on the panel, which a loaded arm turns on, up to where its hook holds the panel"""
    return (int(A["rows"]) - 1) * panel["pitch"] + top_arm


def arm_plates(name, p, n, gap, bed_w, own, rod=None):
    """Plates for write_bambu_project: `n` copies of the print-orientation arm `p`
    as separate objects. Printing by object, Bambu Studio refuses two parts on a
    plate when one is taller than the gantry rod's clearance (`rod`: the
    template's extruder_clearance_height_to_rod, 47.4 on the H2C; a 2-row arm
    stands 50.7), however far apart they are (sliced on zd-01, 2026-12-14). So
    such arms go one to a plate, as the arc drawers' parts do. Shorter ones (or
    rod None) go side by side, `gap` apart, as many as the plate's width takes."""
    w, h = p.bounding_box().size.X, p.bounding_box().size.Z
    per = 1 if rod is not None and h > rod else max(1, int((bed_w - 10 + gap) // (w + gap)))
    n_plates = -(-n // per)
    plates, i = [], 0
    for k in range(n_plates):
        m = -(-(n - i) // (n_plates - k))
        row = m * w + (m - 1) * gap
        objs = [(f"arm {i + j + 1}", Pos(-row / 2 + w / 2 + j * (w + gap), 0, 0) * p, own) for j in range(m)]   # noqa: F405
        plates.append((f"{name} arm{'s' * (per > 1)}" + (f" {k + 1}" if n_plates > 1 else ""), objs))
        i += m
    return plates


def arm_columns(seams, n):
    """Which of a part's slot columns (x of every seam between its cells) `n` arms
    go under: both ends first, the rest spread evenly between; one arm alone goes
    in the middle."""
    m = len(seams)
    assert 1 <= n <= m, f"{n} arms: this width has {m} slot columns"
    pick = [m // 2] if n == 1 else sorted({round(i * (m - 1) / (n - 1)) for i in range(n)})
    return [seams[i] for i in pick]
