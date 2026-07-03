# 用户指南

## 推荐提示词格式

```text
使用 $document-to-markdown。

输入：<文件或目录>
输出：<独立输出目录>
文档类型：普通文档 / 科研论文
任务：转换 / 诊断 / 质量检查 / 局部修复
PDF 转换器：auto / markitdown / mineru
覆盖已有结果：否
特殊要求：<公式、表格、图注、中文路径等；没有则写“无”>
```

默认不覆盖已有结果。只有明确填写“覆盖已有结果：是”时，才允许使用
`--overwrite`。

## 普通文档转换提示词

```text
使用 $document-to-markdown。

输入：C:\docs
输出：C:\docs_md
文档类型：普通文档
任务：转换
PDF 转换器：auto
覆盖已有结果：否
特殊要求：保留标题、链接和表格

不要修改输入文件。执行前说明路由决策；完成后报告转换、跳过和失败数量，
并列出失败原因。
```

对应参数：`--profile general --pdf-engine auto`。

## 科研论文转换提示词

```text
使用 $document-to-markdown。

输入：C:\papers
输出：C:\papers_md
文档类型：科研论文
任务：转换并进行科研 PDF 质量检查
PDF 转换器：auto
覆盖已有结果：否
特殊要求：检查双栏阅读顺序、公式、表格、图注和参考文献

不要修改输入文件，不要猜测缺失内容。完成后报告路由决策、转换/跳过/失败数量
和质量结论。
```

对应参数：`--profile research --pdf-engine auto`。

## 转换诊断提示词

```text
使用 $document-to-markdown 诊断转换问题。

输入：C:\docs\problem.pdf
输出：仅在需要执行单文件转换时填写
文档类型：科研论文
任务：诊断
PDF 转换器：auto
覆盖已有结果：否
特殊要求：检查运行时、转换器路由、配置文件、路径长度和依赖版本

先运行诊断入口，不要修改依赖或输入文件。除非我明确要求执行转换，否则不要
添加 --run。返回环境检查结果、错误原因和下一步安全操作。
```

该提示词使用 `scripts/diagnose_conversion.py`。

## 质量检查提示词

```text
使用 $document-to-markdown 检查现有 Markdown 的转换质量。

输入：<原文件及对应 Markdown>
输出：仅在对话中报告
文档类型：科研论文
任务：质量检查
PDF 转换器：<已知转换器或 unknown>
覆盖已有结果：否
特殊要求：检查正文完整性、阅读顺序、公式、图注和表格

只根据原文件和转换结果给出结论。区分“通过”“需局部修复”“应重新转换”，
并给出直接证据。
```

科研 PDF 按 `references/quality-checklist.md` 检查。

## 局部修复提示词

```text
使用 $document-to-markdown 对一个局部损坏区域进行修复。

输入：<损坏 Markdown 片段>
输出：<修复后的 Markdown 片段>
文档类型：科研论文
任务：局部修复
PDF 转换器：不适用
覆盖已有结果：否
特殊要求：只修复指定段落或公式

直接证据：
<原文文本、PDF 截图转录或页面裁剪证据>

不得新增证据中不存在的事实、数字、公式或引用。无法辨认的内容保留
[解析缺失]，只返回局部修复结果。
```

没有直接源证据时不得执行内容重建。

## 普通文档

使用 `--profile general`。PDF、Word、PowerPoint、Excel、HTML、CSV、JSON、XML、
图片和 ZIP 由 MarkItDown 专用 venv 处理。

## 科研论文

使用 `--profile research`。PDF 自动选择 MinerU，其他格式仍由 MarkItDown 处理。

## 强制选择 PDF 转换器

```powershell
--pdf-engine markitdown
--pdf-engine mineru
```

## 运行时覆盖

安装副本默认读取 `runtime.local.json`。需要临时覆盖时使用：

```powershell
--markitdown-python <python.exe>
--magic-pdf <magic-pdf.exe>
--mineru-config <magic-pdf.json>
--yolo-config-dir <runtime-config>
```

命令行值优先于本机配置。

## 输出

每个输入生成：

```text
<文件名>/
├─ document.md
├─ conversion.json
└─ artifacts/
```

批次根目录包含 `conversion-log.jsonl`。默认跳过已有输出；仅在明确需要时使用
`--overwrite`。

## 图片说明

未配置 OCR、ExifTool 或多模态模型时，图片只输出文件名、格式和像素尺寸，并明确
标注未推断图片内容。
