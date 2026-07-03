"""Core conversion functions for the document-to-markdown Skill."""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".pptx",
    ".xlsx",
    ".xls",
    ".html",
    ".htm",
    ".csv",
    ".json",
    ".xml",
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
    ".bmp",
    ".tif",
    ".tiff",
    ".webp",
    ".zip",
}


@dataclass(frozen=True)
class ConversionOptions:
    profile: str = "general"
    pdf_engine: str = "auto"
    magic_pdf: str = "magic-pdf.exe"
    mode: str = "auto"
    overwrite: bool = False
    mineru_config: Path | None = None
    yolo_config_dir: Path | None = None
    markitdown_python: Path | None = None


class ConverterFailure(RuntimeError):
    def __init__(self, message: str, details: dict[str, Any]):
        super().__init__(message)
        self.details = details


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def package_version(name: str) -> str | None:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def select_engine(source: Path, profile: str, pdf_engine: str) -> str:
    if source.suffix.lower() != ".pdf":
        return "markitdown"
    if pdf_engine != "auto":
        return pdf_engine
    return "mineru" if profile == "research" else "markitdown"


def validate_roots(input_path: Path, output_root: Path) -> tuple[Path, Path]:
    source = input_path.expanduser().resolve(strict=True)
    output = output_root.expanduser().resolve()
    if source.is_dir() and (output == source or source in output.parents):
        raise ValueError("Output directory must not be the input directory or a descendant of it.")
    if source.is_file() and output == source:
        raise ValueError("Output path must be a directory, not the source file.")
    return source, output


def discover_inputs(source: Path) -> list[Path]:
    if source.is_file():
        return [source] if source.suffix.lower() in SUPPORTED_EXTENSIONS else []
    return sorted(
        (
            path
            for path in source.rglob("*")
            if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
        ),
        key=lambda path: str(path).casefold(),
    )


def relative_source_path(source: Path, input_root: Path) -> Path:
    return Path(source.name) if input_root.is_file() else source.relative_to(input_root)


def result_directory(output_root: Path, relative_path: Path, reserve: int = 40) -> Path:
    candidate = output_root / relative_path.parent / relative_path.name
    if len(str(candidate)) + reserve <= 240:
        return candidate
    digest = hashlib.sha256(relative_path.as_posix().encode("utf-8")).hexdigest()[:16]
    return output_root / "_long_paths" / f"doc_{digest}"


def ensure_within(path: Path, root: Path) -> None:
    resolved_path = path.resolve()
    resolved_root = root.resolve()
    if resolved_path != resolved_root and resolved_root not in resolved_path.parents:
        raise ValueError(f"Path escapes output root: {resolved_path}")


def remove_result_for_overwrite(result_dir: Path, output_root: Path) -> None:
    ensure_within(result_dir, output_root)
    if result_dir.exists():
        shutil.rmtree(result_dir)


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")


def convert_with_markitdown(
    source: Path,
    result_dir: Path,
    markitdown_python: Path | None,
) -> tuple[str, dict[str, Any]]:
    python_executable = (
        markitdown_python.expanduser().resolve(strict=True)
        if markitdown_python is not None
        else Path(sys.executable).resolve()
    )
    worker = Path(__file__).with_name("markitdown_worker.py").resolve(strict=True)
    worker_output = result_dir / ".markitdown-worker.md"
    command = [
        str(python_executable),
        str(worker),
        "--input",
        str(source),
        "--output",
        str(worker_output),
    ]
    completed = subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    details: dict[str, Any] = {
        "command": command,
        "returncode": completed.returncode,
        "stdout": completed.stdout.strip(),
        "stderr": completed.stderr.strip(),
        "python_executable": str(python_executable),
    }
    if completed.returncode != 0 or not worker_output.is_file():
        raise ConverterFailure(
            "MarkItDown worker failed: "
            f"{completed.stderr.strip() or completed.stdout.strip() or 'no output'}",
            details,
        )
    try:
        markdown = worker_output.read_text(encoding="utf-8")
    finally:
        worker_output.unlink(missing_ok=True)
    if not markdown.strip():
        raise ConverterFailure("MarkItDown worker returned empty Markdown.", details)
    try:
        worker_metadata = json.loads(completed.stdout)
    except json.JSONDecodeError:
        worker_metadata = {}
    details.update(worker_metadata)
    return markdown, details


def choose_mineru_markdown(artifacts_root: Path) -> Path:
    candidates = [path for path in artifacts_root.rglob("*.md") if path.is_file()]
    if not candidates:
        raise RuntimeError(f"MinerU completed but produced no Markdown under: {artifacts_root}")
    return max(candidates, key=lambda path: path.stat().st_size)


def convert_with_mineru(
    source: Path,
    output_root: Path,
    result_dir: Path,
    source_hash: str,
    magic_pdf: str,
    mode: str,
    mineru_config: Path | None,
    yolo_config_dir: Path | None,
) -> tuple[str, dict[str, Any]]:
    artifacts_root = result_dir / "artifacts" / "mineru"
    artifacts_root.mkdir(parents=True, exist_ok=True)

    staging_root = output_root / ".staging"
    stage_dir = staging_root / source_hash[:16]
    ensure_within(stage_dir, output_root)
    if stage_dir.exists():
        shutil.rmtree(stage_dir)
    stage_dir.mkdir(parents=True, exist_ok=True)
    staged_pdf = stage_dir / "source.pdf"
    shutil.copy2(source, staged_pdf)

    command = [magic_pdf, "-p", str(staged_pdf), "-o", str(artifacts_root), "-m", mode]
    environment = os.environ.copy()
    if mineru_config is not None:
        resolved_config = mineru_config.expanduser().resolve(strict=True)
        environment["MINERU_TOOLS_CONFIG_JSON"] = str(resolved_config)
    if yolo_config_dir is not None:
        resolved_yolo = yolo_config_dir.expanduser().resolve()
        resolved_yolo.mkdir(parents=True, exist_ok=True)
        environment["YOLO_CONFIG_DIR"] = str(resolved_yolo)
    try:
        completed = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=environment,
        )
        details: dict[str, Any] = {
            "magic_pdf_distribution_version": package_version("magic-pdf"),
            "command": command,
            "returncode": completed.returncode,
            "stdout": completed.stdout.strip(),
            "stderr": completed.stderr.strip(),
            "mineru_config": environment.get("MINERU_TOOLS_CONFIG_JSON"),
            "yolo_config_dir": environment.get("YOLO_CONFIG_DIR"),
        }
        if completed.returncode != 0:
            raise ConverterFailure(
                f"MinerU/Magic-PDF failed with exit code {completed.returncode}: "
                f"{completed.stderr.strip()}",
                details,
            )
        try:
            markdown_path = choose_mineru_markdown(artifacts_root)
        except RuntimeError as exc:
            raise ConverterFailure(str(exc), details) from exc
        details["selected_markdown"] = str(markdown_path)
        return markdown_path.read_text(encoding="utf-8", errors="replace"), details
    finally:
        if stage_dir.exists():
            shutil.rmtree(stage_dir)
        if staging_root.exists() and not any(staging_root.iterdir()):
            staging_root.rmdir()


def source_metadata(source: Path, source_hash: str) -> dict[str, Any]:
    stat = source.stat()
    return {
        "source_path": str(source),
        "source_name": source.name,
        "source_size": stat.st_size,
        "source_mtime_ns": stat.st_mtime_ns,
        "source_sha256": source_hash,
    }


def convert_file(
    source: Path,
    input_root: Path,
    output_root: Path,
    options: ConversionOptions,
) -> dict[str, Any]:
    relative_path = relative_source_path(source, input_root)
    engine = select_engine(source, options.profile, options.pdf_engine)
    result_dir = result_directory(
        output_root,
        relative_path,
        reserve=140 if engine == "mineru" else 40,
    )
    ensure_within(result_dir, output_root)
    markdown_path = result_dir / "document.md"
    metadata_path = result_dir / "conversion.json"
    source_hash = sha256_file(source)

    if markdown_path.exists() and not options.overwrite:
        return {
            "status": "skipped",
            "source_path": str(source),
            "relative_path": relative_path.as_posix(),
            "output_markdown": str(markdown_path),
            "engine": engine,
            "source_sha256": source_hash,
        }

    if options.overwrite:
        remove_result_for_overwrite(result_dir, output_root)
    result_dir.mkdir(parents=True, exist_ok=True)

    started_at = utc_now()
    started = time.perf_counter()
    metadata: dict[str, Any] = {
        "schema_version": 1,
        **source_metadata(source, source_hash),
        "relative_path": relative_path.as_posix(),
        "result_directory": str(result_dir),
        "profile": options.profile,
        "requested_pdf_engine": options.pdf_engine,
        "selected_engine": engine,
        "started_at": started_at,
        "status": "running",
    }

    try:
        if engine == "mineru":
            markdown, converter_details = convert_with_mineru(
                source=source,
                output_root=output_root,
                result_dir=result_dir,
                source_hash=source_hash,
                magic_pdf=options.magic_pdf,
                mode=options.mode,
                mineru_config=options.mineru_config,
                yolo_config_dir=options.yolo_config_dir,
            )
        else:
            markdown, converter_details = convert_with_markitdown(
                source=source,
                result_dir=result_dir,
                markitdown_python=options.markitdown_python,
            )

        markdown_path.write_text(markdown.rstrip() + os.linesep, encoding="utf-8")
        metadata.update(
            {
                "status": "success",
                "output_markdown": str(markdown_path),
                "output_markdown_sha256": sha256_file(markdown_path),
                "converter_details": converter_details,
            }
        )
    except Exception as exc:
        metadata.update(
            {
                "status": "failure",
                "error_type": type(exc).__name__,
                "error": str(exc),
            }
        )
        if isinstance(exc, ConverterFailure):
            metadata["converter_details"] = exc.details
    finally:
        metadata["finished_at"] = utc_now()
        metadata["elapsed_seconds"] = round(time.perf_counter() - started, 6)
        write_json(metadata_path, metadata)

    return metadata
