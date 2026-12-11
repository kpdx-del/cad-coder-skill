"""Course requirements must survive export and DXF readback."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ezdxf
from cad_job import render_job
from drawing_checks import assert_ready, audit_course_delivery, mark_course_view, validate_inputs
from sheet import draw_sheet
from sketch_helpers import new_doc


def spec():
    return {"part_type": "shaft", "units": "mm", "mode": "course", "references": ["test brief"],
            "parameters": {key: {"value": value, "source": {"kind": "user", "statement": "test brief"}}
                           for key, value in {"diameters": [20], "axial_dimensions": [50]}.items()}}


class CourseLayoutTests(unittest.TestCase):
    def test_unknowns_prompt_only_missing_course_fields(self):
        draft = spec()
        draft["course_layout"] = {"paper": "A3", "source": "brief, p. 1"}
        with self.assertRaisesRegex(ValueError, "views"):
            assert_ready(draft)
        self.assertEqual([(f["entity"], f["severity"]) for f in assert_ready(draft, formal=False)],
                         [("views", "warning")])
        draft["course_layout"].update(views=["front"])
        self.assertEqual(assert_ready(draft), [])
        draft["course_layout"]["views"] = ["front", "front"]
        self.assertEqual([i["code"] for i in validate_inputs(draft)], ["COURSE_VIEWS"])
        del draft["course_layout"]
        draft["mode"] = "engineering"
        self.assertEqual(assert_ready(draft), [])

    def test_named_views_missing_extra_and_unknown(self):
        doc = new_doc()
        m = doc.modelspace()
        layout = {"paper": "A4", "views": ["front", "section-C"], "source": "test brief", "only_views": True}
        def codes():
            return {i["code"] for i in audit_course_delivery(m, layout)}
        self.assertIn("COURSE_VIEWS_UNVERIFIED", codes())
        mark_course_view(m.add_line((0,0), (5,0)), "front")
        mark_course_view(m.add_circle((20,0), 2), "section-D")
        self.assertEqual(codes(), {"COURSE_VIEW_MISSING", "COURSE_VIEW_EXTRA", "COURSE_PAPER_UNVERIFIED"})
        doc.layers.new("hidden_view").off()
        mark_course_view(m.add_circle((30,20), 3, dxfattribs={"layer":"hidden_view"}), "section-C")
        self.assertIn("COURSE_VIEW_MISSING", codes())
        layout["only_views"] = False
        self.assertNotIn("COURSE_VIEW_EXTRA", codes())

    def test_frame_and_pdf_orientation_and_cache(self):
        layout = {"paper": "A4", "orientation": "portrait", "views": ["front"], "source": "test brief"}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "course.dxf"
            doc = new_doc()
            m = doc.modelspace()
            self.assertEqual(draw_sheet(m, "A4", orientation="portrait"), (25,5,205,292))
            mark_course_view(m.add_line((40,75), (100,75)), "front")
            doc.saveas(path)
            m = ezdxf.readfile(path).modelspace()
            args = dict(paper="A4", margin=0)
            result = render_job(path, root, ["pdf"], orientation="portrait", **args)
            pdf = result["outputs"][0]
            self.assertEqual(audit_course_delivery(m, layout, pdf=pdf), [])
            self.assertEqual(audit_course_delivery(m, {**layout,"orientation":"landscape"}, pdf=pdf)[0]["code"],
                             "COURSE_PAGE_SIZE")
            from pypdf import PdfReader, PdfWriter
            writer = PdfWriter()
            page = writer.add_page(PdfReader(pdf).pages[0])
            page.cropbox.upper_right = (140, 140)
            cropped = root / "cropped.pdf"
            writer.write(cropped)
            self.assertIn("COURSE_PAGE_CROPPED", [x["code"] for x in audit_course_delivery(m, layout, pdf=cropped)])
            with self.assertRaisesRegex(ValueError, "does not fit"):
                render_job(path, root, ["pdf"], orientation="landscape", **args)
            self.assertTrue(render_job(path, root, ["pdf"], orientation="portrait", **args)["cache_hit"])
