---
name: dashscope-embedding
description: Use Alibaba Cloud DashScope/Bailian text-embedding-v4 API for cloud-only semantic embeddings in the shenlun knowledge base. Use when material cards or queries need vectorization without local model deployment.
---

# DashScope Embedding

Use `DASHSCOPE_API_KEY` through the Harness `ModelRouter`. Cache vectors by text, model, and dimension in SQLite to avoid repeated API calls and repeated billing.

Do not download or run local embedding models.
