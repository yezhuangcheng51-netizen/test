# 用户指南

## 配置 API Key

```powershell
$env:DEEPSEEK_API_KEY="你的 DeepSeek Key"
$env:DASHSCOPE_API_KEY="你的百炼 Key"
```

## 检查环境

```powershell
python 02_src/scripts/shenlun.py doctor
```

## 初始化

```powershell
python 02_src/scripts/shenlun.py init
```

## 导入文章

```powershell
python 02_src/scripts/shenlun.py ingest --url "https://opinion.people.com.cn/..."
```

## 运行处理

```powershell
python 02_src/scripts/shenlun.py run --resume
```

## 检索素材

```powershell
python 02_src/scripts/shenlun.py search "基层治理如何减负"
```

## 反馈

```powershell
python 02_src/scripts/shenlun.py feedback --target mat_xxx --action reject --reason "标签过泛"
python 02_src/scripts/shenlun.py evolve --dry-run
```

## 自动发现并导入人民日报文章

预览将抓取的文章 URL，不写入数据库、不调用模型：

```powershell
python 02_src/scripts/shenlun.py sync --dry-run
```

发现并导入最多 3 篇文章，但不执行 DeepSeek/百炼处理：

```powershell
python 02_src/scripts/shenlun.py sync --limit 3 --no-run
```

发现、导入并自动处理到 Obsidian：

```powershell
python 02_src/scripts/shenlun.py sync --limit 3
```

默认只抓取配置文件中的栏目入口页，不做全站递归，不绕过验证码、登录或风控。

## 桌面 GUI 使用

开发环境启动：

```powershell
cd E:\CodexWorkspace\003_project_shenlun_kb
python 02_src\scripts\shenlun_desktop.py
```

已打包版本启动：

```text
E:\CodexWorkspace\003_project_shenlun_kb\05_outputs\deliverables\gui_dist\ShenlunKB\ShenlunKB.exe
```

### 采集页

- `Dry-run`：只预览将采集的文章 URL，不写入 SQLite，不调用 DeepSeek 或百炼。
- `开始采集`：执行完整链路：发现 URL、导入、抽取、embedding、索引、导出 Obsidian。
- `定时采集`：可设置启用状态、每日执行时间、每次采集文章数量。
- 第一版定时采集只在 GUI 打开期间运行；关闭 GUI 后不会继续采集，也不会接管 Windows 任务计划程序。

### 设置页

API Key 可在 GUI 设置页保存到 Windows Credential Manager：

```text
service name: shenlun-kb
username: DEEPSEEK_API_KEY
username: DASHSCOPE_API_KEY
```

配置文件 `02_src\configs\gui_config.json` 只保存定时采集开关、时间、数量和最近执行日期，不保存 API Key。

### 打包

生成 Windows 应用目录：

```powershell
powershell -ExecutionPolicy Bypass -File 02_src\scripts\build_gui_exe.ps1
```

如果已安装 Inno Setup 6，生成安装包：

```powershell
powershell -ExecutionPolicy Bypass -File 02_src\scripts\build_gui_exe.ps1 -Installer
```
