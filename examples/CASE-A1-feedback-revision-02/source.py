"""Independent CASE-A1 synthetic drawing; all technical values from case.txt."""
import os
import json
from pathlib import Path
import ezdxf
from sketch_helpers import new_doc, dim_linear, chamfer_note, audit_annotations
from typography import add_text, text_width
from drawing_checks import assert_ready, audit_drawing
from sheet import draw_sheet
from render_dxf import render_many

OUT = Path(os.environ['CAD_TRIAL_OUTPUT'])
OUT.mkdir(parents=True, exist_ok=True)

def supplied(value, statement):
    return {'value': value, 'source': {'kind': 'user', 'statement': statement}}

spec = {
    'mode': 'course', 'part_type': 'shaft', 'units': 'mm',
    'references': ['case.txt: CASE-A1 synthetic test; no manufacturing standard certification'],
    'conditions': {'keyway': True, 'datum_control': False, 'design_fit': False},
    'required': ['chamfer', 'keyway_start', 'diameter_deviations'],
    'parameters': {
        'diameters': supplied([30,40,25], 'case.txt three nominal diameters'),
        'axial_dimensions': supplied([40,35,125], 'case.txt independent axial lengths'),
        'middle_length': {'value': 50, 'source': {'kind':'formula', 'expression':'125-40-35', 'inputs':['axial_dimensions']}},
        'keyway_width': supplied([8,6], 'case.txt left/right slot widths'),
        'keyway_depth': supplied([4,3], 'case.txt left/right slot depths'),
        'keyway_length': supplied([24,20], 'case.txt left/right overall slot lengths'),
        'keyway_start': supplied([7,98], 'case.txt original slots measured from left end; retained as source geometry, right 98 no longer drawn'),
        'right_end_to_slot_right': {'value':7,'source':{'kind':'formula','expression':'125-98-20','inputs':['axial_dimensions','keyway_start','keyway_length'],'statement':'user approved right-end datum conversion; no tolerance inferred'}},
        'chamfer': supplied({'end':'left','size':2,'angle':45,'scope':'one circumferential edge'}, 'case.txt left full-circle chamfer'),
        'diameter_deviations': supplied([[0,-.021],[.042,.026],[0,-.021]], 'case.txt signed upper/lower deviations'),
    },
}
preflight = assert_ready(spec)
doc = new_doc(extension_gap=0.0)
msp = doc.modelspace()
draw_sheet(msp, 'A3', title='CASE-A1', scale='1:1')

X, Y = 145.0, 170.0
def p(x,y): return (X+x,Y+y)
def line(a,b,layer='0'):
    return msp.add_line(p(*a),p(*b),dxfattribs={'layer':layer})

# One side view: complete circumferential left chamfer and its projection edge.
vertices = [(0,-13),(2,-15),(40,-15),(40,-20),(90,-20),(90,-12.5),
            (125,-12.5),(125,12.5),(90,12.5),(90,20),(40,20),(40,15),(2,15),(0,13)]
contour = msp.add_lwpolyline([p(*v) for v in vertices], close=True)
line((2,-15),(2,15))
line((40,-15),(40,15))
line((90,-12.5),(90,12.5))

slots=[]
def slot(start,length,width):
    r=width/2; a=start+r; b=start+length-r
    line((a,r),(b,r)); line((a,-r),(b,-r))
    msp.add_arc(p(a,0),r,90,270,dxfattribs={'layer':'0'})
    msp.add_arc(p(b,0),r,270,90,dxfattribs={'layer':'0'})
    slots.append({'start':start,'length':length,'width':width,'arc_centers':[a,b]})
slot(7,24,8)
slot(98,20,6)

# Continuous dot-dash axis; width texts are moved outside intervals.
for a,b in [(-6,131)]:
    line((a,0),(b,0),'CENTER')

dimensions=[]
def dim(a,b,y,**kw):
    d=dim_linear(msp,p(*a),p(*b),offset=Y+a[1]-y,**kw)
    dimensions.append(d.dimension)
    return d

# Axial requirements: no independent 50 mm dimension.
dim((0,-13),(40,-15),130,witness_geometry=contour)
dim((90,-12.5),(125,-12.5),130,witness_geometry=contour)
dim((0,-13),(125,-12.5),115,witness_geometry=contour)

# Overall slot lengths, tangent positions at both semicircular ends.
dim((7,0),(31,0),207,arrows='inside')
dim((98,0),(118,0),207,arrows='inside')
# Short datum dimensions inside the longer shaft lengths.
# Right location uses the approved derived distance 125-98-20=7.
dim((0,-13),(7,0),142,text_location=p(-6,-26),arrows='outside')
dim((118,0),(125,-12.5),142,text_location=p(132,-26),arrows='outside')

# Widths sit beside the corresponding closed slot, keeping native measurement.
for x,w,dx,label_y in [(27,8,37.5,10),(115,6,132,8)]:
    d=dim_linear(msp,p(x,-w/2),p(x,w/2),offset=x-dx,angle=90,arrows='outside',text_location=p(dx-2,label_y))
    dimensions.append(d.dimension)

# Full native deviation fields; nominal text remains a measurement placeholder.
for x,r,at,up,lo in [(2,15,-45,0,-.021),(90,20,174,.042,.026),(125,12.5,147,0,-.021)]:
    d=dim_linear(msp,p(x,-r),p(x,r),offset=x-at,angle=90,text='φ<>',
                 upper=up,lower=lo,arrows='inside',witness_geometry=contour)
    dimensions.append(d.dimension)

# Arrow-bearing segment is exactly collinear with the real upper chamfer.
chamfer_note(msp,p(-65,-27),2,45,target=p(0,13),elbow=p(-40,-27),
             chamfer_edge=(p(0,13),p(2,15)))

def mixed_note(parts, xy):
    xx,yy=xy
    for text in parts:
        e=add_text(msp,text,(xx,yy))
        xx+=text_width(text,doc.styles.get(e.dxf.style).dxf.font,3.5)

# Depth cannot be directly dimensioned in this unsectioned top-of-keyway view.
# Unambiguous left/right notes preserve given depths without inventing a section.
mixed_note(['左槽深 ','4','；右槽深 ','3'],(145,56))
add_text(msp,'合成测试数据，非制造图',(145,237))

chains={'shaft_axis':[
    {'start':'left','end':'shoulder1','value':40,'function':'given left segment'},
    {'start':'shoulder2','end':'right','value':35,'function':'given right segment'},
    {'start':'left','end':'right','value':125,'function':'given overall'},
]}
dxf=OUT/'drawing.dxf'
doc.saveas(dxf)
reopened=ezdxf.readfile(dxf)
rmsp=reopened.modelspace()
required={d.dxf.handle:(1,2) for d in rmsp.query('DIMENSION')}
arrow_issues=audit_annotations(rmsp,required_arrows=required)
findings=audit_drawing(rmsp,chains=chains)
audit={'preflight':preflight,'arrows':arrow_issues,'drawing':findings,
       'ezdxf_audit_errors':len(reopened.audit().errors)}
(OUT/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
facts=[]
for d in rmsp.query('DIMENSION'):
    overrides=d.get_acad_dstyle(reopened.dimstyles.get(d.dxf.dimstyle))
    facts.append({'handle':d.dxf.handle,'measurement':d.get_measurement(),
                  'text':d.dxf.text,'overrides':overrides,
                  'defpoint2':list(d.dxf.defpoint2),'defpoint3':list(d.dxf.defpoint3)})
(OUT/'readback.json').write_text(json.dumps({'units':reopened.header['$INSUNITS'],
    'dimensions':facts,'slots':slots,'styles':{'CAD_TEXT':reopened.styles.get('CAD_TEXT').dxf.font,
    'CAD_CJK':reopened.styles.get('CAD_CJK').dxf.font},'axis_origin':[X,Y],
    'parameters':spec},ensure_ascii=False,indent=2),encoding='utf-8')
if arrow_issues:
    raise ValueError('Native annotation/arrow acceptance failed: '+repr(arrow_issues))
errors=[f for f in findings if f['severity']=='error']
if errors:
    raise ValueError('Drawing audit errors: '+repr(errors))
if audit['ezdxf_audit_errors']:
    raise ValueError('DXF structural audit errors')
# This example requires 2 mm clearance from the external width tail to
# the nearby diameter witness line; it is a layout choice, not a GB/T constant.
six = next(d for d in rmsp.query('DIMENSION') if abs(d.get_measurement()-6)<1e-6)
sx = six.dxf.defpoint.x
vertical = [e for e in reopened.blocks[six.dxf.geometry].query('LINE')
            if abs(e.dxf.start.x-sx)<1e-6 and abs(e.dxf.end.x-sx)<1e-6]
tail_top = max(max(e.dxf.start.y,e.dxf.end.y) for e in vertical)
tail_clearance = Y + 12.5 - tail_top
if tail_clearance < 2.0:
    raise ValueError('Width-6 tail approaches neighboring witness line: '+str(tail_clearance))
(OUT/'tail-clearance.json').write_text(json.dumps({'minimum_mm':2.0,'actual_mm':tail_clearance,
    'tail_top_y':tail_top,'neighbor_y':Y+12.5},indent=2),encoding='utf-8')

render_many(dxf,[OUT/'drawing.pdf'],paper='A3',scale=1,margin=0,doc=reopened)
print(json.dumps({'pdf':str(OUT/'drawing.pdf'),'dimension_count':len(facts),'audit':audit},ensure_ascii=False))

# Render the actual PDF back to pixels at 200 dpi, not a second DXF route.
import pypdfium2 as pdfium
pdf=pdfium.PdfDocument(str(OUT/'drawing.pdf'))
page=pdf[0]
bitmap=page.render(scale=200/72)
im=bitmap.to_pil()
im.save(OUT/'preview.png')
# Sheet coordinates to raster coordinates (mm, origin bottom left).
def crop_mm(name, bounds):
    x0,y0,x1,y1=bounds
    f=200/25.4
    im.crop((round(x0*f),round((297-y1)*f),round(x1*f),round((297-y0)*f))).save(OUT/name)
crop_mm('detail-left.png',(75,105,200,218))
crop_mm('detail-right.png',(225,105,335,218))
