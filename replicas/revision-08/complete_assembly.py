"""Revision08: user-confirmed gear mesh, NTS illustration only."""
from pathlib import Path
import importlib.util, sys, json
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent; ROOT=HERE.parent
spec=importlib.util.spec_from_file_location('assembly_revision07',ROOT/'revision-07/complete_assembly.py')
prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
p,V,meta,mark=prior.p,prior.V,prior.meta,prior.mark
ezdxf=prior.prior.b.ezdxf


def restore_mesh(m):
    """User-confirmed topology; x445 is explicitly an NTS layout choice."""
    from ezdxf.math.clipping import ConvexClippingPolygon2d
    from ezdxf.path import make_path
    # Keep the existing x451 pitch and x457 pinion tip anchors. The opposite
    # tip is placed at x445 for a readable overlapping rectangle, not a radius.
    for e in list(m.query('LINE[layer=="THIN"]')):
        if any(V(e.dxf.start).isclose(p(x,350)) and V(e.dxf.end).isclose(p(x,472)) for x in (455,461)):
            m.delete_entity(e)
    points=[p(445,353),p(445,469),p(457,469),p(457,353)]
    strip=m.add_lwpolyline(points,close=True)
    mark(strip,'gear_mesh_tip_envelope',left_part=12,right_part=5,
         pitch_x=451,nts_layout=[445,353,457,469],
         source='user-confirmed closed overlap; existing pitch/pinion anchors; no manufacturing radius inferred')
    # The right side already coincides with the visible pinion tip. Avoid
    # drawing this shared edge a second time: the closed envelope is hidden
    # topology, with only its three missing visible sides emitted separately.
    strip.dxf.layer='PART_TOPOLOGY'
    for a,b in ((points[0],points[1]),(points[1],points[2]),(points[3],points[0])):
        line=m.add_line(a,b)
        mark(line,'gear_mesh_tip_boundary',left_part=12,right_part=5)
    # The local longitudinal cutaway must not hatch through the tooth band.
    # Remove only the actual rectangular overlap, retaining the pinion's
    # material above and below it. Three disjoint clips describe its outside.
    clips=[ConvexClippingPolygon2d([p(a,b),p(c,b),p(c,d),p(a,d)])
           for a,b,c,d in ((0,0,445,981),(445,0,1200,353),(445,469,1200,981))]
    hatch=next(h for h in m.query('HATCH') if meta(h).get('kind')=='assembly_section' and meta(h).get('part')==5)
    boundary=m.doc.entitydb[meta(hatch)['boundary']]
    polygon=[V(q) for q in boundary.get_points('xy')]
    curve=next(e for e in m.query('SPLINE[layer=="THIN"]') if len(e.fit_points) and
               V(e.fit_points[0]).isclose(p(443,347)) and V(e.fit_points[-1]).isclose(p(450,474)))
    samples=[V(q) for q in make_path(curve).flattening(.005)]
    # The hatch and the visible break boundary use the same sampled curve.
    polygon=samples+polygon[-2:]
    clipped=[region for clip in clips for region in clip.clip_polygon(polygon)]
    boundary.set_points(clipped[0])
    hatch.paths.clear()
    boundaries=[]
    for i,region in enumerate(clipped):
        face=boundary if i==0 else m.add_lwpolyline(region,close=True,dxfattribs={'layer':'PART_TOPOLOGY'})
        mark(face,'assembly_section_region',part=5,hatch=hatch.dxf.handle)
        boundaries.append(face.dxf.handle)
        hatch.paths.add_polyline_path(region,is_closed=True,flags=1)
    mark(hatch,'assembly_section',part=5,boundary=boundaries[0],boundaries=boundaries)
    for a,b in zip(samples,samples[1:]):
        for clip in clips:
            for start,end in clip.clip_line(a,b):
                m.add_line(start,end,dxfattribs={'layer':'THIN'})
    m.delete_entity(curve)


def build():
    doc=prior.build();m=doc.modelspace()
    restore_mesh(m)
    fit=next(e for e in m.query('DIMENSION') if e.dxf.text=='φ50H7/p6')
    from typography import text_rect
    old_box=next(text_rect(e) for e in fit.virtual_entities() if e.dxftype()=='MTEXT')
    axis_x=p(688,0).x
    axis=[e for e in m.query('LINE[layer=="CENTER"]')
          if abs(e.dxf.start.x-axis_x)<1e-7 and abs(e.dxf.end.x-axis_x)<1e-7]
    below=[e for e in axis if 0 <= old_box[1]-max(e.dxf.start.y,e.dxf.end.y) < 1]
    above=[e for e in axis if 0 <= min(e.dxf.start.y,e.dxf.end.y)-old_box[3] < 1]
    if len(below)==len(above)==1:
        # Restore the old text gap before making the new gap at the new label.
        y0=min(below[0].dxf.start.y,below[0].dxf.end.y)
        y1=max(above[0].dxf.start.y,above[0].dxf.end.y)
        m.delete_entity(below[0]);m.delete_entity(above[0])
        m.add_line((axis_x,y0),(axis_x,y1),dxfattribs={'layer':'CENTER'})
    fit.dxf.defpoint=p(688,485)
    override=fit.override()
    # Keep the complete label in the clear space below the key; no extra
    # diagonal leader crossing either key or shaft outlines.
    override.set_location(p(688,480),leader=False,relative=False)
    override.render()
    bounds=[text_rect(e) for e in fit.virtual_entities() if e.dxftype() in ('TEXT','MTEXT')]
    low=min(b[1] for b in bounds)-.8
    high=max(b[3] for b in bounds)+.8
    axis_x=p(688,0).x
    for line in list(m.query('LINE[layer=="CENTER"]')):
        a,b=V(line.dxf.start),V(line.dxf.end)
        if abs(a.x-axis_x)>1e-7 or abs(b.x-axis_x)>1e-7:
            continue
        start,end=sorted((a.y,b.y))
        if start<high and end>low:
            m.delete_entity(line)
            for y0,y1 in ((start,min(low,end)),(max(high,start),end)):
                if y1>y0:
                    m.add_line((axis_x,y0),(axis_x,y1),dxfattribs={'layer':'CENTER'})
    for e in m.query('TEXT'):
        if e.dxf.text.startswith('修订07：'):
            e.dxf.text='修订08：啮合边界及轴端倒角投影；NTS示意，非制造图'
    return doc


def render_details(path):
    import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import Frontend
    from ezdxf.addons.drawing.config import Configuration,ColorPolicy,BackgroundPolicy,TextPolicy
    doc=ezdxf.readfile(path);r=prior.renderer
    for name,box in [('倒角局部',(620,710,757,880)),('啮合局部',(320,330,500,490)),('配合局部',(580,335,790,530))]:
        fig=plt.figure(figsize=(7,7));ax=fig.add_axes([.02,.02,.96,.96]);ax.set_axis_off()
        cfg=Configuration(color_policy=ColorPolicy.BLACK,background_policy=BackgroundPolicy.WHITE,text_policy=TextPolicy.FILLING)
        Frontend(r._make_context(doc,None),r.EngineeringBackend(ax,adjust_figure=False),config=cfg).draw_layout(doc.modelspace(),finalize=False)
        a,z=p(box[0],box[1]),p(box[2],box[3]);ax.set_xlim(a.x,z.x);ax.set_ylim(z.y,a.y);ax.set_aspect('equal',adjustable='box')
        for ext in ('png','pdf'):fig.savefig(HERE/(name+'.'+ext),dpi=220,facecolor='white')
        plt.close(fig)


if __name__=='__main__':
    doc=build();path=HERE/'完整减速箱_修订08_审阅版.dxf';doc.saveas(path)
    saved=ezdxf.readfile(path)
    assert not saved.audit().has_errors
    from sketch_helpers import audit_annotations
    from drawing_checks import audit_drawing
    old=prior.build()
    before=[e.dxf.text for e in old.modelspace().query('DIMENSION')]
    after=[e.dxf.text for e in saved.modelspace().query('DIMENSION')]
    assert before==after and len(after)==9
    arrows=audit_annotations(saved.modelspace(),required_arrows={e.dxf.handle:(1,2) for e in saved.modelspace().query('DIMENSION')})
    assert not arrows,arrows
    assert not prior.chamfer_issues(saved.modelspace())
    report={'dimensions_before':before,'dimensions_after':after,'arrow_issues':arrows,
            'chamfer_issues':prior.chamfer_issues(saved.modelspace()),
            'drawing_audit':audit_drawing(saved.modelspace()),
            'mesh_layout':'NTS x445(left big gear tip), x451(pitch), x457(right pinion tip); y353..469',
            'status':'local revision for user visual review; not full assembly acceptance'}
    (HERE/'检查.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    prior.renderer.render_many(path,[path.with_suffix('.png'),path.with_suffix('.pdf')],paper='A3',scale=1,margin=5)
    render_details(path)
    print(path)
