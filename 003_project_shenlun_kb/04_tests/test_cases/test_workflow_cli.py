import subprocess
import sys
import tempfile
import unittest
import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "02_src" / "modules"))


class WorkflowCliTests(unittest.TestCase):
    def test_tool_registry_and_workflow_advance_stages(self):
        from shenlun_harness.agent import WorkflowEngine
        from shenlun_harness.registry import ToolRegistry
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
                stage="converted",
            )
            registry = ToolRegistry()
            calls = []

            registry.register("deepseek-extract", lambda article_id: calls.append(("extract", article_id)) or {"accepted": 0})
            registry.register("dashscope-embedding", lambda article_id: calls.append(("embed", article_id)) or {"embedded": 0})
            registry.register("hybrid-search-index", lambda article_id: calls.append(("index", article_id)) or {"indexed": True})
            registry.register("obsidian-export", lambda article_id: calls.append(("export", article_id)) or {"exported": True})

            engine = WorkflowEngine(store=store, registry=registry)
            final_state = engine.run_article(article_id)

            self.assertEqual(final_state.stage, "reviewed")
            self.assertEqual([name for name, _ in calls], ["extract", "embed", "index", "export"])

    def test_cli_help_runs_without_external_api(self):
        script = ROOT / "02_src" / "scripts" / "shenlun.py"
        result = subprocess.run([sys.executable, str(script), "--help"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("人民日报申论知识库 Harness", result.stdout)

    def test_cli_registry_includes_markdown_adapter_for_early_stages(self):
        from shenlun_harness.config import AppConfig
        from shenlun_harness.store import MemoryStore

        script = ROOT / "02_src" / "scripts" / "shenlun.py"
        spec = importlib.util.spec_from_file_location("shenlun_cli_registry_test", script)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            registry = module._registry(store, AppConfig.default(project_root=Path(tmp)))

        self.assertIn("markdown-convert-adapter", registry.names())


if __name__ == "__main__":
    unittest.main()
