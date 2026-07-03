# Chrome Sandbox 与验证码人工接管修复计划

## 目标

消除 Playwright 启动本机 Chrome 时出现的 `--no-sandbox` 不受支持参数警告，并确保检测到验证码、排队或风控页面后只进入一次人工接管，不执行自动刷新、自动重试或验证码处理。

## 修改范围

1. `02_src/app/automation/browser.ts`
   - 显式启用 Chromium sandbox。
2. `02_src/app/automation/orchestrator.ts`
   - 人工接管状态锁定页面准备流程。
   - 到达执行时刻后释放计时器引用。
3. `04_tests/test_cases/`
   - 先增加 sandbox 参数和人工接管锁定的失败测试。
4. 版本、文档、测试报告、任务日志和交付清单。

## 禁止范围

- 不识别、拖动或绕过验证码。
- 不绕过排队、风控或平台限制。
- 不增加刷新重试、高频访问或并发任务。
- 不修改平台网页内容，不调用非公开接口。

## 验证

1. 新测试先失败，再实施最小修复。
2. 运行 TypeScript 类型检查和全部 Vitest。
3. 启动测试 Chrome，读取 `chrome://version` 的实际命令行，确认不存在 `--no-sandbox`。
4. 构建并安装 0.1.4，验证安装版启动。
5. 更新日志和 Plan 记忆凝练。
