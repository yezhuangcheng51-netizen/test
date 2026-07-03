# 项目 Codex 规则

## 项目名称

Harness 智能体版人民日报申论知识库

## 项目目标

构建一个不部署本地模型、完全通过国产云端 API 调用模型能力的申论素材知识库 Harness 智能体。

## 项目目录规则

本项目所有源码、测试、配置、数据、输出、报告和日志必须位于 `E:\CodexWorkspace\003_project_shenlun_kb`。

## 模型与依赖规则

1. 禁止安装或依赖本地 AI 模型运行栈：PyTorch、CUDA、Ollama、vLLM、sentence-transformers。
2. DeepSeek 只通过 API 用于抽取、分类、提纲组装和规则评审。
3. 阿里云百炼 `text-embedding-v4` 只通过 API 用于 embedding。
4. API Key 只能来自环境变量或本机未提交配置，不得写入项目文件。
5. 单元测试不得真实调用外部模型 API，必须使用 mock/fake transport。

## 关键目录

- `00_context/`：项目背景、需求和项目记忆
- `01_plans/`：计划和决策
- `02_src/modules/shenlun_harness/`：Harness 智能体核心
- `02_src/modules/project_skills/`：项目本地自主 skill
- `02_src/scripts/`：CLI 入口脚本
- `03_data/raw/`：网页原始快照，只读留存
- `03_data/processed/`：SQLite、Markdown、向量缓存和中间产物
- `04_tests/`：测试用例和测试报告
- `05_outputs/deliverables/`：Obsidian 知识库交付目录
- `06_logs/`：任务日志、踩坑日志、调试记录
- `07_docs/`：用户文档和方法说明

## 运行命令

```powershell
python 02_src/scripts/shenlun.py --help
```

## 测试命令

```powershell
python -m unittest discover -s 04_tests/test_cases -p "test_*.py" -v
```

## 禁止事项

1. 禁止绕过登录、验证码、风控或网站访问限制。
2. 禁止覆盖原始网页快照。
3. 禁止把输出放到项目目录外。
4. 禁止把完整生成文章作为首版功能；`compose` 只生成提纲和素材组合。
5. 禁止未经人工批准自动修改正式提示词、分类词表或规则版本。

## 完成标准

1. Harness 状态机、工具注册、存储、API 路由、检索、导出和反馈闭环均有测试。
2. 所有正式素材带来源 URL、原文 ID、证据段落、主题标签、素材类型、生成模型和审核状态。
3. `doctor` 能检查 API Key、SQLite、Markdown Skill 路径和禁用本地模型依赖。
4. 已更新 `06_logs/TASK_LOG.md`。
5. 如有踩坑，已更新 `06_logs/PITFALL_LOG.md`。
