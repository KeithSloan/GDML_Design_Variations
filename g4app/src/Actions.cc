#include "Actions.hh"

#include "Optical.hh"
#include "Recorder.hh"
#include "Tracks.hh"

#include "G4Event.hh"
#include "G4GeneralParticleSource.hh"
#include "G4Run.hh"

PrimaryGeneratorAction::PrimaryGeneratorAction() : fGPS(new G4GeneralParticleSource) {}

PrimaryGeneratorAction::~PrimaryGeneratorAction()
{
  delete fGPS;
}

void PrimaryGeneratorAction::GeneratePrimaries(G4Event* event)
{
  fGPS->GeneratePrimaryVertex(event);
}

void RunAction::BeginOfRunAction(const G4Run*)
{
  Recorder::Instance().BeginRun();
  if (auto* tracks = TrackWriter::Instance()) {
    tracks->BeginRun();
  }
}

void RunAction::EndOfRunAction(const G4Run* run)
{
  Recorder::Instance().EndRun(run);
  if (auto* tracks = TrackWriter::Instance()) {
    tracks->EndRun();
  }
}

void EventAction::BeginOfEventAction(const G4Event*)
{
  Recorder::Instance().BeginEvent();
}

void EventAction::EndOfEventAction(const G4Event* event)
{
  Recorder::Instance().EndEvent(event->GetEventID());
  if (auto* tracks = TrackWriter::Instance()) {
    tracks->EndEvent(event);
  }
}

void ActionInitialization::Build() const
{
  SetUserAction(new PrimaryGeneratorAction);
  SetUserAction(new RunAction);
  SetUserAction(new EventAction);
  if (fOptical) {
    SetUserAction(new OpticalStackingAction);
    SetUserAction(new OpticalSteppingAction);
  }
}
