# 项目记忆

## 1. 项目基本信息

| 字段 | 内容 |
|---|---|
| 项目编号 | 003 |
| 项目文件夹 | `E:\CodexWorkspace\003_project_shenlun_kb` |
| 项目类型 | Python Harness / 个人知识库 |
| 当前状态 | MVP 核心已实现，待真实 API 小样本验证 |
| 最后更新 | 2026-06-28 |

## 2. 稳定技术结论

1. 本项目不部署任何本地模型。
2. 生成式与结构化任务使用 DeepSeek API。
3. Embedding 使用阿里云百炼 `text-embedding-v4` API。
4. 本地只保存网页快照、Markdown、SQLite、向量缓存和 Obsidian 文件。
5. Harness 通过项目本地 skill 编排工作，不写成单一大脚本。
6. 所有正式素材必须保留来源 URL、原文 ID 和证据段落。
7. Windows 下 SQLite 测试连接必须显式关闭，不能只依赖连接上下文管理器。
8. CLI 中文输出必须显式配置 UTF-8。
9. DeepSeek 抽取返回结构必须在 skill 边界标准化：兼容 `{"materials": [...]}` 和顶层 `[...]`，非法结构直接报明确错误。

## 3. 运行方式

```powershell
python 02_src/scripts/shenlun.py doctor
python 02_src/scripts/shenlun.py init
python 02_src/scripts/shenlun.py ingest --url "https://opinion.people.com.cn/..."
python 02_src/scripts/shenlun.py run --resume
```

## 4. 测试方式

```powershell
python -m unittest discover -s 04_tests/test_cases -p "test_*.py" -v
```

## 5. 已验证结果

- 单元测试：10/10 通过。
- 项目本地 skill 验证：7/7 通过。
- CLI help：通过。
- CLI doctor：通过路径和本地模型禁用诊断；API Key 当前未配置。
- Python 编译检查：通过。

## 6. 自动爬取结论

1. `shenlun sync` 是自动发现入口，默认从 `crawl_seed_urls` 中的栏目页发现文章。
2. `sync --dry-run` 只打印候选 URL，不写库、不调用 DeepSeek 或百炼。
3. `sync --no-run` 只发现并导入文章，不执行抽取、embedding、索引和导出。
4. 默认 `sync` 会在导入后调用现有 Harness workflow，继续处理到 Obsidian。
5. 自动发现不做全站递归，不默认翻页，不绕过验证码、登录或风控。
6. seed 页抓取失败不应中断整个 sync；记录 `seed_error` 后继续后续 seed。
7. 风险检测不能使用泛化 `verify` 单词，否则会误杀正常栏目页。

## 7. 原文清洗结论

1. 人民网 HTML 不能全页取文本，否则会把脚本、样式、导航和页脚写入原文库。
2. `people-daily-ingest` 采用段落级正文提取：跳过非正文标签，只保留有效 `<p>` 段落。
3. Obsidian 原文导出时，如果 `article.markdown` 已包含一级标题，不再重复写标题。
4. 已用 raw HTML 快照重清洗并重导出当前 4 篇文章；修复前数据库备份在 `99_archive/20260628_before_article_cleaning_shenlun_kb.sqlite3`。

## 8. 桌面 GUI 与定时采集结论

1. GUI 入口使用 `02_src/scripts/shenlun_desktop.py`，避免与 `02_src/modules/shenlun_gui/` 包名冲突。
2. GUI 技术栈采用 PySide6，当前 Windows/Anaconda 环境固定 `PySide6==6.7.3`。
3. GUI 只复用现有 Harness、SQLite、Obsidian 导出和云端 API，不引入任何本地模型栈。
4. API Key 通过 `keyring` 保存到 Windows Credential Manager，service name 为 `shenlun-kb`；配置文件不保存密钥。
5. 定时采集采用 GUI 内部 `QTimer` 检查“启用 + 到点 + 当天未执行 + 当前无任务运行”，GUI 关闭后定时任务停止。
6. GUI 配置 `gui_config.json` 只保存定时开关、每日时间、每次数量和最近执行日期。
7. PyInstaller 输出目录为 `05_outputs/deliverables/gui_dist/ShenlunKB/`，入口为 `ShenlunKB.exe`。
8. Inno Setup 脚本为 `02_src/packaging/shenlun_kb.iss`；当前机器需要安装 Inno Setup 6 后才能生成安装包。
