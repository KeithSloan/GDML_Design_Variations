# Review: Plastic scintillator bar with SiPM readout (optical photons), round 1

Reviewed 30 Nov 2026 from `review_input.md`.
- **Runs:** 48 (8 variants × 2 physics lists × 3 muon positions), 500
  muons each.  The first study with optical photons.
- **Versions:** see [../README.md](../README.md).

Written following docs/REVIEW_GUIDE.md.  "pe" means photons detected by
the SiPM, with its photon detection efficiency applied by Geant4:
photoelectrons, before any SiPM or electronics effect.  Positions are the
muon's distance from the SiPM end: near 50 mm, centre 250 mm, far 450 mm.
The plots were not available when the review was written, apart from
`pe_vs_distance.png` from the 30-muon test run.  They were checked
afterwards (30 Nov) and the findings are in "Plots"; two of them qualify
statements below.

## Summary

- **ESR over an air gap, on a polished bar with grease coupling, gives the
  most light at every position:** 573.4 ± 6.7 pe near, 563.2 ± 6.0 at the
  centre and 551.3 ± 5.8 far.  That is 11 % more than PTFE at the far end
  (6.4 σ) and 65 % more than a black-wrapped bar.
- **Its response is also among the most uniform:** far/near
  0.961 ± 0.015.  Only the variants with much less light are as flat or
  flatter; PTFE (0.913 ± 0.016) is 2.2 σ worse, which needs about twice
  the muons to confirm.
- **Two choices cost far more than the wrapping:** an air gap at the SiPM
  instead of grease keeps 40 % of the light, and a ground bar surface
  makes the response non-uniform (far/near 0.815 with ESR, 0.548 with
  PTFE).
- **Every check passed (99 of 99),** including the perfect-mirror bar,
  which detected every photon made.  The one medium flag is a
  statistical fluctuation.

## Validity

- **Runs:** 48 of 48 ok, 500 muons each.  No overlap and no Geant4
  warning.
- **Reference checks, 99 of 99 pass:**
  - **Scintillation photons made / (yield × visible energy):** 24 of 24
    within 1 %: 0.99940–1.00050 ± 0.00033 for the design variants, and
    0.9972–1.0005 ± 0.0033 for the check variant, whose yield is 100
    times smaller.  Geant4
    makes the number of photons it should from the energy deposited,
    with Birks' saturation applied.
  - **The muon's own Cherenkov photons / Frank–Tamm:** 24 of 24 within
    3 %, values 0.9955–1.0026 with errors of about 0.0024.
  - **Check_ideal, detected / made:** exactly 1 at all three positions.
    With a perfect mirror, no absorption and a detector over the whole
    end face, no photon is lost: the optical bookkeeping (made, detected,
    absorbed, escaped) is complete.
  - **Landau most probable energy deposit vs Bichsel's formula
    (1.6284 MeV):** 48 of 48 within 5 %.  The 48 values average 1.8 %
    above the formula (2.0 ± 0.2 % with equal weights), and χ² = 51.9
    for 47 degrees of freedom.  The χ² hides unreliable errors on single
    runs, though: see "Plots".
- **The medium flag** (Bare / mu_near: the Landau peak 2.8 % higher, 3.2
  σ, without optical physics than with it) is chance.  The two lists'
  48 Landau peaks average 1.662 and 1.659 MeV, and all 24 comparisons of
  the mean energy deposited agree within 2.0 σ.  Adding optical physics
  does not change the energy deposited.  The flag's 3.2 σ also rests on
  two of the smallest Landau-peak errors of the study; with the error the
  48 runs' scatter gives (0.018 MeV per run) it is 1.9 σ.

## Results

pe per muon (FTFP_BERT+OPTICAL), and the response along the bar:

| variant | near | centre | far | far/near | loss per metre |
|---|---|---|---|---|---|
| ESR | 573.4 ± 6.7 | 563.2 ± 6.0 | 551.3 ± 5.8 | 0.961 ± 0.015 | 0.099 ± 0.039 |
| PTFE | 543.6 ± 6.3 | 507.0 ± 5.9 | 496.1 ± 6.3 | 0.913 ± 0.016 | 0.233 ± 0.043 |
| ESR_ground | 489.3 ± 5.9 | 426.7 ± 4.7 | 398.8 ± 4.2 | 0.815 ± 0.013 | 0.504 ± 0.040 |
| Bare | 344.1 ± 3.6 | 340.2 ± 4.1 | 335.0 ± 3.7 | 0.973 ± 0.015 | 0.067 ± 0.038 |
| ESR_airgap | 226.4 ± 2.5 | 227.7 ± 2.4 | 222.0 ± 2.2 | 0.980 ± 0.014 | 0.052 ± 0.037 |
| PTFE_ground | 305.1 ± 3.1 | 194.1 ± 2.3 | 167.2 ± 1.9 | 0.5479 ± 0.0084 | 1.536 ± 0.038 |
| ESR_SiPM3mm | 159.3 ± 1.7 | 155.3 ± 1.8 | 154.2 ± 1.8 | 0.968 ± 0.015 | 0.084 ± 0.039 |

"Loss per metre" is 1/(effective attenuation length) from an exponential
fit over the three positions.  For the ground bars and for PTFE the
response is not exponential (see "Plots"): there the column is an
average over the bar, not an attenuation length.

- **Wrapping (polished bar, grease).**  At the far end, PTFE gives
  0.900 ± 0.015 of ESR's light and a black wrap 0.608 ± 0.009.  ESR's
  lead over PTFE grows along the bar (29.8 ± 9.2 pe near, 3.2 σ; 55.2 ±
  8.6 far, 6.4 σ): a diffuse reflection sends light out of the angles
  that total internal reflection would have guided, so it travels
  further and bounces more before reaching the SiPM.
- **Surface finish.**  Grinding the bar (σα = 0.2 rad) keeps
  0.723 ± 0.011 of the light with ESR and 0.337 ± 0.006 with PTFE at the
  far end, and makes the response the least uniform of all.  A rough
  surface spoils total internal reflection, so most light meets the
  reflector, many times; PTFE then also randomises its direction.
- **Coupling.**  An air gap instead of grease keeps 0.395 ± 0.006 (near)
  to 0.403 ± 0.006 (far) of ESR's light: light meeting the end face more
  than 39° from its normal is totally reflected at plastic/air, while
  into grease the limit is 67°.  The air gap also removes almost all Cherenkov
  light from the signal (0.07 % of the detected photons, against 2.1 %
  with grease).
- **SiPM size.**  A 3 × 3 mm SiPM gives 0.276–0.280 of the 6 × 6 mm's
  light, slightly more than the area ratio (0.25): light that misses the
  SiPM is partly reflected back and gets another chance.
- **Where the light goes (ESR, centre):** 52.9 % of the photons made are
  absorbed in the bulk, 42.3 % at surfaces (reflector, SiPM without
  detection), 1.9 % escape, 2.9 % are detected; the collection
  efficiency for scintillation light is 0.029240 ± 0.000055.  For the
  black-wrapped bar, 63.4 % escape: everything outside the angles
  guided by total internal reflection.
- **Light per MeV and timing.**  ESR gives 306.20 ± 0.55 (near) to
  295.14 ± 0.55 (far) pe per MeV of visible energy.  The first photon
  arrives 0.4330 ± 0.0030, 1.7128 ± 0.0054 and 2.8708 ± 0.0078 ns after
  the muon at the three positions (about 6 ns per metre), with a spread
  of 0.066–0.173 ns.  Fewer photons widen the spread: 0.1922–0.2683 ns
  for the 3 × 3 mm SiPM.

## Plots

Checked after the review, against the tables above.
- **The plots agree with the tables:** light, collection efficiency,
  timing and Landau peaks show the values and orderings quoted.  The
  light falls along the bar as the table says (`pe_vs_distance.png`).
- **The light does not fall exponentially along a ground bar.**  It falls
  faster near the SiPM than far from it.  Loss per metre between 50 and
  250 mm, against between 250 and 450 mm:

  | variant | near half | far half | χ² of the exponential fit (1 dof) |
  |---|---|---|---|
  | PTFE_ground | 2.26 ± 0.08 | 0.75 ± 0.08 | 116 |
  | ESR_ground | 0.68 ± 0.08 | 0.34 ± 0.08 | 6.5 |
  | PTFE | 0.35 ± 0.08 | 0.11 ± 0.09 | 2.7 |
  | ESR, Bare, ESR_airgap, ESR_SiPM3mm | −0.03 to 0.13 | 0.04 to 0.13 | 0.0–1.5 |

  So the light reaching the SiPM has a short-range part on top of a
  long-range one when the reflections are diffuse: probably photons that
  reach it directly or after few reflections, which a muon near the end
  adds and a far one does not.  The polished bars with a specular or no
  reflector are exponential within the errors.  The "loss per metre" of
  PTFE_ground, ESR_ground and PTFE is therefore an average over 400 mm.
  When ESR_abs200 is run, compare the three positions as well as the
  fitted slope.  More positions (for example 10, 150 and 350 mm, as new
  sources) would map the shape near the end.
- **The Landau-peak errors are unreliable run by run.**  All 48 runs
  sample the same energy-loss distribution (the bar is the same in every
  variant, and optical physics does not change the deposit).  Their
  values scatter by 0.0177 MeV, but the bootstrap errors range from
  0.009 to 0.053 MeV (`edep_mpv_MeV__*.png` shows the uneven error bars).
  The total χ² is fine because large and small errors balance.  The
  estimator is the peak of a kernel density estimate, and 40 bootstrap
  resamples are too few to give a stable spread for it.  Proposal, an
  analysis change only (no new runs): 200 resamples and a robust spread
  (half the 16–84 % range), or a fit to the peak.
- **Timing** (`t1_spread_ns__*.png`): the first-photon spread grows along
  the bar and with fewer photons: the ground bars reach 0.21–0.23 ns at
  the far end and the 3 × 3 mm SiPM 0.27 ns, against 0.17 ns for ESR.
- **Housekeeping:** `attenuation_per_m` and `far_near_ratio` belong to a
  variant, not a muon position, but are drawn once per position (three
  identical plots each).  Check_ideal has an empty column in the light
  plots, because its yield is scaled down and its light is left out.

## Physics-list dependence

FTFP_BERT without optical physics was included only to check that
optical photons leave the energy deposited unchanged, and they do (see
Validity).  The optical physics itself is the same in every Geant4
reference list, so this study has no physics-list comparison of its
light; its uncertainty lies in the optical model's inputs instead (see
Limitations).

## Recommendation

ESR over a thin air gap on a polished bar, with optical grease at the
SiPM: the most light at every position, by 3.2 σ (near) to 6.7 σ
(centre) over PTFE, and a
response flat to 4 % over 400 mm.  Avoid an air-gap coupling and a ground
surface, each of which costs more light than any wrapping choice.  If
the SiPM cost matters, the light scales a little better than its area.

## Proposed next variants

Each tests how much a conclusion depends on an assumed optical input:

```toml
[[variants]]
name = "PTFE_R90"
wrap = "teflon"
teflon_reflectivity = 0.90
note = "PTFE at the low end of measured reflectance (0.93 assumed): does ESR's lead depend on it?"

[[variants]]
name = "ESR_abs200"
abs_length_cm = 200.0
note = "half the bulk attenuation length (380 cm assumed): how the light and uniformity depend on absorption"

[[variants]]
name = "ESR_lightground"
finish = "ground"
sigma_alpha_rad = 0.05
note = "a lightly roughened bar (about 3 deg): where between polished and ground the light is lost"
```

- **More muons:** 1000 per position (twice the time) would make the ESR
  vs PTFE uniformity difference (2.2 σ now) significant, if real.
- **Readout at both ends** needs a second SiPM in `build.py`, a design
  change rather than a variant; it would show how much uniformity a
  second sensor buys.
- **Cost:** on the MacBook Air the optical runs took 2.5–5.3 s per muon
  (Check_ideal 0.33–0.42 s), 11.9 CPU-hours for the 24 optical runs.

## Limitations

- **Optical inputs are datasheet values with assumptions:** EJ-200's
  attenuation length (380 cm) is used as a bulk absorption length, flat
  in wavelength; ESR reflects 98 % above about 400 nm and falls below;
  PTFE is a 93 % Lambertian reflector; "ground" is σα = 0.2 rad.
  Birks' constant 0.126 mm/MeV quenches the muons' light by about 2 %;
  the published PVT range (0.123–0.143 mm/MeV) changes that by a few
  tenths of a percent.  The variants above test the main ones.
- **The SiPM is a photocathode with a detection efficiency:** no window
  or its Fresnel loss, no crosstalk, afterpulsing, dark counts, gain
  spread or single-photon time resolution.  The timing is the arrival
  of the first detected photon only.
- **Wrapping is perfect:** no gaps, folds or contact points.
- **Muons:** 4 GeV, vertical, through the centre line of the bar only;
  no angle or edge dependence.
- **Three positions** cannot show the shape of a non-exponential
  response (see "Plots").
