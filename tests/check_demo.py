"""Read the final teaching DXF without importing the builder or its validators."""
from collections import Counter
import sys

import ezdxf


# Independent drawing brief (mm). Left end at x=125, axis at y=210, overall
# length 125, journals 40 and 35 long, diameters 30/40/25, slots 8x4 and 6x3.
SHOULDERS = {(165, 195, 225), (215, 197.5, 222.5)}
DIMENSIONS = [(0, 40), (0, 35), (0, 125), (90, 30), (90, 40), (90, 25),
              (0, 8), (90, 26), (0, 6), (90, 22)]


def visible(doc, entity, parent_layer="0"):
    name = entity.dxf.layer
    layer = doc.layers.get(parent_layer if name == "0" else name)
    return not (entity.dxf.invisible or layer.is_off() or layer.is_frozen())


def missing_shoulders(doc):
    edges = set()
    for line in doc.modelspace().query('LINE[layer=="0"]'):
        a, b = line.dxf.start, line.dxf.end
        if a.x == b.x and visible(doc, line):
            edges.add((a.x, min(a.y, b.y), max(a.y, b.y)))
    return SHOULDERS - edges


def xy(point):
    return round(point.x, 6), round(point.y, 6)


def check_demo(doc):
    if missing := missing_shoulders(doc):
        raise ValueError(f"Missing shoulder projections: {missing}")
    msp = doc.modelspace()
    dims = [e for e in msp.query("DIMENSION") if visible(doc, e)]
    sizes = Counter((e.dxf.angle, round(e.get_measurement(), 6)) for e in dims)
    if sizes != Counter(DIMENSIONS):
        raise ValueError(f"Unexpected visible dimensions: {sizes}")
    # Only the lower end of Ø30 is replaced by a datum triangle.
    if not any(visible(doc, e) and {xy(e.dxf.vtx0), xy(e.dxf.vtx1)} == {(97.55, 195), (102.45, 195)}
               and xy(e.dxf.vtx2) == (100, 190.8) for e in msp.query("SOLID")):
        raise ValueError("Missing datum triangle at Ø30")
    for dim in dims:
        vertical = dim.dxf.angle == 90
        base = dim.dxf.defpoint
        ends = (dim.dxf.defpoint2, dim.dxf.defpoint3)
        tips = [(base.x, p.y) if vertical else (p.x, base.y) for p in ends]
        if vertical and abs(dim.get_measurement() - 30) < 1e-8:
            tips.remove((100, 195))
        actual = []
        for arrow in doc.blocks[dim.dxf.geometry].query('INSERT[name=="_CLOSEDFILLED"]'):
            if not visible(doc, arrow, dim.dxf.layer):
                continue
            layer = arrow.dxf.layer if arrow.dxf.layer != "0" else dim.dxf.layer
            for face in arrow.virtual_entities():
                if face.dxftype() == "SOLID" and visible(doc, face, layer):
                    actual.append(xy(face.dxf.vtx1))
        if Counter(actual) != Counter((round(x, 6), round(y, 6)) for x, y in tips):
            raise ValueError(f"Wrong arrow tips for {dim.get_measurement()} mm: {actual}")


if __name__ == "__main__":
    check_demo(ezdxf.readfile(sys.argv[1]))
    print("DXF checked: 2 shoulders, 10 dimensions, 19 arrow tips and 1 datum triangle")
