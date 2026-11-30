# Round 3 results (30 November 2026)

Round 3 runs two studies for the first time:
- **hcal**, the deep hadron calorimeter proposed by the round-1
  calorimeter review and designed in round 2;
- **scintbar**, the first study with optical photons: a plastic
  scintillator bar read out by a SiPM, using the optical support added
  to `gdmlvar` (0.2.0) and the optical functions of GDMLDesign
  (workbench 2.2.17).

The shield, calorimeter and detector studies were not re-run: their
results and flags are those of [round 2](../round2/README.md).  The AI
reviews are stage 5 in [docs/WORKFLOW.md](../../WORKFLOW.md).

| Study | Variants | Runs | Reference checks | Review |
|---|---|---|---|---|
| hcal | Fe20_Sc5_x60, Fe10_Sc5_x100, Pb10_Sc2p5_x120 | 18/18 ok | 9/9 pass | [hcal/REVIEW.md](hcal/REVIEW.md) |
| scintbar | ESR, PTFE, Bare, ESR_ground, PTFE_ground, ESR_airgap, ESR_SiPM3mm, Check_ideal | 48/48 ok | 99/99 pass | [scintbar/REVIEW.md](scintbar/REVIEW.md) |

No run reported a geometry overlap or a Geant4 warning.

## Findings

- **hcal:**
  - 10 mm iron with 5 mm scintillator gives the best pion resolution
    under all three physics lists: σ/E = 0.121–0.134 for 10 GeV pions,
    14–15 % better than 20 mm iron in 0.9 λ less depth.
  - On deposited energy every design has e/π below 1, and the 4:1 lead
    design is far below (0.49–0.52).  This is because recoil protons in
    the scintillator count in full: no Birks quenching or time window is
    simulated.  The compensation question needs the quenched signal,
    which the review proposes.
  - FTFP_BERT_HP raises the pion signal by 3.6–7.2 % over FTFP_BERT
    (electrons unchanged); the rankings hold under all lists.
  - The renders' material panels are aliased: the mesh's 20 mm bins are
    coarser than the layers, so they show a beat pattern rather than the
    layers.  The geometry itself is right.
- **scintbar:**
  - ESR over an air gap on a polished bar with grease coupling gives the
    most light at every position (551–573 photoelectrons per 4 GeV muon)
    and a response flat to 4 % over 400 mm.  PTFE gives 10 % less at the
    far end; a black wrap 39 % less.
  - An air gap at the SiPM keeps only 40 % of the light; a ground bar
    surface costs 28 % (ESR) to 66 % (PTFE) at the far end and makes the
    response non-uniform, and not exponential: the light falls three
    times faster in the half of a ground PTFE bar near the SiPM than in
    the far half.
  - The optical bookkeeping is exact: with a perfect mirror and an ideal
    detector, every photon made was detected.  Scintillation photons
    match yield × visible energy within 0.06 % in the design variants,
    and the muon's Cherenkov photons match Frank–Tamm within 0.5 %.
  - The Landau-peak errors of single runs are unreliable (0.009–0.053
    MeV where the runs scatter by 0.018 MeV); the checks pass either way.

## Setup

| | |
|---|---|
| Machine | MacBook Air, arm64 (as round 2) |
| GDML | FreeCAD 1.1.4, GDML workbench 2.2.17 (Main bbef4a5) |
| Studies, pipeline, gdmlvar | branch `optical-physics`, commit 1caeae1 (gdmlvar 0.2.0) |
| Simulation | Geant4 11.4.3 MT (conda-forge) |
| Statistics | hcal 1000 e⁻ and 1000 π⁺ per run; scintbar 500 muons per position |
| Run time | scintbar optical runs 2.5–5.3 s per muon, 11.9 CPU-hours in all |

## Contents of each study folder

As in rounds 1 and 2: `REVIEW.md`, `review_input.md`, `metrics.csv`,
`flags.json`, `plots/`, and for hcal all six `render/` slices (the
mesh is written under FTFP_BERT only).  The plots and renders were
checked after the reviews were written; each review has a section on
them.
The full results stay in `results/`, which is not committed.

## Follow-up

The reviews propose, for approval:
- **hcal:** write the Birks-quenched visible energy also without optical
  physics, and re-analyse with it; then a deeper and a wider Fe10_Sc5
  variant to separate leakage from invisible energy; optionally a 20 GeV
  pion source; optionally a mesh with 2.5 mm bins in z, so the renders
  show the layers.
- **scintbar:** PTFE_R90, ESR_abs200 and ESR_lightground, which test how
  much the conclusions depend on the assumed reflectance, absorption and
  roughness; 1000 muons per position; readout at both ends as a design
  change; a steadier error for the Landau peak (analysis only); more
  muon positions to map the response near the SiPM.
