# -*- coding: utf-8 -*-
"""
Simple setup sheet (HTML) written next to the G-code: <job>.html.
The setup sheet tab (probe-basic-setup-sheet) shows it when the program is loaded.
"""
from __future__ import annotations

import html
import re
from datetime import datetime
from pathlib import Path

from wop.core.program_model.operations import SpindleMode, ToolChange

from . import config
from .bridge import block_label
from .gears import block_rpm_ranges, fitting_gears, read_gears
from .i18n import T, decimal


def _fmt(value, digits=2) -> str:
    if value is None:
        return "–"
    if isinstance(value, float):
        return decimal(f"{value:.{digits}f}".rstrip("0").rstrip("."))
    return str(value)


def _spindle_text(setting) -> str:
    turn = "M3" if setting.direction.name == "CLOCKWISE" else "M4"
    rpm = T("rpm")
    if setting.mode is SpindleMode.CONSTANT_SURFACE_SPEED:
        lim = f", max {_fmt(setting.rpm_limit, 0)} {rpm}" if setting.rpm_limit else ""
        return f"Vc {_fmt(setting.value, 0)} m/min{lim} ({turn})"
    return f"{_fmt(setting.value, 0)} {rpm} ({turn})"


def _feed_text(block) -> str:
    parts = []
    for field_name, label in (("feed_mm_per_rev", "F"), ("finish_feed_mm_per_rev", T("finish F")),
                              ("plunge_feed_mm_per_rev", T("plunge F"))):
        value = getattr(block, field_name, None)
        if isinstance(value, (int, float)):
            parts.append(f"{label} {_fmt(float(value), 3)}")
    return ", ".join(parts) or "–"


def setup_sheet_html(model, ngc_path: Path) -> str:
    e = html.escape
    project, program, analysis = model.project, model.program, model.analysis
    raw = program.raw_part
    machine = project.machine
    plan = analysis.plan if model.plan_is_current else None
    gears = read_gears()
    show_gears = bool(gears)
    ranges = block_rpm_ranges(plan) if plan is not None else []

    # tools in the order they are used
    if plan is not None:
        sequence = list(dict.fromkeys(op.tool_number for op in plan.operations if isinstance(op, ToolChange)))
    else:
        sequence = list(dict.fromkeys(b.tool_number for b in program.blocks if getattr(b, "needs_tool", True)))
    tool_rows = []
    for number in sequence:
        try:
            tool = program.tool(number)
            name, kind, nose = tool.name, tool.kind, tool.nose_radius_mm
            offset = tool.offset_number or number
        except ValueError:
            name, kind, nose, offset = T("(not defined)"), "", None, number
        used = [str(i + 1) for i, b in enumerate(program.blocks) if b.tool_number == number]
        tool_rows.append(f"<tr><td class='big'>T{number}</td><td>{e(name)}</td><td>{e(kind)}</td>"
                         f"<td>{_fmt(nose)}</td><td>H{offset}</td><td>{', '.join(used)}</td></tr>")

    plan_by_index = {}
    if plan is not None:
        for i, bp in enumerate(plan.blocks):
            plan_by_index[bp.program_index] = i
    ticked = set(model.ticked_indices())
    block_rows = []
    for i, block in enumerate(program.blocks):
        rng = None
        if i in plan_by_index and plan_by_index[i] < len(ranges):
            rng = ranges[plan_by_index[i]]
        rpm = "–" if not rng else f"{_fmt(rng[0], 0)} – {_fmt(rng[1], 0)}"
        gear_cell = ""
        if show_gears:
            fit = fitting_gears(rng, gears)
            text = ", ".join(g.label for g in fit[:4]) if fit else ("–" if not rng else f"<b class='warn'>{T('none')}</b>")
            gear_cell = f"<td>{text}</td>"
        needs = getattr(block, "needs_tool", True)
        tool = f"T{block.tool_number}" if needs else "–"
        spindle = _spindle_text(block.spindle) if needs else "–"
        state = "" if i in ticked else f" <i>({T('off')})</i>"
        note = e(model.block_note(i) or "")
        block_rows.append(
            f"<tr><td class='big'>{i + 1}</td><td>{e(block_label(block))}{state}</td><td>{tool}</td>"
            f"<td>{e(spindle)}</td><td>{rpm}</td>{gear_cell}<td>{e(_feed_text(block))}</td><td>{note}</td></tr>")

    svg = ""
    if plan is not None:
        try:
            svg = re.sub(r"<\?xml[^>]*\?>", "", model.picture(with_legend=False))
        except Exception:  # noqa: BLE001 - the picture is only an extra
            svg = ""

    messages = []
    if plan is None:
        messages.append(f"<li class='warn'>{T('No current plan - picture, speeds and check are missing.')}</li>")
    else:
        messages += [f"<li>{e(str(m))}</li>" for m in analysis.messages]
        if analysis.checked:
            if analysis.findings:
                messages += [f"<li class='warn'>{T('COLLISION')}: {e(f.message)}</li>" for f in analysis.findings]
            else:
                messages.append(f"<li>{T('Collision check: nothing found.')}</li>")
        if analysis.power is not None:
            for entry in analysis.power.blocks:
                messages.append(f"<li>{T('Power block %d: approx. %s kW') % (entry.block_index + 1, _fmt(entry.required_kw))}</li>")

    est = ""
    try:
        from wop.post.context import make_context
        if plan is not None:
            ctx = make_context(program, plan, project.settings.title, machine.name if machine else "",
                               datetime.now(), machine=machine)
            est = T("%s min (estimate), path %s m") % (_fmt(ctx.estimated_time_min, 1), _fmt(ctx.path_length_mm / 1000, 2))
    except Exception:  # noqa: BLE001
        est = ""

    length = T("bar stock") if raw.length_mm is None else f"{_fmt(raw.length_mm)} mm"
    inner = f", {T('inside')} Ø{_fmt(raw.inner_diameter_mm)}" if raw.inner_diameter_mm else ""
    now = datetime.now().strftime("%d.%m.%Y %H:%M" if config.get().language == "de" else "%Y-%m-%d %H:%M")
    title = project.settings.title or ngc_path.stem
    xmode = T("diameter") if project.settings.x_mode.name == "DIAMETER" else T("radius")
    gear_head = f"<th>{T('Gear')}</th>" if show_gears else ""
    cols = 8 if show_gears else 7

    return f"""<!DOCTYPE html>
<html lang="{config.get().language}"><head><meta charset="utf-8"><title>{e(title)} – Setup</title>
<style>
 body {{ font-family: sans-serif; background:#fff; color:#111; margin:18px; font-size:15px; }}
 h1 {{ font-size:24px; margin:0 0 4px 0; }} h2 {{ font-size:18px; margin:18px 0 6px 0; border-bottom:2px solid #333; }}
 table {{ border-collapse:collapse; width:100%; }} td, th {{ border:1px solid #999; padding:4px 7px; vertical-align:top; text-align:left; }}
 th {{ background:#e4e4e4; }} .big {{ font-weight:bold; font-size:17px; white-space:nowrap; }}
 .grid {{ display:flex; gap:18px; flex-wrap:wrap; }} .grid > div {{ flex:1 1 360px; }}
 .warn {{ color:#b00; font-weight:bold; }} .meta td:first-child {{ width:42%; background:#f3f3f3; }}
 .pic {{ background:#2b2f31; padding:6px; border-radius:4px; }} .pic svg {{ width:100%; height:auto; max-height:420px; }}
 ul {{ margin:4px 0; padding-left:20px; }}
</style></head><body>
<h1>{e(title)}</h1>
<div>{e(ngc_path.name)} · {now} · {T('Machine')} {e(machine.name if machine else '–')} · WOP</div>
<div class="grid">
 <div><h2>{T('Stock &amp; setup')}</h2><table class="meta">
  <tr><td>{T('Material')}</td><td>{e(raw.material)}</td></tr>
  <tr><td>{T('Stock')}</td><td>Ø{_fmt(raw.outer_diameter_mm)}{inner}, {T('length')} {length}</td></tr>
  <tr><td>{T('Stick-out')}</td><td>{_fmt(raw.length_outside_mm)} mm</td></tr>
  <tr><td>{T('Work offset')}</td><td>{e(project.settings.work_offset)}, {T('Z0 = front face (stock front at Z %s)') % _fmt(raw.front_z_mm)}</td></tr>
  <tr><td>{T('X values')}</td><td>{xmode}</td></tr>
  <tr><td>{T('Safe position')}</td><td>X Ø{_fmt(program.safety.safe_radius_mm * 2)} / Z {_fmt(program.safety.safe_z_mm)}, {T('clearance')} {_fmt(program.safety.clearance_mm)} mm</td></tr>
  <tr><td>{T('Run time')}</td><td>{est or '–'}</td></tr>
 </table></div>
 <div><h2>{T('Picture')}</h2><div class="pic">{svg or '<span style="color:#ddd">–</span>'}</div></div>
</div>
<h2>{T('Tools')}</h2>
<table><tr><th>T</th><th>{T('Name')}</th><th>{T('Type')}</th><th>{T('Nose radius')}</th><th>{T('Offset')}</th><th>{T('Blocks')}</th></tr>
{''.join(tool_rows) or '<tr><td colspan=6>–</td></tr>'}</table>
<h2>{T('Operations')}</h2>
<table><tr><th>#</th><th>{T('Block')}</th><th>{T('Tool')}</th><th>{T('Spindle')}</th><th>{T('rpm')}</th>{gear_head}<th>{T('Feed mm/rev')}</th><th>{T('Note')}</th></tr>
{''.join(block_rows) or f'<tr><td colspan={cols}>–</td></tr>'}</table>
<h2>{T('Messages')}</h2><ul>{''.join(messages) or '<li>–</li>'}</ul>
</body></html>
"""
