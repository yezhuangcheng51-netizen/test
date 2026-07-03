"""Safety and compliance checks for the Harness."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import urlparse

from .config import AppConfig


class PolicyViolation(ValueError):
    """Raised when a requested action violates project policy."""


class PolicyGuard:
    risk_markers = (
        "验证码",
        "请登录",
        "登录后继续",
        "访问过于频繁",
        "安全验证",
        "captcha",
        "manual verification",
        "security verification",
    )

    def __init__(self, config: AppConfig):
        self.config = config

    def validate_url(self, url: str) -> bool:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"}:
            raise PolicyViolation("Only HTTP/HTTPS URLs are supported.")
        host = (parsed.hostname or "").lower()
        allowed = any(host == domain or host.endswith("." + domain) for domain in self.config.allowed_domains)
        if not allowed:
            raise PolicyViolation(f"URL host is outside the allowed People's Daily domains: {host}")
        return True

    def validate_html(self, html: str) -> bool:
        lowered = html.lower()
        for marker in self.risk_markers:
            if marker.lower() in lowered:
                raise PolicyViolation(f"Page appears to require manual verification or login: {marker}")
        return True

    def ensure_output_inside_project(self, path: Path) -> None:
        root = self.config.project_root.resolve()
        target = path.resolve()
        if target != root and root not in target.parents:
            raise PolicyViolation(f"Output path must stay inside project root: {target}")

    def ensure_no_source_overwrite(self, source: Path, target: Path) -> None:
        source_resolved = source.resolve()
        target_resolved = target.resolve()
        if target_resolved == source_resolved or source_resolved in target_resolved.parents:
            raise PolicyViolation("Output must not overwrite or be nested inside the source path.")
