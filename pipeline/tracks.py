#!/usr/bin/env python3
"""Draw the recorded tracks of one or more studies, each geometry's trace in
its own colour, and put them in a report.

    python3 pipeline/tracks.py tracks_Al
    python3 pipeline/tracks.py tracks_Al tracks_Fe tracks_Pb   # + one report

For studies with a [tracks] section (studies/README.md).  Reads each run's
tracks.csv.gz and volumes.csv (written by gdmlvar, Tracks.hh) and writes, for
every physics list and source, in results/<study>/tracks/
    <variant>__<physics>__<source>.png   m pictures, one per geometry
    all__<physics>__<source>.png         and one with all of them
    report__<physics>__<source>.pdf      the study's report: all together,
                                         then each on its own, 2 x 4 a page
and for several studies results/tracks_report.pdf: a table of the primary
metric, then every study's pages.
A geometry keeps its colour in every picture; studies with the same
combinations in the same order use the same colours for them.  Thick lines
are the primary particles, thin ones the secondaries.  Volumes are outlined
as Geant4 has them.  A study's pictures share one scale, stretched across the
beam.  Needs numpy and matplotlib.
"""
import argparse
import csv
import gzip
import json
import sys
from collections import namedtuple
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import study as studylib  # noqa: E402
from pipeline.analyse import fmt  # noqa: E402

Track = namedtuple("Track", "event track parent particle xyz")

# Eight colours that stay distinct with impaired colour vision, in fixed order.
COLOURS = ["#257de0", "#f47230", "#00b894", "#f2a600",
           "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
A4 = (11.69, 8.27)      # inches, landscape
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


def _style(ax, name, zmax, half, size):
    ax.set_xlim(-zmax, zmax)
    ax.set_ylim(-half, half)
    ax.set_ylabel(f"{name} (mm)", color=MUTED, fontsize=size + 1, labelpad=1)
    ax.grid(color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(colors=MUTED, labelsize=size, length=2)
    for s in ax.spines.values():
        s.set_visible(False)


def _figure(plt, title, subtitle, world, half):
    fig, axes = plt.subplots(2, 1, figsize=(10, 7.4), sharex=True)
    fig.text(0.075, 0.965, title, fontsize=13, weight="bold", color=INK, va="center")
    fig.text(0.075, 0.93, subtitle, fontsize=9.5, color=MUTED, va="center")
    for ax, name in zip(axes, "xy"):
        _style(ax, name, world[2] / 2, half, 9)
    axes[1].set_xlabel("z, along the beam (mm)", color=MUTED)
    fig.subplots_adjust(left=0.075, right=0.86, top=0.90, bottom=0.075, hspace=0.09)
    return fig, axes


def _varying(variants):
    """Names of the parameters that differ between the variants."""
    keys = dict.fromkeys(k for v in variants for k in v.params)
    keys = sorted(keys, key=lambda k: (not isinstance(variants[0].params.get(k), str), k))
    return [k for k in keys if len({str(v.params.get(k)) for v in variants}) > 1]


def _describe(params, keys):
    """'G4_Al, thickness 20 mm, tilt 45 deg' (zero values left out)."""
    out = []
    for k in keys:
        v = params.get(k)
        if isinstance(v, str):
            out.append(v)
        elif v:
            name, _, unit = k.rpartition("_")
            if unit not in ("mm", "deg", "MeV", "cm", "um"):
                name, unit = k, ""
            out.append(f"{name.replace('_', ' ')} {v:g} {unit}".strip())
    return ", ".join(out)


def _numbers(out, st):
    """{run key: 'value ± error'} for the primary metric, if analysed."""
    path = out / "metrics.json"
    if not path.exists():
        return {}
    m = st.primary_metric
    res = {}
    for r in json.loads(path.read_text())["rows"]:
        if r.get(m) is not None:
            res[r["key"]] = fmt(r[m], r.get(m + "_err"))
    return res


def _grid_pages(plt, d):
    """Figures with each geometry of a _Set on its own, 2 rows of 4 to an A4
    page; each has x above y, on the scale of the combined picture."""
    names = list(d.runs)
    zmax = d.st.world_size_mm[2] / 2
    metric = d.st.tracks.get("metric_label", d.st.primary_metric)
    for first in range(0, len(names), 8):
        fig = plt.figure(figsize=A4)
        fig.text(0.05, 0.965, f"{d.st.name}: each geometry on its own", fontsize=13,
                 weight="bold", color=INK, va="center")
        fig.text(0.05, 0.938, f"{d.what}; grey: the volumes; thin lines: secondaries",
                 fontsize=9, color=MUTED, va="center")
        for i, name in enumerate(names[first:first + 8]):
            row, col = divmod(i, 4)
            left, top = 0.05 + col * 0.243, 0.90 - row * 0.445
            value = d.numbers.get(d.key(name))
            fig.text(left, top, name, fontsize=10.5, weight="bold", color=INK, va="center")
            fig.text(left, top - 0.021, d.describe(name), fontsize=7.5, color=MUTED, va="center")
            fig.text(left, top - 0.040, f"{metric}: {value}" if value else "", fontsize=7.5,
                     color=MUTED, va="center")
            tr, vols = d.runs[name]
            for axis in (0, 1):
                ax = fig.add_axes([left, top - 0.205 - axis * 0.158, 0.19, 0.145])
                _style(ax, "xy"[axis], zmax, d.half, 7)
                _draw(ax, axis, tr, d.colour[name], vols)
                if axis == 0:
                    ax.tick_params(labelbottom=False)
                else:
                    ax.set_xlabel("z (mm)", color=MUTED, fontsize=7, labelpad=1)
        yield fig


def _summary_page(plt, sets):
    """The primary metric as a table: a column for each study, a row for each
    combination of the varying parameters."""
    first = sets[0]
    rows = {}
    for d in sets:
        for name in d.runs:
            rows.setdefault(d.describe(name), {})[d.st.name] = d.numbers.get(d.key(name), "-")
    fig = plt.figure(figsize=A4)
    fig.text(0.07, 0.94, "Track report", fontsize=16, weight="bold", color=INK, va="center")
    fig.text(0.07, 0.90, f"{len(sets)} studies, {sum(len(d.runs) for d in sets)} geometries; "
             f"{first.src.particle}s of {first.src.energy_MeV:g} MeV, {first.physics}",
             fontsize=10, color=MUTED, va="center")
    fig.text(0.07, 0.83, first.st.tracks.get("metric_label", first.st.primary_metric),
             fontsize=11, weight="bold", color=INK, va="center")
    x0, dx, dy = 0.32, 0.61 / len(sets), min(0.045, 0.68 / (len(rows) + 1))
    for j, d in enumerate(sets):
        fig.text(x0 + (j + 1) * dx, 0.78, d.st.name, fontsize=10, weight="bold", color=INK,
                 ha="right", va="center")
    for i, (row, cells) in enumerate(rows.items()):
        y = 0.78 - (i + 1) * dy
        fig.add_artist(plt.Line2D([0.07, x0 + len(sets) * dx], [y + dy / 2] * 2,
                                  transform=fig.transFigure, color=GRID, lw=0.8))
        fig.text(0.07, y, row, fontsize=10, color=INK, va="center")
        for j, d in enumerate(sets):
            fig.text(x0 + (j + 1) * dx, y, cells.get(d.st.name, ""), fontsize=10,
                     color=INK, ha="right", va="center")
    return fig


class _Set:
    """The drawn tracks of one study under one physics list and source."""

    def __init__(self, st, out, physics, src):
        self.st, self.out, self.physics, self.src = st, out, physics, src
        n = st.tracks["draw"]
        self.runs = {}
        for v in st.variants:
            d = out / "runs" / self.key(v.name)
            if (d / "tracks.csv.gz").exists() and (d / "volumes.csv").exists():
                self.runs[v.name] = (read_tracks(d, n), read_volumes(d))
            else:
                print(f"{st.name}: no tracks for {d.name}")
        self.keys = _varying(st.variants)
        self.colour = dict(zip([v.name for v in st.variants], colours(len(st.variants))))
        self.numbers = _numbers(out, st)
        world = st.world_size_mm
        self.half = _half_width([t for t, _ in self.runs.values()], world)
        self.what = (f"{n} {src.particle}{'s' if n > 1 else ''} of {src.energy_MeV:g} MeV per "
                     f"geometry, {physics}; across the beam drawn "
                     f"{world[2] / (2 * self.half) * 0.372:.1f}x larger")

    def key(self, name):
        return studylib.run_key(name, self.physics, self.src.name)

    def describe(self, name):
        return _describe(self.st.variant(name).params, self.keys) or name

    def one(self, plt, name):
        """Figure of one geometry."""
        tr, vols = self.runs[name]
        fig, axes = _figure(plt, f"{self.st.name}: {name}", self.what,
                            self.st.world_size_mm, self.half)
        for axis, ax in enumerate(axes):
            _draw(ax, axis, tr, self.colour[name], vols)
        return fig

    def together(self, plt):
        """Figure of all the primaries, named at their ends."""
        fig, axes = _figure(plt, f"{self.st.name}: all {len(self.runs)} geometries",
                            f"{self.what}; secondaries not drawn; cross: absorbed",
                            self.st.world_size_mm, self.half)
        x1 = self.st.world_size_mm[2] / 2
        for axis, ax in enumerate(axes):
            ends = []
            for name, (tr, _) in self.runs.items():
                prim = [t for t in tr if t.parent == 0]
                _draw(ax, axis, prim, self.colour[name])
                ends.append(prim[0].xyz[-1])
            ys = np.clip([e[axis] for e in ends], -self.half, self.half)
            gap = 2 * self.half * min(0.062, 1.0 / len(self.runs))
            for name, e, y0, y in zip(self.runs, ends, ys, _spread(ys, gap)):
                # a primary that ends inside the world (absorbed) gets a cross
                # and a dotted line to its name, not to be taken for a track
                inside = all(abs(c) < s / 2 - 1e-3
                             for c, s in zip(e, self.st.world_size_mm))
                if inside:
                    ax.plot(e[2], y0, "x", color=self.colour[name], ms=9, mew=2.5, zorder=6)
                ax.plot([e[2], x1 * 1.035, x1 * 1.06], [y0, y, y], lw=1.0, clip_on=False,
                        color=MUTED if inside else self.colour[name],
                        ls=":" if inside else "-", zorder=5)
                ax.text(x1 * 1.075, y, name + (" (ends)" if inside else ""), fontsize=8.5,
                        color=INK, va="center")
        return fig

    def pages(self, plt):
        """The study's report pages: together, then each on its own."""
        fig = self.together(plt)
        fig.set_size_inches(*A4)
        yield fig
        yield from _grid_pages(plt, self)


def _load_sets(study, results):
    st = studylib.load(study)
    if not st.tracks:
        return []
    out = studylib.results_dir(st, results)
    sets = [_Set(st, out, p, s) for p in st.physics_lists for s in st.sources]
    return [d for d in sets if d.runs]


def _write_pdf(plt, path, title, figures):
    from matplotlib.backends.backend_pdf import PdfPages
    n = 0
    with PdfPages(path, metadata={"Title": title}) as pdf:
        for fig in figures:
            pdf.savefig(fig)
            plt.close(fig)
            n += 1
    print(f"report ({n} pages): {path}")
    return path


def _pyplot():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def draw(study, results=None):
    """One study: its pictures and its own report; returns the pictures."""
    plt = _pyplot()
    written = []
    for d in _load_sets(study, results):
        pics = d.out / "tracks"
        pics.mkdir(parents=True, exist_ok=True)
        for name in d.runs:
            written.append((pics / f"{d.key(name)}.png", d.one(plt, name)))
        written.append((pics / f"{d.key('all')}.png", d.together(plt)))
        for path, fig in written[-len(d.runs) - 1:]:
            fig.savefig(path, dpi=130)
            plt.close(fig)
        _write_pdf(plt, pics / f"{d.key('report')}.pdf", d.st.title, d.pages(plt))
    if written:
        print(f"{study}: {len(written)} track pictures -> {written[0][0].parent}")
    return [p for p, _ in written]


def joint_report(studies, results=None, path=None):
    """One document for several studies: a table of the primary metric, then
    each study's pages.  Studies without tracks are left out."""
    plt = _pyplot()
    sets = [d for s in studies for d in _load_sets(s, results)]
    if not sets:
        return None

    def figures():
        by = {}
        for d in sets:
            by.setdefault((d.physics, d.src.name, d.st.primary_metric), []).append(d)
        for same in by.values():
            yield _summary_page(plt, same)
        for d in sets:
            yield from d.pages(plt)
    path = Path(path) if path else Path(results or studylib.REPO / "results") / "tracks_report.pdf"
    return _write_pdf(plt, path, "Track report", figures())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("studies", nargs="+")
    ap.add_argument("--results", type=Path, default=None, help="results root")
    ap.add_argument("--report-only", action="store_true",
                    help="only the joint report, from pictures' data already there")
    args = ap.parse_args(argv)
    if not args.report_only:
        for s in args.studies:
            draw(s, args.results)
    if args.report_only or len(args.studies) > 1:
        joint_report(args.studies, args.results)
    return 0


if __name__ == "__main__":
    sys.exit(main())
