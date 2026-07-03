"""Cloud-only embedding with local SQLite cache."""

from __future__ import annotations

from shenlun_harness.store import MemoryStore


class DashscopeEmbeddingSkill:
    def __init__(self, store: MemoryStore, router, model: str = "text-embedding-v4", dimensions: int = 1024):
        self.store = store
        self.router = router
        self.model = model
        self.dimensions = dimensions

    def embed(self, texts: list[str]) -> list[list[float]]:
        results: list[list[float] | None] = []
        missing_texts: list[str] = []
        missing_positions: list[int] = []
        for text in texts:
            cached = self.store.get_cached_embedding(text, self.model, self.dimensions)
            if cached is None:
                missing_positions.append(len(results))
                missing_texts.append(text)
                results.append(None)
            else:
                results.append(cached)
        if missing_texts:
            fresh = self.router.embed_texts(missing_texts)
            for position, text, vector in zip(missing_positions, missing_texts, fresh):
                self.store.set_cached_embedding(text, self.model, self.dimensions, vector)
                results[position] = vector
        return [vector for vector in results if vector is not None]

    def run(self, article_id: str) -> dict[str, int]:
        missing = self.store.list_materials_missing_embedding(self.model, self.dimensions, article_id=article_id)
        vectors = self.embed([material["content"] for material in missing])
        for material, vector in zip(missing, vectors):
            self.store.set_material_embedding(material["id"], self.model, self.dimensions, vector)
        return {"embedded": len(vectors)}
