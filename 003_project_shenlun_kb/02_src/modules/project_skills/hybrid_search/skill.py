"""SQLite FTS plus vector reciprocal-rank-fusion search."""

from __future__ import annotations

from shenlun_harness.store import MemoryStore


class HybridSearchSkill:
    def __init__(self, store: MemoryStore, embedder, embedding_model: str = "text-embedding-v4"):
        self.store = store
        self.embedder = embedder
        self.embedding_model = embedding_model

    def index_article(self, article_id: str) -> dict[str, bool]:
        self.store.rebuild_fts()
        return {"indexed": True}

    def search(self, query: str, limit: int = 10) -> list[dict]:
        keyword_rows = self.store.search_fts(query, limit=limit)
        query_vector = self.embedder.embed([query])[0]
        vector_rows = self.store.vector_search(query_vector, self.embedding_model, limit=limit)
        fused = self._rrf(keyword_rows, vector_rows)
        return fused[:limit]

    @staticmethod
    def _rrf(*ranked_lists: list[dict]) -> list[dict]:
        scores: dict[str, float] = {}
        records: dict[str, dict] = {}
        for ranked in ranked_lists:
            for index, item in enumerate(ranked):
                item_id = item["id"]
                scores[item_id] = scores.get(item_id, 0.0) + 1.0 / (60 + index + 1)
                records[item_id] = item
        ordered = sorted(scores.items(), key=lambda pair: pair[1], reverse=True)
        result = []
        for item_id, score in ordered:
            record = dict(records[item_id])
            record["hybrid_score"] = score
            result.append(record)
        return result
