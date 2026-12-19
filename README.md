# Probe Basic Lathe – WOP CAM tab

A user tab for [Probe Basic Lathe](https://github.com/kcjengr/probe_basic) (LinuxCNC, QtPyVCP) to
**program lathe parts right at the machine** – with a touch screen and a keyboard, no PC and no
CAD/CAM package needed. Built for a retrofitted Gildemeister NEF 480 lathe ("Ditte").

The planning core is **[WOP – Workshop Optimised Programming](https://github.com/LooksAboutRight/Workshop-Optimised-Programming)**
by LooksAboutRight ([forum thread](https://forum.linuxcnc.org/31-cad-cam/59378-i-made-a-cam-program-for-my-lathe-ai-made-it)).
WOP plans the tool paths, checks them for collisions (insert *and* holder) and writes the G-code.
This tab is a touch-friendly front end for WOP inside Probe Basic. WOP is **not** included here –
you install it separately (see below). Tested with WOP 0.1.0.

[Deutsche Kurzfassung](README.de.md)

![WOP CAM tab: operation list, form, preview](docs/wop_cam_en.png)

## What it does

- **Jobs** (`*.wop.json`): new, open (a touch list instead of a file dialog), save – in `~/linuxcnc/nc_files/wop`.
- **Operation list:** setup/stock, then blocks – facing, turning/boring, contour turning, grooving/parting,
  drilling, threading, machine function. Add, copy, delete, move, switch on/off, undo.
- **Forms** from WOP's own field descriptions. Tap a number field → large number pad; with a keyboard just type,
  Enter takes the value and jumps to the next field.
- **Contours as a table** – one row per point (Ø, Z), corner fillet R or chamfer C, arcs with radius and G2/G3,
  live preview, the faulty row turns red. No mouse sketching needed.
- **Tools from the LinuxCNC tool table – read only.** Offsets stay in LinuxCNC (the G-code only calls
  `T.. M6` / `G43 H..`), so tools you have touched off are never changed.
- **PLAN on request** (in a background thread), then collision and power check; coloured status bar.
- **GENERATE & LOAD:** writes `<job>.ngc` and a simple **setup sheet** `<job>.html`, then loads the program.
  The [setup sheet tab](https://github.com/EderenBarnworks/probe-basic-setup-sheet) shows the sheet automatically.
- English and German, chosen in the INI.

| Contour table | Tools from LinuxCNC |
|---|---|
| ![Contour table](docs/contours_en.png) | ![Tools](docs/tools_en.png) |

## Requirements

- LinuxCNC 2.9, Probe Basic Lathe on **PySide6** (QtPyVCP 6, e.g. Debian 13 "Trixie").
  WOP itself uses PySide6, so a PyQt5 installation does not work.
- Python 3.11 or newer (Debian 13: 3.13), `python3-numpy`, `python3-ezdxf`, PySide6 SVG modules.

## Install

1. **WOP** – from Debian packages, so Probe Basic's Python can import it (no second PySide6 via pip):

   ```bash
   sudo apt install git python3-numpy python3-ezdxf python3-pyside6.qtsvg python3-pyside6.qtsvgwidgets
   git clone https://github.com/LooksAboutRight/Workshop-Optimised-Programming.git ~/wop
   ```

   Do **not** put WOP into your config folder. Optional: WOP's own window (`python3 ~/wop/tools/wop_app.py`)
   to set up the machine and toolboxes; with Debian 13's PySide6 it needs the small fix
   `python3 tools/fix_wop_sizepolicy.py ~/wop` (run it again after every `git pull`). The tab itself does not need it.

2. **Machine in WOP** – WOP checks travel, speeds and power against a machine definition. Start WOP once
   (`python3 ~/wop/tools/wop_app.py`), *File → Machines… → Import… → LinuxCNC ini*, fill in what is missing
   (spindle min/max RPM, power), *Make default*. Without a machine the tab still works, but skips those checks.

3. **Tab** – copy `user_tabs/wop_cam` into your config's `user_tabs` folder (folder, `.py` and `.ui` have the same name):

   ```ini
   [DISPLAY]
   USER_TABS_PATH = user_tabs/
   ```

4. **Settings** (optional) – see [`examples/wop_cam.ini`](examples/wop_cam.ini):

   ```ini
   [WOP_CAM]
   LANGUAGE = en                 # en / de (else [SETUP_SHEET] LANGUAGE)
   TAB_TITLE = CAM
   WOP_PATH = ~/wop
   JOB_DIR =                     # default <[DISPLAY] PROGRAM_PREFIX>/wop or ~/linuxcnc/nc_files/wop
   TOOL_TABLE =                  # default [EMCIO] TOOL_TABLE (read only)
   TOOL_TYPES =                  # e.g. turning 1-19, boring 20-29, groove 30-39, thread 40-44, thread_in 45-49, drill 50-59, groove_in 60-69
   AUTO_TOOLS = 1                # read the tools at start, NEW and OPEN
   SETUP_SHEET = 1
   LOAD_PROGRAM = 1
   GEAR_HAL_FILE =               # optional gear column in the setup sheet, see below
   GEAR_PIN =
   GEAR_PAIRS = 0
   ```

### Tools

The tab reads the LinuxCNC tool table and turns every entry into a WOP tool: nose radius = D/2,
Q1/Q4 = left hand, offset H = T number. The **type** comes from

- `TOOL_TYPES` number ranges (types: `turning boring groove groove_in thread thread_in drill skip`), or
- without it, words in the tool comment: *thread*, *groove/parting*, *drill*, *boring*, plus *internal/inside*
  for inside tools; everything else is a turning tool. See [`examples/tool.tbl`](examples/tool.tbl).

What the table cannot tell: the **holder shape** (WOP uses its standard shape per type, so the collision check
is only rough) and the **blade width** of grooving tools (WOP default 3 mm). A block whose T number is missing in
LinuxCNC is reported. Glued words such as `I+90.000A000` (written by some tool table editors) are read like
LinuxCNC reads them. A table that still looks like inch (D below 0.1 mm) gives a warning.

WOP toolboxes can still be used from the **TOOLS** dialog.

### Contours

Row 1 is the start point (front, highest Z), then towards the chuck – Ø and Z absolute, as on the drawing.
Tap **Corner** to cycle – / R / C, tap **Direction** to swap G2 / G3 (check the bulge in the preview).
WOP rounds and chamfers only between two straight lines. Contours drawn in WOP's sketch editor or imported
from DXF are shown but can only be changed in WOP.

### Gear column (optional)

For a manual gearbox whose ranges are set in HAL (`setp mygearbox.0.min1 1232`, `…max1 2240` …):
`GEAR_HAL_FILE = hallib/main.hal`, `GEAR_PIN = mygearbox.0`. The setup sheet then lists the gears that can run
each block's speed range. `GEAR_PAIRS = 1` labels gears as pairs of a two-step clutch (`3 (2S)`).
The G-code does **not** select a gear.

## Safety

WOP's author says it clearly, and it applies here too: **every postprocessor can crash a machine.**

- Read the G-code and run every new program **in the air** first, with low feed and rapid override, single block.
- The collision check uses standard holder shapes and cannot see what you clamped – it helps, it does not replace your eyes.
- Check that the spindle speed fits the gear you have engaged.
- WOP's LinuxCNC post has been run on very few machines. Roughing comes as plain moves (no G71),
  threads as G76, drilling as G81/G82/G83/G73.

## Limitations

- Tools are not edited in the tab (they come from LinuxCNC).
- WOP's "custom path" block needs the sketch editor and is not offered.
- WOP's own messages and some list entries stay English.

## Development

```bash
WOP_PATH=~/wop python3 -m unittest discover -s tests -v          # no Qt, no LinuxCNC
WOP_PATH=~/wop QT_QPA_PLATFORM=offscreen python3 tools/screenshots.py
```

## Credits

- **WOP** – Workshop Optimised Programming, © LooksAboutRight, MIT licence. This tab only imports it.
- Inspired, like WOP, by Andy Pugh's lathe macros for LinuxCNC.
- Written together with Claude (Anthropic), tested at the machine by the author.

## License

GPL-3.0 – see [LICENSE](LICENSE). WOP keeps its own MIT licence.
