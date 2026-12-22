"""The metrics of studies/tracks_Al, reused as is."""
import importlib.util
from pathlib import Path

_path = Path(__file__).resolve().parent.parent / "tracks_Al" / "metrics.py"
_spec = importlib.util.spec_from_file_location("tracks_metrics", _path)
_tracks = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_tracks)

run_metrics = _tracks.run_metrics
derived = _tracks.derived
