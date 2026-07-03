# 哔哩哔哩桌面票务入口验证

## 修复对象

旧默认入口 `https://mall.bilibili.com/` 会进入移动端优先 H5“漫展演出”首页，
在桌面 Chrome 中显示为超大移动页面。

## 修复结果

- 新入口：`https://show.bilibili.com/platform/home.html`
- 最终 URL：`https://show.bilibili.com/platform/home.html`
- HTTP 状态：200
- 页面标题：`bilibili会员购`
- 官方域名检查：通过
- 已安装版本：0.2.2
- 已安装 ASAR：包含新入口，不包含旧首页默认值

## 自动验证

- TypeScript 类型检查：通过
- Vitest：15 个测试文件、54 项测试通过
- Electron/Vite 生产构建：通过
- NSIS 安装包：生成并静默安装通过
- 真实本机 Chrome 页面验证：通过

## 证据

- `20260623_bilibili_desktop_entry_v01.json`
- `20260623_bilibili_desktop_entry_v01.png`

## 未验证

- 未使用真实用户账号执行登录。
- 未进入具体活动详情页或执行选票流程。
- 未处理验证码、排队、风控、提交或支付。

