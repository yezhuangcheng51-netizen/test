# 项目 Codex 规则

## 项目名称

可视化双平台漫展购票辅助系统

## 项目目标

构建 Windows Electron 应用和 `ticket-purchase-assistant` Skill，为大麦与
哔哩哔哩会员购提供合规的开售监控、票档准备和提交前人工接管。

## 项目目录规则

全部源码、测试、fixtures、日志、构建产物和交付物必须位于
`E:\CodexWorkspace\002_project_ticket_assistant`。安装后的运行数据使用 Electron
应用专属 userData 目录，不进入源码或安装包。

## 安全边界

1. 禁止自动提交订单、支付、验证码识别或验证码绕过。
2. 禁止绕过排队、限流、风控、实名校验和平台访问控制。
3. 禁止调用非公开购票 API、重放接口或注入任意页面脚本。
4. 禁止高频刷新、多账号或多任务并发。
5. 真实页面辅助默认关闭；启用前必须由用户确认平台规则。
6. 出现验证码、风控、排队、登录失效或未知页面时立即暂停并人工接管。
7. 不记录账号密码、Cookie、Token、证件号码、手机号和支付信息。
8. 开售刷新只能使用严格上限15次、800–1300毫秒的有限窗口，计数不得重置。
9. 视觉模型只能推荐临时控件ID，点击前必须校验域名、页面指纹、控件类型和白名单。

## 默认环境

- 浏览器：本机 Google Chrome，有界面模式。
- 网络：国内直连，代理关闭。
- 登录：用户提前手动完成。
- 停止点：`before_submit`。
- 观演人：仅引用平台已保存的显示名。

## 主源码

- Electron 应用：`02_src/app/`
- Skill：`02_src/modules/ticket-purchase-assistant/`
- 配置：`02_src/configs/`
- 测试：`04_tests/`

## 测试命令

```powershell
npm.cmd run typecheck
npm.cmd test
python C:\Users\96961\.codex\skills\.system\skill-creator\scripts\quick_validate.py 02_src/modules/ticket-purchase-assistant
```

## 完成标准

类型、单元、安全、MCP schema、Electron 构建和 Skill 验证通过；安装包与
SHA-256 清单进入 `05_outputs/deliverables/`；项目和全局日志完成更新。
