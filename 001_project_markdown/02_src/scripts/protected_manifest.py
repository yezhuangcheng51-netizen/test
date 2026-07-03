"""Create or compare read-only directory manifests.

The script never writes inside scanned roots. It records relative paths, sizes,
timestamps, and SHA-256 values in a JSON manifest under the caller's output path.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_manifest(roots: list[Path]) -> dict[str, object]:
    root_records: list[dict[str, object]] = []
    for root in roots:
        resolved = root.expanduser().resolve(strict=True)
        if not resolved.is_dir():
            raise ValueError(f"Protected root is not a directory: {resolved}")
        entries: list[dict[str, object]] = []
        for path in sorted((item for item in resolved.rglob("*") if item.is_file()), key=lambda item: str(item).casefold()):
            stat = path.stat()
            entries.append(
                {
                    "relative_path": path.relative_to(resolved).as_posix(),
                    "size": stat.st_size,
                    "mtime_ns": stat.st_mtime_ns,
                    "sha256": file_sha256(path),
                }
            )
        root_records.append(
            {
                "root": str(resolved),
                "file_count": len(entries),
                "total_bytes": sum(int(entry["size"]) for entry in entries),
                "entries": entries,
            }
        )
    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "roots": root_records,
    }


def comparable(manifest: dict[str, object]) -> list[dict[str, object]]:
    normalized: list[dict[str, object]] = []
    for root in manifest["roots"]:  # type: ignore[index]
        record = dict(root)
        record["entries"] = [
            {
                "relative_path": entry["relative_path"],
                "size": entry["size"],
                "mtime_ns": entry["mtime_ns"],
                "sha256": entry["sha256"],
            }
            for entry in record["entries"]
        ]
        normalized.append(record)
    return normalized


def main() -> int:
    parser = argparse.ArgumentParser(description="Create or compare protected directory manifests.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    create = subparsers.add_parser("create")
    create.add_argument("--root", action="append", required=True, type=Path)
    create.add_argument("--output", required=True, type=Path)

    compare = subparsers.add_parser("compare")
    compare.add_argument("--before", required=True, type=Path)
    compare.add_argument("--after", required=True, type=Path)
    compare.add_argument("--report", required=True, type=Path)

    args = parser.parse_args()

    if args.command == "create":
        manifest = build_manifest(args.root)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        for root in manifest["roots"]:
            print(f"{root['root']}: {root['file_count']} files, {root['total_bytes']} bytes")
        return 0

    before = json.loads(args.before.read_text(encoding="utf-8"))
    after = json.loads(args.after.read_text(encoding="utf-8"))
    identical = comparable(before) == comparable(after)
    report = {
        "identical": identical,
        "before": str(args.before.resolve()),
        "after": str(args.after.resolve()),
        "compared_at": datetime.now(timezone.utc).isoformat(),
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("IDENTICAL" if identical else "DIFFERENT")
    return 0 if identical else 1


if __name__ == "__main__":
    raise SystemExit(main())
