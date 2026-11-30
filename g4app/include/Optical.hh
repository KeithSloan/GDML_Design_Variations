// Optical photons in gdmlvar (physics lists named <LIST>+OPTICAL).
//
//   OpticalStackingAction   counts the optical photons created in each
//                           event: scintillation, Cherenkov, and Cherenkov
//                           from the primary alone (for the Frank-Tamm check)
//   OpticalSteppingAction   records how each optical photon ends.  A photon
//                           absorbed with status Detection at an optical
//                           surface with an EFFICIENCY property is counted for
//                           the SensDet detector of the volume it was about to
//                           enter, with its arrival time.
//   BirksMessenger          /gdmlvar/birks MATERIAL VALUE UNIT, before
//                           /run/initialize: Birks' constant of a material,
//                           applied by DetectorConstruction once the GDML is
//                           read (GDML has no place for it).  Used by the
//                           scintillation process and for the visible energy.
#ifndef GDMLVAR_OPTICAL_HH
#define GDMLVAR_OPTICAL_HH

#include <map>

#include "G4UImessenger.hh"
#include "G4UserStackingAction.hh"
#include "G4UserSteppingAction.hh"
#include "globals.hh"

class G4OpBoundaryProcess;
class G4UIcommand;

class OpticalStackingAction : public G4UserStackingAction
{
  public:
    G4ClassificationOfNewTrack ClassifyNewTrack(const G4Track* track) override;
};

class OpticalSteppingAction : public G4UserSteppingAction
{
  public:
    void UserSteppingAction(const G4Step* step) override;

  private:
    G4OpBoundaryProcess* Boundary();
    G4OpBoundaryProcess* fBoundary = nullptr;
    G4bool fLookedUp = false;
};

class BirksMessenger : public G4UImessenger
{
  public:
    BirksMessenger();
    ~BirksMessenger() override;
    void SetNewValue(G4UIcommand* command, G4String value) override;

    // material name -> Birks constant (Geant4 units), as set so far
    static const std::map<G4String, G4double>& Values();

  private:
    G4UIcommand* fCmd;
};

// Sets Birks' constant of every material named with /gdmlvar/birks; a name
// that is not a material of the geometry is a fatal error.
void ApplyBirksConstants();

#endif
