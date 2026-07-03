"""Evidence-bound material extraction through DeepSeek API."""

from __future__ import annotations

from shenlun_harness.store import MemoryStore


VALID_KINDS = {"观点", "论据", "金句", "案例"}


class DeepSeekExtractSkill:
    def __init__(self, store: MemoryStore, router):
        self.store = store
        self.router = router

    def run(self, article_id: str) -> dict[str, int]:
        article = self.store.get_article(article_id)
        payload = self.router.extract_materials(article)
        accepted = 0
        rejected = 0
        for item in self._materials_from_payload(payload):
            if not isinstance(item, dict):
                rejected += 1
                continue
            kind = str(item.get("kind", "")).strip()
            content = str(item.get("content", "")).strip()
            evidence = str(item.get("evidence", "")).strip()
            themes = [str(theme).strip() for theme in item.get("themes", []) if str(theme).strip()]
            if self._valid(article, kind, content, evidence, themes):
                self.store.add_material(
                    article_id=article_id,
                    kind=kind,
                    content=content,
                    evidence=evidence,
                    themes=themes,
                    model="deepseek-v4-flash",
                    status="reviewed",
                )
                accepted += 1
            else:
                rejected += 1
        self.store.update_article_stage(article_id, "extracted")
        return {"accepted": accepted, "rejected": rejected}

    @staticmethod
    def _materials_from_payload(payload) -> list[dict]:
        if isinstance(payload, dict):
            materials = payload.get("materials", [])
        elif isinstance(payload, list):
            materials = payload
        else:
            raise ValueError(
                "DeepSeek extraction payload must be a JSON object with materials or a materials list."
            )
        if not isinstance(materials, list):
            raise ValueError("DeepSeek extraction payload field materials must be a list.")
        return materials

    @staticmethod
    def _valid(article: dict, kind: str, content: str, evidence: str, themes: list[str]) -> bool:
        if kind not in VALID_KINDS or not content or not evidence or not themes:
            return False
        markdown = article.get("markdown", "")
        paragraphs = article.get("paragraphs", [])
        return evidence in markdown or any(evidence in paragraph for paragraph in paragraphs)
