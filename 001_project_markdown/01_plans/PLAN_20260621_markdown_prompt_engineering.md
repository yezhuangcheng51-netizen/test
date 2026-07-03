# 提示词工程规范补充计划

## 任务目标

将 `document-to-markdown` 的提示词设计沉淀为项目方法说明、用户可复制模板和
Skill 运行时按需读取的参考文件，不修改转换控制器、路由算法或双运行时环境。

## 修改范围

1. 在 `07_docs/METHOD_NOTES.md` 记录提示词工程分层和职责边界。
2. 在 `07_docs/USER_GUIDE.md` 提供五类中文提示词模板。
3. 新增 `references/prompt-patterns.md` 作为 Skill 运行时模板。
4. 在 `SKILL.md` 中声明模板的读取时机和统一结果要求。
5. 同步安装副本，生成 v03 ZIP 和清单。
6. 更新任务日志、项目记忆、决策记录和 Plan 记忆凝练。

## 明确约束

- 不访问或修改 `paper`、`paper_md`、`letter_md`。
- 不修改 Python 转换代码、CLI 参数、路由和运行环境。
- 模板使用中文，CLI 参数保持现有英文名称。
- 默认不覆盖输出；无直接证据时不推断、不补写、不修复。
- `runtime.local.json` 仅保留在安装副本，不进入 ZIP，不参与源码哈希比较。

## 验证计划

1. 静态核对五类模板与现有 CLI 和 reference 文件的映射。
2. 运行项目单元测试和 Python 编译检查。
3. 对项目源码、安装副本和解压后的 v03 包运行 `quick_validate.py`。
4. 忽略 `runtime.local.json` 后比较项目源码与安装副本 SHA-256。
5. 核对 v03 ZIP 清单、文件数量和压缩包 SHA-256。

