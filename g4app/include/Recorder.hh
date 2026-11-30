// Collects results for one run (serial run manager only) and writes
//   events.csv    one line per event: energy per detector, uncollided flag
//   summary.json  run information, per-detector sums and per-copy sums,
//                 volume masses, counts of Geant4 warnings by code
// With optical physics (SetOptical), also:
//   events.csv    per detector <NAME>_evis_MeV (visible energy after Birks'
//                 saturation), <NAME>_photons (optical photons detected),
//                 <NAME>_cherenkov (of those, Cherenkov photons),
//                 <NAME>_t1_ns (arrival time of the first, nan if none);
//                 per event scint_photons, cherenkov_photons,
//                 cherenkov_primary (photons created)
//   summary.json  per detector evis and photon sums; "optical": photons
//                 created by process, how every photon ended, Birks' constants
#ifndef GDMLVAR_RECORDER_HH
#define GDMLVAR_RECORDER_HH

#include <fstream>
#include <map>
#include <string>
#include <vector>

#include "globals.hh"

class EdepSD;
class G4LogicalVolume;
class G4Run;
class CountingExceptionHandler;

class Recorder
{
  public:
    static Recorder& Instance();

    void SetOutputDir(const G4String& dir) { fOutDir = dir; }
    void SetInfo(const G4String& key, const G4String& value) { fInfo[key] = value; }
    void SetExceptionHandler(const CountingExceptionHandler* h) { fHandler = h; }

    void AddDetector(EdepSD* sd);
    void AddDetectorVolume(const G4String& sdName, G4LogicalVolume* lv);

    void BeginRun();
    void BeginEvent();
    void EndEvent(G4int eventID);
    void EndRun(const G4Run* run);

    // optical photons
    enum Produced { kScintillation, kCherenkov, kCherenkovPrimary, kNProduced };
    void SetOptical(G4bool on) { fOptical = on; }
    G4bool Optical() const { return fOptical; }
    void CountProduced(Produced kind) { ++fEventProduced[kind]; }
    void PhotonDetected(const G4String& sdName, G4double time, G4bool cherenkov);
    void PhotonEnded(const G4String& fate) { ++fFates[fate]; }
    void SetBirks(const G4String& material, G4double kB) { fBirks[material] = kB; }

  private:
    Recorder() = default;

    struct CopySums
    {
        G4double sum = 0.;
        G4double sum2 = 0.;
    };
    struct DetSums
    {
        EdepSD* sd = nullptr;
        std::vector<G4LogicalVolume*> volumes;
        G4double sum = 0.;
        G4double sum2 = 0.;
        G4long nonZero = 0;
        G4long uncollided = 0;
        std::map<G4int, CopySums> copies;
        // optical
        G4double evisSum = 0.;
        G4double photonSum = 0.;
        G4double photonSum2 = 0.;
        G4long withPhotons = 0;
        G4double cherenkovSum = 0.;
        G4long eventPhotons = 0;   // this event
        G4long eventCherenkov = 0; // this event
        G4double eventT1 = -1.;    // this event, < 0: none
    };

    G4String Path(const G4String& name) const;
    void WriteSummary(const G4Run* run, G4double seconds) const;

    G4String fOutDir = ".";
    std::map<G4String, G4String> fInfo;
    const CountingExceptionHandler* fHandler = nullptr;
    std::vector<G4String> fOrder;  // detector names, in registration order
    std::map<G4String, DetSums> fDets;
    std::ofstream fEvents;
    G4long fNEvents = 0;
    double fStartTime = 0.;

    G4bool fOptical = false;
    G4long fEventProduced[kNProduced] = {0, 0, 0};
    G4long fProduced[kNProduced] = {0, 0, 0};
    std::map<G4String, G4long> fFates;
    std::map<G4String, G4double> fBirks;
};

#endif
