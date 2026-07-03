# Harness 智能体版人民日报申论知识库

本项目构建一个面向个人申论素材积累的 Harness 智能体。模型能力全部通过国产云端 API 提供，本地只保存数据、索引、缓存和 Obsidian 知识库。

## 快速开始

```powershell
cd E:\CodexWorkspace\003_project_shenlun_kb
python 02_src/scripts/shenlun.py doctor
python 02_src/scripts/shenlun.py init
python 02_src/scripts/shenlun.py ingest --url "https://example.people.com.cn/article.html"
python 02_src/scripts/shenlun.py run --resume
```

也可以使用自动发现入口：

```powershell
python 02_src/scripts/shenlun.py sync --dry-run
python 02_src/scripts/shenlun.py sync --limit 3
```

## 环境变量

```powershell
$env:DEEPSEEK_API_KEY="..."
$env:DASHSCOPE_API_KEY="..."
```

## 重要限制

- 不部署本地模型。
- 不绕过网站访问限制。
- 不生成完整申论文章。
- 所有素材必须保留来源和证据。

## 桌面 GUI

启动开发版 GUI：

```powershell
cd E:\CodexWorkspace\003_project_shenlun_kb
python 02_src\scripts\shenlun_desktop.py
```

GUI 包含仪表盘、采集、搜索、设置和日志页面。采集页支持手动 dry-run、手动采集，以及“每天固定时间 + 每次数量”的定时采集。定时任务只在 GUI 打开期间运行，关闭 GUI 后不会继续后台采集。

生成 Windows 应用目录：

```powershell
powershell -ExecutionPolicy Bypass -File 02_src\scripts\build_gui_exe.ps1
```

生成后入口为：

```text
E:\CodexWorkspace\003_project_shenlun_kb\05_outputs\deliverables\gui_dist\ShenlunKB\ShenlunKB.exe
```

如果本机已安装 Inno Setup 6，可继续生成安装包：

```powershell
powershell -ExecutionPolicy Bypass -File 02_src\scripts\build_gui_exe.ps1 -Installer
```

API Key 在 GUI 中通过 Windows Credential Manager 保存，service name 为 `shenlun-kb`，不会写入 JSON 配置或安装包。
