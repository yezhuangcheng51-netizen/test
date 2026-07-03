# 项目 Codex 规则

## 项目名称

Markdown 文档转换 Skill

## 项目目标

构建并维护 `document-to-markdown` Skill：使用 MarkItDown 转换常用文档，使用 MinerU 转换科研 PDF，并确保转换过程可追踪、可验证、可回滚。

## 项目目录规则

本项目所有源码、测试、文档、快照、报告和交付物必须位于 `E:\CodexWorkspace\001_project_markdown`。

## 受保护路径

以下目录只允许读取和完整性校验，禁止移动、覆盖、改名或删除：

- `C:\Users\96961\Desktop\paper`
- `C:\Users\96961\Desktop\paper_md`
- `C:\Users\96961\Desktop\letter_md`

## 关键目录

- `00_context/`：需求、项目记忆和参考资料
- `01_plans/`：当前任务、完整计划和技术决策
- `02_src/modules/document-to-markdown/`：Skill 唯一主源码
- `02_src/scripts/`：项目维护、完整性校验和打包脚本
- `04_tests/`：测试代码和报告
- `05_outputs/deliverables/`：最终 Skill 压缩包
- `06_logs/`：任务、踩坑和调试记录
- `99_archive/`：旧 Skill 可回滚快照

## 运行命令

```powershell
python 02_src/modules/document-to-markdown/scripts/convert_documents.py --help
```

MarkItDown 必须使用 `02_src/runtime/markitdown-venv/`，禁止重新安装到共享 Anaconda 环境。

## 测试命令

```powershell
python -m unittest discover -s 04_tests/test_cases -p "test_*.py"
python C:\Users\96961\.codex\skills\.system\skill-creator\scripts\quick_validate.py 02_src/modules/document-to-markdown
```

## 禁止事项

1. 禁止修改三个受保护目录。
2. 禁止在新 Skill 验证通过前删除旧 Skill。
3. 禁止把安装目录当作主源码；项目目录内版本是唯一主源码。
4. 禁止覆盖原始输入；转换结果必须进入独立输出目录。
5. 禁止未经绝对路径校验执行递归删除。
6. 禁止让 MarkItDown 与 Magic-PDF 共用同一 Python 环境。

## 完成标准

1. 新 Skill 结构和脚本通过验证。
2. MarkItDown 与 MinerU 路由均有测试证据。
3. 新 Skill 已安装且与项目主源码一致。
4. 旧 Skill 已制作快照后删除。
5. 三个受保护目录操作前后完整性清单一致。
6. 项目与全局日志完成更新。
