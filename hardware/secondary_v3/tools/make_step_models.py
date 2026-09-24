#!/usr/bin/env python3
"""Write simple box-solid STEP models for parts that have no usable KiCad 3D model.

Each model is a set of axis-aligned coloured boxes in footprint coordinates
(x right, y down on the PCB, z up from the board top; units mm). The shapes
follow the footprint fab outlines and the manufacturer drawings closely enough
for clearance, plug-access and orientation checks. They are not detailed
mechanical models; swap in a manufacturer STEP when one is available.

Output: ../IOBC_V3.3dshapes/<name>.step and <name>.wrl (the footprints reference the .wrl;
STEP export with --subst-models uses the .step of the same name).
"""

from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "IOBC_V3.3dshapes"

BLACK = (0.10, 0.10, 0.10)
YELLOW = (0.95, 0.75, 0.10)
RED = (0.75, 0.10, 0.10)
GOLD = (0.85, 0.70, 0.35)
TIN = (0.80, 0.80, 0.82)
BLUE = (0.15, 0.30, 0.70)


class Step:
    def __init__(self):
        self.lines = []
        self.n = 0

    def add(self, text):
        self.n += 1
        self.lines.append(f"#{self.n}={text};")
        return f"#{self.n}"

    def point(self, p):
        return self.add("CARTESIAN_POINT('',(%s))" % ",".join(f"{v:.4f}" for v in p))

    def direction(self, d):
        return self.add("DIRECTION('',(%s))" % ",".join(f"{v:.4f}" for v in d))

    def box(self, lo, hi):
        """Return a MANIFOLD_SOLID_BREP for the box lo..hi (y given PCB-down, converted to STEP y-up)."""
        (x0, y0, z0), (x1, y1, z1) = lo, hi
        # KiCad footprint y points down; 3D model y points up.
        y0, y1 = -y1, -y0
        xs, ys, zs = (x0, x1), (y0, y1), (z0, z1)
        corners = {}
        verts = {}
        for i in (0, 1):
            for j in (0, 1):
                for k in (0, 1):
                    c = (xs[i], ys[j], zs[k])
                    corners[(i, j, k)] = c
                    verts[(i, j, k)] = self.add(f"VERTEX_POINT('',{self.point(c)})")
        edges = {}

        def edge(a, b):
            key = (a, b) if a < b else (b, a)
            if key not in edges:
                pa, pb = corners[key[0]], corners[key[1]]
                d = [pb[t] - pa[t] for t in range(3)]
                length = max(abs(v) for v in d)
                unit = [v / length for v in d]
                line = self.add(
                    f"LINE('',{self.point(pa)},VECTOR('',{self.direction(unit)},{length:.4f}))"
                )
                edges[key] = self.add(f"EDGE_CURVE('',{verts[key[0]]},{verts[key[1]]},{line},.T.)")
            return edges[key], (a, b) == key

        faces = []
        # (axis, side): face corners ordered counter-clockwise seen from outside
        for axis in range(3):
            for side in (0, 1):
                u, v = [a for a in range(3) if a != axis]
                ring = [(0, 0), (1, 0), (1, 1), (0, 1)]
                keys = []
                for a, b in ring:
                    idx = [0, 0, 0]
                    idx[axis] = side
                    idx[u] = a
                    idx[v] = b
                    keys.append(tuple(idx))
                # orientation: normal of (k1-k0) x (k3-k0) must point outward
                p = [corners[k] for k in keys]
                e1 = [p[1][t] - p[0][t] for t in range(3)]
                e2 = [p[3][t] - p[0][t] for t in range(3)]
                nrm = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]]
                outward = 1 if side == 1 else -1
                if nrm[axis] * outward < 0:
                    keys = [keys[0], keys[3], keys[2], keys[1]]
                oes = []
                for s in range(4):
                    e, fwd = edge(keys[s], keys[(s + 1) % 4])
                    oes.append(self.add(f"ORIENTED_EDGE('',*,*,{e},{'.T.' if fwd else '.F.'})"))
                loop = self.add(f"EDGE_LOOP('',({','.join(oes)}))")
                bound = self.add(f"FACE_OUTER_BOUND('',{loop},.T.)")
                normal = [0.0, 0.0, 0.0]
                normal[axis] = float(outward)
                ref = [0.0, 0.0, 0.0]
                ref[u] = 1.0
                plane = self.add(
                    f"PLANE('',AXIS2_PLACEMENT_3D('',{self.point(corners[keys[0]])},"
                    f"{self.direction(normal)},{self.direction(ref)}))"
                )
                faces.append(self.add(f"ADVANCED_FACE('',({bound}),{plane},.T.)"))
        shell = self.add(f"CLOSED_SHELL('',({','.join(faces)}))")
        return self.add(f"MANIFOLD_SOLID_BREP('',{shell})")


def write_model(name, boxes):
    s = Step()
    ctx = s.add("APPLICATION_CONTEXT('core data for automotive mechanical design processes')")
    s.add(f"APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,{ctx})")
    pctx = s.add(f"PRODUCT_CONTEXT('',{ctx},'mechanical')")
    prod = s.add(f"PRODUCT('{name}','{name}','',({pctx}))")
    pdc = s.add(f"PRODUCT_DEFINITION_CONTEXT('part definition',{ctx},'design')")
    pdf = s.add(f"PRODUCT_DEFINITION_FORMATION('','',{prod})")
    pd = s.add(f"PRODUCT_DEFINITION('design','',{pdf},{pdc})")
    pds = s.add(f"PRODUCT_DEFINITION_SHAPE('','',{pd})")
    lu = s.add("(LENGTH_UNIT()NAMED_UNIT(*)SI_UNIT(.MILLI.,.METRE.))")
    au = s.add("(NAMED_UNIT(*)PLANE_ANGLE_UNIT()SI_UNIT($,.RADIAN.))")
    su = s.add("(NAMED_UNIT(*)SI_UNIT($,.STERADIAN.)SOLID_ANGLE_UNIT())")
    unc = s.add(f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-07),{lu},'distance_accuracy_value','')")
    gctx = s.add(
        f"(GEOMETRIC_REPRESENTATION_CONTEXT(3)GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT(({unc}))"
        f"GLOBAL_UNIT_ASSIGNED_CONTEXT(({lu},{au},{su}))REPRESENTATION_CONTEXT('',''))"
    )
    origin = s.add(
        f"AXIS2_PLACEMENT_3D('',{s.point((0, 0, 0))},{s.direction((0, 0, 1))},{s.direction((1, 0, 0))})"
    )
    solids, styled = [], []
    colours = {}
    for lo, hi, rgb in boxes:
        solid = s.box(lo, hi)
        solids.append(solid)
        if rgb not in colours:
            c = s.add("COLOUR_RGB('',%.3f,%.3f,%.3f)" % rgb)
            fill = s.add(f"FILL_AREA_STYLE('',(FILL_AREA_STYLE_COLOUR('',{c})))")
            side = s.add(f"SURFACE_SIDE_STYLE('',(SURFACE_STYLE_FILL_AREA({fill})))")
            colours[rgb] = s.add(f"PRESENTATION_STYLE_ASSIGNMENT((SURFACE_STYLE_USAGE(.BOTH.,{side})))")
        styled.append(s.add(f"STYLED_ITEM('color',({colours[rgb]}),{solid})"))
    rep = s.add(f"ADVANCED_BREP_SHAPE_REPRESENTATION('{name}',({origin},{','.join(solids)}),{gctx})")
    s.add(f"SHAPE_DEFINITION_REPRESENTATION({pds},{rep})")
    s.add(f"MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',({','.join(styled)}),{gctx})")
    text = "\n".join(
        [
            "ISO-10303-21;",
            "HEADER;",
            f"FILE_DESCRIPTION(('IOBC simplified model {name}'),'2;1');",
            f"FILE_NAME('{name}.step','2026-09-24T00:00:00',('IOBC'),(''),'make_step_models.py','','');",
            "FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));",
            "ENDSEC;",
            "DATA;",
            *s.lines,
            "ENDSEC;",
            "END-ISO-10303-21;",
            "",
        ]
    )
    OUT.mkdir(exist_ok=True)
    (OUT / f"{name}.step").write_text(text)
    print(f"wrote {name}.step ({len(boxes)} boxes)")


def write_vrml(name, boxes):
    """Same boxes as a VRML 2.0 file for the KiCad 3D viewer (1 VRML unit = 2.54 mm).

    The footprints reference the .wrl; STEP export with --subst-models picks up the
    .step of the same name.
    """
    k = 1 / 2.54
    shapes = []
    for (x0, y0, z0), (x1, y1, z1), rgb in boxes:
        ya, yb = -y1, -y0  # footprint y points down, VRML y points up
        v = [(x, y, z) for z in (z0, z1) for y in (ya, yb) for x in (x0, x1)]
        pts = ", ".join(f"{a * k:.4f} {b * k:.4f} {c * k:.4f}" for a, b, c in v)
        faces = "0 2 3 1 -1, 4 5 7 6 -1, 0 1 5 4 -1, 2 6 7 3 -1, 0 4 6 2 -1, 1 3 7 5 -1"
        shapes.append(
            "Shape { appearance Appearance { material Material { diffuseColor %.3f %.3f %.3f "
            "specularColor 0.2 0.2 0.2 shininess 0.3 } }\n"
            "  geometry IndexedFaceSet { solid FALSE coord Coordinate { point [ %s ] } coordIndex [ %s ] } }"
            % (*rgb, pts, faces)
        )
    OUT.mkdir(exist_ok=True)
    (OUT / f"{name}.wrl").write_text("#VRML V2.0 utf8\n# IOBC simplified model %s\n%s\n" % (name, "\n".join(shapes)))


def pin(x, y, w, below=3.5, above=0.5, rgb=TIN):
    return ((x - w / 2, y - w / 2, -below), (x + w / 2, y + w / 2, above), rgb)


def models():
    out = {}

    # TRACO TSR 1WI, vertical SIP: 12.1 x 8.6 x 17.5 mm, pins 4.1 mm long.
    # Footprint body outline x -3.51..8.59, y -3.2..5.4; pin row at y = 0.
    out["TRACO_TSR1WI_Vertical"] = [
        ((-3.51, -3.2, 0.5), (8.59, 5.4, 17.5), BLACK),
        *[pin(x, 0, 0.6, below=4.1 - 0.5) for x in (0, 2.54, 5.08)],
        *[pin(x, 1.1, 0.5, below=4.1 - 0.5) for x in (-3.21, 8.29)],
    ]
    # Amass horizontal connectors (KiCad Connector_AMASS footprints; no KiCad model is
    # installed for these). Outlines follow the footprint F.Fab lines, heights are
    # approximate. Tail length: XT90PW-M and XT60PW-F 3.0 mm (to be confirmed on the
    # parts), XT30PW-F20 and MR30PW-F20 2.0 mm (F20 = 2 mm tail). A red block on top
    # marks the + pin (pad 2); on the MR30 it marks pin 1.
    def legs(xs, w, tail, reach, h=1.0):
        """Pins from the pad row (y = 0) down through the board, with a leg back to the housing."""
        out = []
        for x in xs:
            out.append(pin(x, 0, w, below=tail, above=h))
            if reach:
                out.append(((x - w / 2, -reach, 0.0), (x + w / 2, w / 2, h), GOLD))
        return out

    out["AMASS_XT90PW-M_1x02_P10.90mm_Horizontal"] = [
        ((-4.95, -24.6, 0.0), (15.85, -1.59, 11.0), YELLOW),
        ((-0.85, -1.59, 0.0), (11.75, 2.51, 11.0), YELLOW),
        *legs((0.0, 10.9), 3.4, 3.0, 0),
        *[((x - 0.3, -10.1, -3.0), (x + 0.3, -8.7, 0.0), TIN) for x in (-4.0, 14.9)],
        ((9.4, -4.0, 11.0), (12.4, -2.0, 11.3), RED),
    ]
    out["AMASS_XT60PW-F_1x02_P7.20mm_Horizontal"] = [
        ((-11.35, -7.65, 0.0), (4.15, -2.15, 8.2), YELLOW),
        ((-9.35, -2.15, 0.0), (2.15, 1.85, 8.2), YELLOW),
        ((-10.5, -15.35, 0.3), (3.3, -7.65, 7.9), YELLOW),
        *legs((0.0, -7.2), 2.4, 3.0, 0),
        *[((x - 0.3, -6.85, -3.0), (x + 0.3, -5.15, 0.0), TIN) for x in (-10.35, 3.15)],
        ((-8.2, -4.0, 8.2), (-6.2, -2.5, 8.4), RED),
    ]
    out["AMASS_XT30PW-F_1x02_P2.50mm_Horizontal"] = [
        ((-3.15, -6.0, 0.0), (8.15, -4.0, 5.2), YELLOW),
        ((-2.45, -8.05, 0.0), (7.45, -6.0, 5.2), YELLOW),
        ((-1.92, -14.05, 0.2), (6.92, -8.05, 5.0), YELLOW),
        *legs((0.0, 5.0), 1.5, 2.0, 4.0),
        *[pin(x, -5.0, 0.8, below=2.0, above=0.0) for x in (-3.0, 8.0)],
        ((4.0, -5.8, 5.2), (6.0, -4.2, 5.4), RED),
    ]
    out["AMASS_MR30PW-FB_1x03_P3.50mm_Horizontal"] = [
        ((-10.2, -6.0, 0.0), (3.2, -4.0, 5.6), YELLOW),
        ((-9.25, -8.05, 0.0), (2.25, -6.0, 5.6), YELLOW),
        ((-8.65, -14.15, 0.2), (1.65, -8.05, 5.4), YELLOW),
        *legs((0.0, -3.5, -7.0), 1.5, 2.0, 4.0),
        *[pin(x, -5.0, 0.8, below=2.0, above=0.0) for x in (-10.0, 3.0)],
        ((-0.8, -5.8, 5.6), (0.8, -4.2, 5.8), RED),
    ]
    return out


if __name__ == "__main__":
    for name, boxes in models().items():
        write_model(name, boxes)
        write_vrml(name, boxes)
