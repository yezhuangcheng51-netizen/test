---
name: document-to-markdown
description: Convert common documents and research literature into traceable Markdown using Microsoft MarkItDown for PDF, Word, PowerPoint, Excel, HTML, CSV, JSON, XML, images, and ZIP files, with MinerU/Magic-PDF routing for scientific, two-column, equation-heavy, or table-heavy PDFs. Use when Codex needs single-file or batch document conversion, PDF-to-Markdown digitization, OCR/layout diagnosis, reproducible conversion logs, or quality checks before downstream literature reading and RAG.
---

# Document To Markdown

Convert documents without modifying the source. Keep every output traceable to its input hash, converter, version, and command result.

Use two isolated runtimes:

- Run MarkItDown in a dedicated Python virtual environment.
- Run MinerU/Magic-PDF through its existing shared-environment executable.

Installed copies read machine-specific paths from `runtime.local.json`.
Command-line arguments override that configuration.

## Choose the route

- Use `--profile general` for ordinary documents. PDF defaults to MarkItDown.
- Use `--profile research` for scientific literature. PDF defaults to MinerU/Magic-PDF.
- Use `--pdf-engine markitdown` or `--pdf-engine mineru` only when the user explicitly requests a converter or the automatic route is unsuitable.
- Use MarkItDown for non-PDF formats.

Read `references/routing-and-output.md` when choosing a converter or explaining the output structure.

## Translate user intent

Read `references/prompt-patterns.md` when:

- the user asks for a reusable prompt;
- the request must be translated into explicit conversion parameters;
- a conversion diagnosis or structured quality review is required;
- a damaged Markdown region needs evidence-bound local repair.

Resolve input, output, document type, task, PDF converter, overwrite policy, and
special requirements before execution. Default to no overwrite. Report the
route decision, converted/skipped/failed counts, quality conclusion when
applicable, and concrete error reasons.

## Convert

```powershell
python scripts/convert_documents.py `
  --input "C:\path\to\input" `
  --output "C:\path\to\markdown-output" `
  --profile general `
  --pdf-engine auto
```

For research PDFs:

```powershell
python scripts/convert_documents.py `
  --input "C:\path\to\papers" `
  --output "C:\path\to\paper-markdown" `
  --profile research `
  --magic-pdf "magic-pdf.exe" `
  --mineru-config "C:\path\to\magic-pdf.json" `
  --yolo-config-dir "C:\path\to\runtime-config" `
  --mode auto
```

The converter:

- accepts one file or recursively scans a directory;
- never modifies input files;
- skips completed outputs unless `--overwrite` is passed;
- writes `document.md`, `conversion.json`, and a batch JSONL log;
- preserves MinerU assets under each document's `artifacts/` directory;
- stages MinerU inputs under the output root to reduce Windows path-length failures;
- runs MarkItDown in a subprocess so its PDF dependencies cannot replace
  MinerU's incompatible `pdfminer.six` version.

MinerU 1.x commonly requires `MINERU_TOOLS_CONFIG_JSON`. Pass it with
`--mineru-config` or set the environment variable before running. Use
`--yolo-config-dir` when the local model stack needs a writable YOLO runtime
configuration directory.

For an uninstalled project checkout, pass the interpreter explicitly:

```powershell
--markitdown-python "E:\path\to\markitdown-venv\Scripts\python.exe"
```

## Diagnose

Use the diagnostic entrypoint before changing dependencies or scripts:

```powershell
python scripts/diagnose_conversion.py `
  --input "C:\path\to\document.pdf" `
  --profile research `
  --pdf-engine auto
```

Add `--run` to execute a visible single-file conversion.

## Validate

- For ordinary documents, confirm headings, links, tables, and file metadata are readable.
- For images without local OCR, ExifTool, or a multimodal model, accept only
  the explicit format/dimensions placeholder; do not infer image contents.
- For scientific PDFs, read `references/quality-checklist.md` before accepting the output.
- If only a small region is damaged, use `references/repair-prompt.md`; repair locally and never reconstruct missing content by guessing.
- For large batches, inspect at least 5% and bias sampling toward scans, two-column layouts, equations, tables, warnings, and missing assets.

## Safety

- Do not use output directories that contain source documents.
- Do not overwrite existing outputs unless the user explicitly requests it.
- Do not delete source documents or unrelated output trees.
- Treat missing sections, unreadable formulas, and malformed tables as extraction failures, not permission to invent content.
