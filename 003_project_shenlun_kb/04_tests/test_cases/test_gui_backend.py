import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from datetime import date, time as clock_time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "02_src" / "modules"))


class GuiBackendTests(unittest.TestCase):
    def test_gui_config_round_trips_without_api_keys(self):
        from shenlun_gui.config import GuiConfig

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "gui_config.json"
            config = GuiConfig(
                schedule_enabled=True,
                schedule_time="08:30",
                schedule_limit=7,
                last_scheduled_run_date="2026-06-29",
            )
            config.save(path)

            text = path.read_text(encoding="utf-8")
            self.assertNotIn("DEEPSEEK", text)
            self.assertNotIn("DASHSCOPE", text)

            loaded = GuiConfig.load(path)
            self.assertTrue(loaded.schedule_enabled)
            self.assertEqual(loaded.schedule_time, "08:30")
            self.assertEqual(loaded.schedule_limit, 7)
            self.assertEqual(loaded.last_scheduled_run_date, "2026-06-29")

    def test_secret_store_uses_keyring_and_falls_back_to_environment(self):
        from shenlun_gui.secrets import GuiSecretStore

        class FakeKeyring:
            def __init__(self):
                self.values = {}

            def set_password(self, service, username, password):
                self.values[(service, username)] = password

            def get_password(self, service, username):
                return self.values.get((service, username))

        fake = FakeKeyring()
        store = GuiSecretStore(keyring_backend=fake, environ={"DEEPSEEK_API_KEY": "env-deepseek"})
        self.assertEqual(store.get_secret("DEEPSEEK_API_KEY"), "env-deepseek")

        store.set_secret("DEEPSEEK_API_KEY", "stored-deepseek")
        self.assertEqual(store.get_secret("DEEPSEEK_API_KEY"), "stored-deepseek")

    def test_dashboard_summary_counts_articles_materials_and_themes(self):
        from shenlun_gui.services import DashboardService
        from shenlun_harness.store import MemoryStore

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            article_id = store.upsert_article(
                url="https://people.com.cn/n1/2026/0628/c1-1.html",
                title="基层治理",
                source="people-daily",
                channel="人民日报",
                published_at="2026-06-28",
                content_hash="hash-gui-1",
                markdown="基层治理要提升服务效能。",
                paragraphs=["基层治理要提升服务效能。"],
                stage="reviewed",
            )
            store.add_material(article_id, "观点", "提升基层治理效能", "基层治理要提升服务效能。", ["基层治理", "服务效能"], "deepseek")
            store.add_material(article_id, "案例", "党员下沉社区", "基层治理要提升服务效能。", ["基层治理"], "deepseek")

            summary = DashboardService(store).summary()

            self.assertEqual(summary["article_count"], 1)
            self.assertEqual(summary["material_count"], 2)
            self.assertEqual(summary["materials_by_kind"]["观点"], 1)
            self.assertEqual(summary["materials_by_kind"]["案例"], 1)
            self.assertEqual(summary["top_themes"][0], ("基层治理", 2))
            self.assertEqual(summary["stages"]["reviewed"], 1)

    def test_search_log_tables_are_created_and_can_store_hits(self):
        from shenlun_harness.store import MemoryStore

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()

            with store.connect() as conn:
                tables = {
                    row["name"]
                    for row in conn.execute(
                        "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('search_events', 'search_hits')"
                    ).fetchall()
                }

            self.assertEqual(tables, {"search_events", "search_hits"})
            event_id = store.record_search_event("治理", "gui", [{"id": "mat_1", "hybrid_score": 0.7}], result_count=1)
            self.assertEqual(store.list_search_events()[0]["id"], event_id)
            self.assertEqual(store.list_search_hits(event_id)[0]["material_id"], "mat_1")

    def test_visualization_service_returns_six_view_payloads(self):
        from shenlun_gui.services import VisualizationService
        from shenlun_harness.store import MemoryStore

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            article_id = store.upsert_article(
                url="https://people.com.cn/n1/2026/0628/c1-1.html",
                title="基层治理",
                source="people-daily",
                channel="人民日报",
                published_at="2026-06-28",
                content_hash="hash-visual-1",
                markdown="基层治理要提升服务效能。",
                paragraphs=["基层治理要提升服务效能。"],
                stage="exported",
            )
            reviewed = store.add_material(
                article_id,
                "观点",
                "基层治理要提升服务效能。",
                "基层治理要提升服务效能。",
                ["基层治理", "民生保障"],
                "deepseek",
                status="reviewed",
            )
            pending = store.add_material(
                article_id,
                "案例",
                "党员干部下沉社区。",
                "基层治理要提升服务效能。",
                ["基层治理"],
                "deepseek",
                status="pending",
            )
            event_id = store.record_search_event("基层治理", "gui", [{"id": reviewed, "hybrid_score": 0.9}, {"id": pending}], result_count=2)
            store.add_feedback(reviewed, "accept", "可用")
            store.add_feedback(pending, "reject", "过泛")

            service = VisualizationService(store)
            overview = service.overview()
            themes = service.theme_distribution(limit=10)
            trends = service.time_trends(days=90)
            kinds = service.material_kind_distribution()
            graph = service.network_graph(limit=100)
            quality = service.search_quality(limit=20)

            self.assertEqual(overview["article_count"], 1)
            self.assertEqual(overview["material_count"], 2)
            self.assertEqual(overview["theme_count"], 2)
            self.assertEqual(overview["reviewed_count"], 1)
            self.assertEqual(overview["pending_count"], 1)
            self.assertEqual(themes[0]["theme"], "基层治理")
            self.assertEqual(themes[0]["count"], 2)
            self.assertGreaterEqual(len(trends["daily"]), 1)
            self.assertEqual(kinds["counts"]["观点"], 1)
            self.assertEqual(kinds["counts"]["案例"], 1)
            self.assertTrue(any(node["type"] == "theme" for node in graph["nodes"]))
            self.assertTrue(any(edge["type"] == "归属" for edge in graph["edges"]))
            self.assertEqual(quality["top_queries"][0]["query"], "基层治理")
            self.assertEqual(quality["top_queries"][0]["count"], 1)
            self.assertEqual(quality["feedback_acceptance_rate"], 0.5)
            self.assertTrue(event_id.startswith("search_"))

    def test_network_graph_is_capped_and_keeps_hot_themes(self):
        from shenlun_gui.services import VisualizationService
        from shenlun_harness.store import MemoryStore

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            article_ids = []
            for index in range(4):
                article_ids.append(
                    store.upsert_article(
                        url=f"https://people.com.cn/n1/2026/0628/c1-{index}.html",
                        title=f"Article {index}",
                        source="people-daily",
                        channel="people",
                        published_at="2026-06-28",
                        content_hash=f"hash-network-{index}",
                        markdown="network evidence",
                        paragraphs=["network evidence"],
                        stage="exported",
                    )
                )
            for index in range(30):
                themes = ["hot_theme", f"theme_{index}"] if index < 12 else [f"theme_{index}"]
                store.add_material(
                    article_ids[index % len(article_ids)],
                    "观点",
                    f"material {index}",
                    "network evidence",
                    themes,
                    "deepseek",
                )

            graph = VisualizationService(store).network_graph(limit=60, theme_limit=3, material_limit=5, article_limit=2)
            node_counts = Counter(node["type"] for node in graph["nodes"])
            theme_labels = {node["label"] for node in graph["nodes"] if node["type"] == "theme"}

            self.assertLessEqual(node_counts["theme"], 3)
            self.assertLessEqual(node_counts["material"], 5)
            self.assertLessEqual(node_counts["article"], 2)
            self.assertIn("hot_theme", theme_labels)
            self.assertGreater(graph["meta"]["omitted_themes"], 0)
            self.assertGreater(graph["meta"]["omitted_materials"], 0)

    def test_search_service_records_query_and_hits(self):
        from shenlun_gui.services import SearchService
        from shenlun_harness.config import AppConfig
        from shenlun_harness.store import MemoryStore

        class FakeSkill:
            def search(self, query, limit=10):
                return [
                    {"id": "mat_a", "kind": "观点", "content": "治理", "evidence": "治理", "themes": ["基层治理"], "hybrid_score": 0.8},
                    {"id": "mat_b", "kind": "案例", "content": "服务", "evidence": "服务", "themes": ["民生保障"]},
                ]

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            service = SearchService(store, AppConfig.default(project_root=Path(tmp)), search_skill=FakeSkill())

            rows = service.search("治理", limit=2, source="gui")

            self.assertEqual(len(rows), 2)
            events = store.list_search_events()
            self.assertEqual(events[0]["query"], "治理")
            self.assertEqual(events[0]["source"], "gui")
            self.assertEqual(events[0]["result_count"], 2)
            hits = store.list_search_hits(events[0]["id"])
            self.assertEqual([hit["material_id"] for hit in hits], ["mat_a", "mat_b"])

    def test_daily_scheduler_triggers_once_per_day_and_skips_while_running(self):
        from shenlun_gui.config import GuiConfig
        from shenlun_gui.scheduler import DailyScheduler

        config = GuiConfig(schedule_enabled=True, schedule_time="08:00", schedule_limit=3)
        scheduler = DailyScheduler(config)

        self.assertFalse(scheduler.should_run(date(2026, 6, 29), clock_time(7, 59), task_running=False))
        self.assertTrue(scheduler.should_run(date(2026, 6, 29), clock_time(8, 0), task_running=False))
        self.assertFalse(scheduler.should_run(date(2026, 6, 29), clock_time(8, 1), task_running=True))

        scheduler.mark_run(date(2026, 6, 29))
        self.assertFalse(scheduler.should_run(date(2026, 6, 29), clock_time(9, 0), task_running=False))
        self.assertTrue(scheduler.should_run(date(2026, 6, 30), clock_time(8, 0), task_running=False))

    def test_doctor_service_reports_secret_and_path_status(self):
        from shenlun_gui.config import GuiConfig
        from shenlun_gui.secrets import GuiSecretStore
        from shenlun_gui.services import DoctorService
        from shenlun_harness.config import AppConfig

        class FakeKeyring:
            def get_password(self, service, username):
                return {"DEEPSEEK_API_KEY": "deepseek", "DASHSCOPE_API_KEY": "dashscope"}.get(username)

            def set_password(self, service, username, password):
                pass

        with tempfile.TemporaryDirectory() as tmp:
            config = AppConfig.default(project_root=Path(tmp))
            config.database_path.parent.mkdir(parents=True, exist_ok=True)
            secret_store = GuiSecretStore(keyring_backend=FakeKeyring(), environ={})

            report = DoctorService(config, secret_store).diagnose()

            self.assertTrue(report["deepseek_api_key"])
            self.assertTrue(report["dashscope_api_key"])
            self.assertTrue(report["sqlite_directory"])
            self.assertFalse(report["local_model_stack"])

    def test_gui_entrypoint_smoke_test_runs(self):
        script = ROOT / "02_src" / "scripts" / "shenlun_desktop.py"
        result = subprocess.run(
            [sys.executable, str(script), "--smoke-test"],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("GUI smoke test OK", result.stdout)

    def test_desktop_uses_single_dashboard_tab_without_visualization_duplicate(self):
        app_source = (ROOT / "02_src" / "modules" / "shenlun_gui" / "app.py").read_text(encoding="utf-8")

        self.assertIn('self.tabs.addTab(tab, "仪表盘")', app_source)
        self.assertNotIn('self.tabs.addTab(tab, "可视化")', app_source)
        self.assertIn("self._build_dashboard_tab()", app_source)
        self.assertIn("def _build_dashboard_tab", app_source)
        self.assertNotIn("self._build_visualization_tab()", app_source)
        self.assertNotIn("def _build_visualization_tab", app_source)


if __name__ == "__main__":
    unittest.main()
