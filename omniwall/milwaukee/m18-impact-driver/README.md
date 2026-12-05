# Omniwall impact driver holder (Milwaukee M18 3650-20)

A holder for the Milwaukee M18 compact brushless 1/4" impact driver (3650-20).
The driver hangs on its side with the nose to the left, and it slides into the
cradle from the front. The front arm cups the trigger and the bottom of the
trigger guard. The back arm runs up the back of the grip to just under the head.
The grip narrows below the trigger, so the tool can't drop through.


| | |
|---|---|
| Size | 101.3 × 57.8 × 50.5 mm (W × D × H): a 4 × 2 back plate with the two cradle arms |
| Hooks | 3 columns × 2 rows, Bridge hook 1U or Slot hook 1U (or a Slot hook 2U per column) |
| Files | `m18_impact_holder_*` |

## Fit

`traced_3650_outline.json` is the driver's side outline. It was traced from a
photo of the driver lying on letter paper, rectified from the paper's edges.

The phone was close, so edges further from the paper read larger: the photo has
the head 20% too long. The outline is scaled 0.897 to Zeid's caliper
measurements of the grip, front to back: 46.2 just under the trigger and 43.7
about 30 mm lower. The cradle only touches the grip and the trigger guard, so
those set the scale. The silver gear case and the bit holder are left out.

The arms are a block cut by the outline (`band` in `params.yaml`). The block runs
from 7 mm in front of the trigger to 7 mm behind the grip, and from 7 mm under
the trigger to just under the head. The photo trace's pixel steps are smoothed
out first (`trace_smooth`, a 1.5 mm Gaussian along the outline) so the arms'
curves are smooth. The outline has 0.8 mm clearance all round
(`fit_clearance`), since the trace is good to about 1 mm. Corners are rounded
with a 1.5 mm radius, the front edges with 1 mm, and the bed corners are
chamfered 0.5 mm.

The opening is 48.8 mm at the bottom and widest (79.4 mm) at the top, in front of
the trigger guard. The driver rests on the front arm under the trigger guard, and
the bulge at the back of the head sits on the back arm.

The handle is 34.4 mm thick (measured). The driver's side is 21.8 mm out from the
panel (`tool_face`), and the arms run out to 57.8 mm. That leaves the head (2.1 in, 53.3 mm wide by Milwaukee's spec) clear of
the plate, and an M18 compact pack clear of the panel if a battery stays on.

**Assumed:** the head and battery stand out evenly on both sides of the handle,
and the battery is 76 mm wide (M18 compact pack).

## How it hangs

It hangs like the trays and tool bins. The back plate has a dovetail pocket for
each slot column (`dovetail_mount` in `../../panel.yaml`, built by
`pocket_void()` in `../../hook_geometry.py`). Each pocket is open at the bottom
and closed at the top with a 45° gable, with a pair of 0.40 mm snap ridges in
every row. Slide the holder down onto the hooks until the ridges click.

## Printing

It prints upright, as it hangs, standing on the plate and the arms' feet. The
Nothing faces down flatter than 45°, which
was checked face by face on the print part.

- `print/`: STEP and STL laid as on the bed, with the front toward the plate's
  front, so Bambu Studio's "back" seam lands on the back plate.
  `m18_impact_holder_all_parts.3mf` is a Bambu Studio project with the settings
  in [`../../../bambu/`](../../../bambu/), plus the `print` section of
  `params.yaml` on top: 15% zig-zag infill, 4 walls, Arachne, seam at the back,
  0.2 mm layers.
- `step/`: the holder in place, a stand-in for the driver, and
  `m18_impact_holder_assembly.step` with the driver and the Bridge hook 1Us.
- `test-prints/` (git-ignored, written by `build.py`):
  - `*_fit_coupon_print.*`: the arms' outline, 8 mm tall, on a 1.2 mm sheet,
    laid flat. It shows the holder from the wall side, so lay the driver on it
    nose right, with the grip between the arms, to check the fit before printing
    the holder.
  - `*_pocket_coupon_print.*`: the back plate around one pocket, to check the
    hook snap.

## Building

From this folder:

```
uv run --no-project --python 3.12 --with build123d --with pyyaml --with shapely python build.py
```

It writes `step/`, `print/`, `test-prints/` and `report.txt`. The report has
the measured checks:

- the opening across the cradle at several heights;
- the clearance from the outline to the arms, measured on sections of the solid;
- the gaps from the head to the plate and from the battery to the panel;
- the hooks against the holder (they overlap only at the snap ridges);
- the overhang check on every print part.
