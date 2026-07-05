"""Shared low-frequency HTTP helpers for People's Daily pages."""

from __future__ import annotations

import urllib.error
import urllib.request
from urllib.parse import urlparse

from shenlun_harness.policy import PolicyGuard


USER_AGENT = "shenlun-kb-personal-study/0.1"


def fetch_with_people_daily_http_fallback(url: str, guard: PolicyGuard, timeout: int = 30) -> str:
    """Fetch HTTPS first, then fallback to HTTP only for a known weak-cert error."""

    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read().decode("utf-8", errors="replace")
    except urllib.error.URLError as exc:
        if not should_fallback_to_http(url, exc):
            raise
        fallback_url = urlparse(url)._replace(scheme="http").geturl()
        guard.validate_url(fallback_url)
        fallback_request = urllib.request.Request(fallback_url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(fallback_request, timeout=timeout) as response:
            return response.read().decode("utf-8", errors="replace")


def should_fallback_to_http(url: str, exc: urllib.error.URLError) -> bool:
    parsed = urlparse(url)
    if parsed.scheme != "https":
        return False
    reason_text = str(getattr(exc, "reason", exc)).lower()
    return "certificate verify failed" in reason_text and "ee certificate key too weak" in reason_text
