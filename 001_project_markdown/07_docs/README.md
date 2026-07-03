# Markdown 文档转换 Skill

本项目维护 `document-to-markdown` 的唯一主源码、双运行时、测试、旧 Skill
快照和最终交付包。

## 目录

- Skill 主源码：`02_src/modules/document-to-markdown/`
- MarkItDown venv：`02_src/runtime/markitdown-venv/`
- 离线 wheelhouse：`02_src/runtime/wheelhouse/`
- 锁定依赖：`02_src/configs/requirements.lock.txt`
- 测试：`04_tests/`
- 交付包：`05_outputs/deliverables/`
- 旧 Skill 快照：`99_archive/20260621_research-paper-digitization_snapshot/`

## 环境原则

MarkItDown 与 Magic-PDF 禁止安装在同一 Python 环境：

- MarkItDown 0.1.5 使用项目 venv。
- Magic-PDF 1.3.12 使用共享 Anaconda 环境。

原因是两者要求的 `pdfminer.six` 版本互不兼容。

## 重建 MarkItDown 环境

无需联网：

```powershell
python 02_src/scripts/setup_markitdown_runtime.py
```

## 项目源码运行

```powershell
python 02_src/modules/document-to-markdown/scripts/convert_documents.py `
  --input "C:\path\to\input" `
  --output "C:\path\to\output" `
  --profile general `
  --markitdown-python "E:\CodexWorkspace\001_project_markdown\02_src\runtime\markitdown-venv\Scripts\python.exe"
```

科研 PDF：

```powershell
python 02_src/modules/document-to-markdown/scripts/convert_documents.py `
  --input "C:\path\to\papers" `
  --output "C:\path\to\output" `
  --profile research `
  --magic-pdf "D:\Anaconda3\Scripts\magic-pdf.exe" `
  --mineru-config "C:\Users\96961\Documents\New project\converted_markdown\magic-pdf.full.json" `
  --yolo-config-dir "C:\Users\96961\Documents\New project\converted_markdown\runtime-config"
```

## 已安装 Skill

安装目录中的 `runtime.local.json` 已记录两套运行时。正常使用安装副本时无需重复传递路径：

```powershell
python C:\Users\96961\.codex\skills\document-to-markdown\scripts\convert_documents.py `
  --input "C:\path\to\input" `
  --output "C:\path\to\output" `
  --profile general
```

## 测试

```powershell
python -m unittest discover -s 04_tests/test_cases -p "test_*.py" -v
python C:\Users\96961\.codex\skills\.system\skill-creator\scripts\quick_validate.py 02_src/modules/document-to-markdown
```

最终验证结果见 `04_tests/test_reports/20260621_validation_report.md`。
