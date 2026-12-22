// /gdmlvar/tracks N
//   Give before /run/beamOn.  Records every track of the first N events of
//   the run, and the outline of every volume as Geant4 has it:
//     tracks.csv   event,track,parent,particle,x_mm,y_mm,z_mm - one line per
//                  trajectory point, in order along each track
//     volumes.csv  volume,copy,material,x_mm,y_mm,z_mm - the corners of each
//                  placed volume's polyhedron, in world coordinates
//   Uses Geant4's own trajectory storage, which draws no random numbers:
//   events.csv is the same with and without it.
#ifndef GDMLVAR_TRACKS_HH
#define GDMLVAR_TRACKS_HH

#include <fstream>

#include "G4AffineTransform.hh"
#include "G4UImessenger.hh"
#include "globals.hh"

class G4Event;
class G4UIcmdWithAnInteger;
class G4VPhysicalVolume;

class TrackWriter : public G4UImessenger
{
  public:
    explicit TrackWriter(const G4String& outDir);
    ~TrackWriter() override;
    void SetNewValue(G4UIcommand* command, G4String value) override;

    // nullptr until main() has made one
    static TrackWriter* Instance() { return fInstance; }
    void BeginRun();
    void EndEvent(const G4Event* event);
    void EndRun();

  private:
    void WriteVolumes() const;
    void WriteDaughters(std::ofstream& out, const G4VPhysicalVolume* mother,
                        const G4AffineTransform& toWorld) const;
    void Store(G4bool on) const;

    static TrackWriter* fInstance;
    G4String fOutDir;
    G4int fEvents = 0;  // events to record; 0: off
    std::ofstream fOut;
    G4UIcmdWithAnInteger* fCmd;
};

#endif
