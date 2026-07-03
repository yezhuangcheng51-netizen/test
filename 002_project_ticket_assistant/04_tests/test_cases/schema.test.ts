import { describe, expect, it } from "vitest";
import { TaskConfigSchema } from "../../02_src/app/shared/types";

const base = {
  saleAt: new Date(Date.now() + 10000).toISOString(),
  quantity: 1,
  datePriorities: ["周六"],
  sessionPriorities: ["全天"],
  ticketPriorities: ["普通票"],
  attendeeDisplayNames: ["张三"],
  stopAt: "before_submit",
  manualLoginConfirmed: true,
  platformRulesConfirmed: false,
  realPageMode: false
};

describe("TaskConfigSchema", () => {
  it("accepts official Damai domain", () => {
    expect(TaskConfigSchema.safeParse({ ...base, platform: "damai", eventUrl: "https://detail.damai.cn/item.htm?id=1" }).success).toBe(true);
  });
  it("accepts official Bilibili domain", () => {
    expect(TaskConfigSchema.safeParse({ ...base, platform: "bilibili", eventUrl: "https://mall.bilibili.com/neul-next/ticket/detail.html?id=1" }).success).toBe(true);
  });
  it("rejects mismatched or third-party domains", () => {
    expect(TaskConfigSchema.safeParse({ ...base, platform: "damai", eventUrl: "https://example.com/item" }).success).toBe(false);
  });
  it("requires policy confirmation for real mode", () => {
    expect(TaskConfigSchema.safeParse({ ...base, platform: "damai", eventUrl: "https://www.damai.cn/", realPageMode: true }).success).toBe(false);
  });
  it("limits the first visual-recognition release to one ticket", () => {
    expect(TaskConfigSchema.safeParse({
      ...base,
      platform: "damai",
      eventUrl: "https://www.damai.cn/",
      quantity: 2
    }).success).toBe(false);
  });
  it("requires exactly one attendee for one ticket", () => {
    expect(TaskConfigSchema.safeParse({
      ...base,
      platform: "damai",
      eventUrl: "https://www.damai.cn/",
      attendeeDisplayNames: ["张三", "李四"]
    }).success).toBe(false);
  });
});
