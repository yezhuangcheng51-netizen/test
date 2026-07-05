"""Adapter around the existing document-to-markdown project skill."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from shenlun_harness.config import AppConfig
from shenlun_harness.store import MemoryStore


class MarkdownConvertAdapterSkill:
    def __init__(self, store: MemoryStore, config: AppConfig):
        self.store = store
        self.config = config

    def run(self, article_id: str, html_path: Path | None = None, output_root: Path | None = None) -> dict:
        if html_path is None:
            article = self.store.get_article(article_id)
            if article.get("markdown"):
                return {"converted": True, "source": "existing_article_markdown"}
            raise ValueError("html_path is required when article markdown is empty.")
        output = output_root or (self.config.processed_dir / "markdown")
        output.mkdir(parents=True, exist_ok=True)
        script = self.config.document_to_markdown_script
        if not script.exists():
            raise FileNotFoundError(f"document-to-markdown script not found: {script}")
        command = [
            sys.executable,
            str(script),
            "--input",
            str(html_path),
            "--output",
            str(output),
            "--profile",
            "general",
            "--pdf-engine",
            "auto",
        ]
        result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
        if result.returncode != 0:
            raise RuntimeError(f"Markdown conversion failed: {result.stderr}")
        return {"converted": True, "stdout": result.stdout}
