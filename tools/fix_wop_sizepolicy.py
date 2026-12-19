# -*- coding: utf-8 -*-
"""
Small fix for WOP 0.1.0 on Debian 13 (PySide6 from apt).

WOP's wop/ui/qt/panel_splitter.py copies a size policy with QSizePolicy(other).
The PySide6 shipped with Debian 13 has no such copy constructor, so WOP's own
window fails with "QSizePolicy.__init__ called with wrong argument types"
(the CAM tab itself does not use that file, but WOP's self test and window do).

This script replaces the line with a field-by-field copy. It changes nothing
if the line is not there (fixed upstream) or the fix is already applied.

    python3 tools/fix_wop_sizepolicy.py ~/wop

Run it again after every 'git pull' in the WOP folder.
"""
import sys
from pathlib import Path

OLD = "                    policy = QSizePolicy(self._open_policies[index])\n"
NEW = (
    "                    src = self._open_policies[index]  # wop_cam fix: no QSizePolicy(other) in Debian 13 PySide6\n"
    "                    policy = QSizePolicy(src.horizontalPolicy(), src.verticalPolicy(), src.controlType())\n"
    "                    policy.setHorizontalStretch(src.horizontalStretch())\n"
    "                    policy.setVerticalStretch(src.verticalStretch())\n"
    "                    policy.setHeightForWidth(src.hasHeightForWidth())\n"
    "                    policy.setWidthForHeight(src.hasWidthForHeight())\n"
    "                    policy.setRetainSizeWhenHidden(src.retainSizeWhenHidden())\n"
)


def main(argv):
    root = Path(argv[1] if len(argv) > 1 else "~/wop").expanduser()
    path = root / "wop" / "ui" / "qt" / "panel_splitter.py"
    if not path.is_file():
        print("not found:", path)
        return 1
    text = path.read_text(encoding="utf-8")
    if "wop_cam fix" in text or "Ditte-Fix" in text:
        print("already fixed:", path)
        return 0
    if text.count(OLD) != 1:
        print("line not found - probably fixed in WOP itself, nothing to do:", path)
        return 0
    path.write_text(text.replace(OLD, NEW), encoding="utf-8", newline="\n")
    print("fixed:", path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
