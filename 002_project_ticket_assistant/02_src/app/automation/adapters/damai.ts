import type { Page } from "playwright-core";
import type { PlatformAdapter, PageObservation } from "./base.js";
import { classifyBodyText, clickExactText, visibleTexts } from "./base.js";
import { PageScanner, type SelectorGroup } from "../page-scanner.js";

export class DamaiAdapter implements PlatformAdapter {
  readonly platform = "damai" as const;
  private readonly scanner = new PageScanner();
  private readonly selectors: SelectorGroup[] = [
    { kind: "purchase_entry", selector: ".buy__button__text, .buy-link, [class*='buy-button'], [data-testid*='buy']" },
    { kind: "date", selector: "[data-testid*='date'], sku-times-card bui-dm-sku-card-item, .perform__order__select__performs .select_right_list_item" },
    { kind: "session", selector: "[data-testid*='session'], sku-times-card bui-dm-sku-card-item, .perform__order__select__performs .select_right_list_item" },
    { kind: "ticket", selector: "[data-testid*='sku'], sku-tickets-card .item-content, .select_right_list_item" },
    { kind: "quantity", selector: "[class*='number-edit'], [data-testid*='quantity'] button" },
    { kind: "attendee", selector: "[data-testid*='viewer'], .viewer-item, [class*='viewer'] label" },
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
      dates: await visibleTexts(page, "[data-testid*='date'], .perform__order__select__performs .select_right_list_item"),
      sessions: await visibleTexts(page, "[data-testid*='session'], .perform__order__select__performs .select_right_list_item"),
      tickets: await visibleTexts(page, "[data-testid*='sku'], .select_right_list_item"),
      attendees: await visibleTexts(page, "[data-testid*='viewer'], .viewer-item"),
      beforeSubmit: has(/提交订单|确认订单/)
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
