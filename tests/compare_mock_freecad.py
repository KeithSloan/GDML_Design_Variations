"""Compare tests/gdml_mock.py with the real GDMLDesign, inside FreeCAD.

Builds every kind of solid, a boolean and some rotated placements with both
the real freecad.gdml.GDMLDesign and the stand-in, and prints, for each:
  * the real extent of the solid (FreeCAD shape, in its volume's frame,
    from its vertices and a fine tessellation) and the stand-in's box;
  * whether the stand-in's box encloses the real one (it must), and whether
    it is tight (within 0.01 mm on every side);
  * for placements, whether the rotation and translation agree.
Run it after a change to the workbench API or to the stand-in, from the
FreeCAD Python console, a macro or the FreeCAD MCP server:

    import sys; sys.path.insert(0, "/path/to/GDML_Design_Variations/tests")
    import compare_mock_freecad; compare_mock_freecad.run()

It works in a new document, which it closes at the end.  Returns the list
of failures (empty if every stand-in box encloses the real one and every
placement agrees).
"""
import math

from gdml_mock import MockGD, rotation_matrix

TIGHT = 0.01   # mm
SLACK = 1e-3   # mm allowed for the real box poking out of the stand-in's
# Known difference: FreeCAD draws the alpha shear of a <para> as
# z * tan(alpha) (GDMLPara.createGeometry in the workbench's GDMLObjects.py)
# where Geant4's G4Para uses y * tan(alpha).  The stand-in follows Geant4, so
# makePara with alpha != 0 and y != z is reported until the drawing is fixed.

M = "G4_Pb"
CASES = [
    ("makeBox", (10, 20, 30), {}),
    ("makeCone", (2, 10, 0, 5, 20), {"startphi": 30, "deltaphi": 120}),
    ("makeSphere", (5, 10), {"deltatheta": 90}),
    ("makeSphere", (0, 10), {"startphi": 10, "deltaphi": 80, "starttheta": 30,
                             "deltatheta": 60}),
    ("makeTrap", (20, 20, 30, 8, 10, 12, 14, 6, 9, 10), {}),
    ("makeTube", (5, 10, 20), {"startphi": 45, "deltaphi": 90}),
    ("makeArb8", (-5, -5, -5, 5, 5, 5, 5, -5, -3, -3, -3, 3, 3, 3, 3, -3, 10), {}),
    ("makeOrb", (7,), {}),
    ("makeEllipsoid", (5, 8, 12), {"zcut1": -6, "zcut2": 10}),
    ("makeElTube", (5, 8, 12), {}),
    ("makeElCone", (0.5, 0.25, 20, 10), {}),
    ("makeParaboloid", (2, 8, 10), {}),
    ("makeHype", (2, 8, 20), {"inst": 10, "outst": 20}),
    ("makePara", (10, 20, 30), {"alpha": 10, "theta": 20, "phi": 30}),
    ("makeTrd", (10, 20, 30, 40, 50), {}),
    ("makeTorus", (1, 3, 10), {"startphi": 0, "deltaphi": 270}),
    ("makeCutTube", (0, 10, 20), {"lowNormal": (0, -0.5, -1), "highNormal": (0.5, 0, 1)}),
    ("makeTwistedBox", (30, 10, 20, 30), {}),
    ("makeTwistedTrd", (30, 10, 14, 20, 24, 30), {}),
    ("makeTwistedTrap", (30, 20, 10, 20, 8, 10, 12, 14, 6, 9, 5), {}),
    ("makeTwistedTubs", (30, 5, 10, 20), {"phi": 90}),
    ("makePolycone", ([(0, 5, -10), (2, 10, 0), (0, 6, 10)],), {}),
    ("makePolyhedra", (6, [(0, 5, -10), (2, 10, 10)]), {"startphi": 15}),
    ("makeGenericPolycone", ([(0, -10), (8, -10), (4, 10), (0, 10)],), {}),
    ("makeGenericPolyhedra", (5, [(0, -10), (8, -10), (4, 10), (0, 10)]), {}),
    ("makeXtru", ([(-5, -5), (-5, 5), (5, 5), (5, -5)], [(-10, 0, 0, 1), (10, 2, 1, 0.5)]), {}),
    ("makeTetra", ((0, 0, 0), (10, 0, 0), (0, 10, 0), (0, 0, 10)), {}),
    ("makeTessellated", ([(0, 0, 0), (10, 0, 0), (0, 10, 0), (0, 0, 10)],
                         [(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)]), {}),
]
PLACEMENTS = [
    ((10, 20, 30), (90, 0, 0)),
    ((0, 0, 0), (0, 90, 0)),
    ((-5, 7, 3), (30, 45, 60)),
    ((1, 2, 3), ((1, 1, 0), 35)),
]


def _real_box(shape):
    """Extent of the shape from its vertices and a fine tessellation (FreeCAD's
    BoundBox is padded on curved faces)."""
    pts = [(v.X, v.Y, v.Z) for v in shape.Vertexes]
    tess, _ = shape.tessellate(0.005)
    pts += [(q.x, q.y, q.z) for q in tess]
    return (tuple(min(q[i] for q in pts) for i in range(3)),
            tuple(max(q[i] for q in pts) for i in range(3)))


def _fmt(box):
    return "(" + ", ".join(f"{v:8.3f}" for v in box[0] + box[1]) + ")"


def run():
    import FreeCAD
    from freecad.gdml import GDMLDesign as gd

    doc = gd.newDocument("MockCheck", worldSize=(1000, 1000, 1000))
    mock = MockGD((1000, 1000, 1000), "G4_AIR")
    failures = []
    try:
        print(f"{'solid':22s} {'real box (lo, hi)':60s} {'stand-in box':60s} encl tight")
        for i, (fn, args, kw) in enumerate(CASES):
            name = f"S{i}_{fn[4:]}"
            try:
                real = getattr(gd, fn)(*args, material=M, name=name, **kw)
                doc.recompute()
                rb = _real_box(real.Shape)
            except Exception as exc:
                print(f"{fn:22s} real API failed: {exc}")
                failures.append(f"{fn}: real API failed: {exc}")
                continue
            ms = getattr(mock, fn)(*args, material=M, name=name, **kw)
            mb = (ms.lo, ms.hi)
            encl = all(mb[0][k] <= rb[0][k] + SLACK and rb[1][k] <= mb[1][k] + SLACK
                       for k in range(3))
            tight = all(abs(mb[j][k] - rb[j][k]) <= TIGHT for j in range(2)
                        for k in range(3))
            print(f"{fn:22s} {_fmt(rb):60s} {_fmt(mb):60s} {'yes' if encl else 'NO':4s} "
                  f"{'yes' if tight else 'no'}")
            if not encl:
                failures.append(f"{fn}: stand-in box {mb} does not enclose {rb}")

        for j, (pos, rot) in enumerate(PLACEMENTS):
            vol = gd.getVolume(gd.makeBox(1, 2, 3, material=M, name=f"P{j}",
                                          position=pos, rotation=rot))
            m = vol.Placement.toMatrix()
            real_R = ((m.A11, m.A12, m.A13), (m.A21, m.A22, m.A23), (m.A31, m.A32, m.A33))
            real_t = (m.A14, m.A24, m.A34)
            R = rotation_matrix(rot)
            ok = all(abs(R[a][b] - real_R[a][b]) < 1e-9 for a in range(3) for b in range(3)) \
                and all(abs(p - q) < 1e-9 for p, q in zip(pos, real_t))
            print(f"placement {pos} rotation {rot}: {'agrees' if ok else 'DIFFERS'}")
            if not ok:
                failures.append(f"placement {pos} {rot}: real {real_R} {real_t}, "
                                f"stand-in {R} {pos}")

        block = gd.makeBox(100, 100, 50, material=M, name="Block", position=(0, 0, 300))
        hole = gd.makeTube(0, 5, 60, material=M, name="Hole", position=(20, 0, 300))
        cut = gd.makeSubtraction(block, hole)
        doc.recompute()
        mblock = mock.makeBox(100, 100, 50, material=M, name="Block", position=(0, 0, 300))
        mhole = mock.makeTube(0, 5, 60, material=M, name="Hole", position=(20, 0, 300))
        mock.makeSubtraction(mblock, mhole)
        tool_ok = all(abs(a - b) < 1e-9 for a, b in zip(
            (hole.Placement.Base.x, hole.Placement.Base.y, hole.Placement.Base.z),
            mhole.local.t))
        print(f"subtraction: tool placement in the base's volume "
              f"{'agrees' if tool_ok else 'DIFFERS'}; real result box {_fmt(_real_box(cut.Shape))}")
        if not tool_ok:
            failures.append("subtraction tool placement differs")
    finally:
        FreeCAD.closeDocument(doc.Name)
    print(f"{len(failures)} failure(s)")
    return failures
