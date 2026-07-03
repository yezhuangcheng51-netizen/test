import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "02_src" / "modules"))


class IngestNormalizationTests(unittest.TestCase):
    def test_normalize_ignores_script_style_and_object_content(self):
        from project_skills.people_daily_ingest.skill import PeopleDailyIngestSkill

        html = """
        <html>
          <head>
            <title>测试标题--人民网</title>
            <style>.article { font-family: SimSun; }</style>
            <script>function nTabs(){ return "noise"; }</script>
          </head>
          <body>
            <object>pluginsPage="http://www.macromedia.com/go/getflashplayer"</object>
            <div class="article">
              <h1>测试标题</h1>
              <p>基层治理要提升服务效能，推动资源下沉。</p>
              <p>党员干部下沉一线，解决群众急难愁盼问题。</p>
            </div>
          </body>
        </html>
        """

        normalized = PeopleDailyIngestSkill._normalize(html)

        self.assertIn("基层治理要提升服务效能", normalized["markdown"])
        self.assertIn("党员干部下沉一线", normalized["markdown"])
        self.assertNotIn("font-family", normalized["markdown"])
        self.assertNotIn("function nTabs", normalized["markdown"])
        self.assertNotIn("macromedia", normalized["markdown"])

    def test_obsidian_export_does_not_duplicate_article_heading(self):
        from project_skills.obsidian_export.skill import ObsidianExportSkill
        from shenlun_harness.store import MemoryStore

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            article_id = store.upsert_article(
                url="https://people.com.cn/n1/2026/0628/c1-1.html",
                title="测试标题",
                source="people-daily",
                channel="人民日报",
                published_at="2026-06-28",
                content_hash="hash-heading",
                markdown="# 测试标题\n\n基层治理要提升服务效能。",
                paragraphs=["基层治理要提升服务效能。"],
                stage="indexed",
            )
            vault = Path(tmp) / "vault"
            ObsidianExportSkill(store, vault).export_article(article_id)

            article = next((vault / "02_原文库").glob("*.md"))
            text = article.read_text(encoding="utf-8")
            self.assertEqual(text.count("# 测试标题"), 1)


if __name__ == "__main__":
    unittest.main()
