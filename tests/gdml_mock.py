"""A stand-in for freecad.gdml.GDMLDesign, to test study builds without FreeCAD.

MockGD has every public function of GDMLDesign (GDML workbench 2.2.17),
with the same arguments and defaults, and the argument checks that matter
for a build: names, materials, parents, solid dimensions, booleans, optical
properties.  It records the geometry instead of building it:
  * each solid as an axis-aligned box in its own frame, and, for solids of
    revolution about their z axis, a cylindrical bound (radius, z and phi
    ranges);
  * each placement (volume or copy) as a rotation and a translation in its
    mother, with the conventions of GDMLDesign: rotation=(rx, ry, rz) in
    degrees about fixed X, then Y, then Z, or ((ax, ay, az), angle).
Assemblies are flattened as Geant4 does: their daughters are placed in the
assembly's mother, once per placement of the assembly.

check() reports, in each mother's frame:
  * a volume that is not inside its mother, or the world;
  * volumes placed in the same mother that overlap;
  * an assembly without daughters.
Boxes, rotated or not, are tested exactly (separating axes on oriented
boxes), and coaxial solids of revolution by radius, z and phi, so rings,
shells and phi segments pass.  Any other solid is tested by its bounding
box, so a report there can be a false alarm, and some real problems (a
box corner poking out of a tube) are not seen.  The real check is Geant4's
overlap test when it reads the GDML.

The boxes and the rotation convention were checked against the real
GDMLDesign 2.2.17 in FreeCAD 1.1.4 (tests/compare_mock_freecad.py; the
results are recorded in tests/test_gdml_mock.py): every box matches the
real shape to 1e-3 mm, except the twisted trap and twisted tube, whose
boxes are deliberately loose.  (Before 2.2.17 FreeCAD drew the para's alpha
shear wrongly; the stand-in follows Geant4's G4Para.)

Optical properties (addMatrix, setMaterialProperty, makeOpticalSurface,
setSkinSurface, setBorderSurface) are recorded and checked as GDMLDesign
checks them; they have no effect on the geometry checks.

Not modelled: FreeCAD.Placement / FreeCAD.Rotation arguments (use tuples),
the GUI, and export (exportGDML only checks its argument).  Any material
named G4_* is accepted; other names must have been added with addMaterial.
"""
import math
import re

EPS = 1e-6          # mm: touching is not overlapping
_ANG_EPS = 1e-6     # degrees
_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.\-]*$")
LUNIT_TO_MM = {"nm": 1e-6, "um": 1e-3, "mm": 1.0, "cm": 10.0, "m": 1000.0,
               "km": 1e6}
AUNIT_TO_DEG = {"deg": 1.0, "degree": 1.0, "rad": 180.0 / math.pi,
                "radian": 180.0 / math.pi, "mrad": 0.18 / math.pi}

# ---------------------------------------------------------------------------
#   Small vector algebra (standard library only)
# ---------------------------------------------------------------------------
IDENTITY = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))


def _matmul(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3))
                 for i in range(3))


def _matvec(m, v):
    return tuple(sum(m[i][k] * v[k] for k in range(3)) for i in range(3))


def _transpose(m):
    return tuple(tuple(m[j][i] for j in range(3)) for i in range(3))


def _add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def _col(m, j):
    return (m[0][j], m[1][j], m[2][j])


def _axis_rotation(axis, angle_deg):
    x, y, z = (float(v) for v in axis)
    n = math.sqrt(x * x + y * y + z * z)
    if n == 0:
        raise ValueError("rotation axis must not be zero")
    x, y, z = x / n, y / n, z / n
    c, s = math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))
    C = 1 - c
    return ((c + x * x * C, x * y * C - z * s, x * z * C + y * s),
            (y * x * C + z * s, c + y * y * C, y * z * C - x * s),
            (z * x * C - y * s, z * y * C + x * s, c + z * z * C))


def rotation_matrix(rotation):
    """GDMLDesign's rotation argument -> 3x3 matrix (local -> mother)."""
    if rotation is None:
        return IDENTITY
    if not isinstance(rotation, (tuple, list)):
        raise ValueError("the stand-in takes rotation=(rx, ry, rz) or "
                         "((ax, ay, az), angle), not FreeCAD objects")
    if len(rotation) == 2:
        axis, angle = rotation
        return _axis_rotation(axis, float(angle))
    if len(rotation) == 3:
        rx, ry, rz = (float(a) for a in rotation)
        # fixed X, then Y, then Z = FreeCAD.Rotation(yaw=rz, pitch=ry, roll=rx)
        return _matmul(_axis_rotation((0, 0, 1), rz),
                       _matmul(_axis_rotation((0, 1, 0), ry),
                               _axis_rotation((1, 0, 0), rx)))
    raise ValueError("rotation must be (rx, ry, rz), ((ax, ay, az), angle) "
                     "or FreeCAD.Rotation")


class Transform:
    """p_mother = R p_local + t."""
    __slots__ = ("R", "t")

    def __init__(self, R=IDENTITY, t=(0.0, 0.0, 0.0)):
        self.R, self.t = R, tuple(float(v) for v in t)

    def __mul__(self, other):
        return Transform(_matmul(self.R, other.R),
                         _add(_matvec(self.R, other.t), self.t))

    def apply(self, p):
        return _add(_matvec(self.R, p), self.t)

    def inverse(self):
        RT = _transpose(self.R)
        return Transform(RT, tuple(-v for v in _matvec(RT, self.t)))


def placement(position=None, rotation=None, lunit="mm"):
    _check_unit(lunit=lunit)
    t = (0.0, 0.0, 0.0)
    if position is not None:
        if not isinstance(position, (tuple, list)) or len(position) != 3:
            raise ValueError("the stand-in takes position=(x, y, z), not "
                             "FreeCAD objects")
        t = tuple(float(v) * LUNIT_TO_MM[lunit] for v in position)
    return Transform(rotation_matrix(rotation), t)


# ---------------------------------------------------------------------------
#   Bounds
# ---------------------------------------------------------------------------
def _corners(lo, hi):
    return [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1])
            for z in (lo[2], hi[2])]


def _aabb(points):
    pts = list(points)
    return (tuple(min(p[i] for p in pts) for i in range(3)),
            tuple(max(p[i] for p in pts) for i in range(3)))


def _sector_xy(rmin, rmax, phi0, dphi):
    """Bounding box (xlo, xhi, ylo, yhi) of an annular sector."""
    if dphi >= 360.0 - _ANG_EPS:
        return -rmax, rmax, -rmax, rmax
    angles = [phi0, phi0 + dphi]
    k = math.ceil(phi0 / 90.0)
    while k * 90.0 <= phi0 + dphi:
        angles.append(k * 90.0)
        k += 1
    pts = []
    for a in angles:
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        pts += [(rmax * c, rmax * s)]
    for a in (phi0, phi0 + dphi):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        pts.append((rmin * c, rmin * s))
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), max(xs), min(ys), max(ys)


def _swept_xy(points, twist):
    """Box (xlo, xhi, ylo, yhi) of xy points each rotated over
    [-twist/2, +twist/2] about z (twisted solids)."""
    xs, ys = [], []
    for x, y in points:
        r = math.hypot(x, y)
        a = math.degrees(math.atan2(y, x))
        x0, x1, y0, y1 = _sector_xy(r, r, a - abs(twist) / 2, abs(twist))
        xs += [x0, x1]
        ys += [y0, y1]
    return min(xs), max(xs), min(ys), max(ys)


def _revolved(rmin, rmax, zlo, zhi, phi0, dphi):
    """Box and cylindrical bound of a solid of revolution about z."""
    x0, x1, y0, y1 = _sector_xy(rmin, rmax, phi0, dphi)
    return (x0, y0, zlo), (x1, y1, zhi), (rmin, rmax, phi0, min(dphi, 360.0))


def _phi_overlap(a0, da, b0, db):
    if da >= 360.0 - _ANG_EPS or db >= 360.0 - _ANG_EPS:
        return True
    d = (b0 - a0) % 360.0
    return d < da - _ANG_EPS or d + db > 360.0 + _ANG_EPS


def _phi_inside(c0, dc, m0, dm):
    if dm >= 360.0 - _ANG_EPS:
        return True
    d = (c0 - m0) % 360.0
    if d > 360.0 - _ANG_EPS:
        d = 0.0
    return d + dc <= dm + _ANG_EPS


# ---------------------------------------------------------------------------
#   Objects
# ---------------------------------------------------------------------------
class Solid:
    """A solid in its volume's frame: box lo..hi, optional cylindrical bound
    cyl = (rho_min, rho_max, phi0_deg, dphi_deg) about its own z axis (z
    range lo[2]..hi[2]); local = its placement in the volume (boolean
    tools only)."""

    def __init__(self, kind, lo, hi, cyl=None, params=None):
        self.kind, self.lo, self.hi, self.cyl = kind, tuple(lo), tuple(hi), cyl
        self.params = params or {}
        self.volume = None
        self.local = Transform()
        self.Label = kind


class Volume:
    """A logical volume with one placement (kind 'volume'), an assembly,
    or the world."""

    def __init__(self, kind, name, parent, place, solid=None, material=None):
        self.kind, self.name, self.parent, self.placement = kind, name, parent, place
        self.solid, self.material = solid, material
        self.sensdet = None
        self.copynumber = 0
        self.Label = name
        if solid is not None:
            solid.volume = self


class Copy:
    """A placed copy (GDML physvol of an existing volume)."""

    def __init__(self, name, volume, parent, place, copynumber):
        self.name, self.volume, self.parent = name, volume, parent
        self.placement, self.copynumber = place, int(copynumber or 0)
        self.Label = name


class Item:
    """A solid placed in a non-assembly mother, after flattening."""

    def __init__(self, label, solid, mother, transform):
        self.label, self.solid, self.mother = label, solid, mother
        self.T = transform * solid.local
        self.box = _aabb(self.T.apply(c) for c in _corners(solid.lo, solid.hi))
        tight = self._cyl_box()
        if tight is not None:
            lo = tuple(max(a, b) for a, b in zip(self.box[0], tight[0]))
            hi = tuple(min(a, b) for a, b in zip(self.box[1], tight[1]))
            self.box = (lo, hi)

    def axis_sign(self):
        """+1 or -1 if the solid's z axis is along the mother's z, else 0."""
        zz = self.T.R[2][2]
        return 1 if zz > 1 - 1e-9 else (-1 if zz < -1 + 1e-9 else 0)

    def phi_range(self, frame=None):
        """The cylindrical bound's phi range in frame (default: the mother),
        for a solid whose axis is along that frame's z."""
        T = self.T if frame is None else frame.inverse() * self.T
        r0, r1, phi0, dphi = self.solid.cyl
        off = math.degrees(math.atan2(T.R[1][0], T.R[0][0]))
        if T.R[2][2] > 0:
            return (off + phi0) % 360.0, dphi
        return (off - phi0 - dphi) % 360.0, dphi

    def z_range(self, T):
        lo, hi = self.solid.lo[2], self.solid.hi[2]
        tz = T.t[2]
        return (tz + lo, tz + hi) if T.R[2][2] > 0 else (tz - hi, tz - lo)

    def _cyl_box(self):
        if self.solid.cyl is None or not self.axis_sign():
            return None
        r0, r1, _, dphi = self.solid.cyl
        p0, dp = self.phi_range()
        x0, x1, y0, y1 = _sector_xy(r0, r1, p0, dp)
        tx, ty = self.T.t[0], self.T.t[1]
        z0, z1 = self.z_range(self.T)
        return (x0 + tx, y0 + ty, z0), (x1 + tx, y1 + ty, z1)

    def obb(self):
        lo, hi = self.solid.lo, self.solid.hi
        centre = self.T.apply(tuple((a + b) / 2 for a, b in zip(lo, hi)))
        half = tuple((b - a) / 2 for a, b in zip(lo, hi))
        axes = [_col(self.T.R, j) for j in range(3)]
        return centre, half, axes


def _boxes_overlap(a, b):
    return all(min(a[1][i], b[1][i]) - max(a[0][i], b[0][i]) > EPS for i in range(3))


def _box_inside(inner, outer):
    return all(outer[0][i] - EPS <= inner[0][i] and inner[1][i] <= outer[1][i] + EPS
               for i in range(3))


def _sat_separated(A, B):
    """Separating-axis test of two oriented boxes."""
    ca, ea, ua = A.obb()
    cb, eb, ub = B.obb()
    d = _sub(cb, ca)
    axes = list(ua) + list(ub)
    for i in range(3):
        for j in range(3):
            c = _cross(ua[i], ub[j])
            if _dot(c, c) > 1e-18:
                axes.append(c)
    for L in axes:
        n = math.sqrt(_dot(L, L))
        L = tuple(v / n for v in L)
        ra = sum(ea[i] * abs(_dot(ua[i], L)) for i in range(3))
        rb = sum(eb[i] * abs(_dot(ub[i], L)) for i in range(3))
        if abs(_dot(d, L)) >= ra + rb - EPS:
            return True
    return False


def _coaxial(A, B):
    """B's transform in A's frame if B's axis is A's axis, else None."""
    if A.solid.cyl is None or B.solid.cyl is None:
        return None
    T = A.T.inverse() * B.T
    if abs(T.R[2][2]) < 1 - 1e-9 or math.hypot(T.t[0], T.t[1]) > EPS:
        return None
    return T


def _cyl_separated(A, B):
    T = _coaxial(A, B)
    if T is None:
        return False
    a0, a1, ap0, adp = A.solid.cyl
    b0, b1, _, _ = B.solid.cyl
    za = (A.solid.lo[2], A.solid.hi[2])
    zb = B.z_range(T)
    if min(za[1], zb[1]) - max(za[0], zb[0]) <= EPS:
        return True
    if min(a1, b1) - max(a0, b0) <= EPS:
        return True
    bp0, bdp = B.phi_range(A.T)
    return not _phi_overlap(ap0, adp, bp0, bdp)


def _cyl_inside(C, mother_solid):
    """Is C (in its mother's frame) inside the mother's cylindrical bound?
    None if the test does not apply."""
    if mother_solid.cyl is None or C.solid.cyl is None:
        return None
    T = C.T
    if abs(T.R[2][2]) < 1 - 1e-9 or math.hypot(T.t[0], T.t[1]) > EPS:
        return None
    m0, m1, mp0, mdp = mother_solid.cyl
    c0, c1, _, _ = C.solid.cyl
    z0, z1 = C.z_range(T)
    if z0 < mother_solid.lo[2] - EPS or z1 > mother_solid.hi[2] + EPS:
        return False
    if c0 < m0 - EPS or c1 > m1 + EPS:
        return False
    cp0, cdp = C.phi_range()
    return _phi_inside(cp0, cdp, mp0, mdp)


# The colour names GDMLDesign accepts (GDMLObjects._COLOUR_NAMES, 2.2.17)
COLOUR_NAMES = {"black", "blue", "brown", "cyan", "gray", "grey", "green",
                "magenta", "orange", "red", "white", "yellow"}


def _check_colour(colour):
    """As GDMLObjects._normColour: None, '#RRGGBB', a name, or 3-4 numbers."""
    if colour is None:
        return
    if isinstance(colour, str):
        c = colour.strip()
        if c.startswith("#") and len(c) == 7:
            int(c[1:], 16)
            return
        if c.lower() in COLOUR_NAMES:
            return
        raise ValueError(f"Unknown colour '{colour}': use '#RRGGBB', (r, g, b) or "
                         f"one of {sorted(COLOUR_NAMES)}")
    vals = [float(v) for v in colour]
    if len(vals) not in (3, 4):
        raise ValueError("colour must have 3 or 4 components")


def _check_unit(lunit=None, aunit=None):
    if lunit is not None and lunit not in LUNIT_TO_MM:
        raise ValueError(f"lunit '{lunit}' not one of {list(LUNIT_TO_MM)}")
    if aunit is not None and aunit not in AUNIT_TO_DEG:
        raise ValueError(f"aunit '{aunit}' not one of {list(AUNIT_TO_DEG)}")


def _check_positive(**kw):
    for k, v in kw.items():
        if v is None or float(v) <= 0:
            raise ValueError(f"{k} must be > 0 (got {v})")


# ---------------------------------------------------------------------------
#   The stand-in
# ---------------------------------------------------------------------------
class MockGD:
    """GDMLDesign without FreeCAD.  MockGD(world_size_mm) starts a document
    as generate_gdml.py does; check() lists the geometry problems."""

    def __init__(self, world_size=(1000.0, 1000.0, 1000.0), world_material="G4_Galactic"):
        self.newDocument(worldSize=world_size, worldMaterial=world_material)

    # -- internals ---------------------------------------------------------
    def _material(self, material):
        if material in (None, 0, ""):
            raise ValueError("material is required, e.g. material='G4_Pb'")
        material = str(material)
        if not (material.startswith("G4_") or material in self._materials):
            raise ValueError(f"unknown material '{material}': not G4_* and not "
                             "added with addMaterial ([materials] in study.toml)")
        self._used.add(material)
        return material

    def _new_name(self, name, default):
        if name is None:
            name, i = default, 1
            while name in self._names:
                name, i = f"{default}_{i}", i + 1
        if not isinstance(name, str) or not _NAME_RE.match(name):
            raise ValueError(f"Invalid name {name!r}: use letters, digits, '_', "
                             "'-', '.' and start with a letter or '_'")
        if name in self._names:
            raise ValueError(f"'{name}' is already used; choose another name "
                             "(GDML names must be unique)")
        self._names.add(name)
        return name

    def _parent(self, parent):
        if parent is None:
            return self.world
        if isinstance(parent, str):
            for v in [self.world] + self.volumes:
                if v.name == parent:
                    return v
            raise ValueError(f"No volume with Label or Name '{parent}'")
        if isinstance(parent, Copy):
            raise ValueError(f"'{parent.name}' is a placed copy; add daughters "
                             f"to the original volume '{parent.volume.name}' instead")
        return self.getVolume(parent)

    def _make(self, kind, default, lo, hi, cyl, params, material, lunit, name,
              parent, position, rotation):
        parent_vol = self._parent(parent)
        place = placement(position, rotation, lunit)
        material = self._material(material)
        name = self._new_name(name, default)
        mul = LUNIT_TO_MM[lunit]
        lo = tuple(v * mul for v in lo)
        hi = tuple(v * mul for v in hi)
        if cyl is not None:
            cyl = (cyl[0] * mul, cyl[1] * mul, cyl[2], cyl[3])
        solid = Solid(kind, lo, hi, cyl, params)
        solid.Label = f"GDML{kind.capitalize()}_{name}_solid"
        vol = Volume("volume", name, parent_vol, place, solid, material)
        self.volumes.append(vol)
        return solid

    def _placements_of(self, vol):
        out = [(vol.parent, vol.placement, vol.name, vol.copynumber)]
        out += [(c.parent, c.placement, c.name, c.copynumber)
                for c in self.copies if c.volume is vol]
        return out

    def _imprints(self, parent, place, label):
        """(mother, transform, label) of a placement, through assemblies."""
        if parent.kind != "assembly":
            return [(parent, place, label)]
        out = []
        for pp, ppl, plabel, _ in self._placements_of(parent):
            for m, t, lab in self._imprints(pp, ppl, plabel):
                out.append((m, t * place, f"{lab}/{label}"))
        return out

    def _items(self):
        items, sd = [], []
        for v in self.volumes:
            if v.solid is None:
                continue
            for parent, place, label, copynumber in self._placements_of(v):
                for m, t, lab in self._imprints(parent, place, label):
                    items.append(Item(lab, v.solid, m, t))
                    if v.sensdet:
                        sd.append((v.sensdet, copynumber))
        return items, sd

    def _global(self, vol):
        T = Transform()
        while vol is not None and vol.kind != "world":
            T = vol.placement * T
            vol = vol.parent
        return T

    def _daughters(self, vol):
        return [v for v in self.volumes if v.parent is vol] + \
               [c for c in self.copies if c.parent is vol]

    # -- what the tests read -------------------------------------------------
    def sensitive_placements(self):
        """[(detector name, copy number)] of every placed sensitive volume."""
        return self._items()[1]

    def sensitive_detectors(self):
        return {name for name, _ in self.sensitive_placements()}

    def check(self):
        """Geometry problems: volumes outside their mother, overlaps,
        empty assemblies."""
        problems = []
        items, _ = self._items()
        for v in self.volumes:
            if v.kind == "assembly" and not self._daughters(v):
                problems.append(f"assembly {v.name} has no daughters")
        by_mother = {}
        for it in items:
            by_mother.setdefault(id(it.mother), []).append(it)
            m = it.mother
            if m.kind == "world":
                inside = _box_inside(it.box, (m.solid.lo, m.solid.hi))
            else:
                inside = _cyl_inside(it, m.solid)
                if inside is None:
                    inside = _box_inside(it.box, (m.solid.lo, m.solid.hi))
            if not inside:
                problems.append(f"{it.label} outside its mother {m.name}")
        for group in by_mother.values():
            group.sort(key=lambda it: it.box[0][2])
            for i, a in enumerate(group):
                for b in group[i + 1:]:
                    if b.box[0][2] >= a.box[1][2] - EPS:
                        break
                    if not _boxes_overlap(a.box, b.box):
                        continue
                    if _sat_separated(a, b) or _cyl_separated(a, b):
                        continue
                    problems.append(f"{a.label} overlaps {b.label}")
        return problems

    def world_box(self):
        return self.world.solid.lo, self.world.solid.hi

    # -- document / world ------------------------------------------------------
    def newDocument(self, name="GDML_Design", worldSize=None, lunit="mm",
                    worldMaterial="G4_AIR"):
        self._names, self._materials, self._used = set(), {}, set()
        self.volumes, self.copies = [], []
        self.matrices, self.material_properties = {}, {}
        self.optical_surfaces, self.skin_surfaces, self.border_surfaces = {}, {}, {}
        size = worldSize if worldSize is not None else (100.0, 100.0, 100.0)
        mul = LUNIT_TO_MM[lunit] if worldSize is not None else 1.0
        h = [float(s) * mul / 2 for s in size]
        world = Solid("box", [-v for v in h], h)
        self.world = Volume("world", "World", None, Transform(), world,
                            worldMaterial)
        if worldMaterial is not None:
            self.world.material = self._material(worldMaterial)
        return self

    def getWorld(self, doc=None):
        return self.world

    def setWorldSize(self, x, y, z, lunit="mm", doc=None):
        _check_unit(lunit=lunit)
        _check_positive(x=x, y=y, z=z)
        h = [float(v) * LUNIT_TO_MM[lunit] / 2 for v in (x, y, z)]
        self.world.solid.lo, self.world.solid.hi = tuple(-v for v in h), tuple(h)
        return self.world.solid

    def fitWorld(self, margin=1.2, growOnly=False, doc=None):
        items, _ = self._items()
        items = [it for it in items if it.mother is self.world]
        if not items:
            return None
        need = [2 * max(max(abs(it.box[0][i]), abs(it.box[1][i])) for it in items)
                * margin for i in range(3)]
        cur = [2 * v for v in self.world.solid.hi]
        if growOnly:
            if all(n <= c for n, c in zip(need, cur)):
                return tuple(cur)
            need = [max(n, c) for n, c in zip(need, cur)]
        self.setWorldSize(*need)
        return tuple(need)

    # -- solids ------------------------------------------------------------------
    def makeBox(self, x, y, z, lunit="mm", material=None, colour=None, *,
                name=None, parent=None, position=None, rotation=None, doc=None):
        _check_colour(colour)
        _check_unit(lunit=lunit)
        _check_positive(x=x, y=y, z=z)
        h = (x / 2, y / 2, z / 2)
        return self._make("box", "Box", [-v for v in h], h, None, {}, material,
                          lunit, name, parent, position, rotation)

    def makeCone(self, rmin1, rmax1, rmin2, rmax2, z, startphi=0.0, deltaphi=360.0,
                 aunit="deg", lunit="mm", material=None, colour=None, *,
                 name=None, parent=None, position=None, rotation=None, doc=None):
        _check_colour(colour)
        _check_unit(lunit, aunit)
        _check_positive(z=z, deltaphi=deltaphi)
        if rmax1 <= rmin1 and rmax2 <= rmin2:
            raise ValueError("rmax must exceed rmin at one end at least")
        a = AUNIT_TO_DEG[aunit]
        lo, hi, cyl = _revolved(min(rmin1, rmin2), max(rmax1, rmax2), -z / 2, z / 2,
                                startphi * a, deltaphi * a)
        return self._make("cone", "Cone", lo, hi, cyl, {}, material, lunit, name,
                          parent, position, rotation)

    def makeSphere(self, rmin, rmax, startphi=0.0, deltaphi=360.0, starttheta=0.0,
                   deltatheta=180.0, aunit="deg", lunit="mm", material=None,
                   colour=None, *, name=None, parent=None, position=None,
                   rotation=None, doc=None):
        _check_colour(colour)
        _check_unit(lunit, aunit)
        _check_positive(rmax=rmax, deltaphi=deltaphi, deltatheta=deltatheta)
        if rmin < 0 or rmin >= rmax:
            raise ValueError("need 0 <= rmin < rmax")
        a = AUNIT_TO_DEG[aunit]
        t0 = starttheta * a
        t1 = min(t0 + deltatheta * a, 180.0)
        cos_ = lambda d: math.cos(math.radians(d))  # noqa: E731
        sin_ = lambda d: math.sin(math.radians(d))  # noqa: E731
        zs = [r * cos_(t) for r in (rmin, rmax) for t in (t0, t1)]
        rhos = [r * sin_(t) for r in (rmin, rmax) for t in (t0, t1)]
        if t0 <= _ANG_EPS:
            zs.append(rmax)
        if t1 >= 180.0 - _ANG_EPS:
            zs.append(-rmax)
        if t0 <= 90.0 <= t1:
            rhos.append(rmax)
        lo, hi, cyl = _revolved(max(min(rhos), 0.0), max(rhos), min(zs), max(zs),
                                startphi * a, deltaphi * a)
        return self._make("sphere", "Sphere", lo, hi, cyl, {}, material, lunit,
                          name, parent, position, rotation)

    def makeTrap(self, z, theta, phi, x1, x2, x3, x4, y1, y2, alpha, aunit="deg",
                 lunit="mm", material=None, colour=None, *, name=None,
                 parent=None, position=None, rotation=None, doc=None):
        _check_colour(colour)
        _check_unit(lunit, aunit)
        _check_positive(z=z, x1=x1, x2=x2, x3=x3, x4=x4, y1=y1, y2=y2)
        a = AUNIT_TO_DEG[aunit]
        pts = _trap_vertices(z, theta * a, phi * a, x1, x2, x3, x4, y1, y2, alpha * a)
        lo, hi = _aabb(pts)
        return self._make("trap", "Trap", lo, hi, None, {}, material, lunit, name,
                          parent, position, rotation)

    def makeTube(self, rmin, rmax, z, startphi=0.0, deltaphi=360.0, aunit="deg",
                 lunit="mm", material=None, colour=None, *, name=None,
                 parent=None, position=None, rotation=None, doc=None):
        _check_colour(colour)
        _check_unit(lunit, aunit)
        _check_positive(rmax=rmax, z=z, deltaphi=deltaphi)
        if rmin < 0 or rmin >= rmax:
            raise ValueError("need 0 <= rmin < rmax")
        a = AUNIT_TO_DEG[aunit]
        lo, hi, cyl = _revolved(rmin, rmax, -z / 2, z / 2, startphi * a, deltaphi * a)
        return self._make("tube", "Tube", lo, hi, cyl, {}, material, lunit, name,
                          parent, position, rotation)

    def makeArb8(self, v1x, v1y, v2x, v2y, v3x, v3y, v4x, v4y, v5x, v5y, v6x,
                 v6y, v7x, v7y, v8x, v8y, dz, lunit="mm", material=None,
                 colour=None, *, name=None, parent=None, position=None,
                 rotation=None, doc=None):
        _check_colour(colour)
        _check_unit(lunit=lunit)
        _check_positive(dz=dz)
        low = [(v1x, v1y), (v2x, v2y), (v3x, v3y), (v4x, v4y)]
        high = [(v5x, v5y), (v6x, v6y), (v7x, v7y), (v8x, v8y)]
        lo, hi = _aabb([(x, y, -dz) for x, y in low] + [(x, y, dz) for x, y in high])
        return self._make("arb8", "Arb8", lo, hi, None, {}, material, lunit, name,
                          parent, position, rotation)

    def makeOrb(self, r, lunit="mm", material=None, colour=None, *, name=None,
                parent=None, position=None, rotation=None, doc=None):
        _check_colour(colour)
        _check_unit(lunit=lunit)
        _check_positive(r=r)
        lo, hi, cyl = _revolved(0.0, r, -r, r, 0.0, 360.0)
        return self._make("orb", "Orb", lo, hi, cyl, {}, material, lunit, name,
                          parent, position, rotation)

    def makeEllipsoid(self, ax, by, cz, zcut1=None, zcut2=None, lunit="mm",
                      material=None, colour=None, *, name=None, parent=None,
                      position=None, rotation=None, doc=None):
        _check_colour(colour)
        _check_unit(lunit=lunit)
        _check_positive(ax=ax, by=by, cz=cz)
        zcut1 = -cz if zcut1 is None else zcut1
        zcut2 = cz if zcut2 is None else zcut2
        if zcut1 >= zcut2:
            raise ValueError("need zcut1 < zcut2")
        lo = (-ax, -by, max(-cz, zcut1))
        hi = (ax, by, min(cz, zcut2))
        return self._make("ellipsoid", "Ellipsoid", lo, hi, (0.0, max(ax, by), 0.0, 360.0),
                          {}, material, lunit, name, parent, position, rotation)

    def makeElTube(self, dx, dy, dz, lunit="mm", material=None, colour=None, *,
                   name=None, parent=None, position=None, rotation=None,
                   doc=None):
        _check_colour(colour)
        _check_unit(lunit=lunit)
        _check_positive(dx=dx, dy=dy, dz=dz)
        return self._make("eltube", "Eltube", (-dx, -dy, -dz), (dx, dy, dz),
                          (0.0, max(dx, dy), 0.0, 360.0), {}, material, lunit,
                          name, parent, position, rotation)

    def makeElCone(self, dx, dy, zmax, zcut, lunit="mm", material=None, colour=None,
                   *, name=None, parent=None, position=None, rotation=None,
                   doc=None):
        _check_colour(colour)
        _check_unit(lunit=lunit)
        _check_positive(dx=dx, dy=dy, zmax=zmax, zcut=zcut)
        if zcut > zmax:
            raise ValueError("need zcut <= zmax")
        rx, ry = dx * (zmax + zcut), dy * (zmax + zcut)
        return self._make("elcone", "Elcone", (-rx, -ry, -zcut), (rx, ry, zcut),
                          (0.0, max(rx, ry), 0.0, 360.0), {}, material, lunit,
                          name, parent, position, rotation)

    def makeParaboloid(self, rlo, rhi, dz, lunit="mm", material=None, colour=None,
                       *, name=None, parent=None, position=None, rotation=None,
                       doc=None):
        _check_colour(colour)
        _check_unit(lunit=lunit)
        _check_positive(rhi=rhi, dz=dz)
        lo, hi, cyl = _revolved(0.0, max(rlo, rhi), -dz, dz, 0.0, 360.0)
        return self._make("paraboloid", "Paraboloid", lo, hi, cyl, {}, material,
                          lunit, name, parent, position, rotation)

    def makeHype(self, rmin, rmax, z, inst=0.0, outst=0.0, aunit="deg", lunit="mm",
                 material=None, colour=None, *, name=None, parent=None,
                 position=None, rotation=None, doc=None):
        _check_colour(colour)
        _check_unit(lunit, aunit)
        _check_positive(rmax=rmax, z=z)
        a = AUNIT_TO_DEG[aunit]
        rend = math.hypot(rmax, z / 2 * math.tan(math.radians(outst * a)))
        lo, hi, cyl = _revolved(rmin, rend, -z / 2, z / 2, 0.0, 360.0)
        return self._make("hype", "Hype", lo, hi, cyl, {}, material, lunit, name,
                          parent, position, rotation)

    def makePara(self, x, y, z, alpha=0.0, theta=0.0, phi=0.0, aunit="deg",
                 lunit="mm", material=None, colour=None, *, name=None,
                 parent=None, position=None, rotation=None, doc=None):
        _check_colour(colour)
        _check_unit(lunit, aunit)
        _check_positive(x=x, y=y, z=z)
        a = AUNIT_TO_DEG[aunit]
        ta = math.tan(math.radians(alpha * a))
        tt = math.tan(math.radians(theta * a))
        cp, sp = math.cos(math.radians(phi * a)), math.sin(math.radians(phi * a))
        pts = [(sx * x / 2 + sy * y / 2 * ta + sz * z / 2 * tt * cp,
                sy * y / 2 + sz * z / 2 * tt * sp, sz * z / 2)
               for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        lo, hi = _aabb(pts)
        return self._make("para", "Para", lo, hi, None, {}, material, lunit, name,
                          parent, position, rotation)

    def makeTrd(self, x1, x2, y1, y2, z, lunit="mm", material=None, colour=None, *,
                name=None, parent=None, position=None, rotation=None, doc=None):
        _check_colour(colour)
        _check_unit(lunit=lunit)
        _check_positive(x1=x1, x2=x2, y1=y1, y2=y2, z=z)
        hx, hy = max(x1, x2) / 2, max(y1, y2) / 2
        return self._make("trd", "Trd", (-hx, -hy, -z / 2), (hx, hy, z / 2), None, {},
                          material, lunit, name, parent, position, rotation)

    def makeTorus(self, rmin, rmax, rtor, startphi=0.0, deltaphi=360.0, aunit="deg",
                  lunit="mm", material=None, colour=None, *, name=None,
                  parent=None, position=None, rotation=None, doc=None):
        _check_colour(colour)
        _check_unit(lunit, aunit)
        _check_positive(rmax=rmax, rtor=rtor, deltaphi=deltaphi)
        if rmin < 0 or rmin >= rmax or rmax > rtor:
            raise ValueError("need 0 <= rmin < rmax <= rtor")
        a = AUNIT_TO_DEG[aunit]
        lo, hi, cyl = _revolved(rtor - rmax, rtor + rmax, -rmax, rmax,
                                startphi * a, deltaphi * a)
        return self._make("torus", "Torus", lo, hi, cyl, {}, material, lunit, name,
                          parent, position, rotation)

    def makeCutTube(self, rmin, rmax, z, lowNormal=(0, 0, -1), highNormal=(0, 0, 1),
                    startphi=0.0, deltaphi=360.0, aunit="deg", lunit="mm",
                    material=None, colour=None, *, name=None, parent=None,
                    position=None, rotation=None, doc=None):
        _check_colour(colour)
        _check_unit(lunit, aunit)
        lx, ly, lz = (float(v) for v in lowNormal)
        hx, hy, hz = (float(v) for v in highNormal)
        _check_positive(rmax=rmax, z=z, deltaphi=deltaphi)
        if lz >= 0 or hz <= 0:
            raise ValueError("lowNormal needs z < 0 and highNormal z > 0")
        a = AUNIT_TO_DEG[aunit]
        zlo = -z / 2 - rmax * math.hypot(lx, ly) / abs(lz)
        zhi = z / 2 + rmax * math.hypot(hx, hy) / abs(hz)
        lo, hi, cyl = _revolved(rmin, rmax, zlo, zhi, startphi * a, deltaphi * a)
        return self._make("cutTube", "CutTube", lo, hi, cyl, {}, material, lunit,
                          name, parent, position, rotation)

    def makeTwistedBox(self, PhiTwist, x, y, z, aunit="deg", lunit="mm",
                       material=None, colour=None, *, name=None, parent=None,
                       position=None, rotation=None, doc=None):
        _check_colour(colour)
        _check_unit(lunit, aunit)
        _check_positive(x=x, y=y, z=z)
        tw = PhiTwist * AUNIT_TO_DEG[aunit]
        corners = [(sx * x / 2, sy * y / 2) for sx in (-1, 1) for sy in (-1, 1)]
        x0, x1, y0, y1 = _swept_xy(corners, tw)
        return self._make("twistedbox", "TwistedBox", (x0, y0, -z / 2), (x1, y1, z / 2),
                          (0.0, math.hypot(x / 2, y / 2), 0.0, 360.0), {}, material,
                          lunit, name, parent, position, rotation)

    def makeTwistedTrd(self, PhiTwist, x1, x2, y1, y2, z, aunit="deg", lunit="mm",
                       material=None, colour=None, *, name=None, parent=None,
                       position=None, rotation=None, doc=None):
        _check_colour(colour)
        _check_unit(lunit, aunit)
        _check_positive(x1=x1, x2=x2, y1=y1, y2=y2, z=z)
        tw = PhiTwist * AUNIT_TO_DEG[aunit]
        hx, hy = max(x1, x2) / 2, max(y1, y2) / 2
        corners = [(sx * hx, sy * hy) for sx in (-1, 1) for sy in (-1, 1)]
        x0, x1_, y0, y1_ = _swept_xy(corners, tw)
        return self._make("twistedtrd", "TwistedTrd", (x0, y0, -z / 2), (x1_, y1_, z / 2),
                          (0.0, math.hypot(hx, hy), 0.0, 360.0), {}, material, lunit,
                          name, parent, position, rotation)

    def makeTwistedTrap(self, PhiTwist, z, theta, phi, x1, x2, x3, x4, y1, y2,
                        alpha, aunit="deg", lunit="mm", material=None,
                        colour=None, *, name=None, parent=None, position=None,
                        rotation=None, doc=None):
        _check_colour(colour)
        _check_unit(lunit, aunit)
        _check_positive(z=z, x1=x1, x2=x2, x3=x3, x4=x4, y1=y1, y2=y2)
        a = AUNIT_TO_DEG[aunit]
        pts = _trap_vertices(z, theta * a, phi * a, x1, x2, x3, x4, y1, y2, alpha * a)
        r = max(math.hypot(p[0], p[1]) for p in pts)
        return self._make("twistedtrap", "TwistedTrap", (-r, -r, -z / 2), (r, r, z / 2),
                          (0.0, r, 0.0, 360.0), {}, material, lunit, name, parent,
                          position, rotation)

    def makeTwistedTubs(self, twistedangle, endinnerrad, endouterrad, zlen,
                        phi=90.0, aunit="deg", lunit="mm", material=None,
                        colour=None, *, name=None, parent=None, position=None,
                        rotation=None, doc=None):
        _check_colour(colour)
        _check_unit(lunit, aunit)
        _check_positive(endouterrad=endouterrad, zlen=zlen, phi=phi)
        a = AUNIT_TO_DEG[aunit]
        tw, seg = abs(twistedangle * a), phi * a
        # a segment centred on +x, turned by -tw/2 .. +tw/2 from end to end;
        # its surfaces are ruled, so the inner radius is smallest mid-way
        rmin = max(endinnerrad, 0.0) * math.cos(math.radians(tw / 2))
        lo, hi, cyl = _revolved(rmin, endouterrad, -zlen / 2, zlen / 2,
                                -(seg + tw) / 2, seg + tw)
        return self._make("twistedtubs", "TwistedTubs", lo, hi, cyl, {}, material,
                          lunit, name, parent, position, rotation)

    def makePolycone(self, zplanes, startphi=0.0, deltaphi=360.0, aunit="deg",
                     lunit="mm", material=None, colour=None, *, name=None,
                     parent=None, position=None, rotation=None, doc=None):
        _check_colour(colour)
        _check_unit(lunit, aunit)
        planes = [tuple(float(v) for v in p) for p in zplanes]
        if len(planes) < 2 or any(len(p) != 3 for p in planes):
            raise ValueError("polycone needs >= 2 zplanes of (rmin, rmax, z)")
        a = AUNIT_TO_DEG[aunit]
        lo, hi, cyl = _revolved(min(p[0] for p in planes), max(p[1] for p in planes),
                                min(p[2] for p in planes), max(p[2] for p in planes),
                                startphi * a, deltaphi * a)
        return self._make("polycone", "Polycone", lo, hi, cyl, {}, material, lunit,
                          name, parent, position, rotation)

    def makePolyhedra(self, numsides, zplanes, startphi=0.0, deltaphi=360.0,
                      aunit="deg", lunit="mm", material=None, colour=None, *,
                      name=None, parent=None, position=None, rotation=None,
                      doc=None):
        _check_colour(colour)
        _check_unit(lunit, aunit)
        planes = [tuple(float(v) for v in p) for p in zplanes]
        if int(numsides) < 3 or len(planes) < 2 or any(len(p) != 3 for p in planes):
            raise ValueError("polyhedra needs numsides >= 3 and >= 2 zplanes "
                             "of (rmin, rmax, z)")
        a = AUNIT_TO_DEG[aunit]
        rz = [(p[0], p[1], p[2]) for p in planes]
        lo, hi, cyl = _polyhedra(int(numsides), rz, startphi * a, deltaphi * a,
                                 tangent=True)
        return self._make("polyhedra", "Polyhedra", lo, hi, cyl, {}, material, lunit,
                          name, parent, position, rotation)

    def makeGenericPolycone(self, rzpoints, startphi=0.0, deltaphi=360.0,
                            aunit="deg", lunit="mm", material=None,
                            colour=None, *, name=None, parent=None,
                            position=None, rotation=None, doc=None):
        _check_colour(colour)
        _check_unit(lunit, aunit)
        pts = [tuple(float(v) for v in p) for p in rzpoints]
        if len(pts) < 3 or any(len(p) != 2 for p in pts):
            raise ValueError("genericPolycone needs >= 3 (r, z) points")
        a = AUNIT_TO_DEG[aunit]
        lo, hi, cyl = _revolved(min(p[0] for p in pts), max(p[0] for p in pts),
                                min(p[1] for p in pts), max(p[1] for p in pts),
                                startphi * a, deltaphi * a)
        return self._make("genericPolycone", "GenericPolycone", lo, hi, cyl, {},
                          material, lunit, name, parent, position, rotation)

    def makeGenericPolyhedra(self, numsides, rzpoints, startphi=0.0, deltaphi=360.0,
                             aunit="deg", lunit="mm", material=None,
                             colour=None, *, name=None, parent=None,
                             position=None, rotation=None, doc=None):
        _check_colour(colour)
        _check_unit(lunit, aunit)
        pts = [tuple(float(v) for v in p) for p in rzpoints]
        if int(numsides) < 3 or len(pts) < 3 or any(len(p) != 2 for p in pts):
            raise ValueError("needs numsides >= 3 and >= 3 (r, z) points")
        a = AUNIT_TO_DEG[aunit]
        rmin, rmax = min(p[0] for p in pts), max(p[0] for p in pts)
        rz = [(rmin, rmax, min(p[1] for p in pts)), (rmin, rmax, max(p[1] for p in pts))]
        # (r, z) are corners here, as FreeCAD draws them (zplanes are
        # distances to the sides)
        lo, hi, cyl = _polyhedra(int(numsides), rz, startphi * a, deltaphi * a,
                                 tangent=False)
        return self._make("genericPolyhedra", "GenericPolyhedra", lo, hi, cyl, {},
                          material, lunit, name, parent, position, rotation)

    def makeXtru(self, vertices, sections, lunit="mm", material=None, colour=None,
                 *, name=None, parent=None, position=None, rotation=None,
                 doc=None):
        _check_colour(colour)
        _check_unit(lunit=lunit)
        verts = [tuple(float(v) for v in p) for p in vertices]
        secs = []
        for s in sections:
            if isinstance(s, (int, float)):
                s = (s,)
            s = tuple(float(v) for v in s)
            if not 1 <= len(s) <= 4:
                raise ValueError(f"bad section {s}")
            secs.append(s + (0.0, 0.0, 1.0)[len(s) - 1:])
        if len(verts) < 3 or any(len(v) != 2 for v in verts) or len(secs) < 2:
            raise ValueError("xtru needs >= 3 (x, y) vertices and >= 2 sections")
        pts = [(xo + sf * x, yo + sf * y, z) for z, xo, yo, sf in secs for x, y in verts]
        lo, hi = _aabb(pts)
        return self._make("xtru", "Xtru", lo, hi, None, {}, material, lunit, name,
                          parent, position, rotation)

    def makeTetra(self, v1, v2, v3, v4, lunit="mm", material=None, colour=None, *,
                  name=None, parent=None, position=None, rotation=None,
                  doc=None):
        _check_colour(colour)
        _check_unit(lunit=lunit)
        vs = [tuple(float(c) for c in v) for v in (v1, v2, v3, v4)]
        if any(len(v) != 3 for v in vs):
            raise ValueError("each vertex must be (x, y, z)")
        lo, hi = _aabb(vs)
        return self._make("tetra", "Tetra", lo, hi, None, {}, material, lunit, name,
                          parent, position, rotation)

    def makeTessellated(self, vertices, facets, lunit="mm", material=None,
                        colour=None, *, name=None, parent=None, position=None,
                        rotation=None, doc=None):
        _check_colour(colour)
        _check_unit(lunit=lunit)
        verts = [tuple(float(c) for c in v) for v in vertices]
        if any(len(v) != 3 for v in verts):
            raise ValueError("each vertex must be (x, y, z)")
        for f in facets:
            f = tuple(int(i) for i in f)
            if len(f) not in (3, 4) or max(f) >= len(verts) or min(f) < 0:
                raise ValueError(f"bad facet {f}: need 3 or 4 valid indices")
        lo, hi = _aabb(verts)
        return self._make("tessellated", "Tessellated", lo, hi, None, {}, material,
                          lunit, name, parent, position, rotation)

    # -- booleans --------------------------------------------------------------
    def _boolean(self, op, base, tool, name, position, rotation, lunit):
        for o, role in ((base, "base"), (tool, "tool")):
            if not isinstance(o, Solid):
                raise ValueError(f"{role} must be a solid returned by a make* "
                                 "function or a previous boolean")
        bvol, tvol = base.volume, tool.volume
        if bvol is tvol:
            raise ValueError("base and tool are already in the same volume")
        for solid, vol in ((base, bvol), (tool, tvol)):
            if vol.solid is not solid:
                raise ValueError(f"'{solid.Label}' is not the top solid of "
                                 f"volume '{vol.name}'")
            if self._daughters(vol):
                raise ValueError(f"volume '{vol.name}' has daughter volumes; do "
                                 "booleans before adding daughters")
        if any(c.volume is tvol for c in self.copies):
            raise ValueError(f"tool volume '{tvol.name}' is used by copies; it "
                             "would be deleted")
        if name is not None:            # as GDMLDesign: a new, unused name
            self._new_name(name, name)
            self._names.discard(bvol.name)
            bvol.name = bvol.Label = name
        if position is None and rotation is None:
            tool_pl = self._global(bvol).inverse() * self._global(tvol) * tool.local
        else:
            tool_pl = base.local * placement(position, rotation, lunit)
        tool.local = tool_pl
        tool_box = _aabb(tool_pl.apply(c) for c in _corners(tool.lo, tool.hi))
        bbox = _aabb(base.local.apply(c) for c in _corners(base.lo, base.hi))
        if op == "union":
            lo = tuple(min(a, b) for a, b in zip(bbox[0], tool_box[0]))
            hi = tuple(max(a, b) for a, b in zip(bbox[1], tool_box[1]))
            cyl = None
        elif op == "subtraction":
            lo, hi, cyl = bbox[0], bbox[1], base.cyl
        else:
            lo = tuple(max(a, b) for a, b in zip(bbox[0], tool_box[0]))
            hi = tuple(min(a, b) for a, b in zip(bbox[1], tool_box[1]))
            if any(h <= lo_ for lo_, h in zip(lo, hi)):
                raise ValueError("intersection of base and tool is empty")
            cyl = base.cyl
        result = Solid(op, lo, hi, cyl, {"base": base, "tool": tool})
        result.Label = f"{bvol.name}_{op}"
        result.volume = bvol
        bvol.solid = result
        self.volumes.remove(tvol)
        self._names.discard(tvol.name)
        return result

    def makeSubtraction(self, base, tool, name=None, position=None, rotation=None,
                        lunit="mm"):
        return self._boolean("subtraction", base, tool, name, position, rotation, lunit)

    def makeUnion(self, base, tool, name=None, position=None, rotation=None,
                  lunit="mm"):
        return self._boolean("union", base, tool, name, position, rotation, lunit)

    def makeIntersection(self, base, tool, name=None, position=None, rotation=None,
                         lunit="mm"):
        return self._boolean("intersection", base, tool, name, position, rotation,
                             lunit)

    # -- structure ---------------------------------------------------------------
    def makeAssembly(self, name, parent=None, position=None, rotation=None,
                     lunit="mm", doc=None):
        parent_vol = self._parent(parent)
        place = placement(position, rotation, lunit)
        name = self._new_name(name, name)
        vol = Volume("assembly", name, parent_vol, place)
        self.volumes.append(vol)
        return vol

    def placeCopy(self, volume, parent=None, position=None, rotation=None,
                  lunit="mm", name=None, copynumber=None):
        if isinstance(volume, Copy):
            volume = volume.volume
        vol = self.getVolume(volume)
        if vol.kind == "world":
            raise ValueError("cannot copy the world volume")
        parent_vol = self._parent(parent)
        p = parent_vol
        while p is not None:
            if p is vol:
                raise ValueError("cannot place a volume inside itself")
            p = p.parent
        place = placement(position, rotation, lunit)
        if name is None:
            i = 1
            while f"{vol.name}_copy{i}" in self._names:
                i += 1
            name = f"{vol.name}_copy{i}"
        name = self._new_name(name, name)
        c = Copy(name, vol, parent_vol, place, copynumber)
        self.copies.append(c)
        return c

    def setSensitive(self, volume, detName):
        vol = self.getVolume(volume)
        vol.sensdet = str(detName)
        return vol

    def removeVolume(self, volume, force=False):
        if isinstance(volume, Copy):
            self.copies.remove(volume)
            self._names.discard(volume.name)
            return
        vol = self.getVolume(volume)
        if vol is self.world:
            raise ValueError("cannot remove the world volume")
        links = [c for c in self.copies if c.volume is vol]
        if links and not force:
            raise ValueError(f"'{vol.name}' is used by copies "
                             f"{[c.name for c in links]}; pass force=True to "
                             "remove them")

        def inside(v):
            while v is not None:
                if v is vol:
                    return True
                v = v.parent
            return False

        gone = [v for v in self.volumes if inside(v)]
        for c in list(self.copies):
            if c.volume in gone or inside(c.parent):
                self.copies.remove(c)
                self._names.discard(c.name)
        for v in gone:
            self.volumes.remove(v)
            self._names.discard(v.name)

    def getVolume(self, obj):
        if isinstance(obj, Volume):
            return obj
        if isinstance(obj, Solid):
            if obj.volume is None:
                raise ValueError(f"{obj.Label} is not inside a GDML volume")
            return obj.volume
        if isinstance(obj, Copy):   # as in GDMLDesign: the copy's mother
            return obj.parent
        raise ValueError(f"{obj!r} is not a volume, solid or copy")

    def getSolid(self, volume):
        return self.getVolume(volume).solid

    # -- materials ---------------------------------------------------------------
    def listMaterials(self, pattern=None, doc=None):
        import fnmatch
        names = sorted(set(self._materials) | self._used)
        if pattern:
            p = pattern.lower()
            if any(c in p for c in "*?["):
                names = [n for n in names if fnmatch.fnmatch(n.lower(), p)]
            else:
                names = [n for n in names if p in n.lower()]
        return names

    def addMaterial(self, name, density, formula=None, mixture=None, doc=None):
        if not isinstance(name, str) or not _NAME_RE.match(name):
            raise ValueError(f"Invalid name {name!r}")
        if (formula is None) == (mixture is None):
            raise ValueError("give exactly one of formula=... or mixture=...")
        if name in self._materials:
            raise ValueError(f"'{name}' already exists")
        self._materials[name] = {"density": density, "formula": formula,
                                 "mixture": mixture}
        return name

    def assignMaterial(self, obj, material):
        vol = self.getVolume(obj)
        vol.material = self._material(material)
        return vol

    # -- optical properties (GDMLDesign 2.2.17) ----------------------------------
    def addMatrix(self, name, values, coldim=None, doc=None):
        if not isinstance(name, str) or not _NAME_RE.match(name):
            raise ValueError(f"Invalid name {name!r}")
        if name in self._names or name in self.matrices:
            raise ValueError(f"'{name}' is already used")
        if isinstance(values, (list, tuple)):
            if values and all(isinstance(r, (list, tuple)) for r in values):
                if coldim is not None and any(len(r) != coldim for r in values):
                    raise ValueError(f"every row needs {coldim} values")
                ncol = len(values[0])
                if any(len(r) != ncol for r in values):
                    raise ValueError("every row needs the same number of values")
                rows = [[_cell_text(v) for v in r] for r in values]
            else:
                ncol = int(coldim or 1)
                flat = [_cell_text(v) for v in values]
                if not flat or len(flat) % ncol:
                    raise ValueError(f"{len(flat)} values do not fill rows of {ncol}")
                rows = [flat[i:i + ncol] for i in range(0, len(flat), ncol)]
        else:
            ncol, rows = 1, [[_cell_text(values)]]
        if coldim is not None and int(coldim) != ncol:
            raise ValueError(f"coldim {coldim} does not match rows of {ncol}")
        if ncol == 2 and len(rows) > 1:
            try:
                energies = [float(r[0].split("*")[0]) for r in rows]
            except ValueError:
                energies = None
            if energies and any(b <= a for a, b in zip(energies, energies[1:])):
                raise ValueError("photon energies must increase down the table")
        m = Matrix(name, ncol, rows)
        self.matrices[name] = m
        self._names.add(name)
        return m

    def _matrix(self, matrix):
        label = matrix if isinstance(matrix, str) else matrix.Label
        if label not in self.matrices:
            raise ValueError(f"no matrix '{label}': define it with addMatrix()")
        return self.matrices[label]

    def _check_property(self, propName, matrix, custom):
        m = self._matrix(matrix)
        rows = len(m.rows)
        if propName in VECTOR_PROPERTIES:
            if m.coldim != 2 or rows < 2:
                raise ValueError(f"{propName} is a table: its matrix needs 2 columns "
                                 f"and at least 2 rows, '{m.Label}' has "
                                 f"{m.coldim} x {rows}")
        elif propName in CONST_PROPERTIES:
            if m.coldim != 1 or rows != 1:
                raise ValueError(f"{propName} is a constant: its matrix needs one "
                                 f"value, '{m.Label}' has {m.coldim} x {rows}")
        elif not custom:
            raise ValueError(f"'{propName}' is not a Geant4 material property "
                             "(custom=True to use it anyway)")
        return m

    def setMaterialProperty(self, material, propName, matrix, custom=False, doc=None):
        material = self._material(material)
        m = self._check_property(propName, matrix, custom)
        self.material_properties.setdefault(material, {})[propName] = m.Label
        return material

    def makeOpticalSurface(self, name, model="glisur", finish="polished",
                           type="dielectric_dielectric", value=1.0,
                           properties=None, doc=None):
        if not isinstance(name, str) or not _NAME_RE.match(name):
            raise ValueError(f"Invalid name {name!r}")
        if name in self._names:
            raise ValueError(f"'{name}' is already used")
        for v, choices, what in ((model, SURFACE_MODELS, "model"),
                                 (finish, SURFACE_FINISHES, "finish"),
                                 (type, SURFACE_TYPES, "type")):
            if v not in choices:
                raise ValueError(f"{what} '{v}' not one of {list(choices)}")
        props = {p: self._check_property(p, m, False).Label
                 for p, m in dict(properties or {}).items()}
        surf = OpticalSurface(name, model, finish, type, float(value), props)
        self.optical_surfaces[name] = surf
        self._names.add(name)
        return surf

    def _surface(self, surface):
        label = surface if isinstance(surface, str) else surface.Label
        if label not in self.optical_surfaces:
            raise ValueError(f"no optical surface '{label}': make it with "
                             "makeOpticalSurface()")
        return label

    def setSkinSurface(self, volume, surface):
        vol = self.getVolume(volume)
        self.skin_surfaces[vol.name] = self._surface(surface)
        return vol

    def setBorderSurface(self, name, surface, pv1, pv2, checkCommonFaces=False):
        placements = []
        for pv in (pv1, pv2):
            if not isinstance(pv, Copy):
                pv = self.getVolume(pv)
                if pv is self.world:
                    raise ValueError("the world volume has no placement")
            placements.append(pv)
        if placements[0] is placements[1]:
            raise ValueError("pv1 and pv2 must be different placements")
        if not isinstance(name, str) or not _NAME_RE.match(name):
            raise ValueError(f"Invalid name {name!r}")
        if name in self._names:
            raise ValueError(f"'{name}' is already used")
        label = self._surface(surface)
        self.border_surfaces[name] = (label, placements[0], placements[1],
                                      bool(checkCommonFaces))
        self._names.add(name)
        return name

    # -- inspection / output -----------------------------------------------------
    def describe(self, obj):
        if isinstance(obj, Copy):
            return {"kind": "copy", "name": obj.name, "of": obj.volume.name,
                    "copynumber": obj.copynumber, "position": obj.placement.t}
        vol = self.getVolume(obj)
        d = {"kind": vol.kind, "name": vol.name, "material": vol.material,
             "position": vol.placement.t}
        if vol.solid is not None:
            d.update(solid=vol.solid.kind, bbox=(vol.solid.lo, vol.solid.hi))
        if vol.sensdet:
            d["sensdet"] = vol.sensdet
        return d

    def designTree(self, doc=None):
        lines = []

        def walk(v, depth):
            sd = f" SensDet={v.sensdet}" if v.sensdet else ""
            kind = v.solid.kind if v.solid is not None else v.kind
            lines.append(f"{'  ' * depth}{v.name} [{kind}, {v.material}]{sd}")
            for d in self._daughters(v):
                if isinstance(d, Copy):
                    lines.append(f"{'  ' * (depth + 1)}{d.name} -> {d.volume.name} "
                                 f"copy {d.copynumber}")
                else:
                    walk(d, depth + 1)

        walk(self.world, 0)
        return "\n".join(lines)

    def exportGDML(self, filepath, doc=None, fit=True):
        if not str(filepath).lower().endswith(".gdml"):
            raise ValueError("filepath must end with .gdml")
        if fit:
            self.fitWorld(margin=1.1, growOnly=True)
        return str(filepath)

    def apiSummary(self):
        import inspect
        return "\n".join(f"{n}{inspect.signature(getattr(self, n))}" for n in API)


def _trap_vertices(z, theta, phi, x1, x2, x3, x4, y1, y2, alpha):
    """The 8 vertices of a GDML trap (full lengths, angles in degrees)."""
    tt = math.tan(math.radians(theta))
    ta = math.tan(math.radians(alpha))
    cp, sp = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    pts = []
    for zs, dy, dxlo, dxhi in ((-z / 2, y1 / 2, x1 / 2, x2 / 2),
                               (z / 2, y2 / 2, x3 / 2, x4 / 2)):
        cx, cy = zs * tt * cp, zs * tt * sp
        for y, dx in ((-dy, dxlo), (dy, dxhi)):
            for sx in (-1, 1):
                pts.append((cx + y * ta + sx * dx, cy + y, zs))
    return pts


def _polyhedra(n, planes, phi0, dphi, tangent=True):
    """Box and cylindrical bound of a polyhedra; planes (rmin, rmax, z)."""
    half = math.radians(dphi) / (2 * n)
    k = 1.0 / math.cos(half) if tangent else 1.0
    angles = [phi0 + i * dphi / n for i in range(n + 1)]
    pts = []
    for rmin, rmax, z in planes:
        for a in angles:
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            pts.append((rmax * k * c, rmax * k * s, z))
            pts.append((rmin * k * c, rmin * k * s, z))
    if dphi < 360.0 - _ANG_EPS and min(p[0] for p in planes) == 0:
        pts += [(0.0, 0.0, z) for _, _, z in planes]
    lo, hi = _aabb(pts)
    # radii: tangent distances are the smallest radius of a side, corners
    # the largest
    inner = 1.0 if tangent else math.cos(half)
    cyl = (min(p[0] for p in planes) * inner, max(p[1] for p in planes) * k, phi0,
           min(dphi, 360.0))
    return lo, hi, cyl


class Matrix:
    def __init__(self, name, coldim, rows):
        self.Label, self.coldim, self.rows = name, coldim, rows


class OpticalSurface:
    def __init__(self, name, model, finish, type_, value, properties):
        self.Label, self.model, self.finish = name, model, finish
        self.type, self.value, self.properties = type_, value, properties


def _cell_text(v):
    if isinstance(v, bool):
        raise ValueError("matrix values must be numbers or expressions")
    if isinstance(v, (int, float)):
        return repr(float(v))
    v = str(v).strip()
    if not v or v.startswith("=") or any(c.isspace() for c in v):
        raise ValueError(f"bad matrix value {v!r}: a number or an expression "
                         "without spaces such as '2.0*eV' or '10000/MeV'")
    return v


# As GDMLDesign 2.2.17 (from Geant4 11.4's G4MaterialPropertiesIndex.hh and
# G4OpticalSurface)
VECTOR_PROPERTIES = frozenset("""
    RINDEX REFLECTIVITY REALRINDEX IMAGINARYRINDEX EFFICIENCY TRANSMITTANCE
    SPECULARLOBECONSTANT SPECULARSPIKECONSTANT BACKSCATTERCONSTANT GROUPVEL
    MIEHG RAYLEIGH WLSCOMPONENT WLSABSLENGTH WLSCOMPONENT2 WLSABSLENGTH2
    ABSLENGTH PROTONSCINTILLATIONYIELD DEUTERONSCINTILLATIONYIELD
    TRITONSCINTILLATIONYIELD ALPHASCINTILLATIONYIELD IONSCINTILLATIONYIELD
    ELECTRONSCINTILLATIONYIELD SCINTILLATIONCOMPONENT1 SCINTILLATIONCOMPONENT2
    SCINTILLATIONCOMPONENT3 COATEDRINDEX""".split())
CONST_PROPERTIES = frozenset("""
    SURFACEROUGHNESS ISOTHERMAL_COMPRESSIBILITY RS_SCALE_FACTOR
    WLSMEANNUMBERPHOTONS WLSTIMECONSTANT WLSMEANNUMBERPHOTONS2 WLSTIMECONSTANT2
    MIEHG_FORWARD MIEHG_BACKWARD MIEHG_FORWARD_RATIO SCINTILLATIONYIELD
    RESOLUTIONSCALE FERMIPOT DIFFUSION SPINFLIP LOSS LOSSCS ABSCS SCATCS
    MR_NBTHETA MR_NBE MR_RRMS MR_CORRLEN MR_THETAMIN MR_THETAMAX MR_EMIN
    MR_EMAX MR_ANGNOTHETA MR_ANGNOPHI MR_ANGCUT SCINTILLATIONTIMECONSTANT1
    SCINTILLATIONTIMECONSTANT2 SCINTILLATIONTIMECONSTANT3 SCINTILLATIONRISETIME1
    SCINTILLATIONRISETIME2 SCINTILLATIONRISETIME3 SCINTILLATIONYIELD1
    SCINTILLATIONYIELD2 SCINTILLATIONYIELD3 COATEDTHICKNESS
    COATEDFRUSTRATEDTRANSMISSION""".split()) | frozenset(
    f"{p}SCINTILLATION{q}{i}"
    for p in ("PROTON", "DEUTERON", "TRITON", "ALPHA", "ION", "ELECTRON")
    for q in ("YIELD", "TIMECONSTANT") for i in (1, 2, 3))
SURFACE_MODELS = ("glisur", "unified", "LUT", "DAVIS", "dichroic")
SURFACE_TYPES = ("dielectric_metal", "dielectric_dielectric", "dielectric_LUT",
                 "dielectric_LUTDAVIS", "dielectric_dichroic", "firsov",
                 "x_ray", "coated")
SURFACE_FINISHES = (
    "polished", "polishedfrontpainted", "polishedbackpainted",
    "ground", "groundfrontpainted", "groundbackpainted",
    "polishedlumirrorair", "polishedlumirrorglue", "polishedair",
    "polishedteflonair", "polishedtioair", "polishedtyvekair",
    "polishedvm2000air", "polishedvm2000glue",
    "etchedlumirrorair", "etchedlumirrorglue", "etchedair", "etchedteflonair",
    "etchedtioair", "etchedtyvekair", "etchedvm2000air", "etchedvm2000glue",
    "groundlumirrorair", "groundlumirrorglue", "groundair", "groundteflonair",
    "groundtioair", "groundtyvekair", "groundvm2000air", "groundvm2000glue",
    "Rough_LUT", "RoughTeflon_LUT", "RoughESR_LUT", "RoughESRGrease_LUT",
    "Polished_LUT", "PolishedTeflon_LUT", "PolishedESR_LUT",
    "PolishedESRGrease_LUT", "Detector_LUT")


# The public functions of GDMLDesign (GDML workbench 2.2.17, __all__)
API = [
    "newDocument", "getWorld", "setWorldSize", "fitWorld",
    "makeArb8", "makeBox", "makeCone", "makeCutTube", "makeElCone",
    "makeEllipsoid", "makeElTube", "makeGenericPolycone",
    "makeGenericPolyhedra", "makeHype", "makeOrb", "makePara",
    "makeParaboloid", "makePolycone", "makePolyhedra", "makeSphere",
    "makeTessellated", "makeTetra", "makeTorus", "makeTrap", "makeTrd",
    "makeTube", "makeTwistedBox", "makeTwistedTrap", "makeTwistedTrd",
    "makeTwistedTubs", "makeXtru",
    "makeSubtraction", "makeUnion", "makeIntersection",
    "makeAssembly", "placeCopy", "removeVolume", "setSensitive",
    "getVolume", "getSolid",
    "listMaterials", "addMaterial", "assignMaterial",
    "addMatrix", "setMaterialProperty", "makeOpticalSurface",
    "setSkinSurface", "setBorderSurface",
    "describe", "designTree", "exportGDML", "apiSummary",
]
