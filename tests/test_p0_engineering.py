"""P0: actual datum attachment and annular chamfer projection."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import ezdxf
from check_demo import check_demo, missing_shoulders, SHOULDERS
from drawing_checks import annotation_data
from sketch_helpers import audit_required_arrows


def attachment_and_ring(doc):
    m = doc.modelspace()
    datum = next(e for e in m if annotation_data(e).get("kind") == "datum")
    lower = next(e for e in m.query("DIMENSION")
                 if abs(e.get_measurement() - 30) < 1e-8)
    # The datum is aligned with the diameter line at its bottom extension.
    expected = (lower.dxf.defpoint.x, min(lower.dxf.defpoint2.y, lower.dxf.defpoint3.y))
    attached = tuple(annotation_data(datum)["boundary"]) == expected
    # A full end chamfer produces a projection line at x=127, from y195 to225.
    ring = any(tuple(e.dxf.start)[:2] == (127, 195) and tuple(e.dxf.end)[:2] == (127, 225)
               for e in m.query("LINE"))
    return attached, ring


def dimensions(doc):
    return sorted((round(e.get_measurement(), 8), e.dxf.text,
                   e.override().get("dimtp", 0), e.override().get("dimtm", 0))
                  for e in doc.modelspace().query("DIMENSION"))


class TestP0Engineering(unittest.TestCase):
    def test_released_shoulder_omissions(self):
        old = ezdxf.readfile(ROOT / "examples/p0-review/engineering_annotations/engineering_annotations.dxf")
        self.assertEqual(missing_shoulders(old), SHOULDERS)

    def test_old_failures_and_new_geometry(self):
        old = ezdxf.readfile(ROOT / "examples/review-20261127/engineering_annotations/engineering_annotations.dxf")
        self.assertEqual(attachment_and_ring(old), (False, False))
        spec = importlib.util.spec_from_file_location("p0_demo", ROOT / "examples/engineering_annotations.py")
        demo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(demo)
        new = demo.build()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "p0.dxf"
            new.saveas(path)
            new = ezdxf.readfile(path)
        self.assertEqual(attachment_and_ring(new), (True, True))
        check_demo(new)
        self.assertEqual(dimensions(old), dimensions(new))
        diameter = next(e for e in new.modelspace().query("DIMENSION") if e.get_measurement() == 30)
        self.assertEqual(audit_required_arrows(diameter, (2,)), [])
        data = annotation_data(diameter)
        self.assertEqual(data["blank_ends"], [1])
        block = new.blocks[diameter.dxf.geometry]
        actual = sorted((e.dxf.name, tuple(e.dxf.insert)[:2]) for e in block.query("INSERT"))
        self.assertEqual(actual, [("_CLOSEDFILLED", (100, 225)), ("_NONE", (100, 195))])
        # The required replacement is a real filled triangle, not just metadata.
        solids = list(new.modelspace().query("SOLID"))
        self.assertTrue(any(e.dxf.vtx0.y == 195 and e.dxf.vtx1.y == 195 and
                            e.dxf.vtx2.x == 100 and e.dxf.vtx2.y < 195 for e in solids))
        triangle = next(e for e in solids if e.dxf.vtx2.x == 100 and e.dxf.vtx0.y == 195)
        a, b = triangle.dxf.vtx0, triangle.dxf.vtx1
        self.assertAlmostEqual((a.x+b.x)/2, 100)
        self.assertTrue(any(e.dxf.start.y == e.dxf.end.y == 195 and
                            min(e.dxf.start.x,e.dxf.end.x) <= min(a.x,b.x) and
                            max(e.dxf.start.x,e.dxf.end.x) >= max(a.x,b.x)
                            for e in block.query("LINE")))

        # Corrupt just the saved entities, leaving the original declarations intact.
        slot = next(e for e in new.modelspace().query("DIMENSION") if e.get_measurement() == 6)
        slot.dxf.invisible = 1
        with self.assertRaisesRegex(ValueError, "visible dimensions"):
            check_demo(new)
        slot.dxf.invisible = 0
        layer = new.layers.get(slot.dxf.layer)
        layer.off()
        with self.assertRaisesRegex(ValueError, "visible dimensions"):
            check_demo(new)
        layer.on()
        arrows = new.blocks[slot.dxf.geometry]
        arrows.delete_entity(next(iter(arrows.query("INSERT"))))
        with self.assertRaisesRegex(ValueError, "arrow tips"):
            check_demo(new)


if __name__ == "__main__":
    unittest.main()
