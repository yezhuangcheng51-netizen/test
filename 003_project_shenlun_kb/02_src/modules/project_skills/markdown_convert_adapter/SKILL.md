---
name: markdown-convert-adapter
description: Adapt the existing document-to-markdown Skill from 001_project_markdown for this shenlun Harness. Use when cleaned local HTML must be converted into traceable Markdown without modifying the source file.
---

# Markdown Convert Adapter

Call the existing `document-to-markdown` CLI by path. Keep conversion output under the shenlun project processed directory. Fail with a concrete error when the converter script is missing or returns a non-zero exit code.
