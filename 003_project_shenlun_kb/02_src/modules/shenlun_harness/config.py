"""Configuration loading for the shenlun Harness."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class LLMConfig:
    provider: str = "deepseek"
    base_url: str = "https://api.deepseek.com"
    extract_model: str = "deepseek-v4-flash"
    compose_model: str = "deepseek-v4-pro"
    timeout_seconds: int = 60
    max_retries: int = 2


@dataclass(frozen=True)
class EmbeddingConfig:
    provider: str = "dashscope"
    base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    model: str = "text-embedding-v4"
    dimensions: int = 1024
    batch_size: int = 10
    timeout_seconds: int = 60
    max_retries: int = 2


@dataclass(frozen=True)
class AppConfig:
    project_root: Path
    database_path: Path
    raw_snapshot_dir: Path
    processed_dir: Path
    obsidian_vault_dir: Path
    document_to_markdown_script: Path
    allowed_domains: tuple[str, ...] = field(default_factory=lambda: ("people.com.cn",))
    request_min_interval_seconds: int = 120
    crawl_seed_urls: tuple[str, ...] = field(default_factory=tuple)
    crawl_default_limit: int = 10
    crawl_max_seed_pages: int = 3
    llm: LLMConfig = field(default_factory=LLMConfig)
    embedding: EmbeddingConfig = field(default_factory=EmbeddingConfig)

    @classmethod
    def default(cls, project_root: Path | None = None) -> "AppConfig":
        root = (project_root or Path(__file__).resolve().parents[3]).resolve()
        return cls(
            project_root=root,
            database_path=root / "03_data" / "processed" / "shenlun_kb.sqlite3",
            raw_snapshot_dir=root / "03_data" / "raw" / "web_snapshots",
            processed_dir=root / "03_data" / "processed",
            obsidian_vault_dir=root / "05_outputs" / "deliverables" / "人民日报申论知识库",
            document_to_markdown_script=(
                root.parent
                / "001_project_markdown"
                / "02_src"
                / "modules"
                / "document-to-markdown"
                / "scripts"
                / "convert_documents.py"
            ),
            allowed_domains=(
                "people.com.cn",
                "paper.people.com.cn",
                "opinion.people.com.cn",
                "cpc.people.com.cn",
                "politics.people.com.cn",
            ),
            crawl_seed_urls=(
                "https://www.people.com.cn/",
                "https://cpc.people.com.cn/",
            ),
        )

    @classmethod
    def from_json(cls, path: Path) -> "AppConfig":
        config_path = Path(path).expanduser().resolve()
        raw = json.loads(config_path.read_text(encoding="utf-8"))
        configured_root = raw.get("project_root")
        root = Path(configured_root).expanduser().resolve() if configured_root else config_path.parents[2]

        def resolve(value: str) -> Path:
            candidate = Path(value)
            return candidate.expanduser().resolve() if candidate.is_absolute() else (root / candidate).resolve()

        return cls(
            project_root=root,
            database_path=resolve(raw["database_path"]),
            raw_snapshot_dir=resolve(raw["raw_snapshot_dir"]),
            processed_dir=resolve(raw["processed_dir"]),
            obsidian_vault_dir=resolve(raw["obsidian_vault_dir"]),
            document_to_markdown_script=resolve(raw["document_to_markdown_script"]),
            allowed_domains=tuple(raw.get("allowed_domains", ["people.com.cn"])),
            request_min_interval_seconds=int(raw.get("request_min_interval_seconds", 120)),
            crawl_seed_urls=tuple(raw.get("crawl_seed_urls", [])),
            crawl_default_limit=int(raw.get("crawl_default_limit", 10)),
            crawl_max_seed_pages=int(raw.get("crawl_max_seed_pages", 3)),
            llm=LLMConfig(**raw.get("llm", {})),
            embedding=EmbeddingConfig(**raw.get("embedding", {})),
        )

    def as_dict(self) -> dict[str, Any]:
        return {
            "project_root": str(self.project_root),
            "database_path": str(self.database_path),
            "raw_snapshot_dir": str(self.raw_snapshot_dir),
            "processed_dir": str(self.processed_dir),
            "obsidian_vault_dir": str(self.obsidian_vault_dir),
            "document_to_markdown_script": str(self.document_to_markdown_script),
            "allowed_domains": list(self.allowed_domains),
            "request_min_interval_seconds": self.request_min_interval_seconds,
            "crawl_seed_urls": list(self.crawl_seed_urls),
            "crawl_default_limit": self.crawl_default_limit,
            "crawl_max_seed_pages": self.crawl_max_seed_pages,
            "llm": self.llm.__dict__,
            "embedding": self.embedding.__dict__,
        }
