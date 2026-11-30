#!/usr/bin/env python3
"""Test of pipeline/check_gdml.py with a stand-in for gdmlvar: how a run is
judged (exit status, events, overlaps, other warnings, --strict), where the
files go, and the macro it runs.  Geant4 is not needed.

    python3 tests/test_check_gdml.py
"""
import contextlib
import io
import json
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from pipeline import check_gdml  # noqa: E402

# The stand-in: behaves as the marker comment in the GDML file says.
FAKE = '''#!{python}
import json, re, sys
from pathlib import Path
a = sys.argv[1:]
opt = {{a[i]: a[i + 1] for i in range(0, len(a) - 1, 2)}}
gdml = Path(opt["-g"]).read_text()
mode = re.search(r"fake: (\\w+)", gdml).group(1)
n = int(re.search(r"^/run/beamOn (\\d+)", Path(opt["-m"]).read_text(), re.M).group(1))
print("G4GDML: Reading", opt["-g"])
if mode == "bad":
    print("*** G4Exception : InvalidRead")
    print("      issued by : G4GDMLRead::Read()")
    print("Unknown tag in GDML: badtag")
    print("*** Fatal Exception *** core dump ***")
    sys.exit(1)
exc = {{"overlap": {{"GeomVol1002": 1}}, "warn": {{"mat1001": 2}}}}.get(mode, {{}})
events = n - 1 if mode == "short" else n
Path(opt["-o"], "summary.json").write_text(json.dumps(
    {{"events": events, "exceptions": exc, "detectors": {{"Crystal": {{}}}},
      "volumes": [{{"name": "World"}}, {{"name": "Crystal"}}]}}))
'''


def run(argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = check_gdml.main(argv)
    return rc, buf.getvalue()


def main():
    tmp = Path(tempfile.mkdtemp(prefix="gdv_check_"))
    try:
        app = tmp / "fake_gdmlvar"
        app.write_text(FAKE.format(python=sys.executable))
        app.chmod(0o755)
        files = {}
        for mode in ("good", "bad", "short", "overlap", "warn"):
            files[mode] = tmp / f"{mode}.gdml"
            files[mode].write_text(f"<gdml><!-- fake: {mode} --></gdml>\n")
        out = tmp / "check"
        base = ["--app", str(app), "--out", str(out)]

        events = check_gdml.macro_events(check_gdml.MACRO.read_text())
        assert events > 0
        assert "/run/initialize" in check_gdml.MACRO.read_text()

        rc, text = run([str(files["good"])] + base)
        assert rc == 0 and text.startswith("ok"), text
        assert f"{events}/{events} events, no warnings; 2 volumes; detectors: Crystal" in text
        for f in ("check.mac", "g4.log", "summary.json"):
            assert (out / "good" / f).exists(), f

        for mode, expect in (("bad", "exit 1, InvalidRead in G4GDMLRead::Read()"),
                             ("short", f"{events - 1}/{events} events"),
                             ("overlap", "GeomVol1002 x1")):
            rc, text = run([str(files[mode])] + base)
            assert rc == 1 and text.startswith("FAIL") and expect in text, (mode, text)

        rc, text = run([str(files["warn"])] + base)
        assert rc == 0 and "warnings: mat1001 x2" in text, text
        rc, text = run([str(files["warn"]), "--strict"] + base)
        assert rc == 1 and text.startswith("FAIL"), text

        # several files, one missing, a repeated name
        other = tmp / "sub"
        other.mkdir()
        shutil.copy(files["good"], other / "good.gdml")
        rc, text = run([str(files["good"]), str(other / "good.gdml"),
                        str(tmp / "missing.gdml")] + base)
        assert rc == 1, text
        assert (out / "good_2" / "summary.json").exists()
        assert "FAIL  " + str(tmp / "missing.gdml") in text
        assert text.rstrip().endswith("2/3 files read by Geant4"), text

        summary = json.loads((out / "good" / "summary.json").read_text())
        assert summary["events"] == events
        print("check_gdml test passed")
        return 0
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    sys.exit(main())
