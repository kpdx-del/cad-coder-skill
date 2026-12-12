"""Portable DXF font settings. The default names need not be installed on CI."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import ezdxf

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from repair_dxf import repair_dxf
from sketch_helpers import new_doc
from typography import add_text, drawing_fonts


class FontConfigTests(unittest.TestCase):
    def test_production_defaults_and_invalid_override(self):
        with patch.dict(os.environ):
            os.environ.pop("CAD_TEXT_FONT", None)
            os.environ.pop("CAD_CJK_FONT", None)
            self.assertEqual(drawing_fonts(), ("isocp___.ttf", "simfang.ttf"))
            os.environ["CAD_CJK_FONT"] = " "
            with self.assertRaises(ValueError):
                new_doc()
            os.environ["CAD_CJK_FONT"] = "missing-cjk-01234.ttf"
            with self.assertRaisesRegex(FileNotFoundError, "missing-cjk-01234"):
                new_doc(font="DejaVuSans.ttf")

    def test_overrides_are_independent_and_repair_roundtrips(self):
        # The repository's normal CJK face on this host must cover these words.
        cjk = drawing_fonts()[1]
        with patch.dict(os.environ, CAD_TEXT_FONT="DejaVuSerif.ttf", CAD_CJK_FONT=cjk):
            doc = new_doc(font="DejaVuSans.ttf")
            self.assertEqual(doc.styles.get("CAD_TEXT").dxf.font, "DejaVuSans.ttf")
            self.assertEqual(doc.styles.get("CAD_CJK").dxf.font, Path(cjk).name)
            add_text(doc.modelspace(), "工程图", (0, 0))
            add_text(doc.modelspace(), "Ø±°×−", (0, 10))
            with tempfile.TemporaryDirectory() as folder:
                source = Path(folder) / "source.dxf"
                output = Path(folder) / "repaired.dxf"
                doc.saveas(source)
                before = source.read_bytes()
                repair_dxf(source, output)
                reread = ezdxf.readfile(output)
                self.assertEqual(reread.styles.get("CAD_TEXT").dxf.font, "DejaVuSerif.ttf")
                self.assertEqual(reread.styles.get("CAD_CJK").dxf.font, Path(cjk).name)
                self.assertEqual(source.read_bytes(), before)
            os.environ["CAD_CJK_FONT"] = "unavailable-font.ttf"
            custom = new_doc(cjk_font=cjk)
            self.assertEqual(custom.styles.get("CAD_TEXT").dxf.font, "DejaVuSerif.ttf")
            self.assertEqual(custom.styles.get("CAD_CJK").dxf.font, Path(cjk).name)
