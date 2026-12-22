# Experiments: from an AI prompt to a report

Each folder here is one experiment: the prompts that started it, the design
they led to, the results and the report.  An experiment usually begins with
what the one before it showed, so the folders are numbered and read in
order.

| # | Experiment | Asked for | Result | Report |
|---|---|---|---|---|
| 01 | [8 slabs](01_tracks_8_slabs/README.md) | m geometries, n processes, p parameters; a coloured trace for each and one picture of all | 8/8 runs ok, 9/9 checks | [2 pages](01_tracks_8_slabs/tracks/report__FTFP_BERT_EMZ__p120.pdf) |
| 02 | [3 materials](02_tracks_3_materials/README.md) | a study per material, 4 thicknesses × 2 tilts, all in one document | 24/24 runs ok, 24/24 checks | [7 pages](02_tracks_3_materials/report.pdf) |
| 03 | [Copper added](03_tracks_copper/README.md) | the same slabs in copper | 8/8 new runs ok, 8/8 checks | [9 pages](03_tracks_copper/report.pdf) |

The larger studies (shield, calorimeters, detectors, scintillator bar) are
in [docs/results](../results), by round and with full reviews.  This folder
is for smaller experiments that grow from one prompt to the next.

## The process

```
 prompt ──> design ──> run ──> report ──> save ──> next prompt
  you        AI       script   script    script      you
              ^                  │
              └── fix what the ──┘
                  checks find
```

| Step | Done by | What happens |
|---|---|---|
| 1. Prompt | you | Say what to vary, what to keep fixed and what you want to see. |
| 2. Design | AI | Writes or changes `studies/<name>/`: `study.toml` (variants, source), `build.py` (geometry), `metrics.py` (what is measured, and a reference to check it against).  States how it read the prompt. |
| 3. Run | script | `pipeline/run_all.sh`: GDML with `freecadcmd` and the workbench's `fcstd2gdml.py`, then Geant4, then metrics and checks, with `JOBS` processes at a time. |
| 4. Report | script | `pipeline/tracks.py`, called by `run_all.sh`: the PDF.  No AI, so the same results always give the same report. |
| 5. Look | you and AI | Flags and reference checks first, then the pictures.  Faults found here go back to step 2. |
| 6. Save | script | `tools/save_experiment.py` files the results here. |
| 7. Next | you | The report suggests the next prompt. |

The numbers in a report come from Geant4 through the scripts, never from
the AI ([WORKFLOW.md](../WORKFLOW.md) explains the split).

### 1. The prompt

A useful prompt names:
- **what varies**, and its values: "4 thicknesses, 2 tilts";
- **how it is organised**: one study or several, and what each holds;
- **the output**: which pictures, what goes on a page, one document or many;
- **limits**: the number of processes, what must not change.

It need not say everything.  The AI chooses the rest and must say what it
chose: in experiment 02 the prompt gave 3 materials, 4 thicknesses and 2
tilts, and the AI picked Al, Fe and Pb, 2 to 8 mm, and 0 and 45 degrees.
Correct it in the next prompt; that is quicker than a perfect first one.

A template:

> Read CLAUDE.md and studies/README.md.  Starting from `studies/tracks_Al`,
> make a study that varies **\<parameters and values\>**, keeping
> **\<what stays fixed\>**.  Tell me how you read this and what you chose
> yourself.  Check a measured number against a formula or table.  Run the
> tests, and wait for my approval before a full run.  I want **\<pictures,
> pages\>** in one PDF.

### 2. The design

To make another study of this kind:
1. Copy `studies/tracks_Pb`, which reuses the code of `tracks_Al`.
2. In its `study.toml` change `[study] name` and `title`, the material in
   `[defaults]`, and the `name` template in `[matrix]`.
3. Change the lists in `[matrix.parameters]`: every combination becomes a
   geometry.  Eight fill one 2 × 4 page.
4. Add the study's detector to `EXPECTED_SD` in `tests/test_builds.py`.

For tungsten, say:

```bash
python3 tools/export_csv.py tracks_W
python3 tests/test_builds.py
```

### 3 and 4. Run and report

```bash
conda activate g4
FREECAD=/Applications/FreeCAD_26.3.app JOBS=3 \
    pipeline/run_all.sh tracks_Al tracks_Fe tracks_Pb
open results/tracks_report.pdf
```

(`FREECAD` can be set once in `pipeline/local.env`.)  A quick look first:
`EVENTS_SCALE=0.1`.  One study makes only its own report, in
`results/<study>/tracks/`; several also make the joint
`results/tracks_report.pdf`.

### 5. Look

- `results/<study>/flags.json` should have no flags.
- In `review_input.md`, "Reference checks": look at the signs as well as
  the sizes.  Differences all on one side mean something is off, even when
  each passes; that is how the wrong formula was found in experiment 01.
- In the pictures, one trace is **one random particle**.  It shows that the
  geometry and tracking work; compare designs with the metric, which uses
  every event.  `draw` in `study.toml` draws more particles.

### 6. Save

`results/` is not kept in git and is replaced by the next run, so file what
is worth keeping:

```bash
python3 tools/save_experiment.py 04_my_experiment tracks_Al tracks_W
```

This copies each study's `study.toml`, metrics, flags and review input,
draws the report, records the versions, and writes a `README.md` to
complete.  It never overwrites an experiment.  Then add a row to the table
above, and commit.
