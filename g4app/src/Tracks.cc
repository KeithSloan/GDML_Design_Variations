#include "Tracks.hh"

#include <iomanip>

#include "G4Event.hh"
#include "G4LogicalVolume.hh"
#include "G4Material.hh"
#include "G4Polyhedron.hh"
#include "G4SystemOfUnits.hh"
#include "G4TrajectoryContainer.hh"
#include "G4TransportationManager.hh"
#include "G4UIcmdWithAnInteger.hh"
#include "G4UImanager.hh"
#include "G4VPhysicalVolume.hh"
#include "G4VSolid.hh"
#include "G4VTrajectory.hh"
#include "G4VTrajectoryPoint.hh"

TrackWriter* TrackWriter::fInstance = nullptr;

TrackWriter::TrackWriter(const G4String& outDir) : fOutDir(outDir)
{
  fInstance = this;
  fCmd = new G4UIcmdWithAnInteger("/gdmlvar/tracks", this);
  fCmd->SetGuidance("Write the tracks of the first N events to tracks.csv, and the");
  fCmd->SetGuidance("outlines of the volumes to volumes.csv.");
  fCmd->SetParameterName("N", false);
  fCmd->SetRange("N>=0");
  fCmd->AvailableForStates(G4State_PreInit, G4State_Idle);
}

TrackWriter::~TrackWriter()
{
  delete fCmd;
  fInstance = nullptr;
}

void TrackWriter::SetNewValue(G4UIcommand* command, G4String value)
{
  if (command == fCmd) {
    fEvents = fCmd->GetNewIntValue(value);
  }
}

void TrackWriter::Store(G4bool on) const
{
  G4UImanager::GetUIpointer()->ApplyCommand(on ? "/tracking/storeTrajectory 1"
                                               : "/tracking/storeTrajectory 0");
}

void TrackWriter::BeginRun()
{
  if (fEvents <= 0) {
    return;
  }
  Store(true);
  fOut.open(fOutDir + "/tracks.csv");
  fOut << "event,track,parent,particle,x_mm,y_mm,z_mm\n" << std::setprecision(8);
  WriteVolumes();
}

void TrackWriter::EndEvent(const G4Event* event)
{
  const G4int id = event->GetEventID();
  if (fEvents <= 0 || id >= fEvents) {
    return;
  }
  G4TrajectoryContainer* all = event->GetTrajectoryContainer();
  const std::size_t n = (all != nullptr) ? all->entries() : 0;
  for (std::size_t i = 0; i < n; ++i) {
    const G4VTrajectory& t = *(*all)[i];
    for (G4int k = 0; k < static_cast<G4int>(t.GetPointEntries()); ++k) {
      const G4ThreeVector p = t.GetPoint(k)->GetPosition() / mm;
      fOut << id << ',' << t.GetTrackID() << ',' << t.GetParentID() << ','
           << t.GetParticleName() << ',' << p.x() << ',' << p.y() << ',' << p.z() << '\n';
    }
  }
  if (id == fEvents - 1) {
    Store(false);  // the remaining events run at full speed
  }
}

void TrackWriter::EndRun()
{
  if (fOut.is_open()) {
    fOut.close();
    Store(false);
  }
}

void TrackWriter::WriteVolumes() const
{
  std::ofstream out(fOutDir + "/volumes.csv");
  out << "volume,copy,material,x_mm,y_mm,z_mm\n" << std::setprecision(8);
  const G4VPhysicalVolume* world = G4TransportationManager::GetTransportationManager()
                                     ->GetNavigatorForTracking()
                                     ->GetWorldVolume();
  WriteDaughters(out, world, G4AffineTransform());
}

void TrackWriter::WriteDaughters(std::ofstream& out, const G4VPhysicalVolume* mother,
                                 const G4AffineTransform& toWorld) const
{
  const G4LogicalVolume* lv = mother->GetLogicalVolume();
  for (std::size_t i = 0; i < lv->GetNoDaughters(); ++i) {
    const G4VPhysicalVolume* pv = lv->GetDaughter(i);
    if (pv->IsReplicated()) {
      continue;  // the workbench writes placements only
    }
    const G4AffineTransform here =
      G4AffineTransform(pv->GetRotation(), pv->GetTranslation()) * toWorld;
    const G4Polyhedron* ph = pv->GetLogicalVolume()->GetSolid()->GetPolyhedron();
    for (G4int k = 1; ph != nullptr && k <= ph->GetNoVertices(); ++k) {
      const G4ThreeVector p = here.TransformPoint(G4ThreeVector(ph->GetVertex(k))) / mm;
      out << pv->GetLogicalVolume()->GetName() << ',' << pv->GetCopyNo() << ','
          << pv->GetLogicalVolume()->GetMaterial()->GetName() << ',' << p.x() << ','
          << p.y() << ',' << p.z() << '\n';
    }
    WriteDaughters(out, pv, here);
  }
}
