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

    cells = []
    if A.get("style", "solid") == "honeycomb":
        body, cells = arm_lighten(body, A, R, top)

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
    F["hex_cells"] = cells                            # the web's hexagons (y, z), for the report
    return cut.solids()[0], F


def arm_lighten(body, A, R, top):
    """The solid wedge `body` cut down to a T-beam, to save plastic (Zeid, 2026-12-14:
    "a cutout to reduce the amount of filament, maybe use honeycomb"): the flat top
    stays as a flange the full width, the back stays a block round the pocket, and
    between them only a thin web down the middle is left, with a thicker bead along
    the slant and a honeycomb cut through the web. Holes straight through the full
    24 mm would add plastic: each gets its own walls, more than the 15 % infill
    they replace. It prints top down like the solid arm: flange on the bed, web
    standing on it, the bead flaring out at 45 deg, each hexagon's top a short bridge.
    Returns (solid, hexagon centres (y, z))."""
    L = A["light"]
    w, tw, wb = A["width"], L["web"], L["bead_width"]
    tf, g, e = L["flange"], L["gusset"], L["flange_edge"]
    foot, tip = A["foot"], A["tip"]
    slope = (top - tip) / (R - foot)                  # the slant, z per y
    zs = lambda y: (y - foot) * slope
    hb, fl, c = L["bead"], (wb - tw) / 2, L["bead_chamfer"]
    yb, cb = foot + L["block_front"], L["block_chamfer"]
    far = 60.0
    # 1: right of the web and the bead, a prism along the slant (x, height above the slant)
    y0 = -20.0
    sec = Polygon((wb / 2 - c - 6, -6), (wb / 2, c), (wb / 2, hb), (tw / 2, hb + fl), (tw / 2, 200), (far, 200), (far, -6), align=None)
    sec = Plane(origin=(0, y0, zs(y0)), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * sec          # into the XZ plane at y0: local (x, y) -> (x, z)
    d = Vector(0, R - foot, top - tip).normalized()
    side = extrude(sec, (R + 60) / d.Y, dir=(d.X, d.Y, d.Z))
    # 2: under the flange, with a 45 deg gusset into the web and a small chamfer on the flange's lower edge
    under = Polygon((tw / 2 - 1, -50), (far, -50), (far, top - tf + e + (far - w / 2)), (w / 2 - e, top - tf), (tw / 2 + g, top - tf),
                    (tw / 2 - 1, top - tf - g - 1), align=None)
    under = extrude(Plane(origin=(0, -20, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * under, -(R + 60))
    # 3: in front of the back block, whose front corners are cut at 45 deg and which runs into the web by a gusset
    front = Polygon((tw / 2 - 1, yb + g + 1), (tw / 2 + g, yb), (w / 2 - cb, yb), (w / 2 + 5, yb - cb - 5), (far, yb - cb - 5), (far, R + 60),
                    (tw / 2 - 1, R + 60), align=None)
    front = extrude(Pos(0, 0, -20) * front, top + 40)
    cutter = side & under & front
    out = body - cutter - mirror(cutter, Plane.YZ)
    assert len(out.solids()) == 1 and out.is_valid, "the T-beam cut failed"
    out = out.solids()[0]
    # 4: flat-topped hexagons through the web, wherever a whole one fits inside the rim
    a, rib, m = L["hex"], L["rib"], L["rim"]
    r = a / math.sqrt(3)                              # corner radius; each flat is r long
    px, pz = (a + rib) * math.sqrt(3) / 2, a + rib    # columns along y, rows along z
    inside = lambda y, z: y >= yb + g + m and z <= top - tf - g - m and z >= zs(y) + hb + fl + m
    corners = [(r, 0), (r / 2, a / 2), (-r / 2, a / 2), (-r, 0), (-r / 2, -a / 2), (r / 2, -a / 2)]
    cells = []
    z_top = top - tf - g - m - a / 2                  # top row's centres: the pattern hangs from the flange
    for i in range(int(R / px) + 2):
        yc = yb + g + m + r + i * px
        for j in range(int(top / pz) + 2):
            zc = z_top - (i % 2) * pz / 2 - j * pz
            if all(inside(yc + u, zc + v) for u, v in corners):
                cells.append((round(yc, 4), round(zc, 4)))
    if cells:
        one = extrude(Plane.YZ.offset(-tw / 2 - 1) * RegularPolygon(r, 6), tw + 2)
        holed = out.cut(*[Pos(0, y, z) * one for y, z in cells])
        assert len(holed.solids()) == 1 and holed.is_valid, "the honeycomb cut failed"
        out = holed.solids()[0]
    return out, cells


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


def arm_bridges(bad, A, F):
    """Splits a print-orientation arm's overhanging faces (bad_faces) into the
    honeycomb's hexagon tops, which are flat bridges one flat long across the web,
    and the rest. Returns (tops, rest, bridge length)."""
    if not F.get("hex_cells"):
        return [], bad, 0.0
    span = A["light"]["hex"] / math.sqrt(3)
    area = span * A["light"]["web"]
    tops = [q for q in bad if q[0] > 89 and abs(q[1] - area) < 0.03 * area]
    return tops, [q for q in bad if q not in tops], span
