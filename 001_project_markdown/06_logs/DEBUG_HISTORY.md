# 调试历史

| 日期 | 问题 | 尝试方法 | 结果 | 最终解决方案 |
|---|---|---|---|---|
| 2026-06-21 | Skill Creator 无法创建项目子目录 | 官方初始化脚本与两个 Python 运行时均尝试 | WinError 5 | 按 Skill Creator 规范等价创建结构，并用 quick_validate 验证 |
| 2026-06-21 | Magic-PDF 无配置仍返回 0 | 直接运行最小 PDF | 无输出，日志显示缺少 `magic-pdf.json` | 新增 `--mineru-config` 和 `--yolo-config-dir` |
| 2026-06-21 | MinerU 图片附件长路径失败 | 使用完整配置重试 | 模型完成但图片写入失败 | 为 MinerU 路径预留 140 字符并使用哈希短目录 |
| 2026-06-21 | PyPI 安装 MarkItDown 失败 | pip、精确 wheel 下载、权限升级重试 | 网络被阻止且审批超时 | 保留旧 Skill，等待明确安装权限后继续 |
| 2026-06-21 | 恢复执行后外部操作仍无法获批 | 重试 wheel 下载、依赖安装、仅部署新 Skill；检查 GitHub CLI | 审批服务超时，GitHub CLI 未认证 | 不绕过权限边界，不删除旧 Skill |
| 2026-06-21 | MarkItDown 安装污染共享环境 | 检查包元数据与 `pip check` | `pdfminer.six`、Pillow 版本冲突 | 下载恢复 wheel，创建项目 venv，恢复共享环境并移除新增包 |
| 2026-06-21 | PPTX 烟雾测试失败 | 检查 PptxConverter 异常 | 极简手工 PPTX 结构不完整 | 使用 venv 中 `python-pptx` 生成标准样例 |
| 2026-06-21 | 安装副本需要机器路径 | 比较源码和部署需求 | 通用 ZIP 不应硬编码本机路径 | 安装时生成 `runtime.local.json`，哈希比较忽略该文件 |
| 2026-06-21 | v03 直接写入 deliverables 失败 | 运行 `package_skill.py` | 子目录 ACL 返回 PermissionError | 在工作台根生成后立即移动进项目，并更新清单最终路径 |
| 2026-06-21 | 提示词规范无法同步安装副本 | 调用安全部署脚本并请求外部写入审批 | 审批因使用额度限制被系统拒绝 | 不绕过权限；保留 v02 安装副本，记录待执行部署命令 |
| 2026-06-21 | v03 安装同步恢复 | 重新运行同一安全部署脚本 | 外部写入获批，部署和哈希比较通过 | v03 已成为安装副本，原阻塞解除 |
