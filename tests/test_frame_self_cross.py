"""Frame leaders: reject self-crossing routes and audit saved real geometry."""
import sys
from pathlib import Path
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import ezdxf
from drawing_checks import annotation_data, mark_annotation
from drawing_layout import audit_layout, layout_data, register_group
from sketch_helpers import new_doc, feature_control_frame, frame_leader


class TestFrameSelfCross(unittest.TestCase):
    def frame(self, m):
        bounds = feature_control_frame(m, (35, 100), 'symmetry', '0.020', 'A-D')
        anchor = next(e for e in m if layout_data(e).get('role') == 'frame')
        return bounds, anchor

    def inject(self, m, bounds, anchor, points, arrow):
        # Deliberately reconstruct the pre-fix route without the safe helper.
        ld = m.add_leader(points) if arrow else m.add_lwpolyline(points)
        data = annotation_data(anchor)
        kind = data.pop('kind')
        data.update(target=points[0], leader=ld.dxf.handle)
        mark_annotation(anchor, kind, **data)
        group = layout_data(anchor)
        members = [m.doc.entitydb[h] for h in group['members']]
        register_group(anchor, members + [ld], 'frame')
        return ld

    def collision(self, m):
        return [i for i in audit_layout(m) if i['code'] == 'FRAME_LINE_COLLISION']

    def roundtrip(self, doc):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'frame.dxf'
            doc.saveas(path)
            return ezdxf.readfile(path)

    def test_old_route_geometrically_enters_frame_and_is_reported(self):
        for arrow in (True, False):
            with self.subTest(arrow=arrow):
                doc = new_doc(); m = doc.modelspace()
                bounds, anchor = self.frame(m)
                points = [(110, 80), (28, 103.5), (35, 103.5)]
                # Independent interior witness on the first segment, no checker reuse.
                x = 36
                y = 80 + (x - 110) * (103.5 - 80) / (28 - 110)
                self.assertTrue(bounds[0] < x < bounds[2] and bounds[1] < y < bounds[3])
                self.inject(m, bounds, anchor, points, arrow)
                self.assertTrue(self.collision(m))
                self.assertTrue(self.collision(self.roundtrip(doc).modelspace()))

    def test_dangerous_default_and_explicit_routes_rejected_before_leader_creation(self):
        for arrow in (True, False):
            for target, elbow in (((110, 80), None), ((110, 103.5), None),
                                  ((110, 80), (110, 103.5)), ((40, 102), (28, 103.5))):
                with self.subTest(arrow=arrow, target=target, elbow=elbow):
                    m = new_doc().modelspace(); bounds, _ = self.frame(m)
                    handles = [e.dxf.handle for e in m]
                    with self.assertRaisesRegex(ValueError, 'Move the frame|move the frame'):
                        frame_leader(m, bounds, target, elbow=elbow, arrow=arrow)
                    self.assertEqual(handles, [e.dxf.handle for e in m])
        m = new_doc().modelspace()
        existing = m.add_line((0, 0), (1, 1))
        with self.assertRaises(ValueError):
            feature_control_frame(m, (35, 100), 'symmetry', '0.020', 'A-D', target=(110, 80))
        self.assertEqual([e.dxf.handle for e in m], [existing.dxf.handle])

    def test_safe_left_above_below_and_explicit_right_connections(self):
        # Right-side target is safely below the frame; no automatic rerouting.
        for arrow in (True, False):
            for target, elbow in (((10, 80), None), ((10, 120), None),
                                  ((10, 103.5), None), ((35, 50), None),
                                  ((35, 150), None), ((110, 50), (10, 103.5))):
                with self.subTest(arrow=arrow, target=target, elbow=elbow):
                    doc = new_doc(); m = doc.modelspace()
                    bounds = feature_control_frame(m, (35, 100), 'symmetry', '0.020', 'A-D',
                                                   target=target, elbow=elbow, arrow=arrow)
                    anchor = next(e for e in m if layout_data(e).get('role') == 'frame')
                    ld = doc.entitydb[annotation_data(anchor)['leader']]
                    pts = list(ld.vertices) if arrow else [p[:2] for p in ld.get_points()]
                    self.assertEqual(tuple(pts[0])[:2], target)
                    self.assertEqual(tuple(pts[-1])[:2], (bounds[0], 103.5))
                    self.assertEqual(pts[-2][1], 103.5)
                    if target[0] < 35 and elbow is None and target[1] != 103.5:
                        self.assertEqual(pts[0][0], pts[1][0])
                    self.assertFalse(self.collision(m))
                    self.assertFalse(self.collision(self.roundtrip(doc).modelspace()))

    def test_frame_symbols_cells_and_text_are_not_leaders(self):
        for symbol in ('symmetry', 'cylindricity', 'flatness', 'roundness', 'coaxiality'):
            doc = new_doc(); m = doc.modelspace()
            feature_control_frame(m, (35, 100), symbol, '0.020', ['A-D', 'C'])
            self.assertFalse(self.collision(m))
            self.assertFalse(self.collision(self.roundtrip(doc).modelspace()))

    def test_audit_uses_changed_geometry_not_cached_target(self):
        for arrow in (True, False):
            doc = new_doc(); m = doc.modelspace(); bounds, anchor = self.frame(m)
            ld = self.inject(m, bounds, anchor, [(10, 80), (10, 103.5), (35, 103.5)], arrow)
            self.assertFalse(self.collision(m))
            points = [(110, 80), (28, 103.5), (35, 103.5)]
            if arrow:
                from ezdxf.math import Vec3
                ld.vertices = [Vec3(p) for p in points]
            else:
                ld.set_points(points)
            self.assertTrue(self.collision(m))
            self.assertTrue(self.collision(self.roundtrip(doc).modelspace()))


if __name__ == '__main__':
    unittest.main()
