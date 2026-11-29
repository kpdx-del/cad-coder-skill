"""Known failures, serialized revision and deliberate missing-edge mutation."""
from pathlib import Path
import importlib.util
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('p0_revision08',HERE/'complete_assembly.py')
r=importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)


def mesh_issues(m):
    edges=[]
    for e in m:
        if e.dxf.layer != '0':
            continue
        if e.dxftype()=='LINE': edges.append((r.V(e.dxf.start),r.V(e.dxf.end)))
        elif e.dxftype()=='LWPOLYLINE':
            edges.extend((r.V(v.dxf.start),r.V(v.dxf.end)) for v in e.virtual_entities() if v.dxftype()=='LINE')
    required=[(r.p(445,353),r.p(445,469)),(r.p(445,353),r.p(457,353)),
              (r.p(445,469),r.p(457,469)),(r.p(457,353),r.p(457,469))]
    def covers(a,b,c,d):
        v=d-c
        return v.magnitude>0 and abs((a-c).det(v))<1e-7 and abs((b-c).det(v))<1e-7 and all(-1e-7 <= (p-c).dot(v)/v.dot(v) <= 1+1e-7 for p in (a,b))
    out=[f'mesh rectangle edge {i} missing' for i,(a,b) in enumerate(required) if not any(covers(a,b,c,d) for c,d in edges)]
    for x in (455,461):
        if any(covers(r.p(x,353),r.p(x,469),r.V(e.dxf.start),r.V(e.dxf.end)) for e in m.query('LINE[layer=="THIN"]')):
            out.append('unassigned mesh line retained')
    if not any(e.dxf.layer=='CENTER' and covers(r.p(451,353),r.p(451,469),r.V(e.dxf.start),r.V(e.dxf.end)) for e in m.query('LINE')):
        out.append('middle pitch line missing')
    return out


def dimensions(doc):
    return [(e.dxf.text,e.get_measurement(),tuple(e.dxf.defpoint2),tuple(e.dxf.defpoint3)) for e in doc.modelspace().query('DIMENSION')]


class TestRevision08(unittest.TestCase):
    def test_old_failure_new_roundtrip_and_mutation(self):
        old=r.prior.build()
        self.assertTrue(mesh_issues(old.modelspace()))
        doc=r.build()
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'test.dxf'
            doc.saveas(path)
            doc=r.ezdxf.readfile(path)
        self.assertEqual(mesh_issues(doc.modelspace()),[])
        self.assertEqual(dimensions(doc),dimensions(old))
        self.assertEqual(r.prior.chamfer_issues(doc.modelspace()),[])
        h=next(e for e in doc.modelspace().query('HATCH') if r.meta(e).get('kind')=='assembly_section' and r.meta(e).get('part')==5)
        from ezdxf.math.clipping import ConvexClippingPolygon2d
        from ezdxf.math import area
        band=ConvexClippingPolygon2d([r.p(445,353),r.p(457,353),r.p(457,469),r.p(445,469)])
        for path in h.paths:
            self.assertTrue(path.is_closed)
            self.assertLess(sum(abs(area(poly)) for poly in band.clip_polygon([r.V(q[:2]) for q in path.vertices])),1e-7)
        # The pinion material above/below the overlap is retained, not cut
        # by an unbounded half-plane with floating hatch endpoints.
        for y0,y1 in ((347,353),(469,474)):
            window=ConvexClippingPolygon2d([r.p(445,y0),r.p(457,y0),r.p(457,y1),r.p(445,y1)])
            total=sum(abs(area(poly)) for path in h.paths for poly in window.clip_polygon([r.V(q[:2]) for q in path.vertices]))
            self.assertGreater(total,1e-7)
        owners=r.meta(h)['boundaries']
        self.assertEqual(len(owners),len(h.paths))
        for owner,path in zip(owners,h.paths):
            face=doc.entitydb[owner]
            self.assertTrue(face.closed)
            self.assertEqual(list(face.get_points('xy')),[(v[0],v[1]) for v in path.vertices])
        top=next(e for e in doc.modelspace().query('LINE') if r.V(e.dxf.start).isclose(r.p(457,353)) and r.V(e.dxf.end).isclose(r.p(445,353)))
        doc.modelspace().delete_entity(top)
        self.assertTrue(mesh_issues(doc.modelspace()))


if __name__=='__main__':
    unittest.main()
