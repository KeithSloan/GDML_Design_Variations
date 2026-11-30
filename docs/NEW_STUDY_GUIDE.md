# Designing a study for a new design challenge

How to use this pipeline for a design question of your own: a different
shield, detector, collimator or calorimeter, or any geometry whose
performance under radiation you want to compare across variants.  It
covers the two stages where the AI helps (design and variations, see
[WORKFLOW.md](WORKFLOW.md)):
- creating the GDML (`build.py`);
- choosing what geometry and materials to vary;
- choosing what physics to vary (physics lists and sources);
- metrics and checks.

Section 9 has copy-paste prompts for Claude, and section 10 works through
an example.  The file formats are in [studies/README.md](../studies/README.md).
For prompts that re-create the four sample studies, see
[SAMPLE_STUDY_PROMPTS.md](SAMPLE_STUDY_PROMPTS.md).

## 1. The approach in brief

| Step | Decides | Written to | Who |
|---|---|---|---|
| Frame the question | objective, primary metric, what "better" means, the constraint (mass, size, depth, cost) | `[study]` | you, with the AI |
| Design | geometry as a parametric `build(gd, p)`, materials, detectors, world | `build.py`, `[world]`, `[materials]`, `[defaults]` | AI, you agree |
| Measure | metrics with errors, at least one reference check | `metrics.py`, `[analysis]`, `[reference]`, `[checks]` | AI, you agree |
| Geometry variations | which parameters change, over what range, at what constraint | `[[variants]]` | AI proposes, **you approve** |
| Physics variations | physics lists, sources, events | `[physics]`, `[[sources]]` | AI proposes, **you approve** |
| Run | GDML, Geant4 runs, metrics, checks, plots | `results/<study>/` | scripts |
| Review | validity, answer, physics-list dependence, next round | `REVIEW.md` | AI, **you decide** |

A study runs every geometry variant under every physics setting: n
variants and m settings (physics lists × sources) cost n FreeCAD exports
and n × m Geant4 runs.  Rounds stay small and the reviews pick what to run
next, so a study grows by adding variants, never by changing old ones.

## 2. Frame the question

Write the objective as the question the review must answer, in one or two
sentences, with the trade-off that matters:
- shield: "lowest dose behind the shield, and lowest dose per areal
  density";
- detector: "highest full-energy-peak efficiency; report peak-to-total and
  crystal mass".

Then fix:
- **The primary metric** and whether lower or higher is better.  It ranks
  the variants in `review_input.md`.
- **The constraint** under which variants are compared: equal mass, equal
  depth in X₀ or λ, equal size, or none.  It decides which variants are a
  fair comparison (section 4).
- **What a variant is not.**  Source energy, beam shape and physics model
  are physics settings, not geometry variants.  A change of world, beam
  line or scoring mesh is a new study: hcal is separate from the
  calorimeter for that reason.

## 3. Create the GDML: build.py

`build(gd, p)` builds one variant with the workbench's scripting API,
`freecad.gdml.GDMLDesign` (`gd`).  `pipeline/generate_gdml.py` calls it
inside FreeCAD for every variant, in a new document whose world is
already sized and whose custom materials are already added, then exports
the GDML.  `p` is the variant's parameters: `[defaults]` overlaid with
the variant's own keys.

**API.**  `gd.apiSummary()` in FreeCAD lists every function.
- **Solids:** `makeBox`, `makeTube`, `makeCone`, `makeSphere`,
  `makePolycone`, `makeTrd`, `makeTorus`, `makeXtru`, `makeTessellated`
  and the rest of the GDML solids.
- **Booleans:** `makeSubtraction`, `makeUnion`, `makeIntersection`.
- **Structure:** `makeAssembly`, `placeCopy`, `setSensitive`, `getVolume`.
- **Materials:** `listMaterials`, `addMaterial`.
- **Inspection:** `describe`, `designTree`.

Dimensions follow the GDML element: box and tube lengths are full lengths,
eltube lengths are half lengths.  Positions are in the mother's
coordinates.  Each `make*` returns the solid; `gd.getVolume(solid)` is its
logical volume, to pass as `parent=`.

**Conventions the sample studies follow** (they keep sources, meshes and
checks simple):
- Units are mm, MeV and g/cm³ everywhere, as in the key names
  (`thickness_mm`, `energy_MeV`).
- The beam runs along +z.  The design's front face is at z = 0 and the
  source sits at negative z.
- The world is vacuum (`G4_Galactic`), so only the design interacts.  Use
  `G4_AIR` only when air is part of the question.
- Repeated elements (layers, pixels, modules) are built once and placed
  with `gd.placeCopy(..., copynumber=i)`.
- Envelopes (a vacuum box holding the layers) keep the coordinates local.
- `build` raises `ValueError` for parameters that make no sense, such as a
  slab that would reach the phantom.  The variant is then reported as
  failed, not built wrong.

**Detectors.**  Mark every volume that should record energy with
`gd.setSensitive(vol, NAME)`.  What `gdmlvar` records follows from the
names:
- `events.csv` has one column `<NAME>_edep_MeV` per detector name, per
  event, summed over all volumes and copies with that name.  It also has
  `<NAME>_uncollided`: 1 if the primary entered the detector with its
  initial energy and direction.
- `summary.json` has, per detector, the sum and sum of squares of the
  energy for each copy number, over the run, but not per event.
  Per-copy values give mean profiles (the calorimeter's longitudinal
  profile), not event-by-event patterns.
- Segments you need event by event need their own names: each name is a
  column.
- A thin vacuum volume marked sensitive is a **monitor**.  It counts
  primaries passing a plane without disturbing them; the detector study's
  attenuation check uses one.

**Materials.**  Geant4's NIST materials are used by name (`G4_Pb`,
`G4_WATER`, `G4_PLASTIC_SC_VINYLTOLUENE`; `gd.listMaterials("PLASTIC")`
searches them).  Others go in `[materials]` with a density and a formula
or mass-fraction mixture; `generate_gdml.py` adds them with
`gd.addMaterial`.  Dopants are usually left out; say so in a comment.

**Reuse.**  A study can load another's `build.py` (or `metrics.py`) by
path, as hcal does with the calorimeter's.

**Testing a build, cheapest first:**
1. `python3 tests/test_builds.py` checks every variant of every study
   without FreeCAD.  It uses a stand-in for `GDMLDesign`
   (`tests/gdml_mock.py`) that has every public function, every solid,
   booleans, assemblies, copies and rotations, and checks:
   - volumes inside their mothers and the world;
   - no overlapping volumes in the same mother;
   - sources and mesh inside the world;
   - the expected detectors present.
   Add the study's detector names to `EXPECTED_SD` in the test; a study
   without an entry fails.
   - **Exact:** boxes, rotated or not.
   - **By radius, z and phi:** coaxial solids of revolution, so rings,
     shells and phi segments pass.
   - **By bounding box:** any other solid.  A report there can be a false
     alarm, and a box corner poking out of a tube is not seen.
   The stand-in also records and checks the optical functions
   (`addMatrix`, `setMaterialProperty`, `makeOpticalSurface`,
   `setSkinSurface`, `setBorderSurface`, workbench 2.2.17), but they do
   not change the geometry checks.
   `tests/test_gdml_mock.py` tests the stand-in itself.  When the
   workbench API changes, run `tests/compare_mock_freecad.py` inside
   FreeCAD to compare the stand-in with the real `GDMLDesign`.
2. In FreeCAD, build one variant and look at it:
   `GDV_ONLY='Baseline' pipeline/gen_gdml.sh <study>` (with FreeCAD
   quit: the script starts its own), or, inside a running FreeCAD (Python
   console or the FreeCAD MCP server),
   `generate_gdml.generate("<study>", only="Baseline")`.  The JSON next to
   each GDML file holds the design tree.
3. Check that Geant4 reads the GDML before the full matrix:
   `python3 pipeline/check_gdml.py results/<study>/gdml/*.gdml`.  It loads
   each file with `gdmlvar`, checks overlaps and sends 100 geantinos
   through it (`g4app/macros/check_gdml.mac`), and says which files fail
   and why; for an optical study add `-p FTFP_BERT+OPTICAL`, so the
   optical properties and surfaces are used too.  The same check works on
   any GDML file.  In the runs themselves, any overlap is a high-severity
   flag in the analysis.
4. The renders of a quick look (`results/<study>/render/`) show the
   material Geant4 used along the beam axis.

### Starting from an existing design

If the design already exists as a GDML file or a FreeCAD document, the
supported route is to re-express it in `build.py`:
- the quantities you want to vary become `p[...]` parameters;
- everything else is fixed, in `[defaults]` or in the code.

Then check the rebuilt baseline against the original.  Run both GDML files
through `pipeline/check_gdml.py` and compare the volumes in their
`results/check/<name>/summary.json`: names, materials, densities and
masses.  Importing the
GDML file inside `build.py` and editing it is possible in FreeCAD, but has
not been tried in this pipeline.

## 4. Choose the geometry and material variations

Each geometry or material variant costs one FreeCAD export and m Geant4
runs, and should answer a question.

1. **List the knobs** a designer of this thing would turn: material,
   thickness, size, number of layers or segments, sampling ratio, spacing,
   layer order, housing, distance to the source.  Everything else goes in
   `[defaults]`.
2. **Start from a baseline**: a standard or typical design, such as NaI
   1.5″, or Pb 2 mm / scintillator 4 mm × 60.
3. **Add a reference variant** if a metric is relative.  `No_shield` is the
   denominator of the shield's dose transmission.
4. **Change one thing at a time** from the baseline in round 1, in coarse
   steps across the plausible range: factors of about 2 in thickness, or
   one variant per candidate material.
5. **Compare at the constraint** the objective names.
   - The calorimeter variants have roughly equal depth in X₀.
   - Round 2 of the shield added W and Fe at the same areal density as
     Pb_20mm.
   - Round 2 of the detector added BGO at the mass of NaI 3″.
   Without this, a comparison of materials is also a comparison of mass or
   size.
6. **Check that each variant can answer its question** before approving
   it.
   - Round 1's calorimeters were 0.8–2.5 λ deep, so their pion results
     measured leakage, not the design.
   - The detector's 30° source cone is wide enough to cover its largest
     crystal.
   Estimate depths, masses and solid angles first.
7. **Keep rounds small**: 3 to 10 variants.  Leave the narrowing to the
   reviews, which propose the next variants with reasons.
8. **Never change a variant that has been run.**  Add a new one with a new
   name.  Earlier runs are then reused unchanged, and published tables stay
   reproducible.
9. **Name variants by their parameters**: letters, digits and `_`, with `p`
   for a decimal point (`Pb_20mm`, `W0p7_Sc2_x120`, `CsI_1p5in`).  Give
   each a `note` with its reason; later rounds start the note with
   `round N:`.

## 5. Choose the physics variations

Physics settings cost no FreeCAD exports, but every one multiplies the
runs.  Each physics list and each source should be there for a reason.

### Physics lists

`gdmlvar` takes any Geant4 reference list by name through
`G4PhysListFactory`, with an optional electromagnetic (EM) option suffix:
- `_EMZ`: standard option 4;
- `_LIV`: Livermore;
- `_PEN`: Penelope;
- `_EMV`, `_EMX`, `_EMY`: options 1 to 3;
- `_EM0`, `__GS`, `__SS`, `_WVI`, `__LE` (see `EM_OPTIONS` in
  `pipeline/study.py`).

An unknown name makes the run fail.  The reference lists in Geant4 11.4
include FTFP_BERT, QGSP_BIC, QGSP_BERT, QBBC, FTFP_INCLXX, QGSP_INCLXX and
Shielding, most with an `_HP` variant for neutrons.

Rules:
- **Vary one ingredient at a time.**  Compare EM options on one hadronic
  list (FTFP_BERT, FTFP_BERT_EMZ, FTFP_BERT_LIV), and hadronic models with
  the default EM (FTFP_BERT, QGSP_BIC).  A list that changes both at once
  tells you nothing about which one mattered.
- **Only vary what can matter** for the particles and energies in the
  design:

  | The design involves | Vary | Notes |
  |---|---|---|
  | photons and electrons up to a few MeV (shielding, spectroscopy, imaging, dosimetry) | EM option: FTFP_BERT, _EMZ, _LIV (and _PEN) | Different hadronic lists give the same answer here and only add runs.  In the samples, option 0 (plain FTFP_BERT) attenuated 662 keV photons 0.3–2.9 % more than NIST and simulated no X-ray escape, so quote EMZ or LIV. |
  | electromagnetic showers (GeV) | FTFP_BERT, FTFP_BERT_EMZ | In the calorimeter, EMZ changed the sampling fraction of thin layers. |
  | hadron showers | hadronic model: FTFP_BERT, QGSP_BIC (and others) | Pions need a design deep enough to contain them. |
  | neutrons below about 20 MeV, or hydrogen-rich active media | add `_HP` (FTFP_BERT_HP, QGSP_BIC_HP) | Needs Geant4's neutron data (installed with conda-forge's geant4), and is the slowest. |

- **Optical photons** (light in scintillators, Cherenkov radiators, light
  guides, photodetectors): name the list `LIST+OPTICAL`.  The optical
  physics is the same in every reference list, so one list is usually
  enough; a second list without `+OPTICAL` is a cheap check that the
  energy deposited does not change.  See studies/README.md, "Optical
  photons", for detectors, materials and cost, and
  [PRACTICAL_NOTES.md](PRACTICAL_NOTES.md#optical-photons) for the
  modelling pitfalls met in the scintbar study.
- **Put the list you would quote first.**  The analysis compares every
  other list against the first, the mesh and the extra plots use it by
  default, and the review quotes differences relative to it.
- **The spread between lists is not an uncertainty.**  The lists share
  components and data.  Agreement shows a conclusion does not depend on
  the model choice; it does not show the conclusion is right.

### Sources

Sources use Geant4's General Particle Source.  The pipeline writes a
mono-energetic source: a pencil beam, a point source emitting into a cone
about +z (`cone_half_angle_deg`), or a parallel beam over a disc
(`disc_radius_mm`).  `extra_gps` adds any other `/gps/` commands: a
spectrum, another position distribution.  They come after the generated
ones, so they can override them.

- **Separate checking from performance.**  A pencil beam gives the clean
  attenuation check: the uncollided fraction against exp(−μ/ρ·ρ·x).  A
  cone or disc gives the realistic figure: efficiency, dose map.  The
  detector study has one of each.
- **Cover the largest variant.**  A cone that misses part of the largest
  crystal biases the comparison.
- **Energy is a source variation.**  Several energies means several
  sources, each run on every variant under every list.
- **Particle type is a source too.**  The calorimeter's e/π comes from an
  electron and a pion source at the same energy, combined in `derived`.

## 6. Metrics and reference checks

`metrics.py` has two functions:
- `run_metrics(ctx)` turns one run's `events` and `summary` into
  `{name: (value, error)}`, plus reference values;
- `derived(rows, study)` adds metrics that combine runs, such as
  transmission relative to the reference variant, or e/π from two
  sources.

- **Every metric needs an error.**  Use `None` only for values fixed by the
  geometry (masses, depths, areal densities).  Those are compared exactly
  when results are reproduced.
- **Use what Geant4 used.**  Take densities, radiation and interaction
  lengths and masses from `summary.json` (`volumes`, `detectors`), not from
  your own tables.  They then describe the GDML that was actually run.
- **Have at least one reference check that does not depend on the design
  question.**  It tests the whole chain, FreeCAD → GDML → Geant4, in one
  number.  Options:
  - **photon attenuation:** the uncollided fraction of a pencil beam
    against exp(−Σ μ/ρ·ρ·x), with μ/ρ from `tools/attenuation_refs.py`.
    Its tables are valid up to 800 keV.  Add new materials to its
    `MATERIALS`, with the compositions Geant4 uses;
  - **a plausible range:** a value with an allowed range (the
    calorimeter's e/mip, 0.55–1.0);
  - **containment** close to 1 for a design meant to contain the shower;
  - **a mass or depth** you know from the design brief.
- **Tolerances** go in `[checks]`.  A value reference is flagged when it is
  off by more than `<metric>_rel_tol` (default 2 %) and more than 3σ.  A
  range reference is flagged when the value falls outside it.  Physics
  lists are flagged when they differ by more than 3σ and more than
  `physics_rel_tol` (default 1 %).
- **Deposited energy is not a detector signal.**  No light collection,
  quenching or electronics are simulated.  If the question needs a
  resolution, apply it in the analysis, as the detector study's
  `[resolution]` table does, and say where the values came from.

## 7. Statistics and cost

Choose the events per source so that the differences you care about come
out above 3 combined standard errors.  Errors scale as 1/√N.
- A fraction p from N events has a relative error √((1−p)/(pN)).  For 1 %
  on p = 0.1, N ≈ 90 000.
- A resolution σ/E has a relative error of about 1/√(2N).  For 1 %,
  N ≈ 5000.

Cost:
- each geometry variant is one FreeCAD export (0.7–1.8 s each for the
  samples) and m runs;
- `python3 pipeline/run_matrix.py <study> --dry-run` lists the runs;
- the run times of the published runs are in the `wall_seconds` column of
  `docs/results/round2/<study>/metrics.csv`.  The runs that write the
  scoring mesh are the slow ones.

Always do a quick look first:
- `EVENTS_SCALE=0.05 pipeline/run_all.sh <study>` takes a twentieth of the
  events;
- it shows whether the geometry, the checks and the metrics work before
  the compute is spent;
- the full run then redoes those runs automatically.

## 8. Limits of the pipeline as it stands

What `gdmlvar` and the scripts do not do.  A design question that needs
one of these needs an addition to `g4app/` or `pipeline/` first.  That is
design work: propose it, get it approved, test it.

- **Scoring** is the energy deposited per detector per event, the
  uncollided flag of the primary, per-copy sums, and the box mesh of
  energy deposit; with optical physics also the photons detected per
  detector, the first one's arrival time, and the photons made.  There is
  no fluence or particle spectrum at a surface, no particle counts by type,
  no other timing and no track information.
- **Physics** is the reference list, plus optical physics when the list is
  named `LIST+OPTICAL` (studies/README.md, "Optical photons").  No other
  constructor is added: no extra radioactive decay or other physics beyond
  what the list contains.  There are no electric or magnetic fields.
- **Per-physics-list commands** go in `[physics.commands]` and run before
  `/run/initialize` (for example `/process/em/fluo true`).  Two settings of
  the same list with different commands are not possible yet: the list's
  name is the setting's name.  `extra_gps` is per source and runs after
  `/run/initialize`, so only commands valid then work there.
- **The attenuation references** stop at 800 keV.  At higher energies
  another source of μ/ρ is needed.
- **GDML generation** needs the FreeCAD GUI and runs serially; on Linux
  without a display, use `GDV_XVFB=1`.  Each Geant4 run uses one thread;
  the parallelism is across runs.

## 9. Prompts

Use them one at a time, in order.  Each stops for you before compute is
spent or a decision is taken.  Claude Code started in the repository reads
`CLAUDE.md` by itself; in the desktop app, connect the repository folder.

### 1. Frame the study (no files yet)

```text
I want to use this repository's pipeline for a new design challenge:

<one paragraph: what is being designed, what it must achieve, the
constraints (size, mass, cost), the particles and energies involved,
and anything already decided>

Read README.md, CLAUDE.md, docs/WORKFLOW.md, docs/NEW_STUDY_GUIDE.md,
studies/README.md and the sample study closest to this one.  Then,
before writing any file, propose the study as a short design note:
1. the objective (the question the review must answer), the primary
   metric and whether lower or higher is better, and the constraint the
   variants are compared under;
2. the geometry: volumes, materials, which volumes are detectors and
   their SensDet names, coordinates (beam along +z, front face at z = 0),
   world size and material;
3. the parameters a variant can change, and their defaults;
4. the physics lists and sources, each with the reason it is there, which
   list comes first, and the events per source;
5. the metrics, how each error is estimated, and at least one reference
   check that does not depend on the design question;
6. the scoring mesh, if any;
7. anything the question needs that the pipeline cannot measure as it
   stands (the guide's section 8), and what change it would need;
8. the rough cost: exports, runs and run time.
Ask me about anything you would otherwise have to guess.
```

### 2. Write the design (baseline only)

```text
Agreed, with these changes: <changes, or "none">.

On a new branch <study>-design, create studies/<study>/ following
studies/README.md:
- study.toml with the agreed objective, world, materials, defaults,
  physics lists, sources, mesh, analysis, reference values and checks,
  and only the baseline variant (and the reference variant if the
  metrics need one);
- build.py using freecad.gdml.GDMLDesign only, raising ValueError for
  parameters that make no sense;
- metrics.py, with an error (or None for geometry values) for every
  metric, and the reference checks.
Add the study's detectors to EXPECTED_SD in tests/test_builds.py.
Run python3 tools/export_csv.py <study> and the checks in CLAUDE.md, and
fix what fails.  If FreeCAD is available, generate the baseline's GDML
(GDV_ONLY=<baseline> pipeline/gen_gdml.sh <study>, with FreeCAD closed, or
generate_gdml.generate through the FreeCAD MCP server) and show me the
design tree and the masses of the main volumes.  Commit; do not push.
```

### 3. Propose the variants

```text
Propose the round-1 geometry and material variants as a [[variants]]
block for study.toml, following section 4 of docs/NEW_STUDY_GUIDE.md:
the baseline, one change at a time across the plausible range, and
comparisons at <the constraint> where the objective needs them.  Give
each a note with the question it answers, and check that each can answer
it (fits the world, the source covers it, it contains what it must).
Give the cost: exports, runs (variants x physics lists x sources) and an
estimate of the run time from the published sample runs.  Do not add
them to study.toml yet.
```

### 4. Approve

```text
Approved: <names, or "all">, with these changes: <changes, or "none">.
Add them to study.toml exactly as approved, regenerate the CSV tables,
run the checks in CLAUDE.md and commit.
```

### 5. Quick look

```text
With FreeCAD closed and the conda environment active, run
    EVENTS_SCALE=0.05 pipeline/run_all.sh <study>
in the background and check on it.  When it finishes, report: runs ok
and failed (with the last error from g4.log), overlaps, Geant4 warnings,
and the reference checks from results/<study>/flags.json.  Look at
results/<study>/render/ and say whether the geometry Geant4 used is what
the design intended and whether the beam hits it.  Do not change the
design to make a check pass: if something is wrong, tell me the cause and
propose a fix.
```

### 6. Full statistics and review

```text
Run pipeline/run_all.sh <study> at full statistics, in the background.
When it finishes, review results/<study>/review_input.md following
docs/REVIEW_GUIDE.md, looking at the plots and renders, and write
results/<study>/REVIEW.md.  Validity first; every number from the
pipeline's outputs, with its error.
```

### 7. Next round

```text
From the proposals in results/<study>/REVIEW.md, approve: <names, with
any changes>.  Add them after the existing variants, with notes starting
"round <N>:", leaving the existing variants unchanged so their runs are
reused.  Regenerate the CSV tables, run the checks, commit, then run
pipeline/run_all.sh <study> and review again, comparing with the
previous round.
```

If a proposal changes `metrics.py` or the sources, say so in the
approval.  New metrics on existing runs need only the analysis to be run
again; a new source means new runs for every variant.

### 8. Publish a round

```text
Copy round <N> of <study> into docs/results/round<N>/<study>/: REVIEW.md,
review_input.md, metrics.csv, flags.json, the plots and the renders the
review refers to, and add the study to docs/results/round<N>/README.md
with the versions and statistics.  Commit on a branch; do not push.
```

## 10. Worked example: finding a void with X-rays

The challenge: an X-ray inspection station must show a small void inside
a metal casting.  How large a void can it see, at which tube energy, and
for which casting material and thickness?  A first prompt 1 could be:

```text
I want to use this repository's pipeline for a new design challenge:
X-ray inspection of castings for internal voids.  A beam crosses a
metal plate (aluminium or steel, 10-50 mm thick) that may contain a
small spherical or cubic void at mid-depth; a detector behind records
the signal.  I want to know the smallest void that gives a contrast
of a few per cent, at photon energies of 100-400 keV, for each
material and thickness.  Nothing else is decided.
```

A good design note should land on choices like these, and say why:
- **Objective and primary metric:** the contrast 1 − S_void / S_solid,
  higher is better.  The trade-off is the dose needed: with N photons the
  error on the contrast falls as 1/√N, so the contrast per error at a
  fixed N is also worth reporting.
- **Geometry knobs:**
  - plate material and thickness;
  - void size and depth.
  A void is a vacuum daughter volume of the plate.  The plate with no void
  is the reference variant.  The plate faces the beam at z = 0.
  Behind it sit, for the check, a thin vacuum monitor, and then the
  detector (a thin scintillator, sensitive).
- **Not geometry:** the photon energy.  It is a source variation, one
  source per energy.
- **Sources:** pairs of pencil beams per energy, one through the void and
  one through solid metal beside it.  The contrast comes from `derived`,
  combining the two sources of the same variant and list.  This doubles
  the sources: 3 energies give 6 sources.
- **Physics lists:** EM options only (FTFP_BERT, _EMZ, _LIV, perhaps
  _PEN), because photons of a few hundred keV in metal involve no hadronic
  physics.  At these energies scatter decides the contrast, and the EM
  options differ in their scattering models.  Put the list to be quoted
  first.
- **Reference check:** the uncollided fraction at the monitor for both
  beams, against exp(−μ/ρ·ρ·t) and exp(−μ/ρ·ρ·(t − d)).  The energies stay
  within the 800 keV limit of `tools/attenuation_refs.py`; the plate
  materials go in its `MATERIALS`.
- **Variants, round 1:** for one material and thickness, a void-size scan
  in factors of 2.  Then the other material at the thickness of equal
  attenuation at the middle energy: the constraint for a fair comparison.
- **Limits it should mention:** no detector response (the signal is
  deposited energy); no focal-spot blur or image (pencil beams sample two
  lines through the part).  An image would need a pixelated detector with
  per-event pixel signals, or per-copy sums, and a wider beam.

The prompts of section 9 then take it from the note to the first review.

## 11. Checklist before approving variants

- [ ] Every variant has a note saying what it answers, and a name made
      from its parameters.
- [ ] There is a baseline, and a reference variant if a metric is
      relative.
- [ ] Comparisons are made at the constraint the objective names (mass,
      depth, size).
- [ ] Each variant can answer its question (containment, source
      coverage, it fits the world); `tests/test_builds.py` passes.
- [ ] Each physics list and source has a reason; lists that cannot
      matter for these particles are left out; the first list is the one
      to quote.
- [ ] At least one reference check is independent of the design
      question.
- [ ] The events per source can resolve the differences that matter
      (section 7), and the cost (exports, runs, time) is acceptable.
- [ ] Nothing that has already been run is changed.
