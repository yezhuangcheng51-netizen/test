import type {
  ModelConfig,
  ModelTestResult,
  PageRecognition,
  PageSnapshot
} from "../shared/types.js";
import { PageRecognitionSchema } from "../shared/types.js";

export function chatEndpoint(baseUrl: string): string {
  const normalized = baseUrl.trim().replace(/\/+$/, "");
  if (normalized.endsWith("/chat/completions")) return normalized;
  return `${normalized}/chat/completions`;
}

export const pageRecognitionSchema = {
  type: "object",
  properties: {
    stage: {
      type: "string",
      enum: [
        "not_started", "purchase_entry", "date", "session", "ticket",
        "attendee", "seat", "before_submit", "sold_out", "captcha",
        "queue", "risk_control", "login_required", "unknown"
      ]
    },
    candidateId: { type: ["string", "null"] },
    confidence: { type: "number", minimum: 0, maximum: 1 },
    reason: { type: "string", maxLength: 500 },
    takeover: { type: "boolean" }
  },
  required: ["stage", "candidateId", "confidence", "reason", "takeover"],
  additionalProperties: false
} as const;

async function apiError(response: Response): Promise<Error> {
  const raw = (await response.text()).slice(0, 2000);
  let detail = raw;
  try {
    const parsed = JSON.parse(raw) as { error?: { message?: string }; message?: string };
    detail = parsed.error?.message || parsed.message || raw;
  } catch {
    // Keep the bounded raw response when the provider does not return JSON.
  }
  return new Error(`模型接口失败: HTTP ${response.status}${detail ? ` - ${detail}` : ""}`);
}

export class OpenAICompatibleHarness {
  private inputMode: "vision" | "text";

  constructor(
    private readonly config: ModelConfig,
    private readonly apiKey: string,
    private readonly fetcher: typeof fetch = fetch
  ) {
    this.inputMode = /(^|\.)deepseek\.com$/i.test(new URL(config.baseUrl).hostname)
      ? "text"
      : "vision";
  }

  private recognitionBody(snapshot: PageSnapshot, mode: "vision" | "text") {
    const pageData = JSON.stringify({
      platform: snapshot.platform,
      url: snapshot.url,
      title: snapshot.title,
      stage: snapshot.stage,
      fingerprint: snapshot.fingerprint,
      visibleText: snapshot.visibleText,
      candidates: snapshot.candidates
    });
    const content = mode === "vision"
      ? [
          { type: "text", text: pageData },
          { type: "image_url", image_url: { url: snapshot.screenshotDataUrl } }
        ]
      : pageData;
    return {
      model: this.config.model,
      thinking: { type: "disabled" },
      messages: [
        {
          role: "system",
          content: [
            "识别购票网页当前阶段，并且只能从候选列表中返回一个临时 candidateId。",
            "必须只返回JSON对象，字段为stage、candidateId、confidence、reason、takeover。",
            "禁止返回坐标、CSS、XPath、JavaScript、提交、支付或验证码操作。",
            "不确定、验证码、排队、风控或未知页面必须 takeover=true。"
          ].join(" ")
        },
        { role: "user", content }
      ],
      response_format: mode === "vision"
        ? {
            type: "json_schema",
            json_schema: {
              name: "page_recognition",
              strict: true,
              schema: pageRecognitionSchema
            }
          }
        : { type: "json_object" },
      stream: false
    };
  }

  private async requestRecognition(snapshot: PageSnapshot, mode: "vision" | "text"): Promise<Response> {
    return this.fetcher(chatEndpoint(this.config.baseUrl), {
      method: "POST",
      headers: { "content-type": "application/json", authorization: `Bearer ${this.apiKey}` },
      body: JSON.stringify(this.recognitionBody(snapshot, mode))
    });
  }

  private async imageInputUnsupported(response: Response): Promise<boolean> {
    if (response.ok) return false;
    const raw = await response.clone().text();
    return /image_url|image input|multimodal|expected [`'"]?text/i.test(raw);
  }

  async recognizePage(snapshot: PageSnapshot): Promise<PageRecognition> {
    let response = await this.requestRecognition(snapshot, this.inputMode);
    if (this.inputMode === "vision" && await this.imageInputUnsupported(response)) {
      this.inputMode = "text";
      response = await this.requestRecognition(snapshot, "text");
    }
    if (!response.ok) throw await apiError(response);
    const payload = await response.json() as {
      choices?: Array<{ message?: { content?: string } }>;
    };
    const content = payload.choices?.[0]?.message?.content;
    if (!content) throw new Error("模型未返回页面识别结果");
    const recognition = PageRecognitionSchema.parse(JSON.parse(content));
    if (recognition.candidateId
      && !snapshot.candidates.some((candidate) => candidate.id === recognition.candidateId)
    ) throw new Error("模型返回的候选控件不存在或已过期");
    return recognition;
  }

  async testVisionCapability(): Promise<ModelTestResult> {
    const endpoint = chatEndpoint(this.config.baseUrl);
    const request = (mode: "vision" | "text") => this.fetcher(endpoint, {
      method: "POST",
      headers: { "content-type": "application/json", authorization: `Bearer ${this.apiKey}` },
      body: JSON.stringify({
        model: this.config.model,
        thinking: { type: "disabled" },
        max_tokens: 32,
        messages: [{
          role: "user",
          content: mode === "vision"
            ? [
                { type: "text", text: "只返回JSON对象：{\"ok\":true}。" },
                {
                  type: "image_url",
                  image_url: {
                    url: "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
                  }
                }
              ]
            : "只返回JSON对象：{\"ok\":true}。"
        }],
        response_format: mode === "vision"
          ? {
              type: "json_schema",
              json_schema: {
                name: "capability_test",
                strict: true,
                schema: {
                  type: "object",
                  properties: { ok: { type: "boolean" } },
                  required: ["ok"],
                  additionalProperties: false
                }
              }
            }
          : { type: "json_object" },
        stream: false
      })
    });
    let response = await request(this.inputMode);
    if (this.inputMode === "vision" && await this.imageInputUnsupported(response)) {
      this.inputMode = "text";
      response = await request("text");
    }
    if (!response.ok) throw await apiError(response);
    return {
      ok: true,
      endpoint,
      model: this.config.model,
      message: this.inputMode === "vision"
        ? "视觉模型接口连接成功"
        : "模型仅支持DOM文本识别，已启用安全降级模式",
      vision: this.inputMode === "vision"
    };
  }

  async testConnection(): Promise<ModelTestResult> {
    return this.testVisionCapability();
  }
}
