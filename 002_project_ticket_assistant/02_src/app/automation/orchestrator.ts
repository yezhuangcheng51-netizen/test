import { existsSync } from "node:fs";
import { BrowserController, CHROME_PATH } from "./browser.js";
import { BilibiliAdapter } from "./adapters/bilibili.js";
import { DamaiAdapter } from "./adapters/damai.js";
import {
  selectLocalCandidate,
  validateRecognitionCandidate,
  type PlatformAdapter
} from "./adapters/base.js";
import type { PageScanResult } from "./page-scanner.js";
import { TicketStateMachine } from "./state-machine.js";
import {
  TaskConfigSchema,
  type BrowserSessionStatus,
  type CandidateKind,
  type PageRecognition,
  type PageSnapshot,
  type PageStage,
  type Platform,
  type PreflightResult,
  type RuntimeStatus,
  type StopReason,
  type TaskConfig
} from "../shared/types.js";
import { hasProxyEnvironment } from "../shared/security.js";
import { PLATFORM_HOME_URLS } from "../shared/platform-urls.js";

const adapters = { damai: new DamaiAdapter(), bilibili: new BilibiliAdapter() };

export const MAX_REFRESH_ATTEMPTS = 15;
export const REFRESH_BASE_DELAY_MS = 800;
export const REFRESH_JITTER_MS = 500;
const MINIMUM_MODEL_CONFIDENCE = 0.75;

export interface PageRecognizer {
  recognizePage(snapshot: PageSnapshot): Promise<PageRecognition>;
}

export function refreshDelayMs(random: () => number = Math.random): number {
  return REFRESH_BASE_DELAY_MS + Math.floor(
    Math.max(0, Math.min(1, random())) * REFRESH_JITTER_MS
  );
}

const REFRESH_STOP_STAGES = new Set<PageStage>([
  "purchase_entry", "date", "session", "ticket", "attendee", "seat",
  "before_submit", "sold_out", "captcha", "queue", "risk_control",
  "login_required", "unknown"
]);

export async function runBoundedSaleRefresh(options: {
  inspect: () => Promise<{ stage: PageStage }>;
  reload: () => Promise<void>;
  sleep: (delayMs: number) => Promise<void>;
  random?: () => number;
}): Promise<{ stage: PageStage; refreshCount: number }> {
  let refreshCount = 0;
  while (true) {
    const observation = await options.inspect();
    if (REFRESH_STOP_STAGES.has(observation.stage)) {
      return { stage: observation.stage, refreshCount };
    }
    if (refreshCount >= MAX_REFRESH_ATTEMPTS) {
      return { stage: observation.stage, refreshCount };
    }
    await options.sleep(refreshDelayMs(options.random));
    refreshCount += 1;
    await options.reload();
  }
}

export function canPrepareCurrentPage(state: RuntimeStatus["state"]): boolean {
  return state === "waiting_sale";
}

function isOfficialPlatformUrl(platform: Platform, value: string): boolean {
  try {
    const host = new URL(value).hostname.toLowerCase();
    return platform === "damai"
      ? host === "damai.cn" || host.endsWith(".damai.cn")
      : host === "bilibili.com" || host.endsWith(".bilibili.com");
  } catch {
    return false;
  }
}

const STOP_STAGES: Partial<Record<PageStage, [StopReason, string]>> = {
  captcha: ["captcha", "检测到验证码或滑块，必须人工处理"],
  queue: ["queue", "检测到平台排队或等待室，自动化已停止"],
  risk_control: ["risk_control", "检测到风险控制提示，自动化已停止"],
  login_required: ["login_expired", "登录状态失效，请人工重新登录"],
  sold_out: ["no_allowlisted_option", "当前页面显示无票或全部售罄"],
  unknown: ["unknown_page", "无法可靠识别当前页面，已安全停止"]
};

export class TicketOrchestrator {
  private machine?: TicketStateMachine;
  private browser: BrowserController;
  private recognizer?: PageRecognizer;
  private selection: NonNullable<RuntimeStatus["currentSelection"]> = {};
  private saleTimer?: ReturnType<typeof setTimeout>;
  private refreshCount = 0;
  private pageStage?: PageStage;
  private recognition?: PageRecognition;
  private lastRecognitionFingerprint?: string;

  constructor(profileRoot: string) {
    this.browser = new BrowserController(profileRoot);
  }

  preflight(input: unknown): PreflightResult {
    const parsed = TaskConfigSchema.safeParse(input);
    const checks = [
      { name: "task_config", ok: parsed.success, message: parsed.success ? "任务配置有效" : parsed.error?.issues[0]?.message ?? "配置无效" },
      { name: "chrome", ok: existsSync(CHROME_PATH), message: existsSync(CHROME_PATH) ? "已找到本机 Chrome" : "未找到本机 Chrome" },
      { name: "proxy", ok: !hasProxyEnvironment(), message: hasProxyEnvironment() ? "检测到代理环境变量" : "代理未启用" },
      { name: "manual_login", ok: parsed.success && parsed.data.manualLoginConfirmed, message: "登录必须由用户提前手动完成" },
      { name: "policy_gate", ok: parsed.success && (!parsed.data.realPageMode || parsed.data.platformRulesConfirmed), message: "真实页面模式需要确认平台规则" },
      { name: "quantity", ok: parsed.success && parsed.data.quantity === 1, message: "视觉识别首版数量固定为 1" }
    ];
    return { ok: checks.every((check) => check.ok), checks };
  }

  async start(input: unknown, recognizer?: PageRecognizer): Promise<RuntimeStatus> {
    if (this.machine && !["stopped", "failed"].includes(this.machine.current)) {
      throw new Error("当前已有任务运行，禁止多任务并发");
    }
    const task = TaskConfigSchema.parse(input);
    const preflight = this.preflight(task);
    if (!preflight.ok) throw new Error(preflight.checks.filter((check) => !check.ok).map((check) => check.message).join("；"));
    this.machine = new TicketStateMachine(task);
    this.recognizer = recognizer;
    this.selection = {};
    this.refreshCount = 0;
    this.pageStage = undefined;
    this.recognition = undefined;
    this.lastRecognitionFingerprint = undefined;
    this.machine.transition("preflight", "环境预检通过", "success");
    this.machine.transition("waiting_sale", "等待用户设定的开售时间");

    if (!task.realPageMode) {
      this.machine.requireTakeover("user_request", "真实页面辅助未启用，已切换为人工导航模式");
      return this.status();
    }

    const page = await this.browser.launch();
    await this.browser.fitDesktopWindow();
    await page.goto(task.eventUrl, { waitUntil: "domcontentloaded", timeout: 30_000 });
    this.schedulePrepare();
    return this.status();
  }

  async openLogin(platform: TaskConfig["platform"]): Promise<boolean> {
    const page = await this.browser.launch();
    await this.browser.fitDesktopWindow();
    await page.goto(PLATFORM_HOME_URLS[platform], {
      waitUntil: "domcontentloaded",
      timeout: 30_000
    });
    return true;
  }

  private schedulePrepare(): void {
    if (!this.machine || this.machine.current !== "waiting_sale") return;
    if (this.saleTimer) clearTimeout(this.saleTimer);
    const remaining = new Date(this.machine.task.saleAt).getTime() - Date.now();
    const delay = Math.max(0, Math.min(remaining, 60_000));
    this.saleTimer = setTimeout(() => {
      this.saleTimer = undefined;
      if (!this.machine || this.machine.current !== "waiting_sale") return;
      if (new Date(this.machine.task.saleAt).getTime() > Date.now()) {
        this.schedulePrepare();
        return;
      }
      void this.prepareCurrentPage().catch((error: unknown) => {
        if (this.machine && this.machine.current !== "manual_takeover") {
          this.machine.requireTakeover(
            "unknown_page",
            `页面准备失败：${error instanceof Error ? error.message : String(error)}`
          );
        }
      });
    }, delay);
  }

  private adapter(): PlatformAdapter {
    if (!this.machine) throw new Error("没有活动任务");
    return adapters[this.machine.task.platform];
  }

  private async scan(captureScreenshot = true): Promise<PageScanResult> {
    if (!this.machine) throw new Error("没有活动任务");
    const page = await this.browser.launch();
    const scan = await this.adapter().scan(
      page,
      this.machine.task.attendeeDisplayNames,
      captureScreenshot
    );
    this.pageStage = scan.snapshot.stage;
    if (!isOfficialPlatformUrl(this.machine.task.platform, scan.snapshot.url)) {
      this.machine.requireTakeover("unknown_page", "页面已离开配置平台的官方域名，自动化已停止");
    }
    return scan;
  }

  private stopForStage(stage: PageStage): RuntimeStatus | undefined {
    const stop = STOP_STAGES[stage];
    if (!stop || !this.machine) return undefined;
    this.machine.requireTakeover(stop[0], stop[1]);
    return this.status();
  }

  private async resolveCandidate(
    scan: PageScanResult,
    expectedKind: CandidateKind,
    allowedTexts: readonly string[]
  ) {
    const local = selectLocalCandidate(scan.candidates, expectedKind, allowedTexts);
    if (local) return local;
    if (!this.recognizer || !scan.snapshot.screenshotDataUrl) return undefined;
    if (this.lastRecognitionFingerprint === scan.snapshot.fingerprint) return undefined;
    this.lastRecognitionFingerprint = scan.snapshot.fingerprint;
    try {
      const recognition = await this.recognizer.recognizePage(scan.snapshot);
      this.recognition = recognition;
      if (recognition.takeover) return undefined;
      return validateRecognitionCandidate(recognition, scan.candidates, {
        fingerprint: scan.snapshot.fingerprint,
        expectedKind,
        allowedTexts,
        minimumConfidence: MINIMUM_MODEL_CONFIDENCE
      });
    } catch (error) {
      this.recognition = {
        stage: scan.snapshot.stage,
        confidence: 0,
        reason: error instanceof Error ? error.message : String(error),
        takeover: true
      };
      return undefined;
    }
  }

  private transitionFor(kind: CandidateKind, label: string): void {
    if (!this.machine) return;
    if (kind === "date" && this.machine.current === "waiting_sale") {
      this.machine.transition("selecting_date", `选择日期：${label}`);
    } else if (kind === "session" && this.machine.current === "selecting_date") {
      this.machine.transition("selecting_session", `选择场次：${label}`);
    } else if (kind === "ticket" && this.machine.current === "selecting_session") {
      this.machine.transition("selecting_ticket", `选择票档：${label}`);
    } else if (kind === "attendee" && this.machine.current === "selecting_ticket") {
      this.machine.transition("selecting_attendee", "选择平台已保存的观演人");
    }
  }

  private advanceToBeforeSubmit(message: string): RuntimeStatus {
    if (!this.machine) return this.status();
    if (this.machine.current === "waiting_sale") this.machine.transition("selecting_date", "页面已进入确认流程");
    if (this.machine.current === "selecting_date") this.machine.transition("selecting_session", "页面已进入确认流程");
    if (this.machine.current === "selecting_session") this.machine.transition("selecting_ticket", "页面已进入确认流程");
    if (this.machine.current === "selecting_ticket") this.machine.transition("selecting_attendee", "页面已进入确认流程");
    if (this.machine.current === "selecting_attendee") this.machine.transition("before_submit", message, "success");
    this.machine.requireTakeover("before_submit", "请接管 Chrome，人工处理最终提交、验证码和支付");
    return this.status();
  }

  private async clickConfigured(
    scan: PageScanResult,
    kind: CandidateKind,
    priorities: readonly string[]
  ): Promise<PageScanResult | undefined> {
    const candidate = await this.resolveCandidate(scan, kind, priorities);
    if (!candidate || !this.machine) return undefined;
    this.transitionFor(kind, candidate.text);
    const clicked = await this.browser.safeAction(() => scan.click(candidate.id));
    if (!clicked) return undefined;
    await new Promise((resolve) => setTimeout(resolve, 250));
    const next = await this.scan();
    if (kind === "date") this.selection.date = candidate.text;
    if (kind === "session") this.selection.session = candidate.text;
    if (kind === "ticket") this.selection.ticket = candidate.text;
    return next;
  }

  async prepareCurrentPage(): Promise<RuntimeStatus> {
    if (!this.machine) throw new Error("没有活动任务");
    if (!canPrepareCurrentPage(this.machine.current)) return this.status();
    const page = await this.browser.launch();
    await this.browser.fitDesktopWindow();

    let currentScan: PageScanResult | undefined;
    const refreshResult = await runBoundedSaleRefresh({
      inspect: async () => {
        currentScan = await this.scan(false);
        return { stage: currentScan.snapshot.stage };
      },
      reload: async () => {
        this.refreshCount += 1;
        await page.reload({ waitUntil: "domcontentloaded", timeout: 5_000 }).catch(() => undefined);
      },
      sleep: (delay) => new Promise((resolve) => setTimeout(resolve, delay))
    });
    this.refreshCount = refreshResult.refreshCount;
    if (!currentScan || currentScan.snapshot.stage === "not_started") {
      this.machine.requireTakeover("unknown_page", `已完成 ${this.refreshCount} 次有限刷新，页面仍显示未开售`);
      return this.status();
    }
    const stageStop = this.stopForStage(currentScan.snapshot.stage);
    if (stageStop) return stageStop;
    currentScan = await this.scan();

    if (["before_submit", "seat"].includes(currentScan.snapshot.stage)) {
      return this.advanceToBeforeSubmit("已到达订单提交或选座前，必须人工确认");
    }

    if (currentScan.snapshot.stage === "purchase_entry") {
      const next = await this.clickConfigured(
        currentScan,
        "purchase_entry",
        ["立即购买", "立即购票", "立即预订", "选座购买"]
      );
      if (!next) return this.failSelection("购买入口");
      currentScan = next;
    }

    const dateScan = await this.clickConfigured(currentScan, "date", this.machine.task.datePriorities);
    if (!dateScan) return this.failSelection("日期");
    currentScan = dateScan;
    if (this.stopForStage(currentScan.snapshot.stage)) return this.status();
    if (["before_submit", "seat"].includes(currentScan.snapshot.stage)) {
      return this.advanceToBeforeSubmit("已到达订单提交或选座前，必须人工确认");
    }

    const sessionScan = await this.clickConfigured(currentScan, "session", this.machine.task.sessionPriorities);
    if (!sessionScan) return this.failSelection("场次");
    currentScan = sessionScan;
    if (this.stopForStage(currentScan.snapshot.stage)) return this.status();
    if (["before_submit", "seat"].includes(currentScan.snapshot.stage)) {
      return this.advanceToBeforeSubmit("已到达订单提交或选座前，必须人工确认");
    }

    const ticketScan = await this.clickConfigured(currentScan, "ticket", this.machine.task.ticketPriorities);
    if (!ticketScan) return this.failSelection("票档");
    currentScan = ticketScan;
    if (this.stopForStage(currentScan.snapshot.stage)) return this.status();
    if (["before_submit", "seat"].includes(currentScan.snapshot.stage)) {
      return this.advanceToBeforeSubmit("已到达订单提交或选座前，必须人工确认");
    }

    for (const name of this.machine.task.attendeeDisplayNames) {
      const candidate = selectLocalCandidate(currentScan.candidates, "attendee", [name]);
      if (!candidate) return this.failSelection("观演人");
      this.transitionFor("attendee", name);
      if (!await this.browser.safeAction(() => currentScan!.click(candidate.id))) {
        return this.failSelection("观演人");
      }
      this.selection.attendees = [...(this.selection.attendees ?? []), name];
      await new Promise((resolve) => setTimeout(resolve, 250));
      currentScan = await this.scan();
    }

    if (["before_submit", "seat"].includes(currentScan.snapshot.stage)) {
      return this.advanceToBeforeSubmit("准备完成，禁止自动提交订单");
    }
    this.machine.requireTakeover("unknown_page", "完成白名单选择后未识别到订单确认或选座页面");
    return this.status();
  }

  private failSelection(name: string): RuntimeStatus {
    this.machine!.requireTakeover("unknown_page", `${name}候选缺失、冲突、过期或未通过白名单校验，已停止`);
    return this.status();
  }

  pause(): RuntimeStatus {
    if (this.machine?.current === "waiting_sale") {
      if (this.saleTimer) clearTimeout(this.saleTimer);
      this.saleTimer = undefined;
      this.machine.transition("paused", "用户暂停任务", "warning");
    }
    return this.status();
  }

  resume(): RuntimeStatus {
    if (this.machine?.current === "paused") {
      this.machine.transition("waiting_sale", "用户继续任务");
      this.schedulePrepare();
    }
    return this.status();
  }

  manualTakeover(reason: string): RuntimeStatus {
    if (this.machine && this.machine.current !== "manual_takeover") {
      this.machine.requireTakeover("user_request", `用户请求人工接管：${reason}`);
    }
    return this.status();
  }

  sessionStatus(platform?: Platform): Promise<BrowserSessionStatus> {
    return this.browser.sessionStatus(platform);
  }

  async clearBrowserProfile(): Promise<BrowserSessionStatus> {
    if (this.machine && !["stopped", "failed", "manual_takeover"].includes(this.machine.current)) {
      throw new Error("请先终止当前任务，再清除专用浏览器登录数据");
    }
    await this.browser.clearProfile();
    return this.browser.sessionStatus();
  }

  async stop(): Promise<RuntimeStatus> {
    if (this.saleTimer) clearTimeout(this.saleTimer);
    this.saleTimer = undefined;
    if (this.machine && !["stopped", "failed"].includes(this.machine.current)) {
      if (this.machine.current === "manual_takeover") this.machine.transition("stopped", "任务已终止");
      else this.machine.transition("stopped", "用户终止任务", "warning");
    }
    await this.browser.close();
    return this.status();
  }

  status(): RuntimeStatus {
    return {
      state: this.machine?.current ?? "idle",
      active: Boolean(this.machine && !["idle", "stopped", "failed"].includes(this.machine.current)),
      platform: this.machine?.task.platform,
      currentSelection: this.selection,
      stopReason: this.machine?.reason,
      refreshCount: this.refreshCount,
      pageStage: this.pageStage,
      recognition: this.recognition,
      events: [...(this.machine?.history ?? [])]
    };
  }
}
