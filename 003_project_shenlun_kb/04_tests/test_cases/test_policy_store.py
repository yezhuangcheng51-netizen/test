import os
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


if __name__ == "__main__":
    unittest.main()
