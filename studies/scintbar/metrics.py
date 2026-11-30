"""Scintillator-bar study metrics (see studies/README.md for the interface).

Every run (both physics lists):
  edep_mean_MeV       mean energy deposited in the bar per muon
  edep_mpv_MeV        most probable energy deposited (peak of a kernel
                      density estimate; error by bootstrap).  Reference: the
                      Landau-Vavilov-Bichsel most probable energy loss (PDG
                      Review, Passage of particles through matter, eq. 34.12)
                      with the density effect from the Sternheimer parameters
                      in [reference.pvt]

Runs with optical photons (physics list +OPTICAL), design variants:
  pe_per_muon         photons detected by the SiPM per muon (photoelectrons;
                      the PDE is applied by Geant4), at the real EJ-200 yield:
                      detected scintillation photons / yield_scale + detected
                      Cherenkov photons.  The primary metric.
  pe_per_MeV          the same per MeV of visible energy in the bar
  collection_efficiency
                      detected / made, scintillation photons only
  cherenkov_fraction  share of the detected photons that are Cherenkov light
  t1_mean_ns, t1_spread_ns
                      arrival time of the first detected photon: mean and
                      standard deviation (the SiPM's own time jitter and the
                      electronics are not simulated; only at yield_scale 1)
  fate_detected, fate_absorbed_bulk, fate_absorbed_surface, fate_escaped
                      where all photons made ended, as fractions: detected,
                      absorbed in the bulk, absorbed at a surface (reflector,
                      SiPM without detection), escaped (into a material with
                      no refractive index - the black wrapper, silicon - or
                      out of the world)
Checks, every optical run:
  scint_yield_ratio   scintillation photons made / (yield x visible energy):
                      reference 1 (Geant4 makes yield x visible energy per
                      step; the visible energy includes Birks' saturation)
  cherenkov_ratio     Cherenkov photons made by the muon itself / Frank-Tamm
                      for its path (the bar's thickness, vertical muon) and the
                      refractive index over the table's photon energy range:
                      reference 1
Check variant (wrap = mirror: perfect mirror, no absorption, ideal detector):
  delivered_fraction  detected / made, all photons: reference 1

Derived, per variant and physics list, from the three source positions
(exponential fit of pe_per_muon against the distance to the SiPM):
  attenuation_per_m      light lost per metre along the bar, 1 / effective
                         attenuation length (0 = none; well defined even
                         when the loss is too small to measure)
  attenuation_length_mm  its inverse, only when the loss is significant
                         (more than 2 sigma)
  far_near_ratio         pe_per_muon far / near
"""
import math
import zlib

import numpy as np

K_MEV_CM2 = 0.307075      # 4 pi N_A r_e^2 m_e c^2, MeV cm2/mol (PDG)
ME_MEV = 0.51099895       # electron mass
FRANK_TAMM_PER_EV_CM = 369.81   # 2 pi alpha / (h c): photons per eV per cm
MASS_MEV = {"mu-": 105.6583755, "mu+": 105.6583755, "e-": ME_MEV, "e+": ME_MEV,
            "pi-": 139.57039, "pi+": 139.57039, "proton": 938.27208816}


# ---------------------------------------------------------------------------
#   References
# ---------------------------------------------------------------------------
def beta_gamma(particle, kinetic_MeV):
    m = MASS_MEV[particle]
    e = kinetic_MeV + m
    p = math.sqrt(e * e - m * m)
    return p / m, p / e


def density_effect(bg, s):
    """Sternheimer delta(beta gamma); s: a, k, x0, x1, cbar, delta0."""
    x = math.log10(bg)
    if x >= s["x1"]:
        return 2 * math.log(10) * x - s["cbar"]
    if x >= s["x0"]:
        return 2 * math.log(10) * x - s["cbar"] + s["a"] * (s["x1"] - x) ** s["k"]
    return s["delta0"] * 10 ** (2 * (x - s["x0"]))


def landau_mpv_MeV(particle, kinetic_MeV, thickness_mm, mat):
    """Most probable energy loss (PDG eq. 34.12), j = 0.200."""
    bg, beta = beta_gamma(particle, kinetic_MeV)
    x = mat["density_g_cm3"] * thickness_mm / 10.0               # g/cm2
    xi = K_MEV_CM2 / 2 * mat["z_over_a"] * x / beta ** 2         # MeV
    i_mev = mat["i_eV"] * 1e-6
    delta = density_effect(bg, mat["sternheimer"])
    return xi * (math.log(2 * ME_MEV * bg ** 2 / i_mev) + math.log(xi / i_mev)
                 + 0.200 - beta ** 2 - delta)


def frank_tamm(particle, kinetic_MeV, n, e_range_eV, path_mm):
    """Cherenkov photons for a constant refractive index n over e_range_eV."""
    _, beta = beta_gamma(particle, kinetic_MeV)
    if beta * n <= 1:
        return 0.0
    de = e_range_eV[1] - e_range_eV[0]
    return FRANK_TAMM_PER_EV_CM * de * (1 - 1 / (beta * n) ** 2) * path_mm / 10.0


# ---------------------------------------------------------------------------
#   Estimators
# ---------------------------------------------------------------------------
def _mean(x):
    x = np.asarray(x, float)
    return float(x.mean()), float(x.std(ddof=1) / math.sqrt(len(x))) if len(x) > 1 else None


def _ratio_of_sums(num, den):
    """sum(num) / sum(den) with the delta-method error over events."""
    num, den = np.asarray(num, float), np.asarray(den, float)
    r = num.sum() / den.sum()
    n = len(num)
    if n < 2:
        return float(r), None
    err = math.sqrt(np.var(num - r * den, ddof=1) / n) / den.mean()
    return float(r), float(err)


def _mode(x, lo, hi):
    """Peak of a Gaussian kernel density estimate (Silverman bandwidth on
    the central part of the distribution)."""
    x = x[(x > lo) & (x < hi)]
    q25, q75 = np.percentile(x, [25, 75])
    h = 0.9 * min(x.std(), (q75 - q25) / 1.34) * len(x) ** -0.2
    grid = np.linspace(np.percentile(x, 1), np.percentile(x, 90), 400)
    dens = np.exp(-0.5 * ((grid[:, None] - x[None, :]) / h) ** 2).sum(axis=1)
    return float(grid[np.argmax(dens)])


def landau_peak(e, key, n_boot=40):
    """Most probable value and bootstrap error (seeded by the run key)."""
    e = np.asarray(e, float)
    e = e[e > 0]
    if len(e) < 50:
        return None, None
    lo, hi = 0.2 * np.median(e), 3.0 * np.median(e)
    mpv = _mode(e, lo, hi)
    rng = np.random.default_rng(zlib.crc32(key.encode()))
    boots = [_mode(rng.choice(e, len(e)), lo, hi) for _ in range(n_boot)]
    return mpv, float(np.std(boots, ddof=1))


def is_check(params):
    return params.get("wrap") == "mirror"


# ---------------------------------------------------------------------------
#   Per run
# ---------------------------------------------------------------------------
def run_metrics(ctx):
    ev, p, src = ctx.events, ctx.variant.params, ctx.source
    pvt = ctx.study.reference["pvt"]
    metrics, refs = {}, {}

    edep = ev["Bar_edep_MeV"]
    metrics["edep_mean_MeV"] = _mean(edep)
    mpv, mpv_err = landau_peak(edep, ctx.key)
    if mpv is not None:
        metrics["edep_mpv_MeV"] = (mpv, mpv_err)
        refs["edep_mpv_MeV"] = landau_mpv_MeV(src.particle, src.energy_MeV,
                                              float(p["thickness_mm"]), pvt)

    if "SiPM_photons" not in ev:          # no optical physics in this run
        return metrics, refs

    scale = float(p["yield_scale"])
    yld = float(p["yield_per_MeV"]) * scale
    det = ev["SiPM_photons"]
    det_c = ev["SiPM_cherenkov"]
    det_s = det - det_c
    scint, cer = ev["scint_photons"], ev["cherenkov_photons"]
    evis = ev["Bar_evis_MeV"]

    # checks
    metrics["scint_yield_ratio"] = (float(scint.sum() / (yld * evis.sum())),
                                    float(math.sqrt(scint.sum()) / (yld * evis.sum())))
    refs["scint_yield_ratio"] = 1.0
    ft = frank_tamm(src.particle, src.energy_MeV, float(p["rindex"]),
                    p["photon_energy_eV"], float(p["thickness_mm"]))
    if ft > 0:
        m, e = _mean(ev["cherenkov_primary"])
        metrics["cherenkov_ratio"] = (m / ft, e / ft if e else None)
        refs["cherenkov_ratio"] = 1.0

    fate = ctx.summary["optical"]["photon_fate"]
    total = sum(fate.values())
    if total:
        escaped = sum(v for k, v in fate.items()
                      if k in ("escaped_no_rindex", "left_world"))
        for name, n in (("fate_detected", fate.get("detected", 0)),
                        ("fate_absorbed_bulk", fate.get("absorbed_bulk", 0)),
                        ("fate_absorbed_surface", fate.get("absorbed_surface", 0)),
                        ("fate_escaped", escaped)):
            metrics[name] = (n / total, None)

    if is_check(p):
        metrics["delivered_fraction"] = (float(det.sum() / (scint.sum() + cer.sum())), None)
        refs["delivered_fraction"] = 1.0
        return metrics, refs

    pe = det_s / scale + det_c
    metrics["pe_per_muon"] = _mean(pe)
    metrics["pe_per_MeV"] = _ratio_of_sums(pe, evis)
    metrics["collection_efficiency"] = _ratio_of_sums(det_s, scint)
    if pe.sum() > 0:
        metrics["cherenkov_fraction"] = _ratio_of_sums(det_c, pe)
    t1 = ev["SiPM_t1_ns"]
    t1 = t1[np.isfinite(t1)]
    if scale == 1.0 and len(t1) > 10:
        metrics["t1_mean_ns"] = _mean(t1)
        s = float(t1.std(ddof=1))
        metrics["t1_spread_ns"] = (s, s / math.sqrt(2 * (len(t1) - 1)))
    return metrics, refs


# ---------------------------------------------------------------------------
#   Across runs
# ---------------------------------------------------------------------------
def distance_to_sipm_mm(study, variant_params, source_name):
    z = study.source(source_name).position_mm[2]
    return float(variant_params["length_mm"]) / 2 - z


def derived(rows, study):
    groups = {}
    for r in rows:
        if r.get("pe_per_muon") is not None:
            groups.setdefault((r["variant"], r["physics"]), []).append(r)
    for (variant, _), group in groups.items():
        params = study.variant(variant).params
        pts = sorted((distance_to_sipm_mm(study, params, r["source"]), r) for r in group)
        if len(pts) < 2:
            continue
        d = np.array([x for x, _ in pts])
        y = np.array([r["pe_per_muon"] for _, r in pts])
        ye = np.array([r["pe_per_muon_err"] or 0.0 for _, r in pts])
        if np.any(y <= 0) or np.any(ye <= 0):
            continue
        # weighted straight-line fit of ln(pe) against distance
        w = (y / ye) ** 2
        sw, sd, sl = w.sum(), (w * d).sum(), (w * np.log(y)).sum()
        sdd, sdl = (w * d * d).sum(), (w * d * np.log(y)).sum()
        den = sw * sdd - sd * sd
        slope = (sw * sdl - sd * sl) / den
        slope_err = math.sqrt(sw / den)
        far, near = pts[-1][1], pts[0][1]
        ratio = far["pe_per_muon"] / near["pe_per_muon"]
        ratio_err = ratio * math.hypot(far["pe_per_muon_err"] / far["pe_per_muon"],
                                       near["pe_per_muon_err"] / near["pe_per_muon"])
        for _, r in pts:
            r["attenuation_per_m"] = -slope * 1000.0
            r["attenuation_per_m_err"] = slope_err * 1000.0
            if slope < 0 and -slope > 2 * slope_err:
                lam = -1.0 / slope
                r["attenuation_length_mm"] = lam
                r["attenuation_length_mm_err"] = lam * slope_err / abs(slope)
            r["far_near_ratio"] = ratio
            r["far_near_ratio_err"] = ratio_err


def extra_plots(contexts, study, outdir, plt):
    """Photoelectrons per muon against the distance to the SiPM."""
    rows = {}
    for ctx in contexts:
        if "SiPM_photons" not in ctx.events or is_check(ctx.variant.params):
            continue
        p = ctx.variant.params
        ev = ctx.events
        pe = (ev["SiPM_photons"] - ev["SiPM_cherenkov"]) / float(p["yield_scale"]) \
            + ev["SiPM_cherenkov"]
        m, e = _mean(pe)
        d = distance_to_sipm_mm(study, p, ctx.source.name)
        rows.setdefault((ctx.physics, ctx.variant.name), []).append((d, m, e or 0.0))
    if not rows:
        return []
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for (phys, variant), pts in sorted(rows.items()):
        pts.sort()
        ax.errorbar([x for x, _, _ in pts], [y for _, y, _ in pts],
                    yerr=[e for _, _, e in pts], marker="o", ms=4, capsize=2,
                    label=f"{variant} ({phys})")
    ax.set_xlabel("distance from the muon to the SiPM end (mm)")
    ax.set_ylabel("photoelectrons per muon")
    ax.set_yscale("log")
    ax.set_title(f"{study.name}: light along the bar")
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=7)
    fig.tight_layout()
    path = outdir / "pe_vs_distance.png"
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return [path]
