import { z } from "zod";

export const PlatformSchema = z.enum(["damai", "bilibili"]);
export type Platform = z.infer<typeof PlatformSchema>;

export const TaskConfigSchema = z.object({
  platform: PlatformSchema,
  eventUrl: z.string().url(),
  saleAt: z.string().datetime(),
  quantity: z.literal(1),
  datePriorities: z.array(z.string().min(1)).min(1),
  sessionPriorities: z.array(z.string().min(1)).min(1),
  ticketPriorities: z.array(z.string().min(1)).min(1),
  attendeeDisplayNames: z.array(z.string().min(1)).length(1),
  stopAt: z.literal("before_submit"),
  manualLoginConfirmed: z.literal(true),
  platformRulesConfirmed: z.boolean(),
  realPageMode: z.boolean().default(false)
}).superRefine((task, ctx) => {
  const host = new URL(task.eventUrl).hostname.toLowerCase();
  const allowed = task.platform === "damai"
    ? host === "damai.cn" || host.endsWith(".damai.cn")
    : host === "bilibili.com" || host.endsWith(".bilibili.com");
  if (!allowed) {
    ctx.addIssue({ code: "custom", path: ["eventUrl"], message: "活动链接与平台官方域名不匹配" });
  }
  if (task.realPageMode && !task.platformRulesConfirmed) {
    ctx.addIssue({ code: "custom", path: ["platformRulesConfirmed"], message: "启用真实页面前必须确认平台规则" });
  }
});

export type TaskConfig = z.infer<typeof TaskConfigSchema>;

export const ModelConfigSchema = z.object({
  baseUrl: z.string().url(),
  model: z.string().min(1)
});
export type ModelConfig = z.infer<typeof ModelConfigSchema>;

export const PageStageSchema = z.enum([
  "not_started",
  "purchase_entry",
  "date",
  "session",
  "ticket",
  "attendee",
  "seat",
  "before_submit",
  "sold_out",
  "captcha",
  "queue",
  "risk_control",
  "login_required",
  "unknown"
]);
export type PageStage = z.infer<typeof PageStageSchema>;

export const CandidateKindSchema = z.enum([
  "purchase_entry",
  "date",
  "session",
  "ticket",
  "quantity",
  "attendee",
  "submit",
  "payment",
  "captcha",
  "unknown"
]);
export type CandidateKind = z.infer<typeof CandidateKindSchema>;

export interface InteractiveCandidate {
  id: string;
  kind: CandidateKind;
  text: string;
  role: string;
  source: "specialized" | "generic";
  visible: boolean;
  disabled: boolean;
  unavailable: boolean;
  fingerprint: string;
}

export interface PageSnapshot {
  platform: Platform;
  url: string;
  title: string;
  stage: PageStage;
  fingerprint: string;
  visibleText: string;
  screenshotDataUrl: string;
  candidates: InteractiveCandidate[];
}

export const PageRecognitionSchema = z.object({
  stage: PageStageSchema,
  candidateId: z.string().min(1).nullable().optional(),
  confidence: z.number().min(0).max(1),
  reason: z.string().min(1).max(500),
  takeover: z.boolean()
}).strict();
export type PageRecognition = z.infer<typeof PageRecognitionSchema>;

export interface BrowserSessionStatus {
  profileExists: boolean;
  browserOpen: boolean;
  likelyLoggedIn: boolean;
  platform?: Platform;
}

export type TaskState =
  | "idle"
  | "preflight"
  | "waiting_sale"
  | "selecting_date"
  | "selecting_session"
  | "selecting_ticket"
  | "selecting_attendee"
  | "before_submit"
  | "manual_takeover"
  | "paused"
  | "stopped"
  | "failed";

export type StopReason =
  | "captcha"
  | "queue"
  | "risk_control"
  | "login_expired"
  | "unknown_page"
  | "no_allowlisted_option"
  | "user_request"
  | "before_submit";

export interface TaskEvent {
  at: string;
  state: TaskState;
  level: "info" | "warning" | "error" | "success";
  message: string;
  details?: Record<string, unknown>;
}

export interface RuntimeStatus {
  state: TaskState;
  active: boolean;
  platform?: Platform;
  currentSelection?: {
    date?: string;
    session?: string;
    ticket?: string;
    attendees?: string[];
  };
  stopReason?: StopReason;
  refreshCount?: number;
  pageStage?: PageStage;
  recognition?: PageRecognition;
  events: TaskEvent[];
}

export interface PreflightResult {
  ok: boolean;
  checks: Array<{ name: string; ok: boolean; message: string }>;
}

export interface AppSettings extends ModelConfig {
  hasApiKey: boolean;
}

export interface ModelTestResult {
  ok: boolean;
  endpoint: string;
  model: string;
  message: string;
  vision?: boolean;
}
