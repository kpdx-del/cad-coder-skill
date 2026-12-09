"""Read the delivered detail and compare its witness points with the source assembly."""
import sys
import unittest
from pathlib import Path

import ezdxf
from ezdxf.math import Vec2, distance_point_line_2d

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from drawing_checks import annotation_data
from sketch_helpers import audit_required_arrows


class LowerBearingDetail(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.document = ezdxf.readfile(ROOT / "examples/bearing-profiles/textbook-bearing-detail.dxf")
        cls.source = ezdxf.readfile(ROOT / "replicas/revision-08/完整减速箱_修订08_审阅版.dxf")

    def test_all_three_dimensions_keep_their_own_interfaces(self):
        space = self.document.modelspace()
        dimensions = list(space.query("DIMENSION"))
        expected = {"φ45k6": (550, "bearing15_cone_bore"),
                    "φ100H7": (570, "bearing15_cup"),
                    "φ100H7/f9": (603, "cap14_register")}
        self.assertCountEqual([d.dxf.text.replace("%%c", "φ") for d in dimensions], expected)
        for dim in dimensions:
            label = dim.dxf.text.replace("%%c", "φ")
            station, mate = expected[label]
            meta = annotation_data(dim)
            self.assertTrue(meta["schematic_only"])
            self.assertEqual(meta["interface"][1], mate)
            self.assertEqual(meta["source_station"], station)
            original = self.source.entitydb[meta["source_handle"]]
            self.assertEqual(original.dxf.text, label)
            self.assertAlmostEqual(original.get_measurement(), dim.get_measurement())
            # Each witness begins on a real segment in this view, inside the
            # defining edge range. A collinear line on the opposite detail cannot pass.
            for pt in (Vec2(dim.dxf.defpoint2), Vec2(dim.dxf.defpoint3)):
                candidates = [(Vec2(line.dxf.start), Vec2(line.dxf.end))
                              for line in space.query('LINE[layer=="0"]')]
                self.assertTrue(any(abs(a.x-b.x) < 1e-7 and
                                    min(a.y,b.y)-1e-7 <= pt.y <= max(a.y,b.y)+1e-7 and
                                    distance_point_line_2d(pt,a,b) < 1e-7 for a,b in candidates),
                                (label, pt))
            self.assertEqual(audit_required_arrows(dim), [])
        self.assertFalse(self.document.audit().has_errors)

    def test_sections_and_legend(self):
        space = self.document.modelspace()
        roles = {annotation_data(h)["role"] for h in space.query("HATCH")}
        self.assertTrue({"cup", "cone", "independent_spacer", "cap_left", "cap_right"} <= roles)
        self.assertNotIn("roller", roles)
        notes = " ".join(e.dxf.text for e in space.query("TEXT"))
        self.assertIn("未给轴承型号", notes)
        self.assertNotIn("30206", notes)
