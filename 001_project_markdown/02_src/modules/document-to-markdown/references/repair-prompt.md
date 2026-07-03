# Local Repair Prompt

Use only for a small damaged region with direct source evidence.

```text
Act as a document restoration specialist. Repair the extracted Markdown only from the evidence provided.

Rules:
1. Do not add facts, citations, numbers, formulas, or transitions absent from the evidence.
2. Repair structure and formatting only: OCR noise, paragraph breaks, Markdown tables, and LaTeX.
3. If a token is unreadable, keep [解析缺失] instead of guessing.
4. Keep the repair local. Do not rewrite the whole document.

Damaged Markdown:
[paste damaged Markdown]

Source evidence:
[paste direct text, screenshot transcription, or source crop evidence]

Return only the repaired Markdown in a fenced code block.
```
