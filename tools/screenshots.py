# -*- coding: utf-8 -*-
"""
Renders the preview images in docs/ without LinuxCNC (Qt offscreen).

    WOP_PATH=~/wop QT_QPA_PLATFORM=offscreen python3 tools/screenshots.py [en|de]

Without an argument both languages are rendered (one process each).
A small example job is built in a temporary folder; nothing is written to the
repo except the PNG files in docs/.
"""
import os
import subprocess
import sys
import tempfile
import types
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TAB = REPO / "user_tabs" / "wop_cam"
DOCS = REPO / "docs"


def render(lang):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    tmp = Path(tempfile.mkdtemp())
    os.environ["XDG_CONFIG_HOME"] = str(tmp / "config")
    os.environ.pop("INI_FILE_NAME", None)
    ini = tmp / "machine.ini"
    ini.write_text("[WOP_CAM]\nLANGUAGE = %s\nTOOL_TABLE = %s\nJOB_DIR = %s\n"
                   % (lang, REPO / "examples" / "tool.tbl", tmp / "jobs"), encoding="utf-8")
    os.environ["WOPCAM_INI"] = str(ini)

    # stubs: qtpyvcp logger
    for name in ("qtpyvcp", "qtpyvcp.utilities"):
        sys.modules[name] = types.ModuleType(name)
    logger = types.ModuleType("qtpyvcp.utilities.logger")
    logger.getLogger = __import__("logging").getLogger
    sys.modules["qtpyvcp.utilities.logger"] = logger
    sys.modules["qtpyvcp.utilities"].logger = logger

    from qtpy.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    sys.path.insert(0, str(TAB))
    import wop_cam
    if wop_cam.WOP_ERROR:
        print(wop_cam.WOP_ERROR)
        return 1
    from dataclasses import replace
    from wop.ui.block_forms import set_value
    wb = wop_cam.wb

    tab = wop_cam.UserTab()
    tab.resize(1645, 619)
    m = tab.model
    m.run_in_background(None)                 # plan at once (no thread) for the pictures
    m.add_block("facing")
    rows = [wb.ContourRow(14, 0), wb.ContourRow(18, -2), wb.ContourRow(18, -18, corner="R", corner_size=1),
            wb.ContourRow(26, -18, corner="C", corner_size=0.5), wb.ContourRow(26, -34), wb.ContourRow(30, -36)]
    cid = m.new_contour()
    m.set_contour(replace(wb.contour_from_rows(rows, cid, "x"), name=wop_cam.T("Contour") + " 1"))
    i = m.add_block("turning_contour")
    m.replace_block(i, set_value(m.blocks[i], ("contour_id",), cid))
    j = m.add_block("drilling")
    m.replace_block(j, set_value(m.blocks[j], ("tool_number",), 50))
    (tmp / "jobs").mkdir(parents=True, exist_ok=True)
    m.save(tmp / "jobs" / "example.wop.json")
    m.plan()
    m.select(i)
    tab._mode = "block"
    tab._refresh_all()
    app.processEvents()
    DOCS.mkdir(exist_ok=True)
    tab.grab().save(str(DOCS / f"wop_cam_{lang}.png"))

    dlg = wop_cam.ContourDialog(tab, m, cid)
    dlg.resize(1560, 600)
    app.processEvents()
    dlg.grab().save(str(DOCS / f"contours_{lang}.png"))

    tools = wop_cam.ToolsDialog(tab, m)
    tools._from_linuxcnc()
    app.processEvents()
    tools.grab().save(str(DOCS / f"tools_{lang}.png"))
    print("written", lang)
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.exit(render(sys.argv[1]))
    for lang in ("en", "de"):
        subprocess.check_call([sys.executable, __file__, lang])
