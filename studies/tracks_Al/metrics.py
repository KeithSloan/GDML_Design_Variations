"""Metrics of the tracks studies (tracks_Al, tracks_Fe, tracks_Cu,
tracks_Pb), from the recorded tracks (tracks.csv.gz).

Per run:
  theta_plane_mrad   width of the scattering angle projected on a plane, for
                     protons that leave the slab: half the central 68.3 %
                     interval, x and y planes averaged.  Reference: Highland's
                     formula (PDG, Passage of particles through matter, the
                     form with z^2/beta^2 in the logarithm), with
                     1/(p beta c) as the geometric mean of its values
                     before and after the slab.
  transmitted        fraction of primaries that cross the slab and leave the
                     world downstream
  energy_loss_MeV    median energy left in the slab per event
  secondaries_per_event
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from pipeline import tracks as tracklib  # noqa: E402

MP = 938.272
BOOTSTRAPS = 200


def _width(a):
    lo, hi = np.percentile(a, [15.865, 84.135], axis=-1)
    return (hi - lo) / 2


def _pbeta(t):
    """p beta c in MeV for a proton of kinetic energy t (MeV)."""
    return t * (t + 2 * MP) / (t + MP)


def highland_mrad(t_in, t_out, x_over_x0):
    pb = math.sqrt(_pbeta(t_in) * _pbeta(t_out))
    e = (t_in + t_out) / 2 + MP
    beta2 = 1 - (MP / e) ** 2
    return (1e3 * 13.6 / pb * math.sqrt(x_over_x0)
            * (1 + 0.038 * math.log(x_over_x0 / beta2)))


def run_metrics(ctx):
    n = int(ctx.summary["events"])
    data = tracklib.read_tracks(ctx.run_dir)
    z_end = ctx.study.world_size_mm[2] / 2 - 1e-3
    side = [s / 2 - 1e-3 for s in ctx.study.world_size_mm[:2]]
    angles, out_n, nsec, events = [], 0, 0, set()
    for tr in data:
        events.add(tr.event)
        if tr.parent != 0:
            nsec += 1
            continue
        a, b = tr.xyz[-2], tr.xyz[-1]
        left = b[2] >= z_end or (b[2] > 0 and (abs(b[0]) >= side[0] or abs(b[1]) >= side[1]))
        if left:
            out_n += 1
            d = b - a
            angles.append((math.atan2(d[0], d[2]), math.atan2(d[1], d[2])))
    n = len(events) or n
    ang = 1e3 * np.array(angles).T
    width = float(_width(ang).mean())
    rng = np.random.default_rng(1)
    boot = [_width(ang[:, rng.integers(0, ang.shape[1], ang.shape[1])]).mean()
            for _ in range(BOOTSTRAPS)]
    f = out_n / n
    metrics = {"theta_plane_mrad": (width, float(np.std(boot, ddof=1))),
               "transmitted": (f, math.sqrt(max(f * (1 - f), 1 / n) / n)),
               "secondaries_per_event": (nsec / n, None)}
    p = ctx.variant.params
    t = float(p["thickness_mm"])
    if p["material"] == "G4_Galactic":
        return metrics, {"theta_plane_mrad": (0.0, 1e-6), "transmitted": (1.0, 1.0)}
    loss = float(np.median(ctx.events["Slab_edep_MeV"]))
    metrics["energy_loss_MeV"] = (loss, None)
    x0 = next(v["radlen_mm"] for v in ctx.summary["volumes"] if v["name"] == "Slab")
    path = t / math.cos(math.radians(float(p["tilt_deg"])))
    e = ctx.source.energy_MeV
    return metrics, {"theta_plane_mrad": highland_mrad(e, e - loss, path / x0)}


def derived(rows, study):
    pass
