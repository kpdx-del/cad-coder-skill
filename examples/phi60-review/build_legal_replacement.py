"""Synthetic phi60 bore longitudinal-section detail, not a historical original."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
from sketch_helpers import new_doc, dim_linear, datum_symbol


def build():
    doc = new_doc()
    msp = doc.modelspace()
    # Two bore walls and a horizontal axis: the supplied diameter is 60 mm.
    for y in (-30, 30):
        msp.add_line((0, y), (65, y), dxfattribs={'layer': 'OUTLINE'})
    msp.add_line((-5, 0), (70, 0), dxfattribs={'layer': 'CENTER'})
    dim = dim_linear(msp, (0, -30), (0, 30), 18, angle=90,
                     text='%%c<>', suppress_arrow=2)
    # End 1 = lower (-30), ordinary arrow. End 2 = upper (+30), datum B.
    datum_symbol(msp, (-18, 30), 'B', side='above')
    return doc, dim.dimension.dxf.handle


def check_replacement(msp):
    """Case-specific saved-geometry check, not a general datum validator."""
    from ezdxf.math import Vec3
    triangles = [s for s in msp.query('SOLID')
                 if s.dxf.vtx0.isclose(Vec3(-20.45, 30, 0)) and
                 s.dxf.vtx1.isclose(Vec3(-15.55, 30, 0)) and
                 s.dxf.vtx2.isclose(Vec3(-18, 34.2, 0))]
    stems = [line for line in msp.query('LINE')
             if line.dxf.start.isclose(Vec3(-18, 34.2, 0)) and
             line.dxf.end.isclose(Vec3(-18, 38.4, 0))]
    labels = [t for t in msp.query('TEXT') if t.dxf.text == 'B']
    return bool(triangles and stems and labels)


if __name__ == '__main__':
    doc, handle = build()
    doc.saveas(Path(__file__).with_name('legal-replacement.dxf'))
    Path(__file__).with_name('legal-required-arrows.json').write_text(
        __import__('json').dumps({handle: [1]}), encoding='utf-8')
