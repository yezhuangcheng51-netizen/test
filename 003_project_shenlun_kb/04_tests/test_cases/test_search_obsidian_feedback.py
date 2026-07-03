import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "02_src" / "modules"))


class SearchObsidianFeedbackTests(unittest.TestCase):
    def test_hybrid_search_combines_keyword_and_vector_scores(self):
        from project_skills.hybrid_search.skill import HybridSearchSkill
        from shenlun_harness.store import MemoryStore

        class FakeEmbedder:
            def embed(self, texts):
                return [[1.0, 0.0] for _ in texts]

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            article_id = store.upsert_article(
                url="https://opinion.people.com.cn/a.html",
                title="基层治理",
                source="people-daily",
                channel="人民时评",
                published_at="2026-06-28",
                content_hash="hash-001",
                markdown="基层治理要提升服务效能。",
                paragraphs=["基层治理要提升服务效能。"],
                stage="indexed",
            )
            good = store.add_material(article_id, "观点", "基层治理要提升服务效能。", "基层治理要提升服务效能。", ["基层治理"], "deepseek-v4-flash")
            other = store.add_material(article_id, "案例", "文化建设案例。", "基层治理要提升服务效能。", ["文化"], "deepseek-v4-flash")
            store.set_material_embedding(good, "text-embedding-v4", 2, [1.0, 0.0])
            store.set_material_embedding(other, "text-embedding-v4", 2, [0.0, 1.0])
            store.rebuild_fts()

            search = HybridSearchSkill(store=store, embedder=FakeEmbedder(), embedding_model="text-embedding-v4")
            results = search.search("基层治理", limit=2)

            self.assertEqual(results[0]["id"], good)

    def test_obsidian_export_writes_required_metadata_and_preserves_manual_notes(self):
        from project_skills.obsidian_export.skill import ObsidianExportSkill
        from shenlun_harness.store import MemoryStore

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            article_id = store.upsert_article(
                url="https://opinion.people.com.cn/a.html",
                title="基层治理",
                source="people-daily",
                channel="人民时评",
                published_at="2026-06-28",
                content_hash="hash-001",
                markdown="基层治理要提升服务效能。",
                paragraphs=["基层治理要提升服务效能。"],
                stage="indexed",
            )
            material_id = store.add_material(article_id, "观点", "基层治理要提升服务效能。", "基层治理要提升服务效能。", ["基层治理"], "deepseek-v4-flash")
            vault = Path(tmp) / "vault"
            exporter = ObsidianExportSkill(store=store, vault_dir=vault)
            exporter.export_all()

            card = next((vault / "03_素材卡" / "观点").glob("*.md"))
            text = card.read_text(encoding="utf-8")
            self.assertIn("source_url:", text)
            self.assertIn("article_id:", text)
            self.assertIn("evidence:", text)
            self.assertIn("generated_model: deepseek-v4-flash", text)
            self.assertIn("## 我的批注", text)

            card.write_text(text + "\n人工补充内容\n", encoding="utf-8")
            exporter.export_all()
            self.assertIn("人工补充内容", card.read_text(encoding="utf-8"))

    def test_obsidian_export_writes_theme_map_and_preserves_theme_notes(self):
        from project_skills.obsidian_export.skill import ObsidianExportSkill
        from shenlun_harness.store import MemoryStore

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            article_id = store.upsert_article(
                url="https://opinion.people.com.cn/a.html",
                title="基层治理",
                source="people-daily",
                channel="人民时评",
                published_at="2026-06-28",
                content_hash="hash-theme-map-001",
                markdown="基层治理要提升服务效能。",
                paragraphs=["基层治理要提升服务效能。"],
                stage="indexed",
            )
            store.add_material(
                article_id,
                "观点",
                "基层治理要提升服务效能。",
                "基层治理要提升服务效能。",
                ["基层治理", "民生保障"],
                "deepseek-v4-flash",
            )
            store.add_material(
                article_id,
                "案例",
                "党员干部下沉一线。",
                "基层治理要提升服务效能。",
                ["基层治理"],
                "deepseek-v4-flash",
            )
            vault = Path(tmp) / "vault"
            exporter = ObsidianExportSkill(store=store, vault_dir=vault)
            exporter.export_all()

            overview = vault / "04_主题地图" / "主题总览.md"
            theme_page = vault / "04_主题地图" / "基层治理.md"
            self.assertTrue(overview.exists())
            self.assertTrue(theme_page.exists())

            overview_text = overview.read_text(encoding="utf-8")
            self.assertIn("文章总数：1", overview_text)
            self.assertIn("素材总数：2", overview_text)
            self.assertIn("主题数量：2", overview_text)
            self.assertIn("[[基层治理]]", overview_text)
            self.assertIn("| [[基层治理]] | 2 | 1 | 0 | 0 | 1 |", overview_text)

            theme_text = theme_page.read_text(encoding="utf-8")
            self.assertIn("# 基层治理", theme_text)
            self.assertIn("[[基层治理要提升服务效能。_", theme_text)
            self.assertIn("[[2026-06-28_基层治理_", theme_text)
            self.assertIn("## 我的批注", theme_text)

            theme_page.write_text(theme_text + "\n人工主题批注\n", encoding="utf-8")
            exporter.export_article(article_id)
            self.assertIn("人工主题批注", theme_page.read_text(encoding="utf-8"))

    def test_obsidian_export_writes_empty_theme_overview(self):
        from project_skills.obsidian_export.skill import ObsidianExportSkill
        from shenlun_harness.store import MemoryStore

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            vault = Path(tmp) / "vault"

            ObsidianExportSkill(store=store, vault_dir=vault).export_all()

            overview = vault / "04_主题地图" / "主题总览.md"
            self.assertTrue(overview.exists())
            self.assertIn("暂无主题素材。", overview.read_text(encoding="utf-8"))

    def test_feedback_evolve_requires_dry_run_and_approval(self):
        from project_skills.feedback_evolve.skill import FeedbackEvolveSkill
        from shenlun_harness.store import MemoryStore

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            store.add_feedback(target_id="mat-1", action="reject", reason="主题标签过泛")

            skill = FeedbackEvolveSkill(store=store)
            proposal = skill.dry_run()
            self.assertEqual(proposal["status"], "pending")

            approved = skill.approve(proposal["id"])
            self.assertEqual(approved["status"], "approved")


if __name__ == "__main__":
    unittest.main()
