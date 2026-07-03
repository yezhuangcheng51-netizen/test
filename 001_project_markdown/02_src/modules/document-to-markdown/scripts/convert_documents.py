"""Convert one document or a directory tree into traceable Markdown outputs."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from conversion_core import (
    ConversionOptions,
    append_jsonl,
    convert_file,
    discover_inputs,
    validate_roots,
)


def load_runtime_config(path: Path | None) -> dict[str, str]:
    config_path = path
    if config_path is None:
        candidate = Path(__file__).resolve().parents[1] / "runtime.local.json"
        if candidate.is_file():
            config_path = candidate
    if config_path is None:
        return {}
    return json.loads(config_path.expanduser().resolve(strict=True).read_text(encoding="utf-8"))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Input file or directory.")
    parser.add_argument("--output", required=True, type=Path, help="Output root directory.")
    parser.add_argument(
        "--profile",
        choices=["general", "research"],
        default="general",
        help="PDF routing profile. Non-PDF formats always use MarkItDown.",
    )
    parser.add_argument(
        "--pdf-engine",
        choices=["auto", "markitdown", "mineru"],
        default="auto",
        help="Explicit PDF converter override.",
    )
    parser.add_argument("--runtime-config", type=Path, default=None)
    parser.add_argument("--markitdown-python", type=Path, default=None)
    parser.add_argument("--magic-pdf", default=None, help="Magic-PDF executable.")
    parser.add_argument(
        "--mineru-config",
        type=Path,
        default=None,
        help="MinerU JSON config mapped to MINERU_TOOLS_CONFIG_JSON.",
    )
    parser.add_argument(
        "--yolo-config-dir",
        type=Path,
        default=None,
        help="Writable runtime directory mapped to YOLO_CONFIG_DIR.",
    )
    parser.add_argument("--mode", choices=["auto", "txt", "ocr"], default="auto")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument(
        "--log-file",
        type=Path,
        default=None,
        help="JSONL log path. Defaults to <output>/conversion-log.jsonl.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    runtime = load_runtime_config(args.runtime_config)
    try:
        input_root, output_root = validate_roots(args.input, args.output)
    except (FileNotFoundError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2

    files = discover_inputs(input_root)
    if not files:
        print(f"No supported input files found: {input_root}", file=sys.stderr)
        return 2

    output_root.mkdir(parents=True, exist_ok=True)
    log_path = args.log_file.resolve() if args.log_file else output_root / "conversion-log.jsonl"
    options = ConversionOptions(
        profile=args.profile,
        pdf_engine=args.pdf_engine,
        magic_pdf=args.magic_pdf or runtime.get("magic_pdf", "magic-pdf.exe"),
        mode=args.mode,
        overwrite=args.overwrite,
        mineru_config=args.mineru_config
        or (Path(runtime["mineru_config"]) if runtime.get("mineru_config") else None),
        yolo_config_dir=args.yolo_config_dir
        or (Path(runtime["yolo_config_dir"]) if runtime.get("yolo_config_dir") else None),
        markitdown_python=args.markitdown_python
        or (
            Path(runtime["markitdown_python"])
            if runtime.get("markitdown_python")
            else None
        ),
    )

    counts = {"success": 0, "skipped": 0, "failure": 0}
    print(f"Discovered {len(files)} supported file(s).")
    for source in files:
        result = convert_file(source, input_root, output_root, options)
        status = str(result["status"])
        counts[status] += 1
        append_jsonl(log_path, result)
        print(f"{status.upper():7} {source} [{result.get('engine', result.get('selected_engine'))}]")
        if status == "failure":
            print(f"        {result.get('error')}", file=sys.stderr)

    print(
        f"Summary: {counts['success']} succeeded, "
        f"{counts['skipped']} skipped, {counts['failure']} failed."
    )
    return 1 if counts["failure"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
