#!/usr/bin/env python3
"""Geometry test for every study's build.py, without FreeCAD.

Calls build(gd, params) for every variant of every study in studies/, with
tests/gdml_mock.py standing in for freecad.gdml.GDMLDesign (every public
function, every solid, booleans, assemblies, copies, rotations), then
checks, in each mother's frame:
  * every volume lies inside its mother, and the world;
  * volumes placed in the same mother do not overlap;
  * every source and the scoring mesh are inside the world;
  * the study's expected sensitive detectors, and nothing else, exist.
Boxes are tested exactly, coaxial solids of revolution by radius, z and
phi, other solids by their bounding boxes (see gdml_mock.py).  The real
check is Geant4's overlap test when it reads the GDML.

    python3 tests/test_builds.py
"""
import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pipeline import study as studylib  # noqa: E402
from gdml_mock import MockGD  # noqa: E402

# The detectors (SensDet names) each study must have.  A new study needs an
# entry here, or the test fails.
EXPECTED_SD = {"shield": {"Phantom"}, "tracks_Al": {"Slab"},
               "tracks_Fe": {"Slab"}, "tracks_Pb": {"Slab"}, "tracks_Cu": {"Slab"}, "calorimeter": {"Absorber", "Active"},
               "scintbar": {"Bar", "SiPM"},
               "detector": {"Crystal", "Monitor"}, "hcal": {"Absorber", "Active"}}
LAYERED = {"calorimeter", "hcal"}       # copy number = layer, 0 .. layers-1
EPS = 1e-6


def all_studies():
    return sorted(p.parent.name for p in (REPO / "studies").glob("*/study.toml"))


def build_variant(st, build, variant):
    gd = MockGD(st.world_size_mm, st.world_material)
    for name, m in st.materials.items():
        gd.addMaterial(name, m["density"], formula=m.get("formula"),
                       mixture=m.get("mixture"))
    build(gd, dict(variant.params))
    return gd


def check_study(st):
    if st.name not in EXPECTED_SD:
        return [f"no entry for '{st.name}' in EXPECTED_SD in tests/test_builds.py: "
                "add the study's detector names"]
    spec = importlib.util.spec_from_file_location(f"build_{st.name}", st.dir / "build.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    problems = []
    world = None
    for v in st.variants:
        try:
            gd = build_variant(st, mod.build, v)
        except Exception as exc:          # build() refused the parameters
            problems.append(f"{v.name}: build failed: {type(exc).__name__}: {exc}")
            continue
        world = gd.world_box()
        problems += [f"{v.name}: {p}" for p in gd.check()]
        sds = gd.sensitive_detectors()
        if sds != EXPECTED_SD[st.name]:
            problems.append(f"{v.name}: sensitive detectors {sorted(sds)}, "
                            f"expected {sorted(EXPECTED_SD[st.name])}")
        if st.name in LAYERED:
            n = int(v.params["layers"])
            copies = sorted(c for d, c in gd.sensitive_placements() if d == "Active")
            if copies != list(range(n)):
                problems.append(f"{v.name}: active copy numbers {copies[:5]}...")
    if world is None:
        world = [tuple(-s / 2 for s in st.world_size_mm),
                 tuple(s / 2 for s in st.world_size_mm)]
    lo, hi = world
    for s in st.sources:
        if not all(lo[i] < s.position_mm[i] < hi[i] for i in range(3)):
            problems.append(f"source {s.name} outside the world")
    if st.mesh:
        for i in range(3):
            c, h = st.mesh["centre_mm"][i], st.mesh["half_size_mm"][i]
            if c - h < lo[i] - EPS or c + h > hi[i] + EPS:
                problems.append("mesh outside the world")
                break
    return problems


def main():
    bad = 0
    for name in all_studies():
        st = studylib.load(name)
        problems = check_study(st)
        bad += len(problems)
        print(f"{'OK  ' if not problems else 'FAIL'} {name}: {len(st.variants)} variants")
        for p in problems:
            print("     ", p)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
