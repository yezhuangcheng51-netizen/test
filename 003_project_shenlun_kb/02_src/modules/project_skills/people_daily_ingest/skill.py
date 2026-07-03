"""Low-frequency URL ingest and simple article normalization."""

from __future__ import annotations

import hashlib
import re
import time
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

from shenlun_harness.config import AppConfig
from shenlun_harness.policy import PolicyGuard
from shenlun_harness.store import MemoryStore


class _TextExtractor(HTMLParser):
    ignored_tags = {"script", "style", "object", "embed", "noscript", "svg"}
    ignored_block_classes = {"sou", "sou1", "dyue", "author", "channel", "voice-wrap", "page"}

    def __init__(self):
        super().__init__()
        self.title = ""
        self._in_title = False
        self._ignored_depth = 0
        self._capture_depth = 0
        self.parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in self.ignored_tags:
            self._ignored_depth += 1
            return
        if tag == "title":
            self._in_title = True
        if tag == "p":
            if self._has_ignored_class(attrs):
                self._ignored_depth += 1
                return
            self._capture_depth += 1
            self.parts.append("\n")
        if tag == "br" and self._capture_depth:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in self.ignored_tags:
            self._ignored_depth = max(0, self._ignored_depth - 1)
            return
        if tag == "title":
            self._in_title = False
        if tag == "p" and self._capture_depth:
            self._capture_depth -= 1
            self.parts.append("\n")
        elif tag == "p" and self._ignored_depth:
            self._ignored_depth = max(0, self._ignored_depth - 1)

    def handle_data(self, data):
        if self._ignored_depth:
            return
        text = data.strip()
        if not text:
            return
        if self._in_title:
            self.title += text
        elif self._capture_depth:
            self.parts.append(text)

    @classmethod
    def _has_ignored_class(cls, attrs) -> bool:
        class_value = ""
        for key, value in attrs:
            if key.lower() == "class" and value:
                class_value = str(value)
                break
        classes = set(class_value.split())
        return bool(classes & cls.ignored_block_classes)


class PeopleDailyIngestSkill:
    def __init__(self, store: MemoryStore, config: AppConfig, fetcher=None):
        self.store = store
        self.config = config
        self.guard = PolicyGuard(config)
        self.fetcher = fetcher or self._fetch
        self._last_request_at = 0.0

    def ingest_url(self, url: str) -> dict:
        self.guard.validate_url(url)
        html = self.fetcher(url)
        self.guard.validate_html(html)
        snapshot_path = self._write_snapshot(url, html)
        normalized = self._normalize(html)
        content_hash = hashlib.sha256(normalized["markdown"].encode("utf-8")).hexdigest()
        article_id = self.store.upsert_article(
            url=url,
            title=normalized["title"],
            source="people-daily",
            channel=normalized["channel"],
            published_at=normalized["published_at"],
            content_hash=content_hash,
            markdown=normalized["markdown"],
            paragraphs=normalized["paragraphs"],
            stage="converted",
        )
        return {"article_id": article_id, "snapshot_path": str(snapshot_path), "stage": "converted"}

    def _fetch(self, url: str) -> str:
        wait = self.config.request_min_interval_seconds - (time.time() - self._last_request_at)
        if wait > 0:
            time.sleep(wait)
        self._last_request_at = time.time()
        request = urllib.request.Request(url, headers={"User-Agent": "shenlun-kb-personal-study/0.1"})
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.read().decode("utf-8", errors="replace")

    def _write_snapshot(self, url: str, html: str) -> Path:
        self.config.raw_snapshot_dir.mkdir(parents=True, exist_ok=True)
        digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
        path = self.config.raw_snapshot_dir / f"{digest}.html"
        if not path.exists():
            path.write_text(html, encoding="utf-8")
        return path

    @staticmethod
    def _normalize(html: str) -> dict:
        parser = _TextExtractor()
        parser.feed(html)
        body = "\n".join(line.strip() for line in "".join(parser.parts).splitlines() if line.strip())
        paragraphs = [line for line in body.splitlines() if PeopleDailyIngestSkill._useful_paragraph(line)]
        title = parser.title.strip() or (paragraphs[0][:40] if paragraphs else "未命名文章")
        date_match = re.search(r"20\d{2}[年/-]\d{1,2}[月/-]\d{1,2}", html)
        channel = "人民日报"
        if "人民时评" in html:
            channel = "人民时评"
        elif "评论员" in html:
            channel = "评论员文章"
        return {
            "title": title,
            "channel": channel,
            "published_at": date_match.group(0) if date_match else "",
            "markdown": f"# {title}\n\n" + "\n\n".join(paragraphs),
            "paragraphs": paragraphs,
        }

    @staticmethod
    def _useful_paragraph(line: str) -> bool:
        text = line.strip()
        if len(text) < 8:
            return False
        noise_markers = (
            "登录人民网通行证",
            "立即注册",
            "订阅",
            "已收藏",
            "收藏",
            "小字号",
            "大字号",
            "来源：",
            "责编：",
            "分享到",
            "分享让更多人看到",
            "点击播报",
            "人民日报社概况",
            "违法和不良信息举报",
            "举报邮箱",
            "互联网新闻信息服务许可证",
            "信息网络传播视听节目许可证",
            "增值电信业务经营许可证",
            "广播电视节目制作经营许可证",
            "网络文化经营许可证",
            "版权所有",
            "Copyright",
            "©",
            "人 民 网 股 份 有 限 公 司",
        )
        return not any(marker in text for marker in noise_markers)
