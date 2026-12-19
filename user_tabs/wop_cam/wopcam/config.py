# -*- coding: utf-8 -*-
"""
Settings of the WOP CAM tab, read from the INI section [WOP_CAM].

Everything is optional. Inside LinuxCNC the INI is found through the
environment variable INI_FILE_NAME (read with linuxcnc.ini); outside
(tests, screenshots) the INI named in WOPCAM_INI is read with configparser,
otherwise the defaults are used.

    from wopcam import config
    cfg = config.get()                 # loaded once
    config.set(config.Config({...}))   # tests
"""
import os
import re
from pathlib import Path

SECTION = 'WOP_CAM'
_YES = ('1', 'yes', 'true', 'on', 'ja')

# Tool types WOP knows, as used in TOOL_TYPES
TOOL_KINDS = ('turning', 'boring', 'groove', 'groove_in', 'thread', 'thread_in', 'drill', 'skip')


class _Ini(object):
    """linuxcnc.ini inside LinuxCNC, configparser elsewhere."""

    def __init__(self, path=None):
        self.path = path
        self._lc = None
        self._cp = None
        if not path:
            return
        try:
            import linuxcnc
            self._lc = linuxcnc.ini(path)
            return
        except Exception:
            pass
        try:
            import configparser
            cp = configparser.ConfigParser(strict=False, interpolation=None,
                                           inline_comment_prefixes=None, comment_prefixes=('#', ';'))
            cp.optionxform = str
            cp.read(path, encoding='utf-8')
            self._cp = cp
        except Exception:
            self._cp = None

    def find(self, section, key):
        if self._lc is not None:
            return self._lc.find(section, key)
        if self._cp is not None and self._cp.has_option(section, key):
            return self._cp.get(section, key)
        return None


def parse_tool_types(text):
    """'turning 1-19, boring 20-29, drill 50-59' -> [(1, 19, 'turning'), ...]"""
    ranges = []
    for part in re.split(r'[,;]', text or ''):
        m = re.match(r'\s*([a-z_]+)\s+(\d+)\s*(?:-\s*(\d+))?\s*$', part.strip().lower())
        if not m:
            continue
        kind = m.group(1)
        if kind not in TOOL_KINDS:
            continue
        lo = int(m.group(2))
        hi = int(m.group(3) or lo)
        ranges.append((lo, hi, kind))
    return ranges


class Config(object):
    """All settings with defaults. values: dict with INI keys (for tests)."""

    def __init__(self, values=None, ini_path=None, ini=None):
        v = dict(values or {})
        self.ini_path = ini_path
        self.ini_dir = Path(ini_path).resolve().parent if ini_path else None

        def g(key, default=None):
            val = v.get(key)
            if val is None and ini is not None:
                val = ini.find(SECTION, key)
            return default if val is None else str(val).strip()

        def other(section, key):
            val = v.get(section + '.' + key)
            if val is None and ini is not None:
                val = ini.find(section, key)
            return None if val is None else str(val).strip()

        def flag(key, default):
            val = g(key)
            return default if val in (None, '') else val.lower() in _YES

        def path(text, base=None):
            if not text:
                return None
            p = Path(os.path.expanduser(text))
            if not p.is_absolute() and (base or self.ini_dir):
                p = (base or self.ini_dir) / p
            return p

        # language: own key, else the one of the setup sheet tab, else English
        self.language = (g('LANGUAGE') or other('SETUP_SHEET', 'LANGUAGE') or 'en').lower()[:2]
        self.tab_title = g('TAB_TITLE', 'CAM')

        # where WOP lives (environment variable WOP_PATH wins)
        self.wop_path = Path(os.path.expanduser(os.environ.get('WOP_PATH') or g('WOP_PATH') or '~/wop'))

        # jobs, G-code and setup sheets
        job = g('JOB_DIR')
        if job:
            self.job_dir = path(job)
        else:
            prefix = other('DISPLAY', 'PROGRAM_PREFIX')
            base = path(prefix) if prefix else Path.home() / 'linuxcnc' / 'nc_files'
            self.job_dir = base / 'wop'

        # tool table (read only)
        table = g('TOOL_TABLE') or other('EMCIO', 'TOOL_TABLE')
        self.tool_table = path(table) if table else None
        self.tool_types = parse_tool_types(g('TOOL_TYPES', ''))   # empty = from the tool comment
        self.auto_tools = flag('AUTO_TOOLS', True)

        # outputs
        self.setup_sheet = flag('SETUP_SHEET', True)
        self.load_program = flag('LOAD_PROGRAM', True)

        # optional gear table from a HAL file: setp <GEAR_PIN>.minN / .maxN
        self.gear_hal = path(g('GEAR_HAL_FILE'))
        self.gear_pin = g('GEAR_PIN', '')
        self.gear_pairs = flag('GEAR_PAIRS', False)   # gear n = mechanical (n+1)//2, odd = fast clutch

    @property
    def gears_enabled(self):
        return bool(self.gear_hal and self.gear_pin)


_CFG = None


def load():
    path = os.environ.get('INI_FILE_NAME') or os.environ.get('WOPCAM_INI')
    if path and os.path.isfile(path):
        return Config(ini_path=path, ini=_Ini(path))
    return Config()


def get():
    global _CFG
    if _CFG is None:
        _CFG = load()
    return _CFG


def set(cfg):  # noqa: A001 - same name as in the other tabs
    global _CFG
    _CFG = cfg
