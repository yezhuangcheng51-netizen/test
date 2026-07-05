import subprocess
import ssl
import sys
import tempfile
import urllib.error
import unittest
from dataclasses import replace
from datetime import date
import importlib.util
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "02_src" / "modules"))


SEED_HTML = """
<html><body>
  <a href="/n1/2026/0628/c1003-1.html">valid relative article</a>
  <a href="https://opinion.people.com.cn/n1/2026/0628/c1003-2.html#comment">valid absolute article</a>
  <a href="https://opinion.people.com.cn/video/2026/0628/c1003-3.html">video page</a>
  <a href="https://opinion.people.com.cn/index.html">index page</a>
  <a href="https://example.com/n1/2026/0628/c1003-4.html">outside domain</a>
  <a href="http://bbs1.people.com.cn/board/1.html">forum board</a>
</body></html>
"""

ARTICLE_HTML = """
<html><head><title>基层治理测试文章</title></head>
<body><p>基层治理要提升服务效能，推动资源下沉。</p></body></html>
"""


class FakeHttpResponse:
    def __init__(self, html: str):
        self.html = html

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def read(self):
        return self.html.encode("utf-8")


class DiscoverSyncTests(unittest.TestCase):
    def _config(self, tmp: str):
        from shenlun_harness.config import AppConfig

        return replace(
            AppConfig.default(project_root=Path(tmp)),
            crawl_seed_urls=("https://opinion.people.com.cn/",),
            crawl_default_limit=10,
            crawl_max_seed_pages=1,
            request_min_interval_seconds=0,
        )

    def test_discover_extracts_article_urls_and_filters_noise(self):
        from project_skills.people_daily_discover.skill import PeopleDailyDiscoverSkill
        from shenlun_harness.store import MemoryStore

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            skill = PeopleDailyDiscoverSkill(store=store, config=self._config(tmp), fetcher=lambda url: SEED_HTML)

            result = skill.discover(limit=10)

            urls = [item["url"] for item in result["candidates"]]
            self.assertEqual(
                urls,
                [
                    "https://opinion.people.com.cn/n1/2026/0628/c1003-1.html",
                    "https://opinion.people.com.cn/n1/2026/0628/c1003-2.html",
                ],
            )
            self.assertEqual(result["discovered"], 2)
            self.assertGreaterEqual(result["skipped"], 2)

    def test_discover_dry_run_does_not_write_sqlite(self):
        from project_skills.people_daily_discover.skill import PeopleDailyDiscoverSkill
        from shenlun_harness.store import MemoryStore

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            skill = PeopleDailyDiscoverSkill(store=store, config=self._config(tmp), fetcher=lambda url: SEED_HTML)

            result = skill.discover(limit=10, dry_run=True)

            self.assertEqual(len(result["candidates"]), 2)
            self.assertEqual(store.list_discovered_urls(), [])

    def test_discover_skips_existing_articles(self):
        from project_skills.people_daily_discover.skill import PeopleDailyDiscoverSkill
        from shenlun_harness.store import MemoryStore

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            store.upsert_article(
                url="https://opinion.people.com.cn/n1/2026/0628/c1003-1.html",
                title="existing",
                source="people-daily",
                channel="opinion",
                published_at="2026-06-28",
                content_hash="existing-hash",
                markdown="existing article",
                paragraphs=["existing article"],
                stage="reviewed",
            )
            skill = PeopleDailyDiscoverSkill(store=store, config=self._config(tmp), fetcher=lambda url: SEED_HTML)

            result = skill.discover(limit=10)

            urls = [item["url"] for item in result["candidates"]]
            self.assertNotIn("https://opinion.people.com.cn/n1/2026/0628/c1003-1.html", urls)
            self.assertIn("https://opinion.people.com.cn/n1/2026/0628/c1003-2.html", urls)

    def test_discover_skips_failed_seed_and_continues_next_seed(self):
        from project_skills.people_daily_discover.skill import PeopleDailyDiscoverSkill
        from shenlun_harness.config import AppConfig
        from shenlun_harness.store import MemoryStore

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            config = replace(
                AppConfig.default(project_root=Path(tmp)),
                crawl_seed_urls=("https://opinion.people.com.cn/", "https://www.people.com.cn/"),
                crawl_default_limit=10,
                crawl_max_seed_pages=2,
                request_min_interval_seconds=0,
            )

            def fetcher(url):
                if url == "https://opinion.people.com.cn/":
                    raise OSError("certificate verify failed")
                return SEED_HTML

            skill = PeopleDailyDiscoverSkill(store=store, config=config, fetcher=fetcher)

            result = skill.discover(limit=10)

            self.assertEqual(result["seed_errors"], 1)
            self.assertEqual(result["seed_error_details"][0]["seed_url"], "https://opinion.people.com.cn/")
            self.assertIn("certificate verify failed", result["seed_error_details"][0]["reason"])
            self.assertEqual(result["discovered"], 2)

    def test_discover_falls_back_to_http_for_people_daily_weak_https_certificate(self):
        from project_skills.people_daily_discover.skill import PeopleDailyDiscoverSkill
        from shenlun_harness.config import AppConfig
        from shenlun_harness.store import MemoryStore

        html = """
        <html><body>
          <a href="http://politics.people.com.cn/n1/2026/0703/c461001-40752884.html">today</a>
        </body></html>
        """

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            config = replace(
                AppConfig.default(project_root=Path(tmp)),
                crawl_seed_urls=("https://www.people.com.cn/",),
                crawl_default_limit=1,
                crawl_max_seed_pages=1,
                request_min_interval_seconds=0,
            )
            calls = []

            def fake_urlopen(request, timeout=30):
                url = request.full_url
                calls.append(url)
                if url == "https://www.people.com.cn/":
                    ssl_error = ssl.SSLCertVerificationError(
                        "[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: EE certificate key too weak"
                    )
                    raise urllib.error.URLError(ssl_error)
                return FakeHttpResponse(html)

            skill = PeopleDailyDiscoverSkill(store=store, config=config, today=date(2026, 7, 3))

            with patch("project_skills.people_daily_http.urllib.request.urlopen", side_effect=fake_urlopen):
                result = skill.discover(limit=1, dry_run=True)

            self.assertEqual(calls, ["https://www.people.com.cn/", "http://www.people.com.cn/"])
            self.assertEqual(result["seed_errors"], 0)
            self.assertEqual(
                [item["url"] for item in result["candidates"]],
                ["http://politics.people.com.cn/n1/2026/0703/c461001-40752884.html"],
            )

    def test_ingest_falls_back_to_http_for_people_daily_weak_https_certificate(self):
        from project_skills.people_daily_ingest.skill import PeopleDailyIngestSkill
        from shenlun_harness.store import MemoryStore

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            config = self._config(tmp)
            calls = []

            def fake_urlopen(request, timeout=30):
                url = request.full_url
                calls.append(url)
                if url == "https://www.people.com.cn/n1/2026/0703/c1-1.html":
                    ssl_error = ssl.SSLCertVerificationError(
                        "[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: EE certificate key too weak"
                    )
                    raise urllib.error.URLError(ssl_error)
                return FakeHttpResponse(ARTICLE_HTML)

            skill = PeopleDailyIngestSkill(store=store, config=config)

            with patch("project_skills.people_daily_http.urllib.request.urlopen", side_effect=fake_urlopen):
                result = skill.ingest_url("https://www.people.com.cn/n1/2026/0703/c1-1.html")

            self.assertEqual(
                calls,
                [
                    "https://www.people.com.cn/n1/2026/0703/c1-1.html",
                    "http://www.people.com.cn/n1/2026/0703/c1-1.html",
                ],
            )
            self.assertTrue(result["article_id"].startswith("art_"))
            self.assertEqual(store.list_articles()[0]["title"], "基层治理测试文章")

    def test_discover_prioritizes_today_then_recent_previous_articles(self):
        from project_skills.people_daily_discover.skill import PeopleDailyDiscoverSkill
        from shenlun_harness.store import MemoryStore

        html = """
        <html><body>
          <a href="/n1/2026/0627/c1003-old.html">old</a>
          <a href="/n1/2026/0629/c1003-today-1.html">today 1</a>
          <a href="/n1/2026/0628/c1003-yesterday.html">yesterday</a>
          <a href="/n1/2026/0629/c1003-today-2.html">today 2</a>
        </body></html>
        """

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            skill = PeopleDailyDiscoverSkill(
                store=store,
                config=self._config(tmp),
                fetcher=lambda url: html,
                today=date(2026, 6, 29),
            )

            result = skill.discover(limit=3, dry_run=True)

            self.assertEqual(
                [item["url"] for item in result["candidates"]],
                [
                    "https://opinion.people.com.cn/n1/2026/0629/c1003-today-1.html",
                    "https://opinion.people.com.cn/n1/2026/0629/c1003-today-2.html",
                    "https://opinion.people.com.cn/n1/2026/0628/c1003-yesterday.html",
                ],
            )

    def test_discover_scans_all_seeds_before_applying_limit(self):
        from project_skills.people_daily_discover.skill import PeopleDailyDiscoverSkill
        from shenlun_harness.config import AppConfig
        from shenlun_harness.store import MemoryStore

        seed_one = """
        <html><body>
          <a href="/n1/2026/0627/c1003-old-1.html">old 1</a>
          <a href="/n1/2026/0628/c1003-yesterday-1.html">yesterday 1</a>
        </body></html>
        """
        seed_two = """
        <html><body>
          <a href="/n1/2026/0629/c1003-today-1.html">today 1</a>
          <a href="/n1/2026/0629/c1003-today-2.html">today 2</a>
        </body></html>
        """

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            config = replace(
                AppConfig.default(project_root=Path(tmp)),
                crawl_seed_urls=("https://opinion.people.com.cn/", "https://www.people.com.cn/"),
                crawl_default_limit=2,
                crawl_max_seed_pages=2,
                request_min_interval_seconds=0,
            )

            def fetcher(url):
                return seed_one if url == "https://opinion.people.com.cn/" else seed_two

            skill = PeopleDailyDiscoverSkill(store=store, config=config, fetcher=fetcher, today=date(2026, 6, 29))

            result = skill.discover(limit=2, dry_run=True)

            self.assertEqual(
                [item["url"] for item in result["candidates"]],
                [
                    "https://www.people.com.cn/n1/2026/0629/c1003-today-1.html",
                    "https://www.people.com.cn/n1/2026/0629/c1003-today-2.html",
                ],
            )

    def test_discover_puts_undated_article_like_urls_after_dated_urls(self):
        from project_skills.people_daily_discover.skill import PeopleDailyDiscoverSkill
        from shenlun_harness.store import MemoryStore

        html = """
        <html><body>
          <a href="/c1003-undated.html">undated</a>
          <a href="/n1/2026/0628/c1003-yesterday.html">yesterday</a>
        </body></html>
        """

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            skill = PeopleDailyDiscoverSkill(
                store=store,
                config=self._config(tmp),
                fetcher=lambda url: html,
                today=date(2026, 6, 29),
            )

            result = skill.discover(limit=2, dry_run=True)

            self.assertEqual(
                [item["url"] for item in result["candidates"]],
                [
                    "https://opinion.people.com.cn/n1/2026/0628/c1003-yesterday.html",
                    "https://opinion.people.com.cn/c1003-undated.html",
                ],
            )

    def test_store_records_discovered_urls(self):
        from shenlun_harness.store import MemoryStore

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()

            store.record_discovered_url(
                url="https://opinion.people.com.cn/n1/2026/0628/c1003-1.html",
                seed_url="https://opinion.people.com.cn/",
                status="candidate",
                reason="",
            )

            rows = store.list_discovered_urls()
            self.assertEqual(rows[0]["status"], "candidate")
            self.assertEqual(rows[0]["seed_url"], "https://opinion.people.com.cn/")

    def test_cli_sync_help_runs_without_external_api(self):
        script = ROOT / "02_src" / "scripts" / "shenlun.py"
        result = subprocess.run(
            [sys.executable, str(script), "sync", "--help"],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--dry-run", result.stdout)
        self.assertIn("--no-run", result.stdout)

    def test_sync_no_run_imports_without_running_workflow(self):
        from shenlun_harness.store import MemoryStore

        shenlun = self._load_shenlun_script()

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            config = self._config(tmp)

            def fetcher(url):
                return SEED_HTML if url == "https://opinion.people.com.cn/" else ARTICLE_HTML

            def runner():
                raise AssertionError("workflow should not run with no_run=True")

            result = shenlun.sync_articles(
                store=store,
                config=config,
                limit=1,
                dry_run=False,
                no_run=True,
                fetcher=fetcher,
                runner=runner,
            )

            self.assertEqual(result["imported"], 1)
            self.assertEqual(result["processed"], 0)
            self.assertEqual(len(store.list_articles()), 1)

    def test_sync_default_runs_workflow_after_import(self):
        from shenlun_harness.store import MemoryStore

        shenlun = self._load_shenlun_script()

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            config = self._config(tmp)
            calls = []

            def fetcher(url):
                return SEED_HTML if url == "https://opinion.people.com.cn/" else ARTICLE_HTML

            def runner():
                calls.append("run")
                return 1

            result = shenlun.sync_articles(
                store=store,
                config=config,
                limit=1,
                dry_run=False,
                no_run=False,
                fetcher=fetcher,
                runner=runner,
            )

            self.assertEqual(result["imported"], 1)
            self.assertEqual(result["processed"], 1)
            self.assertEqual(calls, ["run"])

    @staticmethod
    def _load_shenlun_script():
        script = ROOT / "02_src" / "scripts" / "shenlun.py"
        spec = importlib.util.spec_from_file_location("shenlun_cli_under_test", script)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        return module


if __name__ == "__main__":
    unittest.main()
