import { describe, expect, it, vi } from "vitest";
import {
  OpenAICompatibleHarness,
  chatEndpoint,
  pageRecognitionSchema
} from "../../02_src/app/harness/openai-compatible";
import type { PageSnapshot } from "../../02_src/app/shared/types";

const snapshot: PageSnapshot = {
  platform: "damai",
  url: "https://detail.damai.cn/item.htm?id=1",
  title: "测试活动",
  stage: "ticket",
  fingerprint: "fingerprint-1",
  visibleText: "票档 普通票",
  screenshotDataUrl: "data:image/png;base64,AA==",
  candidates: [{
    id: "ctl-1",
    kind: "ticket",
    text: "普通票",
    role: "button",
    source: "specialized",
    visible: true,
    disabled: false,
    unavailable: false,
    fingerprint: "fingerprint-1"
  }]
};

describe("OpenAICompatibleHarness", () => {
  it("normalizes OpenAI-compatible chat endpoints", () => {
    expect(chatEndpoint("https://api.deepseek.com")).toBe("https://api.deepseek.com/chat/completions");
    expect(chatEndpoint("https://example.com/v1/")).toBe("https://example.com/v1/chat/completions");
  });

  it("sends a screenshot and bounded DOM summary for structured recognition", async () => {
    const fetcher = vi.fn(async (_url: string | URL | Request, init?: RequestInit) => {
      const body = JSON.parse(String(init?.body));
      expect(body.messages[1].content[0].type).toBe("text");
      expect(body.messages[1].content[1]).toEqual({
        type: "image_url",
        image_url: { url: snapshot.screenshotDataUrl }
      });
      expect(body.response_format.json_schema.schema).toEqual(pageRecognitionSchema);
      expect(JSON.stringify(body)).not.toContain("cookie");
      return new Response(JSON.stringify({
        choices: [{
          message: {
            content: JSON.stringify({
              stage: "ticket",
              candidateId: "ctl-1",
              confidence: 0.92,
              reason: "匹配普通票",
              takeover: false
            })
          }
        }]
      }), { status: 200, headers: { "content-type": "application/json" } });
    }) as typeof fetch;
    const harness = new OpenAICompatibleHarness(
      { baseUrl: "https://model.example/v1", model: "vision-model" },
      "test-key",
      fetcher
    );
    await expect(harness.recognizePage(snapshot)).resolves.toMatchObject({
      candidateId: "ctl-1",
      confidence: 0.92
    });
  });

  it("rejects model output containing an unknown control id", async () => {
    const fetcher = vi.fn(async () => new Response(JSON.stringify({
      choices: [{
        message: {
          content: JSON.stringify({
            stage: "ticket",
            candidateId: "unknown",
            confidence: 0.99,
            reason: "unknown",
            takeover: false
          })
        }
      }]
    }), { status: 200, headers: { "content-type": "application/json" } })) as typeof fetch;
    const harness = new OpenAICompatibleHarness(
      { baseUrl: "https://model.example/v1", model: "vision-model" },
      "test-key",
      fetcher
    );
    await expect(harness.recognizePage(snapshot)).rejects.toThrow(/候选控件不存在/);
  });

  it("uses text-only JSON mode for DeepSeek without sending image_url", async () => {
    const fetcher = vi.fn(async (_url: string | URL | Request, init?: RequestInit) => {
      const body = JSON.parse(String(init?.body));
      expect(body.response_format).toEqual({ type: "json_object" });
      expect(typeof body.messages[1].content).toBe("string");
      expect(JSON.stringify(body)).not.toContain("image_url");
      return new Response(JSON.stringify({
        choices: [{
          message: {
            content: JSON.stringify({
              stage: "ticket",
              candidateId: "ctl-1",
              confidence: 0.86,
              reason: "DOM文本匹配普通票",
              takeover: false
            })
          }
        }]
      }), { status: 200, headers: { "content-type": "application/json" } });
    }) as typeof fetch;
    const harness = new OpenAICompatibleHarness(
      { baseUrl: "https://api.deepseek.com", model: "deepseek-v4-pro" },
      "test-key",
      fetcher
    );
    await expect(harness.recognizePage(snapshot)).resolves.toMatchObject({
      candidateId: "ctl-1"
    });
  });

  it("falls back to DOM text when a generic provider rejects image input", async () => {
    let calls = 0;
    const fetcher = vi.fn(async (_url: string | URL | Request, init?: RequestInit) => {
      calls += 1;
      const body = JSON.parse(String(init?.body));
      if (calls === 1) {
        expect(JSON.stringify(body)).toContain("image_url");
        return new Response(JSON.stringify({
          error: { message: "messages[0]: unknown variant `image_url`, expected `text`" }
        }), { status: 400, headers: { "content-type": "application/json" } });
      }
      expect(JSON.stringify(body)).not.toContain("image_url");
      expect(body.response_format).toEqual({ type: "json_object" });
      return new Response(JSON.stringify({
        choices: [{
          message: {
            content: JSON.stringify({
              stage: "ticket",
              candidateId: "ctl-1",
              confidence: 0.8,
              reason: "文本降级",
              takeover: false
            })
          }
        }]
      }), { status: 200, headers: { "content-type": "application/json" } });
    }) as typeof fetch;
    const harness = new OpenAICompatibleHarness(
      { baseUrl: "https://text-only.example/v1", model: "text-model" },
      "test-key",
      fetcher
    );
    await expect(harness.recognizePage(snapshot)).resolves.toMatchObject({
      candidateId: "ctl-1"
    });
    expect(fetcher).toHaveBeenCalledTimes(2);
  });
});
