---
name: people-daily-discover
description: Discover candidate People's Daily article URLs from configured allowlisted section pages for a personal shenlun knowledge base. Use for low-frequency, non-recursive URL discovery before ingest. Do not use to bypass login, CAPTCHA, risk controls, or website rate limits.
---

# People Daily Discover

Fetch only configured seed pages, extract article-like links, validate them against the People's Daily allowlist, and record discovery status in SQLite. Keep discovery low-frequency and non-recursive.

The skill outputs candidate article URLs for downstream `people-daily-ingest`.
