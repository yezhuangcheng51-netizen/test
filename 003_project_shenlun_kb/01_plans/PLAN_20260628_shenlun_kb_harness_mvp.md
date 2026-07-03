# Harness 智能体版人民日报申论知识库 MVP 实施计划

## 目标

在 `003_project_shenlun_kb` 中实现一个不部署本地模型的 Python Harness 智能体，使用 DeepSeek API 和阿里云百炼 API 进行申论素材知识库建设。

## 范围

1. 创建标准项目结构和文档。
2. 编写 Harness 核心：配置、策略、注册表、状态机、模型路由、SQLite 存储。
3. 编写项目本地 skill：人民日报采集、Markdown 转换适配、DeepSeek 抽取、百炼 embedding、混合检索、Obsidian 导出、反馈演进。
4. 编写 CLI：`init`、`ingest`、`run`、`search`、`compose`、`feedback`、`evolve`、`reindex`、`doctor`。
5. 采用 mock API 单元测试，不真实调用外部模型。

## 非范围

- 不部署任何本地模型。
- 不安装 PyTorch、CUDA、Ollama、vLLM、sentence-transformers。
- 不生成完整申论文章。
- 不自动绕过验证码、登录或风控。

## 验证

运行：

```powershell
python -m unittest discover -s 04_tests/test_cases -p "test_*.py" -v
```

通过标准：全部测试通过，且测试覆盖云端 API mock、SQLite、证据校验、向量缓存、混合检索、Obsidian 导出、反馈审批和 CLI help。
