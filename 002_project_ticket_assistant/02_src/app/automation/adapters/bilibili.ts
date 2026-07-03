import type { Page } from "playwright-core";
import type { PlatformAdapter, PageObservation } from "./base.js";
import { classifyBodyText, clickExactText, visibleTexts } from "./base.js";
import { PageScanner, type SelectorGroup } from "../page-scanner.js";

export class BilibiliAdapter implements PlatformAdapter {
  readonly platform = "bilibili" as const;
  private readonly scanner = new PageScanner();
  private readonly selectors: SelectorGroup[] = [
    { kind: "purchase_entry", selector: "[data-testid*='buy'], .buy-btn, .confirm-button, button:has-text('立即购票')" },
    { kind: "date", selector: "[data-testid*='date'], .date-list .item, .screen-list .item" },
    { kind: "session", selector: "[data-testid*='session'], .screen-list .item, [class*='session'] .item" },
    { kind: "ticket", selector: "[data-testid*='ticket'], .ticket-list .item, [class*='ticket'] .item" },
    { kind: "quantity", selector: "[data-testid*='quantity'] button, [class*='count'] button" },
    { kind: "attendee", selector: "[data-testid*='buyer'], .buyer-item, [class*='buyer'] label" },
    { kind: "submit", selector: "button:has-text('提交订单'), button:has-text('确认订单')" },
    { kind: "payment", selector: "button:has-text('支付')" }
  ];

  scan(page: Page, sensitiveTexts: readonly string[] = [], captureScreenshot = true) {
    return this.scanner.scan(page, this.platform, this.selectors, sensitiveTexts, captureScreenshot);
  }

  async observe(page: Page): Promise<PageObservation> {
    const body = (await page.locator("body").innerText({ timeout: 2000 })).slice(0, 20000);
    const has = (pattern: RegExp) => pattern.test(body);
    return {
      state: classifyBodyText(body),
      dates: await visibleTexts(page, "[data-testid*='date'], .screen-list .item"),
      sessions: await visibleTexts(page, "[data-testid*='session'], .screen-list .item"),
      tickets: await visibleTexts(page, "[data-testid*='ticket'], .ticket-list .item"),
      attendees: await visibleTexts(page, "[data-testid*='buyer'], .buyer-item"),
      beforeSubmit: has(/确认订单|提交订单/)
    };
  }

  chooseDate(page: Page, label: string) { return clickExactText(page, label); }
  chooseSession(page: Page, label: string) { return clickExactText(page, label); }
  async chooseTicket(page: Page, label: string, quantity: number) {
    if (quantity !== 1) return false;
    return clickExactText(page, label);
  }
  async chooseAttendees(page: Page, names: readonly string[]) {
    for (const name of names) if (!(await clickExactText(page, name))) return false;
    return true;
  }
}
