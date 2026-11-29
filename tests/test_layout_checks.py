"""Regressions based on the frozen CASE-A1 failures, without copying its drawing."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ezdxf
from sketch_helpers import new_doc, dim_linear
from layout_checks import (audit_nested_dimension_order, audit_required_segments,
                           audit_rendered_deviations)
from typography import text_rect


class TestDeclaredLayoutChecks(unittest.TestCase):
    def test_external_width_tail_does_not_close_against_witness(self):
        root = Path(__file__).resolve().parents[1] / "examples"
        def inspect(revision):
            doc = ezdxf.readfile(root / revision / "drawing.dxf")
            dims = list(doc.modelspace().query("DIMENSION"))
            six = next(d for d in dims if abs(d.get_measurement()-6)<1e-6)
            diameter = next(d for d in dims if abs(d.get_measurement()-25)<1e-6)
            block = doc.blocks[six.dxf.geometry]
            x = six.dxf.defpoint.x
            tail = [e for e in block.query("LINE") if abs(e.dxf.start.x-x)<1e-6
                    and abs(e.dxf.end.x-x)<1e-6]
            top = max(max(e.dxf.start.y, e.dxf.end.y) for e in tail)
            neighbor = max(diameter.dxf.defpoint2.y, diameter.dxf.defpoint3.y)
            bounds = text_rect(block.query("MTEXT").first)
            self.assertGreater(bounds[1], max(six.dxf.defpoint2.y, six.dxf.defpoint3.y))
            self.assertEqual(len(list(block.query("INSERT"))), 2)
            return neighbor-top, [round(d.get_measurement(), 6) for d in dims]
        old_gap, old_values = inspect("CASE-A1-feedback-revision-01")
        new_gap, new_values = inspect("CASE-A1-feedback-revision-02")
        self.assertLess(old_gap, 1.0)
        self.assertGreaterEqual(new_gap, 2.0)
        self.assertEqual(old_values, new_values)

    def test_actual_before_and_feedback_revision(self):
        root = Path(__file__).resolve().parents[1]
        before = ezdxf.readfile(root / "tests/fixtures/case-a1-02-before-feedback.dxf").modelspace()
        after = ezdxf.readfile(root / "examples/CASE-A1-feedback-revision-01/drawing.dxf").modelspace()
        edges = [((185, 155), (185, 185)), ((235, 157.5), (235, 182.5))]
        def axial(msp):
            return [d.dxf.handle for d in msp.query("DIMENSION") if d.dxf.angle % 180 == 0]
        self.assertEqual(len(audit_required_segments(before, edges)), 2)
        self.assertTrue(audit_nested_dimension_order(before, axial(before)))
        self.assertEqual(audit_required_segments(after, edges), [])
        self.assertEqual(audit_nested_dimension_order(after, axial(after)), [])
        expected = {}
        positions = []
        for dim in after.query("DIMENSION"):
            value = round(dim.get_measurement(), 6)
            if dim.override().get("dimtol"):
                expected[dim.dxf.handle] = {30: (0, -.021), 40: (.042, .026), 25: (0, -.021)}[value]
            if value == 7:
                positions.append(sorted([round(dim.dxf.defpoint2.x - 145, 6),
                                         round(dim.dxf.defpoint3.x - 145, 6)]))
        self.assertEqual(sorted(positions), [[0, 7], [118, 125]])
        self.assertEqual(audit_rendered_deviations(after, expected), [])

    def test_short_span_must_be_inner_on_both_ends(self):
        for reverse in (False, True):
            doc = new_doc()
            m = doc.modelspace()
            def dim(a, b, offset):
                ends = [(a, 0), (b, 0)]
                if reverse:
                    ends.reverse()
                return dim_linear(m, *ends, offset).dimension.dxf.handle
            long = dim(0, 40, 15)
            bad = dim(0, 7, 28)
            self.assertEqual([x["entity"] for x in audit_nested_dimension_order(m, [long, bad])], [bad])
            good = dim(0, 7, 8)
            right_long = dim(90, 125, 15)
            right_small = dim(118, 125, 8)
            self.assertEqual(audit_nested_dimension_order(m, [long, good, right_long, right_small]), [])

    def test_other_sides_and_disjoint_spans_are_not_bad_crossings(self):
        doc = new_doc()
        m = doc.modelspace()
        dims = [dim_linear(m, (a, 0), (b, 0), y).dimension.dxf.handle
                for a, b, y in [(0, 40, 15), (0, 7, -30), (50, 57, 30)]]
        self.assertEqual(audit_nested_dimension_order(m, dims), [])

    def test_closed_outline_does_not_prove_shoulder_projection(self):
        doc = new_doc()
        m = doc.modelspace()
        m.add_lwpolyline([(0, -15), (40, -15), (40, -20), (90, -20),
                         (90, 20), (40, 20), (40, 15), (0, 15)], close=True)
        needed = [((40, -15), (40, 15))]
        self.assertEqual(audit_required_segments(m, needed)[0]["code"], "MISSING_PROJECTED_EDGE")
        m.add_line((40, -15), (40, 0))
        m.add_line((40, 0), (40, 15))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "readback.dxf"
            doc.saveas(path)
            self.assertEqual(audit_required_segments(ezdxf.readfile(path).modelspace(), needed), [])

    def test_hidden_or_center_geometry_cannot_supply_outline(self):
        doc = new_doc()
        m = doc.modelspace()
        m.add_line((0, 0), (0, 10), dxfattribs={"layer": "CENTER"})
        needed = [((0, 0), (0, 10))]
        self.assertEqual(len(audit_required_segments(m, needed)), 1)
        visible = m.add_line((0, 0), (0, 10))
        visible.dxf.invisible = 1
        self.assertEqual(len(audit_required_segments(m, needed)), 1)
        visible.dxf.invisible = 0
        self.assertEqual(audit_required_segments(m, needed), [])

    def test_caret_failure_and_native_signed_stacks(self):
        for upper, lower in [(0, -.021), (.042, .026)]:
            doc = new_doc()
            m = doc.modelspace()
            dim = dim_linear(m, (0, 0), (30, 0), 12, upper=upper, lower=lower).dimension
            expected = {dim.dxf.handle: (upper, lower)}
            self.assertEqual(audit_rendered_deviations(m, expected), [])
            block_text = doc.blocks[dim.dxf.geometry].query("MTEXT").first
            lo = f"{lower:+.3f}"
            block_text.text = f"30{{\\H0.714285714x;\\S{upper:+.3f}^{lo};}}"
            self.assertEqual(audit_rendered_deviations(m, expected)[0]["code"], "DEVIATION_RENDER_MISMATCH")

    def test_polyline_coverage_uses_world_coordinates(self):
        doc = new_doc()
        m = doc.modelspace()
        # Negative Z extrusion mirrors OCS x into WCS negative x.
        m.add_lwpolyline([(10, 0), (10, 5)], dxfattribs={"extrusion": (0, 0, -1)})
        self.assertEqual(audit_required_segments(m, [((-10, 0), (-10, 5))]), [])
        self.assertEqual(len(audit_required_segments(m, [((10, 0), (10, 5))])), 1)

    def test_hidden_stacks_and_block_layer_zero_inheritance(self):
        doc = new_doc()
        m = doc.modelspace()
        dim = dim_linear(m, (0, 0), (30, 0), 12, upper=0, lower=-.021).dimension
        expected = {dim.dxf.handle: (0, -.021)}
        text = doc.blocks[dim.dxf.geometry].query("MTEXT").first
        text.dxf.layer = "0"
        doc.layers.get("0").off()
        self.assertEqual(audit_rendered_deviations(m, expected), [])
        text.dxf.invisible = 1
        self.assertEqual(len(audit_rendered_deviations(m, expected)), 1)
        text.dxf.invisible = 0
        doc.layers.get("DIM").freeze()
        self.assertEqual(len(audit_rendered_deviations(m, expected)), 1)


if __name__ == "__main__":
    unittest.main()
