#!/usr/bin/env python3
"""Make the GDML of a study's variants without the FreeCAD GUI, n at a time.

    python3 pipeline/make_gdml.py tracks_Al -n 3
    python3 pipeline/make_gdml.py shield --only 'Pb_*' --force

Every variant is a job of two freecadcmd commands:
    1. pipeline/generate_gdml.py          build.py -> <variant>.FCStd, .json
    2. GDML/CommandLine/fcstd2gdml.py     <variant>.FCStd -> <variant>.gdml
The second is the GDML workbench's own command-line export (workbench
2.2.18 or later).  n workers take the m variants from one queue, so m may be
much larger than n.  FreeCAD may be open meanwhile.  Existing GDML is kept
unless --force.  Outputs go to results/<study>/gdml/, with each variant's
FreeCAD messages in <variant>.log and the outcome in generation.json.

freecadcmd: $FREECADCMD, else the one belonging to $FREECAD (an .app or
executable), else the newest /Applications/FreeCAD*.app, else the PATH.
Standard library only.
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import study as studylib  # noqa: E402

NAMES = ("freecadcmd", "FreeCADCmd")
BUILD = Path(__file__).resolve().parent / "generate_gdml.py"


def _version_key(path):
    return [int(n) for n in re.findall(r"\d+", path.name)]


def find_freecadcmd():
    """Path of freecadcmd, or None."""
    if os.environ.get("FREECADCMD"):
        p = Path(os.environ["FREECADCMD"]).expanduser()
        return p if os.access(p, os.X_OK) else None
    fc = os.environ.get("FREECAD")
    if fc:
        tops = [Path(fc).expanduser()]
    else:
        tops = sorted(Path("/Applications").glob("FreeCAD*.app"),
                      key=_version_key, reverse=True)
    for top in tops:
        dirs = ([top / "Contents/Resources/bin", top / "Contents/MacOS"]
                if top.is_dir() else [top.parent])
        for d in dirs:
            for name in NAMES:
                if os.access(d / name, os.X_OK):
                    return d / name
    if fc:
        return None      # never a different FreeCAD from the one asked for
    found = next(filter(None, map(shutil.which, NAMES)), None)
    return Path(found) if found else None


def _run(cmd, env, log, timeout):
    """Run cmd, appending its output to log; returns (exit code, output)."""
    try:
        p = subprocess.run([str(c) for c in cmd], env={**os.environ, **env},
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, timeout=timeout)
        rc, text = p.returncode, p.stdout.decode(errors="replace")
    except subprocess.TimeoutExpired as exc:
        rc, text = None, (exc.stdout or b"").decode(errors="replace") + "\nTIMEOUT\n"
    with open(log, "a", encoding="utf-8") as f:
        f.write(text)
    return rc, text


def _last_error(text):
    lines = [x.strip() for x in text.splitlines() if x.strip()]
    errors = [x for x in lines if re.match(r"(\w+\.)*\w*(Error|Exception)\b|TIMEOUT|fcstd2gdml: FAILED", x)]
    return (errors or lines or ["no output"])[-1]


def make_one(freecadcmd, study, name, out, timeout=600.0):
    """Both steps for one variant; returns its generation.json record."""
    t0 = time.time()
    gdml, fcstd, meta, log = (out / f"{name}{e}" for e in (".gdml", ".FCStd", ".json", ".log"))
    for f in (gdml, fcstd, meta, log):
        f.unlink(missing_ok=True)

    def failed(step, text):
        gdml.unlink(missing_ok=True)
        meta.unlink(missing_ok=True)
        return {"variant": name, "status": "failed", "step": step,
                "error": _last_error(text), "log": log.name}

    rc, text = _run([freecadcmd, BUILD],
                    {"GDV_BUILD_STUDY": str(study), "GDV_BUILD_VARIANT": name,
                     "GDV_BUILD_OUT": str(out)}, log, timeout)
    if rc != 0 or not (fcstd.exists() and meta.exists()):
        return failed("build", text)
    where = re.search(r"^GDV_WORKBENCH=(.*)$", text, re.M)
    export = Path(where.group(1) if where else ".") / "CommandLine" / "fcstd2gdml.py"
    if not export.is_file():
        return failed("export", f"RuntimeError: {export} not found: the GDML workbench "
                                "must be 2.2.18 or later (or use GDV_GUI=1)")
    rc, text = _run([freecadcmd, export],
                    {"GDML_IN": str(fcstd), "GDML_OUT": str(gdml)}, log, timeout)
    if rc != 0 or not gdml.exists():
        return failed("export", text)
    return {"variant": name, "status": "ok", "seconds": round(time.time() - t0, 2)}


def make(study, n, freecadcmd, only=None, force=False, results=None):
    st = studylib.load(study)
    out = (studylib.results_dir(st, results) / "gdml").resolve()
    out.mkdir(parents=True, exist_ok=True)
    variants = [v.name for v in studylib.select(st.variants, only)]
    kept = [v for v in variants if not force
            and (out / f"{v}.gdml").exists() and (out / f"{v}.json").exists()]
    recs = {v: {"variant": v, "status": "kept"} for v in kept}
    todo = [v for v in variants if v not in recs]
    print(f"{st.name}: {len(todo)} GDML files to make with {n} processes, {len(kept)} kept")
    t0 = time.time()
    with cf.ThreadPoolExecutor(max_workers=n) as pool:
        jobs = [pool.submit(make_one, freecadcmd, st.dir.resolve(), v, out) for v in todo]
        for i, job in enumerate(cf.as_completed(jobs), 1):
            r = job.result()
            recs[r["variant"]] = r
            tail = f"({r['seconds']} s)" if r["status"] == "ok" else f"in {r['step']}: {r['error']}"
            print(f"[{i}/{len(todo)}] {r['variant']}: {r['status']} {tail}", flush=True)
    versions = {}
    for v in variants:
        if (out / f"{v}.json").exists():
            versions = json.loads((out / f"{v}.json").read_text()).get("versions", {})
    (out / "generation.json").write_text(json.dumps({
        "study": st.name, "method": "freecadcmd + fcstd2gdml.py", "processes": n,
        "versions": versions, "results": [recs[v] for v in variants]}, indent=2) + "\n")
    bad = [v for v in variants if recs[v]["status"] == "failed"]
    if todo:
        print(f"{st.name}: {len(todo) - len(bad)} made, {len(bad)} failed, "
              f"{time.time() - t0:.1f} s   ({out})")
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("studies", nargs="+")
    ap.add_argument("-n", "--processes", type=int,
                    default=int(os.environ.get("JOBS") or max(1, (os.cpu_count() or 2) - 1)))
    ap.add_argument("--only", default=os.environ.get("GDV_ONLY") or None,
                    help="variant globs, comma-separated")
    ap.add_argument("--force", action="store_true",
                    default=os.environ.get("GDV_FORCE") == "1")
    ap.add_argument("--results", type=Path, default=None, help="results root")
    args = ap.parse_args(argv)
    if args.processes < 1:
        ap.error("-n must be at least 1")
    fc = find_freecadcmd()
    if fc is None:
        print("freecadcmd not found: set FREECAD (the .app) or FREECADCMD", file=sys.stderr)
        return 2
    print(f"freecadcmd: {fc}")
    bad = [make(s, args.processes, fc, args.only, args.force, args.results)
           for s in args.studies]
    return 1 if any(bad) else 0


if __name__ == "__main__":
    sys.exit(main())
