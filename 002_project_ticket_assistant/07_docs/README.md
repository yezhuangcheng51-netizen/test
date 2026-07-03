# 可视化双平台漫展购票辅助系统

本项目提供大麦和哔哩哔哩会员购的本地可视化购票准备工具。系统不会自动提交
订单、处理验证码或支付，也不会绕过排队、限流和风控。

## 技术结构

- Electron Main：窗口、设置、凭据、任务生命周期。
- React Renderer：任务配置、预检、倒计时、状态和人工接管。
- Preload：最小化类型化 IPC。
- Playwright Core：使用本机 Chrome 和专用持久化 profile。
- Harness：OpenAI兼容模型页面识别；支持视觉输入，也支持DeepSeek等DOM文本模式。
- MCP：强类型白名单工具和确定性状态机。

## 0.2.2 执行策略

```text
平台专用选择器
→ 安全文本匹配
→ 脱敏DOM与截图视觉识别
→ 本地白名单和页面指纹校验
→ 确定性点击
→ 提交前人工接管
```

到点仍明确显示未开售时，最多串行刷新15次，间隔800–1300毫秒。任何验证码、
排队、风控、登录失效或未知页面立即停止。

会员购的“打开登录页面”使用桌面票务入口
`https://show.bilibili.com/platform/home.html`。具体任务必须填写对应活动的官方
详情页链接。

## 开发命令

```powershell
npm.cmd install
npm.cmd run typecheck
npm.cmd test
npm.cmd run build
npm.cmd run build:win
```

## 交付物

- `05_outputs/deliverables/ticket-purchase-assistant_0.2.2_setup.exe`
- `05_outputs/deliverables/ticket-purchase-assistant_20260622_v01.zip`
- `05_outputs/deliverables/manifest_20260623_v08.json`

安装程序未签名，Windows 可能显示未知发布者。项目没有自动更新功能。
