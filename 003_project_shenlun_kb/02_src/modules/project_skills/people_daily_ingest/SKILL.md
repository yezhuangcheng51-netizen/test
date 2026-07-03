---
name: people-daily-ingest
description: Import People's Daily and people.com.cn article URLs for a personal shenlun knowledge base. Use for low-frequency URL ingestion, allowed-domain validation, raw HTML snapshot preservation, simple article text normalization, and safe handoff to downstream Markdown conversion and extraction. Do not use to bypass login, CAPTCHA, risk controls, or website rate limits.
---

# People Daily Ingest

Validate URLs against the configured People's Daily allowlist before fetching. Preserve raw HTML snapshots without overwriting existing snapshots. Stop when a page appears to require login, CAPTCHA, or manual verification.

The skill outputs an article record with title, channel, published date when available, Markdown text, paragraphs, content hash, and stage `converted`.
