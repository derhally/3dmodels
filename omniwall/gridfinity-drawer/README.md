# Omniwall deep Gridfinity drawer

A case 7 cells wide (4 to 12 on request) and about 229 mm deep that hangs on the Omniwall hooks, with
drawers that slide straight out (no tilt) and carry a Gridfinity baseplate in
their floor: 4 × 5 units, wall to wall, nothing wasted. One drawer in a case is
a sleeve; several on fixed 3 mm shelves are a cabinet. Each drawer is 1, 2 or
3 panel rows tall. `params.yaml` holds every dimension with its source and
`build.py <size folder>` makes all the files from it.

**Status: designed and checked in CAD on 2026-12-13. Nothing has been printed
yet.** Print the stop test first (see below).

| Folder | Drawers, top to bottom | Case W × D × H, mm | Drawer height | Tallest bins | Hooks |
|---|---|---|---|---|---|
| [`1/`](1/) | 1 row (sleeve) | 177.5 × 228.6 × 25.1 | 20.6 | 2U with a lip | 6 Slot hook 1U (too short for a 2U) |
| [`2/`](2/) | 2 rows (sleeve) | 177.5 × 228.6 × 50.5 | 46.0 | 5U with a lip, 6U without | 6 Slot hook 2U |
| [`3/`](3/) | 3 rows (sleeve) | 177.5 × 228.6 × 75.9 | 71.4 | 9U with a lip, 10U without | 6 Slot hook 2U, top two rows |
| [`1-1-1-1/`](1-1-1-1/) | 1, 1, 1, 1 | 177.5 × 228.6 × 101.3 | 21.07 each | 2U with a lip | 6 Slot hook 2U (top two rows) and 6 Slot hook 1U (bottom row) |
| [`1-1-2-2/`](1-1-2-2/) | 1, 1, 2, 2 | 177.5 × 228.6 × 152.1 | 21.07 and 46.47 | 2U with a lip / 5U with a lip, 6U without | 12 Slot hook 2U, top two and bottom two rows |

Every drawer is 172.0 wide and 218.0 long (220.4 with the label holder), 168 ×
210 inside. A size is a folder whose `params.yaml` sets `unit.bays`, the
drawers from the top down; any list of 1s, 2s and 3s up to 6 rows builds. The
configurator (`../../configurator/`) offers the same as the type "Gridfinity
drawer".

## Why these sizes

Omniwall widths step by 25.4 and Gridfinity by 42. Seven cells are 177.5 outside
and four Gridfinity units are 168.0 inside; the 4.75 left on each side is one
case wall (2.4), the sliding gap (0.35) and the drawer wall (2.0). Five units
deep plus the back plate (10.075), the rear wall and the 6 mm front plate make
228.6 from the panel.

In a cabinet every bay is rows × 25.4 − 3.825 tall, whatever the mix, so a
1-row drawer fits any 1-row bay of any cabinet. The shelves are 3.0 thick
(Zeid, 2026-12-13; they were 1.6). What the bays and the shelves leave over is
split between the roof and the floor: 3.0 each with four drawers, so a
4-drawer cabinet is 3 mm all round except its 2.4 side walls (2.175 with two
drawers, 2.59 with three, 3.825 with six). A sleeve keeps a 2.0 roof and
floor, so its bay is rows × 25.4 − 4.3 and its drawer is 0.475 lower than a
cabinet's: the two do not swap. A 1-row sleeve with a 3.0 roof and floor would
no longer take 2U bins with a lip.

The side walls stay 2.4 at 7 cells: 177.5 less the 168.0 of four Gridfinity
units leaves 4.75 a side for the case wall, the 0.35 sliding gap and the 2.0
drawer wall.

The thicker shelves cost the cabinet drawers one bin size. A drawer tilts out
past its stop only with about 1 mm of air over its back-row bins, so a 1-row
drawer takes 2U bins with a lip (no longer 3U without), a 2-row drawer 5U with
a lip or 6U without (no longer 6U with a lip), a 3-row drawer 9U with a lip or
10U without.

## Bin heights

Zeid, 2026-12-14: "can you document the z units for each height drawer with
the grid". This is for drawers with the Gridfinity floor; a flat floor has no
grid (see "Flat drawer floor").

A Gridfinity bin is measured in units of 7 mm from the bottom of its foot. The
foot stands on the pocket floor, 0.8 above the drawer's underside, and the bin
has to pass under the roof of its bay:

| Drawer | Pocket floor to roof, sleeve / cabinet | Tallest bin, mm | Spec bin with a stacking lip (units × 7 + 4.4) | Spec bin without a lip (units × 7) | Bin that is units × 7 + 4.85 |
|---|---|---|---|---|---|
| 1 row | 20.30 / 20.77 | 18.85 | **2U** (18.4) | **2U** (14.0) | **2U** (18.85) |
| 2 rows | 45.70 / 46.17 | 42.0 | **5U** (39.4) | **6U** (42.0) | **5U** (39.85) |
| 3 rows | 71.10 / 71.57 | 70.0 | **9U** (67.4) | **10U** (70.0) | **9U** (67.85) |

- **Tallest bin** is the height the build has checked: it stands bins that
  tall in the back row and tests that the drawer slides to its stop, holds
  there and still lifts out over the stop (the lift tips the drawer 2 to 3
  degrees, which is what needs the air over the back row). A bin of any make
  up to that height fits; measure its total height in the slicer. The 18.85 of
  the 1-row drawer was checked separately for the last column (sleeve and
  cabinet, 2026-12-14); the build itself checks 18.4.
- **The last column** is for generators that make a bin units × 7 + 4.85 tall
  whether the lip is on or off, so the lip setting changes nothing. Zeid's
  bins are like that: his `box-1-1-3` measures 25.85 and `box-1-1-5` 39.85
  (2026-12-14). With those use 2, 5 and 9 units; one more (3U 25.85, 6U 46.85,
  10U 74.85) is taller than the bay.
- A sleeve (one drawer in its own case) has 0.47 less room than a cabinet bay.
  The numbers above hold for both.
- Across, any standard 42 mm foot fits: the pockets are 41.6 wide at the top
  and 36.3 at the floor. Zeid's 1 × 1 bins are 41.38 wide with a 4.75 foot and
  clear the pocket by 0.31 a side at the least.
- A bin one size too tall can still go in the front rows if the drawer never
  has to come out, but the build does not check that, so it is not in the
  table.

`build.py` works the two spec columns out for every drawer (`gridfinity.
height_unit` 7.0 and `gridfinity.lip` 4.4 in `params.yaml`) and writes them to
`report.txt` as "takes bins …"; the configurator shows the same under "Bins".

## Other depths

Zeid, 2026-12-14: "I'd like to be able to control the depth by # of gridfinity
squares or by mm". `gridfinity.deep` takes 2 to 7 squares; the case reaches
squares × 42 + 18.575 from the panel:

| Squares | 2 | 3 | 4 | **5** | 6 | 7 |
|---|---|---|---|---|---|---|
| Case depth | 102.6 | 144.6 | 186.6 | 228.6 | 270.6 | 312.6 |

`unit.depth` (mm) takes its place when set: the furthest the case may reach.
With the Gridfinity floor the builder fits as many squares as that allows and
ends the case where they end (240 gives 5 squares, 228.6); with the flat floor
the case is exactly that deep. The drawer always keeps its last 43.5 mm in the
case at the stop, so a 2-square drawer opens 48.5 mm and a 7-square one 258.5.
The case prints on its back, so its depth is the print height: 7 squares
(312.6) is the most the H2C's 325 takes. Built and CAD-checked at every count
and at 200, 240 and 300 mm; only 5 squares is sliced.

## Support arms

Zeid, 2026-12-14: "having the bracket as an option is good for the case to rest
on regardless". `support_arms.count` adds that many of [`../bracket`](../bracket/)'s
arms under the case: in the assembly, in the 3MF (separate objects, one
to a plate, with a Slot hook 2U each) and in the wall load sum. Each arm
goes in a slot column in the two rows below the case, both end columns first,
and reaches to 2 mm behind the case's front, so it also lies under the front
edge an open drawer bears on. The report gives the pull on the hooks two ways,
because how the arms and the case's own hooks share the tipping depends on play
that is not measured: the arms taking all of it, and both sharing as one body.
Under a 1-row sleeve the arms likely take most (the sleeve's own hooks hold it
only 12 mm above its bottom edge): with the build's 1.5 kg per row and the
drawer open, 67 N per arm hook with two arms, 33 N with four, against 69 N per
top hook with none. Nothing is pull-tested.

## Other widths

`unit.cells` takes 4 to 12 cells (304.5 mm, the widest that fits the H2C bed).
The builder fits as many Gridfinity units across as it can and puts the spare
width into the case's side walls. Built and CAD-checked at every width as a 1 + 2
cabinet; none of them sliced on their own or printed.

| Cells | Case width | Units across | Case side walls |
|---|---|---|---|
| 4 | 101.3 | 2 | 6.3 |
| 5 | 126.7 | 2 | 19.0 |
| 6 | 152.1 | 3 | 10.7 |
| **7** | 177.5 | 4 | 2.4 |
| 8 | 202.9 | 4 | 15.1 |
| 9 | 228.3 | 5 | 6.8 |
| 10 | 253.7 | 5 | 19.5 |
| 11 | 279.1 | 6 | 11.2 |
| 12 | 304.5 | 7 | 2.9 |

Under 7 cells a 1-row drawer has no label holder (no room beside the scoop). 4
and 5 cells have a single stop bump under their one inner ridge line. Over 9
cells the 3 mm shelves and the drawer floors span up to 300 mm; how much they
bow under load is not known.

## The stop

Three bumps 1.0 high stand on each bay floor just behind its front edge, under
the drawer's inner Gridfinity ridge lines. Under the drawer a groove runs along
each of those lines with one tooth left standing in it, 34.5 from the rear. Pull
the drawer and the teeth meet the bumps after 174.5 mm (80 %): rows 1 to 4 are
out in the open and 43.5 mm stays in the case. To take the drawer out, lift its
front 8 mm at the stop and pull. Pushed back in, the teeth ride over the bumps on
their ramps.

`build.py` checks this for every drawer height with the tallest bins standing in
the back row: sliding level (no overlap), pulled past the stop level and tipped
nose-down (the bumps hold), lifted 1.8 to 2.5° and pulled out (free at 2.0 to
2.2°), and lifted out under the closed drawer above.

## Flat drawer floor

`drawer.floor: flat` in a size folder (or "Drawer floor: Flat" in the
configurator) leaves out the baseplate: the drawer gets a plain floor 3.5 mm
thick (the stop groove, its 45° gable and a 0.8 skin), 1.75 mm lower than the
baseplate's ridge tops. Inside, to the top of the side walls: 15.58, 40.98 and
66.38 mm in a cabinet's 1-, 2- and 3-row drawers. Width, depth and the stop do
not change, so a flat drawer and a Gridfinity drawer fit the same case.

## Handle

`drawer.handle` (or "Handle" in the configurator) picks the pull (Zeid,
2026-12-13). `scoop`, the default, is the arc drawer's scoop, its back plate
set 2 mm into the drawer front. `u` is a curved U handle on a flat front with
no inset: a bar 9 mm thick and 12.7 mm tall bent into a U seen from above,
73 mm wide, standing 22 mm out with 13 mm clear behind it. Its two legs end on
the front and hold the arc drawer plate handle's sockets, so it clips on with
the same snap pins (pin C with its full-length neck) through the same two
holes. It sits 4 mm under the front's top on every drawer, which is the middle
of a 1-row front; the label holder goes beside it on a 1-row drawer and under
it from 2 rows up. It prints lying flat on its top, so the layers run along
the bar and the legs. `u_handle.corner` sets the outside corner radius (null =
as round as fits, 16). Settings in `u_handle:`. Not printed yet.

## Hexagon side walls

`sides.pattern` (or "Side walls" in the configurator) cuts hexagons through
the case's two side walls (Zeid, 2026-12-13). `bays`, the default, puts a
field of 7 mm hexagons beside each drawer and leaves the wall solid where a
shelf, the roof or the floor joins it; `whole` runs 10 mm hexagons over the
whole side and cuts into about half of each shelf joint. The drawers stay
closed. The hexagons' flats face the back and the front, so as the case prints
on its back each one has upright sides, four 30° slopes and one bridge across
its top (4.0 mm, or 5.8 mm for `whole`). A build takes two to three times as
long, and the case STEP grows from 0.9 to 6.5 MB. `none` leaves the walls
solid. Not printed yet.

## How it hangs

Hook pockets as the arc drawer housing's (it prints on its back the same way):
six columns, one at every seam between cells. The case is made for the Slot
hook 2U (Zeid, 2026-12-13), which holds in two rows of slots:

- 1 row: too short for a 2U (the hook is 2 rows tall), so a Slot hook 1U in each column.
- 2 rows: one channel per column with a 2U in it; the case slides down onto them.
- 3 rows: a 2U in the top two rows of every column.
- 4 rows: the same, plus a Slot hook 1U in the bottom row (Zeid, 2026-12-13).
- 5 and 6 rows: a second 2U in the bottom two rows instead.

From 3 rows the case goes on through windows in its back: hold it 16.7 mm
high, push it on, push it down. Each seat is the one print-tested for Slot
hook 1U (16.3 mm of dovetail lips with a snap ridge pair under the seat, which
grip the top of the 2U's head); the window under the lips is one row longer so
the 2U's longer head goes in. That longer window is why the second seat needs
3 rows of distance: a 3-row case hangs on the top hooks alone, and in a 4-row
case the second seat lands on the bottom row, where only a 1U has room. Slot
hook 1U and Bridge hook 1U fit every seat. The 3MF carries the hooks on plates
of their own, one per hook kind.

`unit.channel_rows` (default `[1, 2]`) lists the case heights that get one
channel down each column instead. Adding 4 hangs a 4-row case on two 2Us a
column: it is lifted about 102 mm and slid down over both, rests on the top
one, and needs that much free panel above it. Built and checked in CAD only.

`report.txt` ends with a rough wall load sum (1.5 kg of contents per row of
drawer height, every drawer full, the tallest one open): 22 to 23 N on each top
hook for the cabinets, 40 to 44 N for the 2- and 3-row sleeves, 70 N for the
1-row sleeve. No hook has been pull-tested, so these have no limit to compare
with yet. The 1-row sleeve has the least leverage: hang it under other parts or
load it lightly.

## Printing

No supports. The case prints on its back, 228.6 mm tall, with the arc housing's
hull slot round the back plate. Drawers print upright. Scoop, pins and label
holder are the arc drawer's, so its printed scoops, pins and labels fit. The
all-parts 3MF has the case, each drawer and the scoops with their pins on plates
of their own (the template prints by object), 3 walls on case and drawers.

`test-prints/<prefix>_stop_test.3mf` (git-ignored, rebuilt by `build.py`) holds
the front 60 mm of the lowest bay and the rear 60 mm of its drawer: enough to
try the stop, the lift-out and the sliding fit before printing a whole case.

## Not known yet

- Whether the 1.0 mm bumps feel like a firm stop in PETG and how the lift-out
  feels in the hand.
- How much a 3 mm shelf bows under a full drawer. The drawer carries its load
  to the case's side walls through its own walls, but a heavily loaded drawer's
  floor can press on the shelf's middle and bring it closer to tall bins below.
- Hook pull-out strength (see above).
