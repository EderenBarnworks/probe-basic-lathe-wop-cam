# -*- coding: utf-8 -*-
"""
Optional gear table for the setup sheet: which gears can run a block.

For lathes with a manual gearbox whose gear ranges are set in HAL, e.g.

    setp mygears.0.min1  1232
    setp mygears.0.max1  2240

INI: [WOP_CAM] GEAR_HAL_FILE = hallib/main.hal, GEAR_PIN = mygears.0
With GEAR_PAIRS = 1 every mechanical gear has two clutch steps: gear n is
mechanical gear (n+1)//2, odd = fast (S), even = slow (L).
Without these settings the gear column is not shown.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path

from wop.core.program_model.operations import ArcMove, LinearMove, SetSpindle, SpindleMode

from . import config


@dataclass(frozen=True)
class Gear:
    number: int
    rpm_min: float
    rpm_max: float

    @property
    def label(self) -> str:
        if config.get().gear_pairs:
            mech = (self.number + 1) // 2
            step = "S" if self.number % 2 else "L"
            return f"{self.number} ({mech}{step})"
        return str(self.number)


def read_gears(hal_file: Path | None = None, pin: str | None = None) -> list[Gear]:
    """min/max per gear from 'setp <pin>.minN / .maxN'; [] when not configured or not readable."""
    cfg = config.get()
    hal_file = hal_file or cfg.gear_hal
    pin = pin or cfg.gear_pin
    if not hal_file or not pin:
        return []
    try:
        text = Path(hal_file).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    values: dict[tuple[str, int], float] = {}
    pattern = r"^\s*setp\s+" + re.escape(pin) + r"\.(min|max)(\d+)\s+([0-9.]+)"
    for kind, number, value in re.findall(pattern, text, re.M):
        values[(kind, int(number))] = float(value)
    numbers = sorted({n for _k, n in values})
    return [Gear(n, values[("min", n)], values[("max", n)]) for n in numbers
            if ("min", n) in values and ("max", n) in values and values[("max", n)] > 0]


def _rpm(setting, radius_mm: float) -> float:
    if setting.mode is SpindleMode.CONSTANT_RPM:
        return setting.value
    rpm = setting.value * 1000.0 / (2 * math.pi * max(radius_mm, 0.5))
    return min(rpm, setting.rpm_limit) if setting.rpm_limit else rpm


def block_rpm_ranges(plan) -> list[tuple[float, float] | None]:
    """RPM range (min, max) per planned block, from its moves."""
    ranges = []
    setting = None                       # stays valid until the next SetSpindle
    for bp in plan.blocks:
        lo, hi = None, None
        for op in bp.operations:
            if isinstance(op, SetSpindle):
                setting = op.setting
            elif setting is not None and isinstance(op, (LinearMove, ArcMove)):
                r = _rpm(setting, abs(op.end.x))
                lo = r if lo is None else min(lo, r)
                hi = r if hi is None else max(hi, r)
        ranges.append(None if lo is None else (lo, hi))
    return ranges


def fitting_gears(rpm_range, gears: list[Gear]) -> list[Gear]:
    """Gears that hold the whole range; else those that reach the highest RPM."""
    if not rpm_range or not gears:
        return []
    lo, hi = rpm_range
    whole = [g for g in gears if g.rpm_min <= lo + 0.5 and hi <= g.rpm_max + 0.5]
    if whole:
        return whole
    return [g for g in gears if g.rpm_min <= hi <= g.rpm_max + 0.5]
