# 项目需求

## 功能需求

1. 支持 PDF、DOCX、PPTX、XLSX、HTML、CSV、JSON、XML、图片和 ZIP。
2. 支持文件/目录输入、递归发现、默认跳过和显式覆盖。
3. `general` PDF 默认 MarkItDown，`research` PDF 默认 MinerU。
4. `--pdf-engine` 支持 `auto`、`markitdown`、`mineru`。
5. 每个输入输出 `document.md`、`conversion.json` 和可选附件。
6. 批次写入 UTF-8 JSONL 日志。
7. 支持本机运行配置和命令行路径覆盖。
8. 提供单文件诊断入口。
9. 提供普通转换、科研转换、转换诊断、质量检查和局部修复五类提示词模板。

## 非功能需求

- Windows / Python 3.12。
- 中文路径和长路径安全。
- 输入只读，输出可追踪、可复核、可回滚。
- MarkItDown 与 MinerU 环境严格隔离。
- 图片无 OCR/模型时不得推断内容。
- 提示词模板采用按需加载，不扩大 `SKILL.md` 的常驻上下文。

## 运行环境

| 能力 | 环境 | 关键版本 |
|---|---|---|
| 控制器与 MinerU | `D:\Anaconda3` | Magic-PDF 1.3.12 / pdfminer.six 20250506 |
| MarkItDown | `02_src/runtime/markitdown-venv` | MarkItDown 0.1.5 / pdfminer.six 20260107 |

## 硬性约束

- 不修改 `paper`、`paper_md`、`letter_md`。
- 不写入密钥、Token 或隐私信息。
- 安装副本必须与项目主源码哈希一致。
- 机器专属 `runtime.local.json` 不进入通用 ZIP，也不参与源码哈希比较。

## 验收标准

- 8 个单元测试通过。
- 10 种 MarkItDown 格式真实测试通过。
- 共享环境恢复后 MinerU 真实科研 PDF 通过。
- 安装副本普通/科研两条链路通过。
- 旧 Skill 删除，新 Skill 唯一存在。
- 三个受保护目录最终完整性比较为一致。
