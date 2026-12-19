# -*- coding: utf-8 -*-
# -----------------------------------------------------------------------------
#  WOP CAM tab for Probe Basic Lathe – conversational lathe programming at the
#  machine, with WOP (Workshop Optimised Programming) as the planning core.
#
#  Left  : job (new/open/save) + operation list (setup, blocks)
#  Middle: form of the selected entry (tap = number pad, keyboard types directly)
#  Right : 2D preview, messages, PLAN, GENERATE & LOAD
#
#  Planning runs only on request (in a background thread). GENERATE writes
#  <job>.ngc and <job>.html (setup sheet) into [WOP_CAM] JOB_DIR and loads the
#  program. Settings: INI section [WOP_CAM], see README.md.
#
#  Copyright (C) 2026 EderenBarnworks – GPL-3.0-or-later, see LICENSE.
#  WOP: MIT licence, (c) LooksAboutRight – installed separately, not part of this repo.
# -----------------------------------------------------------------------------
import os
import sys
import traceback
from pathlib import Path

from qtpy import uic
from qtpy.QtCore import Qt, QTimer, QRectF, QPointF, Signal
from qtpy.QtGui import QPainter, QPainterPath, QPen, QColor
from qtpy.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton, QListWidget, QListWidgetItem,
    QLineEdit, QComboBox, QScrollArea, QFrame, QTextEdit, QDialog, QMenu, QMessageBox, QInputDialog,
    QTableWidget, QTableWidgetItem, QAbstractItemView, QHeaderView, QSizePolicy,
)

try:
    from qtpyvcp.utilities import logger
    LOG = logger.getLogger(__name__)
except Exception:  # noqa: BLE001 - also testable outside Probe Basic
    import logging
    LOG = logging.getLogger(__name__)

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from wopcam import config                       # noqa: E402
from wopcam.i18n import T, set_language         # noqa: E402

CFG = config.get()
set_language(CFG.language)

WOP_ERROR = ""
try:
    from wopcam import bridge as wb
    from qtpy.QtSvg import QSvgRenderer
    from wop.core.contour import ContourError
    from wop.core.geometry import segments_to_polyline
    from wop.core.program_model.touched import SETUP_OWNER
    from wop.core.program_model.units import XInputMode
    from wop.ui.block_forms import (
        FieldKind, FormError, form_for, from_display, get_value, parse_text, set_value, to_display,
    )
    from wop.ui.qt.background import BackgroundRunner
except Exception:  # noqa: BLE001 - the tab shows the error instead of stopping Probe Basic
    WOP_ERROR = traceback.format_exc()

FONT = '"Probe Basic Bebas Mono"'
STYLE = """
QWidget#wopCamTab { background: #2e3436; }
QDialog { background: #2e3436; }
QWidget#formPage { background: #2e3436; }
QScrollArea { background: #2e3436; border: none; }
QLabel { color: #f2f2f2; font-size: 13pt; background: transparent; }
QLabel#title { font: 16pt %(f)s; color: white; }
QLabel#formTitle { font: 15pt %(f)s; color: #8ec5ff; }
QLabel#heading { font-size: 12pt; font-weight: bold; color: #f0c674; padding-top: 6px; }
QLabel#status { font: 16pt %(f)s; padding: 4px 10px; border-radius: 4px; }
QPushButton { font: 13pt %(f)s; min-height: 42px; padding: 0 8px; }
QPushButton:checked { background: #3d7a3d; color: white; }
QPushButton#plan, QPushButton#make { min-height: 56px; font-size: 16pt; }
QListWidget { font-size: 14pt; color: #eee; background: #1f2325; }
QListWidget::item { min-height: 44px; border-bottom: 1px solid #3a3f41; }
QListWidget::item:selected { background: #2f5f8f; }
QLineEdit { font-size: 14pt; min-height: 38px; color: black; background: white; }
QLineEdit:disabled { background: #888; color: #222; }
QComboBox { font-size: 13pt; min-height: 38px; }
QComboBox QAbstractItemView { font-size: 15pt; }
QComboBox QAbstractItemView::item { min-height: 44px; }
QTextEdit { font-size: 12pt; background: #1f2325; color: #ddd; }
QTableWidget { font-size: 14pt; background: white; color: black; }
QHeaderView::section { font-size: 12pt; }
""" % {"f": FONT}

# Field names (path in WOP's data model -> English label, translated with T());
# fields not listed show WOP's own label.
LABELS = {
    ("name",): "Name", ("title",): "Title", ("tool_number",): "Tool", ("contour_id",): "Contour",
    ("style",): "Strategy", ("side",): "Side", ("pass_direction",): "Cutting direction",
    ("spindle", "direction"): "Spindle direction", ("spindle", "mode"): "Spindle mode",
    ("spindle", "value"): "Speed / Vc", ("spindle", "rpm_limit"): "Speed limit",
    ("feed_mm_per_rev",): "Feed", ("depth_of_cut_mm",): "Depth of cut",
    ("finish_allowance_mm",): "Finish allowance", ("finish_pass",): "Finishing pass",
    ("finish_feed_mm_per_rev",): "Finishing feed", ("finish_spindle_value",): "Finishing speed / Vc",
    ("cutter_compensation",): "Cutter compensation", ("plunge_feed_mm_per_rev",): "Plunge feed",
    ("plunge_depth_of_cut_mm",): "Plunge depth of cut", ("min_free_angle_deg",): "Min. clearance angle",
    ("coolant",): "Coolant", ("material",): "Material", ("outer_diameter_mm",): "Stock outside",
    ("inner_diameter_mm",): "Stock inside", ("length_outside_mm",): "Stick-out", ("length_mm",): "Stock length",
    ("front_z_mm",): "Stock front Z", ("safe_radius_mm",): "Safe position X", ("safe_z_mm",): "Safe position Z",
    ("clearance_mm",): "Clearance", ("change_radius_mm",): "Tool change X", ("change_z_mm",): "Tool change Z",
    ("machine",): "Machine", ("work_offset",): "Work offset", ("x_mode",): "X values",
    ("depth_z_mm",): "Depth (absolute Z)", ("peck_depth_mm",): "Peck depth", ("dwell_s",): "Dwell",
    ("drill_mode",): "Drill mode", ("pitch_mm",): "Pitch", ("designation",): "Thread (e.g. M30x1.5)",
    ("start_z_mm",): "Start Z", ("end_z_mm",): "End Z", ("target_radius_mm",): "Target", ("taper_deg",): "Taper (angle)",
    ("overtravel_mm",): "Overtravel past centre", ("target_z_mm",): "Target Z",
    ("stock_runs_through",): "Bar stock (unlimited)", ("workholding",): "Workholding", ("jaw_anchor",): "Jaw point",
    ("grip_inside",): "Gripped inside",
}


def _fmt(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return T("YES") if value else T("NO")
    if isinstance(value, float):
        text = f"{value:.4f}".rstrip("0").rstrip(".")
        return "0" if text in ("-0", "") else text
    return str(value)


# =============================================================================
#  Number pad
# =============================================================================
class NumpadDialog(QDialog):
    def __init__(self, parent, title, text):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setStyleSheet("QPushButton { font: 20pt %s; min-width: 86px; min-height: 64px; }"
                           "QLineEdit { font-size: 22pt; min-height: 56px; }"
                           "QLabel { font-size: 15pt; }" % FONT)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(title))
        self.edit = QLineEdit(text)
        self.edit.selectAll()
        lay.addWidget(self.edit)
        grid = QGridLayout()
        self._cancel, self._ok = T("CANCEL"), T("OK")
        keys = [("7", 0, 0), ("8", 0, 1), ("9", 0, 2), ("←", 0, 3),
                ("4", 1, 0), ("5", 1, 1), ("6", 1, 2), ("C", 1, 3),
                ("1", 2, 0), ("2", 2, 1), ("3", 2, 2), ("±", 2, 3),
                ("0", 3, 0), (".", 3, 1), (self._cancel, 3, 2), (self._ok, 3, 3)]
        for key, r, c in keys:
            b = QPushButton(key)
            b.setFocusPolicy(Qt.NoFocus)
            b.clicked.connect(lambda _=False, k=key: self._key(k))
            grid.addWidget(b, r, c)
        lay.addLayout(grid)
        self.edit.returnPressed.connect(self.accept)
        self._fresh = True

    def _key(self, k):
        e = self.edit
        if k == self._ok:
            self.accept()
        elif k == self._cancel:
            self.reject()
        elif k == "C":
            e.clear()
        elif k == "←":
            e.backspace()
        elif k == "±":
            t = e.text()
            e.setText(t[1:] if t.startswith("-") else "-" + t)
        else:
            if self._fresh and e.hasSelectedText():
                e.clear()
            e.insert(k)
        self._fresh = False

    def text(self):
        return self.edit.text()


class NumberEdit(QLineEdit):
    """Number field: tap opens the number pad, the keyboard types directly; Enter = take + next field."""
    committed = Signal(str)

    def __init__(self, title, text, parent=None):
        super().__init__(text, parent)
        self._title = title
        self._last = text
        self._pad_open = False
        self.editingFinished.connect(self._finish)

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        if self.isEnabled() and not self._pad_open:
            self._pad_open = True
            pad = NumpadDialog(self.window(), self._title, self.text())
            ok = pad.exec()
            self._pad_open = False
            if ok:
                self.setText(pad.text())
                self._finish()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            self._finish()
            self.focusNextChild()
            return
        super().keyPressEvent(event)

    def _finish(self):
        if self._pad_open:
            return
        if self.text() != self._last:
            self._last = self.text()
            self.committed.emit(self.text())


# =============================================================================
#  Preview (SVG from WOP, aspect ratio kept)
# =============================================================================
class SvgView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._renderer = QSvgRenderer()
        self._empty = T("Not planned yet - press PLAN")
        self.setMinimumHeight(200)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_svg(self, text):
        self._renderer.load(text.encode("utf-8") if text else b"")
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#1f2325"))
        if not self._renderer.isValid():
            p.setPen(QColor("#aaa"))
            p.drawText(self.rect(), Qt.AlignCenter, self._empty)
            return
        size = self._renderer.defaultSize()
        if size.width() <= 0 or size.height() <= 0:
            self._renderer.render(p, QRectF(self.rect()))
            return
        scale = min(self.width() / size.width(), self.height() / size.height())
        w, h = size.width() * scale, size.height() * scale
        self._renderer.render(p, QRectF((self.width() - w) / 2, (self.height() - h) / 2, w, h))


# =============================================================================
#  Contour table
# =============================================================================
NUM_COLS = (1, 2, 4, 5)


class ContourPreview(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.points = []
        self.error = ""
        self.setMinimumSize(380, 260)

    def set_contour(self, contour, error):
        self.error = error
        self.points = [] if contour is None else segments_to_polyline(list(contour.segments))
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#1f2325"))
        if self.error or len(self.points) < 2:
            p.setPen(QColor("#ff8080"))
            p.drawText(self.rect().adjusted(8, 8, -8, -8), Qt.AlignCenter | Qt.TextWordWrap, self.error or "–")
            return
        xs = [pt.z for pt in self.points] + [0.0]
        ys = [pt.x for pt in self.points] + [0.0]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        m = 20
        s = min((self.width() - 2 * m) / max(x1 - x0, 1e-6), (self.height() - 2 * m) / max(y1 - y0, 1e-6))

        def tr(z, x):
            return QPointF(m + (z - x0) * s, self.height() - m - (x - y0) * s)
        p.setPen(QPen(QColor("#666"), 1, Qt.DashLine))
        p.drawLine(tr(x0, 0), tr(x1, 0))                       # spindle axis
        path = QPainterPath(tr(self.points[0].z, self.points[0].x))
        for pt in self.points[1:]:
            path.lineTo(tr(pt.z, pt.x))
        p.setPen(QPen(QColor("#7fd1ff"), 2.5))
        p.drawPath(path)
        p.setPen(QPen(QColor("#ffd060"), 1))
        p.drawEllipse(tr(self.points[0].z, self.points[0].x), 4, 4)


class ContourDialog(QDialog):
    """The job's contours, point by point as a table (Ø, Z, corner R/C, arc)."""

    def __init__(self, parent, model, select_id=None):
        super().__init__(parent)
        self.model = model
        self.setWindowTitle(T("Contours"))
        self.setModal(True)
        self.resize(1560, 600)
        self.setStyleSheet(STYLE)
        self.current_id = None
        # texts shown in the cells (internal codes: line/arc, R/C, G2/G3)
        self.k_start, self.k_line, self.k_arc = T("Start"), T("Line"), T("Arc")
        self.c_fillet, self.c_chamfer = "R", T("C")       # chamfer: C (en) / F (de)
        self.cols = [T("Element"), "Ø", "Z", T("Corner"), T("Corner mm"), T("Arc R"), T("Direction")]

        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        self.list = QListWidget()
        self.list.currentRowChanged.connect(self._pick)
        left.addWidget(QLabel(T("Contours")))
        left.addWidget(self.list, 1)
        for text, slot in ((T("NEW"), self._new), (T("RENAME"), self._rename), (T("DELETE"), self._delete)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            left.addWidget(b)
        lay.addLayout(left, 2)

        mid = QVBoxLayout()
        self.current_label = QLabel("", objectName="formTitle")
        mid.addWidget(self.current_label)
        self.help = T("Row 1 = start point (front, highest Z), then towards the chuck. Ø and Z absolute, "
                      "corner R (fillet) or %s (chamfer) at the end point of a line.") % self.c_chamfer
        self.info = QLabel(self.help)
        self.info.setWordWrap(True)
        mid.addWidget(self.info)
        self.table = QTableWidget(0, len(self.cols))
        self.table.setHorizontalHeaderLabels(self.cols)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setDefaultSectionSize(44)
        self.table.setEditTriggers(QAbstractItemView.AnyKeyPressed | QAbstractItemView.EditKeyPressed)
        self.table.cellClicked.connect(self._cell_clicked)
        self.table.itemChanged.connect(lambda _i: self._update_preview())
        mid.addWidget(self.table, 1)
        row = QHBoxLayout()
        for text, slot in ((T("+ LINE"), lambda: self._add("line")), (T("+ ARC"), lambda: self._add("arc")),
                           (T("DELETE ROW"), self._del_row), ("▲", lambda: self._move(-1)), ("▼", lambda: self._move(1))):
            b = QPushButton(text)
            b.clicked.connect(slot)
            row.addWidget(b)
        mid.addLayout(row)
        lay.addLayout(mid, 6)

        right = QVBoxLayout()
        self.preview = ContourPreview()
        right.addWidget(self.preview, 1)
        self.btn_apply = QPushButton(T("APPLY"))
        self.btn_apply.clicked.connect(self._apply)
        close = QPushButton(T("CLOSE"))
        close.clicked.connect(self.accept)
        right.addWidget(self.btn_apply)
        right.addWidget(close)
        lay.addLayout(right, 4)

        self._fill_list(select_id)

    # --- list ------------------------------------------------------------
    def _contours(self):
        return list(self.model.program.contours)

    def _fill_list(self, select_id=None):
        self.list.blockSignals(True)
        self.list.clear()
        row = 0
        for i, c in enumerate(self._contours()):
            QListWidgetItem(f"{c.name}\n   {self._users_text(c.contour_id)}", self.list)
            if c.contour_id == select_id:
                row = i
        self.list.blockSignals(False)
        if self.list.count():
            self.list.setCurrentRow(row)
            self._pick(row)
        else:
            self.current_id = None
            self.current_label.setText("")
            self.table.setRowCount(0)
            self._update_preview()

    def _pick(self, row):
        cs = self._contours()
        if not 0 <= row < len(cs):
            return
        c = cs[row]
        self.current_id = c.contour_id
        self.current_label.setText(T("EDITING: %s") % c.name + "  –  " + self._users_text(c.contour_id))
        rows = wb.rows_from_contour(c)
        editable = rows is not None
        self.table.setEnabled(editable)
        self.btn_apply.setEnabled(editable)
        if not editable:
            self.table.setRowCount(0)
            self.preview.set_contour(c, "" if c.segments else T("empty"))
            self.info.setText(T("This contour comes from WOP's sketch editor or a DXF - it can only be changed in WOP."))
            return
        self.info.setText(self.help)
        self._set_rows(rows)

    def _users_text(self, contour_id):
        users = self.model.contour_users(contour_id)
        if users:
            return T("used by block %s") % ", ".join(str(u + 1) for u in users)
        return T("not used by any block")

    def _new(self):
        cid = self.model.new_contour()
        rows = [wb.ContourRow(20, 0), wb.ContourRow(20, -20)]
        name = T("Contour %d") % len(self._contours())
        try:
            self.model.set_contour(wb.contour_from_rows(rows, cid, name))
        except Exception as exc:  # noqa: BLE001
            LOG.warning("WOP CAM: new contour: %s", exc)
        self._fill_list(cid)

    def _rename(self):
        if not self.current_id:
            return
        c = next(c for c in self._contours() if c.contour_id == self.current_id)
        name, ok = QInputDialog.getText(self, T("Rename contour"), T("Name:"), text=c.name)
        if ok and name.strip():
            self.model.rename_contour(self.current_id, name.strip())
            self._fill_list(self.current_id)

    def _delete(self):
        if not self.current_id:
            return
        users = self.model.contour_users(self.current_id)
        if users:
            text = T("Used by block %s.\nDelete the contour? (The blocks stay, without contour.)") % ", ".join(
                str(u + 1) for u in users)
            if QMessageBox.question(self, T("Delete contour"), text) != QMessageBox.Yes:
                return
        self.model.delete_contour(self.current_id, with_blocks=False)
        self._fill_list()

    # --- table -----------------------------------------------------------
    def _set_rows(self, rows):
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        for i, r in enumerate(rows):
            self._insert(i, r, first=(i == 0))
        self.table.blockSignals(False)
        self._update_preview()

    def _item(self, text, editable=True):
        it = QTableWidgetItem(text)
        it.setTextAlignment(Qt.AlignCenter)
        if not editable:
            it.setFlags(it.flags() & ~Qt.ItemIsEditable)
        return it

    def _corner_text(self, code):
        return {"R": self.c_fillet, "C": self.c_chamfer}.get(code, "–")

    def _insert(self, i, r, first=False):
        self.table.insertRow(i)
        kind = self.k_start if first else (self.k_arc if r.kind == "arc" else self.k_line)
        is_arc = r.kind == "arc" and not first
        cells = [
            self._item(kind, False),
            self._item(_fmt(float(r.dia))),
            self._item(_fmt(float(r.z))),
            self._item("" if first or is_arc else self._corner_text(r.corner), False),
            self._item("" if first or is_arc or not r.corner else _fmt(float(r.corner_size)), not (first or is_arc)),
            self._item(_fmt(float(r.arc_radius)) if is_arc else "", is_arc),
            self._item(("G2" if r.arc_cw else "G3") if is_arc else "", False),
        ]
        for c, it in enumerate(cells):
            self.table.setItem(i, c, it)

    def _num(self, row, col):
        it = self.table.item(row, col)
        text = (it.text() if it else "").strip().replace(",", ".")
        return float(text) if text not in ("", "–") else 0.0

    def _rows(self):
        rows = []
        for i in range(self.table.rowCount()):
            kind = self.table.item(i, 0).text()
            corner = self.table.item(i, 3).text()
            code = "R" if corner == self.c_fillet else ("C" if corner == self.c_chamfer else "")
            rows.append(wb.ContourRow(
                dia=self._num(i, 1), z=self._num(i, 2),
                kind="arc" if kind == self.k_arc else "line",
                corner=code, corner_size=self._num(i, 4), arc_radius=self._num(i, 5),
                arc_cw=self.table.item(i, 6).text() != "G3"))
        return rows

    def _cell_clicked(self, row, col):
        it = self.table.item(row, col)
        if it is None:
            return
        kind = self.table.item(row, 0).text()
        if col == 3 and kind == self.k_line:                       # corner: – -> R -> C/F -> –
            nxt = {"–": self.c_fillet, self.c_fillet: self.c_chamfer}.get(it.text(), "–")
            self.table.blockSignals(True)
            it.setText(nxt)
            size = self.table.item(row, 4)
            size.setFlags(size.flags() | Qt.ItemIsEditable)
            if nxt == "–":
                size.setText("")
            elif not size.text():
                size.setText("1")
            self.table.blockSignals(False)
        elif col == 6 and kind == self.k_arc:                      # G2 <-> G3
            self.table.blockSignals(True)
            it.setText("G3" if it.text() == "G2" else "G2")
            self.table.blockSignals(False)
        elif col in NUM_COLS and (it.flags() & Qt.ItemIsEditable):
            pad = NumpadDialog(self, T("Row %d: %s") % (row + 1, self.cols[col]), it.text())
            if pad.exec():
                self.table.blockSignals(True)
                it.setText(pad.text().replace(",", "."))
                self.table.blockSignals(False)
        self._update_preview()

    def _add(self, kind):
        rows = self._rows()
        last = rows[-1] if rows else wb.ContourRow(20, 0)
        new = wb.ContourRow(last.dia, last.z - 10, kind, arc_radius=5 if kind == "arc" else 0)
        i = self.table.currentRow() + 1 if self.table.currentRow() >= 0 else self.table.rowCount()
        i = max(i, 1)
        self.table.blockSignals(True)
        self._insert(i, new, first=(self.table.rowCount() == 0))
        self.table.blockSignals(False)
        self.table.setCurrentCell(i, 2)
        self._update_preview()

    def _del_row(self):
        r = self.table.currentRow()
        if r > 0:
            self.table.removeRow(r)
            self._update_preview()

    def _move(self, step):
        r = self.table.currentRow()
        rows = self._rows()
        t = r + step
        if r < 1 or t < 1 or t >= len(rows):
            return
        rows[r], rows[t] = rows[t], rows[r]
        self._set_rows(rows)
        self.table.setCurrentCell(t, 2)

    def _build(self):
        name = next((c.name for c in self._contours() if c.contour_id == self.current_id), T("Contour"))
        return wb.contour_from_rows(self._rows(), self.current_id, name)

    def _mark_row(self, bad_row):
        # setting colours emits itemChanged -> block signals, else endless loop
        self.table.blockSignals(True)
        try:
            for i in range(self.table.rowCount()):
                color = QColor("#ffb0b0") if i == bad_row else QColor("white")
                for c in range(self.table.columnCount()):
                    it = self.table.item(i, c)
                    if it:
                        it.setBackground(color)
        finally:
            self.table.blockSignals(False)

    def _update_preview(self):
        try:
            contour = self._build() if self.current_id else None
            self._mark_row(None)
            self.preview.set_contour(contour, "" if contour else T("no contour"))
            return contour
        except ContourError as err:
            row = err.index if err.index is not None and 0 <= err.index < self.table.rowCount() else None
            self._mark_row(row)
            self.preview.set_contour(None, T("Row %s: %s") % ("" if row is None else row + 1, err))
        except Exception as err:  # noqa: BLE001
            self._mark_row(None)
            self.preview.set_contour(None, str(err))
        return None

    def _apply(self):
        contour = self._update_preview()
        if contour is None:
            QMessageBox.warning(self, T("Contour"), T("The contour has an error (marked red)."))
            return
        self.model.set_contour(contour)
        self._fill_list(self.current_id)


# =============================================================================
#  Tools of the job (from LinuxCNC) + WOP toolboxes
# =============================================================================
class ToolsDialog(QDialog):
    def __init__(self, parent, model):
        super().__init__(parent)
        self.model = model
        self.tab = parent
        self.setWindowTitle(T("Tools"))
        self.setModal(True)
        self.resize(1300, 580)
        self.setStyleSheet(STYLE)
        lay = QHBoxLayout(self)

        left = QVBoxLayout()
        left.addWidget(QLabel(T("Tools in this job"), objectName="formTitle"))
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["T", T("Name"), T("Type"), T("Nose R"), T("Offset")])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(40)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        left.addWidget(self.table, 1)
        how = T("by number (TOOL_TYPES)") if CFG.tool_types else T("by words in the tool comment")
        info = QLabel(T("Source is the LinuxCNC tool table (read only, offsets stay in LinuxCNC). "
                        "Type %s, nose radius = D/2, holder = WOP standard shape.") % how)
        info.setWordWrap(True)
        left.addWidget(info)
        lay.addLayout(left, 6)

        right = QVBoxLayout()
        sync = QPushButton(T("READ FROM LINUXCNC"))
        sync.setStyleSheet("min-height: 56px; font-size: 15pt;")
        sync.clicked.connect(self._from_linuxcnc)
        right.addWidget(sync)
        self.notes = QLabel("")
        self.notes.setWordWrap(True)
        right.addWidget(self.notes)
        right.addWidget(QLabel(T("Toolboxes (WOP)"), objectName="formTitle"))
        self.boxes = QListWidget()
        right.addWidget(self.boxes, 1)
        take = QPushButton(T("USE TOOLBOX"))
        take.clicked.connect(self._take)
        close = QPushButton(T("CLOSE"))
        close.clicked.connect(self.accept)
        right.addWidget(take)
        right.addWidget(close)
        lay.addLayout(right, 3)
        self._fill()

    def _fill(self):
        tools = self.model.program.tools
        self.table.setRowCount(len(tools))
        for r, t in enumerate(tools):
            try:
                nose = _fmt(float(t.nose_radius_mm))
            except Exception:  # noqa: BLE001
                nose = ""
            for c, text in enumerate((f"T{t.number}", t.name, t.kind, nose, f"H{t.offset_number or t.number}")):
                self.table.setItem(r, c, QTableWidgetItem(text))
        self.boxes.clear()
        default = self.model.default_toolbox
        for box in self.model.toolboxes:
            mark = "  (%s)" % T("default") if box.name == default else ""
            it = QListWidgetItem(f"{box.name}{mark}\n   " + T("%d tools") % len(box.entries), self.boxes)
            it.setData(Qt.UserRole, box.name)
        if not self.model.toolboxes:
            QListWidgetItem(T("- no toolboxes -"), self.boxes)

    def _from_linuxcnc(self):
        try:
            notes = wb.apply_linuxcnc_tools(self.model)
            self.tab._tool_notes = notes
            self.notes.setText("\n".join(notes))
        except Exception as err:  # noqa: BLE001
            self.notes.setText(T("Cannot read the tool table: %s") % err)
        self._fill()

    def _take(self):
        it = self.boxes.currentItem()
        name = it.data(Qt.UserRole) if it else None
        if not name:
            return
        try:
            change = self.model.toolbox_change(name)
            if change.changes_blocks:
                text = T("Use this toolbox?") + "\n"
                if change.unhooked:
                    text += "\n" + T("Blocks without tool afterwards: %s") % ", ".join(str(i + 1) for i in change.unhooked)
                if change.renumbered:
                    text += "\n" + T("Blocks with a new T number: %s") % ", ".join(str(i + 1) for i in change.renumbered)
                if QMessageBox.question(self, T("Tools"), text) != QMessageBox.Yes:
                    return
            self.model.apply_toolbox(name)
        except (ValueError, wb.ModelError) as err:
            QMessageBox.warning(self, T("Tools"), str(err))
        self._fill()


# =============================================================================
#  Job picker (touch friendly instead of a file dialog)
# =============================================================================
class JobPicker(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(T("Open job"))
        self.setModal(True)
        self.resize(900, 560)
        self.setStyleSheet(STYLE)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(str(wb.job_folder())))
        self.list = QListWidget()
        files = sorted(wb.job_folder().glob("*" + wb.JOB_SUFFIX), key=lambda p: p.stat().st_mtime, reverse=True)
        for f in files:
            it = QListWidgetItem(f.name[: -len(wb.JOB_SUFFIX)], self.list)
            it.setData(Qt.UserRole, str(f))
        self.list.itemDoubleClicked.connect(lambda _i: self.accept())
        lay.addWidget(self.list, 1)
        row = QHBoxLayout()
        ok, cancel = QPushButton(T("OPEN")), QPushButton(T("CANCEL"))
        ok.clicked.connect(self.accept)
        cancel.clicked.connect(self.reject)
        row.addWidget(ok)
        row.addWidget(cancel)
        lay.addLayout(row)
        if self.list.count():
            self.list.setCurrentRow(0)

    def path(self):
        it = self.list.currentItem()
        return Path(it.data(Qt.UserRole)) if it else None


# =============================================================================
#  The tab
# =============================================================================
class UserTab(QWidget):
    def __init__(self, parent=None):
        super(UserTab, self).__init__(parent)
        ui_file = os.path.splitext(os.path.basename(__file__))[0] + ".ui"
        uic.loadUi(os.path.join(HERE, ui_file), self)
        self.setObjectName(CFG.tab_title)      # Probe Basic shows the object name as tab label
        self.setWindowTitle(CFG.tab_title)
        self.setStyleSheet(STYLE.replace("QWidget#wopCamTab", "QWidget#" + CFG.tab_title.replace(" ", "_")))
        lay = self.layout() or QVBoxLayout(self)
        lay.setContentsMargins(6, 6, 6, 6)

        if WOP_ERROR:
            msg = QLabel(T("WOP could not be loaded (is it in %s? see README):") % CFG.wop_path + "\n\n" + WOP_ERROR)
            msg.setWordWrap(True)
            msg.setTextInteractionFlags(Qt.TextSelectableByMouse)
            lay.addWidget(msg)
            LOG.error("WOP CAM: %s", WOP_ERROR)
            return

        self.model = wb.TabModel()
        self.runner = BackgroundRunner(self)
        self.model.run_in_background(self.runner.start)
        self.model.subscribe(self._model_changed)
        self.model.subscribe_results(self._results)
        self._export_pending = False
        self._rebuild_pending = False
        self._mode = "setup"              # "setup" or "block"
        self._fields = {}                 # path -> widget
        self._tool_notes = []

        body = QHBoxLayout()
        lay.addLayout(body)

        # --- left: job + operation list --------------------------------------
        left = QVBoxLayout()
        self.title = QLabel("", objectName="title")
        left.addWidget(self.title)
        jobrow = QHBoxLayout()
        for text, slot in ((T("NEW"), self._new), (T("OPEN"), self._open), (T("SAVE"), self._save), (T("SAVE AS"), self._save_as)):
            jobrow.addWidget(self._btn(text, slot))
        left.addLayout(jobrow)
        self.list = QListWidget()
        self.list.currentRowChanged.connect(self._row_changed)
        left.addWidget(self.list, 1)
        grid = QGridLayout()
        self.btn_add = self._btn(T("+ BLOCK"), self._add_menu)
        buttons = [(self.btn_add, 0, 0), (self._btn(T("COPY"), self._copy), 0, 1), (self._btn(T("DELETE"), self._delete), 0, 2),
                   (self._btn("▲", lambda: self._move(-1)), 1, 0), (self._btn("▼", lambda: self._move(1)), 1, 1),
                   (self._btn(T("ON / OFF"), self._toggle), 1, 2), (self._btn(T("CONTOURS"), self._contours), 2, 0),
                   (self._btn(T("TOOLS"), self._tools), 2, 1), (self._btn(T("UNDO"), self._undo), 2, 2)]
        for spec in buttons:
            grid.addWidget(*spec)
        left.addLayout(grid)
        body.addLayout(left, 22)

        # --- middle: form ----------------------------------------------------
        mid = QVBoxLayout()
        self.form_title = QLabel("", objectName="formTitle")
        mid.addWidget(self.form_title)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        mid.addWidget(self.scroll, 1)
        body.addLayout(mid, 34)

        # --- right: preview + actions ----------------------------------------
        right = QVBoxLayout()
        self.preview = SvgView()
        right.addWidget(self.preview, 5)
        self.status = QLabel("", objectName="status")
        right.addWidget(self.status)
        self.messages = QTextEdit()
        self.messages.setReadOnly(True)
        right.addWidget(self.messages, 2)
        act = QHBoxLayout()
        self.btn_plan = QPushButton(T("PLAN"), objectName="plan")
        self.btn_plan.clicked.connect(self._plan)
        self.btn_make = QPushButton(T("GENERATE && LOAD") if CFG.load_program else T("GENERATE"), objectName="make")
        self.btn_make.clicked.connect(self._make)
        act.addWidget(self.btn_plan)
        act.addWidget(self.btn_make)
        right.addLayout(act)
        body.addLayout(right, 44)

        if CFG.auto_tools:
            self._sync_tools(quiet=True)  # new job: tools from LinuxCNC right away
        self.model.dirty = False
        self._refresh_all()

    def _btn(self, text, slot):
        b = QPushButton(text)
        b.clicked.connect(slot)
        return b

    # ------------------------------------------------------------------ display
    def _refresh_all(self):
        self._fill_list()
        self._build_form()
        self._show_results()

    def _model_changed(self):
        # model changed: list/title now, form collected (focus stays)
        self._fill_list()
        if not self._rebuild_pending:
            self._rebuild_pending = True
            QTimer.singleShot(0, self._build_form)
        self._show_results()

    def _results(self):
        self._show_results()
        if self._export_pending and self.model.plan_is_current:
            self._export_pending = False
            QTimer.singleShot(0, self._do_export)

    def _contour_name(self, block):
        cid = getattr(block, "contour_id", None)
        if cid is None:
            return None, False
        name = next((c.name for c in self.model.program.contours if c.contour_id == cid), None)
        return name, True

    def _fill_list(self):
        m = self.model
        if m.path and m.path.name.endswith(wb.JOB_SUFFIX):
            name = m.path.name[: -len(wb.JOB_SUFFIX)]
        else:
            name = m.path.name if m.path else T("new job")
        self.title.setText(("● " if m.dirty else "") + name)
        want = 0 if self._mode == "setup" or m.selected is None else m.selected + 1
        ticked = set(m.ticked_indices())
        self.list.blockSignals(True)
        self.list.clear()
        QListWidgetItem(T("SETUP / STOCK"), self.list)
        for i, b in enumerate(m.blocks):
            extra = f"  T{b.tool_number}" if getattr(b, "needs_tool", True) else ""
            cname, has = self._contour_name(b)
            if has:
                extra += f"  [{cname}]" if cname else "  [%s]" % T("NO CONTOUR")
            note = m.block_note(i)
            text = f"{i + 1}  {wb.block_label(b)}{extra}"
            if i not in ticked:
                text += "   (%s)" % T("off")
            if note:
                text += "  ⚠"
            it = QListWidgetItem(text, self.list)
            if i not in ticked:
                it.setForeground(QColor("#888"))
            if note:
                it.setToolTip(note)
        self.list.setCurrentRow(min(want, self.list.count() - 1))
        self.list.blockSignals(False)

    def _row_changed(self, row):
        if row <= 0:
            self._mode = "setup"
            self.model.select(None)
        else:
            self._mode = "block"
            self.model.select(row - 1)
        self._build_form()

    def _show_results(self):
        m, a = self.model, self.model.analysis
        if m.is_working:
            self.status.setText(T("PLANNING ...") if "plan" in a.working.lower() else T("CHECKING COLLISIONS ..."))
            self.status.setStyleSheet("background: #f0c674; color: black;")
        elif m.plan_is_current:
            n = len(a.findings)
            self.status.setText(T("PLAN CURRENT") + " – " + (T("%d COLLISION(S)") % n if n else T("NO COLLISION")))
            self.status.setStyleSheet("background: %s; color: white;" % ("#b02020" if n else "#2e7d32"))
        else:
            self.status.setText(T("PLAN OUT OF DATE - PRESS PLAN"))
            self.status.setStyleSheet("background: #e08a1e; color: black;")
        busy = m.is_working
        self.btn_plan.setEnabled(not busy)
        self.btn_make.setEnabled(not busy)
        try:
            svg = m.picture(with_legend=True) if (a.plan is not None or a.preview is not None) else ""
        except Exception as exc:  # noqa: BLE001
            svg = ""
            LOG.warning("WOP CAM: picture: %s", exc)
        self.preview.set_svg(svg)
        lines = []
        if a.error:
            lines.append("<span style='color:#ff6060'><b>%s:</b> %s</span>" % (T("ERROR"), a.error))
        for f in a.findings:
            lines.append("<span style='color:#ff6060'><b>%s:</b> %s</span>" % (T("COLLISION"), f.message))
        lines += [str(x) for x in a.messages]
        lines += ["<span style='color:#9fc7ff'>%s: %s</span>" % (T("Tools"), n.replace(wb.MISSING_PREFIX, "").strip())
                  for n in self._tool_notes]
        if a.power is not None:
            lines += [T("Power block %d: approx. %s kW") % (e.block_index + 1, f"{e.required_kw:.2f}") for e in a.power.blocks]
        self.messages.setHtml("<br>".join(lines))

    # ------------------------------------------------------------------ form
    def _edit_object(self):
        if self._mode == "setup":
            return self.model.setup_form()
        if self.model.selected is None:
            return None
        return self.model.shown_block(self.model.selected)

    def _owner(self):
        if self._mode == "setup":
            return SETUP_OWNER
        return None if self.model.selected is None else self.model.block_owner(self.model.selected)

    def _build_form(self):
        self._rebuild_pending = False
        focus_path = None
        fw = self.focusWidget()
        for path, w in self._fields.items():
            if w is fw:
                focus_path = path
        obj = self._edit_object()
        if self._mode == "setup":
            self.form_title.setText(T("Setup / stock"))
        else:
            b = self.model.selected_block()
            text = "" if b is None else T("Block %d: %s") % (self.model.selected + 1, wb.block_label(b))
            if b is not None:
                cname, has = self._contour_name(b)
                if has:
                    text += "  →  " + (T("CONTOUR: %s") % cname if cname else T("NO CONTOUR CHOSEN"))
            self.form_title.setText(text)
        page = QWidget()
        page.setObjectName("formPage")
        page.setAttribute(Qt.WA_StyledBackground, True)
        self.scroll.viewport().setStyleSheet("background: #2e3436;")
        grid = QGridLayout(page)
        grid.setColumnStretch(1, 1)
        self._fields = {}
        if obj is None:
            self.scroll.setWidget(page)
            return
        x_mode = self.model.project.settings.x_mode
        specs = form_for(obj, self.model.form_context())
        row = 0
        for spec in specs:
            if spec.kind is FieldKind.BUTTON:        # WOP's sketch / machine dialog buttons: not in the tab
                continue
            if spec.heading:
                grid.addWidget(QLabel(T(spec.heading), objectName="heading"), row, 0, 1, 2)
                row += 1
            if spec.path in LABELS:
                label = T(LABELS[spec.path])
                if spec.is_radius and x_mode is XInputMode.DIAMETER:
                    label = "Ø " + label
            else:
                label = T(spec.display_label(x_mode))
            if spec.unit:
                label += f" [{spec.unit}]"
            lab = QLabel(label)
            lab.setWordWrap(True)
            widget = self._widget(obj, spec, x_mode, label)
            if widget is None:
                continue
            widget.setEnabled(spec.enabled)
            if spec.note:
                lab.setToolTip(spec.note)
                widget.setToolTip(spec.note)
            grid.addWidget(lab, row, 0)
            grid.addWidget(widget, row, 1)
            self._fields[spec.path] = widget
            row += 1
        grid.setRowStretch(row, 1)
        self.scroll.setWidget(page)
        if focus_path in self._fields:
            w = self._fields[focus_path]
            w.setFocus()
            if isinstance(w, QLineEdit):
                w.selectAll()

    def _widget(self, obj, spec, x_mode, title):
        try:
            value = get_value(obj, spec.path)
        except Exception:  # noqa: BLE001
            return None
        k = spec.kind
        if k in (FieldKind.FLOAT, FieldKind.OPTIONAL_FLOAT, FieldKind.INT):
            shown = to_display(spec, value, x_mode) if value is not None else None
            w = NumberEdit(title, "" if shown is None else _fmt(float(shown) if k is not FieldKind.INT else int(shown)))
            w.committed.connect(lambda text, s=spec: self._commit_text(s, text))
            return w
        if k is FieldKind.BOOL:
            w = QPushButton(T("YES") if value else T("NO"))
            w.setCheckable(True)
            w.setChecked(bool(value))
            w.clicked.connect(lambda checked, s=spec: self._commit(s, bool(checked)))
            return w
        if k is FieldKind.CHOICE:
            w = QComboBox()
            current = 0
            for i, ch in enumerate(spec.choices):
                w.addItem(T(ch.label))
                if ch.value == value:
                    current = i
            w.setCurrentIndex(current)
            w.activated.connect(lambda i, s=spec: self._commit(s, s.choices[i].value))
            return w
        # TEXT / MULTILINE
        initial = "" if value is None else str(value)
        w = QLineEdit(initial)
        w.editingFinished.connect(lambda s=spec, e=w, t=initial: self._commit_text(s, e.text()) if e.text() != t else None)
        return w

    def _commit_text(self, spec, text):
        try:
            value = parse_text(spec, text)
        except FormError as err:
            self._say(str(err))
            QTimer.singleShot(0, self._build_form)
            return
        if spec.kind in (FieldKind.FLOAT, FieldKind.OPTIONAL_FLOAT, FieldKind.INT) and value is not None:
            value = from_display(spec, value, self.model.project.settings.x_mode)
        self._commit(spec, value)

    def _commit(self, spec, value):
        obj = self._edit_object()
        if obj is None:
            return
        try:
            new = set_value(obj, spec.path, value)
            if self._mode == "setup":
                self.model.set_setup_form(new)
            else:
                self.model.replace_block(self.model.selected, new)
            owner = self._owner()
            if owner is not None:
                self.model.set_touched(owner, spec.path, True)
        except (ValueError, wb.ModelError) as err:
            self._say(str(err))
            QTimer.singleShot(0, self._build_form)

    # ------------------------------------------------------------------ operation list
    def _add_menu(self):
        menu = QMenu(self)
        menu.setStyleSheet("QMenu { font-size: 16pt; } QMenu::item { padding: 12px 30px; }")
        for type_name, label in self.model.block_choices():
            if type_name in wb.SKETCH_ONLY_TYPES:
                continue
            act = menu.addAction(T(wb.BLOCK_LABELS.get(type_name, label)))
            act.triggered.connect(lambda _=False, t=type_name: self._add(t))
        menu.exec(self.btn_add.mapToGlobal(self.btn_add.rect().bottomLeft()))

    def _add(self, type_name):
        try:
            self._mode = "block"
            self.model.add_block(type_name)
        except (ValueError, wb.ModelError) as err:
            self._say(str(err))

    def _sel(self):
        return None if self._mode != "block" else self.model.selected

    def _copy(self):
        i = self._sel()
        if i is not None:
            self.model.copy_block(i)

    def _delete(self):
        i = self._sel()
        if i is None:
            return
        if QMessageBox.question(self, T("Delete block"), T("Delete block %d?") % (i + 1)) == QMessageBox.Yes:
            self.model.delete_block(i)
            if not self.model.blocks:
                self._mode = "setup"

    def _move(self, step):
        i = self._sel()
        if i is not None:
            self.model.move_block(i, step)

    def _toggle(self):
        i = self._sel()
        if i is not None:
            self.model.set_ticked(i, not self.model.is_ticked(i))
            self._fill_list()

    def _undo(self):
        self.model.undo()

    def _contours(self):
        keep = self.model.selected
        b = self.model.selected_block()
        cid = getattr(b, "contour_id", None) if b is not None else None
        ContourDialog(self, self.model, cid).exec()
        self.model.select(keep)
        self._refresh_all()

    def _tools(self):
        ToolsDialog(self, self.model).exec()
        self._refresh_all()

    def _sync_tools(self, quiet=False):
        """Tools from LinuxCNC (read only); missing tools are reported clearly."""
        try:
            self._tool_notes = wb.apply_linuxcnc_tools(self.model)
        except Exception as err:  # noqa: BLE001
            self._tool_notes = [T("Cannot read the tool table: %s") % err]
            LOG.warning("WOP CAM: tools: %s", err)
        missing = [n for n in self._tool_notes if n.startswith(wb.MISSING_PREFIX)]
        if missing and not quiet:
            self._say(missing[0].replace(wb.MISSING_PREFIX, "").strip())
        self._show_results()

    # ------------------------------------------------------------------ job
    def _ask_discard(self):
        if not self.model.dirty:
            return True
        r = QMessageBox.question(self, T("Job"), T("Save changes?"),
                                 QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel)
        if r == QMessageBox.Cancel:
            return False
        if r == QMessageBox.Yes:
            return self._save()
        return True

    def _new(self):
        if self._ask_discard():
            self._mode = "setup"
            self.model.new()
            if CFG.auto_tools:
                self._sync_tools()
            self.model.dirty = False
            self._refresh_all()

    def _open(self):
        if not self._ask_discard():
            return
        picker = JobPicker(self)
        if picker.exec() and picker.path():
            try:
                self._mode = "setup"
                self.model.open(picker.path())
                if CFG.auto_tools:
                    self._sync_tools()
            except wb.ModelError as err:
                self._say(str(err))
            self._refresh_all()

    def _save(self):
        if self.model.path is None:
            return self._save_as()
        try:
            self.model.save()
            return True
        except (wb.ModelError, OSError) as err:
            self._say(str(err))
            return False

    def _save_as(self):
        name, ok = QInputDialog.getText(self, T("Save job"), T("Name (without extension):"),
                                        text=self.model.project.settings.title or T("part"))
        name = name.strip().replace("/", "_")
        if not ok or not name:
            return False
        path = wb.job_folder() / (name + wb.JOB_SUFFIX)
        if path.exists() and path != self.model.path:
            if QMessageBox.question(self, T("Save job"), T("%s exists. Overwrite?") % path.name) != QMessageBox.Yes:
                return False
        try:
            self.model.save(path)
            return True
        except (wb.ModelError, OSError) as err:
            self._say(str(err))
            return False

    # ------------------------------------------------------------------ plan / generate
    def _plan(self):
        self.model.plan()
        self._show_results()

    def _make(self):
        if self.model.path is None and not self._save_as():
            return
        if not self.model.blocks:
            self._say(T("The job has no blocks."))
            return
        if self.model.plan_is_current:
            self._do_export()
        else:
            self._export_pending = True
            self._plan()

    def _do_export(self):
        m = self.model
        a = m.analysis
        if a.error:
            self._say(T("Planning failed:") + "\n" + a.error)
            return
        if a.findings:
            text = T("The check reports %d collision(s).\nGenerate G-code anyway?") % len(a.findings)
            if QMessageBox.warning(self, T("Collision"), text, QMessageBox.Yes | QMessageBox.No) != QMessageBox.Yes:
                return
        self._save()
        ngc = m.path.with_name(m.path.name[: -len(wb.JOB_SUFFIX)] + ".ngc")
        try:
            res = wb.export_job(m, ngc, accept_remedies=False)
            if res.issues:
                text = "\n".join(f"• {i.message} → {i.remedy_text or T('no safe remedy')}" for i in res.issues)
                if QMessageBox.question(self, T("Postprocessor"), T("The postprocessor reports:") + "\n\n" + text +
                                        "\n\n" + T("Accept the remedies?")) == QMessageBox.Yes:
                    res = wb.export_job(m, ngc, accept_remedies=True)
            if not res.complete:
                self._say(T("WARNING: program incomplete - blocks with open problems are missing.\n"
                            "The G-code says 'INCOMPLETE'."))
        except Exception as err:  # noqa: BLE001
            LOG.error("WOP CAM: export: %s", traceback.format_exc())
            self._say(T("Generating failed: %s") % err)
            return
        if not CFG.load_program:
            self.status.setText(T("WRITTEN: %s") % ngc.name)
        elif self._load_program(str(ngc)):
            self.status.setText(T("LOADED: %s") % ngc.name)

    def _load_program(self, path):
        try:
            import linuxcnc
            s = linuxcnc.stat()
            s.poll()
            if s.interp_state != linuxcnc.INTERP_IDLE:
                self._say(T("A program is running - written, but not loaded.") + "\n" + path)
                return False
        except Exception:  # noqa: BLE001
            pass
        try:
            from qtpyvcp.actions.program_actions import load
            load(path)
            return True
        except Exception as exc:  # noqa: BLE001
            LOG.warning("WOP CAM: qtpyvcp load: %s - trying linuxcnc.command", exc)
        try:
            import linuxcnc
            c = linuxcnc.command()
            c.mode(linuxcnc.MODE_AUTO)
            c.wait_complete()
            c.program_open(path)
            return True
        except Exception as exc:  # noqa: BLE001
            self._say(T("Written, but not loaded (%s):") % exc + "\n" + path)
            return False

    def _say(self, text):
        box = QMessageBox(self)
        box.setWindowTitle(CFG.tab_title)
        box.setText(text)
        box.setStyleSheet("QLabel { font-size: 15pt; } QPushButton { font-size: 15pt; min-width: 120px; min-height: 48px; }")
        box.exec()
