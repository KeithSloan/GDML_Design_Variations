"""Tracks studies' geometry (tracks_Al, tracks_Fe, tracks_Cu,
tracks_Pb): one slab centred on the origin, tilted about y.

    build(gd, p)   gd = freecad.gdml.GDMLDesign, p = the variant's parameters
"""


def build(gd, p):
    t = float(p["thickness_mm"])
    tilt = float(p["tilt_deg"])
    if not -80.0 <= tilt <= 80.0:
        raise ValueError(f"tilt {tilt} deg: use -80 to 80")
    if t <= 0:
        # before workbench 2.2.19 Geant4 rejects an empty world (volume 'dummy')
        raise ValueError("thickness_mm must be > 0; for no slab use G4_Galactic")
    w = float(p["width_mm"])
    slab = gd.makeBox(w, w, t, material=p["material"], name="Slab",
                      rotation=((0, 1, 0), tilt), colour="grey")
    gd.setSensitive(slab, "Slab")
