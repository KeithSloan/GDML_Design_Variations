# 02: three materials, four thicknesses, two tilts

22 December 2026.  Follows [experiment 01](../01_tracks_8_slabs/README.md),
whose eight slabs changed several things at once.

## Prompts

As given to Claude, the design changing on the way:

> Your right more sensible would be five different materials and variations
> of different thickness, tilt, a combined report for each material plus
> individual runs one material for each combination all in one document.

> Forget a second study just make one study.

> Nope lets have n studies 3 materials each of 4 thickness and 2 tilts.

## How it was read

- **A study for each material**: `tracks_Al`, `tracks_Fe`, `tracks_Pb`.
  They share their code and differ only in the material.
- **Every combination** of 4 thicknesses and 2 tilts: 8 geometries each,
  24 in all.
- **One document**: a table, then for each material a page with all its
  traces and a 2 × 4 page with each on its own.

Chosen by the AI: the materials (light, medium and heavy), the thicknesses
2, 4, 6 and 8 mm, and the tilts 0° and 45°.

## Design

As experiment 01: 120 MeV protons, 2000 per geometry, FTFP_BERT_EMZ, the
scattering width checked against Highland's formula.  The combinations come
from a new `[matrix]` section of `study.toml`.

## Run

```bash
JOBS=3 pipeline/run_all.sh tracks_Al tracks_Fe tracks_Pb
```

## Results

Run on macOS with FreeCAD 26.3 and Geant4 11.4.3
([run_info.json](run_info.json)).  24/24 runs ok, no flags, 24/24 checks;
the largest difference from Highland is 5.1 % (Fe, 8 mm, 2.8 σ).

Scattering width (mrad):

| Thickness | Tilt | Al | Fe | Pb |
|---|---|---|---|---|
| 2 mm | 0° | 8.12 ± 0.11 | 20.60 ± 0.30 | 38.21 ± 0.65 |
| 4 mm | 0° | 11.75 ± 0.20 | 30.72 ± 0.57 | 57.3 ± 1.1 |
| 6 mm | 0° | 14.75 ± 0.24 | 39.31 ± 0.69 | 74.9 ± 1.1 |
| 8 mm | 0° | 17.74 ± 0.25 | 50.64 ± 0.88 | 87.1 ± 1.4 |
| 2 mm | 45° | 9.87 ± 0.18 | 24.92 ± 0.38 | 47.00 ± 0.94 |
| 4 mm | 45° | 14.56 ± 0.22 | 39.24 ± 0.67 | 70.1 ± 1.2 |
| 6 mm | 45° | 18.62 ± 0.33 | 50.75 ± 0.86 | 91.2 ± 1.4 |
| 8 mm | 45° | 22.46 ± 0.47 | 63.5 ± 1.1 | 113.7 ± 1.8 |

- **Material** matters most: at equal thickness lead scatters 4.7 to 5.1
  times as much as aluminium, and iron 2.5 to 2.9 times.
- **Thickness**: from 2 to 8 mm the width grows by a factor of 2.2 to 2.5,
  a little more than the factor of 2 from √thickness alone.
- **Tilt**: 45° makes the path 1.41 times longer and the width 1.21 to 1.31
  times larger; √1.41 alone would give 1.19.  Highland's logarithm and the
  energy the protons lose account for the rest, here and above.
- **All eight aluminium values are below Highland**, by 0.3 to 4.5 %.  That
  is inside the formula's 11 %, but one-sided; iron and lead fall on both
  sides.

Report: [report.pdf](report.pdf)

## Reading the report

- Each material has its own scale across the beam.
- A thickness and tilt has the same colour for all three materials.
- In `Pb_8mm_tilt0` the proton drawn hit a nucleus: its track ends in the
  slab, at the cross, and its secondaries are the thin lines in its panel.

## What it could lead to

Not designed or run; prompts for a next experiment:
- the same slabs at equal areal density (g/cm²) instead of equal thickness,
  to compare materials for a given mass;
- a second physics list (standard EM instead of option 4), to see whether
  the aluminium offset comes from the scattering model;
- more materials, such as water and copper.
