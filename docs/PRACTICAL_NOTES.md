# Practical notes

Things learned running and extending the pipeline on a Mac (November
2026) that the other documents do not say, or say only in passing.  Most
of them cost time once.

## FreeCAD

- **Ways to make GDML:**
  - `pipeline/gen_gdml.sh`, and step 1 of `pipeline/run_all.sh` when GDML
    is missing, use `freecadcmd` and the workbench's
    `CommandLine/fcstd2gdml.py` (2.2.18 or later), `JOBS` variants at a
    time.  FreeCAD may be open.  Designs built this way have no colours in
    the saved `.FCStd` (there is no view), so none in the GDML.
  - `GDV_GUI=1 pipeline/gen_gdml.sh` starts a FreeCAD with its GUI, for
    older workbenches.  **FreeCAD must not be running**; the script stops,
    before anything has been generated, if it is.
  - Inside a running FreeCAD (Python console, or the FreeCAD MCP server's
    `execute_code`): `generate_gdml.generate("<study>", ...)`.
  - Once the GDML exists, `run_all.sh` skips step 1 and does not need
    FreeCAD at all.
- **Quit means Cmd+Q on macOS:** closing the window leaves FreeCAD
  running.  "Address already in use" when starting the MCP RPC server
  also means an older FreeCAD is still running.
- **An empty world needs workbench 2.2.19 or later.**  Before that its GDML
  is rejected by Geant4 ("Referenced volume 'dummy' was not found").  With
  an older one, use a volume of the world's material instead.
- **`freecadcmd` needs `lxml`** for the workbench.  FreeCAD.app includes
  it; conda-forge's `freecad` package does not (`conda install lxml`).
- **After updating the workbench** (`git pull` in
  `~/Library/Application Support/FreeCAD/Mod/GDML`), quit and restart
  FreeCAD: a running FreeCAD keeps the old code.
- **The FreeCAD MCP server** has two parts that must match: the addon
  (the "MCP Addon" workbench, in `Mod/FreeCADMCP`) and the server the
  Claude app starts (`uvx freecad-mcp`, from PyPI).
  - The RPC server does not start by itself: MCP Addon workbench → Start
    RPC Server, or tick Auto-Start Server.
  - `get_rpc_status` reports `version_check`.  After an addon update,
    quit the Claude app, run `uv cache clean freecad-mcp` (`--force` if
    it waits) and reopen it, so that `uvx` fetches the matching server.
  - `freecad-robust-mcp` is a different package that also installs a
    command called `freecad-mcp`.
- **Working through the MCP server:** the workbench prints a great deal,
  so wrap GDMLDesign calls in `contextlib.redirect_stdout` and print
  tracebacks explicitly (`traceback.format_exc()`); otherwise a failure
  shows no reason.  To bring a GDML file back, print it xz-compressed and
  base64-encoded.
- **GDMLDesign quirks met so far:**
  - colours: one of 12 names (black, blue, brown, cyan, gray, grey,
    green, magenta, orange, red, white, yellow), `'#RRGGBB'` or 3-4
    numbers; `"lightgrey"` is rejected.  The geometry stand-in now
    checks this too.
  - exported border surfaces get `1` appended to their names
    (`PhotocathodeBorder` → `PhotocathodeBorder1`).
- **A variant must fit the study's world** (`tests/test_builds.py` checks
  it); a bigger world is a new study.  Check a proposed variant with
  `tests/test_builds.py` before it goes into a review.

## Geant4 and gdmlvar

- **Which Geant4 `gdmlvar` uses:** CMake looks in the active conda
  environment first.  To use a Geant4 built from source instead:

  ```bash
  export Geant4_ROOT=<install>          # the prefix with lib/cmake/Geant4
  source <install>/bin/geant4.sh        # its data sets
  ```

  `Geant4_ROOT` is CMake's first search place and survives the
  `cmake --fresh` that `run_all.sh` uses when it rebuilds; `-DGeant4_DIR`
  on one manual build does not.  Check with
  `grep Geant4_DIR g4app/build/CMakeCache.txt`, or the version banner at
  the top of any `g4.log`.
- **`run_all.sh` rebuilds `gdmlvar`** whenever a file in `g4app/` is
  newer than the binary.
- **gdmlvar 0.2.0** added optical physics.  Runs without `+OPTICAL` give
  byte-identical `events.csv` to 0.1.0, so the published results of
  rounds 1 and 2 still reproduce.
- **Any scoring mesh (`/score/`) makes Geant4 use coupled transportation
  for every particle.**  `gdmlvar` therefore skips the scoring manager in
  optical runs whose macro does not score.
- **`pipeline/check_gdml.py`** loads GDML files in Geant4 in seconds
  (overlap check, 100 geantinos); add `-p FTFP_BERT+OPTICAL` for files
  with optical properties.
- **Testing without the Mac:** conda-forge's Geant4 installs with
  micromamba on Linux, enough to build and run `gdmlvar`; GDML from the
  real GDMLDesign can be made in the Mac's FreeCAD through the MCP server
  and copied over.  This is how the optical support was tested before
  its first run.

## Running studies

- **`run_all.sh` needs the study names, or `all`.**  Every study at full
  statistics takes hours.
- **A finished run is reused only with the same number of events.**
  Changing `EVENTS_SCALE` re-runs the study and replaces its `results/`;
  the published tables in `docs/results/` are not touched.  To get full
  statistics back, run again without `EVENTS_SCALE`; seeds come from the
  run names, so the results are the same as before.
- **Measured run times** on the MacBook Air (arm64, `JOBS` = CPUs − 1):
  shield, calorimeter and detector together about 50 process-minutes;
  scintbar's optical runs 2.5–5.3 s per muon (12 process-hours for the
  study), its runs without optical physics about 1 s for 500 muons.
- **Before reviewing,** compare the flags with the previous round's:
  identical flags mean the runs were reused, not repeated.

## Reviewing

- **The review needs the plots and renders,** not only
  `review_input.md`.  In round 3 they were checked afterwards and
  changed what the reviews could claim.
- **A mesh as coarse as the layers aliases.**  hcal's 20 mm bins against
  12.5–25 mm layers made the material panels show 15–25 stripes instead
  of 60–120 layers.  Choose bins whose edges fall on the layer
  boundaries.
- **A bootstrap error on a peak position needs many resamples.**  Forty
  resamples of a kernel-density mode gave errors from 0.009 to 0.053 MeV
  for 48 runs that all scatter by 0.018 MeV.  When many runs sample the
  same distribution, compare the quoted errors with their scatter.
- **Three positions cannot test a shape.**  A single exponential fitted
  to three points can hide a strongly curved response; look at the χ²
  or at the slope of each half.

## Optical photons

Lessons from the scintbar study; the how-to is in
[studies/README.md](../studies/README.md), "Optical photons".

- **Every material a photon crosses needs `RINDEX`.**  At a boundary
  into a material without one the photon is lost (`escaped_no_rindex`).
  The vacuum world has none, so put the optical parts in a box of
  "optical air" (air with `RINDEX` 1).
- **Prefer border surfaces to skin surfaces where volumes touch.**  A
  border surface (ordered pair of placements) takes precedence; a skin
  surface on a volume also acts where a photon leaves it into a
  neighbour, such as the coupling in front of a photodetector.
- **Do not model a diffuse wrapping as a unified-model "backpainted"
  surface on the scintillator.**  The surface's reflection type
  (Lambertian for PTFE) is then also applied to total internal
  reflection at that surface, which destroys the light guiding: a PTFE
  bar gave about 4 photoelectrons instead of about 500.  Make the
  reflector its own thin volume over an air gap, with a `dielectric_metal`
  surface from the air into it: polished for a specular reflector (ESR),
  unified-model ground with no specular constants for a Lambertian one
  (PTFE).  A ground scintillator surface is a unified-model
  `dielectric_dielectric` ground surface with `SPECULARLOBECONSTANT` 1,
  as border surfaces both ways.
- **A photodetector** is a sensitive volume entered through a
  `dielectric_metal` surface with `REFLECTIVITY` 0 and `EFFICIENCY`, as a
  border surface from the volume in front of it.
- **`SCINTILLATIONRISETIME1` only works with**
  `/process/optical/scintillation/setFiniteRiseTime true` (a
  `[physics.commands]` entry).
- **Birks' constant** is not in GDML: `[physics] birks_mm_per_MeV`.
  `gdmlvar` sets it after reading the GDML and before the physics is
  built, as Geant4 needs.  0.126 mm/MeV quenches a muon's light in
  plastic by about 2 %.
- **Build checks into an optical study:** a perfect-mirror, no-absorption
  variant with an ideal detector must detect every photon made; photons
  made / (yield × visible energy) = 1; the primary's Cherenkov photons /
  Frank–Tamm = 1.  All three caught or ruled out bookkeeping errors
  while the support was being written.
- **Cost:** about 10 000 photons per MeV in plastic, each tracked to its
  end.  Time a few events first.  A smaller yield (`yield_scale`) makes
  runs cheaper and still gives the mean light (scale the detected
  scintillation photons back up), but not its fluctuations or the timing.

## The GDML workbench

Found while adding the optical API (2.2.17), not fixed: `importGDML`
reads only the first `<skinsurface>`; the exporter names skin surfaces
"skin" + surface, so one surface on two volumes gives duplicate names;
the `finish` property of `GDMLopticalsurface` lacks a comma in its
`addProperty` call; `processMatrixSpreadsheet`'s one-column branch writes
cell "A0".  These belong in the workbench's issue tracker.
