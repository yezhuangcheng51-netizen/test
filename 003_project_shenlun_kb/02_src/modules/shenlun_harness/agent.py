"""Harness agent state machine and workflow orchestration."""

from __future__ import annotations

from dataclasses import dataclass

from .registry import ToolRegistry
from .store import MemoryStore


@dataclass
class AgentState:
    article_id: str
    stage: str
    failure_reason: str | None = None
    retries: int = 0


class WorkflowEngine:
    def __init__(self, store: MemoryStore, registry: ToolRegistry):
        self.store = store
        self.registry = registry

    def run_article(self, article_id: str) -> AgentState:
        article = self.store.get_article(article_id)
        stage = article["stage"]

        if stage in {"discovered", "fetched", "normalized"}:
            self.registry.call("markdown-convert-adapter", article_id)
            self.store.update_article_stage(article_id, "converted")
            stage = "converted"

        if stage == "converted":
            self.registry.call("deepseek-extract", article_id)
            self.store.update_article_stage(article_id, "extracted")
            stage = "extracted"

        if stage == "extracted":
            self.registry.call("dashscope-embedding", article_id)
            self.store.update_article_stage(article_id, "embedded")
            stage = "embedded"

        if stage == "embedded":
            self.registry.call("hybrid-search-index", article_id)
            self.store.update_article_stage(article_id, "indexed")
            stage = "indexed"

        if stage == "indexed":
            self.registry.call("obsidian-export", article_id)
            self.store.update_article_stage(article_id, "exported")
            stage = "exported"

        if stage == "exported":
            self.store.update_article_stage(article_id, "reviewed")
            stage = "reviewed"

        return AgentState(article_id=article_id, stage=stage)

    def run_all_ready(self) -> list[AgentState]:
        states = []
        for article in self.store.list_articles():
            if article["stage"] != "reviewed":
                states.append(self.run_article(article["id"]))
        return states
