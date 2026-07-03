"""PyInstaller-safe launcher for the 人民日报申论知识库 desktop GUI."""

from __future__ import annotations

import os
import sys
from pathlib import Path


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

if getattr(sys, "frozen", False):
    ROOT = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)).resolve()
else:
    ROOT = Path(__file__).resolve().parents[2]

MODULES = ROOT / "02_src" / "modules"
if str(MODULES) not in sys.path:
    sys.path.insert(0, str(MODULES))

from shenlun_gui.app import run_app, smoke_test


def main() -> int:
    if "--smoke-test" in sys.argv or os.environ.get("SHENLUN_GUI_SMOKE_TEST") == "1":
        return smoke_test(ROOT)
    return run_app(ROOT)


if __name__ == "__main__":
    raise SystemExit(main())
