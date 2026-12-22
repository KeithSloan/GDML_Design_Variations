#!/usr/bin/env bash
# Build and export the GDML of every variant of one or more studies, without
# the FreeCAD GUI: pipeline/make_gdml.py runs the GDML workbench's
# command-line export (CommandLine/fcstd2gdml.py, workbench 2.2.18 or later)
# in JOBS freecadcmd processes at a time.  FreeCAD may be open meanwhile.
#
#   pipeline/gen_gdml.sh shield calorimeter detector
#   JOBS=3 pipeline/gen_gdml.sh tracks_Al
#   GDV_ONLY='Pb_*' GDV_FORCE=1 pipeline/gen_gdml.sh shield
#
# FREECAD   FreeCAD.app bundle or executable; its freecadcmd is used.
#           Default: the newest /Applications/FreeCAD*.app (macOS) or
#           freecadcmd on the PATH.  FREECADCMD names freecadcmd itself.
# JOBS      parallel processes (default: CPUs - 1)
#
# GDV_GUI=1 uses the older way instead: one FreeCAD with its GUI, on
# pipeline/generate_gdml.py, one variant after another (needed for a
# workbench before 2.2.18).  Then:
#   - quit any running FreeCAD first (macOS: Cmd+Q; closing its window is
#     not enough): the script would be handed to the running copy.  The
#     script stops if it finds one.
#   - GDV_XVFB=1 runs it under xvfb-run (Linux without a display).
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
. "$REPO/pipeline/_env.sh"
gdv_load_local_env "$REPO"
[ $# -ge 1 ] || { echo "usage: $0 STUDY [STUDY ...]" >&2; exit 2; }

if [ "${GDV_GUI:-0}" != "1" ]; then
  py="${PYTHON:-}"
  if [ -z "$py" ] && [ -n "${CONDA_PREFIX:-}" ] && [ -x "$CONDA_PREFIX/bin/python3" ]; then
    py="$CONDA_PREFIX/bin/python3"
  fi
  exec "${py:-python3}" "$REPO/pipeline/make_gdml.py" "$@"
fi

fc="${FREECAD:-}"
if [ -z "$fc" ]; then
  if [ "$(uname)" = "Darwin" ]; then
    fc="$(ls -d /Applications/FreeCAD*.app 2>/dev/null | sort -V | tail -1 || true)"
  else
    fc="$(command -v freecad || command -v FreeCAD || true)"
  fi
fi
[ -n "$fc" ] || { echo "FreeCAD not found: set FREECAD" >&2; exit 2; }
if [ -d "$fc" ] && [ -d "$fc/Contents/MacOS" ]; then
  exe="$(defaults read "$fc/Contents/Info" CFBundleExecutable 2>/dev/null || echo FreeCAD)"
  fc="$fc/Contents/MacOS/$exe"
fi
[ -x "$fc" ] || { echo "not an executable: $fc" >&2; exit 2; }

# pgrep exits 1 when it finds nothing; under pipefail that must not stop us
running="$( { pgrep -f "$fc"; pgrep -x FreeCAD; pgrep -x freecad; } 2>/dev/null | sort -u | tr '\n' ' ' || true)"
if [ -n "${running// /}" ]; then
  {
    echo "FreeCAD is running (process ${running% })."
    echo "The GDML is generated in a FreeCAD that this script starts itself, and a"
    echo "running FreeCAD would take the job over.  Quit FreeCAD completely"
    echo "(macOS: FreeCAD > Quit, or Cmd+Q - closing its window leaves it running)"
    echo "and run the same command again.  Nothing has been generated or run yet."
    echo "Using the FreeCAD MCP server?  Quit FreeCAD all the same; start it and"
    echo "its RPC server again when the GDML is done."
  } >&2
  exit 2
fi

studies="$(IFS=,; echo "$*")"
log="$REPO/results/gen_gdml.log"
mkdir -p "$REPO/results"
echo "FreeCAD: $fc"
echo "studies: $studies   (log: $log)"

run=("$fc" "$REPO/pipeline/generate_gdml.py")
[ "${GDV_XVFB:-0}" = "1" ] && run=(xvfb-run -a "${run[@]}")

start="$REPO/results/.gen_gdml_start"
touch "$start"
set +e
GDV_REPO="$REPO" GDV_STUDIES="$studies" GDV_AUTOQUIT=1 \
  GDV_ONLY="${GDV_ONLY:-}" GDV_FORCE="${GDV_FORCE:-0}" \
  "${run[@]}" >"$log" 2>&1
rc=$?
set -e

# Summarise from each study's generation.json: FreeCAD's own output can be
# cut short when it quits, so the log may lack the last lines.
for s in "$@"; do
  name="$(basename "$s")"
  gen="$REPO/results/$name/gdml/generation.json"
  if [ -f "$gen" ] && [ "$gen" -nt "$start" ]; then
    built=$(grep -c '"status": "ok"' "$gen" || true)
    kept=$(grep -c '"status": "kept"' "$gen" || true)
    failed=$(grep -c '"status": "failed"' "$gen" || true)
    echo "[generate_gdml] $name: $built built, $kept kept, $failed failed"
    [ "$failed" -eq 0 ] || rc=1
  else
    echo "[generate_gdml] $name: not generated - see $log" >&2
    rc=1
  fi
done
rm -f "$start"
[ $rc -eq 0 ] || echo "GDML generation incomplete - see $log and results/<study>/gdml/generation.json" >&2
exit $rc
