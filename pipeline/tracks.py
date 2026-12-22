#!/usr/bin/env python3
"""Draw the recorded tracks of a study: one picture per geometry and one with
all of them, each geometry's trace in its own colour.

    python3 pipeline/tracks.py tracks

For studies with a [tracks] section (studies/README.md).  Reads each run's
tracks.csv.gz and volumes.csv (written by gdmlvar, Tracks.hh) and writes, for
every physics list and source,
    results/<study>/tracks/<variant>__<physics>__<source>.png   m pictures
    results/<study>/tracks/all__<physics>__<source>.png         and one more
A geometry keeps its colour in every picture.  Thick lines are the primary
particles, thin ones the secondaries.  Volumes are outlined as Geant4 has
them.  All pictures of a set share one scale, stretched across the beam.
Needs numpy and matplotlib.
"""
import argparse
import csv
import gzip
import sys
from collections import namedtuple
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import study as studylib  # noqa: E402

Track = namedtuple("Track", "event track parent particle xyz")

# Eight colours that stay distinct with impaired colour vision, in fixed order.
COLOURS = ["#257de0", "#f47230", "#00b894", "#f2a600",
           "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"


def colours(n):
    """n different colours: the eight above, then evenly spread hues (with
    many geometries tell them apart by the names at the line ends)."""
    if n <= len(COLOURS):
        return COLOURS[:n]
    import colorsys
    return COLOURS + ["#%02x%02x%02x" % tuple(
        round(255 * c) for c in colorsys.hls_to_rgb((i * 0.618034) % 1.0,
                                                    (0.35, 0.5, 0.62)[i % 3], 0.65))
        for i in range(n - len(COLOURS))]


def read_tracks(run_dir, max_events=None):
    """The run's tracks as a list of Track, xyz an (n, 3) array in mm."""
    path = Path(run_dir) / "tracks.csv.gz"
    out, key, pts, head = [], None, [], None
    with gzip.open(path, "rt") as f:
        next(f)
        for line in f:
            ev, tr, parent, name, x, y, z = line.rstrip("\n").split(",")
            if max_events is not None and int(ev) >= max_events:
                break
            if (ev, tr) != key:
                if key is not None:
                    out.append(Track(*head, np.array(pts)))
                key, pts, head = (ev, tr), [], (int(ev), int(tr), int(parent), name)
            pts.append((float(x), float(y), float(z)))
    if key is not None:
        out.append(Track(*head, np.array(pts)))
    return out


def read_volumes(run_dir):
    """[(volume, copy, material, (n, 3) corners in mm)]"""
    vols = {}
    with open(Path(run_dir) / "volumes.csv", newline="") as f:
        for i, r in enumerate(csv.reader(f)):
            if i:
                vols.setdefault(tuple(r[:3]), []).append([float(v) for v in r[3:]])
    return [(*k, np.array(v)) for k, v in vols.items()]


def hull(points):
    """Convex outline of 2D points (monotone chain)."""
    pts = sorted(set(map(tuple, np.round(points, 6))))
    if len(pts) < 3:
        return pts

    def half(seq):
        h = []
        for p in seq:
            while len(h) > 1 and ((h[-1][0] - h[-2][0]) * (p[1] - h[-2][1])
                                  - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0])) <= 0:
                h.pop()
            h.append(p)
        return h[:-1]
    return half(pts) + half(pts[::-1])


def _half_width(all_tracks, world, start=0.0):
    """Half-range across the beam that shows every primary drawn."""
    m = max((np.abs(t.xyz[:, :2]).max() for ts in all_tracks for t in ts
             if t.parent == 0), default=start)
    return min(max(1.15 * m, 5.0), max(world[:2]) / 2)


def _draw(ax, axis, tracks, colour, volumes=()):
    from matplotlib.patches import Polygon
    for _, _, _, xyz in volumes:
        ax.add_patch(Polygon(hull(xyz[:, [2, axis]]), closed=True, fc="#d9d9d9",
                             ec=MUTED, lw=0.8, alpha=0.7, zorder=1))
    for t in sorted(tracks, key=lambda t: t.parent == 0):
        primary = t.parent == 0
        ax.plot(t.xyz[:, 2], t.xyz[:, axis], color=colour, zorder=4 if primary else 3,
                lw=2.0 if primary else 0.8, alpha=1.0 if primary else 0.7,
                solid_capstyle="round")


def _spread(ys, gap):
    """Label positions near ys, at least gap apart."""
    order = np.argsort(ys)
    y = np.array(ys, float)[order]
    for _ in range(500):
        d = np.diff(y)
        bad = np.where(d < gap - 1e-9)[0]
        if not len(bad):
            break
        for i in bad:
            s = (gap - (y[i + 1] - y[i])) / 2
            y[i] -= s
            y[i + 1] += s
    out = np.empty_like(y)
    out[order] = y
    return out


def _figure(plt, title, subtitle, world, half):
    fig, axes = plt.subplots(2, 1, figsize=(10, 7.4), sharex=True)
    fig.text(0.075, 0.965, title, fontsize=13, weight="bold", color=INK, va="center")
    fig.text(0.075, 0.93, subtitle, fontsize=9.5, color=MUTED, va="center")
    for ax, name in zip(axes, "xy"):
        ax.set_xlim(-world[2] / 2, world[2] / 2)
        ax.set_ylim(-half, half)
        ax.set_ylabel(f"{name} (mm)", color=MUTED)
        ax.grid(color=GRID, lw=0.6)
        ax.set_axisbelow(True)
        ax.tick_params(colors=MUTED, labelsize=9)
        for s in ax.spines.values():
            s.set_visible(False)
    axes[1].set_xlabel("z, along the beam (mm)", color=MUTED)
    fig.subplots_adjust(left=0.075, right=0.86, top=0.90, bottom=0.075, hspace=0.09)
    return fig, axes


def draw(study, results=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    st = studylib.load(study)
    if not st.tracks:
        return []
    out = studylib.results_dir(st, results)
    pics = out / "tracks"
    pics.mkdir(parents=True, exist_ok=True)
    n = st.tracks["draw"]
    colour = dict(zip([v.name for v in st.variants], colours(len(st.variants))))
    written = []
    for physics in st.physics_lists:
        for src in st.sources:
            runs = {}
            for v in st.variants:
                d = out / "runs" / studylib.run_key(v.name, physics, src.name)
                if (d / "tracks.csv.gz").exists() and (d / "volumes.csv").exists():
                    runs[v.name] = (read_tracks(d, n), read_volumes(d))
                else:
                    print(f"{st.name}: no tracks for {d.name}")
            if not runs:
                continue
            world = st.world_size_mm
            half = _half_width([t for t, _ in runs.values()], world)
            what = (f"{n} {src.particle}{'s' if n > 1 else ''} of {src.energy_MeV:g} MeV "
                    f"per geometry, {physics}")
            scale = f"across the beam drawn {world[2] / (2 * half) * 0.372:.1f}x larger"
            for name, (tr, vols) in runs.items():
                fig, axes = _figure(plt, f"{st.name}: {name}", f"{what}; {scale}", world, half)
                for axis, ax in enumerate(axes):
                    _draw(ax, axis, tr, colour[name], vols)
                path = pics / f"{studylib.run_key(name, physics, src.name)}.png"
                fig.savefig(path, dpi=130)
                plt.close(fig)
                written.append(path)
            fig, axes = _figure(plt, f"{st.name}: all {len(runs)} geometries",
                                f"{what}; {scale}; secondaries not drawn", world, half)
            for axis, ax in enumerate(axes):
                ends = []
                for name, (tr, _) in runs.items():
                    prim = [t for t in tr if t.parent == 0]
                    _draw(ax, axis, prim, colour[name])
                    ends.append(prim[0].xyz[-1])
                ys = np.clip([e[axis] for e in ends], -half, half)
                gap = 2 * half * min(0.062, 1.0 / len(runs))
                x1 = world[2] / 2
                for name, e, y0, y in zip(runs, ends, ys, _spread(ys, gap)):
                    ax.plot([e[2], x1 * 1.035, x1 * 1.06], [y0, y, y], color=colour[name],
                            lw=1.0, clip_on=False, zorder=5)
                    ax.text(x1 * 1.075, y, name, fontsize=9, color=INK, va="center")
            path = pics / f"{studylib.run_key('all', physics, src.name)}.png"
            fig.savefig(path, dpi=130)
            plt.close(fig)
            written.append(path)
    print(f"{st.name}: {len(written)} track pictures -> {pics}")
    return written


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("study")
    ap.add_argument("--results", type=Path, default=None, help="results root")
    args = ap.parse_args(argv)
    draw(args.study, args.results)
    return 0


if __name__ == "__main__":
    sys.exit(main())
