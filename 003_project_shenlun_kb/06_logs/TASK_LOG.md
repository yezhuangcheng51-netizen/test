# 任务日志

## 2026-06-28

**任务目标：** 实现 Harness 智能体版人民日报申论知识库 MVP。  
**完成内容：**  
- 创建 `003_project_shenlun_kb` 标准项目结构和基础文档。  
- 实现 `shenlun_harness` 核心：配置、策略、工具注册、状态机、云 API 路由、SQLite 存储。  
- 实现项目本地 skill：人民日报采集、Markdown 转换适配、DeepSeek 抽取、百炼 embedding、混合检索、Obsidian 导出、反馈演进。  
- 实现 CLI：`init`、`doctor`、`ingest`、`run`、`search`、`compose`、`feedback`、`evolve`、`reindex`。  
- 编写单元测试覆盖 Harness、skill、缓存、检索、导出、反馈和 CLI。  

**修改文件：**  
- `02_src/modules/shenlun_harness/`  
- `02_src/modules/project_skills/`  
- `02_src/scripts/shenlun.py`  
- `04_tests/test_cases/`  
- `00_context/`、`01_plans/`、`06_logs/`、`07_docs/`  

**验证结果：**  
- `python -m unittest discover -s 04_tests/test_cases -p "test_*.py" -v`：10 tests OK。  
- 7 个项目本地 skill 均通过 `quick_validate.py`。  
- `python 02_src\scripts\shenlun.py --help`：退出码 0。  
- `python 02_src\scripts\shenlun.py doctor`：可识别 API Key 缺失、Markdown skill 存在、SQLite 目录存在、本地模型栈禁用。  
- `python -m compileall -q 02_src`：退出码 0。  

**遗留问题：**  
- 未真实调用 DeepSeek 或百炼 API；当前测试使用 mock/fake。  
- 初始脚手架误创建了空目录 `003_project_shenlun_kb\003_project_shenlun_kb`，两次申请删除审批均超时，已停止使用该目录。  
- 未安装为全局 Codex skill；当前为项目本地 skill，供 Harness 调用。  

**下一步：**  
配置 API Key 后，用 1–3 篇手动 URL 做真实端到端小样本验证，再扩大到 100–500 篇。  

## 2026-06-28 DeepSeek 抽取返回结构兼容修复

**任务目标：** 修复 `deepseek_extract` 只接受 `{"materials": [...]}` 导致真实 API 返回顶层数组时中断的问题。

**完成内容：**
- 在 `deepseek_extract` 中增加返回结构标准化，兼容 `{"materials": [...]}` 和顶层 `[...]`。
- 对字符串等非法返回结构抛出包含 `materials` 的明确错误。
- 对列表中的非对象条目按拒绝素材处理，不写入库。
- 强化 DeepSeek 抽取 prompt，要求只返回顶层 JSON 对象。

**修改文件：**
- `02_src/modules/project_skills/deepseek_extract/skill.py`
- `02_src/modules/shenlun_harness/models.py`
- `04_tests/test_cases/test_extraction.py`

**验证结果：**
- `python -m unittest 04_tests.test_cases.test_extraction -v`：3 tests OK。
- `python -m unittest discover -s 04_tests/test_cases -p "test_*.py" -v`：12 tests OK。
- `python -m compileall -q 02_src`：退出码 0。

**下一步：**
重新运行 `python 02_src\scripts\shenlun.py run --resume`，无需重新 `ingest`。

## 2026-06-28 自动爬取人民日报文章入口

**任务目标：** 新增 `shenlun sync`，无需手动输入单篇文章 URL，即可从内置栏目白名单发现文章并进入现有 Harness 处理链路。

**完成内容：**
- 新增 `people-daily-discover` 项目 skill，从配置栏目入口页提取候选文章 URL。
- 新增 `discovered_urls` SQLite 表，记录候选 URL、来源栏目、状态、拒绝原因和发现时间。
- 新增 `shenlun sync`、`--limit`、`--dry-run`、`--no-run`。
- 扩展配置：`crawl_seed_urls`、`crawl_default_limit`、`crawl_max_seed_pages`。
- 保持安全策略：白名单域名、低频抓取、不递归全站、不绕过验证码/登录/风控。

**验证结果：**
- `python -m unittest 04_tests.test_cases.test_discover_sync -v`：7 tests OK。
- `python -m unittest discover -s 04_tests/test_cases -p "test_*.py" -v`：19 tests OK。
- `python -m compileall -q 02_src`：退出码 0。
- `python 02_src\scripts\shenlun.py sync --help`：退出码 0。

**下一步：**
先执行 `python 02_src\scripts\shenlun.py sync --dry-run` 查看候选 URL，再用 `python 02_src\scripts\shenlun.py sync --limit 3` 做小样本真实验证。

## 2026-06-28 sync 栏目页证书错误与误过滤修复

**任务目标：** 修复 `sync --dry-run` 因栏目入口证书错误或正常首页 HTML 中 `verify` 字段误判而中断/无候选的问题。

**完成内容：**
- `people-daily-discover` 对单个 seed 抓取或风险检测失败改为记录 `seed_error` 并继续下一个 seed。
- CLI 输出 `seed_errors` 和具体 `seed_error` 明细。
- 将风险检测中的泛化英文 `verify` 收窄为明确短语，避免误杀正常首页脚本字段。
- 默认 seed 调整为 `https://www.people.com.cn/` 和 `https://cpc.people.com.cn/`。
- 过滤 `bbs`、`blog` host 前缀和 `board` 路径，避免论坛/留言板误入候选文章。

**验证结果：**
- `python -m unittest discover -s 04_tests/test_cases -p "test_*.py" -v`：20 tests OK。
- `python -m compileall -q 02_src`：退出码 0。
- `python 02_src\scripts\shenlun.py sync --dry-run --limit 3`：发现 3 个正文候选，`seed_errors=0`。

## 2026-06-28 原文库 HTML/CSS/JS 污染修复

**任务目标：** 修复 Obsidian 原文库中混入网页脚本、样式、导航和页脚文本的问题。

**完成内容：**
- `people-daily-ingest` 正文提取改为段落级提取，只采集 `<p>` 正文段落。
- 跳过 `script/style/object/embed/noscript/svg` 等非正文标签。
- 过滤来源栏、订阅/收藏/字号、分享、许可证、版权等页脚噪声。
- `obsidian-export` 避免重复写入文章标题。
- 使用已有 raw HTML 快照重清洗 SQLite 中 4 篇文章，并重新导出 Obsidian。
- 修复前数据库已备份到 `99_archive/20260628_before_article_cleaning_shenlun_kb.sqlite3`。

**验证结果：**
- `python -m unittest discover -s 04_tests/test_cases -p "test_*.py" -v`：22 tests OK。
- `python -m compileall -q 02_src`：退出码 0。
- 原文库 4 篇 Markdown 质量检查：无 `function`、`font-family`、`document.getElementById`、`pluginsPage`、许可证/版权页脚等噪声；每篇正文标题 1 个。

## 2026-06-29 桌面 GUI、定时采集与 Windows 打包入口

**任务目标：** 为 `003_project_shenlun_kb` 增加 Windows 桌面 GUI，支持采集、定时采集、搜索、库概览、日志查看和打包成 Windows 应用目录。

**完成内容：**
- 新增 `02_src/scripts/shenlun_desktop.py` 作为 GUI 入口，保留原 CLI `shenlun.py`。
- 新增 `02_src/modules/shenlun_gui/`，包含配置、密钥、定时器、服务适配层和 PySide6 GUI。
- GUI 页面包括仪表盘、采集、搜索、设置、日志。
- 采集页支持 `dry-run`、手动完整采集、每日固定时间定时采集和每次数量设置。
- 定时采集使用 GUI 内部 `QTimer`，只在 GUI 打开时生效；任务运行中到点会跳过并记录日志。
- API Key 使用 `keyring` 保存到 Windows Credential Manager，service name 为 `shenlun-kb`，不写入 JSON 配置。
- 新增 `02_src/configs/gui_config.json` 非敏感配置保存逻辑。
- 新增 `02_src/scripts/build_gui_exe.ps1`，用 PyInstaller 输出 `ShenlunKB.exe` 应用目录。
- 新增 `02_src/packaging/shenlun_kb.iss`，用于 Inno Setup 生成安装包。

**修改文件：**
- `02_src/scripts/shenlun_desktop.py`
- `02_src/scripts/build_gui_exe.ps1`
- `02_src/modules/shenlun_gui/`
- `02_src/configs/requirements-gui.txt`
- `02_src/packaging/shenlun_kb.iss`
- `04_tests/test_cases/test_gui_backend.py`
- `07_docs/README.md`
- `07_docs/USER_GUIDE.md`

**验证结果：**
- `python -m unittest discover -s 04_tests/test_cases -p "test_*.py" -v`：28 tests OK。
- `python -m compileall -q 02_src`：通过。
- `python 02_src\scripts\shenlun_desktop.py --smoke-test`：通过，PySide6=6.7.3。
- `powershell -ExecutionPolicy Bypass -File 02_src\scripts\build_gui_exe.ps1`：已生成 `05_outputs\deliverables\gui_dist\ShenlunKB\ShenlunKB.exe`。
- 打包后 exe smoke test：退出码 0。

**遗留问题：**
- 当前机器未检测到 Inno Setup `iscc` 命令，安装包 `.exe` 需要先安装 Inno Setup 6 后再执行 `build_gui_exe.ps1 -Installer`。

## 2026-06-29 DeepSeek JSON 容错与安装包构建修复

**任务目标：** 处理真实 `sync --limit 3` 中 DeepSeek 返回非法 JSON 导致流程中断的问题，并修复 GUI 正在运行时打包脚本继续生成安装包的风险。

**完成内容：**
- `ModelRouter.chat_json()` 增加 JSON 内容解析边界：
  - 支持纯 JSON；
  - 支持 ```json 代码块；
  - 支持前后夹杂说明文字时从第一个 `{` 或 `[` 处解析。
- 如果第一次返回内容不是合法 JSON，自动向 DeepSeek 追加一次“只返回可解析 JSON”的修复请求。
- 非法 JSON 连续失败时抛出包含响应片段的明确错误。
- `build_gui_exe.ps1` 增加运行中 `ShenlunKB` 进程检测，避免 PyInstaller 替换正在运行的 exe。
- `build_gui_exe.ps1` 增加 `$LASTEXITCODE` 检查，PyInstaller 或 Inno Setup 失败时立即停止，避免用旧 dist 生成安装包。
- Inno Setup 6 已识别并成功生成安装包。

**修改文件：**
- `02_src/modules/shenlun_harness/models.py`
- `02_src/scripts/build_gui_exe.ps1`
- `04_tests/test_cases/test_models_embedding.py`

**验证结果：**
- `python -m unittest discover -s 04_tests/test_cases -p "test_*.py" -v`：30 tests OK。
- `python -m compileall -q 02_src`：通过。
- `powershell -ExecutionPolicy Bypass -File 02_src\scripts\build_gui_exe.ps1 -Installer`：已生成 `05_outputs\deliverables\installers\ShenlunKB_Setup.exe`。

**注意事项：**
- 如果 `ShenlunKB.exe` 正在运行，重新打包前必须先关闭 GUI，否则脚本会直接提示并停止。

## 2026-06-29 采集完整处理自动输出 Obsidian 主题地图

**任务目标：** 补齐 `04_主题地图` 输出，使完整采集/处理链路导出 Obsidian 时同步刷新主题总览和主题页。

**完成内容：**
- `ObsidianExportSkill.export_all()` 和 `export_article()` 结束时自动刷新完整主题地图。
- 新增 `04_主题地图/主题总览.md`，包含文章总数、素材总数、主题数量、最近更新时间和主题统计表。
- 为每个主题生成独立 Markdown 页面，包含主题概览、素材类型分布、按观点/论据/金句/案例分组的素材卡链接、关联原文链接。
- 主题页和主题总览均保留 `## 我的批注` 人工区，重复导出不覆盖人工批注。
- 已对当前 Vault 执行一次 `export_all()`，当前输出为 9 篇文章、42 张素材卡、79 个主题。

**修改文件：**
- `02_src/modules/project_skills/obsidian_export/skill.py`
- `04_tests/test_cases/test_search_obsidian_feedback.py`

**验证结果：**
- 新增主题地图测试通过。
- `python -m unittest discover -s 04_tests/test_cases -p "test_*.py" -v`：32 tests OK。
- `python -m compileall -q 02_src`：通过。
- `python 02_src\scripts\shenlun.py run --resume`：processed=0，当前无待处理文章。
- 手动调用导出器刷新已有库：`{'articles': 9, 'materials': 42}`。
- 已确认 `05_outputs\deliverables\人民日报申论知识库\04_主题地图\主题总览.md` 和主题页已生成。
- 重新构建 GUI 安装包成功，打包后 `ShenlunKB.exe` smoke test 退出码 0。

## 2026-06-29 GUI 六视图可视化

**任务目标：** 在 PySide6 桌面 GUI 中新增“可视化”页签，展示总览页、主题分布图、时间趋势图、素材类型图、主题-素材网络图和检索质量页。

**完成内容：**
- 新增 SQLite 搜索日志表 `search_events` 和 `search_hits`，记录 GUI/CLI 搜索查询、命中素材、排序和分数。
- 新增 `VisualizationService`，统一提供 6 个视图的数据聚合。
- `SearchService.search()` 增加 `source` 参数，搜索成功后记录查询事件和命中结果。
- CLI `shenlun search` 改为复用 `SearchService`，来源标记为 `cli`。
- GUI 新增“可视化”页签，包含总览、主题分布、时间趋势、素材类型、主题网络、检索质量 6 个子页。
- 使用 PySide6 原生 `QPainter` 绘制主题柱状图、素材类型饼图、时间趋势折线图和轻量网络图，不新增第三方图表依赖。
- 采集完成、搜索完成、手动刷新时同步刷新可视化数据。

**修改文件：**
- `02_src/modules/shenlun_harness/store.py`
- `02_src/modules/shenlun_gui/services.py`
- `02_src/modules/shenlun_gui/app.py`
- `02_src/scripts/shenlun.py`
- `04_tests/test_cases/test_gui_backend.py`

**验证结果：**
- `python -m unittest 04_tests.test_cases.test_gui_backend -v`：9 tests OK。
- `python -m unittest discover -s 04_tests/test_cases -p "test_*.py" -v`：35 tests OK。
- `python -m compileall -q 02_src`：通过。
- `python 02_src\scripts\shenlun_desktop.py --smoke-test`：通过，当前 articles=9，materials=42。
- `python 02_src\scripts\shenlun.py search --help`：通过。
- `powershell -ExecutionPolicy Bypass -File 02_src\scripts\build_gui_exe.ps1 -Installer`：安装包构建成功。
- 打包后 `ShenlunKB.exe` smoke test：退出码 0。
- PyInstaller warn 文件无 `shenlun_gui`、`shenlun_harness`、`project_skills` 缺失。

## 2026-06-29 GUI 主题网络图拥挤修复

**任务目标：** 修复“可视化 > 主题网络”一次性展示过多主题、素材和原文导致标签重叠的问题。

**完成内容：**
- `VisualizationService.network_graph()` 增加可读性裁剪参数：默认展示热点主题 Top 12、关联素材 Top 24、关联原文 Top 12。
- 网络图数据返回 `meta` 统计，显示主题/素材/原文的“已展示 / 总量”和省略数量。
- GUI 主题网络页改为展示裁剪后的热点子图，并在详情区说明完整反链仍保留在 Obsidian 主题地图中。
- `NetworkGraphWidget` 调整绘制策略：增大画布高度、缩短标签、密集时隔行显示标签、减淡边线、减小节点半径。
- 增加回归测试，确保主题网络节点数量受控，同时保留最高频热点主题。

**修改文件：**
- `02_src/modules/shenlun_gui/services.py`
- `02_src/modules/shenlun_gui/app.py`
- `04_tests/test_cases/test_gui_backend.py`

**验证结果：**
- `python -m unittest E:\CodexWorkspace\003_project_shenlun_kb\04_tests\test_cases\test_gui_backend.py -v`：10 tests OK。
- `python -m unittest discover -s 04_tests/test_cases -p "test_*.py" -v`：36 tests OK。
- `python -m compileall -q 02_src`：通过。
- `python 02_src\scripts\shenlun_desktop.py --smoke-test`：通过，当前 articles=9，materials=42。
- `powershell -ExecutionPolicy Bypass -File 02_src\scripts\build_gui_exe.ps1 -Installer`：安装包构建成功。
- 打包后 `ShenlunKB.exe` smoke test：退出码 0。

## 2026-06-29 GUI 仪表盘与可视化合并

**任务目标：** 消除主导航中“仪表盘”和“可视化”的功能重复，将原仪表盘内容迁移到可视化总览，并把“可视化”主标签改名为“仪表盘”。

**完成内容：**
- 删除独立的重复仪表盘页，只保留一个主标签“仪表盘”。
- 原“可视化”页签改为“仪表盘”，内部保留 6 个子视图：总览、主题分布、时间趋势、素材类型、主题网络、检索质量。
- “仪表盘 > 总览”合并展示原仪表盘内容：文章数、素材数、主题数、审核状态、最近更新时间、素材分类、处理状态、主题 TopN、最近文章。
- 启动、采集完成、搜索完成后统一刷新仪表盘，不再维护两套重复刷新逻辑。
- 增加回归测试，确保桌面 GUI 不再包含“可视化”重复主标签。

**修改文件：**
- `02_src/modules/shenlun_gui/app.py`
- `04_tests/test_cases/test_gui_backend.py`
- `06_logs/TASK_LOG.md`

**验证结果：**
- 新增测试先在旧代码下失败，确认覆盖重复主标签问题。
- `python -m unittest 04_tests.test_cases.test_gui_backend -v`：11 tests OK。
- `python -m unittest discover -s 04_tests/test_cases -p "test_*.py" -v`：37 tests OK。
- `python -m compileall -q 02_src`：通过。
- `python 02_src\scripts\shenlun_desktop.py --smoke-test`：通过，当前 articles=9，materials=42。
- 重新打包时检测到旧 GUI 正在运行并阻止替换；关闭旧进程后重新打包成功。
- `powershell -ExecutionPolicy Bypass -File 02_src\scripts\build_gui_exe.ps1 -Installer`：安装包构建成功。
- 打包后 `ShenlunKB.exe` smoke test：退出码 0。

## 2026-06-29 自动爬取优先当天文章

**任务目标：** 将 `shenlun sync` 自动发现逻辑改为日期优先，先抓当天文章，当天不足时再按日期从近到远补足旧文章。

**完成内容：**
- `PeopleDailyDiscoverSkill.discover()` 改为先扫描所有配置栏目入口页，再统一排序并按 `limit` 截断。
- 从人民网 URL 路径解析发布日期，支持 `/n1/2026/0629/...html` 和 `/2026/0629/...html` 格式。
- 排序规则改为：当天文章优先；当天以前按日期倒序；未来异常日期置后；无法解析日期的 `.html` 候选最后。
- dry-run 和真实 sync 使用同一排序结果。
- 保持白名单、安全过滤、去重、不写密钥、不调用本地模型等既有策略不变。

**修改文件：**
- `02_src/modules/project_skills/people_daily_discover/skill.py`
- `04_tests/test_cases/test_discover_sync.py`
- `06_logs/TASK_LOG.md`

**验证结果：**
- 新增日期优先测试先失败，确认旧实现未支持该行为。
- `python -m unittest 04_tests.test_cases.test_discover_sync -v`：11 tests OK。
- `python -m unittest discover -s 04_tests/test_cases -p "test_*.py" -v`：40 tests OK。
- `python -m compileall -q 02_src`：通过。
- `python 02_src\scripts\shenlun.py sync --dry-run --limit 10`：沙箱网络权限下被拒绝，外部权限重跑成功。
- 真实 dry-run 返回前 10 条均为 `2026/0629` 当天文章，`discovered=10`，`seed_errors=0`。
- `powershell -ExecutionPolicy Bypass -File 02_src\scripts\build_gui_exe.ps1 -Installer`：安装包构建成功。
- 打包后 `ShenlunKB.exe` smoke test：退出码 0。

## 2026-07-03 人民网 HTTPS 弱证书自动 fallback

**任务目标：** 修复定时采集触发后因 `EE certificate key too weak` 导致入口页抓取失败、`discovered=0`、无素材生成的问题。

**根因：**
- `https://www.people.com.cn/` 和 `https://cpc.people.com.cn/` 在当前 Python/OpenSSL 环境下可能被判定为证书链加密强度不足。
- 发现阶段两个 seed 均失败后不会产生候选 URL，因此后续导入、抽取、embedding、导出全部不会执行。

**完成内容：**
- `PeopleDailyDiscoverSkill._fetch()` 保留 HTTPS 优先。
- 仅当 HTTPS 请求失败原因同时包含 `certificate verify failed` 和 `EE certificate key too weak` 时，自动 fallback 到同域名 HTTP。
- fallback URL 仍经过 `PolicyGuard.validate_url()` 白名单校验。
- 不关闭全局 SSL 校验，不绕过验证码、登录或风控。

**修改文件：**
- `02_src/modules/project_skills/people_daily_discover/skill.py`
- `04_tests/test_cases/test_discover_sync.py`
- `06_logs/TASK_LOG.md`

**验证结果：**
- 新增测试先失败，确认旧实现没有 HTTP fallback。
- `python -m unittest 04_tests.test_cases.test_discover_sync -v`：12 tests OK。
- `python -m unittest discover -s 04_tests/test_cases -p "test_*.py" -v`：41 tests OK。
- `python -m compileall -q 02_src`：通过。
- `python 02_src\scripts\shenlun.py sync --dry-run --limit 6`：真实联网 dry-run 成功，发现 6 条 `2026/0703` 当天文章，`seed_errors=0`。
- `powershell -ExecutionPolicy Bypass -File 02_src\scripts\build_gui_exe.ps1 -Installer`：安装包构建成功。
- 打包后 `ShenlunKB.exe` smoke test：退出码 0。
