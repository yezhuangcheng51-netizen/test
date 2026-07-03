# Routing and Output

## Converter selection

| Input | Default converter | Reason |
|---|---|---|
| PDF with `general` profile | MarkItDown | Fast, lightweight general extraction |
| PDF with `research` profile | MinerU/Magic-PDF | Better layout, equation, table, and caption preservation |
| DOCX, PPTX, XLSX | MarkItDown | Native format support |
| HTML, CSV, JSON, XML | MarkItDown | Structured text conversion |
| Images | MarkItDown | Metadata and available local extraction |
| ZIP | MarkItDown | Archive traversal support |

Explicit `--pdf-engine` values override the profile only for PDF files.

## Runtime isolation

MarkItDown 0.1.5 PDF support requires `pdfminer.six>=20251230`, while
Magic-PDF 1.3.12 requires `pdfminer.six==20250506`. They cannot share one
Python environment.

- `markitdown_python` points to the project-owned MarkItDown venv.
- `magic_pdf` points to the existing Magic-PDF executable.
- `runtime.local.json` is machine-specific and generated during installation.
- CLI arguments take precedence over `runtime.local.json`.

## Output layout

For input `source/subdir/report.docx`, output is:

```text
output/
├─ conversion-log.jsonl
└─ subdir/
   └─ report.docx/
      ├─ document.md
      ├─ conversion.json
      └─ artifacts/
```

`conversion.json` records:

- source path and SHA-256;
- source size and modification time;
- selected converter and installed version;
- profile and PDF-engine request;
- start/end timestamps and elapsed seconds;
- command stdout/stderr for MinerU;
- final status and error details;
- the exact Python executable used by the MarkItDown worker.

## Windows path handling

MinerU input is copied to `<output>/.staging/<sha256-prefix>/source.pdf`. The generated parser tree remains under the document's `artifacts/mineru/` directory. This avoids dependence on long or non-ASCII source names while preserving the original source path and hash in metadata.

For MinerU/Magic-PDF 1.x, pass the model configuration with
`--mineru-config`. The wrapper maps it to `MINERU_TOOLS_CONFIG_JSON`. If
required, `--yolo-config-dir` maps to `YOLO_CONFIG_DIR`.

Do not trust the process return code alone: some Magic-PDF failures emit a
traceback but still return `0`. A MinerU run succeeds only when a Markdown file
is actually produced.

Images can legitimately produce no text when no OCR, ExifTool, or multimodal
model is configured. In that case the worker returns only source filename,
format, dimensions, and an explicit no-inference notice.

## Exit codes

- `0`: all requested files converted or skipped.
- `1`: one or more files failed.
- `2`: invalid arguments, missing input, unsafe output placement, or no supported input.
