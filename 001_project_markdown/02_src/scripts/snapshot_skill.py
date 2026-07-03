"""Create a source-only, hash-audited snapshot of an installed Codex skill."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--destination", required=True, type=Path)
    args = parser.parse_args()

    source = args.source.expanduser().resolve(strict=True)
    destination = args.destination.expanduser().resolve()
    if not source.is_dir():
        raise SystemExit(f"Source is not a directory: {source}")
    if destination.exists():
        raise SystemExit(f"Destination already exists: {destination}")

    records: list[dict[str, object]] = []
    destination.mkdir(parents=True)
    for path in sorted(item for item in source.rglob("*") if item.is_file()):
        if "__pycache__" in path.parts or path.suffix == ".pyc":
            continue
        relative = path.relative_to(source)
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        records.append(
            {
                "relative_path": relative.as_posix(),
                "size": target.stat().st_size,
                "sha256": sha256(target),
            }
        )

    manifest = {
        "source": str(source),
        "snapshot": str(destination),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "excluded": ["__pycache__", "*.pyc"],
        "files": records,
    }
    (destination / "snapshot-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Snapshot created: {destination} ({len(records)} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
