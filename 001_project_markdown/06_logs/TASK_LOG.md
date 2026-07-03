# 任务日志

## 2026-06-21

**任务目标：** 融合并替换 Markdown 转换 Skill。  
**当前状态：** 阶段完成，因外部依赖安装权限中断。  
**已完成：**
- 创建标准项目、统一 Skill 主源码和维护脚本。
- 快照旧 Skill 的 6 个有效文件并记录 SHA-256。
- 创建三个受保护目录的前后完整性清单。
- 完成 MinerU 配置注入、失败判定和长路径修复。
- 生成版本化 ZIP 交付包。

**修改文件：** 项目规则、上下文、计划、Skill 源码、测试、配置、文档、日志和全局记忆索引。  
**验证结果：**
- Python 无字节码编译检查通过。
- 7 个单元测试通过。
- Skill 结构及解压包结构验证通过。
- MinerU 真实 5 页 PDF 转换通过。
- 受保护目录前后清单一致。

**未执行：**
- MarkItDown 真实格式烟雾测试。
- 安装新 Skill。
- 删除旧 Skill。

**未执行原因：** PyPI 网络被沙箱阻止，联网下载/安装审批连续超时。  
**本次新增踩坑：** Magic-PDF 返回 0 仍可能失败；MinerU 深层附件路径需预留长度；项目子目录 ACL 限制动态文件创建。  
**下一步：** 获得 MarkItDown 安装权限后继续同一任务，不重新设计方案。

### 继续实施记录

用户要求继续后，重新尝试了最小范围 wheel 下载、依赖安装和仅安装新 Skill 三条路径。三类操作均在外部网络或项目外写入审批阶段超时，没有产生部分安装。GitHub CLI 未配置认证，无法作为下载替代路径。

当前安全状态：

- MarkItDown 未安装。
- 新 Skill 未部署到用户 Skill 目录。
- 旧 Skill 保持原状。
- 项目内源码、快照、测试和交付包保持有效。

## 2026-06-21 最终完成

**完成内容：**

- 创建 MarkItDown 专用 venv 和离线 wheelhouse。
- 恢复共享 Anaconda 的 `pdfminer.six`、Pillow、onnxruntime、python-dotenv。
- 移除本次误装到共享环境的 MarkItDown 及新增依赖。
- 将统一控制器改为双运行时子进程架构。
- 完成 10 种格式、中文路径、跳过、覆盖、图片占位测试。
- 恢复后重新完成 MinerU 真实 5 页 PDF。
- 安装新 Skill 并生成 `runtime.local.json`。
- 通过安装副本执行普通 DOCX 与科研 PDF。
- 快照复核后删除旧 Skill。
- 生成并验证 v02 交付包。

**修改/新增文件：** Skill 源码、worker、运行配置模板、环境锁文件、维护脚本、测试材料、报告、文档和日志。  
**验证结果：** 详见 `04_tests/test_reports/20260621_validation_report.md`。  
**新增踩坑：** 两个 PDF 转换器依赖约束无交集，必须双环境隔离。  
**可复用方法：** 控制器 + 专用 worker venv + 本机运行配置。  
**遗留问题：** 无本任务遗留；共享环境仍有两个任务前既有冲突，未纳入本任务修复。  
**本次新增踩坑：** 已记录。  

## 2026-06-21 提示词工程规范

**任务目标：** 将提示词设计原则和五类标准模板写入项目文档与 Skill。  
**完成内容：**

- 在方法说明中记录四层提示词架构、统一输入字段和安全边界。
- 在用户指南中增加普通转换、科研转换、诊断、质量检查和局部修复模板。
- 新增运行时 `references/prompt-patterns.md`，并由 `SKILL.md` 按场景引用。
- 生成并验证 v03 ZIP 和 SHA-256 清单。

**修改/新增文件：** Skill 入口与 reference、项目方法说明、用户指南、需求、
项目记忆、计划、决策和日志。  
**验证结果：**

- 单元测试 8/8 通过。
- 项目主源码 `quick_validate.py` 通过。
- 9 个 Python 文件只读 AST 语法检查通过。
- 五类模板及其 CLI/reference 映射全部存在。
- v03 解压副本 `quick_validate.py` 通过。
- 项目主源码与 v03 包 11 个文件 SHA-256 完全一致。
- v03 ZIP SHA-256 为
  `056B93CE6FAA445B50335ECAB0AB8481E98BFEAC719AB32CF2E8F9A817CBAF0F`。

**未完成：** 安装副本同步。  
**原因：** 写入 `C:\Users\96961\.codex\skills` 的审批因使用额度限制被系统拒绝，
未绕过权限边界。当前安装副本仍是有效 v02，项目主源码和 v03 交付包已完成。  
**本次新增踩坑：** 无；再次遇到并按既有 PIT-003 处理项目子目录 ACL。  
**可复用方法：** Skill 提示词采用渐进式披露，入口放在 `SKILL.md`，完整模板放在
单层 `references/` 中按需读取。  

### v03 安装收尾

外部写入审批恢复后，使用 `safe_replace_skill.py` 将 v03 同步至
`C:\Users\96961\.codex\skills\document-to-markdown`，并重新生成原有双运行时
`runtime.local.json`。

**验证结果：**

- 部署报告 `installed: true`、`source_install_match: true`。
- 安装副本 `quick_validate.py` 通过。
- 主源码与安装副本各 11 个通用文件，SHA-256 完全一致。
- 四个运行时路径全部存在。
- `prompt-patterns.md` 可发现，`SKILL.md` 引用存在。
- 新 Skill 存在，旧 Skill 不存在。

**遗留问题：** 无。  
