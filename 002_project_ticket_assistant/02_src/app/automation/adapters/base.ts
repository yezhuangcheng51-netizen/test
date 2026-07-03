import type { Page } from "playwright-core";
import type {
  CandidateKind,
  InteractiveCandidate,
  PageRecognition,
  Platform
} from "../../shared/types.js";
import type { PageScanResult } from "../page-scanner.js";

export interface PageObservation {
  state: "not_started" | "ready" | "sold_out" | "captcha" | "queue" | "risk_control" | "login_required" | "unknown";
  dates: string[];
  sessions: string[];
  tickets: string[];
  attendees: string[];
  beforeSubmit: boolean;
}

export interface PlatformAdapter {
  readonly platform: Platform;
  scan(page: Page, sensitiveTexts?: readonly string[], captureScreenshot?: boolean): Promise<PageScanResult>;
  observe(page: Page): Promise<PageObservation>;
  chooseDate(page: Page, label: string): Promise<boolean>;
  chooseSession(page: Page, label: string): Promise<boolean>;
  chooseTicket(page: Page, label: string, quantity: number): Promise<boolean>;
  chooseAttendees(page: Page, displayNames: readonly string[]): Promise<boolean>;
}

export function classifyBodyText(body: string): PageObservation["state"] {
  const has = (pattern: RegExp) => pattern.test(body);
  return has(/验证码|滑块/) ? "captcha"
    : has(/排队|拥挤|请稍候/) ? "queue"
    : has(/访问异常|操作频繁|风险/) ? "risk_control"
    : has(/登录|请先登录/) ? "login_required"
    : has(/售罄|缺货/) ? "sold_out"
    : has(/立即购买|选座购买|立即购票|提交订单|确认订单/) ? "ready"
    : has(/未开售|即将开售/) ? "not_started"
    : "unknown";
}

export async function visibleTexts(page: Page, selector: string): Promise<string[]> {
  return page.locator(selector).allTextContents().then((items) =>
    items.map((item) => item.replace(/\s+/g, " ").trim()).filter(Boolean)
  );
}

export async function clickExactText(page: Page, label: string): Promise<boolean> {
  const locator = page.getByText(label, { exact: true }).filter({ visible: true }).first();
  if (await locator.count() === 0) return false;
  await locator.click({ timeout: 1500 });
  return true;
}

export function normalizeCandidateText(value: string): string {
  return value.replace(/\s+/g, " ").trim().toLowerCase();
}

export function isUnavailableText(value: string): boolean {
  return /售罄|无票|缺货|不可选|登记|已结束|暂时无货/i.test(value);
}

function textMatches(candidate: string, wanted: string): boolean {
  const normalizedCandidate = normalizeCandidateText(candidate);
  const normalizedWanted = normalizeCandidateText(wanted);
  return normalizedCandidate === normalizedWanted
    || normalizedCandidate.includes(normalizedWanted);
}

export function selectLocalCandidate(
  candidates: readonly InteractiveCandidate[],
  kind: CandidateKind,
  priorities: readonly string[]
): InteractiveCandidate | undefined {
  for (const wanted of priorities) {
    for (const source of ["specialized", "generic"] as const) {
      const matches = candidates.filter((candidate) =>
        candidate.source === source
        && candidate.kind === kind
        && candidate.visible
        && !candidate.disabled
        && !candidate.unavailable
        && !isUnavailableText(candidate.text)
        && textMatches(candidate.text, wanted)
      );
      if (matches.length === 1) return matches[0];
    }
  }
  return undefined;
}

export function validateRecognitionCandidate(
  recognition: PageRecognition,
  candidates: readonly InteractiveCandidate[],
  options: {
    fingerprint: string;
    expectedKind: CandidateKind;
    allowedTexts: readonly string[];
    minimumConfidence: number;
  }
): InteractiveCandidate | undefined {
  if (recognition.takeover || !recognition.candidateId) return undefined;
  if (recognition.confidence < options.minimumConfidence) return undefined;
  const candidate = candidates.find((item) => item.id === recognition.candidateId);
  if (!candidate
    || candidate.fingerprint !== options.fingerprint
    || candidate.kind !== options.expectedKind
    || !candidate.visible
    || candidate.disabled
    || candidate.unavailable
    || isUnavailableText(candidate.text)
  ) return undefined;
  return options.allowedTexts.some((wanted) => textMatches(candidate.text, wanted))
    ? candidate
    : undefined;
}
