# -*- coding: utf-8 -*-
"""
Tests without Qt and without LinuxCNC (WOP must be installed, see README).

    WOP_PATH=~/wop python3 -m unittest discover -s tests -v
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TAB = REPO / "user_tabs" / "wop_cam"
sys.path.insert(0, str(TAB))

TMP = Path(tempfile.mkdtemp())
os.environ.setdefault("XDG_CONFIG_HOME", str(TMP / "config"))      # WOP settings away from the user's
os.environ.pop("INI_FILE_NAME", None)
INI = TMP / "test.ini"
INI.write_text(
    "[WOP_CAM]\n"
    f"TOOL_TABLE = {REPO / 'examples' / 'tool.tbl'}\n"
    f"JOB_DIR = {TMP / 'jobs'}\n"
    "[HAL]\n", encoding="utf-8")
os.environ["WOPCAM_INI"] = str(INI)

from wopcam import config  # noqa: E402
from wopcam import bridge as wb  # noqa: E402
from wopcam import i18n  # noqa: E402


class ToolTable(unittest.TestCase):
    def test_types_from_comments(self):
        tools, notes, _path = wb.tools_from_linuxcnc()
        kinds = {t.number: t.kind for t in tools}
        self.assertEqual(kinds[1], "turning")
        self.assertEqual(kinds[20], "boring")
        self.assertEqual(kinds[30], "groove")
        self.assertEqual(kinds[40], "thread")
        self.assertEqual(kinds[50], "drill")
        self.assertEqual(kinds[60], "groove")
        self.assertAlmostEqual([t for t in tools if t.number == 1][0].nose_radius_mm, 0.4, places=3)
        self.assertTrue(all(t.offset_number == t.number for t in tools))

    def test_types_from_ranges(self):
        old = config.get()
        cfg = config.Config({"TOOL_TYPES": "turning 1-19, drill 50-59", "TOOL_TABLE": str(REPO / "examples" / "tool.tbl")})
        config.set(cfg)
        try:
            tools, notes, _path = wb.tools_from_linuxcnc()
            self.assertEqual(sorted(t.number for t in tools), [1, 2, 3, 50])
            self.assertTrue(any("T20" in n for n in notes))
        finally:
            config.set(old)

    def test_glued_words_and_inch_warning(self):
        tbl = TMP / "odd.tbl"
        tbl.write_text("T1 P1 X0 Z0 I+90.000A000 J+90 D+0.0312 Q2 ; turning\nnonsense\n", encoding="utf-8")
        tools, notes, _path = wb.tools_from_linuxcnc(tbl)
        self.assertEqual([t.number for t in tools], [1])
        self.assertTrue(any("inch" in n for n in notes))
        self.assertTrue(any("line 2" in n for n in notes))


class ContourTable(unittest.TestCase):
    def test_roundtrip(self):
        # WOP rounds/chamfers only between two straight lines
        rows = [wb.ContourRow(16, 0), wb.ContourRow(20, -2, corner="C", corner_size=0.5),
                wb.ContourRow(20, -15, corner="R", corner_size=1), wb.ContourRow(28, -15),
                wb.ContourRow(28, -30, "arc", arc_radius=30), wb.ContourRow(30, -35)]
        c = wb.contour_from_rows(rows, "k1", "test")
        back = wb.rows_from_contour(c)
        self.assertEqual([(r.dia, r.z, r.kind, r.corner) for r in back], [(r.dia, r.z, r.kind, r.corner) for r in rows])

    def test_zero_length_row(self):
        rows = [wb.ContourRow(20, 0), wb.ContourRow(20, -20), wb.ContourRow(20, -20)]
        with self.assertRaises(wb.ContourError) as ctx:
            wb.contour_from_rows(rows, "k", "x")
        self.assertEqual(ctx.exception.index, 2)


class PlanAndExport(unittest.TestCase):
    def _job(self):
        m = wb.TabModel(settings_path=TMP / "config" / "settings.json")
        wb.apply_linuxcnc_tools(m)
        m.add_block("facing")
        c = wb.contour_from_rows([wb.ContourRow(16, 0), wb.ContourRow(20, -2), wb.ContourRow(20, -20),
                                  wb.ContourRow(28, -20), wb.ContourRow(28, -35)], "", "x")
        cid = m.new_contour()
        from dataclasses import replace
        m.set_contour(replace(c, contour_id=cid, name="shaft"))
        i = m.add_block("turning_contour")
        from wop.ui.block_forms import set_value
        m.replace_block(i, set_value(m.blocks[i], ("contour_id",), cid))
        return m

    def test_plan_only_on_request(self):
        m = self._job()
        self.assertFalse(m.plan_is_current)
        m.plan()
        self.assertTrue(m.plan_is_current, m.analysis.error)
        m.add_block("drilling")
        self.assertFalse(m.plan_is_current)

    def test_export_en_and_de(self):
        for lang in ("en", "de"):
            i18n.set_language(lang)
            m = self._job()
            m.plan()
            ngc = TMP / f"part_{lang}.ngc"
            res = wb.export_job(m, ngc, accept_remedies=True)
            self.assertTrue(ngc.read_text().startswith("("))
            sheet = res.sheet.read_text(encoding="utf-8")
            self.assertIn("<svg", sheet)
            self.assertIn("Arbeitsplan" if lang == "de" else "Operations", sheet)
        i18n.set_language("en")


if __name__ == "__main__":
    unittest.main()
