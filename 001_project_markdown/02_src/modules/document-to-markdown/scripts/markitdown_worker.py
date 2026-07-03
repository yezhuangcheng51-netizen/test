"""Run one MarkItDown conversion inside the dedicated MarkItDown environment."""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import sys
from pathlib import Path


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff", ".webp"}


def image_placeholder(source: Path) -> str:
    from PIL import Image

    with Image.open(source) as image:
        image_format = image.format or source.suffix.lstrip(".").upper() or "unknown"
        width, height = image.size
    return (
        "# Image\n\n"
        f"- Source file: `{source.name}`\n"
        f"- Format: {image_format}\n"
        f"- Dimensions: {width} x {height} pixels\n\n"
        "> No local OCR, ExifTool metadata, or multimodal description was configured. "
        "No image content was inferred."
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    source = args.input.expanduser().resolve(strict=True)
    try:
        from markitdown import MarkItDown

        result = MarkItDown(enable_plugins=False).convert(source)
        markdown = getattr(result, "markdown", None)
        if markdown is None:
            markdown = getattr(result, "text_content", None)
        if not isinstance(markdown, str):
            raise RuntimeError("MarkItDown returned a non-text result.")
        if not markdown.strip() and source.suffix.lower() in IMAGE_EXTENSIONS:
            markdown = image_placeholder(source)
        if not markdown.strip():
            raise RuntimeError("MarkItDown returned empty Markdown.")

        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(markdown.rstrip() + "\n", encoding="utf-8")
        print(
            json.dumps(
                {
                    "markitdown_version": importlib.metadata.version("markitdown"),
                    "worker_python": sys.executable,
                    "image_placeholder": source.suffix.lower() in IMAGE_EXTENSIONS
                    and markdown.startswith("# Image\n"),
                },
                ensure_ascii=False,
            )
        )
        return 0
    except Exception as exc:
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
