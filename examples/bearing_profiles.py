"""SKF 30206 envelope and schematic contacting raceways; millimetres."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import ezdxf
from sketch_helpers import new_doc, dim_linear, audit_required_arrows
from typography import add_text
from drawing_checks import audit_drawing
from render_dxf import render_many

OUT = ROOT / 'examples/bearing-profiles'
DIMENSIONS = {'d': 30, 'D': 62, 'T': 17.25, 'B': 16, 'C': 14}
# Schematic rays share an axis apex at x=-75; these are NOT manufacturing data.
APEX = -75.0
KI, KO = 0.24, 0.32

def contact(k, plane):
    x = (plane + 0.28 * k * APEX) / (1 + 0.28 * k)
    return (x, k * (x - APEX))

def profiles():
    il, ol = contact(KI, 8), contact(KO, 8)
    ir, or_ = contact(KI, 20.3), contact(KO, 20.3)
    # Rib follows the large-end plane, avoiding penetration into the roller.
    rib = (20.3 - .28 * 24, 24)
    return {
        'INNER_RING': [(1.25, 15), (17.25, 15), (17.25, 24), rib, ir, il, (1.25, KI * (1.25-APEX))],
        'OUTER_RING': [(0,31), (14,31), (14,KO*(14-APEX)), or_, ol, (0,KO*(-APEX))],
        'ROLLER': [il, ir, rib, or_, ol],
    }

def dimension_issues(doc):
    """Require all five catalog dimensions, independently of what survived export."""
    expected = [
        ('d', (1.25,-15), (1.25,15)),
        ('D', (14,-31), (14,31)),
        ('C', (0,31), (14,31)),
        ('B', (1.25,-15), (17.25,-15)),
        ('T', (0,-31), (17.25,-24)),
    ]
    dimensions = list(doc.modelspace().query('DIMENSION'))
    issues = []
    if len(dimensions) != len(expected):
        issues.append(f'dimension_count:{len(dimensions)}:expected=5')
    for name,a,b in expected:
        found = [dim for dim in dimensions
                 if dim.dxf.defpoint2.isclose((*a,0), abs_tol=1e-7)
                 and dim.dxf.defpoint3.isclose((*b,0), abs_tol=1e-7)
                 and abs(dim.get_measurement()-DIMENSIONS[name]) < 1e-7]
        if len(found) != 1:
            issues.append(f'{name}:dimension_matches={len(found)}:expected=1')
        else:
            issues.extend(audit_required_arrows(found[0]))
    return issues


def geometry_issues(doc):
    """Inspect saved profile vertices, including historical draft failures."""
    issues = []
    m = doc.modelspace()
    rings = {name: [list(e.get_points('xy')) for e in m.query(f'LWPOLYLINE[layer=="{name}"]')] for name in ('INNER_RING','OUTER_RING')}
    rollers = list(m.query('LWPOLYLINE[layer=="ROLLER"]'))
    for name, polygons in [*rings.items(), ('ROLLER', [list(e.get_points('xy')) for e in rollers])]:
        if len(polygons) != 2:
            issues.append(f'{name}:profile_count={len(polygons)}:expected=2')
        for sign in (-1,1):
            if sum(all(sign*y > 0 for x,y in points) for points in polygons) != 1:
                issues.append(f'{name}:missing_or_duplicate_half={sign}')
    visible = []
    for edge in m.query('LINE'):
        if edge.dxf.layer in (*rings, 'ROLLER') and not edge.dxf.invisible:
            layer = doc.layers.get(edge.dxf.layer)
            if not layer.is_off() and not layer.is_frozen():
                visible.append(edge)
    # Each saved closed profile must have real visible edges, not just hidden topology.
    for name, polygons in [*rings.items(), ('ROLLER', [list(e.get_points('xy')) for e in rollers])]:
        for polygon in polygons:
            for a,b in zip(polygon, polygon[1:]+polygon[:1]):
                matches = [edge for edge in visible if
                           (edge.dxf.start.isclose((*a,0),abs_tol=1e-7) and edge.dxf.end.isclose((*b,0),abs_tol=1e-7)) or
                           (edge.dxf.end.isclose((*a,0),abs_tol=1e-7) and edge.dxf.start.isclose((*b,0),abs_tol=1e-7))]
                if len(matches) != 1:
                    issues.append(f'{name}:visible_edge_matches={len(matches)}:{a}:{b}')
    for roller in rollers:
        pts = list(roller.get_points('xy'))
        for name, indices in [('INNER_RING',(0,1)), ('OUTER_RING',(-2,-1))]:
            for index in indices:
                x,y = pts[index]
                distances = []
                for polygon in rings[name]:
                    for a,b in zip(polygon, polygon[1:]+polygon[:1]):
                        dx,dy = b[0]-a[0], b[1]-a[1]
                        t = max(0,min(1,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy)))
                        distances.append(((x-a[0]-t*dx)**2+(y-a[1]-t*dy)**2)**.5)
                if not distances:
                    issues.append(f'{roller.dxf.handle}:{name}:missing_contact_ring')
                    continue
                if min(distances) > 1e-7:
                    issues.append(f'{roller.dxf.handle}:{name}:contact_gap={min(distances):.6f}')
    return issues

def build():
    doc = new_doc(text_height=1.8, extension_gap=0)
    m = doc.modelspace()
    for name in ('INNER_RING','OUTER_RING','ROLLER'):
        doc.layers.new(name, dxfattribs={'color':7,'lineweight':50})
    # Closed topology stays editable but hidden: shared contact edges are drawn once.
    seen = set()
    for sign in (-1,1):
        for name, points in profiles().items():
            pts = [(x, sign*y) for x,y in points]
            entity = m.add_lwpolyline(pts,close=True,dxfattribs={'layer':name})
            entity.dxf.invisible = 1
            for a,b in zip(pts,pts[1:]+pts[:1]):
                key = tuple(sorted((a,b)))
                if key not in seen:
                    m.add_line(a,b,dxfattribs={'layer':name})
                    seen.add(key)
            if name != 'ROLLER':
                hatch = m.add_hatch(color=7,dxfattribs={'layer':'HATCH'})
                hatch.set_pattern_fill('ANSI31',scale=.45,angle=0 if name=='INNER_RING' else 90)
                hatch.paths.add_polyline_path(pts,is_closed=True)
    m.add_line((-5,0),(23,0),dxfattribs={'layer':'CENTER','linetype':'CENTER'})
    dim_linear(m,(1.25,-15),(1.25,15),13.25,angle=90,text='%%c<>')
    dim_linear(m,(14,-31),(14,31),-17.25,angle=90,text='%%c<>')
    dim_linear(m,(0,31),(14,31),-9)
    dim_linear(m,(1.25,-15),(17.25,-15),-7)
    dim_linear(m,(0,-31),(17.25,-24),21)
    add_text(m,'SKF 30206 单列圆锥滚子轴承',(-16,53),height=2.6)
    add_text(m,'轴向全剖示意 / 单位 mm / 打印 2:1',(-16,48),height=1.8)
    for text,y in [('外圈：反向剖面线',29),('滚子：轴向剖切不画剖面线',23),('内圈：正向剖面线；大挡边在右',17)]:
        add_text(m,text,(43,y),height=1.8)
    notes = ['仅 d、D、T、B、C 为目录尺寸；内部轮廓为示意。','滚道与滚子接触，共同锥顶；锥度、挡边形状不可用于制造。','保持架、圆角省略；不得替代教材中未指定型号的轴承。','来源：SKF 2021-12-10 产品表第1页；链接见 sources.md。']
    for index,text in enumerate(notes):
        add_text(m,text,(-16,-61-5*index),height=1.7)
    return doc

def main():
    OUT.mkdir(exist_ok=True)
    path = OUT/'skf-30206.dxf'
    build().saveas(path)
    doc = ezdxf.readfile(path)
    arrows = dimension_issues(doc)
    report = {'dimensions_mm':DIMENSIONS,'required_arrow_issues':arrows,'geometry_issues':geometry_issues(doc),'drawing_issues':audit_drawing(doc.modelspace()),'dxf_errors':len(doc.audit().errors),'technical_semantics':'manual review required'}
    (OUT/'audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    if arrows or report['dxf_errors'] or report['geometry_issues']:
        raise RuntimeError(report)
    render_many(path,[path.with_suffix('.png'),path.with_suffix('.pdf')],paper='A3',scale=2,margin=5,doc=doc)

if __name__ == '__main__':
    main()
