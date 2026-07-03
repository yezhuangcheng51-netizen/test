# 项目需求

## 功能需求

1. 支持导入人民日报/人民网文章 URL。
2. 支持白名单栏目同步入口，首版以手动 URL 为主。
3. 保存原始 HTML、清洗 HTML、Markdown、元数据和内容哈希。
4. 调用现有 Markdown 转换 skill。
5. 调用 DeepSeek API 抽取观点、论据、金句、案例和主题标签。
6. 调用阿里云百炼 API 生成 embedding，并缓存同文本向量。
7. 使用 SQLite FTS5 和向量相似度提供混合检索。
8. 导出 Obsidian 原文笔记、素材卡、主题地图和写作工作台。
9. 记录用户反馈，生成待审批规则提案。
10. 提供 CLI：`init`、`ingest`、`run`、`search`、`compose`、`feedback`、`evolve`、`reindex`、`doctor`。

## 非功能需求

- Windows / Python 标准库优先。
- 所有文件使用 UTF-8。
- API Key 不入库、不入日志。
- 外部 API 调用必须支持超时、重试和 mock 测试。
- 原始快照只写一次，禁止覆盖。

## 输入文件

- 人民日报/人民网文章 URL
- 申论题目 Markdown
- 人工反馈记录

## 输出文件

- SQLite 数据库
- Markdown 原文和素材卡
- Obsidian Vault
- 运行日志和测试报告

## 运行环境

- Python 3.12 或兼容版本
- `DEEPSEEK_API_KEY`
- `DASHSCOPE_API_KEY`
- 已存在 `001_project_markdown`

## 硬性约束

- 不使用本地 AI 模型。
- 不安装 PyTorch、CUDA、Ollama、vLLM、sentence-transformers。
- 不生成完整申论文章。
- 不绕过验证码、登录或风控。

## 验收标准

- 单元测试通过。
- `doctor` 能在无 API Key 时给出明确诊断。
- Mock API 覆盖抽取、embedding、缓存、错误和断点恢复。
- 正式素材必须可追溯到原文证据。
