import { createHash, randomUUID } from "node:crypto";
import type { Locator, Page } from "playwright-core";
import type {
  CandidateKind,
  InteractiveCandidate,
  PageSnapshot,
  PageStage,
  Platform
} from "../shared/types.js";
import { redactText } from "../shared/security.js";
import { isUnavailableText } from "./adapters/base.js";

export interface SelectorGroup {
  kind: CandidateKind;
  selector: string;
}

export interface PageScanResult {
  snapshot: PageSnapshot;
  candidates: InteractiveCandidate[];
  click(candidateId: string): Promise<boolean>;
}

export function classifyCandidateKind(text: string, role = ""): CandidateKind {
  const value = `${text} ${role}`.replace(/\s+/g, " ");
  if (/验证码|滑块/i.test(value)) return "captcha";
  if (/立即支付|去支付|确认支付|支付订单/i.test(value)) return "payment";
  if (/提交订单|立即提交|确认订单|提交/i.test(value)) return "submit";
  if (/立即购买|立即购票|立即预订|选座购买|购买/i.test(value)) return "purchase_entry";
  if (/数量|加号|增加|减号/i.test(value)) return "quantity";
  if (/观演人|购票人|实名人|buyer|viewer/i.test(value)) return "attendee";
  if (/票档|票价|早鸟|预售|普通票|vip|¥|￥|\d+\s*元/i.test(value)) return "ticket";
  if (/场次|全天|上午|下午|晚场|\d{1,2}:\d{2}/i.test(value)) return "session";
  if (/日期|周[一二三四五六日天]|\d{1,2}[月/-]\d{1,2}/i.test(value)) return "date";
  return "unknown";
}

export function classifyPageStage(body: string, title: string): PageStage {
  const value = `${title}\n${body}`;
  if (/验证码|滑块/i.test(value)) return "captcha";
  if (/排队|拥挤|等待室|请稍候/i.test(value)) return "queue";
  if (/访问异常|操作频繁|风险控制|风控/i.test(value)) return "risk_control";
  if (/请先登录|登录后购买|登录失效/i.test(value)) return "login_required";
  if (/提交订单|确认订单|订单确认/i.test(value)) return "before_submit";
  if (/选座购买|选择座位|选座页/i.test(value)) return "seat";
  if (/未开售|即将开售|开售倒计时/i.test(value)) return "not_started";
  if (/全部售罄|全场售罄|无可售票|所有票档.*售罄/i.test(value)) return "sold_out";
  if (/立即购买|立即购票|立即预订/i.test(value)) return "purchase_entry";
  if (/选择观演人|选择购票人/i.test(value)) return "attendee";
  if (/选择票档|票价/i.test(value)) return "ticket";
  if (/选择场次|场次/i.test(value)) return "session";
  if (/选择日期|日期/i.test(value)) return "date";
  return "unknown";
}

export function redactPageText(value: string, sensitiveTexts: readonly string[]): string {
  let result = redactText(value);
  for (const sensitive of sensitiveTexts.filter(Boolean)) {
    result = result.replaceAll(sensitive, "[REDACTED]");
  }
  return result.slice(0, 16_000);
}

function fingerprintFor(url: string, title: string, body: string, candidates: readonly Omit<InteractiveCandidate, "fingerprint">[]): string {
  return createHash("sha256")
    .update(JSON.stringify({
      url,
      title,
      body: body.slice(0, 8_000),
      candidates: candidates.map(({ kind, text, role, source, disabled, unavailable }) => ({
        kind, text, role, source, disabled, unavailable
      }))
    }))
    .digest("hex");
}

async function candidateFromLocator(
  locator: Locator,
  kind: CandidateKind | undefined,
  source: InteractiveCandidate["source"]
): Promise<{ candidate: Omit<InteractiveCandidate, "fingerprint">; locator: Locator } | undefined> {
  try {
    if (!await locator.isVisible()) return undefined;
    const text = ((await locator.innerText().catch(() => "")) || await locator.getAttribute("aria-label") || "")
      .replace(/\s+/g, " ")
      .trim();
    if (!text) return undefined;
    const role = await locator.getAttribute("role")
      || await locator.evaluate((element) => element.tagName.toLowerCase());
    const disabled = await locator.isDisabled().catch(() => false)
      || (await locator.getAttribute("aria-disabled")) === "true";
    return {
      locator,
      candidate: {
        id: `ctl-${randomUUID()}`,
        kind: kind ?? classifyCandidateKind(text, role),
        text,
        role,
        source,
        visible: true,
        disabled,
        unavailable: isUnavailableText(text)
      }
    };
  } catch {
    return undefined;
  }
}

export class PageScanner {
  private fingerprint = "";
  private controls = new Map<string, Locator>();

  async scan(
    page: Page,
    platform: Platform,
    selectorGroups: readonly SelectorGroup[],
    sensitiveTexts: readonly string[] = [],
    captureScreenshot = true
  ): Promise<PageScanResult> {
    const body = (await page.locator("body").innerText({ timeout: 3000 })).slice(0, 20_000);
    const title = await page.title();
    const url = page.url();
    const found: Array<{ candidate: Omit<InteractiveCandidate, "fingerprint">; locator: Locator }> = [];
    const keys = new Set<string>();

    for (const group of selectorGroups) {
      const locator = page.locator(group.selector);
      const count = Math.min(await locator.count(), 100);
      for (let index = 0; index < count; index += 1) {
        const item = await candidateFromLocator(locator.nth(index), group.kind, "specialized");
        if (!item) continue;
        const key = `${item.candidate.kind}:${item.candidate.text}:${item.candidate.role}`;
        if (!keys.has(key)) {
          keys.add(key);
          found.push(item);
        }
      }
    }

    const generic = page.locator("button, a, [role='button'], input[type='button'], input[type='submit'], label");
    const genericCount = Math.min(await generic.count(), 200);
    for (let index = 0; index < genericCount; index += 1) {
      const item = await candidateFromLocator(generic.nth(index), undefined, "generic");
      if (!item) continue;
      const key = `${item.candidate.kind}:${item.candidate.text}:${item.candidate.role}`;
      if (!keys.has(key)) {
        keys.add(key);
        found.push(item);
      }
    }

    const rawCandidates = found.map((item) => item.candidate);
    this.fingerprint = fingerprintFor(url, title, body, rawCandidates);
    this.controls.clear();
    const candidates = found.map(({ candidate, locator }) => {
      const complete = { ...candidate, fingerprint: this.fingerprint };
      this.controls.set(complete.id, locator);
      return complete;
    });
    const safeCandidates = candidates
      .filter((candidate) => !["attendee", "submit", "payment", "captcha"].includes(candidate.kind))
      .map((candidate) => ({
        ...candidate,
        text: redactPageText(candidate.text, sensitiveTexts)
      }));
    let screenshotDataUrl = "";
    if (captureScreenshot) {
      const masks = [
        page.locator("input[type='password'], input[type='tel'], input[name*='phone'], [data-testid*='viewer'], [data-testid*='buyer'], .viewer-item, .buyer-item"),
        ...sensitiveTexts.filter(Boolean).map((text) => page.getByText(text, { exact: false }))
      ];
      const screenshot = await page.screenshot({
        type: "png",
        fullPage: false,
        mask: masks,
        maskColor: "#000000"
      });
      screenshotDataUrl = `data:image/png;base64,${screenshot.toString("base64")}`;
    }
    const snapshot: PageSnapshot = {
      platform,
      url,
      title: redactPageText(title, sensitiveTexts),
      stage: classifyPageStage(body, title),
      fingerprint: this.fingerprint,
      visibleText: redactPageText(body, sensitiveTexts),
      screenshotDataUrl,
      candidates: safeCandidates
    };
    const scanFingerprint = this.fingerprint;
    return {
      snapshot,
      candidates,
      click: (candidateId: string) => this.click(candidateId, scanFingerprint)
    };
  }

  private async click(candidateId: string, fingerprint: string): Promise<boolean> {
    if (fingerprint !== this.fingerprint) return false;
    const locator = this.controls.get(candidateId);
    if (!locator) return false;
    try {
      if (!await locator.isVisible() || await locator.isDisabled().catch(() => false)) return false;
      await locator.click({ timeout: 2000 });
      this.controls.clear();
      this.fingerprint = "";
      return true;
    } catch {
      return false;
    }
  }
}
