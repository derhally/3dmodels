"""Reads a builder's report.txt and says, check by check, whether the part is
fine to print. The builders already measure everything (validity, hooks,
overhangs, the drawer's motion); this only grades those lines.

Each check: {"label", "status": "ok" | "warn" | "fail", "detail"}.
"""
import re

TEST_PRINTS = ("coupon", "fit_test", "snap_test", "stop_test", "band")      # test-prints/ parts: not part of the model


def _nums(text):
    return [float(x) for x in re.findall(r"(-?\d+(?:\.\d+)?) mm3", text)]


def evaluate(kind, report, cfg=None, ok=True, error=""):
    cfg = cfg or {}
    out = []

    def add(label, status, detail):
        out.append({"label": label, "status": status, "detail": detail})

    if not ok:
        add("Build", "fail", error or "build.py stopped")
        return out
    add("Build", "ok", "build.py finished")

    lines = report.splitlines()

    # every solid valid (the builders log "valid True" per part)
    bad = [l.split(":")[0] for l in lines if "valid False" in l]
    n = sum("valid True" in l for l in lines)
    add("Solids", "fail" if bad else "ok", ("not valid: " + ", ".join(bad)) if bad else f"{n} parts, all valid")

    # overhangs on the print parts (test prints left out); faces at expected
    # heights (the arc drawer's 0.4 hull slot roof) are fine to bridge
    flat_ok = cfg.get("expected_flat_z", [])
    worst, notes = "ok", []
    for i, l in enumerate(lines):
        m = re.match(r"(\S+_print):.*overhangs flatter than 45 deg: (\d+)", l)
        if not m or any(t in m.group(1) for t in TEST_PRINTS):
            continue
        faces = []
        for f in lines[i + 1:i + 1 + int(m.group(2))]:
            fm = re.search(r"([\d.]+) deg from vertical, area ([\d.]+) mm2, at \(([-\d.]+), ([-\d.]+), ([-\d.]+)\)", f)
            if fm:
                faces.append((float(fm.group(1)), float(fm.group(2)), float(fm.group(5))))
        odd = [f for f in faces if not any(abs(f[2] - z) < 0.15 for z in flat_ok)]
        part = m.group(1).split("_")[-2]
        if odd:
            area = sum(f[1] for f in odd)
            status = "warn" if area < 25 else "fail"
            worst = "fail" if "fail" in (worst, status) else status
            notes.append(f"{part}: {len(odd)} face{'s' * (len(odd) > 1)} flatter than 45° ({area:.0f} mm²)")
        elif faces:
            notes.append(f"{part}: only the hull slot's roof (a 0.4 mm bridge)")
    add("Prints without supports", worst, "; ".join(notes) or "no face flatter than 45° on any part")
    for l in lines:
        m = re.match(r"\S+_case_print: side wall hexagons: (\d+) tops are flat bridges of ([\d.]+) mm \((\d+) hexagons ([\d.]+) across flats", l)
        if m:
            add("Hexagon side walls", "ok" if float(m.group(2)) <= 8 else "warn",
                f"{m.group(3)} hexagons {m.group(4)} mm across; as the case prints, the top of each is a {m.group(2)} mm bridge")

        m = re.match(r"\S+_print: web honeycomb: (\d+) tops are flat bridges of ([\d.]+) mm \((\d+) hexagons ([\d.]+) across flats", l)
        if m:
            add("Honeycomb arm", "ok" if float(m.group(2)) <= 8 and m.group(1) == m.group(3) else "warn",
                f"{m.group(3)} hexagons {m.group(4)} mm across through the arm's web; as it prints, the top of each is a {m.group(2)} mm bridge")

    # hooks: the builders model the Bridge hook 1U seated in every pocket
    for l in lines:
        m = re.match(r"hooks vs (\w+): ([\d.]+) mm3(?: total)? over (\d+) ?((?:Slot|Bridge) hook \dU)?", l)
        if m:
            per = float(m.group(2)) / max(1, int(m.group(3)))
            what = f"{m.group(3)} {m.group(4)}s" if m.group(4) else f"{m.group(3)} hooks"
            limit = 0.4 if m.group(4) == "Slot hook 2U" else 0.2    # a 2U in a channel sits in two ridge pairs
            add(f"Hooks fit the {m.group(1)}", "ok" if per <= limit else "fail",
                f"{what}, {per:.2f} mm³ overlap each (the snap ridges)" if per > 0.001 else f"{what}, no overlap")

    # segmented pockets (hooks on chosen rows): the part goes straight on held up
    # by segmented.push, then pushes down onto its seats (ridges ride over the heads)
    for l in lines:
        m = re.search(r"segmented fitting, ([\w ]+?)s: held ([\d.]+) high, pushed straight on: worst overlap ([\d.]+) mm3; pushed down "
                      r"[\d.]+: worst ([\d.]+) mm3 per hook.*goes on straight held (never|[\d.]+ to [\d.]+ high)", l)
        if m:
            name, on, down = m.group(1), float(m.group(3)), float(m.group(4))
            good = on < 1e-3 and down <= 1.0
            add(f"Goes on {name}s", "ok" if good else "fail",
                f"in through the windows held {m.group(2)} mm up, then down onto the seats ({down:.2f} mm³ per hook where the snap ridges ride over)"
                if good else f"pushed on: {on:.2f} mm³ overlap, pushed down: {down:.2f} mm³ per hook")

    # grids: seated without play, ridges in their grooves
    for l in lines:
        m = re.search(r"grid vs bin seated: overlap ([\d.]+) mm3.*clearance ([\d.]+)", l)
        if m:
            add("Insert snaps in", "ok" if float(m.group(1)) < 10 else "fail", "spring tabs seat in their grooves")
        m = re.search(r"thinnest rib between holes ([\d.]+), thinnest frame at the edge ([\d.]+)", l)
        if m:
            rib = min(float(m.group(1)), float(m.group(2)))
            add("Insert ribs", "ok" if rib >= 1.6 else "warn", f"thinnest rib {rib:.1f} mm" + ("" if rib >= 1.6 else " (under 4 perimeters)"))

    # lean bins: tips over on the bed?
    for l in lines:
        if l.startswith("on the bed: centre of mass"):
            over = "over the foot" in l
            add("Stands on the bed", "ok" if over else "fail", "centre of mass over the foot" if over else "centre of mass outside the foot: it tips over")
        m = re.search(r"front leans ([\d.]+) deg", l)
        if m:
            a = float(m.group(1))
            add("Front lean", "ok" if a <= 45 else "fail", f"{a:.0f}° from vertical" + ("" if a <= 45 else ", over 45°: needs supports"))

    # arc drawers: the drawer's whole path, and the drawer of the unit above
    moves = [l for l in lines if re.match(r"(closed|open|tilted|pushed): drawer vs housing", l)
             or l.startswith(("tilt sweep", "along the gate", "pulled out", "sliding"))]
    if moves:
        hit = max((x for l in moves for x in _nums(l.split(":", 1)[1] if l.startswith(("closed", "open", "tilted", "pushed")) else l)), default=0)
        add("Drawer moves freely", "ok" if hit < 0.01 else "fail",
            "closed, open, tilted, along the arc and out: no overlap" if hit < 0.01 else f"overlaps {hit:.1f} mm³ somewhere on its path")
    # Gridfinity drawers: each drawer height slides, stops and lifts out; bins and wall load for information
    gf = {}
    for l in lines:
        m = re.match(r"(\d)-row drawer (?:with the tallest bins in its back row|empty), level, closed to the stop: worst overlap ([\d.]+) mm3", l)
        if m:
            gf.setdefault(m.group(1), {})["slide"] = float(m.group(2))
        m = re.match(r"(\d)-row drawer pulled level .* least overlap with the bumps ([\d.]+) mm3; tipped .* pulled 0.3 past: ([\d.]+) mm3", l)
        if m:
            gf.setdefault(m.group(1), {})["stop"] = min(float(m.group(2)), float(m.group(3)))
        m = re.match(r"(\d)-row drawer front lifted at the stop and pulled out .*; (does not come out|comes out lifted ([\d.]+) to ([\d.]+) deg, the front edge up ([\d.]+) to ([\d.]+) mm)", l)
        if m:
            gf.setdefault(m.group(1), {})["lift"] = (m.group(5), m.group(6)) if m.group(3) else None
        m = re.match(r"(\d)-row drawer: .* takes bins (\d+)U with lip \(([\d.]+)\) or (\d+)U without \(([\d.]+)\), ([\d.]+) from pocket floor to roof", l)
        if m:
            gf.setdefault(m.group(1), {})["bins"] = (m.group(2), m.group(4), float(m.group(3)), float(m.group(5)), float(m.group(6)))
        m = re.match(r"(\d)-row drawer: .* flat floor ([\d.]+) thick, ([\d.]+) deep inside to the top of the side walls, ([\d.]+) from the floor to the roof", l)
        if m:
            gf.setdefault(m.group(1), {})["flat"] = (m.group(3), m.group(4))
    if gf:
        ks = sorted(gf)
        hit = max(gf[k].get("slide", 0) for k in ks)
        add("Drawers slide freely", "ok" if hit < 0.01 else "fail",
            ("level from closed to the stop: no overlap" if any(gf[k].get("flat") for k in ks)
             else "level from closed to the stop, with the tallest bins in the back row: no overlap") if hit < 0.01 else f"overlap {hit:.1f} mm³ on the way out")
        hold = min(gf[k].get("stop", 0) for k in ks)
        add("Stop holds", "ok" if hold > 0.3 else "fail",                # one bump alone overlaps 0.48 mm3 at 0.2 past (2 units across)
            "the floor bumps catch the drawer's teeth, level and tipped nose-down" if hold > 0.3 else "a drawer slides past its stop")
        stuck = [k for k in ks if not gf[k].get("lift")]
        add("Drawers lift out", "fail" if stuck else "ok",
            ("stuck behind the stop: the " + ", ".join(f"{k}-row" for k in stuck) + " drawer") if stuck
            else "lift the front " + " or ".join(sorted({f"{gf[k]['lift'][0]} to {gf[k]['lift'][1]} mm" for k in ks})) + " at the stop and pull")
        bare = [l.split(":")[0] for l in lines if re.match(r"\d-row drawer: no label holder", l)]
        if bare:
            add("Label holder", "warn", "none on the " + " and ".join(bare) + ": its front has no room beside the handle at this width")
        if any(gf[k].get("bins") for k in ks):
            # units x 7 mm, + 4.4 for a stacking lip (the Gridfinity spec); the taller of the two stood in the back row for the checks above
            add("Bins", "ok", "; ".join(
                f"{k}-row drawer: {u}U with a lip ({hl:g} mm) or {n}U without ({hn:g} mm), checked with bins {max(hl, hn):g} mm tall ({room:g} mm from pocket floor to roof)"
                for k, (u, n, hl, hn, room) in ((k, gf[k]["bins"]) for k in ks if gf[k].get("bins"))))
        if any(gf[k].get("flat") for k in ks):
            add("Flat floor", "ok", "; ".join(f"{k}-row drawer: {gf[k]['flat'][0]} mm deep to the top of its side walls, {gf[k]['flat'][1]} mm to the roof" for k in ks if gf[k].get("flat")))
    for l in lines:                                  # a depth given in mm rounds down to whole Gridfinity squares
        m = re.match(r"depth limit ([\d.]+): ([\d.]+) squares fit, the case is ([\d.]+) deep \(([\d.]+) to spare\)", l)
        if m:
            add("Depth", "ok", f"{m.group(2)} squares fit in {m.group(1)} mm: the case is {float(m.group(3)):.1f} mm deep, {m.group(4)} mm short of it. "
                               "A flat floor would use it all")
    over = [float(m.group(1)) for l in lines for m in [re.match(r"drawer \d+ lifted .* under drawer \d+ .*: worst overlap ([\d.]+) mm3", l)] if m]
    if over:
        add("Clears the drawer above", "ok" if max(over) < 0.01 else "fail",
            "lifted out under the closed drawer above: no overlap" if max(over) < 0.01 else f"a lifted drawer meets the one above ({max(over):.1f} mm³)")
    for l in lines:
        m = re.match(r"wall load \(estimate, ([\d.]+) kg of contents per row of drawer height\): pull on each of the (\d+) top hooks "
                     r"([\d.]+) N with every drawer closed, ([\d.]+) N with drawer \d+ open", l)
        if m:
            closed, opened = float(m.group(3)), float(m.group(4))
            limit = cfg.get("hook_pull_caution", 50)
            add("Wall load (estimate)", "ok" if opened <= limit else "warn",
                f"about {closed:.0f} N on each of the {m.group(2)} top hooks with {m.group(1)} kg per row in every drawer, {opened:.0f} N with the tallest drawer "
                f"open" + ("" if opened <= limit else f". Over {limit} N: load it lightly or hang it under other parts. No hook has been pull-tested yet"))
    # support bracket: what one arm holds before its hook reaches the caution line (the builder's rough sum)
    for l in lines:
        m = re.match(r"arm load \(estimate\): .* pulls it ([\d.]+) N per kg, so ([\d.]+) N \(my caution line\) is ([\d.]+) kg on one arm's tip "
                     r"or ([\d.]+) kg spread evenly", l)
        if m:
            add("Arm load (estimate)", "ok",
                f"about {m.group(3)} kg resting on one arm's tip, or {m.group(4)} kg spread along it, pulls its hook {m.group(2)} N, the caution line. "
                "More arms share the load. No hook has been pull-tested yet")
    n_arms = next((m.group(1) for l in lines for m in [re.match(r"support arms: (\d+) under the case", l)] if m), None)
    for l in lines:
        m = re.match(r"wall load with the arms \(estimate, drawer \d+ open at its stop\): ([\d.]+) N on each arm's hook if the arms take all the tipping "
                     r".*, or ([\d.]+) N on each top hook and ([\d.]+) N on each arm's hook if they share .*; without arms ([\d.]+) N", l)
        if m:
            alone, top, shared, without = (float(x) for x in m.groups())
            limit = cfg.get("hook_pull_caution", 50)
            short = without > limit and alone > limit
            if without <= limit:                      # the case holds on its own hooks; the arms are extra
                add("Support arms (estimate)", "ok",
                    f"{n_arms} arms under a case its own hooks already hold ({without:.0f} N per top hook with the tallest drawer open). "
                    f"Sharing as one body: {top:.0f} N per top hook and {shared:.0f} N per arm hook")
            else:
                add("Support arms (estimate)", "warn" if short else "ok",
                    f"{n_arms} arms, tallest drawer open: between {shared:.0f} N on each arm's hook (sharing with the case's {top:.0f} N per top hook) and {alone:.0f} N "
                    f"(the arms taking all the tipping); {without:.0f} N per top hook without them"
                    + (f". Over {limit} N either way: add arms or load it lightly. No hook has been pull-tested yet" if short else ""))
    for l in lines:
        if l.startswith("drawer of the unit above"):
            hits = re.findall(r"(\w+(?: [\d.]+)?): ([\d.]+), [\d.]+", l.split("):", 1)[1])
            bad = [(s, float(v)) for s, v in hits if float(v) > 0.01]
            add("Clears the drawer above", "warn" if bad else "ok",
                ("its scoop meets the drawer above at the end of the pull (" + ", ".join(s for s, _ in bad) + "), as on main's drawers") if bad
                else "the scoop clears the drawer above all the way out")
    return out
