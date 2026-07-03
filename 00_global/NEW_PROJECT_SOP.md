# 新项目 SOP（NEW_PROJECT_SOP.md）

> 作用：规范每一个新项目的创建、命名、目录结构、文档初始化、Codex 执行流程和归档方式。  
> 核心要求：每执行一个项目，必须创建 `编号_project_项目名称` 文件夹，所有相关内容必须存放到对应文件夹中，不能放到电脑其它位置。

---

## 0. 新项目创建总规则

每个新项目必须先创建项目文件夹，再开始写代码、放数据、放文档、生成结果。

项目文件夹命名格式：

```text
编号_project_项目名称
```

示例：

```text
001_project_RIS_DOA_Denoising
002_project_人体电磁评估系统
003_project_星载轻量神经网络波束预测
004_project_WBO宽频振荡数据合成
```

强制规则：

1. 编号必须为三位数字。
2. `project` 必须小写且固定。
3. 项目名称禁止使用空格。
4. 所有项目资料必须进入该文件夹。
5. 不允许把代码放桌面、下载目录、微信文件目录、临时目录。
6. 不允许一个项目分散在多个位置。
7. 项目结束时必须归档输出和日志。

---

## 1. 新项目创建流程

### Step 1：确定项目编号

查看 `CodexWorkspace/` 下已有项目编号，取下一个编号。

例如：

```text
已有：
001_project_RIS_DOA_Denoising
002_project_人体电磁评估系统

新项目编号：
003
```

---

### Step 2：创建项目文件夹

格式：

```text
003_project_项目名称
```

示例：

```text
003_project_星载轻量神经网络波束预测
```

---

### Step 3：创建标准目录

必须创建以下目录：

```text
003_project_项目名称/
├─ AGENTS.md
├─ 00_context/
│  ├─ PROJECT_BRIEF.md
│  ├─ REQUIREMENTS.md
│  └─ REFERENCES/
├─ 01_plans/
│  └─ DECISIONS.md
├─ 02_src/
│  ├─ scripts/
│  ├─ notebooks/
│  ├─ modules/
│  └─ configs/
├─ 03_data/
│  ├─ raw/
│  ├─ processed/
│  └─ samples/
├─ 04_tests/
│  ├─ test_cases/
│  └─ test_reports/
├─ 05_outputs/
│  ├─ figures/
│  ├─ tables/
│  ├─ models/
│  ├─ reports/
│  └─ deliverables/
├─ 06_logs/
│  ├─ TASK_LOG.md
│  ├─ PITFALL_LOG.md
│  └─ DEBUG_HISTORY.md
├─ 07_docs/
│  ├─ README.md
│  ├─ USER_GUIDE.md
│  └─ METHOD_NOTES.md
└─ 99_archive/
```

---

## 2. Windows PowerShell 创建命令模板

在 `CodexWorkspace` 目录下执行：

```powershell
$project = "003_project_项目名称"

New-Item -ItemType Directory -Force -Path $project
New-Item -ItemType Directory -Force -Path "$project/00_context/REFERENCES"
New-Item -ItemType Directory -Force -Path "$project/01_plans"
New-Item -ItemType Directory -Force -Path "$project/02_src/scripts"
New-Item -ItemType Directory -Force -Path "$project/02_src/notebooks"
New-Item -ItemType Directory -Force -Path "$project/02_src/modules"
New-Item -ItemType Directory -Force -Path "$project/02_src/configs"
New-Item -ItemType Directory -Force -Path "$project/03_data/raw"
New-Item -ItemType Directory -Force -Path "$project/03_data/processed"
New-Item -ItemType Directory -Force -Path "$project/03_data/samples"
New-Item -ItemType Directory -Force -Path "$project/04_tests/test_cases"
New-Item -ItemType Directory -Force -Path "$project/04_tests/test_reports"
New-Item -ItemType Directory -Force -Path "$project/05_outputs/figures"
New-Item -ItemType Directory -Force -Path "$project/05_outputs/tables"
New-Item -ItemType Directory -Force -Path "$project/05_outputs/models"
New-Item -ItemType Directory -Force -Path "$project/05_outputs/reports"
New-Item -ItemType Directory -Force -Path "$project/05_outputs/deliverables"
New-Item -ItemType Directory -Force -Path "$project/06_logs"
New-Item -ItemType Directory -Force -Path "$project/07_docs"
New-Item -ItemType Directory -Force -Path "$project/99_archive"
```

---

## 3. macOS/Linux 创建命令模板

```bash
project="003_project_项目名称"

mkdir -p "$project"/00_context/REFERENCES
mkdir -p "$project"/01_plans
mkdir -p "$project"/02_src/{scripts,notebooks,modules,configs}
mkdir -p "$project"/03_data/{raw,processed,samples}
mkdir -p "$project"/04_tests/{test_cases,test_reports}
mkdir -p "$project"/05_outputs/{figures,tables,models,reports,deliverables}
mkdir -p "$project"/06_logs
mkdir -p "$project"/07_docs
mkdir -p "$project"/99_archive
```

---

## 4. 项目初始化文件模板

### 4.1 `AGENTS.md`

```markdown
# 项目 Codex 规则

## 项目名称
项目名称

## 项目目标
用一句话描述本项目最终要完成什么。

## 项目目录规则
本项目所有文件必须放在当前项目文件夹内，禁止写入桌面、下载目录、系统临时目录或其它项目目录。

## 关键目录
- `00_context/`：项目背景、需求、参考资料
- `01_plans/`：计划和决策
- `02_src/`：源码
- `03_data/`：数据
- `04_tests/`：测试
- `05_outputs/`：输出
- `06_logs/`：任务日志、踩坑日志、调试记录
- `07_docs/`：说明文档
- `99_archive/`：归档

## 运行命令
待填写。

## 测试命令
待填写。

## 禁止事项
1. 禁止覆盖原始数据。
2. 禁止把输出放到项目目录外。
3. 禁止未说明原因就大规模重构。
4. 禁止删除用户原始文件。
5. 禁止跳过日志记录。

## 完成标准
1. 文件位置正确。
2. 代码/文档命名规范。
3. 已完成必要验证。
4. 已更新 `06_logs/TASK_LOG.md`。
5. 如有踩坑，已更新 `06_logs/PITFALL_LOG.md`。
```

---

### 4.2 `00_context/PROJECT_BRIEF.md`

```markdown
# 项目简报

## 项目名称

## 项目编号

## 项目背景

## 核心目标

## 最终交付物

## 技术路线

## 关键约束

## 当前进度

## 下一步任务
```

---

### 4.3 `00_context/REQUIREMENTS.md`

```markdown
# 项目需求

## 功能需求

## 非功能需求

## 输入文件

## 输出文件

## 运行环境

## 硬性约束

## 验收标准
```

---

### 4.4 `01_plans/DECISIONS.md`

```markdown
# 项目决策记录

| 日期 | 决策事项 | 选择方案 | 放弃方案 | 原因 | 影响 |
|---|---|---|---|---|---|
| YYYY-MM-DD |  |  |  |  |  |
```

---

### 4.5 `06_logs/TASK_LOG.md`

```markdown
# 任务日志

## YYYY-MM-DD

**任务目标：**  
**完成内容：**  
**修改文件：**  
**验证结果：**  
**遗留问题：**  
**下一步：**  
```

---

### 4.6 `06_logs/PITFALL_LOG.md`

```markdown
# 项目踩坑日志

## PIT-YYYYMMDD-001：问题标题

**问题类型：**  
**问题表现：**  
**错误做法：**  
**根因分析：**  
**正确做法：**  
**验证方式：**  
**是否同步到全局日志：** 是 / 否
```

---

### 4.7 `06_logs/DEBUG_HISTORY.md`

```markdown
# 调试历史

| 日期 | 问题 | 尝试方法 | 结果 | 最终解决方案 |
|---|---|---|---|---|
| YYYY-MM-DD |  |  |  |  |
```

---

### 4.8 `07_docs/README.md`

```markdown
# 项目说明

## 项目简介

## 目录结构

## 环境配置

## 快速开始

## 输入说明

## 输出说明

## 常见问题

## 更新记录
```

---

## 5. Codex 新项目执行提示词

新建项目时，给 Codex 的提示词建议如下：

```text
请按照我的 CodexWorkspace 新项目 SOP 创建一个新项目。

要求：
1. 项目文件夹命名为：编号_project_项目名称；
2. 所有相关文件必须放入该项目文件夹；
3. 创建标准目录结构；
4. 初始化 AGENTS.md、PROJECT_BRIEF.md、REQUIREMENTS.md、DECISIONS.md、TASK_LOG.md、PITFALL_LOG.md、DEBUG_HISTORY.md、README.md；
5. 后续所有代码、数据、图片、报告、模型、输出结果，都必须进入对应子目录；
6. 完成后说明创建了哪些文件夹和文件。
```

---

## 6. 新项目开工检查清单

```text
[ ] 是否确定项目编号？
[ ] 是否确定项目名称？
[ ] 是否创建 编号_project_项目名称 文件夹？
[ ] 是否创建标准目录？
[ ] 是否初始化项目 AGENTS.md？
[ ] 是否填写 PROJECT_BRIEF.md？
[ ] 是否填写 REQUIREMENTS.md？
[ ] 是否记录运行环境？
[ ] 是否把参考资料放入 REFERENCES/？
[ ] 是否确认所有输出路径在项目目录内？
```

---

## 7. 日常开发流程

每次任务按以下流程执行：

```text
读取规则 → 明确目标 → 检查路径 → 制定计划 → 小步修改 → 运行验证 → 记录日志 → 沉淀经验
```

详细要求：

1. 读取项目 `AGENTS.md`。
2. 读取 `PROJECT_BRIEF.md` 和 `REQUIREMENTS.md`。
3. 判断任务是否需要计划。
4. 修改前说明计划修改的文件。
5. 修改后运行验证。
6. 更新 `TASK_LOG.md`。
7. 有坑更新 `PITFALL_LOG.md`。
8. 可复用经验同步到全局日志。

---

## 8. 任务复杂度判断

### 简单任务

满足以下条件可直接执行：

- 单文件小改。
- 纯文档润色。
- 小范围参数修改。
- 不影响项目结构。

仍然需要记录 `TASK_LOG.md`。

### 复杂任务

以下任务必须先写计划：

- 多文件修改。
- 代码重构。
- 新增模块。
- 数据处理流程。
- 模型训练流程。
- 部署流程。
- 论文/报告大纲工程化。
- 涉及多个输出文件的任务。

计划文件放在：

```text
01_plans/PLAN_YYYYMMDD_任务名.md
```

---

## 9. 项目收尾流程

项目阶段完成或交付前，必须检查：

```text
[ ] 代码是否在 02_src/？
[ ] 数据是否在 03_data/？
[ ] 测试是否在 04_tests/？
[ ] 输出是否在 05_outputs/？
[ ] 文档是否在 07_docs/？
[ ] 日志是否在 06_logs/？
[ ] 废弃文件是否在 99_archive/？
[ ] README 是否能说明如何运行？
[ ] 是否有最终交付物？
[ ] 是否更新全局复利与踩坑日志？
```

---

## 10. 项目归档规则

当一个项目结束或暂停时：

1. 把最终成果放入 `05_outputs/deliverables/`。
2. 把旧方案、失败实验、废弃图表放入 `99_archive/`。
3. 在 `TASK_LOG.md` 写阶段总结。
4. 在 `PITFALL_LOG.md` 写最终踩坑汇总。
5. 在全局 `GLOBAL_COMPOUND_PITFALL_LOG.md` 更新可复用经验。
6. 在 `README.md` 更新运行方法和交付说明。

---

## 11. 最小可执行项目标准

一个项目至少应包含：

```text
AGENTS.md
00_context/PROJECT_BRIEF.md
00_context/REQUIREMENTS.md
02_src/
05_outputs/
06_logs/TASK_LOG.md
06_logs/PITFALL_LOG.md
07_docs/README.md
```

如果缺少这些内容，不允许进入正式开发阶段。
