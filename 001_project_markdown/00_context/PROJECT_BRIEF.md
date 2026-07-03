# 项目简报

## 项目名称

Markdown 文档转换 Skill

## 项目编号

001

## 项目背景

原 `research-paper-digitization` 仅覆盖科研 PDF。项目将 Microsoft MarkItDown
的通用文档能力与 MinerU 科研 PDF 能力整合为统一 Skill。

## 核心目标

通过 `document-to-markdown` 根据格式和任务意图自动路由转换器，同时保持输入
只读、输出可追踪、运行环境隔离。

## 最终交付物

- 项目内 Skill 唯一主源码
- MarkItDown 专用 venv 和离线 wheelhouse
- 已安装的新 Skill
- 旧 Skill 可回滚快照
- v02 ZIP 交付包
- 完整测试与数据保护报告

## 技术路线

- 通用文档和普通 PDF：MarkItDown venv
- 科研、双栏、公式密集 PDF：共享环境 MinerU/Magic-PDF
- 主控制器通过子进程隔离两个不兼容的 `pdfminer.six` 版本
- JSON/JSONL 元数据记录输入哈希、运行时、版本、命令和输出哈希

## 关键约束

- 三个桌面目录只读保护。
- 项目目录内版本是唯一主源码。
- MarkItDown 禁止安装到 MinerU 的共享环境。
- 旧 Skill 只有在新安装副本两条真实链路通过后才能删除。

## 当前进度

项目实现、测试、安装、替换、数据保护校验和交付均已完成。

## 下一步任务

后续按真实使用反馈迭代格式质量，不改变双运行时隔离原则。
