"""Two editable windows on the lower output bearing of textbook figure 2-1.

Revision 08 models this assembly in illustration coordinates. Keep the source
dimension labels and attachment points together, never infer a bearing size.
"""
import json
import sys
from pathlib import Path

import ezdxf
from ezdxf import bbox
from ezdxf.math import Vec2
from ezdxf.math.clipping import ClippingRect2d

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from drawing_checks import annotation_data, audit_drawing, mark_annotation
from render_dxf import render_many
from sketch_helpers import new_doc
from typography import add_text

SOURCE = ROOT / "replicas/revision-08/完整减速箱_修订08_审阅版.dxf"
OUTPUT = ROOT / "examples/bearing-profiles/textbook-bearing-detail.dxf"
# Coordinates in the existing replica's reference plane, not physical mm.
WINDOWS = ((542, 489, 834, 608), (542, 589, 834, 669))
PANEL_TOP = 88
PANEL_LEFT = (0, 96)
INTERFACES = {
    "φ45k6": (0, 550, "output_shaft_journal", "bearing15_cone_bore"),
    "φ100H7": (0, 570, "housing_bearing_seat", "bearing15_cup"),
    "φ100H7/f9": (1, 603, "housing_bore", "cap14_register"),
}


def source_point(x, y):
    return Vec2(30 + 0.28 * x, 5 + 0.28 * (981 - y))


def panel_offset(index):
    left, top, _, _ = WINDOWS[index]
    return Vec2(PANEL_LEFT[index], PANEL_TOP) - source_point(left, top)


def draw_window(source, target, index):
    left, top, right, bottom = WINDOWS[index]
    lo, hi = source_point(left, bottom), source_point(right, top)
    clip = ClippingRect2d(lo, hi)
    shift = panel_offset(index)
    for entity in source:
        layer = entity.dxf.layer
        if layer not in {"0", "THIN", "CENTER", "HATCH"} or entity.dxf.invisible:
            continue
        bounds = bbox.extents([entity], fast=True)
        if not bounds.has_data or (bounds.extmin.x > hi.x or bounds.extmax.x < lo.x
                                  or bounds.extmin.y > hi.y or bounds.extmax.y < lo.y):
            continue
        if entity.dxftype() == "HATCH":
            # Each source section here has a single polygon and no islands.
            paths = list(entity.paths)
            if len(paths) != 1 or paths[0].has_bulge():
                raise ValueError(f"Review hatch boundary in {entity.dxf.handle}")
            vertices = [Vec2(x, y) for x, y, *_ in paths[0].vertices]
            for polygon in clip.clip_polygon(vertices):
                hatch = target.add_hatch(color=7, dxfattribs={"layer": "HATCH"})
                hatch.set_pattern_fill(entity.dxf.pattern_name, scale=entity.dxf.pattern_scale,
                                       angle=entity.dxf.pattern_angle)
                hatch.paths.add_polyline_path(polygon, is_closed=True)
                hatch.translate(shift.x, shift.y, 0)
                data = annotation_data(entity)
                mark_annotation(hatch, "detail_section", part=data["part"],
                                role=data["role"], source_handle=entity.dxf.handle)
            continue
        if entity.dxftype() == "LINE":
            lines = [entity]
        elif entity.dxftype() == "LWPOLYLINE" and not entity.has_arc:
            lines = entity.virtual_entities()
        else:
            raise ValueError(f"Review {entity.dxftype()} {entity.dxf.handle} in detail window")
        for line in lines:
            for start, end in clip.clip_line(Vec2(line.dxf.start), Vec2(line.dxf.end)):
                if start.isclose(end):
                    continue
                target.add_line(start + shift, end + shift, dxfattribs={"layer": layer,
                                "linetype": line.dxf.linetype})


def build():
    source = ezdxf.readfile(SOURCE).modelspace()
    doc = new_doc(text_height=1.8, extension_gap=0)
    target = doc.modelspace()
    for index in range(len(WINDOWS)):
        draw_window(source, target, index)

    # Read the actual reference points off each original DIMENSION. Two Ø100
    # callouts span the same diameter but touch different axial stations.
    reference_dims = {dim.dxf.text: dim for dim in source.query("DIMENSION")}
    for label, (index, station, face, mate) in INTERFACES.items():
        original = reference_dims[label]
        shift = panel_offset(index)
        start, end = Vec2(original.dxf.defpoint2) + shift, Vec2(original.dxf.defpoint3) + shift
        expected_y = source_point(0, station).y + shift.y
        if not all(abs(p.y - expected_y) < 1e-7 for p in (start, end)):
            raise ValueError(f"Changed attachment station for {label}")
        # The two seat callouts face away from the view. The journal callout
        # stays inside the clear bore, offset from its centreline.
        base_y = start.y if label == "φ45k6" else 95.0
        text_location = ((start.x + end.x) / 2 + 7, base_y + 1.7) if label == "φ45k6" else None
        dimension = target.add_linear_dim(base=(start.x, base_y), p1=start, p2=end,
                                          text=label.replace("φ", "%%c"), dimstyle="CAD_MM",
                                          dxfattribs={"layer": "DIM"})
        mark_annotation(dimension.dimension, "dimension", schematic_only=True,
                        source_handle=original.dxf.handle, interface=[face, mate],
                        source_station=station, source_label=label, arrows="inside", blank_ends=[])
        if text_location:
            dimension.set_location(text_location, leader=False, relative=False)
        dimension.render()

    for text, pos, size in (
        ("减速箱输出轴下支承", (0, 118), 3.4),
        ("图 2-1 局部轴向剖视   /   原图未给轴承型号   /   非比例教学图", (0, 111), 1.9),
        ("轴承 15 与输出轴 10", (0, 102), 2.4),
        ("端盖 14 与箱体", (96, 102), 2.4),
        ("φ45 k6   输出轴轴颈，定位内圈。", (0, 40), 1.85),
        ("φ100 H7   箱体轴承座孔，容纳外圈。", (0, 34), 1.85),
        ("内、外圈和独立隔套画剖面线，滚子留白。", (0, 28), 1.85),
        ("φ100 H7/f9   箱体孔与端盖止口的配合。", (96, 40), 1.85),
        ("H7 对应孔，f9 对应端盖外圆。", (96, 34), 1.85),
        ("两幅截取同一装配位置，尺寸保留教材标注。", (96, 28), 1.85),
    ):
        add_text(target, text, pos, height=size)
    return doc


def main():
    OUTPUT.parent.mkdir(exist_ok=True)
    build().saveas(OUTPUT)
    saved = ezdxf.readfile(OUTPUT)
    space = saved.modelspace()
    dimensions = list(space.query("DIMENSION"))
    labels = [annotation_data(d).get("source_label") for d in dimensions]
    if sorted(labels) != sorted(INTERFACES):
        raise ValueError(f"Missing or duplicate interface dimensions: {labels}")
    issues = audit_drawing(space, required_arrows={dim.dxf.handle: (1, 2) for dim in dimensions})
    report = {"source": str(SOURCE.relative_to(ROOT).as_posix()), "schematic_only": True,
              "interfaces": {annotation_data(d)["source_label"]: annotation_data(d)["interface"]
                             for d in dimensions}, "drawing_issues": issues,
              "dxf_errors": len(saved.audit().errors)}
    OUTPUT.with_name("textbook-audit.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if report["dxf_errors"] or any(issue["severity"] == "error" for issue in issues):
        raise ValueError(report)
    render_many(OUTPUT, [OUTPUT.with_suffix(".png"), OUTPUT.with_suffix(".pdf")],
                paper="A3", scale=2, doc=saved)


if __name__ == "__main__":
    main()
