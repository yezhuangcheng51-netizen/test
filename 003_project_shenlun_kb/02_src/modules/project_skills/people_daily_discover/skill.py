"""Low-frequency discovery of People's Daily article URLs from allowlisted section pages."""

from __future__ import annotations

import re
import time
import urllib.error
import urllib.request
from datetime import date
from html.parser import HTMLParser
from urllib.parse import urldefrag, urljoin, urlparse

from shenlun_harness.config import AppConfig
from shenlun_harness.policy import PolicyGuard, PolicyViolation
from shenlun_harness.store import MemoryStore


class _LinkExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "a":
            return
        for key, value in attrs:
            if key.lower() == "href" and value:
                self.links.append(value.strip())


class PeopleDailyDiscoverSkill:
    reject_path_markers = (
        "video",
        "photo",
        "login",
        "search",
        "special",
        "index",
        "node",
        "board",
    )
    reject_host_prefixes = ("bbs", "blog")

    def __init__(self, store: MemoryStore, config: AppConfig, fetcher=None, today: date | None = None):
        self.store = store
        self.config = config
        self.guard = PolicyGuard(config)
        self.fetcher = fetcher or self._fetch
        self.today = today or date.today()
        self._last_request_at = 0.0

    def discover(self, limit: int | None = None, dry_run: bool = False) -> dict:
        target = limit or self.config.crawl_default_limit
        candidates: list[dict[str, str]] = []
        seen: set[str] = set()
        skipped = 0
        rejected = 0
        seed_errors = 0
        seed_error_details: list[dict[str, str]] = []
        seed_urls = list(self.config.crawl_seed_urls[: self.config.crawl_max_seed_pages])

        source_order = 0
        for seed_url in seed_urls:
            try:
                self.guard.validate_url(seed_url)
                html = self.fetcher(seed_url)
                self.guard.validate_html(html)
            except Exception as exc:
                seed_errors += 1
                seed_error_details.append({"seed_url": seed_url, "reason": str(exc)})
                if not dry_run:
                    self.store.record_discovered_url(seed_url, seed_url, "seed_error", str(exc))
                continue
            for raw_link in self._extract_links(html):
                url = self._absolute_url(seed_url, raw_link)
                if not url or url in seen:
                    skipped += 1
                    continue
                seen.add(url)

                try:
                    self.guard.validate_url(url)
                except PolicyViolation as exc:
                    rejected += 1
                    if not dry_run:
                        self.store.record_discovered_url(url, seed_url, "rejected", str(exc))
                    continue

                if not self._looks_like_article_url(url):
                    skipped += 1
                    if not dry_run:
                        self.store.record_discovered_url(url, seed_url, "skipped", "not an article-like URL")
                    continue

                if self.store.article_url_exists(url):
                    skipped += 1
                    if not dry_run:
                        self.store.record_discovered_url(url, seed_url, "skipped", "already ingested")
                    continue

                article_date = self._extract_article_date(url)
                item = {
                    "url": url,
                    "seed_url": seed_url,
                    "published_date": article_date.isoformat() if article_date else "",
                    "source_order": str(source_order),
                }
                source_order += 1
                candidates.append(item)
                if not dry_run:
                    self.store.record_discovered_url(url, seed_url, "candidate", "")

        candidates = sorted(candidates, key=self._candidate_sort_key)[:target]
        return {
            "candidates": candidates,
            "discovered": len(candidates),
            "skipped": skipped,
            "rejected": rejected,
            "seed_errors": seed_errors,
            "seed_error_details": seed_error_details,
        }

    def mark_imported(self, url: str, seed_url: str) -> None:
        self.store.record_discovered_url(url, seed_url, "imported", "")

    def mark_rejected(self, url: str, seed_url: str, reason: str) -> None:
        self.store.record_discovered_url(url, seed_url, "rejected", reason)

    def _fetch(self, url: str) -> str:
        wait = self.config.request_min_interval_seconds - (time.time() - self._last_request_at)
        if wait > 0:
            time.sleep(wait)
        self._last_request_at = time.time()
        return self._fetch_once_with_people_daily_http_fallback(url)

    def _fetch_once_with_people_daily_http_fallback(self, url: str) -> str:
        request = urllib.request.Request(url, headers={"User-Agent": "shenlun-kb-personal-study/0.1"})
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.read().decode("utf-8", errors="replace")
        except urllib.error.URLError as exc:
            if not self._should_fallback_to_http(url, exc):
                raise
            fallback_url = urlparse(url)._replace(scheme="http").geturl()
            self.guard.validate_url(fallback_url)
            fallback_request = urllib.request.Request(
                fallback_url,
                headers={"User-Agent": "shenlun-kb-personal-study/0.1"},
            )
            with urllib.request.urlopen(fallback_request, timeout=30) as response:
                return response.read().decode("utf-8", errors="replace")

    @staticmethod
    def _should_fallback_to_http(url: str, exc: urllib.error.URLError) -> bool:
        parsed = urlparse(url)
        if parsed.scheme != "https":
            return False
        reason_text = str(getattr(exc, "reason", exc)).lower()
        return "certificate verify failed" in reason_text and "ee certificate key too weak" in reason_text

    @staticmethod
    def _extract_links(html: str) -> list[str]:
        parser = _LinkExtractor()
        parser.feed(html)
        return parser.links

    @staticmethod
    def _absolute_url(seed_url: str, raw_link: str) -> str:
        raw_link = raw_link.strip()
        if not raw_link or raw_link.startswith(("javascript:", "mailto:", "tel:")):
            return ""
        absolute = urljoin(seed_url, raw_link)
        return urldefrag(absolute).url

    def _looks_like_article_url(self, url: str) -> bool:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
        if host.startswith(self.reject_host_prefixes):
            return False
        path = parsed.path.lower()
        if not path or path.endswith("/"):
            return False
        if any(marker in path for marker in self.reject_path_markers):
            return False
        if not path.endswith(".html"):
            return False
        return bool(re.search(r"/n\d*/\d{4}/\d{4}/", path) or re.search(r"/20\d{2}/\d{4}/", path) or ".html" in path)

    @staticmethod
    def _extract_article_date(url: str) -> date | None:
        path = urlparse(url).path
        match = re.search(r"/(?:n\d*/)?(20\d{2})/(\d{2})(\d{2})/", path)
        if not match:
            return None
        year, month, day = (int(part) for part in match.groups())
        try:
            return date(year, month, day)
        except ValueError:
            return None

    def _candidate_sort_key(self, item: dict[str, str]) -> tuple[int, int, int]:
        published_text = item.get("published_date", "")
        source_order = int(item.get("source_order") or 0)
        if not published_text:
            return (3, 0, source_order)
        try:
            published = date.fromisoformat(published_text)
        except ValueError:
            return (3, 0, source_order)
        if published == self.today:
            return (0, 0, source_order)
        if published < self.today:
            return (1, -published.toordinal(), source_order)
        return (2, published.toordinal(), source_order)
