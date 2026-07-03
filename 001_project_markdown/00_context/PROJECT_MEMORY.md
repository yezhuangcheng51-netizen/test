# 项目记忆

## 1. 项目基本信息

| 字段 | 内容 |
|---|---|
| 项目编号 | 001 |
| 项目文件夹 | `E:\CodexWorkspace\001_project_markdown` |
| 项目类型 | Codex Skill / Python |
| 当前状态 | 已完成 |
| 最后更新 | 2026-06-21 |

## 2. 项目目标

以 `document-to-markdown` 统一通用文档和科研 PDF 的 Markdown 转换。

## 3. 稳定技术结论

1. 项目内 `02_src/modules/document-to-markdown/` 是唯一主源码。
2. 普通 PDF 和非 PDF 使用 MarkItDown；科研 PDF 使用 MinerU。
3. MarkItDown 与 MinerU 必须使用不同 Python 环境。
4. 安装副本通过 `runtime.local.json` 保存机器路径，CLI 参数优先。
5. 所有转换记录源文件和输出文件 SHA-256。
6. 三个桌面文献目录始终只读。
7. 提示词工程采用“触发层—工作流层—专项提示层—确定性脚本层”分层设计。
8. 五类标准提示词保存在 `references/prompt-patterns.md`，由 `SKILL.md`
   按场景加载。

## 4. 运行环境

- MarkItDown venv：`02_src/runtime/markitdown-venv/`
- 离线 wheelhouse：`02_src/runtime/wheelhouse/`
- 锁定依赖：`02_src/configs/requirements.lock.txt`
- Magic-PDF：`D:\Anaconda3\Scripts\magic-pdf.exe`
- 已安装 Skill：`C:\Users\96961\.codex\skills\document-to-markdown`

## 5. 可靠性规则

1. Magic-PDF 返回 0 不代表成功，必须检查实际 Markdown。
2. MinerU 输出需为深层附件预留 140 字符，超限使用哈希短目录。
3. 图片无 OCR/ExifTool/多模态模型时，只输出格式、尺寸和未推断声明。
4. 安装一致性比较忽略机器专属 `runtime.local.json`，其余文件必须一致。

## 6. 已验证结果

- 单元测试：8/8。
- MarkItDown：10 种格式全部通过。
- 中文路径、跳过和覆盖：通过。
- MinerU：5 页科研 PDF 成功，Markdown 37,232 字节。
- 主源码、安装副本、v02 ZIP：10 个文件完全一致。
- 受保护目录：1,922 个文件最终 SHA-256 清单完全一致。
- v02 ZIP SHA-256：
  `A856361E685C9AC350C7AB0EBAC72859D3AB46F3D51E37436B41615A785AD7C1`
- v03 项目源码与交付包：11 个文件完全一致。
- v03 ZIP SHA-256：
  `056B93CE6FAA445B50335ECAB0AB8481E98BFEAC719AB32CF2E8F9A817CBAF0F`

## 7. 已知环境事项

共享 Anaconda 中任务前已存在以下冲突，本项目未修改：

- `aiobotocore` / `botocore`
- `opencv-python-headless` / `numpy`

本任务引入的 Magic-PDF/pdfminer 和 Streamlit/Pillow 冲突均已消除。

## 8. 后续维护

任何依赖升级必须分别在两套环境中验证，不得再次混装。

提示词规范 v03 已同步到安装副本。项目主源码与安装副本忽略机器专属
`runtime.local.json` 后均为 11 个文件，SHA-256 完全一致；四个运行时配置路径
均已验证存在。
