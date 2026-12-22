# 03: copper added

22 December 2026.  Follows
[experiment 02](../02_tracks_3_materials/README.md), which suggested more
materials.

## Prompts

Claude offered: "I can add copper as `tracks_Cu`, with the same 4
thicknesses and 2 tilts ... Want me to add the copper study?"  The answer:

> yes

## Design

`tracks_Cu` is `tracks_Pb` with copper in place of lead: 120 MeV protons,
2000 per geometry, slabs of 2, 4, 6 and 8 mm at 0° and 45°, FTFP_BERT_EMZ,
checked against Highland's formula.  Nothing else changes, so it adds a
column to the table of experiment 02.

Copper (Z = 29, 8.96 g/cm³) is close to iron (Z = 26, 7.87 g/cm³), so this
also shows whether the method separates two similar materials.

## Run

```bash
JOBS=3 pipeline/run_all.sh tracks_Al tracks_Fe tracks_Cu tracks_Pb
python3 tools/save_experiment.py 03_tracks_copper tracks_Al tracks_Fe tracks_Cu tracks_Pb
```

Only copper was run.  The aluminium, iron and lead results are those of
experiment 02, reused by the pipeline.

## Results

Run on macOS with FreeCAD 26.3 and Geant4 11.4.3
([run_info.json](run_info.json)).  Copper: 8/8 runs ok, no flags, 8/8
checks; the largest difference from Highland is 4.6 % (8 mm at 45°, 2.4 σ).

Scattering width (mrad):

| Thickness | Tilt | Fe | Cu | Highland, Cu | Cu / Fe |
|---|---|---|---|---|---|
| 2 mm | 0° | 20.60 ± 0.30 | 22.75 ± 0.41 | 22.80 | 1.10 ± 0.03 |
| 4 mm | 0° | 30.72 ± 0.57 | 34.42 ± 0.63 | 34.35 | 1.12 ± 0.03 |
| 6 mm | 0° | 39.31 ± 0.69 | 44.98 ± 0.71 | 44.60 | 1.14 ± 0.03 |
| 8 mm | 0° | 50.64 ± 0.88 | 54.91 ± 0.93 | 54.77 | 1.08 ± 0.03 |
| 2 mm | 45° | 24.92 ± 0.38 | 28.20 ± 0.50 | 27.88 | 1.13 ± 0.03 |
| 4 mm | 45° | 39.24 ± 0.67 | 43.15 ± 0.68 | 42.86 | 1.10 ± 0.03 |
| 6 mm | 45° | 50.75 ± 0.86 | 59.9 ± 1.0 | 57.31 | 1.18 ± 0.03 |
| 8 mm | 45° | 63.5 ± 1.1 | 77.2 ± 1.4 | 73.75 | 1.22 ± 0.03 |

- **Copper scatters more than iron in all eight geometries**, by 8 to 22 %.
  Highland's formula gives 12 to 16 % for the same slabs.
- **Copper follows Highland closely up to 4 mm at 45°** (within 1.2 %).  The
  two longest paths, 6 and 8 mm at 45°, are 4.5 and 4.6 % above it, at about
  2.5 σ each: inside the formula's 11 %, and not enough to call a trend.

All four materials are in the report, with copper on pages 6 and 7:
[report.pdf](report.pdf)

## What it could lead to

Not designed or run; prompts for a next experiment:
- a second physics list, to see whether the small one-sided differences
  (aluminium below Highland, thick copper above) come from the scattering
  model;
- more protons for the two thickest tilted copper slabs, to see whether
  their 2.5 σ differences remain;
- the four materials at equal areal density instead of equal thickness.
