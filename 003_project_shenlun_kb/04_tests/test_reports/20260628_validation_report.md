# 20260628 验证报告

## 单元测试

命令：

```powershell
python -m unittest discover -s 04_tests/test_cases -p "test_*.py" -v
```

结果：10 tests OK。

## Skill 验证

命令：

```powershell
python C:\Users\96961\.codex\skills\.system\skill-creator\scripts\quick_validate.py <skill-dir>
```

范围：

- `people_daily_ingest`
- `markdown_convert_adapter`
- `deepseek_extract`
- `dashscope_embedding`
- `hybrid_search`
- `obsidian_export`
- `feedback_evolve`

结果：7 个项目本地 skill 均显示 `Skill is valid!`。

## CLI 验证

```powershell
python 02_src\scripts\shenlun.py --help
python 02_src\scripts\shenlun.py doctor
```

结果：help 退出码 0；doctor 能识别 API Key 缺失、Markdown skill 存在、SQLite 目录存在、本地模型栈禁用。

## 编译验证

```powershell
python -m compileall -q 02_src
```

结果：退出码 0。

## DeepSeek 抽取返回结构兼容回归

修复目标：
- 兼容 DeepSeek 返回 `{"materials": [...]}`。
- 兼容 DeepSeek 返回顶层 `[...]`。
- 对字符串等非法结构给出包含 `materials` 的明确错误。

验证命令：
```powershell
python -m unittest 04_tests.test_cases.test_extraction -v
python -m unittest discover -s 04_tests/test_cases -p "test_*.py" -v
python -m compileall -q 02_src
```

验证结果：
- 抽取模块 3 个测试通过。
- 全量 12 个单元测试通过。
- Python 编译检查退出码 0。

## 自动爬取 sync 回归

修复目标：
- 新增 `people-daily-discover`，从栏目页发现文章 URL。
- 新增 `shenlun sync`、`--limit`、`--dry-run`、`--no-run`。
- 新增 `discovered_urls` 表记录发现状态。

验证命令：
```powershell
python -m unittest 04_tests.test_cases.test_discover_sync -v
python -m unittest discover -s 04_tests/test_cases -p "test_*.py" -v
python -m compileall -q 02_src
python 02_src\scripts\shenlun.py sync --help
```

验证结果：
- 自动发现与 sync 编排 7 个测试通过。
- 全量 19 个单元测试通过。
- Python 编译检查退出码 0。
- `sync --help` 退出码 0。

## sync seed 错误与风险词误判修复回归

修复目标：
- 单个 seed 抓取失败时不中断整个 `sync`。
- CLI 输出 seed 错误明细。
- 正常首页 HTML 中的 `verifyToken` 不被误判为验证码/安全验证页。
- 过滤论坛、留言板类 URL。

验证命令：
```powershell
python -m unittest discover -s 04_tests/test_cases -p "test_*.py" -v
python -m compileall -q 02_src
python 02_src\scripts\shenlun.py sync --dry-run --limit 3
```

验证结果：
- 全量 20 个单元测试通过。
- Python 编译检查退出码 0。
- 真实 dry-run 返回 3 个正文候选，`seed_errors=0`。

## 原文库 HTML/CSS/JS 污染修复回归

修复目标：
- 正文清洗不再收集 `script/style/object` 等非正文内容。
- 正文 Markdown 不再混入导航、分享、许可证、版权页脚。
- Obsidian 原文库不再重复写入一级标题。
- 已有文章可从 raw HTML 快照重清洗并重新导出。

验证命令：
```powershell
python -m unittest 04_tests.test_cases.test_ingest_normalization -v
python -m unittest discover -s 04_tests/test_cases -p "test_*.py" -v
python -m compileall -q 02_src
```

验证结果：
- 新增正文清洗与标题去重 2 个测试通过。
- 全量 22 个单元测试通过。
- Python 编译检查退出码 0。
- 原文库 4 篇 Markdown 质量检查通过：无脚本、CSS、Flash object、许可证/版权页脚噪声；每篇正文一级标题 1 个。

## 2026-06-29 GUI 与打包验证

### 覆盖范围

- GUI 配置保存/加载，不保存 API Key。
- Windows Credential Manager 适配层：keyring 优先、环境变量回退。
- 仪表盘聚合：文章数、素材数、素材分类、主题 TopN、处理阶段统计。
- 定时采集判断：到点触发、同日不重复、任务运行中跳过。
- GUI 入口 smoke test。
- PyInstaller 打包后 exe smoke test。

### 验证命令

```powershell
python -m unittest discover -s 04_tests/test_cases -p "test_*.py" -v
python -m compileall -q 02_src
python 02_src\scripts\shenlun_desktop.py --smoke-test
powershell -ExecutionPolicy Bypass -File 02_src\scripts\build_gui_exe.ps1
```

打包后 exe smoke test：

```powershell
$env:SHENLUN_GUI_SMOKE_TEST='1'
$p = Start-Process -FilePath "E:\CodexWorkspace\003_project_shenlun_kb\05_outputs\deliverables\gui_dist\ShenlunKB\ShenlunKB.exe" -Wait -PassThru -WindowStyle Hidden
"EXITCODE=$($p.ExitCode)"
Remove-Item Env:\SHENLUN_GUI_SMOKE_TEST
```

### 结果

- 全量单元测试：28 tests OK。
- Python 编译检查：通过。
- 源码 GUI smoke test：通过，PySide6=6.7.3。
- PyInstaller 构建：成功生成 `ShenlunKB.exe`。
- 打包后 exe smoke test：退出码 0。
- Inno Setup：当前机器未检测到 `iscc`，安装包生成需先安装 Inno Setup 6。
