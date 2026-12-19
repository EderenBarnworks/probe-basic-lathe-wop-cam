# -*- coding: utf-8 -*-
"""
Everything that works without Qt: find WOP, a model that plans only on
request, contour table <-> WOP contour, tools from the LinuxCNC tool table,
writing G-code and the setup sheet.

WOP (Workshop Optimised Programming, MIT licence, (c) LooksAboutRight) is not
part of this repository. It is imported from its own folder ([WOP_CAM]
WOP_PATH, default ~/wop).
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass, replace
from pathlib import Path

from . import config
from .i18n import T, set_language

_CFG = config.get()
set_language(_CFG.language)
if str(_CFG.wop_path) not in sys.path:
    sys.path.insert(0, str(_CFG.wop_path))

from wop.adapters.app_settings_files import default_settings_path  # noqa: E402
from wop.core.contour import (  # noqa: E402
    ArcRadiusStep, Contour, ContourDefinition, ContourError, CornerKind, LineStep, SHARP_CORNER, chamfer, fillet,
)
from wop.core.contour_solver import solve_contour  # noqa: E402
from wop.core.geometry import ArcDirection, Point  # noqa: E402
from wop.ui.app_model import AppModel, ModelError  # noqa: E402,F401
from wop.ui.theme import DARK_COLORS  # noqa: E402

JOB_SUFFIX = ".wop.json"

# Block types (WOP type name -> English label, translated with T())
BLOCK_LABELS = {
    "facing": "Facing",
    "turning": "Turning / boring",
    "turning_contour": "Contour turning",
    "grooving": "Grooving / parting",
    "drilling": "Drilling",
    "threading": "Threading",
    "machine_function": "Machine function",
    "custom_path": "Custom path",
}
# These types need WOP's sketch editor -> not offered in the tab
SKETCH_ONLY_TYPES = ("custom_path",)


def job_folder() -> Path:
    folder = config.get().job_dir
    folder.mkdir(parents=True, exist_ok=True)
    return folder


# ----------------------------------------------------------------------------- model
class TabModel(AppModel):
    """WOP's AppModel, but planning runs only when plan() is called."""

    def __init__(self, settings_path=None) -> None:
        self._plan_wanted = False
        super().__init__(settings_path=settings_path or default_settings_path())  # same machines/tools as WOP itself
        self.colors = DARK_COLORS

    def refresh(self):
        if not getattr(self, "_plan_wanted", False):
            return self.analysis          # remember the change, don't compute
        self._plan_wanted = False
        return super().refresh()

    def plan(self):
        """Plan + check (in a thread when a background runner is set)."""
        self._plan_wanted = True
        return self.refresh()

    @property
    def plan_is_current(self) -> bool:
        a = self.analysis
        return a.plan is not None and a.program is self.program and not a.working

    @property
    def is_working(self) -> bool:
        return bool(self.analysis.working)


_DEFAULT_NAMES: dict = {}


def _default_name(block):
    """The name WOP gives a new block of this type (English) – not worth showing."""
    t = block.type_name
    if t not in _DEFAULT_NAMES:
        try:
            _DEFAULT_NAMES[t] = type(block).example("x", block.tool_number, block.spindle).name
        except Exception:  # noqa: BLE001
            _DEFAULT_NAMES[t] = None
    return _DEFAULT_NAMES[t]


def block_label(block) -> str:
    base = T(BLOCK_LABELS.get(block.type_name, block.display_label()))
    name = getattr(block, "name", "") or ""
    if not name or name == _default_name(block):
        return base
    return f"{base}: {name}"


# ----------------------------------------------------------------------------- contour table
@dataclass
class ContourRow:
    """One row of the contour table. Row 0 = start point (dia/z only)."""
    dia: float = 0.0          # diameter at the end point
    z: float = 0.0
    kind: str = "line"        # "line" | "arc"
    corner: str = ""          # "" | "R" | "C" (lines only, corner at the end point; R = fillet, C = chamfer)
    corner_size: float = 0.0
    arc_radius: float = 0.0
    arc_cw: bool = True       # True = G2, False = G3
    large_arc: bool = False


def rows_from_contour(contour: Contour | None) -> list[ContourRow] | None:
    """Table rows of a WOP contour; None when it was drawn in WOP's sketch editor or came from a DXF."""
    if contour is None:
        return [ContourRow(20, 0), ContourRow(20, -20)]
    d = contour.definition
    if d is None:
        return [ContourRow(20, 0), ContourRow(20, -20)] if not contour.segments and contour.sketch is None else None
    rows = [ContourRow(d.start.x * 2, d.start.z)]
    for step in d.steps:
        if isinstance(step, LineStep):
            c = step.corner
            rows.append(ContourRow(step.end.x * 2, step.end.z, "line",
                                   {CornerKind.FILLET: "R", CornerKind.CHAMFER: "C"}.get(c.kind, ""), c.size_mm))
        elif isinstance(step, ArcRadiusStep):
            rows.append(ContourRow(step.end.x * 2, step.end.z, "arc", arc_radius=step.radius_mm,
                                   arc_cw=step.direction is ArcDirection.CW, large_arc=step.large_arc))
        else:
            return None        # arc by centre: not in the table
    return rows


def contour_from_rows(rows: list[ContourRow], contour_id: str, name: str) -> Contour:
    """WOP contour from the table; errors -> ContourError (index = table row)."""
    if len(rows) < 2:
        raise ContourError(T("at least a start point and one element"), 0)
    steps = []
    for number, row in enumerate(rows[1:], start=1):
        before = rows[number - 1]
        if abs(row.dia - before.dia) < 1e-6 and abs(row.z - before.z) < 1e-6:
            raise ContourError(T("length 0 - same point as the row before"), number)
        end = Point(row.dia / 2.0, row.z)
        if row.kind == "arc":
            if row.arc_radius <= 0:
                raise ContourError(T("arc without radius"), number)
            steps.append(ArcRadiusStep(end, row.arc_radius, ArcDirection.CW if row.arc_cw else ArcDirection.CCW, row.large_arc))
        else:
            corner = SHARP_CORNER
            if row.corner == "R" and row.corner_size > 0:
                corner = fillet(row.corner_size)
            elif row.corner == "C" and row.corner_size > 0:
                corner = chamfer(row.corner_size)
            steps.append(LineStep(end, corner))
    definition = ContourDefinition(Point(rows[0].dia / 2.0, rows[0].z), tuple(steps))
    try:
        segments = tuple(solve_contour(definition))
    except ContourError as error:
        index = None if error.index is None else error.index + 1
        raise ContourError(str(error), index) from error
    return Contour(contour_id, name, segments, definition)


# ----------------------------------------------------------------------------- tools from LinuxCNC
#  The LinuxCNC tool table is ONLY READ. Offsets stay in LinuxCNC – the G-code
#  only calls T.. M6 / G43 H... The tool type comes from [WOP_CAM] TOOL_TYPES
#  (number ranges) or, without it, from words in the tool comment.
def tool_table_path() -> Path | None:
    cfg = config.get()
    if cfg.tool_table and cfg.tool_table.is_file():
        return cfg.tool_table
    return cfg.tool_table


_TBL_WORD = re.compile(r"([A-Za-z])\s*([+-]?(?:\d+\.?\d*|\.\d+))")


def read_tool_table_tolerant(path: Path):
    """Read the table like LinuxCNC does: every word = letter + number, the rest is
    ignored (e.g. 'I+90.000A000' -> I=90, A=0). Unreadable lines are reported, not fatal."""
    from wop.core.tooling.tool_table import ToolTableEntry
    entries, problems = [], []
    for line_number, raw in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
        body, _, comment = raw.partition(";")
        if not body.strip():
            continue
        values = {}
        for letter, number in _TBL_WORD.findall(body):
            values.setdefault(letter.upper(), float(number))
        if "T" not in values:
            problems.append(T("line %d: no tool number - skipped") % line_number)
            continue
        try:
            entries.append(ToolTableEntry(
                number=int(values["T"]), pocket=int(values.get("P", values["T"])),
                x_offset_mm=values.get("X", 0.0), z_offset_mm=values.get("Z", 0.0),
                diameter_mm=values.get("D", 0.0), front_angle_deg=values.get("I", 0.0),
                back_angle_deg=values.get("J", 0.0), orientation=int(values.get("Q", 0)), comment=comment.strip()))
        except Exception as error:  # noqa: BLE001
            problems.append(T("line %d: %s - skipped") % (line_number, error))
    return entries, problems


# words in the tool comment (lower case) -> type, when TOOL_TYPES is not set
_KEYWORDS = (
    (("thread", "gewinde", " er ", " ir ", "a60"), "thread"),
    (("groov", "parting", "part off", "cut off", "cutoff", "stech", "einstech", "abstech"), "groove"),
    (("drill", "bohrer", "spot", "zentrier", "center drill", "centre drill"), "drill"),
    (("boring", "bohrstange", "s12", "s16", "s20", "s10"), "boring"),
)
_INSIDE = ("internal", "inside", "innen", "i.d.", " id ")


def tool_kind(entry) -> str:
    """Type for a tool table entry: number ranges from the INI, else keywords in the comment."""
    ranges = config.get().tool_types
    if ranges:
        for lo, hi, kind in ranges:
            if lo <= entry.number <= hi:
                return kind
        return "skip"
    text = " " + entry.comment.lower() + " "
    inside = any(w in text for w in _INSIDE)
    for words, kind in _KEYWORDS:
        if any(w in text for w in words):
            if kind in ("groove", "thread") and inside:
                return kind + "_in"
            return kind
    return "turning"


def tools_from_linuxcnc(path: Path | None = None):
    """(tools for WOP, notes, path) from the LinuxCNC table – writes nothing."""
    from wop.core.tool_types.base import make_tool
    from wop.core.tool_types.boring import BoringDefinition
    from wop.core.tool_types.drill import DrillDefinition
    from wop.core.tool_types.groove import GrooveDefinition
    from wop.core.tool_types.hand import ToolHand
    from wop.core.tool_types.thread import ThreadDefinition
    from wop.core.tool_types.turning import TurningDefinition

    path = path or tool_table_path()
    if path is None or not path.is_file():
        raise FileNotFoundError(T("tool table not found: %s") % (path or "[EMCIO] TOOL_TABLE"))
    entries, problems = read_tool_table_tolerant(path)
    tools, notes = [], list(problems)
    tiny = [f"T{e.number}" for e in entries if 0 < e.diameter_mm < 0.1]
    if tiny:
        notes.append(T("WARNING %s: D below 0.1 mm for %s - table still in inch? Check the nose radii!")
                     % (path.name, ", ".join(tiny)))
    for e in entries:
        n = e.number
        name = (e.comment.strip() or f"T{n}")[:60]
        hand = ToolHand.LEFT if e.orientation in (1, 4) else ToolHand.RIGHT
        r = e.diameter_mm / 2.0
        kind = tool_kind(e)
        try:
            if kind == "turning":
                d = TurningDefinition(name=name, hand=hand)
                if r > 0:
                    d = replace(d, nose_radius_mm=r)
                tools.append(make_tool("turning", n, d))
            elif kind == "boring":
                d = BoringDefinition(name=name, hand=hand)
                if r > 0:
                    d = replace(d, nose_radius_mm=r)
                tools.append(make_tool("boring", n, d))
            elif kind in ("groove", "groove_in"):
                d = GrooveDefinition(name=name, hand=hand, inside=kind == "groove_in")
                if r > 0:
                    d = replace(d, corner_radius_mm=r)
                tools.append(make_tool("groove", n, d))
                notes.append(T("T%d: blade width is not in the LinuxCNC table - WOP default %s mm") % (n, f"{d.blade_width_mm:g}"))
            elif kind in ("thread", "thread_in"):
                d = ThreadDefinition(name=name, hand=hand, inside=kind == "thread_in")
                if r > 0:
                    d = replace(d, nose_radius_mm=r)
                tools.append(make_tool("thread", n, d))
            elif kind == "drill":
                if e.diameter_mm <= 0:
                    notes.append(T("T%d (%s): no diameter - not a drill, skipped") % (n, name))
                    continue
                tools.append(make_tool("drill", n, DrillDefinition(name=name, diameter_mm=e.diameter_mm)))
            else:
                notes.append(T("T%d (%s): not a lathe tool number in TOOL_TYPES - skipped") % (n, name))
                continue
        except Exception as error:  # noqa: BLE001 - one tool must not stop the others
            notes.append(T("T%d: skipped (%s)") % (n, error))
            continue
        tools[-1] = replace(tools[-1], offset_number=n)
    notes.append(T("Holder shapes are WOP standard shapes (collision check is rough)."))
    return tuple(tools), notes, path


MISSING_PREFIX = "MISSING:"


def apply_linuxcnc_tools(model: TabModel) -> list[str]:
    """Replace the job's tools with those from LinuxCNC; blocks keep their T number."""
    tools, notes, path = tools_from_linuxcnc()
    numbers = {t.number for t in tools}
    missing = sorted({b.tool_number for b in model.blocks if getattr(b, "needs_tool", True)} - numbers - {0})
    if missing:
        notes.insert(0, MISSING_PREFIX + " " + T("not in the LinuxCNC tool table: %s") % ", ".join(f"T{n}" for n in missing))
    model.project = replace(model.project, program=replace(model.program, tools=tools))
    model._changed()
    notes.insert(0, T("%d tools read from %s (read only).") % (len(tools), path.name))
    return notes


# ----------------------------------------------------------------------------- export
@dataclass
class ExportResult:
    ngc: Path
    sheet: Path | None
    complete: bool
    issues: tuple
    findings: int


def export_job(model: TabModel, ngc_path: Path, accept_remedies: bool) -> ExportResult:
    """Write G-code (+ setup sheet with the same name). The plan must be current."""
    from .sheet import setup_sheet_html
    selection = None if model.tick_state() == "all" else model.ticked_indices()
    result = model.gcode(accept_all=accept_remedies, selection=selection)
    ngc_path.write_text(result.text, encoding="utf-8", newline="\n")
    sheet = None
    if config.get().setup_sheet:
        sheet = ngc_path.with_suffix(".html")
        sheet.write_text(setup_sheet_html(model, ngc_path), encoding="utf-8")
    findings = len(model.analysis.findings) if model.analysis.checked else 0
    return ExportResult(ngc_path, sheet, result.complete, result.issues, findings)
