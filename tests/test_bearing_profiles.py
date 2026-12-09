import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
sys.path.insert(0, str(ROOT/'examples'))
import ezdxf
import bearing_profiles as bearing
from sketch_helpers import audit_required_arrows

class BearingProfileTests(unittest.TestCase):
    def setUp(self):
        self.doc = ezdxf.readfile(bearing.OUT/'skf-30206.dxf')

    def test_real_failed_draft_and_fixed_contacts(self):
        original = ezdxf.readfile(bearing.OUT/'skf-30206-first-draft.dxf')
        self.assertTrue(bearing.geometry_issues(original))
        self.assertEqual(bearing.geometry_issues(self.doc), [])

    def test_dimension_endpoints_and_values(self):
        expected = [(30,(1.25,-15),(1.25,15)),(62,(14,-31),(14,31)),(14,(0,31),(14,31)),(16,(1.25,-15),(17.25,-15)),(17.25,(0,-31),(17.25,-24))]
        dims = list(self.doc.modelspace().query('DIMENSION'))
        self.assertEqual(len(dims),5)
        for dim,(value,a,b) in zip(dims,expected):
            self.assertAlmostEqual(dim.get_measurement(),value)
            self.assertTrue(dim.dxf.defpoint2.isclose((*a,0)))
            self.assertTrue(dim.dxf.defpoint3.isclose((*b,0)))
            self.assertEqual(audit_required_arrows(dim),[])
        # B lies inside the bore; T starts from the lower rib boundary.
        self.assertAlmostEqual(dims[3].dxf.defpoint.y, -8)
        self.assertGreater(dims[3].dxf.defpoint.y, -15)
        self.assertLess(dims[3].dxf.defpoint.y, 15)
        self.assertAlmostEqual(dims[4].dxf.defpoint3.y, -24)
        for layer,limits in [('INNER_RING',(1.25,17.25)),('OUTER_RING',(0,14))]:
            for e in self.doc.modelspace().query(f'LWPOLYLINE[layer=="{layer}"]'):
                xs = [p[0] for p in e.get_points('xy')]
                self.assertEqual((min(xs),max(xs)),limits)
        self.assertFalse(self.doc.audit().has_errors)

    def test_missing_or_duplicate_dimensions_fail(self):
        self.assertEqual(bearing.dimension_issues(self.doc), [])
        for index in range(5):
            doc = ezdxf.readfile(bearing.OUT/'skf-30206.dxf')
            dim = list(doc.modelspace().query('DIMENSION'))[index]
            doc.modelspace().delete_entity(dim)
            self.assertTrue(bearing.dimension_issues(doc))
        dim = next(iter(self.doc.modelspace().query('DIMENSION')))
        self.doc.modelspace().add_entity(dim.copy())
        self.assertTrue(bearing.dimension_issues(self.doc))

    def test_missing_profiles_or_visible_edges_fail(self):
        for layer in ('ROLLER','INNER_RING','OUTER_RING'):
            doc = ezdxf.readfile(bearing.OUT/'skf-30206.dxf')
            for entity in list(doc.modelspace().query(f'LWPOLYLINE[layer=="{layer}"]')):
                doc.modelspace().delete_entity(entity)
            self.assertTrue(bearing.geometry_issues(doc))
        # Shared contact edges belong to the ring layers; end edges belong to rollers.
        edges = [e for e in self.doc.modelspace().query('LINE')
                 if e.dxf.layer in ('INNER_RING','OUTER_RING','ROLLER')]
        for edge in edges:
            doc = ezdxf.readfile(bearing.OUT/'skf-30206.dxf')
            doc.modelspace().delete_entity(doc.entitydb[edge.dxf.handle])
            self.assertTrue(bearing.geometry_issues(doc), edge.dxf.handle)

    def test_common_apex_and_no_duplicate_visible_edges(self):
        m = self.doc.modelspace()
        for e in m.query('LWPOLYLINE[layer=="ROLLER"]'):
            pts = list(e.get_points('xy'))
            apexes = []
            for a,b in [(pts[0],pts[1]),(pts[-2],pts[-1])]:
                apexes.append(a[0]-a[1]*(b[0]-a[0])/(b[1]-a[1]))
            self.assertAlmostEqual(apexes[0],apexes[1])
            self.assertLess(apexes[0],0)
        keys = []
        for e in m.query('LINE'):
            if e.dxf.layer in ('INNER_RING','OUTER_RING','ROLLER'):
                keys.append(tuple(sorted((tuple(e.dxf.start),tuple(e.dxf.end)))))
        self.assertEqual(len(keys),len(set(keys)))

if __name__ == '__main__':
    unittest.main()
