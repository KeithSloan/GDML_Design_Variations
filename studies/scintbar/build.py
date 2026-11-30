"""Scintillator-bar study geometry: a plastic bar read out by one SiPM.

    World (vacuum)
      Wrapper     the wrapping: a thin layer of PTFE, ESR film (as Mylar) or
                  black plastic around everything below
        Enclosure optical air (air with a refractive index): the air gap
                  between the bar and its wrapping, air_gap_mm thick
          Bar, Coupling, SiPM

    Bar       EJ-200 (custom material EJ200), length along z, centred on the
              origin; sensitive detector "Bar" (energy and photons made)
    Coupling  optical grease or an air gap between the bar's +z end face and
              the SiPM, the SiPM's size (coupling = "none": no layer)
    SiPM      silicon; sensitive detector "SiPM".  Its front face is the
              photocathode: a border surface from the layer in front of it
              into the SiPM, dielectric_metal, no reflection, EFFICIENCY =
              the SiPM's photon detection efficiency (PDE).  A photon
              detected there is counted for "SiPM" by gdmlvar.

Light leaves the bar only where total internal reflection fails; it
crosses the air gap and meets the wrapper, whose inner face is a border
surface from the enclosure into the wrapper:
    none     black wrapper: no surface, and the wrapper has no refractive
             index, so every photon reaching it is lost (a bar in black
             paper; light is kept by total internal reflection only)
    teflon   PTFE: dielectric_metal, unified model, ground finish with no
             specular constants = Lambertian (diffuse) reflection,
             reflectivity teflon_reflectivity
    esr      3M ESR: dielectric_metal, polished = specular reflection,
             reflectivity 0.98 above 400 nm, falling below
    mirror   check only: a perfect mirror in contact with the bar (border
             surface bar -> enclosure, R = 1) - every photon made must be
             detected
The reflector is not attached to the bar, so total internal reflection in
the bar is exact (a unified-model "backpainted" surface on the bar would
apply the reflector's diffuse or specular choice to total internal
reflection too).  The bar's own surface is polished (no surface: Fresnel
reflection and total internal reflection) or ground: a unified-model
dielectric_dielectric surface with facet slopes spread by sigma_alpha and
reflection about the facet (specular lobe), both ways between bar and air.

Optical data (tables over photon energy, linear between points; sources in
study.toml):
    EJ200       RINDEX 1.58, ABSLENGTH, emission spectrum (peak 425 nm),
                yield (photons/MeV x yield_scale), 0.9 ns rise, 2.1 ns decay
    Grease      RINDEX 1.46
    OpticalAir  RINDEX 1.00
    SiPM PDE    S13360-6050CS typical curve, 40 % at 450 nm (or 1: ideal)

    build(gd, p)   gd = freecad.gdml.GDMLDesign, p = the variant's parameters
"""

EV = "*eV"

# EJ-200 emission spectrum, relative intensity (approximate reading of
# Eljen's published curve; peak 425 nm, about 400-500 nm)
EMISSION = [(2.00, 0.0), (2.25, 0.02), (2.48, 0.12), (2.64, 0.35),
            (2.76, 0.60), (2.82, 0.80), (2.92, 1.00), (3.02, 0.75),
            (3.10, 0.35), (3.26, 0.0)]

# Hamamatsu S13360-6050CS photon detection efficiency, Vover = 3 V
# (approximate reading of the datasheet's typical curve; 40 % at 450 nm)
PDE = [(2.00, 0.20), (2.25, 0.29), (2.48, 0.36), (2.76, 0.40), (3.10, 0.36),
       (3.26, 0.32), (3.44, 0.27), (3.60, 0.23)]

# Wrapping reflectance.  ESR is a multilayer film that stops reflecting
# below about 395 nm; PTFE stays high in the near UV.
ESR_R = [(2.00, 0.98), (3.10, 0.98), (3.18, 0.50), (3.26, 0.15), (3.60, 0.15)]


def _table(points, scale=1.0):
    return [(f"{e:g}{EV}", round(v * scale, 6)) for e, v in points]


def _flat(value, p):
    lo, hi = p["photon_energy_eV"]
    return [(f"{lo:g}{EV}", value), (f"{hi:g}{EV}", value)]


def _materials(gd, p):
    """Optical properties of the three custom materials (study.toml adds
    the materials themselves)."""
    gd.addMatrix("EJ200_RINDEX", _flat(float(p["rindex"]), p))
    gd.setMaterialProperty("EJ200", "RINDEX", "EJ200_RINDEX")
    if float(p["abs_length_cm"]) > 0:
        gd.addMatrix("EJ200_ABSLENGTH", _flat(f"{float(p['abs_length_cm']):g}*cm", p))
        gd.setMaterialProperty("EJ200", "ABSLENGTH", "EJ200_ABSLENGTH")
    gd.addMatrix("EJ200_EMISSION", _table(EMISSION))
    gd.setMaterialProperty("EJ200", "SCINTILLATIONCOMPONENT1", "EJ200_EMISSION")
    yld = float(p["yield_per_MeV"]) * float(p["yield_scale"])
    gd.addMatrix("EJ200_YIELD", f"{yld:g}/MeV")
    gd.setMaterialProperty("EJ200", "SCINTILLATIONYIELD", "EJ200_YIELD")
    gd.addMatrix("EJ200_RESOLUTION", 1.0)
    gd.setMaterialProperty("EJ200", "RESOLUTIONSCALE", "EJ200_RESOLUTION")
    gd.addMatrix("EJ200_DECAY", f"{float(p['decay_ns']):g}*ns")
    gd.setMaterialProperty("EJ200", "SCINTILLATIONTIMECONSTANT1", "EJ200_DECAY")
    gd.addMatrix("EJ200_RISE", f"{float(p['rise_ns']):g}*ns")
    gd.setMaterialProperty("EJ200", "SCINTILLATIONRISETIME1", "EJ200_RISE")
    gd.addMatrix("EJ200_COMPONENT1", 1.0)
    gd.setMaterialProperty("EJ200", "SCINTILLATIONYIELD1", "EJ200_COMPONENT1")

    gd.addMatrix("Grease_RINDEX", _flat(float(p["grease_rindex"]), p))
    gd.setMaterialProperty("Grease", "RINDEX", "Grease_RINDEX")
    gd.addMatrix("Air_RINDEX", _flat(1.0, p))
    gd.setMaterialProperty("OpticalAir", "RINDEX", "Air_RINDEX")


WRAPPER_MATERIAL = {"none": "G4_POLYETHYLENE", "teflon": "G4_TEFLON",
                    "esr": "G4_MYLAR", "mirror": "G4_MYLAR"}


def _reflector(gd, p):
    """The optical surface of the wrapper's inner face, or None."""
    wrap = p["wrap"]
    if wrap not in WRAPPER_MATERIAL:
        raise ValueError(f"wrap '{wrap}' not one of {sorted(WRAPPER_MATERIAL)}")
    if wrap in ("none", "mirror"):
        return None
    if wrap == "teflon":
        gd.addMatrix("Wrap_R", _flat(float(p["teflon_reflectivity"]), p))
        return gd.makeOpticalSurface("Reflector", model="unified", finish="ground",
                                     type="dielectric_metal", value=0.0,
                                     properties={"REFLECTIVITY": "Wrap_R"})
    gd.addMatrix("Wrap_R", _table(ESR_R))
    return gd.makeOpticalSurface("Reflector", model="glisur", finish="polished",
                                 type="dielectric_metal", value=1.0,
                                 properties={"REFLECTIVITY": "Wrap_R"})


def _bar_surface(gd, p):
    """The bar's own surface, or None for polished."""
    finish = p["finish"]
    if finish not in ("polished", "ground"):
        raise ValueError(f"finish '{finish}' not one of polished, ground")
    if p["wrap"] == "mirror":
        gd.addMatrix("Mirror_R", _flat(1.0, p))
        return gd.makeOpticalSurface("Mirror", model="glisur", finish="polished",
                                     type="dielectric_metal", value=1.0,
                                     properties={"REFLECTIVITY": "Mirror_R"})
    if finish == "polished":
        return None
    gd.addMatrix("Ground_LOBE", _flat(1.0, p))   # reflect about the facet
    return gd.makeOpticalSurface("GroundBar", model="unified", finish="ground",
                                 type="dielectric_dielectric",
                                 value=float(p["sigma_alpha_rad"]),
                                 properties={"SPECULARLOBECONSTANT": "Ground_LOBE"})


def _photocathode(gd, p):
    gd.addMatrix("SiPM_R", _flat(0.0, p))
    if p["pde"] == "ideal":
        gd.addMatrix("SiPM_PDE", _flat(1.0, p))
    elif p["pde"] == "S13360":
        gd.addMatrix("SiPM_PDE", _table(PDE))
    else:
        raise ValueError(f"pde '{p['pde']}' not one of S13360, ideal")
    return gd.makeOpticalSurface("Photocathode", model="glisur", finish="polished",
                                 type="dielectric_metal", value=1.0,
                                 properties={"REFLECTIVITY": "SiPM_R",
                                             "EFFICIENCY": "SiPM_PDE"})


def build(gd, p):
    length, width, thick = (float(p[k]) for k in ("length_mm", "width_mm",
                                                   "thickness_mm"))
    sx, sy = float(p["sipm_x_mm"]), float(p["sipm_y_mm"])
    ts = float(p["sipm_thickness_mm"])
    coupling = p["coupling"]
    if coupling not in ("grease", "air", "none"):
        raise ValueError(f"coupling '{coupling}' not one of grease, air, none")
    tc = 0.0 if coupling == "none" else float(p["coupling_mm"])
    if sx > width or sy > thick:
        raise ValueError("the SiPM is larger than the bar's end face")
    gap, tw = float(p["air_gap_mm"]), float(p["wrap_thickness_mm"])

    _materials(gd, p)

    # Wrapper and enclosure are placed so that the bar is centred on the
    # origin.
    zc = (tc + ts) / 2
    ex, ey, ez = width + 2 * gap, thick + 2 * gap, length + tc + ts + 2 * gap
    wrapper = gd.makeBox(ex + 2 * tw, ey + 2 * tw, ez + 2 * tw,
                         material=WRAPPER_MATERIAL[p["wrap"]], name="Wrapper",
                         position=(0, 0, zc), colour="white")
    enclosure = gd.makeBox(ex, ey, ez, material="OpticalAir", name="Enclosure",
                           parent=gd.getVolume(wrapper), colour="grey")
    env = gd.getVolume(enclosure)
    bar = gd.makeBox(width, thick, length, material="EJ200", name="Bar", parent=env,
                     position=(0, 0, -zc), colour="cyan")
    gd.setSensitive(bar, "Bar")
    front = bar
    if coupling != "none":
        front = gd.makeBox(sx, sy, tc, material="Grease" if coupling == "grease"
                           else "OpticalAir", name="Coupling", parent=env,
                           position=(0, 0, length / 2 + tc / 2 - zc), colour="yellow")
    sipm = gd.makeBox(sx, sy, ts, material="G4_Si", name="SiPM", parent=env,
                      position=(0, 0, length / 2 + tc + ts / 2 - zc), colour="red")
    gd.setSensitive(sipm, "SiPM")

    gd.setBorderSurface("PhotocathodeBorder", _photocathode(gd, p), front, sipm)
    surface = _bar_surface(gd, p)
    if surface is not None:
        gd.setBorderSurface("BarOut", surface, bar, enclosure)
        if p["wrap"] != "mirror":
            gd.setBorderSurface("BarIn", surface, enclosure, bar)
    reflector = _reflector(gd, p)
    if reflector is not None:
        gd.setBorderSurface("ReflectorBorder", reflector, enclosure, wrapper)
