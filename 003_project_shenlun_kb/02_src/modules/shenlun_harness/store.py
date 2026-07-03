"""SQLite persistence for articles, materials, embeddings, feedback, and runs."""

from __future__ import annotations

import hashlib
import json
import math
import sqlite3
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterable


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:16]}"


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _loads(value: str | None, default: Any) -> Any:
    if not value:
        return default
    return json.loads(value)


def text_hash(text: str, model: str, dimensions: int) -> str:
    payload = f"{model}|{dimensions}|{text}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


class MemoryStore:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def initialize(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS articles (
                    id TEXT PRIMARY KEY,
                    url TEXT UNIQUE NOT NULL,
                    title TEXT NOT NULL,
                    source TEXT NOT NULL,
                    channel TEXT NOT NULL,
                    published_at TEXT,
                    content_hash TEXT NOT NULL,
                    markdown TEXT NOT NULL,
                    paragraphs_json TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE UNIQUE INDEX IF NOT EXISTS idx_articles_content_hash ON articles(content_hash);

                CREATE TABLE IF NOT EXISTS materials (
                    id TEXT PRIMARY KEY,
                    article_id TEXT NOT NULL REFERENCES articles(id),
                    kind TEXT NOT NULL,
                    content TEXT NOT NULL,
                    evidence TEXT NOT NULL,
                    themes_json TEXT NOT NULL,
                    model TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS material_embeddings (
                    material_id TEXT NOT NULL REFERENCES materials(id),
                    model TEXT NOT NULL,
                    dimensions INTEGER NOT NULL,
                    vector_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY(material_id, model, dimensions)
                );

                CREATE TABLE IF NOT EXISTS embedding_cache (
                    text_hash TEXT PRIMARY KEY,
                    model TEXT NOT NULL,
                    dimensions INTEGER NOT NULL,
                    vector_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS feedback (
                    id TEXT PRIMARY KEY,
                    target_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    reason TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS evolution_proposals (
                    id TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    approved_at TEXT
                );

                CREATE TABLE IF NOT EXISTS discovered_urls (
                    url TEXT PRIMARY KEY,
                    seed_url TEXT NOT NULL,
                    status TEXT NOT NULL,
                    reason TEXT,
                    discovered_at TEXT NOT NULL,
                    last_seen_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS search_events (
                    id TEXT PRIMARY KEY,
                    query TEXT NOT NULL,
                    source TEXT NOT NULL,
                    result_count INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS search_hits (
                    event_id TEXT NOT NULL,
                    material_id TEXT NOT NULL,
                    rank INTEGER NOT NULL,
                    score REAL NOT NULL,
                    PRIMARY KEY(event_id, material_id)
                );
                """
            )
            try:
                conn.execute(
                    "CREATE VIRTUAL TABLE IF NOT EXISTS material_fts USING fts5(id UNINDEXED, kind, content, evidence, themes)"
                )
            except sqlite3.OperationalError:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS material_fts (
                        id TEXT PRIMARY KEY,
                        kind TEXT,
                        content TEXT,
                        evidence TEXT,
                        themes TEXT
                    )
                    """
                )

    def upsert_article(
        self,
        *,
        url: str,
        title: str,
        source: str,
        channel: str,
        published_at: str | None,
        content_hash: str,
        markdown: str,
        paragraphs: list[str],
        stage: str,
    ) -> str:
        now = _now()
        with self.connect() as conn:
            existing = conn.execute("SELECT id FROM articles WHERE url = ? OR content_hash = ?", (url, content_hash)).fetchone()
            if existing:
                article_id = str(existing["id"])
                conn.execute(
                    """
                    UPDATE articles
                    SET title=?, source=?, channel=?, published_at=?, markdown=?, paragraphs_json=?, stage=?, updated_at=?
                    WHERE id=?
                    """,
                    (title, source, channel, published_at, markdown, _json(paragraphs), stage, now, article_id),
                )
                return article_id
            article_id = _new_id("art")
            conn.execute(
                """
                INSERT INTO articles
                (id, url, title, source, channel, published_at, content_hash, markdown, paragraphs_json, stage, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (article_id, url, title, source, channel, published_at, content_hash, markdown, _json(paragraphs), stage, now, now),
            )
            return article_id

    def get_article(self, article_id: str) -> dict[str, Any]:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM articles WHERE id=?", (article_id,)).fetchone()
        if not row:
            raise KeyError(f"Article not found: {article_id}")
        article = dict(row)
        article["paragraphs"] = _loads(article.pop("paragraphs_json"), [])
        return article

    def update_article_stage(self, article_id: str, stage: str) -> None:
        with self.connect() as conn:
            conn.execute("UPDATE articles SET stage=?, updated_at=? WHERE id=?", (stage, _now(), article_id))

    def article_url_exists(self, url: str) -> bool:
        with self.connect() as conn:
            row = conn.execute("SELECT 1 FROM articles WHERE url=? LIMIT 1", (url,)).fetchone()
        return row is not None

    def list_articles(self, stage: str | None = None) -> list[dict[str, Any]]:
        with self.connect() as conn:
            if stage:
                rows = conn.execute("SELECT * FROM articles WHERE stage=? ORDER BY created_at", (stage,)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM articles ORDER BY created_at").fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["paragraphs"] = _loads(item.pop("paragraphs_json"), [])
            result.append(item)
        return result

    def record_discovered_url(self, url: str, seed_url: str, status: str, reason: str = "") -> None:
        now = _now()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO discovered_urls(url, seed_url, status, reason, discovered_at, last_seen_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(url) DO UPDATE SET
                    seed_url=excluded.seed_url,
                    status=excluded.status,
                    reason=excluded.reason,
                    last_seen_at=excluded.last_seen_at
                """,
                (url, seed_url, status, reason, now, now),
            )

    def list_discovered_urls(self, status: str | None = None) -> list[dict[str, Any]]:
        with self.connect() as conn:
            if status:
                rows = conn.execute("SELECT * FROM discovered_urls WHERE status=? ORDER BY last_seen_at", (status,)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM discovered_urls ORDER BY last_seen_at").fetchall()
        return [dict(row) for row in rows]

    def record_search_event(self, query: str, source: str, hits: list[dict[str, Any]], result_count: int | None = None) -> str:
        event_id = _new_id("search")
        count = len(hits) if result_count is None else result_count
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO search_events(id, query, source, result_count, created_at) VALUES (?, ?, ?, ?, ?)",
                (event_id, query, source, count, _now()),
            )
            for index, hit in enumerate(hits, start=1):
                material_id = str(hit.get("id") or hit.get("material_id") or "")
                if not material_id:
                    continue
                score = float(hit.get("hybrid_score", hit.get("vector_score", hit.get("score", 0.0))) or 0.0)
                conn.execute(
                    "INSERT OR REPLACE INTO search_hits(event_id, material_id, rank, score) VALUES (?, ?, ?, ?)",
                    (event_id, material_id, index, score),
                )
        return event_id

    def list_search_events(self, limit: int | None = None) -> list[dict[str, Any]]:
        sql = "SELECT * FROM search_events ORDER BY created_at DESC"
        params: tuple[Any, ...] = ()
        if limit is not None:
            sql += " LIMIT ?"
            params = (limit,)
        with self.connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]

    def list_search_hits(self, event_id: str | None = None) -> list[dict[str, Any]]:
        with self.connect() as conn:
            if event_id:
                rows = conn.execute("SELECT * FROM search_hits WHERE event_id=? ORDER BY rank", (event_id,)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM search_hits ORDER BY event_id, rank").fetchall()
        return [dict(row) for row in rows]

    def add_material(
        self,
        article_id: str,
        kind: str,
        content: str,
        evidence: str,
        themes: list[str],
        model: str,
        status: str = "pending",
    ) -> str:
        material_id = _new_id("mat")
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO materials
                (id, article_id, kind, content, evidence, themes_json, model, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (material_id, article_id, kind, content, evidence, _json(themes), model, status, _now()),
            )
        return material_id

    def list_materials(self, article_id: str | None = None) -> list[dict[str, Any]]:
        with self.connect() as conn:
            if article_id:
                rows = conn.execute("SELECT * FROM materials WHERE article_id=? ORDER BY created_at", (article_id,)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM materials ORDER BY created_at").fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["themes"] = _loads(item.pop("themes_json"), [])
            result.append(item)
        return result

    def list_materials_missing_embedding(self, model: str, dimensions: int, article_id: str | None = None) -> list[dict[str, Any]]:
        materials = self.list_materials(article_id=article_id)
        with self.connect() as conn:
            existing = {
                str(row["material_id"])
                for row in conn.execute(
                    "SELECT material_id FROM material_embeddings WHERE model=? AND dimensions=?",
                    (model, dimensions),
                ).fetchall()
            }
        return [material for material in materials if material["id"] not in existing]

    def set_material_embedding(self, material_id: str, model: str, dimensions: int, vector: list[float]) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO material_embeddings
                (material_id, model, dimensions, vector_json, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (material_id, model, dimensions, _json(vector), _now()),
            )

    def get_cached_embedding(self, text: str, model: str, dimensions: int) -> list[float] | None:
        key = text_hash(text, model, dimensions)
        with self.connect() as conn:
            row = conn.execute("SELECT vector_json FROM embedding_cache WHERE text_hash=?", (key,)).fetchone()
        return _loads(row["vector_json"], None) if row else None

    def set_cached_embedding(self, text: str, model: str, dimensions: int, vector: list[float]) -> None:
        key = text_hash(text, model, dimensions)
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO embedding_cache
                (text_hash, model, dimensions, vector_json, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (key, model, dimensions, _json(vector), _now()),
            )

    def rebuild_fts(self) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM material_fts")
            for material in self.list_materials():
                conn.execute(
                    "INSERT INTO material_fts(id, kind, content, evidence, themes) VALUES (?, ?, ?, ?, ?)",
                    (
                        material["id"],
                        material["kind"],
                        material["content"],
                        material["evidence"],
                        " ".join(material["themes"]),
                    ),
                )

    def search_fts(self, query: str, limit: int = 10) -> list[dict[str, Any]]:
        with self.connect() as conn:
            try:
                rows = conn.execute(
                    """
                    SELECT m.*, bm25(material_fts) AS score
                    FROM material_fts JOIN materials m ON material_fts.id = m.id
                    WHERE material_fts MATCH ?
                    ORDER BY score
                    LIMIT ?
                    """,
                    (query, limit),
                ).fetchall()
            except sqlite3.OperationalError:
                like = f"%{query}%"
                rows = conn.execute(
                    """
                    SELECT m.*, 0.0 AS score
                    FROM materials m
                    WHERE m.content LIKE ? OR m.evidence LIKE ?
                    LIMIT ?
                    """,
                    (like, like, limit),
                ).fetchall()
        return [self._material_row(row) for row in rows]

    def vector_search(self, query_vector: list[float], model: str, limit: int = 10) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT m.*, e.vector_json
                FROM material_embeddings e JOIN materials m ON e.material_id = m.id
                WHERE e.model=?
                """,
                (model,),
            ).fetchall()
        scored = []
        for row in rows:
            vector = _loads(row["vector_json"], [])
            scored.append((self._cosine(query_vector, vector), self._material_row(row)))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        result = []
        for score, material in scored[:limit]:
            material["vector_score"] = score
            result.append(material)
        return result

    def _material_row(self, row: sqlite3.Row) -> dict[str, Any]:
        item = dict(row)
        item.pop("vector_json", None)
        item["themes"] = _loads(item.pop("themes_json", None), [])
        return item

    @staticmethod
    def _cosine(left: list[float], right: list[float]) -> float:
        if not left or not right or len(left) != len(right):
            return 0.0
        dot = sum(a * b for a, b in zip(left, right))
        left_norm = math.sqrt(sum(a * a for a in left))
        right_norm = math.sqrt(sum(b * b for b in right))
        if not left_norm or not right_norm:
            return 0.0
        return dot / (left_norm * right_norm)

    def add_feedback(self, target_id: str, action: str, reason: str | None = None) -> str:
        feedback_id = _new_id("fb")
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO feedback(id, target_id, action, reason, created_at) VALUES (?, ?, ?, ?, ?)",
                (feedback_id, target_id, action, reason, _now()),
            )
        return feedback_id

    def list_feedback(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute("SELECT * FROM feedback ORDER BY created_at").fetchall()
        return [dict(row) for row in rows]

    def create_proposal(self, payload: dict[str, Any]) -> str:
        proposal_id = _new_id("prop")
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO evolution_proposals(id, payload_json, status, created_at) VALUES (?, ?, ?, ?)",
                (proposal_id, _json(payload), "pending", _now()),
            )
        return proposal_id

    def get_proposal(self, proposal_id: str) -> dict[str, Any]:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM evolution_proposals WHERE id=?", (proposal_id,)).fetchone()
        if not row:
            raise KeyError(f"Proposal not found: {proposal_id}")
        result = dict(row)
        result["payload"] = _loads(result.pop("payload_json"), {})
        return result

    def approve_proposal(self, proposal_id: str) -> dict[str, Any]:
        with self.connect() as conn:
            conn.execute(
                "UPDATE evolution_proposals SET status='approved', approved_at=? WHERE id=?",
                (_now(), proposal_id),
            )
        return self.get_proposal(proposal_id)
