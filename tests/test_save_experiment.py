#!/usr/bin/env python3
"""Test of tools/save_experiment.py on made-up results.

    python3 tests/test_save_experiment.py
"""
import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from tools import save_experiment  # noqa: E402


def refuses(*args):
    try:
        save_experiment.save(*args)
    except SystemExit:
        return True
    return False


def main():
    with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
        root, res = Path(tmp) / "exp", Path(tmp) / "results"
        assert refuses("01_x", ["shield"], res, root), "no results yet"
        assert refuses("01_x", ["no_such_study"], res, root)
        assert not root.exists()
        src = res / "shield"
        src.mkdir(parents=True)
        (src / "metrics.csv").write_text("key\na\nb\n")
        (src / "review_input.md").write_text("x\n")
        (src / "flags.json").write_text(json.dumps(
            {"flags": [], "reference_checks": [{"ok": True}, {"ok": False}]}))
        out = save_experiment.save("01_x", ["shield"], res, root)
        assert {p.name for p in (out / "shield").iterdir()} == {
            "study.toml", "metrics.csv", "flags.json", "review_input.md"}
        info = json.loads((out / "run_info.json").read_text())["shield"]
        assert info["runs_analysed"] == 2 and info["reference_checks_passed"] == 1
        assert "run_all.sh shield" in (out / "README.md").read_text()
        assert refuses("01_x", ["shield"], res, root), "never overwrites"
    print("OK save_experiment")
    return 0


if __name__ == "__main__":
    sys.exit(main())
