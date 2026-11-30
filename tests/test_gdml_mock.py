#!/usr/bin/env python3
"""Self-test of tests/gdml_mock.py, the stand-in for GDMLDesign that
tests/test_builds.py uses.

  * The stand-in has every public function of GDMLDesign with the same
    arguments and defaults (REFERENCE, taken from GDML workbench 2.2.17:
    freecad/gdml/GDMLDesign.py __all__ and the make* functions at the end of
    GDMLObjects.py).  Update REFERENCE and the stand-in together when the
    workbench API changes.
  * Bounding boxes of solids, units, rotations and booleans are right, and
    the boxes match the shapes the real GDMLDesign builds in FreeCAD
    (FREECAD_EXTENTS, recorded with tests/compare_mock_freecad.py).
  * The checks find overlaps and volumes outside their mother, and pass
    rotated boxes, rings, phi segments and assemblies that do not overlap.

    python3 tests/test_gdml_mock.py
"""
import inspect
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gdml_mock  # noqa: E402
from gdml_mock import MockGD  # noqa: E402

SOLID_TAIL = ", *, name=None, parent=None, position=None, rotation=None, doc=None"
REFERENCE = {
    "newDocument": ("name='GDML_Design', worldSize=None, lunit='mm',"
        " worldMaterial='G4_AIR'"),
    "getWorld": "doc=None",
    "setWorldSize": "x, y, z, lunit='mm', doc=None",
    "fitWorld": "margin=1.2, growOnly=False, doc=None",
    "makeArb8": ("v1x, v1y, v2x, v2y, v3x, v3y, v4x, v4y, v5x, v5y, v6x, v6y,"
        " v7x, v7y, v8x, v8y, dz, lunit='mm', material=None,"
        " colour=None") + SOLID_TAIL,
    "makeBox": "x, y, z, lunit='mm', material=None, colour=None" + SOLID_TAIL,
    "makeCone": ("rmin1, rmax1, rmin2, rmax2, z, startphi=0.0, deltaphi=360.0,"
        " aunit='deg', lunit='mm', material=None, colour=None") + SOLID_TAIL,
    "makeCutTube": ("rmin, rmax, z, lowNormal=(0, 0, -1), highNormal=(0, 0, 1),"
        " startphi=0.0, deltaphi=360.0, aunit='deg', lunit='mm',"
        " material=None, colour=None") + SOLID_TAIL,
    "makeElCone": "dx, dy, zmax, zcut, lunit='mm', material=None, colour=None" + SOLID_TAIL,
    "makeEllipsoid": ("ax, by, cz, zcut1=None, zcut2=None, lunit='mm', material=None,"
        " colour=None") + SOLID_TAIL,
    "makeElTube": "dx, dy, dz, lunit='mm', material=None, colour=None" + SOLID_TAIL,
    "makeGenericPolycone": ("rzpoints, startphi=0.0, deltaphi=360.0, aunit='deg',"
        " lunit='mm', material=None, colour=None") + SOLID_TAIL,
    "makeGenericPolyhedra": ("numsides, rzpoints, startphi=0.0, deltaphi=360.0, aunit='deg',"
        " lunit='mm', material=None, colour=None") + SOLID_TAIL,
    "makeHype": ("rmin, rmax, z, inst=0.0, outst=0.0, aunit='deg', lunit='mm',"
        " material=None, colour=None") + SOLID_TAIL,
    "makeOrb": "r, lunit='mm', material=None, colour=None" + SOLID_TAIL,
    "makePara": ("x, y, z, alpha=0.0, theta=0.0, phi=0.0, aunit='deg',"
        " lunit='mm', material=None, colour=None") + SOLID_TAIL,
    "makeParaboloid": "rlo, rhi, dz, lunit='mm', material=None, colour=None" + SOLID_TAIL,
    "makePolycone": ("zplanes, startphi=0.0, deltaphi=360.0, aunit='deg', lunit='mm',"
        " material=None, colour=None") + SOLID_TAIL,
    "makePolyhedra": ("numsides, zplanes, startphi=0.0, deltaphi=360.0, aunit='deg',"
        " lunit='mm', material=None, colour=None") + SOLID_TAIL,
    "makeSphere": ("rmin, rmax, startphi=0.0, deltaphi=360.0, starttheta=0.0,"
        " deltatheta=180.0, aunit='deg', lunit='mm', material=None,"
        " colour=None") + SOLID_TAIL,
    "makeTessellated": "vertices, facets, lunit='mm', material=None, colour=None" + SOLID_TAIL,
    "makeTetra": "v1, v2, v3, v4, lunit='mm', material=None, colour=None" + SOLID_TAIL,
    "makeTorus": ("rmin, rmax, rtor, startphi=0.0, deltaphi=360.0, aunit='deg',"
        " lunit='mm', material=None, colour=None") + SOLID_TAIL,
    "makeTrap": ("z, theta, phi, x1, x2, x3, x4, y1, y2, alpha, aunit='deg',"
        " lunit='mm', material=None, colour=None") + SOLID_TAIL,
    "makeTrd": "x1, x2, y1, y2, z, lunit='mm', material=None, colour=None" + SOLID_TAIL,
    "makeTube": ("rmin, rmax, z, startphi=0.0, deltaphi=360.0, aunit='deg',"
        " lunit='mm', material=None, colour=None") + SOLID_TAIL,
    "makeTwistedBox": ("PhiTwist, x, y, z, aunit='deg', lunit='mm', material=None,"
        " colour=None") + SOLID_TAIL,
    "makeTwistedTrap": ("PhiTwist, z, theta, phi, x1, x2, x3, x4, y1, y2, alpha,"
        " aunit='deg', lunit='mm', material=None, colour=None") + SOLID_TAIL,
    "makeTwistedTrd": ("PhiTwist, x1, x2, y1, y2, z, aunit='deg', lunit='mm',"
        " material=None, colour=None") + SOLID_TAIL,
    "makeTwistedTubs": ("twistedangle, endinnerrad, endouterrad, zlen, phi=90.0,"
        " aunit='deg', lunit='mm', material=None, colour=None") + SOLID_TAIL,
    "makeXtru": "vertices, sections, lunit='mm', material=None, colour=None" + SOLID_TAIL,
    "makeSubtraction": ("base, tool, name=None, position=None, rotation=None,"
        " lunit='mm'"),
    "makeUnion": ("base, tool, name=None, position=None, rotation=None,"
        " lunit='mm'"),
    "makeIntersection": ("base, tool, name=None, position=None, rotation=None,"
        " lunit='mm'"),
    "makeAssembly": ("name, parent=None, position=None, rotation=None, lunit='mm',"
        " doc=None"),
    "placeCopy": ("volume, parent=None, position=None, rotation=None, lunit='mm',"
        " name=None, copynumber=None"),
    "removeVolume": "volume, force=False",
    "setSensitive": "volume, detName",
    "getVolume": "obj",
    "getSolid": "volume",
    "listMaterials": "pattern=None, doc=None",
    "addMaterial": "name, density, formula=None, mixture=None, doc=None",
    "assignMaterial": "obj, material",
    "addMatrix": "name, values, coldim=None, doc=None",
    "setMaterialProperty": "material, propName, matrix, custom=False, doc=None",
    "makeOpticalSurface": ("name, model='glisur', finish='polished',"
        " type='dielectric_dielectric', value=1.0, properties=None, doc=None"),
    "setSkinSurface": "volume, surface",
    "setBorderSurface": "name, surface, pv1, pv2, checkCommonFaces=False",
    "describe": "obj",
    "designTree": "doc=None",
    "exportGDML": "filepath, doc=None, fit=True",
    "apiSummary": "",
}


# Extents of compare_mock_freecad.CASES as built by the real GDMLDesign
# (FreeCAD 1.1.4, GDML workbench 2.2.17; vertices and a 0.005 mm
# tessellation), recorded on 30 Nov 2026: xlo, ylo, zlo, xhi, yhi, zhi.
FREECAD_EXTENTS = [
    [-5.000000, -10.000000, -15.000000, 5.000000, 10.000000, 15.000000],
    [-8.660254, 0.000000, -10.000000, 8.660254, 10.000000, 10.000000],
    [-9.999719, -9.999930, -0.000000, 10.000000, 9.999930, 10.000000],
    [-0.000000, 0.000000, -0.000000, 9.848078, 10.000000, 8.660254],
    [-7.681056, -4.819851, -10.000000, 10.945546, 6.319851, 10.000000],
    [-7.071068, 3.535534, -10.000000, 7.071068, 9.999720, 10.000000],
    [-5.000000, -5.000000, -10.000000, 5.000000, 5.000000, 10.000000],
    [-6.999616, -6.999616, -7.000000, 7.000000, 6.999616, 7.000000],
    [-5.000000, -7.999628, -6.000000, 4.999861, 7.999791, 10.000000],
    [-4.999938, -7.999976, -12.000000, 4.999930, 8.000000, 12.000000],
    [-15.000000, -7.499576, -10.000000, 15.000000, 7.499751, 10.000000],
    [-7.999775, -7.999944, -10.000000, 8.000000, 7.999944, 10.000000],
    [-8.788805, -8.788990, -10.000000, 8.789052, 8.788990, 10.000000],
    [-11.491382, -12.729777, -15.000000, 11.491382, 12.729777, 15.000000],
    [-10.000000, -20.000000, -25.000000, 10.000000, 20.000000, 25.000000],
    [-12.999916, -12.999916, -2.999979, 12.999916, 12.999916, 2.999979],
    [-10.000000, -10.000000, -15.000000, 10.000000, 10.000000, 15.000000],
    [-7.417820, -10.953353, -15.000000, 7.417820, 10.953353, 15.000000],
    [-9.867309, -13.402843, -15.000000, 9.867309, 13.402843, 15.000000],
    [-6.650243, -4.990107, -10.000000, 8.024343, 7.271666, 10.000000],
    [2.500000, -8.660254, -10.000000, 10.000000, 8.660254, 10.000000],
    [-9.999719, -9.999930, -10.000000, 10.000000, 9.999930, 10.000000],
    [-11.153551, -11.153551, -10.000000, 11.153551, 11.153551, 10.000000],
    [-7.999775, -7.999944, -10.000000, 8.000000, 7.999944, 10.000000],
    [-6.472136, -7.608452, -10.000000, 8.000000, 7.608452, 10.000000],
    [-5.000000, -5.000000, -10.000000, 5.000000, 5.000000, 10.000000],
    [0.000000, 0.000000, 0.000000, 10.000000, 10.000000, 10.000000],
    [0.000000, 0.000000, 0.000000, 10.000000, 10.000000, 10.000000]
]
# Stand-in boxes that only enclose the real shape (deliberately loose); every
# other box matches to 1e-3 mm.  (The para matches from 2.2.17 on: before,
# FreeCAD drew its alpha shear with z instead of y.)
LOOSE = {"makeTwistedTrap", "makeTwistedTubs"}
# Rotation matrices FreeCAD gave the volumes of compare_mock_freecad.PLACEMENTS
# (the same in 2.2.16 and 2.2.17)
FREECAD_ROTATIONS = [
    [1.000000000000, 0.000000000000, 0.000000000000, 0.000000000000, 0.000000000000, -1.000000000000, 0.000000000000, 1.000000000000, 0.000000000000],
    [0.000000000000, 0.000000000000, 1.000000000000, 0.000000000000, 1.000000000000, 0.000000000000, -1.000000000000, 0.000000000000, 0.000000000000],
    [0.353553390593, -0.573223304703, 0.739198919740, 0.612372435696, 0.739198919740, 0.280330085890, -0.707106781187, 0.353553390593, 0.612372435696],
    [0.909576022144, 0.090423977856, 0.405579787673, 0.090423977856, 0.909576022144, -0.405579787673, -0.405579787673, 0.405579787673, 0.819152044289]
]


def signature_text(fn):
    parts, star = [], False
    for p in inspect.signature(fn).parameters.values():
        if p.kind is p.KEYWORD_ONLY and not star:
            parts.append("*")
            star = True
        parts.append(p.name if p.default is p.empty else f"{p.name}={p.default!r}")
    return ", ".join(parts)


def close(a, b, tol=1e-6):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def box_of(gd, solid):
    """The solid's box in its mother's frame, as check() sees it."""
    items, _ = gd._items()
    for it in items:
        if it.solid is solid:
            return it.box
    raise KeyError(solid.Label)


def fresh(size=(1000.0, 1000.0, 1000.0)):
    return MockGD(size, "G4_Galactic")


def raises(fn, *args, **kw):
    try:
        fn(*args, **kw)
    except (ValueError, RuntimeError):
        return True
    return False


# ---------------------------------------------------------------------------
def test_api():
    gd = fresh()
    assert set(gdml_mock.API) == set(REFERENCE), \
        sorted(set(gdml_mock.API) ^ set(REFERENCE))
    for name, ref in REFERENCE.items():
        got = signature_text(getattr(gd, name))
        assert got == ref, f"{name}({got})\n  GDMLDesign: {name}({ref})"


def test_bounds():
    gd = fresh()
    b = gd.makeBox(10, 20, 30, material="G4_Pb", name="B")
    assert close(b.lo, (-5, -10, -15)) and close(b.hi, (5, 10, 15))
    t = gd.makeTube(0, 10, 20, deltaphi=90, material="G4_Pb", name="T")
    assert close(t.lo, (0, 0, -10)) and close(t.hi, (10, 10, 10)), (t.lo, t.hi)
    s = gd.makeTube(5, 10, 20, startphi=45, deltaphi=90, material="G4_Pb", name="S")
    c = math.cos(math.radians(45))
    assert close(s.lo, (-10 * c, 5 * c, -10)) and close(s.hi, (10 * c, 10, 10)), (s.lo, s.hi)
    d = gd.makeTrd(10, 20, 30, 40, 50, material="G4_Pb", name="D")
    assert close(d.lo, (-10, -20, -25)) and close(d.hi, (10, 20, 25))
    tr = gd.makeTrap(20, 45, 0, 10, 10, 10, 10, 10, 10, 0, material="G4_Pb", name="Tr")
    assert close(tr.lo, (-15, -5, -10)) and close(tr.hi, (15, 5, 10)), (tr.lo, tr.hi)
    ph = gd.makePolyhedra(4, [(0, 10, -5), (0, 10, 5)], material="G4_Pb", name="Ph")
    r = 10 / math.cos(math.pi / 4)
    assert close(ph.lo, (-r, -r, -5)) and close(ph.hi, (r, r, 5)), (ph.lo, ph.hi)
    ct = gd.makeCutTube(0, 10, 20, highNormal=(0, 1, 1), material="G4_Pb", name="Ct")
    assert close((ct.lo[2], ct.hi[2]), (-10, 20)), (ct.lo, ct.hi)
    hs = gd.makeSphere(0, 10, deltatheta=90, material="G4_Pb", name="Hs")
    assert close(hs.lo, (-10, -10, 0)) and close(hs.hi, (10, 10, 10)), (hs.lo, hs.hi)
    x = gd.makeXtru([(-1, -1), (-1, 1), (1, 1), (1, -1)], [(-5, 0, 0, 1), (5, 2, 0, 3)],
                    material="G4_Pb", name="X")
    assert close(x.lo, (-1, -3, -5)) and close(x.hi, (5, 3, 5)), (x.lo, x.hi)
    to = gd.makeTorus(0, 2, 10, material="G4_Pb", name="To")
    assert close(to.lo, (-12, -12, -2)) and close(to.hi, (12, 12, 2))
    cm = gd.makeBox(1, 2, 3, lunit="cm", material="G4_Pb", name="Cm",
                    position=(10, 0, 0))
    assert close(box_of(gd, cm)[0], (95, -10, -15)) and close(box_of(gd, cm)[1], (105, 10, 15))
    rot = gd.makeBox(10, 20, 30, material="G4_Pb", name="Rot", position=(100, 0, 0),
                     rotation=(0, 0, 90))
    assert close(box_of(gd, rot)[0], (90, -5, -15)), box_of(gd, rot)
    ax = gd.makeBox(10, 20, 30, material="G4_Pb", name="Ax", position=(0, 200, 0),
                    rotation=((1, 0, 0), 90))
    assert close(box_of(gd, ax)[0], (-5, 185, -10)), box_of(gd, ax)
    # fixed axes X then Y then Z: 90 about X, then 90 about Z
    R = gdml_mock.rotation_matrix((90, 0, 90))
    assert close(gdml_mock._matvec(R, (0, 1, 0)), (0, 0, 1)), R
    assert close(gdml_mock._matvec(R, (1, 0, 0)), (0, 1, 0)), R


def test_against_freecad():
    """The stand-in's boxes against the real shapes recorded above."""
    import compare_mock_freecad as cmp
    assert len(cmp.CASES) == len(FREECAD_EXTENTS)
    gd = fresh()
    for i, (fn, args, kw) in enumerate(cmp.CASES):
        s = getattr(gd, fn)(*args, material="G4_Pb", name=f"S{i}", **kw)
        mine, real = list(s.lo) + list(s.hi), FREECAD_EXTENTS[i]
        encloses = all(mine[k] <= real[k] + 1e-6 for k in range(3)) and \
            all(real[k] <= mine[k] + 1e-6 for k in range(3, 6))
        assert encloses, f"{fn}: {mine} does not enclose {real}"
        if fn not in LOOSE:
            assert close(mine, real, 1e-3), f"{fn}: {mine} vs FreeCAD {real}"
    for (pos, rot), real in zip(cmp.PLACEMENTS, FREECAD_ROTATIONS):
        R = gdml_mock.rotation_matrix(rot)
        assert close([R[a][b] for a in range(3) for b in range(3)], real, 1e-9), rot


def test_overlaps():
    gd = fresh()
    gd.makeBox(10, 10, 10, material="G4_Pb", name="A")
    gd.makeBox(10, 10, 10, material="G4_Pb", name="B", position=(0, 0, 10))
    assert gd.check() == [], gd.check()                       # touching
    gd.makeBox(10, 10, 10, material="G4_Pb", name="C", position=(0, 0, 19))
    assert any("B overlaps C" in p for p in gd.check()), gd.check()

    gd = fresh()
    gd.makeBox(10, 10, 10, material="G4_Pb", name="Big")
    gd.makeBox(12, 2, 2, material="G4_Pb", name="Small", parent="Big")
    assert any("Small outside its mother Big" in p for p in gd.check()), gd.check()

    gd = fresh((100.0, 100.0, 100.0))
    gd.makeBox(200, 10, 10, material="G4_Pb", name="Long")
    assert any("Long outside its mother World" in p for p in gd.check())


def test_rotated_boxes():
    """Thin plates at 45 degrees: their bounding boxes overlap, the plates
    do not (separating axes)."""
    n = (-math.sin(math.radians(45)), math.cos(math.radians(45)), 0.0)
    for gap, ok in ((2.5, True), (1.5, False)):
        gd = fresh()
        gd.makeBox(10, 2, 10, material="G4_Pb", name="P1", rotation=(0, 0, 45))
        gd.makeBox(10, 2, 10, material="G4_Pb", name="P2", rotation=(0, 0, 45),
                   position=tuple(gap * v for v in n))
        assert (gd.check() == []) == ok, (gap, gd.check())


def test_rings_and_segments():
    gd = fresh()
    gd.makeTube(10, 20, 50, material="G4_Pb", name="Ring")
    gd.makeTube(0, 9.5, 50, material="G4_Pb", name="Core")
    assert gd.check() == [], gd.check()
    gd.makeTube(0, 1, 10, material="G4_Pb", name="Rod", position=(0, 0, 100))
    assert gd.check() == [], gd.check()
    gd = fresh()
    gd.makeTube(10, 20, 50, material="G4_Pb", name="Ring")
    gd.makeTube(0, 10.5, 50, material="G4_Pb", name="Core")
    assert any("overlaps" in p for p in gd.check())

    gd = fresh()
    mother = gd.makeTube(0, 30, 20, material="G4_AIR", name="Mother")
    seg = gd.makeTube(10, 30, 10, startphi=0, deltaphi=45, material="G4_BGO",
                      name="Seg0", parent=mother)
    for k in range(1, 8):
        gd.placeCopy(seg, parent=mother, rotation=(0, 0, 45 * k), name=f"Seg{k}",
                     copynumber=k)
    assert gd.check() == [], gd.check()
    gd.makeTube(10, 30, 10, startphi=40, deltaphi=10, material="G4_BGO", name="Extra",
                parent=mother, position=(0, 0, 0))
    assert any("overlaps" in p for p in gd.check()), gd.check()

    gd = fresh()
    mother = gd.makeTube(0, 30, 20, material="G4_AIR", name="Mother")
    gd.makeTube(10, 31, 10, material="G4_BGO", name="TooWide", parent=mother)
    assert any("TooWide outside its mother Mother" in p for p in gd.check())


def test_assemblies_and_copies():
    gd = fresh()
    asm = gd.makeAssembly("Module")
    x = gd.makeBox(10, 10, 10, material="G4_PbWO4", name="Xtal", parent=asm)
    gd.setSensitive(x, "Xtal")
    gd.placeCopy(x, parent=asm, position=(11, 0, 0), copynumber=1)
    gd.placeCopy(asm, position=(0, 0, 20), name="Module2")
    assert gd.check() == [], gd.check()
    assert sorted(c for _, c in gd.sensitive_placements()) == [0, 0, 1, 1]
    gd.placeCopy(asm, position=(5, 0, 25), name="Module3")
    assert any("overlaps" in p and "Module3/" in p for p in gd.check()), gd.check()
    gd.makeAssembly("Empty")
    assert any("assembly Empty has no daughters" in p for p in gd.check())

    gd = fresh()
    a = gd.makeBox(10, 10, 10, material="G4_Pb", name="Layer")
    gd.placeCopy(a, position=(0, 0, 10), copynumber=1)
    gd.setSensitive(a, "Layer")                 # after the copy: still shared
    assert sorted(gd.sensitive_placements()) == [("Layer", 0), ("Layer", 1)]
    assert raises(gd.placeCopy, a, parent=a)
    c = gd.placeCopy(a, position=(0, 0, 20))
    assert c.name == "Layer_copy2"
    assert raises(gd.makeBox, 1, 1, 1, material="G4_Pb", parent=c)
    assert gd.getVolume(c) is gd.world          # as GDMLDesign: the copy's mother
    assert raises(gd.removeVolume, a)
    gd.removeVolume(a, force=True)
    assert gd.volumes == [] and gd.copies == []


def test_booleans():
    gd = fresh()
    block = gd.makeBox(100, 100, 50, material="G4_Pb", name="Collimator",
                       position=(0, 0, 300))
    hole = gd.makeTube(0, 5, 60, material="G4_Pb", position=(0, 0, 300))
    res = gd.makeSubtraction(block, hole)
    assert res.kind == "subtraction" and [v.name for v in gd.volumes] == ["Collimator"]
    assert close(hole.local.t, (0, 0, 0)), hole.local.t  # kept where it was
    assert gd.check() == []
    a = gd.makeBox(10, 10, 10, material="G4_Pb", name="U")
    b = gd.makeBox(10, 10, 10, material="G4_Pb", name="V")
    u = gd.makeUnion(a, b, position=(10, 0, 0))
    assert close(u.lo, (-5, -5, -5)) and close(u.hi, (15, 5, 5)), (u.lo, u.hi)
    a = gd.makeBox(10, 10, 10, material="G4_Pb", name="I")
    b = gd.makeBox(10, 10, 10, material="G4_Pb", name="J")
    assert raises(gd.makeIntersection, a, b, position=(20, 0, 0))
    i = gd.makeIntersection(a, b, position=(5, 0, 0))
    assert close(i.lo, (0, -5, -5)) and close(i.hi, (5, 5, 5)), (i.lo, i.hi)
    assert raises(gd.makeUnion, gd.getVolume(i), b)


def test_optical():
    gd = fresh()
    gd.addMaterial("LYSO", "7.1 g/cm3", formula="Lu9Y1Si5O25")
    gd.addMatrix("LYSO_RINDEX", [("2.0*eV", 1.82), ("3.5*eV", 1.84)])
    gd.addMatrix("LYSO_YIELD", "27000/MeV")
    gd.setMaterialProperty("LYSO", "RINDEX", "LYSO_RINDEX")
    gd.setMaterialProperty("LYSO", "SCINTILLATIONYIELD", "LYSO_YIELD")
    assert gd.material_properties["LYSO"] == {"RINDEX": "LYSO_RINDEX",
                                              "SCINTILLATIONYIELD": "LYSO_YIELD"}
    assert raises(gd.setMaterialProperty, "LYSO", "RINDEX", "LYSO_YIELD")
    assert raises(gd.setMaterialProperty, "LYSO", "SCINTILLATIONYIELD", "LYSO_RINDEX")
    assert raises(gd.setMaterialProperty, "LYSO", "RINDX", "LYSO_RINDEX")
    assert raises(gd.setMaterialProperty, "NoSuch", "RINDEX", "LYSO_RINDEX")
    assert raises(gd.addMatrix, "Bad", [("3.0*eV", 1), ("2.0*eV", 1)])
    assert raises(gd.addMatrix, "Bad2", "2 eV")
    assert raises(gd.addMatrix, "LYSO_YIELD", 1.0)
    gd.addMatrix("R95", [("2.0*eV", 0.95), ("3.5*eV", 0.95)])
    teflon = gd.makeOpticalSurface("Teflon", model="unified", finish="groundbackpainted",
                                   value=0.1, properties={"REFLECTIVITY": "R95"})
    assert raises(gd.makeOpticalSurface, "S2", finish="polish")
    assert raises(gd.makeOpticalSurface, "S3", properties={"REFLECTIVITY": "LYSO_YIELD"})
    xtal = gd.makeBox(20, 20, 50, material="LYSO", name="Crystal")
    gd.setSkinSurface(xtal, teflon)
    assert gd.skin_surfaces == {"Crystal": "Teflon"}
    assert raises(gd.setSkinSurface, xtal, "NoSuch")
    grease = gd.makeBox(20, 20, 0.1, material="G4_WATER", name="Grease",
                        position=(0, 0, 25.05))
    window = gd.makeBox(20, 20, 2, material="G4_GLASS_PLATE", name="Window",
                        position=(0, 0, 26.1))
    gd.setBorderSurface("GreaseToWindow", teflon, grease, window)
    assert raises(gd.setBorderSurface, "Same", teflon, grease, grease)
    assert raises(gd.setBorderSurface, "W", teflon, gd.world, grease)
    assert gd.check() == [], gd.check()      # optical objects are not geometry


def test_colours():
    gd = fresh()
    for ok in ("grey", "Cyan", "#a0b0c0", (0.5, 0.5, 0.5), (128, 128, 128),
               (0.1, 0.2, 0.3, 0.5)):
        gd.makeBox(1, 1, 1, material="G4_Pb", colour=ok)
    for bad in ("lightgrey", "#12345", (1, 2)):
        assert raises(gd.makeBox, 1, 1, 1, material="G4_Pb", colour=bad), bad


def test_arguments():
    gd = fresh()
    gd.makeBox(1, 1, 1, material="G4_Pb", name="Dup")
    assert raises(gd.makeBox, 1, 1, 1, material="G4_Pb", name="Dup")
    assert raises(gd.makeBox, 1, 1, 1, material="G4_Pb", name="1bad")
    assert raises(gd.makeBox, 1, 1, 1, material="NoSuchMaterial")
    assert raises(gd.makeBox, 1, 1, 1)                        # no material
    assert raises(gd.makeBox, 0, 1, 1, material="G4_Pb")
    assert raises(gd.makeTube, 5, 5, 1, material="G4_Pb")
    assert raises(gd.makeBox, 1, 1, 1, material="G4_Pb", lunit="inch")
    gd.addMaterial("LYSO", "7.1 g/cm3", formula="Lu9Y1Si5O25")
    assert gd.makeBox(1, 1, 1, material="LYSO", position=(0, 0, 5)).volume.name == "Box"
    assert gd.makeBox(1, 1, 1, material="G4_Pb", position=(0, 0, 10)).volume.name == "Box_1"
    assert "LYSO" in gd.listMaterials("lys")
    assert "Dup" in gd.designTree()


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"OK   {t.__name__}")
        except AssertionError as exc:
            failed += 1
            print(f"FAIL {t.__name__}: {exc}")
    print("gdml_mock self-test " + ("passed" if not failed else f"FAILED ({failed})"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
