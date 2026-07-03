"""GUI-facing service adapters over the existing Harness runtime."""

from __future__ import annotations

from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Callable

from project_skills.dashscope_embedding.skill import DashscopeEmbeddingSkill
from project_skills.hybrid_search.skill import HybridSearchSkill
from shenlun_harness.config import AppConfig
from shenlun_harness.models import ModelRouter
from shenlun_harness.store import MemoryStore


class DashboardService:
    def __init__(self, store: MemoryStore):
        self.store = store

    def summary(self) -> dict:
        articles = self.store.list_articles()
        materials = self.store.list_materials()
        by_kind = Counter(material["kind"] for material in materials)
        stages = Counter(article["stage"] for article in articles)
        themes = Counter(theme for material in materials for theme in material.get("themes", []))
        recent_articles = [
            {
                "id": article["id"],
                "title": article["title"],
                "published_at": article.get("published_at") or "",
                "stage": article["stage"],
            }
            for article in sorted(articles, key=lambda item: item.get("updated_at", ""), reverse=True)[:10]
        ]
        return {
            "article_count": len(articles),
            "material_count": len(materials),
            "materials_by_kind": dict(by_kind),
            "stages": dict(stages),
            "top_themes": themes.most_common(10),
            "recent_articles": recent_articles,
        }


class SearchService:
    def __init__(self, store: MemoryStore, config: AppConfig, search_skill=None):
        self.store = store
        self.config = config
        self.search_skill = search_skill

    def search(self, query: str, limit: int = 10, source: str = "gui") -> list[dict]:
        skill = self.search_skill
        if skill is None:
            router = ModelRouter(self.config)
            embedder = DashscopeEmbeddingSkill(self.store, router, self.config.embedding.model, self.config.embedding.dimensions)
            skill = HybridSearchSkill(self.store, embedder, self.config.embedding.model)
        rows = skill.search(query, limit=limit)
        self.store.record_search_event(query, source, rows, result_count=len(rows))
        return rows


class VisualizationService:
    MATERIAL_KINDS = ("观点", "论据", "金句", "案例")

    def __init__(self, store: MemoryStore):
        self.store = store

    def overview(self) -> dict:
        articles = self.store.list_articles()
        materials = self.store.list_materials()
        themes = {theme for material in materials for theme in material.get("themes", []) if str(theme).strip()}
        pending = sum(1 for material in materials if material.get("status") == "pending")
        reviewed = len(materials) - pending
        timestamps = [
            *(article.get("updated_at", "") for article in articles),
            *(material.get("created_at", "") for material in materials),
        ]
        return {
            "article_count": len(articles),
            "material_count": len(materials),
            "theme_count": len(themes),
            "reviewed_count": reviewed,
            "pending_count": pending,
            "latest_updated_at": max((item for item in timestamps if item), default=""),
        }

    def theme_distribution(self, limit: int = 20) -> list[dict]:
        materials = self.store.list_materials()
        counter = Counter(theme for material in materials for theme in material.get("themes", []) if str(theme).strip())
        total = sum(counter.values())
        rows = []
        for theme, count in counter.most_common(limit):
            rows.append({"theme": theme, "count": count, "ratio": (count / total if total else 0.0)})
        return rows

    def time_trends(self, days: int = 30) -> dict:
        end = date.today()
        start = end - timedelta(days=max(days - 1, 0))
        buckets = {start + timedelta(days=index): {"date": (start + timedelta(days=index)).isoformat(), "articles": 0, "materials": 0} for index in range(days)}
        theme_counter: Counter[str] = Counter()

        for article in self.store.list_articles():
            item_date = self._date_from_text(article.get("published_at")) or self._date_from_text(article.get("created_at"))
            if item_date and start <= item_date <= end:
                buckets[item_date]["articles"] += 1

        for material in self.store.list_materials():
            item_date = self._date_from_text(material.get("created_at"))
            if item_date and start <= item_date <= end:
                buckets[item_date]["materials"] += 1
                for theme in material.get("themes", []):
                    if str(theme).strip():
                        theme_counter[str(theme).strip()] += 1

        return {
            "days": days,
            "daily": [buckets[key] for key in sorted(buckets)],
            "hot_themes": [{"theme": theme, "count": count} for theme, count in theme_counter.most_common(10)],
        }

    def material_kind_distribution(self) -> dict:
        materials = self.store.list_materials()
        counter = Counter(material["kind"] for material in materials)
        total = sum(counter.values())
        counts = {kind: counter.get(kind, 0) for kind in self.MATERIAL_KINDS}
        ratios = {kind: (counts[kind] / total if total else 0.0) for kind in self.MATERIAL_KINDS}
        return {"counts": counts, "ratios": ratios, "total": total}

    def network_graph(
        self,
        limit: int = 60,
        theme_limit: int = 12,
        material_limit: int = 24,
        article_limit: int = 12,
    ) -> dict:
        articles = {article["id"]: article for article in self.store.list_articles()}
        all_materials = self.store.list_materials()
        theme_counter = Counter(
            str(theme).strip()
            for material in all_materials
            for theme in material.get("themes", [])
            if str(theme).strip()
        )
        selected_themes = {theme for theme, _ in theme_counter.most_common(max(theme_limit, 0))}

        def material_score(material: dict) -> tuple[int, str]:
            matched = sum(1 for theme in material.get("themes", []) if str(theme).strip() in selected_themes)
            return (matched, str(material.get("created_at", "")))

        if selected_themes:
            candidates = [
                material
                for material in all_materials
                if any(str(theme).strip() in selected_themes for theme in material.get("themes", []))
            ]
        else:
            candidates = list(all_materials)
        max_materials = max(0, min(material_limit, limit))
        materials = sorted(candidates, key=material_score, reverse=True)[:max_materials]

        selected_article_ids: list[str] = []
        for material in materials:
            article_id = material.get("article_id")
            if article_id in articles and article_id not in selected_article_ids:
                selected_article_ids.append(article_id)
            if len(selected_article_ids) >= max(article_limit, 0):
                break
        selected_article_set = set(selected_article_ids)

        nodes: dict[str, dict] = {}
        edges: list[dict] = []

        for material in materials:
            material_node = f"material:{material['id']}"
            nodes[material_node] = {
                "id": material_node,
                "type": "material",
                "label": material["content"][:36],
                "ref": material["id"],
                "kind": material["kind"],
            }
            article = articles.get(material["article_id"])
            if article and article["id"] in selected_article_set:
                article_node = f"article:{article['id']}"
                nodes[article_node] = {"id": article_node, "type": "article", "label": article["title"][:36], "ref": article["id"]}
                edges.append({"source": material_node, "target": article_node, "type": "引用"})
            for theme in material.get("themes", []):
                theme = str(theme).strip()
                if not theme or theme not in selected_themes:
                    continue
                theme_node = f"theme:{theme}"
                nodes[theme_node] = {"id": theme_node, "type": "theme", "label": theme, "ref": theme}
                edges.append({"source": theme_node, "target": material_node, "type": "归属"})
        total_article_ids = {material.get("article_id") for material in all_materials if material.get("article_id")}
        theme_displayed = sum(1 for node in nodes.values() if node.get("type") == "theme")
        material_displayed = sum(1 for node in nodes.values() if node.get("type") == "material")
        article_displayed = sum(1 for node in nodes.values() if node.get("type") == "article")
        return {
            "nodes": list(nodes.values()),
            "edges": edges,
            "meta": {
                "theme_total": len(theme_counter),
                "material_total": len(all_materials),
                "article_total": len(total_article_ids),
                "theme_displayed": theme_displayed,
                "material_displayed": material_displayed,
                "article_displayed": article_displayed,
                "omitted_themes": max(0, len(theme_counter) - theme_displayed),
                "omitted_materials": max(0, len(all_materials) - material_displayed),
                "omitted_articles": max(0, len(total_article_ids) - article_displayed),
            },
        }

    def search_quality(self, limit: int = 20) -> dict:
        events = self.store.list_search_events()
        hits = self.store.list_search_hits()
        feedback = self.store.list_feedback()
        actions = Counter(item["action"] for item in feedback)
        accepted = actions.get("accept", 0)
        feedback_total = len(feedback)
        query_counter = Counter(event["query"] for event in events)
        hit_counter = Counter(hit["material_id"] for hit in hits)
        return {
            "total_searches": len(events),
            "top_queries": [{"query": query, "count": count} for query, count in query_counter.most_common(limit)],
            "recent_queries": events[:limit],
            "top_hit_materials": [{"material_id": material_id, "count": count} for material_id, count in hit_counter.most_common(limit)],
            "average_result_count": (sum(event["result_count"] for event in events) / len(events) if events else 0.0),
            "feedback_count": feedback_total,
            "accepted_feedback_count": accepted,
            "feedback_acceptance_rate": (accepted / feedback_total if feedback_total else 0.0),
        }

    @staticmethod
    def _date_from_text(value: str | None) -> date | None:
        if not value:
            return None
        text = str(value).strip()
        for candidate in (text[:10], text):
            try:
                return datetime.fromisoformat(candidate.replace("Z", "+00:00")).date()
            except ValueError:
                continue
        return None


class DoctorService:
    def __init__(self, config: AppConfig, secret_store):
        self.config = config
        self.secret_store = secret_store

    def diagnose(self) -> dict[str, bool]:
        return {
            "deepseek_api_key": bool(self.secret_store.get_secret("DEEPSEEK_API_KEY")),
            "dashscope_api_key": bool(self.secret_store.get_secret("DASHSCOPE_API_KEY")),
            "document_to_markdown": self.config.document_to_markdown_script.exists(),
            "sqlite_directory": self.config.database_path.parent.exists(),
            "obsidian_vault": self.config.obsidian_vault_dir.exists(),
            "local_model_stack": False,
        }


class SyncService:
    def __init__(self, sync_func: Callable):
        self.sync_func = sync_func

    def run(self, *, store: MemoryStore, config: AppConfig, limit: int | None, dry_run: bool, no_run: bool) -> dict:
        return self.sync_func(store=store, config=config, limit=limit, dry_run=dry_run, no_run=no_run)
