"""Export articles and material cards to an Obsidian vault."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from pathlib import Path

from shenlun_harness.store import MemoryStore


MANUAL_HEADING = "## 我的批注"


class ObsidianExportSkill:
    def __init__(self, store: MemoryStore, vault_dir: Path):
        self.store = store
        self.vault_dir = Path(vault_dir)

    def export_all(self) -> dict[str, int]:
        self._ensure_dirs()
        article_count = 0
        material_count = 0
        for article in self.store.list_articles():
            self._write_article(article)
            article_count += 1
        for material in self.store.list_materials():
            self._write_material(material)
            material_count += 1
        self._write_theme_maps()
        self._write_index()
        return {"articles": article_count, "materials": material_count}

    def export_article(self, article_id: str) -> dict[str, bool]:
        self._ensure_dirs()
        self._write_article(self.store.get_article(article_id))
        for material in self.store.list_materials(article_id=article_id):
            self._write_material(material)
        self._write_theme_maps()
        self._write_index()
        return {"exported": True}

    def _ensure_dirs(self) -> None:
        for path in [
            self.vault_dir / "02_原文库",
            self.vault_dir / "03_素材卡" / "观点",
            self.vault_dir / "03_素材卡" / "论据",
            self.vault_dir / "03_素材卡" / "金句",
            self.vault_dir / "03_素材卡" / "案例",
            self.vault_dir / "04_主题地图",
            self.vault_dir / "05_写作框架",
            self.vault_dir / "07_写作工作台",
            self.vault_dir / "_系统元数据",
        ]:
            path.mkdir(parents=True, exist_ok=True)

    def _write_article(self, article: dict) -> None:
        path = self.vault_dir / "02_原文库" / f"{article['published_at'] or 'unknown'}_{self._safe(article['title'])}_{article['id']}.md"
        manual = self._manual_section(path)
        markdown = article["markdown"].rstrip()
        if not markdown.lstrip().startswith("# "):
            markdown = f"# {article['title']}\n\n{markdown}"
        content = (
            "---\n"
            f"id: {article['id']}\n"
            f"source_url: {article['url']}\n"
            f"title: {article['title']}\n"
            f"channel: {article['channel']}\n"
            f"published_at: {article['published_at'] or ''}\n"
            f"content_hash: {article['content_hash']}\n"
            f"stage: {article['stage']}\n"
            "---\n\n"
            f"{markdown}\n\n"
            f"{MANUAL_HEADING}\n"
            f"{manual}"
        )
        path.write_text(content, encoding="utf-8")

    def _write_material(self, material: dict) -> None:
        article = self.store.get_article(material["article_id"])
        folder = self.vault_dir / "03_素材卡" / material["kind"]
        path = folder / f"{self._safe(material['content'][:24])}_{material['id']}.md"
        manual = self._manual_section(path)
        themes = ", ".join(material["themes"])
        content = (
            "---\n"
            f"id: {material['id']}\n"
            f"article_id: {material['article_id']}\n"
            f"source_url: {article['url']}\n"
            f"kind: {material['kind']}\n"
            f"themes: [{themes}]\n"
            f"generated_model: {material['model']}\n"
            f"review_status: {material['status']}\n"
            f"evidence: {material['evidence']}\n"
            "---\n\n"
            f"# {material['kind']}：{material['content']}\n\n"
            f"**素材内容：** {material['content']}\n\n"
            f"**证据段落：** {material['evidence']}\n\n"
            f"**来源文章：** [[{article['published_at'] or 'unknown'}_{self._safe(article['title'])}_{article['id']}]]\n\n"
            f"{MANUAL_HEADING}\n"
            f"{manual}"
        )
        path.write_text(content, encoding="utf-8")

    def _write_theme_maps(self) -> None:
        articles = {article["id"]: article for article in self.store.list_articles()}
        materials = self.store.list_materials()
        theme_dir = self.vault_dir / "04_主题地图"
        theme_dir.mkdir(parents=True, exist_ok=True)

        grouped: dict[str, list[dict]] = defaultdict(list)
        for material in materials:
            for theme in material.get("themes", []):
                normalized = str(theme).strip()
                if normalized:
                    grouped[normalized].append(material)

        self._write_theme_overview(theme_dir, articles, materials, grouped)
        for theme, theme_materials in grouped.items():
            self._write_theme_page(theme_dir, theme, theme_materials, articles)

    def _write_theme_overview(
        self,
        theme_dir: Path,
        articles: dict[str, dict],
        materials: list[dict],
        grouped: dict[str, list[dict]],
    ) -> None:
        path = theme_dir / "主题总览.md"
        manual = self._manual_section(path)
        latest_candidates = [
            *(article.get("updated_at", "") for article in articles.values()),
            *(material.get("created_at", "") for material in materials),
        ]
        latest = max((item for item in latest_candidates if item), default="")
        lines = [
            "# 主题总览",
            "",
            f"- 文章总数：{len(articles)}",
            f"- 素材总数：{len(materials)}",
            f"- 主题数量：{len(grouped)}",
            f"- 最近更新时间：{latest}",
            "",
            "## 主题统计",
            "",
        ]
        if not grouped:
            lines.extend(["暂无主题素材。", ""])
        else:
            lines.extend(
                [
                    "| 主题 | 素材总数 | 观点数 | 论据数 | 金句数 | 案例数 |",
                    "|---|---:|---:|---:|---:|---:|",
                ]
            )
            for theme, theme_materials in self._sorted_themes(grouped):
                counts = Counter(material["kind"] for material in theme_materials)
                lines.append(
                    "| "
                    f"{self._theme_link(theme)} | "
                    f"{len(theme_materials)} | "
                    f"{counts.get('观点', 0)} | "
                    f"{counts.get('论据', 0)} | "
                    f"{counts.get('金句', 0)} | "
                    f"{counts.get('案例', 0)} |"
                )
            lines.append("")
        lines.extend([MANUAL_HEADING, manual])
        path.write_text("\n".join(lines), encoding="utf-8")

    def _write_theme_page(self, theme_dir: Path, theme: str, materials: list[dict], articles: dict[str, dict]) -> None:
        path = theme_dir / f"{self._safe(theme)}.md"
        manual = self._manual_section(path)
        kind_counts = Counter(material["kind"] for material in materials)
        related_article_ids = sorted({material["article_id"] for material in materials})
        lines = [
            f"# {theme}",
            "",
            "## 主题概览",
            "",
            f"- 素材总数：{len(materials)}",
            f"- 观点数：{kind_counts.get('观点', 0)}",
            f"- 论据数：{kind_counts.get('论据', 0)}",
            f"- 金句数：{kind_counts.get('金句', 0)}",
            f"- 案例数：{kind_counts.get('案例', 0)}",
            f"- 关联原文数：{len(related_article_ids)}",
            "",
            "## 素材卡",
            "",
        ]
        for kind in ["观点", "论据", "金句", "案例"]:
            kind_materials = [material for material in materials if material["kind"] == kind]
            if not kind_materials:
                continue
            lines.extend([f"### {kind}", ""])
            for material in kind_materials:
                article = articles.get(material["article_id"])
                source = self._article_link(article) if article else material["article_id"]
                lines.append(
                    f"- {self._material_link(material)}：{material['content']}  "
                    f"来源：{source}"
                )
            lines.append("")

        lines.extend(["## 关联原文", ""])
        for article_id in related_article_ids:
            article = articles.get(article_id)
            if article:
                lines.append(f"- {self._article_link(article)}")
        lines.extend(["", MANUAL_HEADING, manual])
        path.write_text("\n".join(lines), encoding="utf-8")

    def _write_index(self) -> None:
        index = self.vault_dir / "_系统元数据" / "README.md"
        index.write_text("# 系统元数据\n\n由 Harness 自动生成。请勿手工修改受管理区块。\n", encoding="utf-8")

    def _article_stem(self, article: dict) -> str:
        return f"{article['published_at'] or 'unknown'}_{self._safe(article['title'])}_{article['id']}"

    def _material_stem(self, material: dict) -> str:
        return f"{self._safe(material['content'][:24])}_{material['id']}"

    def _article_link(self, article: dict) -> str:
        return f"[[{self._article_stem(article)}]]"

    def _material_link(self, material: dict) -> str:
        return f"[[{self._material_stem(material)}]]"

    def _theme_link(self, theme: str) -> str:
        safe = self._safe(theme)
        return f"[[{theme}]]" if safe == theme else f"[[{safe}|{theme}]]"

    @staticmethod
    def _sorted_themes(grouped: dict[str, list[dict]]) -> list[tuple[str, list[dict]]]:
        return sorted(grouped.items(), key=lambda item: (-len(item[1]), item[0]))

    @staticmethod
    def _safe(text: str) -> str:
        cleaned = re.sub(r'[\\/:*?"<>|\s]+', "_", text).strip("_")
        return cleaned[:80] or "untitled"

    @staticmethod
    def _manual_section(path: Path) -> str:
        if not path.exists():
            return "\n"
        text = path.read_text(encoding="utf-8")
        if MANUAL_HEADING not in text:
            return "\n"
        return text.split(MANUAL_HEADING, 1)[1].lstrip("\n")
