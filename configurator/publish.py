"""The configurator's files for the catalog site (catalog/build.py) and the
local test server (serve.py): the page's own scripts, and a copy of the repo
files the builders read, under src/, with src/manifest.json listing them."""
import json
import shutil
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
STATIC = ["app.js", "app.css", "worker.js", "vendor/bootstrap.py", "vendor/LICENSE-OCP.wasm.txt"]


def manifest():
    """repo-relative paths of every file the builders read, as the browser gets them"""
    opts = yaml.safe_load((HERE / "options.yaml").read_text(encoding="utf-8"))
    globs = list(opts["files"])
    for t in opts["types"].values():
        globs += [f"{t['builder']}/*.py", f"{t['builder']}/params.yaml"]
    return sorted({p.relative_to(REPO).as_posix() for g in globs for p in REPO.glob(g) if p.is_file()})


def sample_folders():
    """repo-relative folder of every size on main that options.yaml names as a sample
    (a tested entry's _folder), in the file's order"""
    opts = yaml.safe_load((HERE / "options.yaml").read_text(encoding="utf-8"))
    out = []
    for t in opts["types"].values():
        for s in t.get("tested", []):
            f = f"{t['builder']}/{s['_folder']}" if s.get("_folder") else None
            if f and f not in out:
                out.append(f)
    return out


def slug(folder):
    return folder.replace("/", "__")


def catalog_part(colls, folder):
    """(collection, part) of the catalog entry for a model folder, or (None, None)"""
    return next(((c, p) for c in colls for p in c["parts"] if p.get("folder") == folder), (None, None))


def write_samples(out, colls, built):
    """sample/<slug>.json for the page: the meshes the catalog's own 3D view of that
    model uses (made from its assembly STEP by catalog/build.py), by their site addresses"""
    n = 0
    for folder in sample_folders():
        coll, part = catalog_part(colls, folder)
        entry = built.get(f'{coll["id"]}/{part["id"]}') if part else None
        if not entry or not entry.get("viewer"):
            continue
        up = f'../../{coll["id"]}/'                  # from configurator/sample/ to the collection's folder
        d = dict(name=part["name"], page=f'../{coll["id"]}/{part["id"]}.html', view=entry.get("view"),
                 meshes=[dict(m, stl=up + m["stl"]) for m in entry["viewer"]])
        (out / "sample").mkdir(parents=True, exist_ok=True)
        (out / "sample" / f"{slug(folder)}.json").write_text(json.dumps(d), encoding="utf-8")
        n += 1
    return n


def local_sample(colls, folder, cache):
    """The same for serve.py, which has no built site: meshes the model's assembly STEP
    straight into cache/<slug>/ (once, until the STEP changes) and returns the sample's
    description with the meshes' file names; None when the folder has no catalog entry or STEP."""
    import sys
    sys.path.insert(0, str(REPO / "catalog"))
    import generic
    from build123d import Vector
    from core import labelled_solids
    coll, part = catalog_part(colls, folder)
    if part is None or folder not in sample_folders():
        return None
    step = REPO / folder / part["assembly"] if part.get("assembly") else generic.find_assembly(REPO / folder)
    if step is None:
        return None
    d = Path(cache) / slug(folder)
    info = d / "sample.json"
    if not info.exists() or info.stat().st_mtime < step.stat().st_mtime:
        shutil.rmtree(d, ignore_errors=True)
        shown = generic.meshes(labelled_solids(step), coll["colors"], lambda name: d / name, "assembly")
        f = Vector(*part.get("front", [0, 1, 0])).normalized()   # Omniwall parts face +y, out from the panel
        s = f.cross(Vector(0, 0, 1)).normalized()
        w = f * 1.7 + s * -0.9 + Vector(0, 0, 1) * 0.9       # the catalog's front view (generic.assembly)
        info.write_text(json.dumps(dict(name=part["name"], page=None, view=[w.X, w.Y, w.Z],
                                        meshes=[dict(stl=f"{slug(folder)}/{m['stl'].name}", color=m["color"]) for m in shown])), encoding="utf-8")
    return json.loads(info.read_text(encoding="utf-8"))


def write(out, colls=None, built=None):
    """copies the configurator into out (the site's configurator/ folder); the
    page itself (index.html) comes from catalog/pages.py. With the catalog's
    collections and what it built, also the samples the page shows before a build"""
    out = Path(out)
    if colls is not None:
        print(f"configurator: {write_samples(out, colls, built or {})} samples")
    for f in STATIC:
        (out / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(HERE / f, out / f)
    files = manifest()
    for f in files:
        (out / "src" / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO / f, out / "src" / f)
    (out / "src" / "manifest.json").write_text(json.dumps(files), encoding="utf-8")
    return len(files)
