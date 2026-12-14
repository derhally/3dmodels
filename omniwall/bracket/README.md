# Omniwall support bracket

Separate arms that hang under any Omniwall part and hold its bottom up. Zeid,
2026-12-14: "is the bracket just a separate piece that I can add and then add
whatever drawer on top of it?", "can i use the bracket for any other omniwall
model, like the 120mm shelf?", "it can be multiple brackets under the item that
needs support". Own design; built and CAD-checked, not printed yet.

One arm goes in one slot column, on one Slot hook 2U, in the two rows right
under the part. Its flat top lies 0.1 mm under the part's bottom, so a loaded
part settles onto it. Every Omniwall part's bottom sits at the same height
against the rows (0.15 above a row line), so the same arm fits under trays, the
shelf, bins, drawer housings and the Gridfinity cases and sleeves. Use two near
the part's ends, or more across: arms are 24 mm wide and slot columns 25.4
apart, so they can hang in neighbouring columns.

| Size | Folder, file prefix | W × reach × H, mm | Hook |
|---|---|---|---|
| 2 rows, 120 reach | [`2x120/`](2x120/), `bracket_2x120_*` | 24 × 120 × 50.7 | 1 Slot hook 2U per arm |

The configurator (`../../configurator/`, type "Support bracket") builds other
reaches (40 to 300 mm), 3-row arms and any count of arms in the 3MF. The Gridfinity
drawer builder adds arms of its own depth to its 3MF (`support_arms` in
`../gridfinity-drawer/params.yaml`, "Support arms" in the configurator).

## Shape

A wedge in outline: the top is flat from the panel out to the reach and 6 mm thick at the
tip, the underside slants back to a 12 mm foot against the panel.

Zeid, 2026-12-14: "can we have the support bracket have a cutout to reduce the
amount of filament, maybe use honeycomb?" `arm.style: honeycomb` (the default)
cuts the wedge down to a T-beam: the flat top stays as a flange 3 mm thick and
the full 24 mm wide, the back stays a block 14 mm deep round the pocket, and
between them only a 3.4 mm web is left down the middle, with a bead 8 mm wide
along the slant and 7 mm hexagons through the web (the Gridfinity cases'
pattern). Hexagons straight through the solid wedge would have added plastic,
not saved it: the wedge prints with 15 % infill inside, and every hole would
get its own walls through the full width. `arm.style: solid` keeps the plain
wedge, which is stiffer against a knock from the side. Both hold the same load,
because the hook sets the limit.
 A dovetail
pocket runs up its back from the open bottom to a seat in the top row, with a
snap ridge pair in each of the hook's two rows (the trays' print-tested upright
pocket, ridges 0.40). One round runs along each side of the underside, from the
foot along the slant and up the tip; the top's edge has a 45° chamfer because it
lies on the bed.

## What it holds (a rough sum, nothing pull-tested)

A loaded arm turns on its bottom edge against the panel, and its hook holds the
panel 37.4 mm above that edge (2 rows; 62.8 mm with 3 rows). A weight resting
on the tip pulls the hook by weight × reach / 37.4. With 50 N per hook as a
caution line (my own number; no hook has been pull-tested):

| Reach | 2 rows: at the tip / spread along the arm | 3 rows |
|---|---|---|
| 80 | 2.4 kg / 4.8 kg | 4.0 / 8.0 |
| 120 | 1.6 / 3.2 | 2.7 / 5.3 |
| 200 | 1.0 / 1.9 | 1.6 / 3.2 |
| 300 | 0.6 / 1.3 | 1.1 / 2.1 |

That is per arm, and only the share of the weight that rests on the arm: the
part above still hangs on its own hooks. Under a part that tips forward (a
drawer case with a drawer pulled out), the arms take the tipping instead: one
2-row arm takes 1.9 N m at 50 N on its hook, whatever its reach, so a longer arm
does not help there; more arms or 3-row arms do. The arm itself is far stronger
than its hook (a solid 24 × 50 section at the wall).

## Printing

Top face down on the bed, the length along the bed's depth. Nothing overhangs
this way up: the pocket's seat is a floor, the slant faces up, and the layers
run along the arm, so the pull along the top stays inside the layers. On the
honeycomb arm the web stands on the flange, the bead flares out from it at 45°,
and each hexagon's top is a 4 mm bridge. PETG,
0.2 mm layers, 4 walls (set in the 3MF). The arms are separate objects, one to a
plate: printing by object, Bambu Studio refuses a second part beside one taller
than the gantry rod's 47.4 mm clearance, and an arm stands 50.7. The Slot hook
2Us are on a plate of their own with the hooks' settings (0.12 mm layers, 5
walls). Sliced with Bambu Studio on zd-01 (2026-12-14), one arm, no warnings and no
supports:

| Arm | Honeycomb | Solid |
|---|---|---|
| 120 reach, 2 rows | 1 h 18 min, 26.2 g | 1 h 13 min, 37.5 g |
| 222 reach, 2 rows | 1 h 40 min, 41.1 g | 1 h 33 min, 63.8 g |
| 150 reach, 3 rows | 1 h 59 min, 39.1 g | 1 h 47 min, 64.2 g |

So the honeycomb arm takes 30 to 39 % less plastic and 5 to 12 minutes longer
(more wall, less infill). A Slot hook 2U is 11 min and 1.2 g. With 3 walls in
place of 4 the 120 honeycomb arm sliced at 23.3 g (an experiment; the 3MF sets 4).

## Files

- `params.yaml`: every dimension, with where it came from. `2x120/params.yaml`: that size's overrides.
- `arm_geometry.py`: the arm, shared with builders that add arms to their own 3MF.
- `build.py <folder>`: writes the folder's `step/`, `print/` and `report.txt`.
