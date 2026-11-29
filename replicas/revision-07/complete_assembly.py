"""Revision07: restore existing output-shaft chamfer projection, NTS only.

No manufacturing dimensions are inferred. Prior revisions remain read-only.
"""
from pathlib import Path
import sys, importlib.util, json
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT.parent / 'scripts'))
spec = importlib.util.spec_from_file_location('assembly_revision06', ROOT / 'revision-06/complete_assembly.py')
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
sys.path.insert(0, str(ROOT.parent / 'scripts'))
renderer_spec = importlib.util.spec_from_file_location('revision07_renderer', ROOT.parent / 'scripts/render_dxf.py')
renderer = importlib.util.module_from_spec(renderer_spec)
renderer_spec.loader.exec_module(renderer)
p, V, meta, mark = prior.p, prior.V, prior.meta, prior.mark


def projection_segments(m):
    shaft = next(e for e in m.query('LWPOLYLINE') if meta(e).get('kind') == 'assembly_face' and meta(e).get('part') == 10)
    points = [V(q) for q in shaft.get_points('xy')]
    end_y = min(q.y for q in points)
    # The existing two slanted silhouette edges determine the cylinder/cone
    # circle. This operates on geometry, not guessed chamfer dimensions.
    slants = [(a, b) for a, b in zip(points, points[1:] + points[:1])
              if abs(a.x-b.x)>1e-7 and abs(a.y-b.y)>1e-7 and min(a.y,b.y)==end_y]
    assert len(slants) == 2, 'existing pair of shaft-end chamfer silhouettes required'
    starts = sorted((max(edge,key=lambda q:q.y) for edge in slants), key=lambda q:q.x)
    assert abs(starts[0].y-starts[1].y)<1e-7
    key = next(e for e in m.query('LWPOLYLINE') if meta(e).get('kind')=='assembly_end_key' and meta(e).get('item')==16)
    key_x = sorted({float(q[0]) for q in key.get_points('xy')})
    assert len(key_x)==2 and starts[0].x<key_x[0]<key_x[1]<starts[1].x
    y=starts[0].y
    return shaft, key, [(starts[0],V(key_x[0],y)),(V(key_x[1],y),starts[1])]


def chamfer_issues(m):
    _, _, expected=projection_segments(m)
    lines=list(m.query('LINE[layer=="0"]'))
    return [f'missing chamfer projection segment {i+1}' for i,(a,b) in enumerate(expected)
            if not any((V(e.dxf.start).isclose(a) and V(e.dxf.end).isclose(b)) or
                       (V(e.dxf.start).isclose(b) and V(e.dxf.end).isclose(a)) for e in lines)]


def build():
    doc=prior.build();m=doc.modelspace()
    shaft,key,segments=projection_segments(m)
    for a,b in segments:
        e=m.add_line(a,b,dxfattribs={'layer':'0'})
        mark(e,'assembly_annular_chamfer_projection',part=10,owner=shaft.dxf.handle,
             occluder=key.dxf.handle,source='existing chamfer silhouette endpoints; key16 interruption',schematic_only=True)
    for e in m.query('TEXT'):
        if e.dxf.text.startswith('修订06：'):
            e.dxf.text='修订07：补输出轴端整圈倒角投影；啮合待核；NTS示意，非制造图'
    return doc


def render_details(path):
    import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import Frontend
    from ezdxf.addons.drawing.config import Configuration, ColorPolicy, BackgroundPolicy, TextPolicy
    r=renderer
    doc=prior.b.ezdxf.readfile(path)
    for name,box in [('倒角局部',(620,715,757,855)),('啮合局部',(320,330,500,490))]:
        fig=plt.figure(figsize=(7,7));ax=fig.add_axes([.02,.02,.96,.96]);ax.set_axis_off()
        a,z=p(box[0],box[1]),p(box[2],box[3]);ax.set_xlim(a.x,z.x);ax.set_ylim(z.y,a.y);ax.set_aspect('equal')
        cfg=Configuration(color_policy=ColorPolicy.BLACK,background_policy=BackgroundPolicy.WHITE,text_policy=TextPolicy.FILLING)
        Frontend(r._make_context(doc,None),r.EngineeringBackend(ax,adjust_figure=False),config=cfg).draw_layout(doc.modelspace(),finalize=False)
        for ext in ('png','pdf'):fig.savefig(HERE/(name+'.'+ext),dpi=220,facecolor='white')
        plt.close(fig)


if __name__=='__main__':
    render_dxf=renderer
    before=prior.build()
    baseline=chamfer_issues(before.modelspace())
    assert len(baseline)==2,baseline
    doc=build();path=HERE/'完整减速箱_修订07_审阅版.dxf';doc.saveas(path)
    saved=prior.b.ezdxf.readfile(path);assert not saved.audit().has_errors
    assert not chamfer_issues(saved.modelspace())
    a=[e.dxf.text for e in before.modelspace().query('DIMENSION')]
    b=[e.dxf.text for e in saved.modelspace().query('DIMENSION')]
    assert len(a)==9 and a==b,(a,b)
    arrows=prior.b.old.audit_annotations(saved.modelspace(),required_arrows={e.dxf.handle:(1,2) for e in saved.modelspace().query('DIMENSION')})
    assert not arrows,arrows
    audit_spec=importlib.util.spec_from_file_location('revision07_checks',ROOT.parent/'scripts/drawing_checks.py')
    checks=importlib.util.module_from_spec(audit_spec);audit_spec.loader.exec_module(checks)
    findings=checks.audit_drawing(saved.modelspace())
    report={'baseline_missing_segments':baseline,'reopened_missing_segments':chamfer_issues(saved.modelspace()),
            'dimensions_before':a,'dimensions_after':b,'arrows':arrows,'drawing_audit':findings,
            'added_lines':2,'input_shaft':'No end chamfer exists in prior contour or source; unchanged',
            'pending':['gear mesh line identity and section ownership','bearing/case outlines require independent review'],
            'status':'local chamfer correction passed; not complete assembly acceptance'}
    (HERE/'检查.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
    render_dxf.render_many(path,[path.with_suffix('.png'),path.with_suffix('.pdf')],paper='A3',scale=1,margin=5)
    render_details(path)
    print(json.dumps(report,ensure_ascii=False,default=str))
