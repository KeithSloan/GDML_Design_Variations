# GDML Design Variations — guide for AI assistants

Orientation for AI coding and review assistants working in this repo.
Read [README.md](README.md) and [docs/WORKFLOW.md](docs/WORKFLOW.md) first.

## Your role

AI takes part in **design** and **review** only:

- **Design**: write or change `studies/<name>/build.py`, `study.toml` and
  `metrics.py`; propose variants.  Proposed variants need the user's
  approval before any run.  Follow
  [docs/NEW_STUDY_GUIDE.md](docs/NEW_STUDY_GUIDE.md) for the choices
  (geometry, variants, physics lists, sources, metrics, checks) and its
  section 8 for what the pipeline cannot do yet.
- **Review**: read `results/<name>/review_input.md`, plots and renders, and
  write `results/<name>/REVIEW.md` following
  [docs/REVIEW_GUIDE.md](docs/REVIEW_GUIDE.md).

GDML generation, Geant4 runs and analysis are scripts (`pipeline/`).  You
may run them when the user asks, as you would any command, but:

- never edit files under `results/` other than `REVIEW.md`;
- never put numbers in a review that did not come from the pipeline's
  outputs, and always give their errors;
- report validity problems (failed runs, overlaps, reference mismatches)
  before conclusions.

## Key facts

- Geometry is built with the GDML workbench's scripting API,
  `freecad.gdml.GDMLDesign` (`gd.apiSummary()` lists it).  Use it rather
  than creating FreeCAD objects by hand.  The `make*` functions live at the
  end of `GDMLObjects.py` in the workbench.
- GDML is made in one of three ways:
  - **Command line** (the default: `pipeline/gen_gdml.sh`, and step 1 of
    `pipeline/run_all.sh` when GDML is missing): `pipeline/make_gdml.py`
    runs `freecadcmd` twice per variant, to build and save the `.FCStd`
    and then for the workbench's `CommandLine/fcstd2gdml.py`, `JOBS`
    variants at a time.  No GUI; FreeCAD may be open.  Needs workbench
    2.2.18 or later.
  - **Scripted with the GUI** (`GDV_GUI=1`, for older workbenches): starts
    its own FreeCAD, so **FreeCAD must not be running**.  Check first
    (`pgrep -x FreeCAD`) and, if it is running, ask the user to quit it
    (Cmd+Q; closing the window is not enough).  Never kill it yourself: it
    may hold unsaved work.  The script also stops if it finds it.
  - **Inside a running FreeCAD** (its Python console, or the FreeCAD MCP
    server's `execute_code`): `generate_gdml.generate("<study>", ...)`.
    Once the GDML exists, `run_all.sh` skips step 1 and FreeCAD may stay
    open.
- Detectors are volumes marked with `gd.setSensitive(vol, NAME)`.  The
  marking is exported as a GDML `SensDet` auxiliary, and `gdmlvar` turns it
  into a sensitive detector named NAME.  Copy numbers (`placeCopy(...,
  copynumber=i)`) are recorded per hit.
- Particle tracks: a `[tracks]` section in `study.toml` makes `gdmlvar`
  record them, and `pipeline/tracks.py` draws each geometry, and all of them
  together, and a PDF report; for several studies one joint report.  See `studies/tracks_Al`.
- Experiments: `docs/experiments/` keeps the prompts, results and report of
  small experiments.  File finished ones with `tools/save_experiment.py`,
  then complete the README it writes; quote the user's prompts as given.
- Optical photons: physics list `LIST+OPTICAL`; optical properties and
  surfaces in `build.py` with GDMLDesign 2.2.17; a photon detector is a
  sensitive volume entered through a surface with `EFFICIENCY`.  See
  studies/README.md, "Optical photons", and `studies/scintbar`.  Time a
  few events before proposing event counts: photons are expensive.
- Two kinds of variation: geometry/material (one FreeCAD export each) and
  physics (physics list, source: applied by Geant4 to every export).  Both
  live in `study.toml`; `geometry_variants.csv` and `physics_variants.csv`
  are generated from it by `tools/export_csv.py`.  Never edit the CSVs.
- `pipeline/study.py` is standard library only: FreeCAD imports it.
- `pipeline/run_all.sh` needs the study names (or `all`).  A finished run
  is reused only with the same event count, so changing `EVENTS_SCALE`
  re-runs a study and replaces its `results/`.
- [docs/PRACTICAL_NOTES.md](docs/PRACTICAL_NOTES.md) collects what was
  learned running the pipeline: FreeCAD and the MCP server, which Geant4
  `gdmlvar` builds against, run times, optical-modelling pitfalls.  Read
  it before running studies or designing an optical one.
- Setup is one conda environment (`environment.yml`): Geant4, expat, CMake,
  compiler and Python together.  When the user reports a setup or build
  error, start with `pipeline/check_setup.sh`.  Keep `environment.yml`,
  `requirements.txt`, `check_setup.sh` and the README's Requirements in step
  when dependencies change.
- Units: mm, MeV, g/cm3 throughout, as in the file and key names.

## Checks before committing

```bash
python3 tools/export_csv.py          # after any change to a study.toml
python3 tests/test_builds.py
python3 tests/test_gdml_mock.py      # the GDMLDesign stand-in test_builds uses
python3 tests/test_csv.py
python3 tests/test_pipeline.py
python3 tests/test_compare.py
python3 tests/test_check_gdml.py
python3 tests/test_make_gdml.py
python3 tests/test_save_experiment.py
python3 -m py_compile pipeline/*.py studies/*/*.py tests/*.py tools/*.py
```

C++ (`g4app/`): build with CMake against Geant4 11 with GDML.

## Conventions

- Short, focused functions; the study-specific code lives in the study.
- New metrics need an error estimate, and a reference value wherever one
  exists.
- Work goes on a branch.  The user pushes.
