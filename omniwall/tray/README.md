# Omniwall wall trays

Low trays for small parts that hang on the panel next to the arc drawers, on
the same hooks. They are one row tall and 65 mm deep (60 until 2026-10-27), so
they line up with the 65 mm drawer housings and tile with them (width = cells ×
25.4 − 0.3). The
brief: minimal, no sharp edges, a lip so nothing falls off, curved insides for
scooping, and low side walls (trays, not bins). Every outside edge is rounded,
the side walls fall from the back wall to the lip in one S-curve, and the
outside bottom edge is a 45° chamfer rolling into a 4 mm radius. The back wall's top is flat: the S starts
its bend just in front of it.

Four trays, picked from five concepts
([concept sheet](https://claude.ai/artifact/KD8Tn5Qnvgaf2kHGjBgh8A)):

| Tray | Folder, file prefix | W × D × H, mm | Lip | Inside | Hook columns |
|---|---|---|---|---|---|
| Cove 3 × 1 | [`cove-3x1x65/`](cove-3x1x65/), `tray_cove_3x1x65_*` | 75.9 × 65 × 25.1 | 14.2 | flat 3 mm floor, R10 cove into every wall | 2 |
| Ramp 3 × 1 | [`ramp-3x1x65/`](ramp-3x1x65/), `tray_ramp_3x1x65_*` | 75.9 × 65 × 25.1 | 10 | level 2.4 mm floor (tilted 6° until 2026-12-05), R10 into the back wall, a round bead into the front wall | 2 |
| Ramp 6 × 1 | [`ramp-6x1x65/`](ramp-6x1x65/), `tray_ramp_6x1x65_*` | 152.1 × 65 × 25.1 | 7.5 | the Ramp with less scoop: level floor (3° tilt until 2026-12-05), R5 into the back wall | 5 |
| Shelf 8 × 2 (Ramp) | [`ramp-8x2x120/`](ramp-8x2x120/), `tray_ramp_8x2x120_*` | 202.9 × 120 × 50.5 | 25 | a deep shelf built like the Ramp: level 2.4 mm floor, R8 into the back wall, two rows tall, side walls tall almost to the front | 7 (Slot hook 2U) |
| Lift-out dish 3 × 1 | [`dish-3x1x65/`](dish-3x1x65/), `tray_dish_3x1x65_*` | cradle 75.9 × 65 × 25.1, dish 70.3 × 51.7 × 12.6 | cradle 7, dish 15 | loose dish with R7.5 coves and a 3 mm pour dip in its front lip, 0.4 mm clearance in the cradle | 2 |

The 8 × 2 shelf (Zeid, 2026-12-04: "a shelf similar to the ramp, around 120
mm deep and 8 cells wide") is two rows tall so the hooks carry its 120 mm
cantilever with a ~32 mm lever arm instead of ~14 with one row (under half the
pull on each hook head). Its 25 mm front lip works as a beam between the side
walls, which stay tall until 112 mm out. Its floor is level (Zeid). Linear FEA
of the part as printed (PETG E 1500 MPa, 2 walls and shells at full stiffness,
15 % infill inside, back face held), 3 kg spread over the floor: 0.36 mm sag at
the front centre, 0.67 mm at worst mid-floor. With the Ramp's tilted floor and
10 mm lip it was 1.9 mm at the front. Play in the hooks adds about 0.3 mm of
tilt. It prints with 3 walls (set in its 3MF), and its 3MF has a second plate
with the 7 Slot hook 2Us it hangs on (flat, 0.12 mm layers, 5 walls, as
`../hook/` prints them).

The Ramps' front inside corners keep a small crease where the floor
meets the rounded corners (the cove fillet fails there).

## Hardware

Hooks only, no screws: a Bridge hook 1U or a Slot hook 1U (`../hook/`) in every
slot column inside the tray (2 for 3 cells, 5 for 6 cells), all in the same
slot row. The two-row shelf hangs on 7 Slot hook 2Us, one per slot column,
each running through both rows (its 3MF's second plate); two Bridge hook 1Us or
Slot hook 1Us per column fit its pockets too. Each pocket has a 1 mm notch
over its seat for Slot hook 1U's tooth.

## How it hangs

The back wall is 10.075 mm thick and carries one dovetail pocket per slot
column, the same pocket as the drawer housings (`dovetail_mount` in
`../panel.yaml`, built by `pocket_void()` in `../hook_geometry.py`, with the
housing's print-tested flank gap, and 0.40 mm snap ridges, print-tested upright:
the housing's 0.53 mm jammed printed upright). Each pocket is open at the bottom
and closed at the top; slide the tray down onto the hooks until the snap ridges
click into the hooks' notches. The tray's bottom edge sits on a
peg-hole row, so the hooks sit 3.3 mm above it, as in a drawer housing's bottom
row.

Because the trays print upright, the pocket's closed top is a 45° gable instead
of a flat bridge. The gable passes through the hook's top corners at the seat
height (21.0 mm), so the tray hangs exactly where a flat seat would put it; it
meets the pocket walls 0.25 mm lower. The pocket's spine channel keeps
`panel.yaml`'s 0.15 mm clearance rather than the housing's −0.1 mm, which only
works with the gable a housing printed on its back has behind the lips.

## Printing

Every part prints upright, as it hangs, with no supports (checked face by face
on the print-orientation parts: nothing faces down flatter than 45° from
vertical). PLA or PETG, 0.2 mm layers, 3+ walls.

- `print/`: STEP and STL of each part laid as on the bed (front toward the
  plate's front, so Bambu Studio's seam at "back" lands on the back wall), and one
  `*_all_parts.3mf` with every part on one plate (the dish tray's cradle and
  dish side by side, far enough apart to print by object).
- `step/`: the parts in place for CAD, and `*_assembly.step` with the Bridge
  hook 1Us they hang on.
- `test-prints/` (git-ignored, written by `build.py`): a pocket coupon, the back
  wall round one pocket, printed upright like the tray. Print it first to check
  the snap before a whole tray: the drawer housings' pockets were tested printed
  on their back, not upright.

## Building

`params.yaml` holds the shared values with their sources; each tray folder's
`params.yaml` sets its style and only what differs (the 6-cell Ramp sets
`cells: 6` and its shallower ramp). From this folder:

```
uv run --no-project --python 3.12 --with build123d --with pyyaml python build.py ramp-6x1x65
```

It writes the folder's `step/`, `print/`, `test-prints/` and `report.txt`. The
report has the measured checks: pocket gables and their heights, hooks against
the tray (only the snap ridges' 0.07 mm³ per ridge into the notches), dish
against cradle, and the overhang check on every print part.
