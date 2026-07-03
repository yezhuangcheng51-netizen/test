# 项目简报

## 项目名称

Harness 智能体版人民日报申论知识库

## 项目编号

003

## 项目背景

用户需要围绕人民日报公开文章积累申论素材，形成可检索、可复用、可反馈演进的个人知识库。

## 核心目标

以自研 Python Harness 智能体为主控，调用项目本地自主 skill、DeepSeek API 和阿里云百炼 API，生成 Obsidian 申论知识库。

## 最终交付物

- Harness 智能体核心代码
- 项目本地 skill 集合
- SQLite 知识库与向量缓存
- Obsidian Vault 输出
- CLI 工具 `shenlun`
- 测试报告和使用文档

## 技术路线

- 网页采集和正文清洗：`people-daily-ingest`
- Markdown 转换：复用 `001_project_markdown` 的 `document-to-markdown`
- 抽取与提纲：DeepSeek API
- Embedding：阿里云百炼 `text-embedding-v4`
- 存储：SQLite + FTS5 + JSON 向量缓存
- 输出：Obsidian Markdown

## 关键约束

- 不部署任何本地模型。
- 不安装本地模型推理栈。
- 不绕过网站访问限制。
- 所有素材必须可追溯到证据段落。

## 当前进度

开始实现 MVP。

## 下一步任务

完成 Harness、project skills、CLI、测试和文档。
