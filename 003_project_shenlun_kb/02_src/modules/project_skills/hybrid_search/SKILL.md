---
name: hybrid-search
description: Search the shenlun material library with SQLite FTS5 keyword matching plus cloud-embedding vector similarity. Use when a query should retrieve relevant viewpoints, arguments, quotations, examples, or writing frameworks.
---

# Hybrid Search

Rebuild SQLite FTS after material updates. For queries, obtain cloud embedding through the configured embedding skill, run vector similarity, and merge keyword and vector ranks with reciprocal rank fusion.
