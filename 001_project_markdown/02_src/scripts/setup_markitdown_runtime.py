"""Create or repair the project-owned MarkItDown virtual environment offline."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_VENV = PROJECT_ROOT / "02_src" / "runtime" / "markitdown-venv"
DEFAULT_WHEELHOUSE = PROJECT_ROOT / "02_src" / "runtime" / "wheelhouse"
DEFAULT_REQUIREMENTS = PROJECT_ROOT / "02_src" / "configs" / "requirements.lock.txt"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--venv", type=Path, default=DEFAULT_VENV)
    parser.add_argument("--wheelhouse", type=Path, default=DEFAULT_WHEELHOUSE)
    parser.add_argument("--requirements", type=Path, default=DEFAULT_REQUIREMENTS)
    args = parser.parse_args()

    venv = args.venv.resolve()
    wheelhouse = args.wheelhouse.resolve(strict=True)
    requirements = args.requirements.resolve(strict=True)
    python_executable = venv / "Scripts" / "python.exe"

    if not python_executable.is_file():
        venv.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)

    subprocess.run(
        [
            str(python_executable),
            "-m",
            "pip",
            "install",
            "--no-index",
            "--find-links",
            str(wheelhouse),
            "-r",
            str(requirements),
        ],
        check=True,
    )
    subprocess.run([str(python_executable), "-m", "pip", "check"], check=True)
    subprocess.run(
        [
            str(python_executable),
            "-c",
            "import importlib.metadata as m; print(m.version('markitdown'))",
        ],
        check=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
