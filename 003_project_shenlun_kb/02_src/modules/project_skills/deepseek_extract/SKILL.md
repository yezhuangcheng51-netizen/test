---
name: deepseek-extract
description: Use DeepSeek API to extract evidence-bound shenlun material cards from normalized People's Daily Markdown. Use for extracting viewpoints, arguments, quotable lines, examples, and theme tags while rejecting any item whose evidence cannot be found in the source article.
---

# DeepSeek Extract

Send article title and Markdown to DeepSeek through the Harness `ModelRouter`. Accept only JSON items with `kind`, `content`, `evidence`, and `themes`.

Reject generated material when evidence text is absent from the article Markdown or paragraph list.
