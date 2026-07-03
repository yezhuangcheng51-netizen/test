# 2026-06-22 验证报告

## 自动验证

| 验证项 | 结果 |
|---|---|
| TypeScript 类型检查 | 通过 |
| Vitest | 7 个文件、28 项测试通过 |
| npm audit | 0 个已知漏洞 |
| Skill 主源码验证 | 通过 |
| Skill 安装副本验证 | 通过 |
| Skill 源码/安装副本哈希 | 5 个文件完全一致 |
| React 生产构建 | 通过 |
| Electron x64 打包 | 通过 |
| NSIS 安装程序 | 通过 |
| ASAR 入口检查 | renderer、main、preload、Harness、MCP 均存在 |
| Sandbox preload | CommonJS `index.cjs` 加载通过 |
| 安装版安全桥接 | `window.ticketAssistant` 为 object |
| 平台窗口尺寸 | B站1120×920，大麦1440×940 |
| 模型工具Schema | 完整Task JSON Schema通过 |
| 模型错误诊断 | HTTP错误正文提取测试通过 |
| 安装版模型界面 | “测试模型连接”按钮存在 |

## 可视化验证

- 本机 Chrome 生产界面渲染通过。
- 页面标题、4 个功能面板、9 个按钮和状态时间线均存在。
- 截图：`ui_production_render.png`。
- 解压版 Electron 进程启动成功，主进程与 3 个子进程稳定运行后正常关闭。
- 修复后的打包应用及实际安装应用均显示4个功能面板，无诊断错误页。
- Electron 日志中不存在 `Unable to load preload`、ESM语法或
  `ticketAssistant undefined` 错误。

## 安装闭环

- 静默安装退出码：0。
- 主程序和卸载器：已生成。
- 桌面快捷方式：已生成。
- 静默卸载退出码：0。
- 测试安装目录：已清理。
- 桌面快捷方式：已清理。

## 安全验证

- MCP 工具白名单不包含提交、支付、验证码、网络重放或任意脚本能力。
- 模型 Harness 只暴露 `start_task`，非法工具调用被拒绝。
- 第三方或平台不匹配域名被 schema 拒绝。
- 真实页面模式要求用户确认平台规则。
- CAPTCHA、排队、风控、登录失效和未知页面均映射到人工接管。
- 日志脱敏测试覆盖 API Key、Token、手机号和身份证号。
- API Key 使用 Electron `safeStorage` / Windows DPAPI 加密。

## 未验证内容

未使用真实用户账号连接大麦或哔哩哔哩会员购页面，也未执行真实票档和观演人
选择。原因是需要用户手动登录并确认测试时有效的平台规则。系统没有执行订单
提交、验证码或支付。

## 交付哈希

- 0.1.2 安装程序：
  `4DF410F8D02E233CCED1E91A2C6378496D19D907E816D3F7422DB052A98B8F6B`
- Skill ZIP：
  `49277B7F32BE9DD153A8786E029B6942FFD0E65C9D1E9C3A63256B86BED88453`

安装程序未签名，Windows SmartScreen 可能显示“未知发布者”。

## 已修复问题

- 0.1.0：sandbox preload 以 ESM 输出，导致安装后只有背景。
- 0.1.1：preload 独立打包为 CommonJS，并加入桥接缺失诊断页。
- 哔哩哔哩会员购H5：按平台调整Chrome原生窗口，减少宽屏右侧留白。
- 0.1.2：修复DeepSeek HTTP 400工具Schema问题，增加模型连接测试和详细错误。
- 0.1.4：显式启用 Chromium sandbox，实际 `chrome://version` 命令行不再包含
  `--no-sandbox`；验证码、排队和风控进入人工接管后锁定自动准备流程。

## 0.1.4 增量验证

| 验证项 | 结果 |
|---|---|
| TypeScript 类型检查 | 通过 |
| Vitest | 8 个文件、31 项测试通过 |
| Chromium sandbox 配置 | `chromiumSandbox: true` |
| Chrome 实际命令行 | 不含 `--no-sandbox` 和 `--disable-setuid-sandbox` |
| 人工接管锁 | `manual_takeover` 状态拒绝再次准备页面 |
| 生产构建 | 通过 |
| NSIS 0.1.4 安装包 | 通过 |
| 安装副本版本 | 0.1.4 |
| 安装副本 sandbox 修复 | 存在 |
| 安装版界面 | 任务配置、环境预检、模型连接均存在 |

0.1.4 安装程序 SHA-256：
`5AA27BAF0871C307600DCA9721434A4E9CE8F2961EC9FE2D65E0CBB9BE08926E`
