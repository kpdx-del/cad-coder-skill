import sys
import unittest
from pathlib import Path
import ezdxf
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from drawing_checks import audit_drawing
from sketch_helpers import new_doc, dim_linear, datum_symbol

FIXTURES = Path(__file__).resolve().parents[1] / 'examples/phi60-review'


def arrow_errors(msp, required):
    return [i for i in audit_drawing(msp, required_arrows=required)
            if i['code'] == 'ANNOTATION_GEOMETRY']


class Phi60History(unittest.TestCase):
    def test_real_cli_historical_files_and_bad_requirement_format(self):
        import json
        import subprocess
        import tempfile
        cli = FIXTURES.parents[1] / 'scripts/drawing_checks.py'
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / 'report.json'
            for version, status in [('before', 1), ('after', 0)]:
                fixture = ezdxf.readfile(FIXTURES / (version + '.dxf'))
                dim, = fixture.modelspace()
                self.assertEqual(dim.dxf.handle, '9B')
                self.assertEqual({b.name for b in fixture.blocks if b.name.startswith('*D')},
                                 {dim.dxf.geometry}, 'unrelated source dimensions in published DXF')
                run = subprocess.run([sys.executable, str(cli), str(FIXTURES / (version + '.dxf')),
                                      '--required-arrows', str(FIXTURES / 'required-arrows.json'),
                                      '--report', str(report)], capture_output=True, text=True)
                self.assertEqual(run.returncode, status, run.stderr)
                findings = json.loads(report.read_text(encoding='utf-8'))['issues']
                self.assertEqual(any(i['severity'] == 'error' for i in findings), bool(status))
            bad = Path(tmp) / 'bad.json'
            bad.write_text('{"9B": [true]}', encoding='utf-8')
            run = subprocess.run([sys.executable, str(cli), str(FIXTURES / 'after.dxf'),
                                  '--required-arrows', str(bad), '--report', str(report)],
                                 capture_output=True, text=True)
            self.assertEqual(run.returncode, 2)
            self.assertIn('invalid --required-arrows', run.stderr)

    def test_saved_historical_bad_dimension_fails_normal_entry(self):
        msp = ezdxf.readfile(FIXTURES / 'before.dxf').modelspace()
        errors = arrow_errors(msp, {'9B': (1, 2)})
        self.assertEqual(len(errors), 2)
        self.assertTrue(all('disabled by style or blank block' in e['message'] for e in errors))

    def test_saved_historical_revision_passes(self):
        msp = ezdxf.readfile(FIXTURES / 'after.dxf').modelspace()
        self.assertEqual(arrow_errors(msp, {'9B': (1, 2)}), [])

    def test_removed_declared_dimension_does_not_pass(self):
        msp = ezdxf.readfile(FIXTURES / 'after.dxf').modelspace()
        msp.delete_entity(msp.query('DIMENSION')[0])
        self.assertIn('missing or unsupported', arrow_errors(msp, {'9B': (1, 2)})[0]['message'])

    def test_explicit_datum_replacement_is_not_forced_to_two_arrows(self):
        import importlib.util
        from ezdxf.math import Vec3
        spec = importlib.util.spec_from_file_location('legal_case', FIXTURES / 'build_legal_replacement.py')
        case = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(case)
        saved = ezdxf.readfile(FIXTURES / 'legal-replacement.dxf').modelspace()
        dim = saved.query('DIMENSION')[0]
        # Vertical diameter: end1 is lower ordinary arrow, end2 upper datum B.
        self.assertAlmostEqual(dim.dxf.defpoint2.y, -30)
        self.assertAlmostEqual(dim.dxf.defpoint3.y, 30)
        self.assertEqual(arrow_errors(saved, {dim.dxf.handle: (1,)}), [])
        self.assertTrue(arrow_errors(saved, {dim.dxf.handle: (1, 2)}))
        self.assertTrue(case.check_replacement(saved))
        triangle = saved.query('SOLID')[0]
        triangle.translate(10, 0, 0)
        self.assertFalse(case.check_replacement(saved))
        triangle.translate(-10, 0, 0)
        stem = next(line for line in saved.query('LINE')
                    if line.dxf.start.isclose(Vec3(-18, 34.2, 0)))
        original_end = stem.dxf.end
        stem.dxf.end = (-13.8, 34.2, 0)  # perpendicular to required collinear stem
        self.assertFalse(case.check_replacement(saved))
        stem.dxf.end = original_end
        self.assertTrue(case.check_replacement(saved))
        saved.delete_entity(triangle)
        self.assertFalse(case.check_replacement(saved))


if __name__ == '__main__':
    unittest.main()
