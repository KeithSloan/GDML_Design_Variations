# Creating the sample studies with Claude

[REPRODUCING.md](REPRODUCING.md) re-runs the published studies.  This
file re-creates them: the prompts below have Claude write each sample
study (`study.toml`, `build.py`, `metrics.py`) from a design brief, then
add the variants round by round, as in stages 1 and 2 of
[WORKFLOW.md](WORKFLOW.md).  They serve two purposes:
- the AI's part of the work can be repeated and checked, not only the
  runs;
- they are worked examples of the method in
  [NEW_STUDY_GUIDE.md](NEW_STUDY_GUIDE.md), which covers designing a study
  for a challenge of your own.

The rules in [CLAUDE.md](../CLAUDE.md) hold throughout:
- variants are added only as approved;
- no run is started unless you ask;
- nothing under `results/` is written by hand except `REVIEW.md`.

## How the studies came about

1. **Round 1.**  Three studies were designed to cover the pipeline's
   range, each with a reference check that does not depend on the design
   question:
   - **shield:** photons through a slab, checked against NIST attenuation;
   - **calorimeter:** electron and pion showers, checked against the MIP
     sampling fraction;
   - **detector:** crystal efficiency, with two custom materials, checked
     against attenuation.
2. **Round-1 reviews** ([docs/results/round1](results/round1/README.md))
   proposed the next variants:
   - equal-mass comparisons for the shield and the detector;
   - finer sampling for the calorimeter;
   - an energy-resolution metric for the detector;
   - a separate, deeper hadron calorimeter, hcal, because round 1 could
     not answer the calorimeter's pion questions.
3. **Round 2** added the approved proposals.  Its reviews are in
   [docs/results/round2](results/round2/README.md).
4. **Round 3** ran hcal for the first time and added **scintbar**, the
   first study with optical photons, after `gdmlvar` gained optical
   physics (0.2.0).  Its reviews are in
   [docs/results/round3](results/round3/README.md).

The prompts follow the same order: each study's round 1, then its
round 2, then hcal, then scintbar.

## Two ways to use the prompts

- **Matched**: Claude works from the full design brief given for each
  study below, and you approve the published variants.  The new study
  should then be the published one in substance.  Its results can be
  checked against the published tables run by run, with
  `tools/compare_results.py`.
- **Free**: give Claude only the study's one-paragraph *idea*, with
  prompts 1 to 4 of [NEW_STUDY_GUIDE.md](NEW_STUDY_GUIDE.md#9-prompts).
  Then use prompt E below to compare its design with the published one.
  This shows what the design stage contributes; the results are not
  expected to match run by run.

## Set up a workspace

Re-create a study in a separate worktree, with the published study
removed, so that `main` stays untouched and the comparison is a `git
diff`:

```bash
cd GDML_Design_Variations
git worktree add ../GDV_recreate -b recreate main
cp pipeline/local.env ../GDV_recreate/pipeline/     # if you have one
cd ../GDV_recreate
git rm -r -q studies/shield                         # the study to re-create
git commit -q -m "Remove shield, to re-create it from its brief"
```

- **Calorimeter:** remove `studies/calorimeter` and `studies/hcal`
  together, and re-create them in that order.  hcal loads the
  calorimeter's code.
- **scintbar:** remove `studies/scintbar` and its entry in
  `EXPECTED_SD` in `tests/test_builds.py`.  The optical support in
  `gdmlvar` and the pipeline stays: it is not part of the study.
- **Running Claude:** start it in `../GDV_recreate`: Claude Code in that
  folder, or the folder connected in the desktop app.
- **Afterwards:** `git worktree remove ../GDV_recreate` removes the
  folder; the `recreate` branch stays in your clone.

## The prompts

Use them in order, one at a time.  Each ends by reporting back to you.
`<study>` is shield, calorimeter, detector, hcal or scintbar; the brief,
the idea and the variants for each are in the study sections below.
Prompt D runs a quick look; [REPRODUCING.md](REPRODUCING.md#run-one-study)
has a run prompt for each study at full statistics.

### A. Design from the brief

```text
We are re-creating the <study> sample study of this repository from its
design brief, to check that the design stage can be repeated.  Read
README.md, CLAUDE.md, docs/WORKFLOW.md, studies/README.md and
docs/NEW_STUDY_GUIDE.md.  Do not read the published version of this
study until I ask you to: not its files in git history or on other
branches, not its folders under docs/results/, and not the paper's
sections on the sample studies.

The brief:

<paste the study's brief>

Create studies/<study>/ (study.toml, build.py, metrics.py) following
studies/README.md, with only the baseline variants the brief names.
build.py uses freecad.gdml.GDMLDesign only.  Every metric has an error,
or None for values fixed by the geometry.  Use the metric, detector,
source and physics-list names exactly as the brief gives them.  Then
run python3 tools/export_csv.py <study> and the checks in CLAUDE.md, and
fix what fails.  If FreeCAD is available, generate the baselines' GDML
(GDV_ONLY='<baseline>' pipeline/gen_gdml.sh <study>, with FreeCAD closed)
and show me the design tree and the masses of the main volumes.  Commit.
Finish with a list of everything in the brief you had to interpret.
```

### B. Propose the round-1 variants

```text
Propose the round-1 variants as a [[variants]] block, following section 4
of docs/NEW_STUDY_GUIDE.md, each with a note giving the question it
answers, and the cost (exports, runs).  Do not add them yet.
```

### C. Approve the published round-1 variants

```text
For this re-creation, approve exactly the published round-1 variants
below instead.  First compare them with your proposal in a few lines:
what you proposed that they lack, and the reverse.  Then replace the
variants in study.toml with these, in this order (they include the
baselines), regenerate the CSV tables, run the checks and commit.

<paste the study's round-1 variants>
```

### D. Quick look, against round 1

```text
With FreeCAD closed and the conda environment active, run
    EVENTS_SCALE=0.1 pipeline/run_all.sh <study>
in the background and check on it.  When it finishes, report runs ok
and failed, overlaps and the reference checks, then run
    python3 tools/compare_results.py --ref docs/results/round1 <study>
and show its output.  Expect "different event count" and CONSISTENT.
The metrics without errors (masses, depths, areal densities) must all
agree: if any differ, the geometry or the materials are not the
published ones, so tell me which.  Also compare the column names of
results/<study>/metrics.csv with docs/results/round1/<study>/metrics.csv
and list any published metric missing from yours: the tool compares
only metrics in both.  Do not change anything to make a check pass.
```

For full statistics, use prompt 3 of [REPRODUCING.md](REPRODUCING.md)
with `<study>` and `--ref docs/results/round1`.  On the platform of the
published runs (macOS arm64, Geant4 11.4.3), runs can come out
IDENTICAL: each run's seed is fixed by its name.  A build that places
the same volumes in a different order or with different rounding can
change the random sequence, and then CONSISTENT is the expected verdict.

### E. Compare the design with the published one

```text
Now compare studies/<study> with the published version: git diff main
-- studies/<study>, and git show main:studies/<study>/<file> for each
file.  List the differences in geometry, materials, variants, physics
lists, sources, events, metrics, reference checks and tolerances, and
say for each whether it can change a result.  Do not change either
version.
```

### F. Round 2

Each study section below gives its round-2 prompt.  After it, run prompt
D again with `--ref docs/results/round2`, and prompt E.

## Shield

**Idea** (free mode):

```text
A study of gamma shielding: which material and thickness of slab
between a Cs-137 source and a person gives the lowest dose, and which
is best per unit mass.  It should include a check against tabulated
attenuation data.
```

**Brief** (matched mode, prompt A):

```text
Study name: shield.  Title: "Gamma shield slab (Cs-137, 662 keV)".

Question: which shield material and thickness gives the lowest dose
behind it, and the lowest dose for a given mass per unit area (areal
density) - the trade-off when weight matters.  Primary metric
dose_transmission, lower is better.

Geometry, in a 400 x 400 x 400 mm world of G4_Galactic (vacuum, so only
the shield attenuates):
- a slab "Shield", width_mm x width_mm x thickness_mm of the variant's
  material, front face at z = 0; thickness 0 means no slab;
- a water phantom "Phantom" (G4_WATER), width_mm x width_mm x phantom_mm,
  front face at z = phantom_front_mm: the only sensitive detector,
  "Phantom";
- build() refuses a slab that would reach the phantom.
Defaults: width_mm = 300, phantom_mm = 10, phantom_front_mm = 150.
Variant parameters: material, thickness_mm.

Physics lists: FTFP_BERT, FTFP_BERT_EMZ, FTFP_BERT_LIV.  Only photons are
involved, so only the EM option varies.
Source "Cs137_pencil": gamma, 0.661657 MeV, from (0, 0, -150) mm along
+z, 100000 events.
Mesh: half size (150, 150, 90) mm, centre (0, 0, 80) mm, 60 x 60 x 90
bins, written by FTFP_BERT only.

Metrics per run:
- dose_per_photon_Gy: mean phantom energy x 1.602176634e-13 J/MeV /
  phantom mass (from summary.json), error from the standard deviation;
- uncollided_fraction: photons reaching the phantom uncollided, with a
  binomial error;
- areal_density_g_cm2 (density as Geant4 used it x thickness) and
  shield_mass_kg, without errors.
Across runs, relative to the variant No_shield with the same physics
list and source:
- dose_transmission = dose / dose without a shield;
- buildup_factor = dose_transmission / uncollided_fraction;
- mass_attenuation_eff_cm2_g = -ln(dose_transmission) / areal density.
Compare and plot dose_transmission, uncollided_fraction and
buildup_factor.

Reference check: the uncollided fraction must be exp(-mu/rho x areal
density), and 1 for No_shield.  Take mu/rho (cm2/g, with coherent
scattering) at 661.657 keV from tools/attenuation_refs.py; it needs
xraydb, so pip install it in the conda environment, or ask me.
Tolerance 2 % (uncollided_rel_tol = 0.02).

Baseline variants for now: No_shield (material G4_Pb, thickness 0, the
reference for the transmission) and Pb_10mm (G4_Pb, 10 mm).
```

**Round-1 variants** (prompt C):

```toml
[[variants]]
name = "No_shield"
material = "G4_Pb"
thickness_mm = 0.0
note = "reference for the transmission"

[[variants]]
name = "Pb_5mm"
material = "G4_Pb"
thickness_mm = 5.0

[[variants]]
name = "Pb_10mm"
material = "G4_Pb"
thickness_mm = 10.0

[[variants]]
name = "Pb_20mm"
material = "G4_Pb"
thickness_mm = 20.0

[[variants]]
name = "W_5mm"
material = "G4_W"
thickness_mm = 5.0

[[variants]]
name = "W_10mm"
material = "G4_W"
thickness_mm = 10.0

[[variants]]
name = "Fe_20mm"
material = "G4_Fe"
thickness_mm = 20.0

[[variants]]
name = "Fe_40mm"
material = "G4_Fe"
thickness_mm = 40.0

[[variants]]
name = "Concrete_50mm"
material = "G4_CONCRETE"
thickness_mm = 50.0

[[variants]]
name = "Concrete_100mm"
material = "G4_CONCRETE"
thickness_mm = 100.0
```

**Round 2** (prompt F):

```text
Round 1 is done.  Read docs/results/round1/shield/REVIEW.md.  Add the
three variants of its "Proposed next variants" section as approved
(W_12mm and Fe_29mm at the areal density of Pb_20mm, and Pb_40mm), with
notes starting "round 2:", after the round-1 variants, which stay
unchanged so their runs are reused.  Regenerate the CSV tables, run the
checks and commit.
```

## Calorimeter

**Idea** (free mode):

```text
A study of sampling calorimeters: which absorber, active medium and
layer structure gives the best energy resolution for electrons in a
compact depth, how the response to pions compares (e/pi), and where
the physics lists disagree for hadron showers.
```

**Brief** (matched mode, prompt A):

```text
Study name: calorimeter.  Title: "Sampling calorimeter (1 GeV
electrons, 10 GeV pions)".

Question: the best electromagnetic energy resolution (sigma/E of the
active-layer signal for 1 GeV electrons) for a compact depth, and an
e/pi signal ratio close to 1; note where the physics lists disagree for
pions.  Primary metric resolution, lower is better.

Geometry, in a 400 x 400 x 1400 mm world of G4_Galactic:
- a vacuum envelope "Calorimeter", width_mm x width_mm x depth, front
  face at z = 0, where depth = layers x (absorber_mm + active_mm);
- inside it, layer i (0 .. layers-1) is an absorber absorber_mm thick
  followed by an active layer active_mm thick, both width_mm square;
- the first absorber ("Absorber") and active layer ("Active") are built
  once; the others are placed copies with copy number i, so every hit
  records its layer;
- sensitive detectors "Absorber" and "Active".
Defaults: width_mm = 200, absorber_material = G4_Pb, active_material =
G4_PLASTIC_SC_VINYLTOLUENE.  Variant parameters: absorber_material,
active_material, absorber_mm, active_mm, layers.

Physics lists: FTFP_BERT, QGSP_BIC (a different hadronic cascade),
FTFP_BERT_EMZ (EM option 4).
Sources, both from (0, 0, -50) mm along +z: "e_1GeV" (e-, 1000 MeV,
2000 events) and "pi_10GeV" (pi+, 10000 MeV, 500 events).
Mesh: half size (100, 100, 310) mm, centre (0, 0, 310) mm, 40 x 40 x 124
bins, written by FTFP_BERT only.

Metrics per run (the signal is the energy in the active layers):
- resolution = standard deviation / mean of the signal, with its
  statistical error;
- stochastic_term = resolution x sqrt(E/GeV), electron sources only;
- sampling_fraction = mean(active) / mean(active + absorber), with an
  error that includes their covariance;
- containment = mean(active + absorber) / beam energy;
- signal_MeV_per_GeV;
- f_mip, the MIP sampling fraction from minimum dE/dx and the densities
  Geant4 used, and e_over_mip = sampling_fraction / f_mip;
- shower_max_layer and last_layer_fraction, from the per-copy sums of
  "Active" in summary.json;
- depth_mm, depth_X0 and depth_lambda, from the radiation and
  interaction lengths in summary.json.
Across runs: e_over_pi = signal per GeV for electrons / for pions, same
variant and physics list, on the pion rows.
Extra plot: the longitudinal profile (fraction of the signal per layer
against fractional depth), one panel per source, first physics list.
Compare resolution, sampling_fraction, containment and e_over_pi; plot
those and stochastic_term.

Reference check: e_over_mip for electron sources within 0.55-1.0
(e_over_mip_range in [checks]).  Minimum dE/dx in MeV cm2/g, from the
PDG tables: G4_Pb 1.122, G4_W 1.145, G4_Fe 1.451,
G4_PLASTIC_SC_VINYLTOLUENE 1.956, G4_lAr 1.519.

Baseline variant for now: Pb2_Sc4_x60 (2 mm lead, 4 mm scintillator, 60
layers, about 21 X0).
```

**Round-1 variants** (prompt C):

```toml
[[variants]]
name = "Pb2_Sc4_x60"
absorber_mm = 2.0
active_mm = 4.0
layers = 60
note = "baseline, about 21 X0"

[[variants]]
name = "Pb4_Sc4_x30"
absorber_mm = 4.0
active_mm = 4.0
layers = 30
note = "coarser sampling, same lead"

[[variants]]
name = "Pb1_Sc2_x120"
absorber_mm = 1.0
active_mm = 2.0
layers = 120
note = "finer sampling, same lead"

[[variants]]
name = "W1p4_Sc4_x60"
absorber_material = "G4_W"
absorber_mm = 1.4
active_mm = 4.0
layers = 60
note = "compact tungsten version"

[[variants]]
name = "Fe6_Sc4_x60"
absorber_material = "G4_Fe"
absorber_mm = 6.0
active_mm = 4.0
layers = 60
note = "iron, about 20 X0 but 600 mm deep"

[[variants]]
name = "Pb2_LAr4_x60"
active_material = "G4_lAr"
absorber_mm = 2.0
active_mm = 4.0
layers = 60
note = "liquid-argon active layers"
```

**Round 2** (prompt F):

```text
Round 1 is done.  Read docs/results/round1/calorimeter/REVIEW.md.  Add
the two variants of its "Proposed next variants" section as approved
(W0p7_Sc2_x120 and Pb1_LAr2_x120), with notes starting "round 2:", after
the round-1 variants, which stay unchanged.  Its hadron-calorimeter
proposal is a separate study (see hcal), not a variant.  Regenerate the
CSV tables, run the checks and commit.
```

## Detector

**Idea** (free mode):

```text
A study of scintillation crystals for Cs-137 gamma spectroscopy: which
crystal material and size gives the highest full-energy-peak
efficiency, including two crystals not in Geant4's NIST material list,
with a check that the crystals attenuate as tabulated.
```

**Brief** (matched mode, prompt A):

```text
Study name: detector.  Title: "Gamma-ray crystal detector (Cs-137,
662 keV)".

Question: the highest absolute full-energy-peak efficiency at 662 keV;
report the peak-to-total ratio and crystal mass as the trade-offs.
Primary metric peak_efficiency_abs, higher is better.

Geometry, in a 300 x 300 x 500 mm world of G4_Galactic:
- a closed tube "Housing" of housing_material, walls housing_mm thick on
  the side and at both ends: outer radius radius_mm + housing_mm, length
  length_mm + 2 x housing_mm, front face at z = 0;
- inside it, centred, the crystal "Crystal": radius radius_mm, length
  length_mm, of the variant's material; sensitive detector "Crystal";
- monitor_gap_mm behind the housing, a vacuum disc "Monitor", 5 mm
  radius and 1 mm thick, sensitive detector "Monitor", used only to
  count uncollided pencil-beam photons.
Custom materials, added with GDMLDesign.addMaterial: LYSO, 7.1 g/cm3,
formula Lu9Y1Si5O25 (Lu1.8 Y0.2 SiO5); LaBr3, 5.08 g/cm3, formula
LaBr3; Ce doping ignored in both.
Defaults: housing_mm = 1, housing_material = G4_Al, monitor_gap_mm = 5.
Variant parameters: material, radius_mm, length_mm.

Physics lists: FTFP_BERT, FTFP_BERT_EMZ, FTFP_BERT_LIV.
Sources, both gamma, 0.661657 MeV, at (0, 0, -100) mm:
- "Cs137_cone": into a cone of 30 degrees half-angle about +z, which
  covers a 3 inch crystal at 100 mm, 100000 events;
- "Cs137_pencil": along +z, 50000 events, for the attenuation check.
Mesh: half size (50, 50, 60) mm, centre (0, 0, 45) mm, 50 x 50 x 60 bins,
written by FTFP_BERT only.

Metrics, from deposited energy (no detector resolution):
- cone source: total_efficiency_abs (events above threshold_MeV = 0.010)
  and peak_efficiency_abs (E >= E0 - peak_window_MeV, with 0.002), both
  per photon emitted into 4 pi (the fraction in the cone x the cone's
  share of 4 pi); peak_to_total;
- pencil source: uncollided_fraction at the monitor, and
  interaction_probability (events above threshold);
- both: crystal_mass_kg.
Extra plot: the deposited-energy spectra of the cone source, first
physics list.
Compare and plot peak_efficiency_abs, total_efficiency_abs,
peak_to_total and uncollided_fraction.

Reference check: the uncollided fraction must be exp(-sum of mu/rho x
rho x path) through the two housing walls and the crystal length, with
mu/rho at 661.657 keV from tools/attenuation_refs.py for G4_Al and every
crystal material, LYSO and LaBr3 included.  Tolerance 2 %
(uncollided_rel_tol = 0.02).

Baseline variant for now: NaI_1p5in (G4_SODIUM_IODIDE, 1.5 x 1.5 inch:
radius 19.05 mm, length 38.1 mm; the reference).
```

**Round-1 variants** (prompt C):

```toml
[[variants]]
name = "NaI_1p5in"
material = "G4_SODIUM_IODIDE"
radius_mm = 19.05
length_mm = 38.1
note = "1.5 x 1.5 inch NaI(Tl), reference"

[[variants]]
name = "NaI_3in"
material = "G4_SODIUM_IODIDE"
radius_mm = 38.1
length_mm = 76.2
note = "3 x 3 inch NaI(Tl)"

[[variants]]
name = "CsI_1p5in"
material = "G4_CESIUM_IODIDE"
radius_mm = 19.05
length_mm = 38.1

[[variants]]
name = "BGO_1p5in"
material = "G4_BGO"
radius_mm = 19.05
length_mm = 38.1

[[variants]]
name = "LYSO_1p5in"
material = "LYSO"
radius_mm = 19.05
length_mm = 38.1

[[variants]]
name = "LaBr3_1p5in"
material = "LaBr3"
radius_mm = 19.05
length_mm = 38.1
```

**Round 2** (prompt F).  The round-1 review also proposed a metrics
change, so this prompt changes `metrics.py` as well:

```text
Round 1 is done.  Read docs/results/round1/detector/REVIEW.md.  Add the
three variants of its "Proposed next variants" section as approved
(BGO_2in, BGO_eqmass_NaI3in and LYSO_2in), with notes starting
"round 2:", after the round-1 variants, which stay unchanged.

Then make its proposed metrics change, to this specification:
- a [resolution.fwhm_662keV] table in study.toml giving each crystal's
  typical FWHM at 662 keV as a fraction: G4_SODIUM_IODIDE 0.070,
  G4_CESIUM_IODIDE 0.085, G4_BGO 0.10, LYSO 0.075, LaBr3 0.030, with a
  comment saying where such values are published and that real
  detectors vary with size, quality and readout;
- in metrics.py, for the cone source, smear each event's deposited
  energy with a Gaussian of sigma = FWHM/2.355 x sqrt(E x E0), seeded
  from the run key so that re-analysis gives the same numbers (events
  with no deposit stay at 0), and add:
  - fwhm_keV, without an error;
  - resolved_peak_efficiency_abs: full-energy events whose smeared
    energy lies within E0 +- peak_window_fwhm x FWHM (peak_window_fwhm
    = 1.0), per photon emitted into 4 pi;
  - peak_purity: those events / all events in that window;
  - peak_to_compton: the peak height, resolved peak counts / (1.0645 x
    FWHM in keV), over the mean height per keV of the Compton plateau
    (compton_region_MeV = [0.358, 0.382]);
  - a second spectrum plot, with the resolution applied;
- add the three new efficiency and ratio metrics to compare and plot.
The round-1 runs are reused: only their analysis changes.  Regenerate
the CSV tables, run the checks and commit.
```

## hcal (hadron calorimeter)

Re-create it after the calorimeter, in the same worktree.

**Idea** (free mode):

```text
Following the round-1 calorimeter review (docs/results/round1/
calorimeter/REVIEW.md): a hadron calorimeter deep and wide enough to
contain 10 GeV pion showers, to compare e/pi and pion resolution across
absorbers and samplings, and the hadronic physics lists, including
high-precision neutron transport.
```

**Brief** (matched mode, prompt A):

```text
Study name: hcal.  Title: "Hadron calorimeter, contained (10 GeV pions
and electrons)".  It follows from the round-1 calorimeter review
(docs/results/round1/calorimeter/REVIEW.md; read it): the calorimeter's
variants were 0.8-2.5 interaction lengths deep and could not answer its
pion questions.

Question: e/pi closest to 1 and the best pion energy resolution, for a
contained shower; and how much FTFP_BERT, QGSP_BIC and FTFP_BERT_HP
disagree.  FTFP_BERT_HP adds high-precision neutron transport, which
matters for hydrogen-rich scintillator.  Primary metric resolution,
lower is better.

Geometry: the calorimeter's layers, reused rather than copied: hcal's
build.py and metrics.py load studies/calorimeter/build.py and
metrics.py by path (importlib).  World 1200 x 1200 x 3400 mm of
G4_Galactic.  Defaults: width_mm = 800, absorber_material = G4_Fe,
active_material = G4_PLASTIC_SC_VINYLTOLUENE.

Physics lists: FTFP_BERT, QGSP_BIC, FTFP_BERT_HP (it needs Geant4's
neutron data, installed with conda-forge's geant4, and is the slowest).
Sources, both from (0, 0, -100) mm along +z, 1000 events each:
"e_10GeV" (e-, 10000 MeV) and "pi_10GeV" (pi+, 10000 MeV).
Mesh: half size (400, 400, 760) mm, centre (0, 0, 750) mm, 40 x 40 x 76
bins, written by FTFP_BERT only.

Metrics: the calorimeter's, plus noncompensation = |e_over_pi - 1| on
the pion rows, with the error of e_over_pi (deposited energy only: no
Birks quenching or readout).  Compare resolution, e_over_pi,
containment and sampling_fraction; plot those and noncompensation and
last_layer_fraction.

Reference check: as the calorimeter's (e_over_mip within 0.55-1.0), with
the PDG minimum dE/dx in MeV cm2/g: G4_Pb 1.122, G4_Fe 1.451,
G4_PLASTIC_SC_VINYLTOLUENE 1.956.

Baseline variant for now: Fe20_Sc5_x60 (20 mm iron, 5 mm scintillator,
60 layers).
```

**Variants** (prompt C).  hcal has one round so far: designed in round 2,
run in round 3.  The depths in λ were estimated from the interaction lengths
Geant4 reported in round 1 (Fe 170 mm, Pb 183 mm, scintillator 700 mm):

```toml
[[variants]]
name = "Fe20_Sc5_x60"
absorber_mm = 20.0
active_mm = 5.0
layers = 60
note = "baseline iron/scintillator, about 7.5 lambda"

[[variants]]
name = "Fe10_Sc5_x100"
absorber_mm = 10.0
active_mm = 5.0
layers = 100
note = "finer iron sampling, same depth, about 6.6 lambda"

[[variants]]
name = "Pb10_Sc2p5_x120"
absorber_material = "G4_Pb"
absorber_mm = 10.0
active_mm = 2.5
layers = 120
note = "lead:scintillator 4:1 by thickness (compensation ratio), about 7.0 lambda"
```

Its published results are in [docs/results/round3/hcal](results/round3/hcal/REVIEW.md):
use prompt D with `--ref docs/results/round3`, and prompt E.

## scintbar (plastic scintillator bar, optical photons)

The first study with optical photons.  It needs `gdmlvar` 0.2.0 or later
and GDML workbench 2.2.17 or later (the optical functions of
GDMLDesign).  Read [studies/README.md](../studies/README.md), "Optical
photons", before prompt A.

**Idea** (free mode):

```text
A plastic scintillator bar read out at one end by a SiPM, crossed by
cosmic-ray-like muons at several distances from the SiPM: which
wrapping, surface finish and optical coupling give the most light and
the most uniform response along the bar, with Geant4's optical photons
(scintillation and Cherenkov light tracked to the SiPM) and checks that
the photon bookkeeping is right.
```

**Brief** (matched mode, prompt A):

```text
Study name: scintbar.  Title: "Plastic scintillator bar with SiPM
readout (optical photons)".  Read studies/README.md, "Optical photons",
and docs/NEW_STUDY_GUIDE.md on optical physics first.

Question: the most photoelectrons per muon at the far end (450 mm from
the SiPM), with the most uniform response along the bar (far/near
ratio, effective attenuation length); report the light collection
efficiency and where the photons are lost.  Primary metric pe_per_muon,
higher is better.

Geometry, in a 200 x 100 x 700 mm world of G4_Galactic, the bar centred
on the origin along z:
- "Wrapper": a box of the wrapping's material (G4_POLYETHYLENE for a
  black wrap, G4_TEFLON for PTFE, G4_MYLAR for ESR and the check
  mirror), wrap_thickness_mm thick, around
- "Enclosure": a box of optical air, air_gap_mm larger than the bar on
  every side and long enough for the coupling and SiPM, containing
- "Bar": length_mm x width_mm x thickness_mm (z, x, y) of EJ200;
  sensitive detector "Bar";
- "Coupling": sipm_x_mm x sipm_y_mm x coupling_mm on the bar's +z end
  face, of Grease (coupling = "grease") or OpticalAir ("air"); absent for
  coupling = "none";
- "SiPM": sipm_x_mm x sipm_y_mm x sipm_thickness_mm of G4_Si behind it,
  centred on the end face; sensitive detector "SiPM".
Custom materials (formula = atoms per formula unit): EJ200, 1.023 g/cm3,
C9H10; Grease, 0.97 g/cm3, C2H6OSi; OpticalAir, 0.001205 g/cm3,
N156O42Ar.

Optical properties, tables over photon energy from 2.0 to 3.6 eV
(photon_energy_eV), set in build.py with GDMLDesign 2.2.17:
- EJ200: RINDEX 1.58; ABSLENGTH abs_length_cm (none if 0); emission
  spectrum peaking at 425 nm (about 400-500 nm, from Eljen's curve);
  SCINTILLATIONYIELD yield_per_MeV x yield_scale; RESOLUTIONSCALE 1;
  SCINTILLATIONTIMECONSTANT1 decay_ns; SCINTILLATIONRISETIME1 rise_ns;
  SCINTILLATIONYIELD1 1.  Grease: RINDEX 1.46.  OpticalAir: RINDEX 1.0.
- Photocathode: a border surface from the volume in front of the SiPM
  (Coupling, or Bar) into the SiPM: dielectric_metal, polished,
  REFLECTIVITY 0, EFFICIENCY = the Hamamatsu S13360-6050CS photon
  detection efficiency (40 % at 450 nm, read from the datasheet's
  typical curve) for pde = "S13360", or 1 for pde = "ideal".
- Reflector: a border surface from the Enclosure into the Wrapper, so
  the wrapping is separate from the bar and total internal reflection
  in the bar is exact.  wrap = "esr": dielectric_metal, polished,
  reflectivity 0.98 down to 400 nm, 0.5 at 390 nm, 0.15 from 380 nm;
  "teflon": dielectric_metal, unified model, ground finish with no
  specular constants (Lambertian), reflectivity teflon_reflectivity;
  "none": no surface (the wrapper has no RINDEX, so light reaching it
  is lost).  Do not use a unified-model *backpainted surface on the bar
  for this: its reflection type also applies to total internal
  reflection.
- Bar surface: polished = no surface; ground = a unified-model
  dielectric_dielectric surface, ground finish, sigma_alpha_rad,
  SPECULARLOBECONSTANT 1, as border surfaces both ways between Bar and
  Enclosure.
- Check variant, wrap = "mirror": a perfect mirror in contact (border
  surface Bar -> Enclosure, dielectric_metal, REFLECTIVITY 1), no
  ABSLENGTH, and the SiPM covering the whole end face with pde ideal
  and no coupling.
Defaults: length_mm 500, width_mm 50, thickness_mm 10, air_gap_mm 0.1,
wrap_thickness_mm 0.1, sipm_x_mm 6, sipm_y_mm 6, sipm_thickness_mm 1,
coupling "grease", coupling_mm 0.1, pde "S13360", wrap "esr", finish
"polished", sigma_alpha_rad 0.2, teflon_reflectivity 0.93, rindex 1.58,
grease_rindex 1.46, photon_energy_eV [2.0, 3.6], abs_length_cm 380,
yield_per_MeV 10000, yield_scale 1, rise_ns 0.9, decay_ns 2.1.
Cite the sources of the optical data in study.toml: Eljen's EJ-200 data
(light output, 425 nm, 2.1 ns, 0.9 ns, 380 cm, n = 1.58, about 10 000
photons per MeV), the S13360-6050CS datasheet, 3M ESR (> 98 %), a PTFE
reflectance measurement, Eljen EJ-550 grease (n = 1.46), and Birks'
constant for PVT (0.126 mm/MeV; published 0.123-0.143).

Physics: lists FTFP_BERT+OPTICAL (the study) and FTFP_BERT (checks that
optical physics leaves the energy deposited unchanged);
birks_mm_per_MeV = { EJ200 = 0.126 }; for FTFP_BERT+OPTICAL the command
/process/optical/scintillation/setFiniteRiseTime true.
Sources, mu- at 4000 MeV going (0, -1, 0), 500 events each, from
(0, 20, z) mm: "mu_near" z = 200 (50 mm from the SiPM end), "mu_centre"
z = 0, "mu_far" z = -200.

Metrics (optical runs, design variants): pe_per_muon (detected
scintillation photons / yield_scale + detected Cherenkov photons),
pe_per_MeV, collection_efficiency (detected / made, scintillation),
cherenkov_fraction, t1_mean_ns and t1_spread_ns (first detected photon;
only at yield_scale 1), and the fractions of all photons detected,
absorbed in the bulk, absorbed at a surface and escaped.  Derived over
the three positions: attenuation_per_m (1 / effective attenuation
length, from an exponential fit), attenuation_length_mm (only if the
loss is above 2 sigma), far_near_ratio.  Every run: edep_mean_MeV and
edep_mpv_MeV (peak of a kernel density estimate, bootstrap error).
Compare edep_mpv_MeV and edep_mean_MeV between the lists; plot
pe_per_muon, collection_efficiency, attenuation_per_m, far_near_ratio,
t1_spread_ns, edep_mpv_MeV, and pe per muon against the distance.

Reference checks: scint_yield_ratio = photons made / (yield x visible
energy), 1 within 1 %; cherenkov_ratio = the primary's Cherenkov photons
/ Frank-Tamm (constant n over the table's energy range, the bar's
thickness), 1 within 3 %; delivered_fraction (check variant) = detected
/ made, 1 within 1e-4; edep_mpv_MeV against the Landau-Vavilov-Bichsel
most probable loss (PDG), within 5 %, with polyvinyltoluene's Z/A
0.54141, I = 64.7 eV, density 1.023 g/cm3 and Sternheimer parameters
a 0.16101, k 3.2393, x0 0.1464, x1 2.4855, Cbar 3.1997, delta0 0.

Baseline variant for now: ESR (the defaults).  Time a few muons with
GDV_ONLY before proposing the event counts: photons are expensive.
```

**Variants** (prompt C), as approved for round 1 and run in round 3:

```toml
[[variants]]
name = "ESR"
note = "reference: specular reflector over an air gap, polished bar, grease"

[[variants]]
name = "PTFE"
wrap = "teflon"
note = "diffuse (Lambertian) reflector instead of specular"

[[variants]]
name = "Bare"
wrap = "none"
note = "black wrapping, no reflector: light kept by total internal reflection only"

[[variants]]
name = "ESR_ground"
finish = "ground"
note = "ESR on a ground (not polished) bar surface"

[[variants]]
name = "PTFE_ground"
wrap = "teflon"
finish = "ground"
note = "PTFE on a ground bar surface"

[[variants]]
name = "ESR_airgap"
coupling = "air"
note = "ESR, SiPM coupled through a 0.1 mm air gap instead of grease"

[[variants]]
name = "ESR_SiPM3mm"
sipm_x_mm = 3.0
sipm_y_mm = 3.0
note = "ESR with a 3 x 3 mm SiPM (quarter of the area)"

[[variants]]
name = "Check_ideal"
wrap = "mirror"
coupling = "none"
pde = "ideal"
sipm_x_mm = 50.0
sipm_y_mm = 10.0
abs_length_cm = 0.0
yield_scale = 0.01
note = """check, not a design: perfect mirror, no absorption, detector over the
whole end face with efficiency 1 - every photon made must be detected
(yield scaled down 100x to keep it fast)"""
```

Its published results are in
[docs/results/round3/scintbar](results/round3/scintbar/REVIEW.md): use
prompt D with `--ref docs/results/round3`, and prompt E.  A quick look
takes about a tenth of the full run's 12 CPU-hours.

## What the comparison tells you

| Check | Tool | A difference means |
|---|---|---|
| design files | prompt E (`git diff main`) | a different reading of the brief; prompt E says whether it can change a result |
| metrics without errors: masses, depths, areal densities | `compare_results.py` | different geometry or materials |
| metrics with errors | `compare_results.py` pulls | at full statistics, a pull beyond 4 is a real difference; check the geometry first |
| missing metrics | prompt D's column comparison | metrics.py does not compute what the brief asks for |

A matched re-creation that passes all four reproduces the design stage as
well as the runs.
