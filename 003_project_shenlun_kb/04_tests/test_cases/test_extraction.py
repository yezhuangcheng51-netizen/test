import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "02_src" / "modules"))


class ExtractionTests(unittest.TestCase):
    def _article(self, store):
        return store.upsert_article(
            url="https://opinion.people.com.cn/n1/2026/0628/c1003-1.html",
            title="基层治理",
            source="people-daily",
            channel="人民时评",
            published_at="2026-06-28",
            content_hash="hash-001",
            markdown="基层治理要提升服务效能。\n为基层减负。",
            paragraphs=["基层治理要提升服务效能。", "为基层减负。"],
            stage="converted",
        )

    def test_deepseek_extract_accepts_only_materials_with_evidence_in_article(self):
        from project_skills.deepseek_extract.skill import DeepSeekExtractSkill
        from shenlun_harness.store import MemoryStore

        class FakeRouter:
            def extract_materials(self, article):
                return {
                    "materials": [
                        {
                            "kind": "观点",
                            "content": "基层治理要提升服务效能。",
                            "evidence": "基层治理要提升服务效能。",
                            "themes": ["基层治理"],
                        },
                        {
                            "kind": "金句",
                            "content": "不存在的金句。",
                            "evidence": "这段证据不在原文中。",
                            "themes": ["作风建设"],
                        },
                    ]
                }

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            article_id = self._article(store)

            skill = DeepSeekExtractSkill(store=store, router=FakeRouter())
            result = skill.run(article_id)

            self.assertEqual(result["accepted"], 1)
            self.assertEqual(result["rejected"], 1)
            materials = store.list_materials(article_id=article_id)
            self.assertEqual(materials[0]["kind"], "观点")
            self.assertEqual(materials[0]["evidence"], "基层治理要提升服务效能。")

    def test_deepseek_extract_accepts_top_level_list_payload(self):
        from project_skills.deepseek_extract.skill import DeepSeekExtractSkill
        from shenlun_harness.store import MemoryStore

        class FakeRouter:
            def extract_materials(self, article):
                return [
                    {
                        "kind": "观点",
                        "content": "基层治理要提升服务效能。",
                        "evidence": "基层治理要提升服务效能。",
                        "themes": ["基层治理"],
                    }
                ]

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            article_id = self._article(store)

            result = DeepSeekExtractSkill(store=store, router=FakeRouter()).run(article_id)

            self.assertEqual(result["accepted"], 1)
            self.assertEqual(result["rejected"], 0)

    def test_deepseek_extract_rejects_invalid_payload_shape_with_clear_error(self):
        from project_skills.deepseek_extract.skill import DeepSeekExtractSkill
        from shenlun_harness.store import MemoryStore

        class FakeRouter:
            def extract_materials(self, article):
                return "not a json object or list"

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            article_id = self._article(store)

            with self.assertRaisesRegex(ValueError, "materials"):
                DeepSeekExtractSkill(store=store, router=FakeRouter()).run(article_id)


if __name__ == "__main__":
    unittest.main()
