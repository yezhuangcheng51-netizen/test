# Scientific PDF Quality Checklist

Approve parsed Markdown only when all core gates pass.

## Core gates

1. Main body text is complete and readable.
2. Reading order matches the source, especially for two-column layouts.
3. Equations remain machine-readable and preserve subscripts, superscripts, braces, and alignment.
4. Figure captions remain associated with the correct figures.
5. Table cells, signs, decimals, rows, and columns remain traceable to the PDF.

## Inspect first

- Cross-page paragraph continuity.
- Headers and footers mixed into body text.
- References with dense punctuation and small fonts.
- Display equations, matrices, and aligned expressions.
- Tables with merged headers or multi-line cells.

## Failure patterns

### Two-column crossover

Reject output when columns interleave, captions appear inside unrelated paragraphs, or sentence order becomes impossible.

### OCR damage

Re-run with OCR-aware settings when symbols, author names, punctuation, or scientific terms are systematically corrupted.

### Formula corruption

Repair the local equation block or use formula-specific OCR. Do not rewrite surrounding scientific claims.

### Table degradation

Verify against the source page or crop. Treat table restoration separately from paragraph cleanup.

## Batch sampling

Inspect at least 5% of a large batch, biased toward:

- scanned PDFs;
- two-column papers;
- equation-heavy papers;
- table-heavy papers;
- files with warnings, empty output, or missing assets.
