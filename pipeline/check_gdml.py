#!/usr/bin/env python3
"""Check that Geant4 reads a GDML file: load it with gdmlvar and send a few
geantinos through it.

    python3 pipeline/check_gdml.py FILE.gdml [FILE.gdml ...]
    python3 pipeline/check_gdml.py results/shield/gdml/*.gdml -p QGSP_BIC

Use it on a file from GDMLDesign (or anywhere else) before it goes into a
study, and for GDML features no study uses yet.  -p LIST+OPTICAL also
builds the optical physics, so the optical properties and surfaces are
read and used.  The macro is g4app/macros/check_gdml.mac:
/run/initialize (reads the GDML, checks overlaps), then 100 geantinos from
the world centre in all directions.  Each file gets
results/check/<file name>/ with check.mac, g4.log and summary.json,
replaced on every check.

A file fails if gdmlvar does not exit 0, runs fewer events than the macro
asks for, or reports overlaps.  Other G4Exception warnings are listed;
--strict makes them fail too.  Exit status 1 if any file fails.

Needs a built g4app (g4app/build/gdmlvar, or --app); standard library only.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from pipeline.run_matrix import _g4_error  # noqa: E402

MACRO = REPO / "g4app" / "macros" / "check_gdml.mac"
OVERLAP = "GeomVol1002"


def macro_events(text):
    m = re.search(r"^/run/beamOn\s+(\d+)", text, re.M)
    if not m:
        raise ValueError(f"no /run/beamOn in {MACRO}")
    return int(m.group(1))


def check_one(gdml, out, args, events):
    """Run gdmlvar on one file in out/; returns (ok, message)."""
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    shutil.copyfile(MACRO, out / "check.mac")
    cmd = [str(args.app), "-g", str(gdml), "-p", args.physics,
           "-m", "check.mac", "-s", "1", "-o", "."]
    try:
        with open(out / "g4.log", "w") as log:
            rc = subprocess.run(cmd, cwd=out, stdout=log, stderr=subprocess.STDOUT,
                                timeout=args.timeout).returncode
    except subprocess.TimeoutExpired:
        return False, f"timed out after {args.timeout:g} s"

    summary_path = out / "summary.json"
    summary = json.loads(summary_path.read_text()) if summary_path.exists() else None
    if rc != 0 or summary is None:
        err = _g4_error(out / "g4.log") or "no G4Exception in the log"
        return False, f"exit {rc}, {err}"

    done = summary.get("events", 0)
    exc = summary.get("exceptions", {})
    warnings = ", ".join(f"{code} x{n}" for code, n in sorted(exc.items()))
    dets = ", ".join(summary.get("detectors", {})) or "none"
    nvol = len(summary.get("volumes", []))
    text = (f"{done}/{events} events, "
            f"{'warnings: ' + warnings if exc else 'no warnings'}; "
            f"{nvol} volumes; detectors: {dets}")
    ok = done == events and OVERLAP not in exc and not (args.strict and exc)
    if not ok:
        err = _g4_error(out / "g4.log")
        if err:
            text += f"; {err}"
    return ok, text


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("gdml", nargs="+", type=Path, help="GDML files")
    ap.add_argument("-p", "--physics", default="FTFP_BERT",
                    help="reference physics list (default FTFP_BERT)")
    ap.add_argument("--app", type=Path, default=REPO / "g4app" / "build" / "gdmlvar")
    ap.add_argument("--out", type=Path, default=REPO / "results" / "check",
                    help="where the per-file folders go (default results/check)")
    ap.add_argument("--strict", action="store_true", help="fail on any G4Exception")
    ap.add_argument("--timeout", type=float, default=600.0, help="seconds per file")
    args = ap.parse_args(argv)

    if not args.app.exists():
        sys.exit(f"{args.app} not found: build g4app (see README)")
    args.app = args.app.resolve()
    events = macro_events(MACRO.read_text())

    failed, used = 0, set()
    for gdml in args.gdml:
        if not gdml.is_file():
            print(f"FAIL  {gdml}: no such file")
            failed += 1
            continue
        name, i = gdml.stem, 1
        while name in used:
            i += 1
            name = f"{gdml.stem}_{i}"
        used.add(name)
        out = (args.out / name).resolve()
        ok, text = check_one(gdml.resolve(), out, args, events)
        failed += not ok
        print(f"{'ok  ' if ok else 'FAIL'}  {gdml.name}: {text}  ({out})")
    if len(args.gdml) > 1:
        print(f"{len(args.gdml) - failed}/{len(args.gdml)} files read by Geant4")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
