# Omniwall holder for the Milwaukee M18 compact brushless 1/4" impact driver (3650-20), side-on.
# Idea from Kyle Yannelli's Honeycomb Storage Wall mount (https://makerworld.com/en/models/437092,
# CC BY-SA 4.0): a cradle that is the driver's side outline round its grip, carried straight out
# from the wall. His outline didn't fit the 3650-20, so the outline here is traced from Zeid's
# driver, and the cradle stands on an Omniwall back plate. The driver hangs on its side, nose to
# the left, slid in from the front (params.yaml says what each size is and where it came from).
# Hook pockets come from ../../hook_geometry.py and ../../panel.yaml, as the bins' do.
# Run it from this folder with a plain build123d Python:
#     uv run --no-project --python 3.12 --with build123d --with pyyaml --with shapely python build.py
# It writes step/ (the holder, a stand-in for the driver, and the assembly on Bridge
# hook 1Us), print/ (STEP and STL laid as on the bed, one all-parts 3MF), coupons in
# test-prints/ (git-ignored) and report.txt.
# Coordinates: x across from the left face, y out from the panel face (back face
# at y = 0), z up from the bottom, on the bed. It prints as it hangs.
import copy
import json
import math
import sys
from pathlib import Path

import yaml
from build123d import *  # noqa: F403
from shapely import affinity
from shapely.geometry import LineString, Polygon as SPolygon, box as sbox
from shapely.ops import unary_union

try:
    HERE = Path(__file__).resolve().parent
except NameError:                                     # run through build123d-mcp's execute_file
    HERE = Path(r"E:\source\3dmodels\omniwall\milwaukee\m18-impact-driver")
ROOT = HERE.parent.parent                             # omniwall/
P = yaml.safe_load((HERE / "params.yaml").read_text())
panel = yaml.safe_load((ROOT / "panel.yaml").read_text())
exec((ROOT / "hook_geometry.py").read_text())
exec((ROOT / "core_3mf.py").read_text())
exec((ROOT.parent / "bambu" / "bambu_project.py").read_text())
TEMPLATE = ROOT.parent / "bambu" / "project_settings.config"   # printer, filament, process as saved from Bambu Studio

_export_step = export_step

U, CR, TL, HD, PK = P["unit"], P["cradle"], P["tool"], P["holder"], P["pocket"]
NAME = U["file_prefix"]
pitch = panel["pitch"]
hook = panel["bridge_hook"]
dm = copy.deepcopy(panel["dovetail_mount"])
dv, pk = dm["dovetail"], dm["pocket"]
pk["spine_clearance"] = PK["spine_clearance"]     # the drawer housing's print-tested pocket (coupon 3)
pk["flank_gap"] = PK["flank_gap"]
pk["ridge"]["height"] = PK["ridge_height"]
ROWS = HD["rows"]
W = HD["cells"] * pitch - HD["gap"]
H = ROWS * pitch - HD["gap"]
XC = W / 2
edge = HD["gap"] / 2
hook_z0 = (pitch - panel["slot"]["length"] / 2) - hook["bar_bottom"] - edge   # as the drawers, trays and bins
hook_rows = [hook_z0 + r * pitch for r in range(ROWS)]
hook_cols = [k * pitch - edge for k in range(1, HD["cells"])]
HH = hook["height"]
seat_z = hook_rows[-1] + HH + pk["top_clearance"]
cx = dv["block_width"] / 2
hh = dv["head_width"] / 2 + pk["side_clearance"]
yf = dv["block_depth"] + dv["depth"] + pk["depth_clearance"]
yb = dv["block_depth"] + pk["spine_clearance"]
B = yf + hh + HD["back_front_wall"]                   # back plate thickness, as the trays and bins
w_hook = max(dv["head_width"], dv["block_width"]) / 2
w_pocket = w_hook + pk["side_clearance"]

BOT = CR["bottom"]                                    # his y of the bed
YA = CR["front"]                                      # arms' front faces
YT = CR["tool_face"]                                  # the driver's near side
assert YT > B + 0.5, f"the driver's side ({YT}) must stand clear of the plate's front ({B:.3f})"

lines = []


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


def export_step(shape, path):
    """build123d 0.13 refuses to write some labelled shapes to STEP; retry as a plain solid."""
    try:
        return _export_step(shape, str(path))
    except RuntimeError:
        return _export_step(Solid(shape.wrapped), str(path))


def to_front(px, py):
    """his (x, y) -> holder front view (x, z): cradle centred on the plate, feet on the bed. He drew
    it looking at the wall, x to the right; our x runs to the left seen from the front, so his x is
    negated and the nose still points left as you face the wall."""
    return XC - px, py - BOT


# ---------------------------------------------------------------- 2D profiles (as the trays and bins)
def _unit(x, y):
    d = math.hypot(x, y)
    return x / d, y / d


def corners(pts):
    """(u, v, r) polygon -> list of (point, None) or (point, (t1, mid, t2, centre, r)) with tangent fillets."""
    out, n = [], len(pts)
    for i, (u, v, r) in enumerate(pts):
        if r == 0:
            out.append(((u, v), None))
            continue
        a = _unit(u - pts[i - 1][0], v - pts[i - 1][1])
        b = _unit(pts[(i + 1) % n][0] - u, pts[(i + 1) % n][1] - v)
        phi = math.acos(max(-1, min(1, a[0] * b[0] + a[1] * b[1])))
        t = r * math.tan(phi / 2)
        t1, t2 = (u - a[0] * t, v - a[1] * t), (u + b[0] * t, v + b[1] * t)
        bis = _unit(b[0] - a[0], b[1] - a[1])
        dc = r / math.cos(phi / 2)
        c = (u + bis[0] * dc, v + bis[1] * dc)
        m = _unit(u - c[0], v - c[1])
        out.append(((u, v), (t1, (c[0] + m[0] * r, c[1] + m[1] * r), t2, c, r)))
    return out


def face(pts, to3d):
    """Face from a filleted (u, v, r) polygon; to3d maps (u, v) to a 3D point."""
    seq = []
    for p, f in corners(pts):
        if f is None:
            seq.append(("p", p))
        else:
            seq.append(("p", f[0]))
            seq.append(("a", f[1], f[2]))
    edges = []
    start = cur = seq[0][1]
    for item in seq[1:] + [("p", start)]:
        if item[0] == "p":
            if math.dist(cur, item[1]) > 1e-6:
                edges.append(Line(to3d(*cur), to3d(*item[1])))
            cur = item[1]
        else:
            edges.append(ThreePointArc(to3d(*cur), to3d(*item[1]), to3d(*item[2])))
            cur = item[2]
    return Face(Wire(edges))


YZ = lambda x: (lambda u, v: (x, u, v))      # side profile at x: (y, z)
XZ = lambda y: (lambda u, v: (u, y, v))      # front profile at y: (x, z)


def solid(s):
    """the one solid in s (booleans hand back Compounds or ShapeLists)"""
    sols = s.solids() if hasattr(s, "solids") else [s]
    assert len(sols) == 1, f"expected one solid, got {len(sols)}"
    return sols[0]


def check(name, before, after):
    """a boolean or fillet that changed nothing failed silently"""
    nb, na = len(before.faces()), len(after.faces())
    assert na != nb or abs(before.volume - after.volume) > 1e-3, f"{name}: no change ({nb} faces)"
    return after


# ---------------------------------------------------------------- the holder
def pocket(xc):
    """Pocket channel for one hook column, as the bins': the shared dovetail pocket
    from hook_geometry (open at the bottom, snap ridges under the seat), a ridge pair
    one pitch lower for every further row, and a 45 deg gable top through the hook's
    top corners at the seat height, so it prints upright without a flat bridge."""
    zl = -(seat_z - HH) - 1
    zt = HH + pk["top_clearance"]
    ze = zt - (w_pocket - w_hook)
    v = pocket_void(dm, HH, 0.0, zl)
    r = pk["ridge"]
    y_ridge_end = dv["block_depth"] + dv["depth"] - dv["notch"]["front_land"] - r["front_gap"]
    for k in range(1, ROWS if PK["ridges_every_row"] else 1):
        zc = zt - r["below_top"] - k * pitch
        for x_face, inward in ((cx + hh, -1), (cx - hh, 1)):
            v = v - v_groove_prism(x_face, inward, zc, yb, y_ridge_end, r["height"], r["flank_angle"], r["tip_radius"])
    v = solid(v & Pos(cx, yf / 2, (zl - 1 + ze) / 2) * Box(20, yf + 10, ze - zl + 1))
    e = 0.0     # the bins' 0.02 lip left 4 unshared edges per pocket (validate fails); flush closes it
    roof = extrude(face([(cx - w_pocket - e, ze - e, 0), (cx + w_pocket + e, ze - e, 0),
                         (cx, ze + w_pocket, 0)], XZ(-1)), yf + 1, dir=(0, 1, 0))
    return Pos(xc - cx, 0, seat_z - HH) * solid(v + roof)




# ---------------------------------------------------------------- the cradle profile (band less the traced outline)
def sweep_up(poly, h):
    """poly swept straight up by h"""
    parts = [poly, affinity.translate(poly, 0, h)]
    for g in (poly.geoms if hasattr(poly, "geoms") else [poly]):
        c = list(g.exterior.coords)
        for a, b in zip(c, c[1:]):
            q = SPolygon([a, b, (b[0], b[1] + h), (a[0], a[1] + h)])
            if q.area > 1e-9:
                parts.append(q)
    return unary_union(parts)


def largest(g):
    return max(getattr(g, "geoms", [g]), key=lambda p: p.area)


def printable_left(a):
    """Fill under an arm's lower-left side where it faces down flatter than 45 deg: from the
    bed up a 45 deg line to where it touches the arm (tangent), as the arm stands to print."""
    c = min(x + y for x, y in a.exterior.coords)              # the arm's extreme toward down-left
    xt = min(x for x, y in a.exterior.coords if x + y < c + 1e-6)
    bed = a & sbox(-1e3, BOT - 1, 1e3, BOT + 1e-3)
    x_bed = bed.bounds[0] if not bed.is_empty else a.bounds[2]
    if xt >= x_bed:
        return a
    x0, y0, x1, y1 = a.bounds
    below = sbox(xt, BOT, x_bed + 0.01, y1) - sweep_up(a, 2 * (y1 - BOT))
    half = SPolygon([(xt, c - xt), (xt + 200, c - xt - 200), (xt + 200, y1 + 200), (xt, y1 + 200)])
    return unary_union([a, below & half]).buffer(0)


def cradle_profiles():
    """The arms in the outline's (x, y): the band block (top corners rounded) less the traced
    outline, its small notches filled, opened by fit_clearance round the outline, 45 deg fill under a
    lower-left curve if any, outside corners rounded by `smooth`, bed corners chamfered."""
    raw = SPolygon(json.loads((HERE / CR["outline"]).read_text())["tool"][0]).buffer(0)
    tool = smooth_outline(raw, CR["trace_smooth"])
    x0, y0, x1, y1 = CR["band"]
    br = CR["band_round"]
    band = unary_union([sbox(x0, y0, x1, y1).buffer(-br).buffer(br, quad_segs=16), sbox(x0, y0, x1, y0 + br + 0.1)])
    r = CR["smooth"]
    out = []
    for a in (band - tool).geoms if hasattr(band - tool, "geoms") else [band - tool]:
        if a.area < 20:                                   # slivers where the outline grazes the band
            continue
        a = largest(a.buffer(r, quad_segs=16).buffer(-r, quad_segs=16) & band)   # closing: fills the trace's small notches
        a = largest(a - tool.buffer(CR["fit_clearance"]))                         # after it, so nothing grows back into the tool's room
        a = printable_left(largest(a & sbox(-1e3, BOT, 1e3, 1e3)))
        strip = a & sbox(-1e3, BOT, 1e3, BOT + 0.2)       # carried 2.2 below the bed so smoothing leaves the bed corners square
        a = unary_union([a, sbox(strip.bounds[0], BOT - 2.2, strip.bounds[2], BOT + 0.1)]).buffer(0)
        a = largest(a.buffer(-r, quad_segs=16).buffer(r, quad_segs=16))      # opening: rounds the corners, only takes material away
        a = largest(a & sbox(-1e3, BOT, 1e3, 1e3)).simplify(0.005)
        out.append(bed_chamfer(a, CR["bed_chamfer"]))
    return sorted(out, key=lambda p: p.bounds[0]), tool, raw


def smooth_outline(p, sigma, step=0.25):
    """The traced outline with the photo's pixel steps smoothed out: points every `step` along it,
    each averaged with its neighbours (Gaussian, sigma mm along the outline, wrapping round)."""
    import numpy as np
    c = list(p.exterior.coords)
    length = p.exterior.length
    pts = np.array(resample(c, max(int(length / step), 50) + 1)[:-1])
    k = np.arange(-int(4 * sigma / step), int(4 * sigma / step) + 1) * step
    w = np.exp(-0.5 * (k / sigma) ** 2)
    w /= w.sum()
    m = len(k) // 2
    ext = np.vstack([pts[-m:], pts, pts[:m]])
    sm = np.c_[np.convolve(ext[:, 0], w, "valid"), np.convolve(ext[:, 1], w, "valid")]
    return SPolygon(sm).buffer(0)


def bed_chamfer(a, c):
    """45 deg chamfer c on the outline's bed corners where its side rises steeply (against
    elephant's foot); a side already at 45 deg or flatter is left alone."""
    bed = a & sbox(-1e3, BOT - 1e-6, 1e3, BOT + 1e-3)
    for x, s in ((bed.bounds[0], 1), (bed.bounds[2], -1)):
        side = a & sbox(-1e3, BOT + c - 1e-3, 1e3, BOT + c + 1e-3)
        xs = side.bounds[0] if s > 0 else side.bounds[2]
        if abs(xs - x) < 0.3 * c:                         # side near vertical at the chamfer's height
            a = largest(a - SPolygon([(x - s, BOT - 1), (x + s * c, BOT - 1e-9), (x + s * c, BOT), (x, BOT + c), (x - s, BOT + c + 1)]))
    return a


def resample(pts, n):
    """n points evenly along a polyline (ends kept)"""
    d = [0.0]
    for p, q in zip(pts, pts[1:]):
        d.append(d[-1] + math.dist(p, q))
    out, j = [], 0
    for i in range(n):
        s = d[-1] * i / (n - 1)
        while j < len(d) - 2 and d[j + 1] < s:
            j += 1
        t = 0 if d[j + 1] == d[j] else (s - d[j]) / (d[j + 1] - d[j])
        out.append((pts[j][0] + t * (pts[j + 1][0] - pts[j][0]), pts[j][1] + t * (pts[j + 1][1] - pts[j][1])))
    return out


def profile_face(poly, to3d, n=600):
    """Face from a cleaned arm outline: the bed run as one straight line, the rest as one
    smooth spline through n points evenly spaced (no kinks, a single side face once extruded;
    the same n gives matching sections for the lofted front)."""
    c = list(poly.exterior.coords)[:-1]
    if poly.exterior.is_ccw is False:
        c = c[::-1]
    on_bed = [abs(y - BOT) < 1e-6 for x, y in c]
    assert any(on_bed), "arm does not reach the bed"
    nc = len(c)
    i = next(k for k in range(nc) if on_bed[k] and not on_bed[(k + 1) % nc])  # right end of the bed run (ccw)
    j = next(k for k in range(nc) if on_bed[k] and not on_bed[k - 1])         # left end of the bed run
    chain = [c[(i + k) % nc] for k in range((j - i) % nc + 1)]                # up and round, back down to the bed
    pts = resample(chain, n)
    edges = [Spline(*[to3d(*p) for p in pts]), Line(to3d(*chain[-1]), to3d(*chain[0]))]
    return Face(Wire(edges))


# ---------------------------------------------------------------- the holder
ARMS, SLOT, RAW = cradle_profiles()


def pocket(xc):
    """Pocket channel for one hook column, as the bins' and the caliper holder's: the shared
    dovetail pocket from hook_geometry (open at the bottom, snap ridges under the seat), a
    ridge pair one pitch lower for every further row, and a 45 deg gable top through the hook's
    top corners at the seat height, so it prints upright without a flat bridge."""
    zl = -(seat_z - HH) - 1
    zt = HH + pk["top_clearance"]
    ze = zt - (w_pocket - w_hook)
    v = pocket_void(dm, HH, 0.0, zl)
    r = pk["ridge"]
    y_ridge_end = dv["block_depth"] + dv["depth"] - dv["notch"]["front_land"] - r["front_gap"]
    for k in range(1, ROWS if PK["ridges_every_row"] else 1):
        zc = zt - r["below_top"] - k * pitch
        for x_face, inward in ((cx + hh, -1), (cx - hh, 1)):
            v = v - v_groove_prism(x_face, inward, zc, yb, y_ridge_end, r["height"], r["flank_angle"], r["tip_radius"])
    v = solid(v & Pos(cx, yf / 2, (zl - 1 + ze) / 2) * Box(20, yf + 10, ze - zl + 1))
    roof = extrude(face([(cx - w_pocket, ze, 0), (cx + w_pocket, ze, 0), (cx, ze + w_pocket, 0)], XZ(-1)),
                   yf + 1, dir=(0, 1, 0))
    return Pos(xc - cx, 0, seat_z - HH) * solid(v + roof)


def plate():
    """Back plate seen from the front, B thick, its top corners and front edges rounded."""
    tr = HD["top_round"]
    p = extrude(face([(0, 0, 0), (W, 0, 0), (W, H, tr), (0, H, tr)], XZ(0)), B, dir=(0, 1, 0))
    front = [e for e in p.edges() if e.bounding_box().min.Y > B - 1e-3 and e.bounding_box().max.Z > 1e-3]
    return check("plate edges", p, solid(p.fillet(HD["edge_round"], front)))


def inset(p, d):
    """outline moved in by d everywhere but the bed: the run on the bed shrinks, its ends go straight down"""
    if d <= 1e-9:
        return p
    q = largest(p.buffer(-d, quad_segs=16))
    lo = q.bounds[1]
    bed = q & sbox(-1e3, lo - 1e-6, 1e3, lo + 0.05)
    q = unary_union([q, sbox(bed.bounds[0], BOT - 1, bed.bounds[2], lo + 0.05)])
    return largest(q & p).simplify(0.005)


def arm(poly):
    """One arm: its outline carried from the plate face out to the front, the front edge
    rounded by front_round (lofted through inset outlines: OCCT can't fillet the spline edge)."""
    y0, r = B, CR["front_round"]                    # starts on the plate face: cutting the spline side inside the plate left a 0.004 edge
    a = extrude(profile_face(poly, lambda u, v: (*to_front(u, v)[:1], y0, to_front(u, v)[1])), YA - r - y0, dir=(0, 1, 0))
    secs = []
    for th in (0, 30, 60, 90):
        d, y = r * (1 - math.cos(math.radians(th))), YA - r + r * math.sin(math.radians(th))
        secs.append(profile_face(inset(poly, d), lambda u, v, y=y: (to_front(u, v)[0], y, to_front(u, v)[1])).outer_wire())
    return solid((a + Solid.make_loft(secs, ruled=False)).clean())


def holder():
    body = plate()
    bed = [e for e in body.edges() if e.bounding_box().max.Z < 1e-3]
    body = check("plate bed chamfer", body, solid(body.chamfer(CR["bed_chamfer"], None, bed)))
    for p in ARMS:
        body = check("arm", body, solid((body + arm(p)).clean()))
    for xc in hook_cols:
        body = check("pocket", body, solid(body - pocket(xc)))
    body.label = "holder"
    return body


# ---------------------------------------------------------------- stand-in for the driver (checks and the assembly)
PARTS = {}


def prism(poly, y0, y1):
    """his-(x, y) shapely polygon extruded from y0 to y1 out from the panel"""
    pts = [Vector(*to_front(x, y)[:1], y0, to_front(x, y)[1]) for x, y in list(poly.exterior.coords)[:-1]]
    return extrude(Face(Wire.make_polygon(pts, close=True)), y1 - y0, dir=(0, 1, 0))


def driver():
    """Stand-in for the driver: the traced outline in three slabs centred on the grip's mid-plane,
    the grip's width below the head and above the battery, the head's and the battery's widths
    above and below (widths in params.yaml; the silver gear case and bit holder are left out).
    Its near side is tool_face out from the panel."""
    ym = YT + TL["grip_width"] / 2
    x0, y0, x1, y1 = SLOT.bounds
    slabs = {"grip": (TL["battery_top"], TL["head_bottom"], TL["grip_width"]),
             "head": (TL["head_bottom"], y1 + 1, TL["head_width"]),
             "battery": (y0 - 1, TL["battery_top"], TL["battery_width"])}
    parts = {}
    for k, (lo, hi, w) in slabs.items():
        parts[k] = prism(largest(SLOT & sbox(x0 - 1, lo, x1 + 1, hi)), ym - w / 2, ym + w / 2)
        parts[k].label = k
        PARTS[k] = parts[k]
    t = Compound(children=list(parts.values()))
    t.label = "driver"
    return t


if __name__ != "__main__" or Path(sys.argv[0]).name != "build.py":    # build123d-mcp: show the holder
    result = holder()
# ---------------------------------------------------------------- checks (as the trays, bins and caliper holder)
def tolerance(s):
    from OCP.BRep import BRep_Tool
    return max(BRep_Tool.Tolerance_s(e.wrapped) for e in s.edges())


def hooks():
    hk = bridge_hook(panel, ROOT)
    out = []
    for xc in hook_cols:
        for z in hook_rows:
            h = Pos(xc - cx, -hook["panel_front_y"], z) * hk
            h.label = "hook"
            out.append(h)
    return out


def overlap(a, b):
    """Volume shared by a and b, solid by solid (booleans on a whole compound proved unreliable)."""
    v = 0.0
    for sa in a.solids():
        for sb in b.solids():
            r = sa & sb
            v += sum(s.volume for s in (r if isinstance(r, (list, ShapeList)) else [r]) if s is not None)
    return v


def to_bed(s):
    s = Rot(0, 0, 180) * s     # front toward the plate's front: Bambu Studio's seam at "back" is the plate's back, so it lands on the back plate
    bb = s.bounding_box()
    return Pos(-bb.center().X, -bb.center().Y, -bb.min.Z) * s


def bad_faces(part, limit=45.0):
    """Faces of a print-orientation part that face down flatter than `limit`
    degrees from vertical and are not on the bed: (deg from vertical, area, point)."""
    lim = -math.cos(math.radians(limit)) - 1e-3
    out = []
    for f in part.faces():
        worst, where = 1.0, None
        for u in (0.0, 0.1, 0.5, 0.9, 1.0):
            for w in (0.0, 0.1, 0.5, 0.9, 1.0):
                try:
                    n = f.normal_at(u, w)
                except Exception:                            # degenerate point (a fillet's pole)
                    continue
                p = f.position_at(u, w)
                if p.Z > 0.05 and n.Z < worst:
                    worst, where = n.Z, p
        if worst < lim:
            out.append((round(90 - math.degrees(math.acos(min(1, -worst))), 1), round(f.area, 2), where))
    return out


def write_print(stem, p, folder):
    export_step(p, folder / f"{stem}.step")
    export_stl(p, str(folder / f"{stem}.stl"))
    bad = bad_faces(p)
    bb = p.bounding_box()
    log(f"{stem}: {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f}, faces {len(p.faces())}, "
        f"overhangs flatter than 45 deg: {len(bad)}")
    for b in sorted(bad, key=lambda t: -t[1])[:10]:
        log(f"    {b[0]:.1f} deg from vertical, area {b[1]} mm2, at ({b[2].X:.1f}, {b[2].Y:.1f}, {b[2].Z:.1f})")


def plate_3mf(items, path):
    """parts side by side on one plate, far enough apart to print by object (bambu_object_gap): a Bambu Studio project with the
    template's settings, print.project on top and each part's own print.<kind>"""
    gap = bambu_object_gap(TEMPLATE)
    widths = [p.bounding_box().size.X for _, p, _ in items]
    x = -(sum(widths) + gap * (len(items) - 1)) / 2
    objs = []
    for (label, p, kind), wd in zip(items, widths):
        objs.append((label, Pos(x + wd / 2, 0, 0) * p, P["print"].get(kind) or {}))
        x += wd + gap
    write_bambu_project([(NAME, objs)], path, template=TEMPLATE, settings=P["print"]["project"])


def precise_volume(s):
    """OCCT's default volume is loose on the arms' spline faces; ask for 1e-6"""
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(s.wrapped, g, 1e-6)
    return g.Mass()


def section_xz(shape, y, step=0.1):
    """the solid's cut at y as a shapely (x, z) region, its edges sampled every ~step (BRepExtrema's
    distance proved unreliable against the arms' spline faces)"""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
    from OCP.gp import gp_Dir, gp_Pln, gp_Pnt
    from shapely.ops import polygonize
    sec = BRepAlgoAPI_Section(shape.wrapped, gp_Pln(gp_Pnt(0, y, 0), gp_Dir(0, 1, 0)))
    sec.Build()
    segs = []
    for e in Compound(sec.Shape()).edges():
        n = max(2, int(e.length / step))
        pts = [e.position_at(i / (n - 1)) for i in range(n)]
        segs.append(LineString([(p.X, p.Z) for p in pts]))
    return unary_union(list(polygonize(unary_union(segs))))


def to_front_poly(poly):
    return SPolygon([to_front(x, y) for x, y in poly.exterior.coords])


def fit_coupon():
    """The arms' outline `slice` tall on a 1.2 sheet, laid flat: lay the driver on its side on
    the sheet, grip between the arms, to check the fit before printing the holder."""
    t, h = 1.2, P["coupon"]["slice"]
    to2 = lambda u, v: (to_front(u, v)[0], to_front(u, v)[1], 0)
    arms = [extrude(profile_face(p, to2), h, dir=(0, 0, 1)) for p in ARMS]
    x0, z0 = min(a.bounding_box().min.X for a in arms), 0
    x1, z1 = max(a.bounding_box().max.X for a in arms), max(a.bounding_box().max.Y for a in arms)
    sheet = Pos((x0 + x1) / 2, (z0 + z1) / 2, t / 2) * Box(x1 - x0, z1 - z0, t)
    c = sheet
    for a in arms:
        c = solid((c + a).clean())
    bb = c.bounding_box()
    return Pos(-bb.center().X, -bb.center().Y, -bb.min.Z) * c


# ---------------------------------------------------------------- build
if __name__ == "__main__" and Path(sys.argv[0]).name == "build.py":
    for sub in ("step", "print", "test-prints"):
        (HERE / sub).mkdir(exist_ok=True)
    body = holder()
    tool = driver()
    bb = body.bounding_box()
    tol = tolerance(body)
    assert tol < 1e-3, f"holder: edge tolerance {tol:.4f} (SolidCraft opens it as an open body)"
    log(f"{NAME}: {W:.1f} wide x {H:.1f} tall plate ({HD['cells']} cells x {ROWS} rows), {B:.3f} thick; arms out to y {YA:.1f}, "
        f"driver's side at y {YT:.1f}; overall {bb.size.X:.2f} x {bb.size.Y:.2f} x {bb.size.Z:.2f}, "
        f"volume {precise_volume(body):.1f} mm3, {len(body.faces())} faces, valid {body.is_valid}, max edge tolerance {tol:.1e}")
    log(f"pockets at x {[round(x, 2) for x in hook_cols]}, hook bottoms z {[round(z, 2) for z in hook_rows]}, seat z {seat_z:.2f}")
    for p in ARMS:
        x0, z0 = to_front(p.bounds[2], p.bounds[1])
        x1, z1 = to_front(p.bounds[0], p.bounds[3])
        log(f"    arm x {x0:.2f} to {x1:.2f}, z {z0:.2f} to {z1:.2f}, outline area {p.area:.1f} mm2")

    # Measured on the solids, not read from the code.
    def gap_at(z):                                   # the cradle's opening across x at height z, on the solid
        cut = body & Pos(XC, (YT + YA) / 2, z) * Box(W - 1, 0.01, 0.01)
        xs = sorted((s.bounding_box().min.X, s.bounding_box().max.X) for s in (cut.solids() if cut else []))
        return [round(b[0] - a[1], 2) for a, b in zip(xs, xs[1:])]
    for z in (1.0, 10.0, 20.0, 30.0, 38.0):
        log(f"    opening at z {z:.0f}: {gap_at(z)}")
    tb = tool.bounding_box()
    log(f"driver stand-in (widths assumed): {tb.size.X:.1f} x {tb.size.Y:.1f} x {tb.size.Z:.1f}, y {tb.min.Y:.2f} to {tb.max.Y:.2f}, "
        f"z {tb.min.Z:.2f} to {tb.max.Z:.2f}")
    grip_gap = min(section_xz(body, y).distance(to_front_poly(SLOT)) for y in (YT + 0.1, (YT + YA) / 2, YA - 1.05))
    log(f"driver vs holder: overlap {overlap(body, tool):.4f} mm3; grip's room to the arms {grip_gap:.3f} on sections of the solid "
        f"(fit_clearance {CR['fit_clearance']}); head to the plate {body.distance_to(PARTS['head']):.3f}; "
        f"battery to the panel face {PARTS['battery'].bounding_box().min.Y:.3f}")
    band = sbox(*CR["band"])
    raw_room = min(section_xz(body, y).distance(to_front_poly(RAW & band)) for y in (YT + 0.1, (YT + YA) / 2, YA - 1.05))
    log(f"smoothed trace (sigma {CR['trace_smooth']}) vs the raw trace: at most {SLOT.exterior.hausdorff_distance(RAW.exterior):.2f} apart; "
        f"room from the raw trace to the arms {raw_room:.3f}")
    hks = hooks()
    log(f"hooks vs holder: {sum(overlap(body, k) for k in hks):.3f} mm3 over {len(hks)} Bridge hook 1Us (ridges "
        f"{pk['ridge']['height']:.2f} tall, room for {dv['notch']['depth'] + pk['side_clearance']:.2f} in a seated hook's notch: "
        f"overlap only if taller)")
    log(f"hooks vs driver: {sum(overlap(tool, k) for k in hks):.3f} mm3")
    export_step(body, HERE / "step" / f"{NAME}.step")
    export_step(tool, HERE / "step" / f"{NAME}_driver_standin.step")
    export_step(Compound(children=[body, *tool.solids(), *hks], label=NAME), HERE / "step" / f"{NAME}_assembly.step")

    # Print orientation: as it hangs, standing on the plate's and the arms' bottoms.
    pb = to_bed(body)
    write_print(f"{NAME}_print", pb, HERE / "print")
    plate_3mf([("holder", pb, "holder")], HERE / "print" / f"{NAME}_all_parts.3mf")
    log(f"{NAME}_all_parts.3mf: the holder, upright")

    # Test prints: the back plate round the first pocket; the cradle's outline laid flat.
    hc = P["coupon"]["half_width"]
    cp = to_bed(solid(body & Pos(hook_cols[0], B / 2 - 0.5, H / 2) * Box(2 * hc, B + 1, H + 2)))
    write_print(f"{NAME}_pocket_coupon_print", cp, HERE / "test-prints")
    plate_3mf([("pocket coupon", cp, "holder")], HERE / "test-prints" / f"{NAME}_pocket_coupon_print.3mf")
    fc = fit_coupon()
    write_print(f"{NAME}_fit_coupon_print", fc, HERE / "test-prints")
    plate_3mf([("fit coupon", fc, "holder")], HERE / "test-prints" / f"{NAME}_fit_coupon_print.3mf")
    (HERE / "report.txt").write_text("\n".join(lines) + "\n")
