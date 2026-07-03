"""Cloud API model routing. No local model runtime is used here."""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from typing import Any, Callable

from .config import AppConfig


JsonTransport = Callable[[str, dict[str, str], dict[str, Any], int], dict[str, Any]]


class ModelRouter:
    forbidden_local_model_modules = ("torch", "sentence_transformers", "vllm", "ollama")

    def __init__(self, config: AppConfig, transport: JsonTransport | None = None):
        self.config = config
        self.transport = transport or self._urllib_transport

    def diagnose(self) -> dict[str, Any]:
        return {
            "deepseek_api_key": bool(os.getenv("DEEPSEEK_API_KEY")),
            "dashscope_api_key": bool(os.getenv("DASHSCOPE_API_KEY")),
            "deepseek_base_url": self.config.llm.base_url,
            "dashscope_base_url": self.config.embedding.base_url,
            "local_model_stack_allowed": False,
        }

    def extract_materials(self, article: dict[str, Any]) -> dict[str, Any]:
        messages = [
            {
                "role": "system",
                "content": (
                    "你是申论素材抽取器。只返回一个 JSON 对象，不要返回数组、Markdown 或解释文字。"
                    "对象格式必须是："
                    '{"materials":[{"kind":"观点|论据|金句|案例","content":"...",'
                    '"evidence":"必须逐字出现在原文中","themes":["..."]}]}'
                ),
            },
            {
                "role": "user",
                "content": f"标题：{article['title']}\n正文：\n{article['markdown']}",
            },
        ]
        return self.chat_json(messages, model=self.config.llm.extract_model)

    def compose_outline(self, question: str, materials: list[dict[str, Any]]) -> dict[str, Any]:
        messages = [
            {"role": "system", "content": "你是申论提纲助手。只生成提纲和素材组合，不生成完整文章。返回 JSON。"},
            {"role": "user", "content": json.dumps({"question": question, "materials": materials}, ensure_ascii=False)},
        ]
        return self.chat_json(messages, model=self.config.llm.compose_model)

    def chat_json(self, messages: list[dict[str, str]], model: str) -> dict[str, Any]:
        api_key = os.getenv("DEEPSEEK_API_KEY")
        if not api_key:
            raise RuntimeError("DEEPSEEK_API_KEY is not set.")
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        request_messages = list(messages)
        last_error: RuntimeError | None = None
        for attempt in range(2):
            payload = {"model": model, "messages": request_messages, "response_format": {"type": "json_object"}}
            response = self._with_retries(
                f"{self.config.llm.base_url.rstrip('/')}/chat/completions",
                headers,
                payload,
                self.config.llm.timeout_seconds,
                self.config.llm.max_retries,
            )
            content = response["choices"][0]["message"]["content"]
            try:
                return self._parse_json_content(content)
            except RuntimeError as exc:
                last_error = exc
                if attempt >= 1:
                    break
                request_messages = request_messages + [
                    {
                        "role": "user",
                        "content": (
                            "上一次回复不是合法 JSON。请只返回一个可被 json.loads 直接解析的 JSON 对象，"
                            "不要 Markdown，不要解释文字。上一次回复如下：\n"
                            f"{content[:2000]}"
                        ),
                    }
                ]
        raise last_error or RuntimeError("DeepSeek did not return valid JSON content.")

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        api_key = os.getenv("DASHSCOPE_API_KEY")
        if not api_key:
            raise RuntimeError("DASHSCOPE_API_KEY is not set.")
        payload = {
            "model": self.config.embedding.model,
            "input": texts,
            "dimensions": self.config.embedding.dimensions,
        }
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        response = self._with_retries(
            f"{self.config.embedding.base_url.rstrip('/')}/embeddings",
            headers,
            payload,
            self.config.embedding.timeout_seconds,
            self.config.embedding.max_retries,
        )
        return [item["embedding"] for item in sorted(response["data"], key=lambda item: item.get("index", 0))]

    def _with_retries(
        self,
        url: str,
        headers: dict[str, str],
        payload: dict[str, Any],
        timeout_seconds: int,
        max_retries: int,
    ) -> dict[str, Any]:
        last_error: Exception | None = None
        for attempt in range(max_retries + 1):
            try:
                return self.transport(url, headers, payload, timeout_seconds)
            except Exception as exc:
                last_error = exc
                if attempt >= max_retries:
                    break
                time.sleep(min(2**attempt, 5))
        raise RuntimeError(f"Cloud model API request failed after retries: {last_error}") from last_error

    @staticmethod
    def _parse_json_content(content: str) -> dict[str, Any] | list[Any]:
        candidates: list[str] = [content.strip()]

        fenced = re.findall(r"```(?:json)?\s*(.*?)```", content, flags=re.IGNORECASE | re.DOTALL)
        candidates.extend(block.strip() for block in fenced)

        decoder = json.JSONDecoder()
        for candidate in candidates:
            if not candidate:
                continue
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                pass

            for index, char in enumerate(candidate):
                if char not in "{[":
                    continue
                try:
                    parsed, _ = decoder.raw_decode(candidate[index:])
                    return parsed
                except json.JSONDecodeError:
                    continue

        snippet = content.strip().replace("\n", "\\n")[:300]
        raise RuntimeError(f"DeepSeek did not return valid JSON content. Response snippet: {snippet}")

    @staticmethod
    def _urllib_transport(url: str, headers: dict[str, str], payload: dict[str, Any], timeout_seconds: int) -> dict[str, Any]:
        request = urllib.request.Request(
            url,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"HTTP {exc.code}: {body[:500]}") from exc
