import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "02_src" / "modules"))


class ModelAndEmbeddingTests(unittest.TestCase):
    def test_model_router_requires_cloud_api_keys_without_local_models(self):
        from shenlun_harness.config import AppConfig
        from shenlun_harness.models import ModelRouter

        config = AppConfig.default(project_root=ROOT)
        router = ModelRouter(config)

        with mock.patch.dict(os.environ, {}, clear=True):
            diagnostics = router.diagnose()

        self.assertFalse(diagnostics["deepseek_api_key"])
        self.assertFalse(diagnostics["dashscope_api_key"])
        self.assertFalse(diagnostics["local_model_stack_allowed"])

    def test_model_router_extracts_json_from_markdown_code_fence(self):
        from shenlun_harness.config import AppConfig
        from shenlun_harness.models import ModelRouter

        config = AppConfig.default(project_root=ROOT)

        def fake_transport(url, headers, payload, timeout):
            return {
                "choices": [
                    {
                        "message": {
                            "content": (
                                "```json\n"
                                '{"materials":[{"kind":"观点","content":"治理要靠服务","evidence":"服务群众","themes":["基层治理"]}]}\n'
                                "```"
                            )
                        }
                    }
                ]
            }

        router = ModelRouter(config, transport=fake_transport)

        with mock.patch.dict(os.environ, {"DEEPSEEK_API_KEY": "test-key"}):
            payload = router.chat_json([{"role": "user", "content": "x"}], model="deepseek-test")

        self.assertEqual(payload["materials"][0]["kind"], "观点")

    def test_model_router_retries_once_after_invalid_json_content(self):
        from shenlun_harness.config import AppConfig
        from shenlun_harness.models import ModelRouter

        config = AppConfig.default(project_root=ROOT)
        calls = []

        def fake_transport(url, headers, payload, timeout):
            calls.append(payload)
            if len(calls) == 1:
                return {"choices": [{"message": {"content": '{"materials":[{"kind":"观点" "content":"缺逗号"}]}'}}]}
            return {"choices": [{"message": {"content": '{"materials":[]}'}}]}

        router = ModelRouter(config, transport=fake_transport)

        with mock.patch.dict(os.environ, {"DEEPSEEK_API_KEY": "test-key"}):
            payload = router.chat_json([{"role": "user", "content": "x"}], model="deepseek-test")

        self.assertEqual(payload, {"materials": []})
        self.assertEqual(len(calls), 2)
        self.assertIn("不是合法 JSON", calls[1]["messages"][-1]["content"])

    def test_dashscope_embedding_caches_identical_texts(self):
        from project_skills.dashscope_embedding.skill import DashscopeEmbeddingSkill
        from shenlun_harness.store import MemoryStore

        class FakeRouter:
            def __init__(self):
                self.calls = 0

            def embed_texts(self, texts):
                self.calls += 1
                return [[1.0, 0.0, 0.0] for _ in texts]

        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "kb.sqlite3")
            store.initialize()
            router = FakeRouter()
            skill = DashscopeEmbeddingSkill(store=store, router=router, model="text-embedding-v4", dimensions=3)

            first = skill.embed(["基层治理"])
            second = skill.embed(["基层治理"])

            self.assertEqual(first, second)
            self.assertEqual(router.calls, 1)


if __name__ == "__main__":
    unittest.main()
