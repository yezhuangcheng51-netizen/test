---
name: ticket-purchase-assistant
description: Prepare human-in-the-loop convention ticket tasks for Damai and Bilibili Membership Purchase using the local visual Ticket Assistant. Use when Codex needs to validate a ticket task, configure date/session/ticket priorities, run environment preflight, monitor an on-sale time, inspect a supported purchase page, or guide the user to a mandatory manual takeover before order submission. Never use this skill to solve CAPTCHA, bypass queues or risk controls, automate order submission or payment, call private ticket APIs, or run high-frequency/multi-account purchasing.
---

# Ticket Purchase Assistant

Use the installed visual application and its restricted MCP tools to prepare one
ticket task at a time. The user must manually log in to the platform in Chrome.

## Required defaults

- Browser: local Google Chrome, visible mode.
- Network: direct mainland connection, proxy disabled.
- Stop point: `before_submit`.
- Attendees: reference platform-saved display names only.
- CAPTCHA, final submission, and payment: always human.
- Real-page assistance: disabled unless the user confirms current platform rules.

## Workflow

1. Read `references/task-schema.md` and collect the allowlisted task preferences.
2. Run `preflight_task`.
3. If real-page mode is disabled, provide monitoring and manual navigation only.
4. If enabled, use only the registered MCP tools and one task/browser session.
5. The application uses specialized selectors, bounded text matching, and an
   optional model that can only recommend ephemeral control IDs. Vision-capable
   models receive a masked screenshot; DeepSeek and other text-only models use
   a redacted DOM-only compatibility mode.
6. Stop immediately for CAPTCHA, queues, risk controls, expired login, unknown
   pages, or unavailable allowlisted options.
7. At `before_submit`, request manual takeover. Never click a submit or payment
   control.

Read `references/safety-boundaries.md` before diagnosing failures or changing
automation behavior.

## User prompt

```text
使用 $ticket-purchase-assistant 准备一个漫展购票任务。

平台：大麦 / 哔哩哔哩会员购
活动链接：
开售时间：
数量：1
日期优先级：
场次优先级：
票档优先级：
平台已保存观演人显示名：
真实页面辅助：关闭 / 已确认平台规则后开启

只执行到订单提交前。验证码、最终提交和支付由我完成。
```

## Safety

Do not create or expose tools for order submission, payment, CAPTCHA handling,
queue/risk-control bypass, private API calls, arbitrary JavaScript, rapid
refresh, multiple accounts, or concurrent purchase tasks.

The only bounded refresh window is at the configured sale time: at most 15
reloads with an 800–1300 ms delay. The counter never resets.
