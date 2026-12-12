"""CASE-A1 regressions for text crossed by centerlines."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import ezdxf
from drawing_checks import audit_drawing, _segment_crosses_text
from sketch_helpers import new_doc, dim_linear
from typography import add_text, register_font
from ezdxf.fonts import fonts


def overlaps(msp):
    return [i for i in audit_drawing(msp) if i["code"] == "TEXT_CENTERLINE_OVERLAP"]


def historical_sheet(revision):
    doc = ezdxf.readfile(ROOT / "benchmarks/codex-A1" / revision / "drawing.dxf")
    style = doc.styles.get("CAD_TEXT")
    if not fonts.font_manager.has_font(style.dxf.font):
        # Frozen single-line MTEXT widths were laid out for ISOCP. Use a
        # compatible monospaced test face in memory, never rewrite the DXF.
        style.dxf.font = register_font("DejaVuSansMono.ttf")
    return doc


class TestCenterlineText(unittest.TestCase):
    def test_wider_font_reintroduces_a_real_overlap(self):
        doc = historical_sheet("02")
        doc.styles.get("CAD_TEXT").dxf.font = register_font("DejaVuSans.ttf")
        self.assertEqual([i["entity"] for i in overlaps(doc.modelspace())], ["C8"])

    def test_real_failed_and_corrected_sheets(self):
        bad = historical_sheet("01")
        issues = overlaps(bad.modelspace())
        self.assertEqual(sorted(round(bad.entitydb[i["entity"]].get_measurement()) for i in issues), [6, 8, 40])
        self.assertEqual(overlaps(historical_sheet("02").modelspace()), [])
        other = historical_sheet("03")
        self.assertEqual([other.entitydb[i["entity"]].get_measurement() for i in overlaps(other.modelspace())], [40])

    def test_finite_segments(self):
        box = (0, 0, 10, 4)
        for a, b in [((-1, 2), (11, 2)), ((5, -1), (5, 5)), ((-1, -1), (11, 5))]:
            self.assertTrue(_segment_crosses_text(a, b, box))
            self.assertTrue(_segment_crosses_text(b, a, box))
        for a, b in [((-2, 2), (-1, 2)), ((0, 0), (10, 0)), ((5, 2), (5, 2))]:
            self.assertFalse(_segment_crosses_text(a, b, box))

    def test_linetype_and_native_dimension(self):
        doc = new_doc()
        m = doc.modelspace()
        text = add_text(m, "TEST", (10, 0))
        line = m.add_line((9, 1), (35, 1), dxfattribs={"linetype": "CENTER"})
        issues = overlaps(m)
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0]["entity"], text.dxf.handle)
        self.assertIn(line.dxf.handle, issues[0]["message"])
        line.dxf.linetype = "Continuous"
        self.assertEqual(overlaps(m), [])
        m.delete_entity(line)
        m.delete_entity(text)
        dim = dim_linear(m, (0, -4), (0, 4), 0, angle=90)
        m.add_line((-30, 0), (30, 0), dxfattribs={"layer": "CENTER"})
        self.assertEqual(overlaps(m)[0]["entity"], dim.dimension.dxf.handle)

    def test_external_unlisted_layers(self):
        doc = new_doc()
        m = doc.modelspace()
        add_text(m, "TEST", (10, 0))
        line = m.add_line((9, 1), (35, 1), dxfattribs={"layer": "UNLISTED"})
        self.assertEqual(overlaps(m), [])
        doc.layers.remove("CENTER")
        line.dxf.layer = "CENTER"
        self.assertEqual(len(overlaps(m)), 1)

    def test_hidden_geometry(self):
        doc = new_doc()
        m = doc.modelspace()
        text = add_text(m, "TEST", (10, 0))
        line = m.add_line((9, 1), (35, 1), dxfattribs={"layer": "CENTER"})
        layer = doc.layers.get("CENTER")
        for hide, show in ((layer.off, layer.on), (layer.freeze, layer.thaw)):
            hide()
            self.assertEqual(overlaps(m), [])
            show()
        line.dxf.invisible = 1
        self.assertEqual(overlaps(m), [])

        line.dxf.invisible = 0
        text.dxf.invisible = 1
        self.assertEqual(overlaps(m), [])

    def test_hidden_dimension_text(self):
        doc = new_doc()
        m = doc.modelspace()
        dim = dim_linear(m, (0, -4), (0, 4), 0, angle=90).dimension
        m.add_line((-30, 0), (30, 0), dxfattribs={"layer": "CENTER"})
        text = doc.blocks[dim.dxf.geometry].query("TEXT MTEXT").first
        text.dxf.invisible = 1
        self.assertEqual(overlaps(m), [])
        text.dxf.invisible = 0
        doc.layers.new("HIDDEN_TEXT")
        text.dxf.layer = "HIDDEN_TEXT"
        doc.layers.get("HIDDEN_TEXT").off()
        self.assertEqual(overlaps(m), [])
        text.dxf.layer = "0"
        doc.layers.get("0").off()
        self.assertEqual(len(overlaps(m)), 1)



if __name__ == "__main__":
    unittest.main()
