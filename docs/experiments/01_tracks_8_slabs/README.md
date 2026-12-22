# 01: tracks through eight slabs

22 December 2026.  The first experiment that records particle tracks.

## Prompts

As given to Claude:

> How about an example of testing an example that produces particle tracks,
> works with m different geometries using n processes and p different
> parameters and produces m and 1 traces, where m is > that n.

> Pipe line should use the new create gdml using command line option.

> Each trace different colour.

and, after the first run:

> That produces 9 png, pleese create as a report with all and then eight
> different materials in a 2 x 4 layout.

## How it was read

- **m = 8** geometries, **n = 3** processes, **p = 3** parameters
  (material, thickness, tilt).
- **"m and 1 traces"**: a picture for each geometry and one with all.
- **The command-line option**: GDML workbench 2.2.18's `fcstd2gdml.py`,
  which exports without the FreeCAD GUI, so several can run at once.

## Design

120 MeV protons along +z hit a 200 × 200 mm slab in vacuum, 2000 per
geometry.  Slabs: vacuum (10 mm), water (20 mm), aluminium (10 mm; 20 mm;
20 mm tilted 45°), iron (8 mm), lead (4 and 8 mm).  Physics list
FTFP_BERT_EMZ.

**Measured:** the width of the scattering angle, in mrad.  **Checked
against:** Highland's formula (quoted as good to 11 %), and a straight track
through the vacuum slab.

## Results

Run on macOS with FreeCAD 26.3 and Geant4 11.4.3
([run_info.json](run_info.json)).  8/8 runs ok, no flags, 9/9 checks; the
largest difference from Highland is 3.8 % (1.9 σ).

| Geometry | Scattering (mrad) | Crossing the slab |
|---|---|---|
| Vacuum_10 | 0 | 100 % |
| Water_20 | 13.72 ± 0.26 | 98.2 % |
| Al_10 | 20.66 ± 0.36 | 96.9 % |
| Al_20 | 33.21 ± 0.57 | 96.2 % |
| Al_20_tilt45 | 44.76 ± 0.85 | 92.3 % |
| Fe_8 | 48.81 ± 0.83 | 95.0 % |
| Pb_4 | 56.34 ± 0.84 | 98.1 % |
| Pb_8 | 90.6 ± 1.4 | 95.7 % |

Report: [tracks/report__FTFP_BERT_EMZ__p120.pdf](tracks/report__FTFP_BERT_EMZ__p120.pdf)

## What was learned

- **The reference formula was corrected after the first comparison.**
  Every slab came out 3 to 11 % above Highland: each within its accuracy,
  but all on the same side.  The first version had left z²/β² out of the
  logarithm, as older texts do; it matters for protons this slow (β² ≈ 0.2).
  With the PDG's current form the differences fall on both sides.  The
  simulation was not changed.
- **An empty world cannot be exported.**  The first reference geometry had
  no slab, and its GDML referred to an undefined volume `dummy`, which
  Geant4 rejects (workbench 2.2.18).  Hence the vacuum slab.  Found here,
  and fixed in workbench 2.2.19.

## What it led to

The slabs mix materials, thicknesses and tilts, so few pairs differ in only
one thing.  [Experiment 02](../02_tracks_3_materials/README.md) separates
them.

## Reproducing

The study was replaced by those of experiment 02, but is in the git
history:

```bash
git switch --detach 9a6664a
JOBS=3 pipeline/run_all.sh tracks
git switch -
```
