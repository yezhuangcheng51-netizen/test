import os
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "02_src" / "modules"))


class PolicyAndStoreTests(unittest.TestCase):
    def test_policy_blocks_unapproved_domains_and_risk_pages(self):
        from shenlun_harness.config import AppConfig
        from shenlun_harness.policy import PolicyGuard, PolicyViolation

        config = AppConfig.default(project_root=ROOT)
        guard = PolicyGuard(config)

        with self.assertRaises(PolicyViolation):
            guard.validate_url("https://example.com/not-allowed.html")

        with self.assertRaises(PolicyViolation):
            guard.validate_html("<html>请登录后继续，验证码</html>")

        self.assertTrue(guard.validate_html("<html><script>window.verifyToken='static-asset'</script></html>"))
        self.assertTrue(guard.validate_url("https://opinion.people.com.cn/n1/2026/0628/c1003-1.html"))

    def test_memory_store_persists_articles_materials_feedback_and_fts(self):
        from shenlun_harness.store import MemoryStore

        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "kb.sqlite3"
            store = MemoryStore(db_path)
            store.initialize()

            article_id = store.upsert_article(
                url="https://opinion.people.com.cn/n1/2026/0628/c1003-1.html",
                title="基层治理要提升服务效能",
                source="people-daily",
                channel="人民时评",
                published_at="2026-06-28",
                content_hash="hash-001",
                markdown="第一段：基层治理要提升服务效能。\n第二段：为基层减负。",
                paragraphs=["基层治理要提升服务效能。", "为基层减负。"],
                stage="converted",
            )
            material_id = store.add_material(
                article_id=article_id,
                kind="观点",
                content="基层治理要提升服务效能。",
                evidence="基层治理要提升服务效能。",
                themes=["基层治理", "服务效能"],
                model="deepseek-v4-flash",
                status="reviewed",
            )
            store.rebuild_fts()

            rows = store.search_fts("基层治理", limit=5)
            self.assertEqual(rows[0]["id"], material_id)
            self.assertEqual(rows[0]["kind"], "观点")

            store.add_feedback(target_id=material_id, action="accept", reason="可用于治理主题")
            feedback = store.list_feedback()
            self.assertEqual(feedback[0]["action"], "accept")

    def test_config_without_project_root_resolves_relative_to_config_file_project(self):
        from shenlun_harness.config import AppConfig

        with tempfile.TemporaryDirectory() as tmp:
            project_root = Path(tmp) / "003_project_shenlun_kb"
            config_path = project_root / "02_src" / "configs" / "default_config.json"
            config_path.parent.mkdir(parents=True)
            config_path.write_text(
                json.dumps(
                    {
                        "database_path": "03_data/processed/shenlun_kb.sqlite3",
                        "raw_snapshot_dir": "03_data/raw/web_snapshots",
                        "processed_dir": "03_data/processed",
                        "obsidian_vault_dir": "05_outputs/deliverables/人民日报申论知识库",
                        "document_to_markdown_script": "../001_project_markdown/02_src/modules/document-to-markdown/scripts/convert_documents.py",
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            config = AppConfig.from_json(config_path)

            self.assertEqual(config.project_root, project_root.resolve())
            self.assertEqual(config.database_path, project_root / "03_data" / "processed" / "shenlun_kb.sqlite3")
            self.assertEqual(
                config.document_to_markdown_script,
                (project_root / "../001_project_markdown/02_src/modules/document-to-markdown/scripts/convert_documents.py").resolve(),
            )


if __name__ == "__main__":
    unittest.main()
