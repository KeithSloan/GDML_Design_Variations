#!/usr/bin/env python3
"""Test of pipeline/make_gdml.py without FreeCAD: a stand-in freecadcmd
"builds" and "exports" by writing small files.  Checks that every variant is
made, with never more than n processes at once and n of them used; that
existing GDML is kept; and that a failed variant is reported, leaves no GDML
and does not stop the others.

    python3 tests/test_make_gdml.py
"""
import contextlib
import io
import json
import os
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from pipeline import make_gdml, tracks  # noqa: E402
from pipeline import study as studylib  # noqa: E402

FAKE = """#!{python}
import os, sys, time
from pathlib import Path
e, here = os.environ, Path(__file__).resolve().parent
me = here / "busy" / str(os.getpid())
me.touch()
with open(here / "seen", "a") as f:
    f.write(str(len(list(me.parent.iterdir()))) + "\\n")
time.sleep(0.1)
me.unlink()
if sys.argv[1].endswith("generate_gdml.py"):
    v, out = e["GDV_BUILD_VARIANT"], Path(e["GDV_BUILD_OUT"])
    if v == e.get("FAKE_BAD"):
        sys.exit("ValueError: bad parameters")
    (out / (v + ".FCStd")).write_text(v)
    (out / (v + ".json")).write_text("{{}}")
    print("GDV_WORKBENCH=" + str(here / "GDML"))
else:
    Path(e["GDML_OUT"]).write_text("<gdml/>" + Path(e["GDML_IN"]).read_text())
"""


def main():
    st = studylib.load("tracks_Al")
    m, n = len(st.variants), 3
    assert m > n
    assert m == 8 and len({v.name for v in st.variants}) == m      # [matrix]
    for k in (8, 60):
        assert len(set(tracks.colours(k))) == k, "each trace its own colour"
    odd = studylib.matrix_variants({"name": "{a}_{b}", "parameters":
                                    {"a": ["G4_Al", "X"], "b": [2.5, -1]}})
    assert [v["name"] for v in odd] == ["Al_2p5", "Al_m1", "X_2p5", "X_m1"], odd
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp).resolve()
        (tmp / "busy").mkdir()
        (tmp / "GDML/CommandLine").mkdir(parents=True)
        (tmp / "GDML/CommandLine/fcstd2gdml.py").write_text("")
        exe = tmp / "freecadcmd"
        exe.write_text(FAKE.format(python=sys.executable))
        exe.chmod(0o755)
        os.environ["FREECADCMD"] = str(exe)
        gdir = tmp / "results/tracks_Al/gdml"

        def run(*args):
            with contextlib.redirect_stdout(io.StringIO()):
                rc = make_gdml.main(["tracks_Al", "-n", str(n), "--results",
                                     str(tmp / "results"), *args])
            return rc, {r["variant"]: r["status"] for r in
                        json.loads((gdir / "generation.json").read_text())["results"]}

        rc, res = run()
        assert rc == 0 and list(res.values()) == ["ok"] * m, res
        for v in st.variants:
            assert (gdir / f"{v.name}.gdml").read_text() == "<gdml/>" + v.name
        most = max(int(x) for x in (tmp / "seen").read_text().split())
        assert most == n, f"{most} processes at once, expected {n}"
        rc, res = run()
        assert rc == 0 and set(res.values()) == {"kept"}

        bad = st.variants[1].name
        os.environ["FAKE_BAD"] = bad
        rc, res = run("--force")
        assert rc == 1 and res.pop(bad) == "failed" and set(res.values()) == {"ok"}
        assert not (gdir / f"{bad}.gdml").exists()
    print(f"OK make_gdml: {m} variants with {n} processes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
