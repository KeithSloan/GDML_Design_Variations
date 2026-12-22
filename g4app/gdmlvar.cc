// gdmlvar - run one GDML geometry under one reference physics list.
//
//   gdmlvar -g design.gdml -p FTFP_BERT -m run.mac [-s SEED] [-o DIR]
//           [--no-overlap-check]
//
// The geometry comes from the GDML file; volumes with a SensDet auxiliary
// become detectors.  The physics list is any Geant4 reference list name,
// with an optional EM option suffix (FTFP_BERT_EMZ, QGSP_BIC_LIV, ...), and
// optionally +OPTICAL to add G4OpticalPhysics (scintillation, Cherenkov,
// optical photon transport; see Optical.hh).  The optical properties and
// surfaces come from the GDML file.
// The macro sets up the source (/gps/...), scoring and /run/beamOn.
// Results: DIR/events.csv and DIR/summary.json (see Recorder.hh); with
// /gdmlvar/tracks N also DIR/tracks.csv and DIR/volumes.csv (Tracks.hh).
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>

#include "Actions.hh"
#include "CountingExceptionHandler.hh"
#include "DetectorConstruction.hh"
#include "Optical.hh"
#include "Recorder.hh"
#include "Tracks.hh"
#include "VoxelMessenger.hh"

#include "G4OpticalParameters.hh"
#include "G4OpticalPhysics.hh"
#include "G4PhysListFactory.hh"
#include "G4RunManager.hh"
#include "G4RunManagerFactory.hh"
#include "G4ScoringManager.hh"
#include "G4UImanager.hh"
#include "G4VModularPhysicsList.hh"
#include "Randomize.hh"

namespace
{
const char* kVersion = "0.3.0";

void Usage()
{
  std::cerr << "usage: gdmlvar -g FILE.gdml -p PHYSICS_LIST -m MACRO [-s SEED] [-o DIR]\n"
               "               [--no-overlap-check]\n"
               "  PHYSICS_LIST  Geant4 reference list, e.g. FTFP_BERT, QGSP_BIC,\n"
               "                FTFP_BERT_EMZ, FTFP_BERT_LIV; add +OPTICAL for\n"
               "                optical photons (FTFP_BERT+OPTICAL)\n";
}

// "FTFP_BERT+OPTICAL" -> list "FTFP_BERT", optical true.  Unknown
// extensions are an error.
G4bool SplitPhysics(const std::string& name, std::string& list, G4bool& optical)
{
  std::istringstream is(name);
  std::getline(is, list, '+');
  optical = false;
  std::string ext;
  while (std::getline(is, ext, '+')) {
    if (ext == "OPTICAL") {
      optical = true;
    }
    else {
      std::cerr << "gdmlvar: unknown physics extension '+" << ext
                << "' (known: +OPTICAL)\n";
      return false;
    }
  }
  return true;
}

// Does the macro define a scoring mesh?
G4bool MacroUsesScoring(const std::string& macro)
{
  std::ifstream in(macro);
  if (!in) {
    return true;  // unknown: keep the default
  }
  std::stringstream text;
  text << in.rdbuf();
  return text.str().find("/score/") != std::string::npos;
}
}  // namespace

int main(int argc, char** argv)
{
  G4String gdml, physics, macro, outDir = ".";
  long seed = 12345;
  G4bool overlapCheck = true;

  for (int i = 1; i < argc; ++i) {
    const std::string a = argv[i];
    auto next = [&](const char* what) -> std::string {
      if (i + 1 >= argc) {
        std::cerr << "gdmlvar: " << a << " needs " << what << "\n";
        std::exit(2);
      }
      return argv[++i];
    };
    if (a == "-g") gdml = next("a GDML file");
    else if (a == "-p") physics = next("a physics list name");
    else if (a == "-m") macro = next("a macro file");
    else if (a == "-s") seed = std::atol(next("a seed").c_str());
    else if (a == "-o") outDir = next("a directory");
    else if (a == "--no-overlap-check") overlapCheck = false;
    else if (a == "-h" || a == "--help") {
      Usage();
      return 0;
    }
    else {
      std::cerr << "gdmlvar: unknown argument " << a << "\n";
      Usage();
      return 2;
    }
  }
  if (gdml.empty() || physics.empty() || macro.empty()) {
    Usage();
    return 2;
  }

  std::string listName;
  G4bool optical = false;
  if (!SplitPhysics(physics, listName, optical)) {
    return 2;
  }
  G4PhysListFactory factory;
  factory.SetVerbose(0);
  if (!factory.IsReferencePhysList(listName)) {
    std::cerr << "gdmlvar: '" << listName << "' is not a Geant4 reference physics list\n";
    return 2;
  }

  G4Random::setTheSeed(seed);

  auto* runManager = G4RunManagerFactory::CreateRunManager(G4RunManagerType::SerialOnly);
  // Replaces the run manager's default handler; counts warnings by code.
  auto* handler = new CountingExceptionHandler;
  // The scoring manager enables the /score/ commands, and with it Geant4
  // uses coupled transportation for every particle.  Optical runs, which
  // track many photons, create it only if the macro scores; other runs
  // always do, as before, so their results do not change.
  if (!optical || MacroUsesScoring(macro)) {
    G4ScoringManager::GetScoringManager();
  }

  G4VModularPhysicsList* physicsList = factory.GetReferencePhysList(listName);
  physicsList->SetVerboseLevel(0);
  if (optical) {
    physicsList->RegisterPhysics(new G4OpticalPhysics(0));
    G4OpticalParameters::Instance()->SetVerboseLevel(0);
  }

  Recorder& rec = Recorder::Instance();
  rec.SetOutputDir(outDir);
  rec.SetExceptionHandler(handler);
  rec.SetInfo("app_version", kVersion);
  rec.SetInfo("gdml", gdml);
  rec.SetInfo("physics_list", physics);
  rec.SetInfo("macro", macro);
  rec.SetInfo("seed", std::to_string(seed));
  rec.SetInfo("overlap_check", overlapCheck ? "on" : "off");
  rec.SetInfo("optical", optical ? "on" : "off");
  rec.SetOptical(optical);

  runManager->SetUserInitialization(new DetectorConstruction(gdml, overlapCheck));
  runManager->SetUserInitialization(physicsList);
  runManager->SetUserInitialization(new ActionInitialization(optical));

  auto* voxelMessenger = new VoxelMessenger;
  auto* birksMessenger = new BirksMessenger;
  auto* trackWriter = new TrackWriter(outDir);

  G4UImanager* ui = G4UImanager::GetUIpointer();
  const G4int status = ui->ApplyCommand("/control/execute " + macro);

  delete trackWriter;
  delete birksMessenger;
  delete voxelMessenger;
  delete runManager;
  return status == 0 ? 0 : 1;
}
