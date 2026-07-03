# Prompt Patterns

Use these templates when the user wants a copyable request, when their intent
must be translated into converter parameters, or when a conversion result needs
a structured review. Replace angle-bracket placeholders with actual values.

## Shared fields

Every conversion request should resolve these fields before execution:

- Input: file or directory.
- Output: a separate output directory.
- Document type: ordinary document or research literature.
- Task: convert, diagnose, quality-check, or locally repair.
- PDF converter: auto, MarkItDown, or MinerU.
- Overwrite: no by default; yes only when explicitly requested.
- Special requirements: formulas, tables, figures, Chinese paths, batch scope,
  or other verifiable constraints.

For conversion or diagnosis, report the selected route and why it was selected.
For executed batches, report converted, skipped, and failed counts. For reviews,
report the quality conclusion and evidence. For failures, report the error and
the next safe diagnostic step.

## Ordinary document conversion

```text
使用 $document-to-markdown。

输入：<文件或目录>
输出：<独立输出目录>
文档类型：普通文档
任务：转换
PDF 转换器：auto
覆盖已有结果：否
特殊要求：<例如保留标题、链接和表格；没有则写“无”>

不要修改输入文件。执行前说明路由决策；完成后报告转换、跳过和失败数量，
并列出失败原因。默认不得使用 --overwrite。
```

Map this request to `--profile general --pdf-engine auto`.

## Research literature conversion

```text
使用 $document-to-markdown。

输入：<科研 PDF 文件或目录>
输出：<独立输出目录>
文档类型：科研论文
任务：转换并进行科研 PDF 质量检查
PDF 转换器：auto
覆盖已有结果：否
特殊要求：检查双栏阅读顺序、公式、表格、图注和参考文献

不要修改输入文件，不要猜测缺失内容。PDF 使用 research profile。
完成后报告路由决策、转换/跳过/失败数量和质量结论。
```

Map this request to `--profile research --pdf-engine auto`, then apply
`quality-checklist.md`.

## Conversion diagnosis

```text
使用 $document-to-markdown 诊断转换问题。

输入：<单个文件>
输出：<仅在需要 --run 时填写独立输出目录>
文档类型：<普通文档或科研论文>
任务：诊断
PDF 转换器：auto
覆盖已有结果：否
特殊要求：检查运行时、转换器路由、配置文件、路径长度和依赖版本

先运行诊断入口，不要修改依赖或输入文件。除非明确要求执行转换，否则不要添加
--run。返回选定路由、环境检查结果、错误原因和下一步安全操作。
```

Map the document type to `--profile general` or `--profile research` and use
`scripts/diagnose_conversion.py`.

## Quality review

```text
使用 $document-to-markdown 检查现有 Markdown 的转换质量。

输入：<原文件及对应 Markdown>
输出：<质量检查报告位置或“仅在对话中报告”>
文档类型：<普通文档或科研论文>
任务：质量检查
PDF 转换器：<已知转换器或 unknown>
覆盖已有结果：否
特殊要求：<重点检查项>

只根据原文件和转换结果给出结论。科研 PDF 按质量清单检查正文完整性、阅读顺序、
公式、图注和表格。区分“通过”“需局部修复”“应重新转换”，并给出直接证据。
```

For scientific PDFs, read `quality-checklist.md`. Do not run a new conversion
unless the user requests it.

## Local repair

```text
使用 $document-to-markdown 对一个局部损坏区域进行修复。

输入：<损坏 Markdown 片段>
输出：<修复后的 Markdown 片段>
文档类型：<普通文档或科研论文>
任务：局部修复
PDF 转换器：不适用
覆盖已有结果：否
特殊要求：只修复 <明确范围>

直接证据：
<原文文本、PDF 截图转录或页面裁剪证据>

只能使用直接证据修复 OCR 噪声、段落、Markdown 表格或 LaTeX。不得新增事实、
数字、公式或引用；无法辨认的内容保留 [解析缺失]。只返回局部修复结果。
```

Use `repair-prompt.md`. Refuse to reconstruct the damaged region when direct
source evidence is absent.

## Safety rules

- Never modify or delete source documents.
- Never place output inside a source directory.
- Never overwrite existing results unless explicitly requested.
- Never infer missing text, formulas, citations, table cells, or image content.
- Treat missing evidence as a diagnostic or extraction failure, not permission
  to complete the content.
