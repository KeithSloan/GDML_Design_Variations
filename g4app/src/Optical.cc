#include "Optical.hh"

#include <sstream>

#include "Recorder.hh"

#include "G4IonisParamMat.hh"
#include "G4LogicalVolume.hh"
#include "G4Material.hh"
#include "G4OpBoundaryProcess.hh"
#include "G4OpticalPhoton.hh"
#include "G4ProcessManager.hh"
#include "G4Step.hh"
#include "G4SystemOfUnits.hh"
#include "G4Track.hh"
#include "G4UIcommand.hh"
#include "G4UIparameter.hh"
#include "G4UnitsTable.hh"
#include "G4VPhysicalVolume.hh"
#include "G4VProcess.hh"
#include "G4VSensitiveDetector.hh"

namespace
{
std::map<G4String, G4double>& BirksStore()
{
  static std::map<G4String, G4double> values;
  return values;
}
}  // namespace

// ---------------------------------------------------------------------------
G4ClassificationOfNewTrack OpticalStackingAction::ClassifyNewTrack(const G4Track* track)
{
  if (track->GetDefinition() == G4OpticalPhoton::Definition() && track->GetParentID() > 0) {
    const G4VProcess* creator = track->GetCreatorProcess();
    if (creator != nullptr) {
      const G4String& name = creator->GetProcessName();
      Recorder& rec = Recorder::Instance();
      if (name == "Scintillation") {
        rec.CountProduced(Recorder::kScintillation);
      }
      else if (name == "Cerenkov") {
        rec.CountProduced(Recorder::kCherenkov);
        if (track->GetParentID() == 1) {
          rec.CountProduced(Recorder::kCherenkovPrimary);
        }
      }
    }
  }
  return fUrgent;
}

// ---------------------------------------------------------------------------
G4OpBoundaryProcess* OpticalSteppingAction::Boundary()
{
  if (!fLookedUp) {
    fLookedUp = true;
    G4ProcessManager* pm = G4OpticalPhoton::Definition()->GetProcessManager();
    if (pm != nullptr) {
      G4ProcessVector* procs = pm->GetProcessList();
      for (std::size_t i = 0; i < procs->size(); ++i) {
        if (auto* b = dynamic_cast<G4OpBoundaryProcess*>((*procs)[i])) {
          fBoundary = b;
          break;
        }
      }
    }
  }
  return fBoundary;
}

void OpticalSteppingAction::UserSteppingAction(const G4Step* step)
{
  const G4Track* track = step->GetTrack();
  if (track->GetDefinition() != G4OpticalPhoton::Definition()
      || track->GetTrackStatus() != fStopAndKill)
  {
    return;  // only the last step of each optical photon
  }
  Recorder& rec = Recorder::Instance();
  const G4StepPoint* post = step->GetPostStepPoint();

  if (post->GetStepStatus() == fWorldBoundary) {
    rec.PhotonEnded("left_world");
    return;
  }
  G4OpBoundaryProcess* boundary = Boundary();
  if (post->GetStepStatus() == fGeomBoundary && boundary != nullptr) {
    switch (boundary->GetStatus()) {
      case Detection: {
        const G4VPhysicalVolume* pv = post->GetPhysicalVolume();
        const G4VSensitiveDetector* sd =
          pv != nullptr ? pv->GetLogicalVolume()->GetSensitiveDetector() : nullptr;
        if (sd != nullptr) {
          const G4VProcess* creator = track->GetCreatorProcess();
          const G4bool cherenkov = creator != nullptr && creator->GetProcessName() == "Cerenkov";
          rec.PhotonDetected(sd->GetName(), post->GetGlobalTime(), cherenkov);
          rec.PhotonEnded("detected");
        }
        else {
          rec.PhotonEnded("detected_not_sensdet");
        }
        return;
      }
      case Absorption:
        rec.PhotonEnded("absorbed_surface");
        return;
      case NoRINDEX:
        rec.PhotonEnded("escaped_no_rindex");
        return;
      default:
        break;
    }
  }
  const G4VProcess* proc = post->GetProcessDefinedStep();
  const G4String name = proc != nullptr ? proc->GetProcessName() : G4String("none");
  if (name == "OpAbsorption") {
    rec.PhotonEnded("absorbed_bulk");
  }
  else if (name == "OpWLS" || name == "OpWLS2") {
    rec.PhotonEnded("wavelength_shifted");
  }
  else {
    rec.PhotonEnded("other_" + name);
  }
}

// ---------------------------------------------------------------------------
BirksMessenger::BirksMessenger()
{
  fCmd = new G4UIcommand("/gdmlvar/birks", this);
  fCmd->SetGuidance("Birks' constant of a material of the geometry, e.g.");
  fCmd->SetGuidance("  /gdmlvar/birks EJ200 0.126 mm/MeV");
  fCmd->SetGuidance("Give it before /run/initialize; applied once the GDML is read.");
  auto param = new G4UIparameter("material", 's', false);
  fCmd->SetParameter(param);
  param = new G4UIparameter("value", 'd', false);
  param->SetParameterRange("value >= 0.");
  fCmd->SetParameter(param);
  param = new G4UIparameter("unit", 's', true);
  param->SetDefaultValue("mm/MeV");
  fCmd->SetParameter(param);
  fCmd->AvailableForStates(G4State_PreInit);
}

BirksMessenger::~BirksMessenger()
{
  delete fCmd;
}

void BirksMessenger::SetNewValue(G4UIcommand* command, G4String value)
{
  if (command != fCmd) {
    return;
  }
  std::istringstream is(value);
  G4String material, unit;
  G4double v = 0.;
  is >> material >> v >> unit;
  // mm/MeV is the usual unit; G4UnitDefinition has no such unit, so the
  // conversion is done here (Geant4 internal units: mm and MeV).
  G4double scale = 0.;
  if (unit == "mm/MeV") scale = mm / MeV;
  else if (unit == "cm/MeV") scale = cm / MeV;
  else if (unit == "um/MeV") scale = um / MeV;
  else if (unit == "g/cm2/MeV") scale = -1.;  // needs the density: see below
  else {
    G4ExceptionDescription msg;
    msg << "unit '" << unit << "' not one of mm/MeV, cm/MeV, um/MeV, g/cm2/MeV";
    G4Exception("BirksMessenger", "gdmlvar004", FatalErrorInArgument, msg);
    return;
  }
  // g/cm2/MeV is converted when applied, with the material's density;
  // store it as a negative number to mark it.
  BirksStore()[material] = scale > 0 ? v * scale : -v * (g / cm2) / MeV;
}

const std::map<G4String, G4double>& BirksMessenger::Values()
{
  return BirksStore();
}

void ApplyBirksConstants()
{
  for (const auto& [name, stored] : BirksStore()) {
    G4Material* mat = G4Material::GetMaterial(name, false);
    if (mat == nullptr) {
      G4ExceptionDescription msg;
      msg << "/gdmlvar/birks: no material '" << name << "' in the geometry";
      G4Exception("ApplyBirksConstants", "gdmlvar003", FatalException, msg);
      continue;
    }
    const G4double kB = stored >= 0 ? stored : -stored / mat->GetDensity();
    mat->GetIonisation()->SetBirksConstant(kB);
    Recorder::Instance().SetBirks(name, kB);
  }
}
