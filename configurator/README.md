# Omniwall configurator

A page on the catalog site ("Build your own") where you pick an Omniwall part
(tool bin, lean bin, tray, shelf, support bracket, arc drawer or Gridfinity drawer), set its width,
height, depth and insert, and build it in the browser. It runs the builders' own `build.py`
through build123d on [OCP.wasm](https://github.com/yeicor/OCP.wasm)
(OpenCascade compiled to WebAssembly, in Pyodide), so you get the same parts,
the same checks and the same Bambu Studio 3MF (H2C settings) as a build on your
computer. Nothing is pre-built and no server is needed.

## How a choice becomes a model

- `options.yaml` lists what the page offers per type and what each choice
  writes into a size folder's `params.yaml` (such as `bin: {cells: 4}`). The
  builder's shared `params.yaml` supplies everything else, as it does for the
  size folders on main.
- `configure.py` writes that size folder (`<builder>/configured/`, git-ignored)
  and runs the builder's `build.py` on it.
- `checks.py` grades the build's `report.txt`: valid solids, no face flatter
  than 45 degrees, hooks fit, a tall part goes on its hooks, the insert snaps in,
  the lean bin stands, the drawer moves freely. A failed check says not to print it.

Gridfinity drawer: the page asks the width in cells (4 to 12; the builder fits
as many Gridfinity units across as it can) and how many 1-, 2- and 3-row drawers the case
holds (6 rows in all at most) and which end the tall ones go; that becomes
`unit.bays` in `omniwall/gridfinity-drawer`. Its checks: every drawer height
slides, stops and lifts out, a lifted drawer clears the one above, and a rough
wall load sum (a caution over 50 N per top hook; no hook is pull-tested yet). Drawer floor
picks the moulded Gridfinity base or a flat floor (`drawer.floor`). Side walls
picks solid walls or hexagon cut-outs (`sides.pattern`). It hangs
on Slot hook 2Us by default (a 1-row sleeve on Slot hook 1Us, being too short for a 2U).
Depth (Zeid, 2026-12-14) is a count of Gridfinity squares from back to front,
2 to 7 (`gridfinity.deep`; the case reaches squares × 42 + 18.6 mm from the wall), or
"Or fit a depth" in mm (`unit.depth`): a Gridfinity floor then takes as many
squares as fit and the case ends where they end, a flat floor is made exactly
that deep.

Support bracket (`omniwall/bracket`): arms that hang under any Omniwall part,
one in a slot column on a Slot hook 2U. The page asks the reach in mm, 2 or 3
rows of height and how many arms go in the 3MF. Its checks: the arm is valid,
prints without supports top down, fits its hook, and a rough sum of what one
arm holds before its hook reaches the 50 N caution line.
The Gridfinity drawer's "Support arms" field adds the same arms, as deep as
the case, to its 3MF (`support_arms.count`).

Back channels: every builder takes a `channels` count (`bin`, `tray` or `unit`
in params.yaml; null = one pocket at every seam, as on main). `pocket_columns` in
`omniwall/hook_geometry.py` keeps both ends and works inward from the edges,
adding the middle seam for an odd count. 5, 7 and 9 cells have no middle seam,
so they take even counts only (Zeid: no lopsided layouts). Fewer channels add
`_<n>ch` to the file names.

Hook rows: the tool bin, lean bin and arc drawer take `hook_rows`, the rows that
get hooks counted from the top (null = panel.yaml's `dovetail_mount.segmented`
rule: the top and bottom rows from 3 rows tall, else one channel with a hook in
every row). The page shows a button per row. Picked rows stay 2 apart, and a
different pick adds `_hooks<rows>` to the file names (`_hooks1_3_5`). With two
or more seats, `checks.py` also checks that the part goes on its hooks (pushed
straight on, then down).

Hooks: every builder takes `hook_parts` (null on main's folders). Set to
`slot_hook_1u`, `bridge_hook_1u` or `slot_hook_2u`, it adds that many hooks to the
3MF as separate objects on a plate of their own, with `omniwall/hook/params.yaml`'s
print settings, and checks the part on that hook (`hook_count`, `hook_plate`,
`placed_hooks` in `omniwall/hook_geometry.py`). Slot hook 2U is offered only on a
2-row part with one channel; it doesn't fit top-and-bottom seats. The page
defaults to Slot hook 1U.

To offer a new choice, add it to `options.yaml`. When it needs geometry the
builder can't make yet, add a switch to the builder's params (as
`grid.seats` and `grid.include` were added to the tool and lean bins).

## Files

| File | What it does |
|---|---|
| `options.yaml` | types, fields, choices, and the params each choice sets |
| `configure.py` | choices to a size folder; builds it with the builder's `build.py` |
| `checks.py` | grades `report.txt` |
| `page.html`, `app.js`, `app.css` | the page; `catalog/pages.py` puts it in the site's frame |
| `worker.js` | the CAD engine in a Web Worker: Pyodide, build123d, the builder files |
| `vendor/bootstrap.py` | OCP.wasm's installer for build123d in Pyodide (MIT) |
| `publish.py` | copies the page and the builder files into the catalog site |
| `serve.py` | runs the page locally, from the working tree |
| `build_one.py` | builds one configuration in plain Python |
| `test_page.py` | builds a few configurations in headless Edge and saves the 3MFs (into `test-prints/`) |

## Run it locally

From the repo root:

    uv run --no-project --python 3.12 --with build123d --with pyyaml python configurator/serve.py

It opens http://127.0.0.1:8765/configurator/. The browser downloads the CAD
engine once (Pyodide and about 25 MB of OpenCascade) and caches it.

Before a build the 3D view shows a sample: the assembly of the nearest size on
main (the `_folder` of a `tested` entry in `options.yaml`), with a caption that
says whether it is the size set or only the nearest one. On the site these are
the meshes the catalog's own 3D view of that model uses (`publish.py` writes
`sample/<folder>.json` pointing at them); `serve.py` meshes the model's assembly
STEP on the spot and keeps it in `catalog/cache/configurator-samples/`. A build
replaces the sample with the built parts.

## Build time

Most of a build is checks: shapes intersected with each other in many positions
(hooks going on, a drawer sliding, stopping and lifting out). Two things keep
that short without changing any result:

- The Gridfinity cabinet's checks run against the case before its side-wall
  hexagons are cut (they only take material out where no hook or drawer
  reaches), and the hook sweep skips pairs whose bounding boxes are apart.
- Results are kept between builds in the same Python, so also in the open page:
  `kept()` in `omniwall/hook_geometry.py` stores a result under the signatures
  (`shape_sig`) of the shapes it compared. Change only the handle and the case,
  its hexagons, its validity check, the hook checks, and every unchanged part's
  files and 3MF mesh are looked up instead of worked out again. A changed shape
  has another signature, so nothing stale is used. Reloading the page starts
  with nothing kept.

To build one configuration without a browser:

    uv run --no-project --python 3.12 --with build123d --with pyyaml python configurator/build_one.py tool-bin cells=4 rows=3 depth=80 insert=hex

## Ranges

Every range in `options.yaml` was built natively (2026-10-30): tool bins 2 to
8 cells, 2 to 8 rows, 40 to 150 deep (the lower tall front needs 60 deep: the
S-curve sides fail below that); lean bins 3 to 8 cells, 3 to 6 rows, 60 to 100
deep (55 fails a fillet); trays 2 to 8 cells, 40 to 150 deep; shelves (the
tray builder's two-row Ramp with the 25 mm lip of `omniwall/tray/ramp-8x2x120`,
built 2026-12-13) 3 to 8 cells, 80 to 150 deep; arc drawers 2 to
8 cells, 2 to 5 rows, 45 to 150 deep; support brackets (2026-12-14) 30 to 300 reach, 2 and 3 rows; Gridfinity drawers 2 to 7 squares deep and 200, 240 and 300 mm as a depth (2026-12-14). From 5 cells a bin (or tray) and its
insert are too wide side by side for the H2C's 330 mm bed, so the 3MF puts them
on a plate each (`plates_in_a_row` in bambu/bambu_project.py). Sizes that aren't on main
are not print-tested; the page says so.
