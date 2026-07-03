"""Inspect converter routing and optionally run a visible single-file conversion."""

from __future__ import annotations

import argparse
import json
import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

from conversion_core import package_version, select_engine


def load_runtime_config(path: Path | None) -> dict[str, str]:
    config_path = path
    if config_path is None:
        candidate = Path(__file__).resolve().parents[1] / "runtime.local.json"
        if candidate.is_file():
            config_path = candidate
    if config_path is None:
        return {}
    return json.loads(config_path.expanduser().resolve(strict=True).read_text(encoding="utf-8"))


def external_package_version(python_executable: Path | None, distribution: str) -> str | None:
    if python_executable is None or not python_executable.is_file():
        return None
    command = [
        str(python_executable),
        "-c",
        f"import importlib.metadata as m; print(m.version({distribution!r}))",
    ]
    completed = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return completed.stdout.strip() if completed.returncode == 0 else None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--profile", choices=["general", "research"], default="general")
    parser.add_argument("--pdf-engine", choices=["auto", "markitdown", "mineru"], default="auto")
    parser.add_argument("--runtime-config", type=Path)
    parser.add_argument("--markitdown-python", type=Path)
    parser.add_argument("--magic-pdf", default=None)
    parser.add_argument("--mineru-config", type=Path)
    parser.add_argument("--yolo-config-dir", type=Path)
    parser.add_argument("--mode", choices=["auto", "txt", "ocr"], default="auto")
    parser.add_argument("--run", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    runtime = load_runtime_config(args.runtime_config)
    markitdown_python = args.markitdown_python or (
        Path(runtime["markitdown_python"]) if runtime.get("markitdown_python") else None
    )
    magic_pdf = args.magic_pdf or runtime.get("magic_pdf", "magic-pdf.exe")
    mineru_config = args.mineru_config or (
        Path(runtime["mineru_config"]) if runtime.get("mineru_config") else None
    )
    yolo_config_dir = args.yolo_config_dir or (
        Path(runtime["yolo_config_dir"]) if runtime.get("yolo_config_dir") else None
    )
    source = args.input.expanduser().resolve()
    if not source.is_file():
        print(f"Input is not a file: {source}", file=sys.stderr)
        return 2

    selected = select_engine(source, args.profile, args.pdf_engine)
    print(f"Python:              {sys.version.split()[0]}")
    print(f"Input:               {source}")
    print(f"Profile:             {args.profile}")
    print(f"Requested PDF engine:{args.pdf_engine}")
    print(f"Selected engine:     {selected}")
    print(f"Controller MarkItDown module: {bool(importlib.util.find_spec('markitdown'))}")
    print(f"Controller MarkItDown version:{package_version('markitdown')}")
    print(f"MarkItDown Python:   {markitdown_python}")
    print(
        "MarkItDown runtime version: "
        f"{external_package_version(markitdown_python, 'markitdown')}"
    )
    print(f"Magic-PDF command:   {shutil.which(magic_pdf) or magic_pdf}")
    print(f"Magic-PDF version:   {package_version('magic-pdf')}")
    print(f"MinerU config:       {mineru_config}")
    print(f"YOLO config dir:     {yolo_config_dir}")

    if not args.run:
        return 0
    if args.output is None:
        print("--output is required with --run.", file=sys.stderr)
        return 2

    converter = Path(__file__).with_name("convert_documents.py")
    command = [
        sys.executable,
        str(converter),
        "--input",
        str(source),
        "--output",
        str(args.output),
        "--profile",
        args.profile,
        "--pdf-engine",
        args.pdf_engine,
        "--magic-pdf",
        magic_pdf,
        "--mode",
        args.mode,
        "--overwrite",
    ]
    if markitdown_python is not None:
        command.extend(["--markitdown-python", str(markitdown_python)])
    if mineru_config is not None:
        command.extend(["--mineru-config", str(mineru_config)])
    if yolo_config_dir is not None:
        command.extend(["--yolo-config-dir", str(yolo_config_dir)])
    print("Command:")
    print(subprocess.list2cmdline(command))
    return subprocess.run(command, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
