"""Install document-to-markdown and remove only the allowlisted legacy skill.

Run only after tests pass. The script refuses ambiguous paths and never touches
the protected desktop data directories.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path


PROTECTED_ROOTS = tuple(
    Path(path).resolve()
    for path in (
        r"C:\Users\96961\Desktop\paper",
        r"C:\Users\96961\Desktop\paper_md",
        r"C:\Users\96961\Desktop\letter_md",
    )
)
EXPECTED_NEW = Path(r"C:\Users\96961\.codex\skills\document-to-markdown").resolve()
EXPECTED_OLD = Path(r"C:\Users\96961\.codex\skills\research-paper-digitization").resolve()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def manifest(root: Path) -> dict[str, str]:
    return {
        path.relative_to(root).as_posix(): sha256(path)
        for path in sorted(item for item in root.rglob("*") if item.is_file() and "__pycache__" not in item.parts)
        if path.name != "runtime.local.json" and path.suffix != ".pyc"
    }


def ensure_safe_target(path: Path, expected: Path) -> None:
    resolved = path.resolve()
    if resolved != expected:
        raise ValueError(f"Refusing unexpected target: {resolved}; expected: {expected}")
    if resolved in PROTECTED_ROOTS or any(root in resolved.parents for root in PROTECTED_ROOTS):
        raise ValueError(f"Refusing protected target: {resolved}")
    skills_root = expected.parent
    if resolved == skills_root:
        raise ValueError("Refusing to operate on the skills root.")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--install", action="store_true")
    parser.add_argument("--remove-legacy", action="store_true")
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--markitdown-python", type=Path)
    parser.add_argument("--magic-pdf")
    parser.add_argument("--mineru-config", type=Path)
    parser.add_argument("--yolo-config-dir", type=Path)
    args = parser.parse_args()

    source = args.source.resolve(strict=True)
    ensure_safe_target(EXPECTED_NEW, EXPECTED_NEW)
    ensure_safe_target(EXPECTED_OLD, EXPECTED_OLD)

    report: dict[str, object] = {
        "source": str(source),
        "new_target": str(EXPECTED_NEW),
        "legacy_target": str(EXPECTED_OLD),
        "installed": False,
        "source_install_match": False,
        "legacy_removed": False,
    }

    if args.install:
        if EXPECTED_NEW.exists():
            shutil.rmtree(EXPECTED_NEW)
        shutil.copytree(source, EXPECTED_NEW, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        runtime_config = {
            "schema_version": 1,
            "markitdown_python": str(args.markitdown_python.resolve(strict=True))
            if args.markitdown_python
            else None,
            "magic_pdf": args.magic_pdf,
            "mineru_config": str(args.mineru_config.resolve(strict=True))
            if args.mineru_config
            else None,
            "yolo_config_dir": str(args.yolo_config_dir.resolve())
            if args.yolo_config_dir
            else None,
        }
        if all(runtime_config[key] for key in ("markitdown_python", "magic_pdf")):
            (EXPECTED_NEW / "runtime.local.json").write_text(
                json.dumps(runtime_config, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        report["installed"] = True
        report["source_install_match"] = manifest(source) == manifest(EXPECTED_NEW)
        if not report["source_install_match"]:
            raise RuntimeError("Installed skill differs from project source.")

    if args.remove_legacy:
        installed_match = EXPECTED_NEW.is_dir() and manifest(source) == manifest(EXPECTED_NEW)
        report["source_install_match"] = installed_match
        if not installed_match:
            raise RuntimeError("Refusing legacy removal before installed skill matches source.")
        if EXPECTED_OLD.exists():
            shutil.rmtree(EXPECTED_OLD)
        report["legacy_removed"] = not EXPECTED_OLD.exists()

    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
