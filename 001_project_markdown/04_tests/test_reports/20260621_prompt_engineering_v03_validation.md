# 提示词工程 v03 验证报告

## 修改范围

- 项目方法说明和用户指南。
- Skill 入口 `SKILL.md`。
- 运行时参考 `references/prompt-patterns.md`。
- 未修改转换控制器、路由算法和双运行时环境。

## 验证结果

| 验证项 | 结果 |
|---|---|
| 单元测试 | 8/8 通过 |
| 项目主源码 quick_validate | 通过 |
| Python 只读 AST 语法检查 | 9 个文件通过 |
| 五类提示词模板 | 全部存在 |
| CLI/reference 映射 | 全部存在 |
| v03 解压包 quick_validate | 通过 |
| 主源码与 v03 包哈希比较 | 11 个文件完全一致 |
| v03 ZIP SHA-256 | `056B93CE6FAA445B50335ECAB0AB8481E98BFEAC719AB32CF2E8F9A817CBAF0F` |

## 安装副本状态

安装副本 v03 已同步并通过验证：

- 项目主源码和安装副本各有 11 个通用文件。
- 忽略机器专属 `runtime.local.json` 后 SHA-256 完全一致。
- `references/prompt-patterns.md` 存在且 `SKILL.md` 已引用。
- MarkItDown Python、Magic-PDF、MinerU 配置和 YOLO 配置路径均存在。
- 新 Skill 存在，旧 `research-paper-digitization` 不存在。
- 安装副本 `quick_validate.py` 验证通过。

本次部署未访问三个受保护目录。
