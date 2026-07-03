# 2026-06-21 最终验证报告

## 总结

`document-to-markdown` 已采用双运行时架构安装并通过真实转换。旧
`research-paper-digitization` 已在快照验证后删除。

## 自动验证

| 验证项 | 结果 |
|---|---|
| Python 项目源码编译 | 13 个文件通过，排除 venv 第三方源码 |
| 单元测试 | 8/8 通过 |
| Skill Creator 结构验证 | 主源码、安装副本、v02 解压包均通过 |
| 主源码/安装副本一致性 | 10 个文件 SHA-256 完全一致，忽略 `runtime.local.json` |
| 主源码/v02 包一致性 | 10 个文件 SHA-256 完全一致 |
| MarkItDown venv `pip check` | 无冲突 |
| 共享 Anaconda `pip check` | 本任务引入的冲突已消失，仅保留任务前既有两项 |

## MarkItDown 真实测试

以下 10 种格式全部成功：

- CSV
- DOCX
- HTML
- JSON
- PDF
- PNG
- PPTX
- XLSX
- XML
- ZIP

全部转换元数据均记录：

- `selected_engine=markitdown`
- `markitdown_version=0.1.5`
- `worker_python=E:\CodexWorkspace\001_project_markdown\02_src\runtime\markitdown-venv\Scripts\python.exe`

PNG 未配置 OCR、ExifTool 或多模态模型时，仅输出格式、尺寸和“不推断内容”说明。

## 行为测试

| 场景 | 结果 |
|---|---|
| 中文路径 `测试文档.html` | 成功 |
| 已有结果默认跳过 | 成功，状态 `skipped` |
| `--overwrite` | 成功重新生成 |
| 普通 PDF 自动路由 | MarkItDown |
| 科研 PDF 自动路由 | MinerU |

## MinerU 真实测试

- Magic-PDF：1.3.12
- `pdfminer.six`：20250506
- 输入：受保护 `paper` 中最小的 5 页科研 PDF
- 输出 Markdown：37,232 字节
- 状态：成功
- 长路径：使用稳定哈希短目录

恢复共享环境后和安装副本中各执行一次，均成功。

## 安装与替换

- 新 Skill：`C:\Users\96961\.codex\skills\document-to-markdown`
- 运行配置：安装目录内 `runtime.local.json`
- 旧 Skill：已删除
- 旧 Skill 快照：`99_archive/20260621_research-paper-digitization_snapshot/`

## 数据保护

| 目录 | 文件数 | 字节数 |
|---|---:|---:|
| `paper` | 63 | 117,304,633 |
| `paper_md` | 1,116 | 730,569,822 |
| `letter_md` | 743 | 448,562,446 |

最终清单与任务开始前清单在相对路径、大小、修改时间和 SHA-256 上完全一致。

## 交付包

- 文件：`document-to-markdown_20260621_v02.zip`
- 文件数：10
- SHA-256：`A856361E685C9AC350C7AB0EBAC72859D3AB46F3D51E37436B41615A785AD7C1`
