# 方法说明

## Harness 分层

- `shenlun_harness`：状态机、配置、策略、存储、模型路由和工具注册。
- `project_skills`：项目本地自主 skill，每个 skill 只做一个职责。
- `02_src/scripts/shenlun.py`：CLI 编排入口。

## 云端模型边界

本项目禁止本地模型推理。DeepSeek 与百炼调用通过 `ModelRouter` 封装，测试中使用 fake transport 或 fake router。

## 证据约束

DeepSeek 抽取的素材只有在 `evidence` 能在原文 Markdown 或段落中定位时，才允许进入正式素材库。

## 检索

混合检索由 SQLite FTS5 和向量余弦相似度组成，通过 Reciprocal Rank Fusion 合并。
