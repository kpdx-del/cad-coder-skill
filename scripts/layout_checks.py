"""Checks needing explicit feature/layout intent; never infer manufacturing data."""
import math

from ezdxf.math import Vec2
from ezdxf.tools.text import MTextParser, TokenType
from drawing_checks import issue

EPS = 1e-6


def _visible(entity, inherited_layer=None):
    if entity.dxf.get("invisible", 0):
        return False
    name = entity.dxf.layer
    if name == "0" and inherited_layer is not None:
        name = inherited_layer
    layer = entity.doc.layers.get(name)
    return not layer.is_off() and not layer.is_frozen()


def audit_nested_dimension_order(msp, handles):
    """Warn when nested linear dimensions sharing an origin put the shorter outside.

    Callers select one view's dimension handles. Opposite sides, disjoint spans,
    equal spans and unlike directions are ignored. This is a layout warning,
    not a blanket prohibition of every dimension/witness-line intersection.
    """
    dims = []
    for handle in handles:
        dim = msp.doc.entitydb[handle]
        if dim.dxftype() != "DIMENSION" or dim.dxf.dimtype & 7 != 0:
            raise ValueError("Order check requires native linear DIMENSION handles")
        angle = dim.dxf.angle % 180
        u = Vec2.from_deg_angle(angle)
        normal = Vec2(-u.y, u.x)
        p, q = Vec2(dim.dxf.defpoint2), Vec2(dim.dxf.defpoint3)
        lo, hi = sorted((p.dot(u), q.dot(u)))
        low, high = sorted((p.dot(normal), q.dot(normal)))
        base = Vec2(dim.dxf.defpoint).dot(normal)
        side = -1 if base < low - EPS else 1 if base > high + EPS else 0
        dims.append((dim, angle, lo, hi, base, side))
    findings = []
    for index, a in enumerate(dims):
        for b in dims[index + 1:]:
            if abs(a[1] - b[1]) > EPS or not a[5] or a[5] != b[5]:
                continue
            small, large = sorted((a, b), key=lambda x: x[3] - x[2])
            if large[3] - large[2] - (small[3] - small[2]) <= EPS:
                continue
            nested = small[2] >= large[2] - EPS and small[3] <= large[3] + EPS
            shared = abs(small[2] - large[2]) <= EPS or abs(small[3] - large[3]) <= EPS
            if nested and shared and small[5] * (small[4] - large[4]) > EPS:
                findings.append(issue("DIMENSION_ORDER", "Shorter dimension lies outside nested dimension "
                                      + large[0].dxf.handle, severity="warning", entity=small[0].dxf.handle,
                                      location=list(small[0].dxf.defpoint),
                                      suggestion="Place the shorter span nearer the view; review origin/function first"))
    return findings


def audit_required_segments(msp, expected, *, layers=("0",)):
    """Check caller-declared visible straight segments, allowing collinear pieces.

    Only modelspace LINE and straight LWPOLYLINE edges are considered. Curved,
    filleted or relieved shoulders need their own declared geometry, not an
    automatically invented straight edge. Hatches, dimensions and centerlines
    cannot satisfy a required outline segment.
    """
    actual = []
    for entity in msp.query("LINE LWPOLYLINE"):
        if entity.dxf.layer not in layers or not _visible(entity):
            continue
        layer = msp.doc.layers.get(entity.dxf.layer)
        linetype = entity.dxf.get("linetype", "BYLAYER")
        if linetype.upper() == "BYLAYER":
            linetype = layer.dxf.linetype
        if linetype.upper() not in ("CONTINUOUS", "BYBLOCK"):
            continue
        if entity.dxftype() == "LINE":
            actual.append((Vec2(entity.dxf.start), Vec2(entity.dxf.end)))
        else:
            points = list(entity.get_points("xyb"))
            world = [Vec2(point) for point in entity.vertices_in_wcs()]
            count = len(points) if entity.closed else len(points) - 1
            for i in range(count):
                if abs(points[i][2]) <= EPS:
                    actual.append((world[i], world[(i + 1) % len(world)]))
    findings = []
    for start, end in expected:
        start, end = Vec2(start), Vec2(end)
        length = (end - start).magnitude
        if length <= EPS:
            raise ValueError("Required segment must have positive length")
        u = (end - start) / length
        intervals = []
        for a, b in actual:
            if abs((a - start).det(u)) > EPS or abs((b - start).det(u)) > EPS:
                continue
            lo, hi = sorted(((a - start).dot(u), (b - start).dot(u)))
            if hi > 0 and lo < length:
                intervals.append((max(0, lo), min(length, hi)))
        covered = 0.0
        for lo, hi in sorted(intervals):
            if lo > covered + EPS:
                break
            covered = max(covered, hi)
        if covered < length - EPS:
            findings.append(issue("MISSING_PROJECTED_EDGE", "Declared visible segment is not fully covered",
                                  location=[list(start), list(end)],
                                  suggestion="Create the missing projection edge from the declared feature"))
    return findings


def audit_rendered_deviations(msp, expected):
    """Compare parsed MTEXT stacks with independently supplied signed deviations.

    expected maps native dimension handle -> (upper, lower). Checks the saved
    dimension block, not only DIMTP/DIMTM or the source string. PDF glyph and
    layout inspection is still required.
    """
    findings = []
    for handle, deviations in expected.items():
        upper, lower = deviations
        dim = msp.doc.entitydb[handle]
        tokens = []
        if _visible(dim) and dim.dxf.hasattr("geometry"):
            for text in msp.doc.blocks[dim.dxf.geometry].query("MTEXT"):
                if _visible(text, dim.dxf.layer):
                    tokens.extend(t.data for t in MTextParser(text.text) if t.type == TokenType.STACK)
        actual = None
        if len(tokens) == 1 and tokens[0][2] == "^":
            try:
                actual = tuple(float(v.strip()) for v in tokens[0][:2])
            except ValueError:
                pass  # Invalid stacking syntax is the reported defect.
        if actual is None or not all(math.isclose(a, b, abs_tol=EPS, rel_tol=0)
                                     for a, b in zip(actual, (upper, lower))):
            findings.append(issue("DEVIATION_RENDER_MISMATCH", "Parsed deviation stack differs from declared values",
                                  entity=handle, suggestion="Check caret escapes and signs, then inspect the PDF"))
    return findings
