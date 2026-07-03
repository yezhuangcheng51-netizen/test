"""Non-sensitive GUI configuration."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class GuiConfig:
    schedule_enabled: bool = False
    schedule_time: str = "08:00"
    schedule_limit: int = 10
    last_scheduled_run_date: str = ""

    @classmethod
    def load(cls, path: Path) -> "GuiConfig":
        path = Path(path)
        if not path.exists():
            return cls()
        raw = json.loads(path.read_text(encoding="utf-8"))
        allowed = {field: raw[field] for field in asdict(cls()).keys() if field in raw}
        return cls(**allowed)

    def save(self, path: Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding="utf-8")
