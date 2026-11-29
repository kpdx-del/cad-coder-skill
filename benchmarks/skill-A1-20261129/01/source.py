"""Independent CASE-A1 model and one projected engineering view.

Backend: unmodified cad 0.11.20 Sheet/View and build123d 0.13.
Native tol accepts magnitudes and rounds to two places; the public text
override preserves the supplied signed deviations while <> stays measured.
"""
import os
from pathlib import Path
import json
from build123d import (BuildPart, BuildSketch, Plane, Axis, Polygon, revolve,
                      Locations, SlotOverall, extrude, Mode, export_step)
from cad.eng_drawing import Sheet, eng_drawing

OUT = Path(os.environ['CAD_TRIAL_OUTPUT'])
OUT.mkdir(parents=True, exist_ok=True)


def shaft():
    with BuildPart() as p:
        with BuildSketch(Plane.XY):
            Polygon((0, 0), (0, 13), (2, 15), (40, 15), (40, 20),
                    (90, 20), (90, 12.5), (125, 12.5), (125, 0), align=None)
        revolve(axis=Axis.X)
        # Closed capsule pockets milled down from the +Z side.
        with BuildSketch(Plane.XY.offset(11)):
            with Locations((19, 0)):
                SlotOverall(24, 8)
        extrude(amount=10, mode=Mode.SUBTRACT)
        with BuildSketch(Plane.XY.offset(9.5)):
            with Locations((108, 0)):
                SlotOverall(20, 6)
        extrude(amount=10, mode=Mode.SUBTRACT)
    return p.part


@eng_drawing(out=OUT / 'CASE-A1.pdf')
def drawing():
    part = shaft()
    export_step(part, OUT / 'CASE-A1.step')
    sheet = Sheet('A3', scale=1, title='CASE-A1', material='', author='',
                  part_number='', revision='', text_height=3.5,
                  notes=['合成测试数据，非制造图'])
    v = sheet.view(part, 'top', at=(205, 155), label='',
                   hidden=True, centre_marks=True)
    # Linear diameter dimensions: only the diameter symbol and deviations
    # override the label; nominal values are measured by the native backend.
    v.dim((4, -15, 0), (4, 15, 0), orientation='v', offset=-24,
          text=r'%%c<>{\H0.714285714x;\S0^-0.021;}')
    v.dim((65, -20, 0), (65, 20, 0), orientation='v', offset=100,
          text=r'%%c<>{\H0.714285714x;\S+0.042^+0.026;}')
    v.dim((122, -12.5, 0), (122, 12.5, 0), orientation='v', offset=23,
          text=r'%%c<>{\H0.714285714x;\S0^-0.021;}')
    # Independent axial dimensions; the middle length is intentionally omitted.
    v.dim((0, 13, 0), (40, 15, 0), orientation='h', offset=20)
    v.dim((90, 12.5, 0), (125, 12.5, 0), orientation='h', offset=22.5)
    v.dim((0, -13, 0), (125, -12.5, 0), orientation='h', offset=-37)
    # Capsule lengths, widths and positions are model-coordinate measurements.
    v.dim((7, 0, 11), (31, 0, 11), orientation='h', offset=26)
    v.dim((19, -4, 11), (19, 4, 11), orientation='v', offset=-27)
    v.dim((0, 13, 0), (7, 0, 11), orientation='h', offset=39)
    v.dim((98, 0, 9.5), (118, 0, 9.5), orientation='h', offset=26)
    v.dim((108, -3, 9.5), (108, 3, 9.5), orientation='v', offset=27)
    v.dim((0, 13, 0), (98, 0, 9.5), orientation='h', offset=55)
    v.note('DEPTH 4', (19, -4, 11), offset=(-3, -23))
    v.note('DEPTH 3', (108, -3, 9.5), offset=(-5, -26))
    v.note('2 x 45%%d', (1, 14, 0), offset=(-12, 25))
    facts = {
        'bounds_mm': {'min': list(part.bounding_box().min), 'max': list(part.bounding_box().max)},
        'solid_count': len(part.solids()), 'volume_mm3': part.volume,
        'slots': [{'x_start': 7, 'length': 24, 'width': 8, 'floor_z': 11, 'depth': 4},
                  {'x_start': 98, 'length': 20, 'width': 6, 'floor_z': 9.5, 'depth': 3}],
        'deviations': {'30': [0, -0.021], '40': [0.042, 0.026], '25': [0, -0.021]},
        'tolerance_method': 'View.dim public text override with <> and MTEXT stack; native tol not used',
        'font': 'backend default; no public ISOCP/FangSong selection',
        'centerline': 'no public shaft-axis annotation API; automatic circle centre marks only',
        'dxf': 'not available from public Sheet API',
    }
    (OUT / 'model-facts.json').write_text(json.dumps(facts, ensure_ascii=False, indent=2), encoding='utf-8')
    return sheet


if __name__ == '__main__':
    drawing()
