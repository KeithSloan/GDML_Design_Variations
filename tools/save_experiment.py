#!/usr/bin/env python3
"""File the results of one or more finished studies as an experiment.

    python3 tools/save_experiment.py 03_my_experiment tracks_Al tracks_Cu

Creates docs/experiments/03_my_experiment/ with
    <study>/      study.toml, metrics.csv, flags.json, review_input.md and
                  the study's own track report, if it has one
    report.pdf    the joint track report of the studies, if they have tracks
    run_info.json the versions that made the results, and the run counts
    README.md     a skeleton to complete: prompts, design, results, next
Stops if the experiment exists, or if a study has not been analysed.  The
joint report is drawn afresh from the studies' results, so it always holds
exactly these studies.  See docs/experiments/README.md.
"""
import argparse
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import study as studylib  # noqa: E402
from pipeline import tracks  # noqa: E402

EXPERIMENTS = studylib.REPO / "docs" / "experiments"
FILES = ("metrics.csv", "flags.json", "review_input.md")

SKELETON = """# {name}

## Prompts

> (the prompts, as given to the AI)

## Design

(what was varied, what was kept fixed, and why)

## Run

```bash
pipeline/run_all.sh {studies}
```

Versions and run counts: [run_info.json](run_info.json).

## Results

(from metrics.csv and flags.json, with errors; problems first)

## What it led to

(the next prompt or experiment)
"""


def run_info(st, src):
    """Versions and counts of one study's results."""
    info = {}
    gen = src / "gdml" / "generation.json"
    if gen.exists():
        g = json.loads(gen.read_text())
        info.update(g.get("versions", {}))
        info["gdml_method"] = g.get("method", "FreeCAD with its GUI")
        if "processes" in g:
            info["gdml_processes"] = g["processes"]
    for path in sorted((src / "runs").glob("*/summary.json"))[:1]:
        s = json.loads(path.read_text())
        info["geant4"] = re.sub(r"^\$Name:\s*|\s*\$$", "", s["geant4_version"])
        info["gdmlvar"] = s.get("app_version", "")
    checks = json.loads((src / "flags.json").read_text())
    info["geometries"] = len(st.variants)
    info["runs_analysed"] = len((src / "metrics.csv").read_text().splitlines()) - 1
    info["runs_expected"] = len(studylib.runs(st))
    info["flags"] = len(checks["flags"])
    info["reference_checks_passed"] = sum(c["ok"] for c in checks["reference_checks"])
    info["reference_checks"] = len(checks["reference_checks"])
    return info


def save(name, studies, results=None, root=EXPERIMENTS):
    out = Path(root) / name
    if out.exists():
        raise SystemExit(f"{out} exists already: choose another name")
    try:
        loaded = [studylib.load(s) for s in studies]
    except FileNotFoundError as exc:
        raise SystemExit(f"{exc}: see the folders in studies/") from None
    for st in loaded:
        missing = [f for f in FILES if not (studylib.results_dir(st, results) / f).exists()]
        if missing:
            raise SystemExit(f"{st.name}: no {', '.join(missing)} - run pipeline/run_all.sh first")
    info = {}
    for st in loaded:
        src, dst = studylib.results_dir(st, results), out / st.name
        dst.mkdir(parents=True)
        shutil.copy(st.dir / "study.toml", dst)
        for f in FILES:
            shutil.copy(src / f, dst)
        if len(loaded) == 1:
            for f in sorted((src / "tracks").glob("report__*.pdf")):
                shutil.copy(f, dst)
        info[st.name] = run_info(st, src)
    if len(loaded) > 1:
        tracks.joint_report(studies, results, out / "report.pdf")
    (out / "run_info.json").write_text(json.dumps(info, indent=2) + "\n")
    (out / "README.md").write_text(SKELETON.format(name=name, studies=" ".join(studies)))
    print(f"saved {out}\nNow complete its README.md and add it to {Path(root) / 'README.md'}")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("name", help="folder name, such as 03_my_experiment")
    ap.add_argument("studies", nargs="+")
    ap.add_argument("--results", type=Path, default=None, help="results root")
    args = ap.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", args.name):
        ap.error("name: letters, digits, _ and - only")
    save(args.name, args.studies, args.results)
    return 0


if __name__ == "__main__":
    sys.exit(main())
