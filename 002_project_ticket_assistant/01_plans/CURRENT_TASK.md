# 当前任务记忆

## 0.2.2 哔哩哔哩桌面票务入口修复

### 当前目标

修复“打开登录页面”进入移动端优先会员购 H5 首页的问题，统一使用
`https://show.bilibili.com/platform/home.html` 桌面票务入口。

### 修改范围

- `02_src/app/shared/platform-urls.ts`
- `02_src/app/automation/orchestrator.ts`
- `02_src/app/renderer/App.tsx`
- `04_tests/test_cases/bilibili-entry.test.ts`
- 版本、文档、交付物和日志

### 安全约束

1. 保留现有专用 Chrome profile 与 Cookie。
2. 具体活动仍由用户粘贴官方详情页链接。
3. 不增加验证码处理、风控绕过、自动提交或支付能力。

### 当前进度

- [x] 读取项目记忆与安全边界
- [x] 定位 `mall.bilibili.com` 硬编码根因
- [x] 创建修复计划
- [x] 新增失败回归测试
- [x] 实施最小修复
- [x] 完成测试、构建与安装验证
- [x] 更新日志与 Plan 记忆凝练

### 完成状态

任务已完成。0.2.2 已安装；默认会员购入口为桌面票务网站。真实账号和具体活动
详情页选择流程未在本任务中执行。
