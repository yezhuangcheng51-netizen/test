# 项目踩坑日志

## PIT-20260628-001：Windows SQLite 临时库删除失败

**问题类型：** 测试验证 / Windows 文件锁  
**问题表现：** `TemporaryDirectory` 清理测试 SQLite 文件时报 `WinError 32`。  
**错误做法：** 使用 `with sqlite3.connect(...) as conn` 后认为连接已关闭。  
**根因分析：** Python SQLite 连接对象的上下文管理器只提交或回滚事务，不负责关闭连接；Windows 下未关闭连接会锁定数据库文件。  
**正确做法：** 使用自定义 context manager，在 `finally` 中显式 `conn.close()`。  
**验证方式：** 修复后 10 个单元测试全部通过，临时目录可清理。  
**是否同步到全局日志：** 否，先保留为项目内踩坑。

## PIT-20260628-002：CLI 中文 help 输出编码不一致

**问题类型：** Windows 编码  
**问题表现：** 子进程读取 `shenlun.py --help` 时发生 UTF-8 解码错误。  
**错误做法：** 假设 Windows 子进程 stdout 默认就是 UTF-8。  
**根因分析：** 当前 shell/解释器输出编码可能不是 UTF-8。  
**正确做法：** CLI 启动时显式 `sys.stdout.reconfigure(encoding="utf-8")` 和 `sys.stderr.reconfigure(encoding="utf-8")`。  
**验证方式：** CLI help 测试通过。  
**是否同步到全局日志：** 否，已有全局 UTF-8 路径/日志相关经验。

## PIT-20260628-003：LLM 抽取 JSON 顶层结构不稳定

**问题类型：** 云端 LLM JSON 返回结构兼容性  
**问题表现：** DeepSeek 实际返回顶层数组 `[...]` 时，`deepseek_extract` 调用 `payload.get("materials")` 触发 `AttributeError: 'list' object has no attribute 'get'`。  
**错误做法：** 假设 prompt 中要求 `{"materials": [...]}` 后，模型一定严格返回对象结构。  
**根因分析：** LLM 的 JSON 输出即使内容合法，也可能在顶层对象和顶层数组之间漂移；业务代码不能只依赖 prompt 约束。  
**正确做法：** 在 skill 边界增加 payload 标准化：dict 读取 `materials`，list 直接视作素材列表，其它结构抛出明确错误。证据校验规则保持不变。  
**验证方式：** 新增 dict、list、非法结构三类回归测试；全量 12 个单元测试通过。  
**是否同步到全局日志：** 否，先保留为项目内 API 兼容坑点。

## PIT-20260628-004：自动爬取必须先做栏目白名单和 URL 过滤

**问题类型：** 网站抓取范围控制 / 数据质量  
**问题表现：** 如果直接从人民网域名递归抓取，容易混入首页、专题页、视频页、图片页、搜索页和登录页，也更容易触发访问限制。  
**错误做法：** 把自动爬取实现成全站递归或无限翻页。  
**根因分析：** 申论知识库需要高质量评论/政策类正文页，而不是站内所有页面；抓取范围越宽，噪声和合规风险越高。  
**正确做法：** 首版只读取配置中的栏目入口页，使用 `allowed_domains`、文章 URL 规则和风险页检测过滤候选 URL。  
**验证方式：** 新增栏目 fixture 提取、噪声过滤、dry-run 不落库、已有文章去重、`--no-run` 和默认 workflow 编排测试。  
**是否同步到全局日志：** 否，先保留为项目内自动爬取坑点。

## PIT-20260628-005：风险词过宽会误杀正常栏目页

**问题类型：** 抓取风控检测 / 误判  
**问题表现：** `sync --dry-run` 能访问 `www.people.com.cn` 和 `cpc.people.com.cn`，但仍返回 `seed_errors=2`，原因是正常首页 HTML 中包含 `verify` 字段，被误判为验证页。  
**错误做法：** 使用单个英文词 `verify` 作为风险页标记。  
**根因分析：** 正常网页脚本和静态资源中可能包含 `verifyToken`、`verify` 等普通字段，不能等同于验证码或安全验证页面。  
**正确做法：** 风险词使用明确短语或中文提示，例如 `captcha`、`manual verification`、`security verification`、`安全验证`，避免单词级误杀。  
**验证方式：** 新增正常 `verifyToken` HTML 不应被拦截的测试；真实 `sync --dry-run --limit 3` 返回 3 个候选且 `seed_errors=0`。  
**是否同步到全局日志：** 否，先保留为项目内自动爬取坑点。

## PIT-20260628-006：HTMLParser 全页取文本会污染原文库

**问题类型：** 网页正文清洗 / Obsidian 导出质量  
**问题表现：** 原文库 Markdown 混入 `function`、`font-family`、Flash object、导航栏、许可证和版权页脚等非正文内容。  
**错误做法：** 对整个 HTML 页面执行通用文本提取，把所有 `handle_data` 都视为正文。  
**根因分析：** 人民网页面包含大量脚本、样式、隐藏对象、导航和页脚；如果不限定正文标签和过滤噪声，原文库会被网页模板污染。  
**正确做法：** 跳过非正文标签，只收集正文段落 `<p>`，并过滤来源栏、订阅/收藏/字号、分享、许可证、版权等页脚噪声。  
**验证方式：** 新增正文清洗测试和重复标题测试；用 raw HTML 快照重清洗 4 篇文章并检查无脚本/CSS/页脚噪声。  
**是否同步到全局日志：** 否，先保留为项目内抓取清洗坑点。

## PIT-20260629-001：PySide6 6.11 在当前 Anaconda 环境 DLL 加载失败

**问题类型：** GUI 依赖 / Windows DLL 加载  
**问题表现：** 安装 PySide6 6.11.1 后，`from PySide6 import QtCore` 报 DLL load failed。  
**错误做法：** 只固定“最新版 PySide6”，不做当前 Python/Windows 环境导入验证。  
**根因分析：** 当前 Anaconda Python 3.12 环境与最新版 PySide6 wheel 的 Qt DLL 加载存在兼容问题。  
**正确做法：** 将 GUI 依赖固定为 `PySide6==6.7.3`，并把 `from PySide6 import QtCore` 加入 smoke test。  
**验证方式：** `python 02_src\scripts\shenlun_desktop.py --smoke-test` 通过，输出 PySide6=6.7.3。

## PIT-20260629-002：脚本文件名不能与 GUI 包名同名

**问题类型：** PyInstaller / Python 模块解析  
**问题表现：** PyInstaller warn 文件提示缺失 `shenlun_gui.app` 等模块。  
**错误做法：** 在 `02_src/scripts/` 下创建 `shenlun_gui.py`，同时在 `02_src/modules/` 下创建 `shenlun_gui/` 包。  
**根因分析：** PyInstaller 和 Python 模块搜索时，脚本目录中的 `shenlun_gui.py` 会遮蔽同名包 `shenlun_gui/`，导致包内模块无法正确发现。  
**正确做法：** GUI 入口改名为 `shenlun_desktop.py`，保留包名 `shenlun_gui`，并在 PyInstaller 中显式加入模块路径和 hidden imports。  
**验证方式：** 最新 `warn-ShenlunKB.txt` 不再包含 `shenlun_gui`、`shenlun_harness`、`project_skills` 缺失；打包后 exe smoke test 退出码 0。
