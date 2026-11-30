# Review: Hadron calorimeter, contained (10 GeV pions and electrons), round 1

Reviewed 30 Nov 2026 from `review_input.md`.
- **Runs:** 18 (3 variants × 3 physics lists × 2 sources), 1000 events
  each.  The study's first run; it was designed in round 2.
- **Versions:** see [../README.md](../README.md).

Written following docs/REVIEW_GUIDE.md.  Where all three lists are quoted,
values are given as FTFP_BERT / QGSP_BIC / FTFP_BERT_HP.  The plots and
renders were not available when the review was written; they were
checked afterwards (30 Nov) and the findings are in "Plots and renders".

## Summary

- **Finer iron sampling gives the best pion resolution under every list.**
  Fe10_Sc5_x100 reaches σ/E = 0.1336 ± 0.0030 / 0.1313 ± 0.0030 /
  0.1211 ± 0.0027 for 10 GeV pions, 14–15 % better than Fe20_Sc5_x60
  (4.7–5.1 σ) in 0.9 λ less depth.  Pb10_Sc2p5_x120 is worst (0.183–0.198).
- **e/π closest to 1 is also Fe10_Sc5_x100** (0.968 ± 0.004 / 0.958 ±
  0.004 / 0.935 ± 0.004), **but this answer is not yet a detector
  answer.**  The signal is deposited energy: recoil protons from neutron
  scattering in the scintillator count in full, with no Birks quenching
  and no time window.  This inflates the pion signal most in the
  lead design, which comes out strongly over-compensated (e/π ≈ 0.49–0.52)
  instead of near 1, as its 4:1 ratio is meant to give.
- **Physics lists agree on every ranking, not on the size of the hadronic
  signal.**  FTFP_BERT_HP raises the pion signal by 3.6–7.2 % (electrons
  unchanged), which moves e/π by 3.4–6.2 %.

## Validity

- **Runs:** 18 of 18 ok, each with 1000 events.  No high-severity flag:
  no failed run, overlap or failed reference check.
- **Reference check, electron e/mip:** 9 of 9 inside 0.55–1.0.
  Fe20_Sc5_x60 0.8589 ± 0.0017 / 0.8627 ± 0.0017 / 0.8584 ± 0.0017;
  Fe10_Sc5_x100 0.8681 ± 0.0011 / 0.8700 ± 0.0011 / 0.8701 ± 0.0011;
  Pb10_Sc2p5_x120 0.6972 ± 0.0017 / 0.6983 ± 0.0018 / 0.7006 ± 0.0018.
  The low lead value is the expected suppression of the electromagnetic
  response in a high-Z absorber.
- **Electron showers are contained:** containment 0.99483–0.99787 and a
  last-layer fraction of 3 × 10⁻⁶ or less in every run.
- **Pion showers reach the back only weakly:** the last layer holds
  1.0 × 10⁻⁴ to 8.3 × 10⁻⁴ of the signal.  But the pion "containment"
  (deposited energy / beam energy) is only 0.756–0.867.  That metric
  counts every joule that is not deposited, including the energy spent
  breaking up nuclei and carried off by neutrinos and escaping neutrons,
  so most of the missing 13–24 % is not leakage.  The study cannot yet
  separate the two (see the proposals).
- **The 11 medium flags** are all physics-list differences, discussed
  below.

## Results

Pion energy resolution (primary metric, 10 GeV π⁺):

| variant | FTFP_BERT | QGSP_BIC | FTFP_BERT_HP | depth |
|---|---|---|---|---|
| Fe10_Sc5_x100 | 0.1336 ± 0.0030 | 0.1313 ± 0.0030 | 0.1211 ± 0.0027 | 6.6 λ |
| Fe20_Sc5_x60 | 0.1554 ± 0.0036 | 0.1534 ± 0.0035 | 0.1429 ± 0.0033 | 7.49 λ |
| Pb10_Sc2p5_x120 | 0.1860 ± 0.0043 | 0.1830 ± 0.0042 | 0.1976 ± 0.0046 | 7.0 λ |

- **The ranking is the same under all three lists**, and every step in it
  is significant: Fe20 − Fe10 is 0.0218 ± 0.0047 / 0.0221 ± 0.0046 /
  0.0218 ± 0.0043 (4.7–5.1 σ); Pb − Fe20 is 0.0306 ± 0.0056 / 0.0296 ±
  0.0055 / 0.0547 ± 0.0057 (5.4–9.7 σ).
- **Halving the iron layers improves the pion resolution by 14.0 % /
  14.4 % / 15.3 %**, as halving the layers did for electrons in the
  calorimeter study (round 2).  For electrons here Fe10_Sc5_x100 gives
  0.03916 ± 0.00088 / 0.03945 ± 0.00088 / 0.03947 ± 0.00088 against
  0.0626 / 0.0609 / 0.0607 for Fe20_Sc5_x60.

e/π (electron signal per GeV / pion signal per GeV):

| variant | FTFP_BERT | QGSP_BIC | FTFP_BERT_HP |
|---|---|---|---|
| Fe10_Sc5_x100 | 0.9680 ± 0.0043 | 0.9578 ± 0.0042 | 0.9352 ± 0.0038 |
| Fe20_Sc5_x60 | 0.8943 ± 0.0047 | 0.8889 ± 0.0046 | 0.8629 ± 0.0042 |
| Pb10_Sc2p5_x120 | 0.5193 ± 0.0033 | 0.5191 ± 0.0033 | 0.4873 ± 0.0033 |

- **Every design has e/π below 1:** the pion deposits more in the
  scintillator per GeV than the electron.  The pion rows' e/mip shows the
  cause: the scintillator's share of the pion's deposited energy is
  1.08–1.15 times the MIP share in iron and 1.68–1.77 times in lead.
  Neutrons from the hadronic interactions scatter on the scintillator's
  hydrogen, and the recoil protons deposit their energy in the active
  layers.  This is the mechanism behind compensation, but in a real
  scintillator those slow protons give much less light (Birks
  saturation), and their delayed contribution is partly outside a
  readout's time window.  Neither is simulated, so these e/π values are
  lower than a real detector's, by most in lead.
- **Consequence for the objective:** on deposited energy Fe10_Sc5_x100 is
  closest to 1 (noncompensation 0.032 ± 0.004 / 0.042 ± 0.004 /
  0.065 ± 0.004).  With quenching, all e/π values rise and the lead
  design moves towards 1.  The compensation question therefore needs the
  quenched signal before it can be answered.

## Physics-list dependence

- **Electrons:** the lists agree to better than 1 % in signal per GeV,
  sampling fraction and e/mip.  The one larger electron difference,
  Pb10_Sc2p5_x120 resolution 0.0748 ± 0.0017 vs 0.0806 ± 0.0018 under
  QGSP_BIC, is 2.3 σ and not flagged.
- **FTFP_BERT_HP raises the pion signal** by +3.6 % (Fe20), +3.8 %
  (Fe10) and +7.2 % (Pb) relative to FTFP_BERT, while the electron
  signal changes by less than 0.6 %.  So e/π falls by 3.4–6.2 % (5.0–6.9
  σ) and "containment" rises by 3.6–7.0 % (7.9–14.4 σ).  The HP list
  treats neutrons below 20 MeV with evaluated cross sections and final
  states, which changes how much of their energy is deposited (elastic
  scattering on hydrogen, captures); lead, which releases the most
  neutrons, shows the largest effect.
- **FTFP_BERT_HP also changes the pion resolution:** better in iron
  (−9.4 %, −3.1 σ, for Fe10; −8.0 %, 2.6 σ, for Fe20), worse in lead
  (+6.2 %, 1.8 σ).
- **QGSP_BIC deposits more of the pion energy** (containment +2.2 % to
  +5.1 %, 4.3–11.3 σ) but not in the scintillator: its pion signal per
  GeV is within 1.3 % of FTFP_BERT's.  In lead the extra energy goes
  into the absorber, so the pion sampling fraction falls by 4.6 %
  (−4.4 σ).
- **What holds for all lists:** the resolution ranking, the 14–15 %
  gain from finer iron sampling, e/π < 1 for every design, and
  Fe10_Sc5_x100 closest to 1.  **What does not:** the size of the pion
  signal, e/π and the resolution, to 3–9 %.

## Recommendation

For the best pion resolution and the most uniform e/π response on
deposited energy, Fe10_Sc5_x100: 10 mm iron with 5 mm scintillator, 100
layers.  It is best under all three lists, by more than 4.7 σ over the
next design.  Do not use the e/π values of this round to judge
compensation, and in particular do not conclude that the 4:1 lead design
over-compensates.  Repeat the comparison with the Birks-quenched
scintillator signal first.

## Plots and renders

Checked after the review, against the tables above.
- **The plots agree with the tables:** pion resolution, e/π,
  containment and sampling fraction show the values and orderings quoted.
- **Longitudinal profiles** (`longitudinal_profile.png`, FTFP_BERT, from
  the per-layer detector sums): the electron showers peak in the order of
  the designs' radiation lengths, lead first (about 60 mm), then Fe20_Sc5
  (about 120 mm), then Fe10_Sc5 (about 180 mm), which has twice as much
  scintillator per millimetre of iron.  The pion showers peak at about
  1 λ (180–300 mm) and fall steadily to the back.  The vertical scale
  is per layer, so Fe20_Sc5 (60 thick layers) is higher than the others
  without holding more signal.
- **`last_layer_fraction` has no error bars:** it comes from the
  per-layer sums in `summary.json`, which carry no event-by-event spread.
  Its differences between lists (for example 7.5 against 5.2 × 10⁻⁴ for
  Fe20_Sc5) cannot be judged; this review did not rely on them.
- **The material panels of the renders are aliased.**  The mesh's bins
  are 20 mm long in z, coarser than or close to the layer pitch (25, 15
  and 12.5 mm).  The material at the cell centres therefore repeats with
  the beat of the two (100, 60 and 100 mm): the panels show 15, 25 and 15
  scintillator stripes instead of the 60, 100 and 120 layers.  The
  geometry is right: the profiles show every layer, and
  `tests/test_builds.py` checks the layer copy numbers.  But the renders
  cannot show the layering that step 5 of the guide asks to check.
- **Deposits:** nothing odd.  The mesh covers the calorimeter itself, and
  every deposit is in material.  The electron showers in lead end within
  about 400 mm.  The pion showers reach the calorimeter's
  sides (x = ±400 mm) at 10⁻³–10⁻² MeV per cell, a first sign of the
  lateral leakage that Fe10_Sc5_x100_w1200 below would measure.
- **Housekeeping:** `noncompensation` repeats `e_over_pi` as |e/π − 1|.

A mesh whose z bins divide every layer thickness would show the layers:
2.5 mm bins (608 of them from z = −10 mm) put a bin edge on every layer
boundary of all three designs.  The guide treats a change of mesh as a
new study; it only affects the six FTFP_BERT runs that write the mesh,
and no metric.  Your call whether it is worth it.

## Proposed next variants

The main proposal is not a variant: **analyse the same runs with the
Birks-quenched signal.**  `gdmlvar` 0.2.0 already computes the visible
energy (`<detector>_evis_MeV`) with Birks' constant from
`[physics] birks_mm_per_MeV`, but only in optical runs.  Writing it
whenever a Birks constant is given (a small change in `gdmlvar`), with
`birks_mm_per_MeV = { G4_PLASTIC_SC_VINYLTOLUENE = 0.126 }` and a
metrics option to use it as the signal, answers the compensation
question with the existing variants.

Two geometry variants then separate leakage from invisible energy.  The
calorimeter starts at z = 0 and hcal's world ends at z = 1700 mm, so 113
layers (1695 mm) is the deepest Fe10_Sc5 that fits; both variants pass
`tests/test_builds.py`.  A much deeper one (150 layers, 9.9 λ) needs a
larger world, which by the guide is a new study.

```toml
[[variants]]
name = "Fe10_Sc5_x113"
absorber_mm = 10.0
active_mm = 5.0
layers = 113
note = "Fe10_Sc5 13 % deeper (about 7.5 lambda, 1695 mm, the depth of the world): longitudinal leakage"

[[variants]]
name = "Fe10_Sc5_x100_w1200"
absorber_mm = 10.0
active_mm = 5.0
layers = 100
width_mm = 1200.0
note = "Fe10_Sc5 50 % wider (the width of the world): lateral leakage"
```

- **A second pion energy** (for example 20 GeV, as a new source) would
  show whether e/π depends on energy, the usual signature of a
  non-compensating calorimeter.  It doubles the pion runs.
- **Statistics are sufficient** for the ranking; the resolution errors
  are about 2.3 % relative at 1000 events.

## Limitations

- **Deposited energy, not light or charge:** no Birks quenching, no
  photostatistics, no time window.  Energy from delayed neutron
  interactions and captures is counted whenever it arrives.  This affects
  e/π most and the resolution less, and changes
  the absolute values but not, so far, the ranking.
- **"Containment" for pions is visible-energy fraction,** not geometric
  containment: it mixes leakage with energy that is never deposited.
- **One energy (10 GeV), one beam position (centred, normal incidence),
  1000 events per run.**
- **The renders cannot show the layering** (aliased mesh, see "Plots and
  renders"); the per-layer profiles do.
