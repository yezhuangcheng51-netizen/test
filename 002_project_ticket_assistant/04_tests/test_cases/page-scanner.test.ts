import { describe, expect, it } from "vitest";
import {
  classifyCandidateKind,
  classifyPageStage,
  redactPageText
} from "../../02_src/app/automation/page-scanner";

describe("page scanner", () => {
  it("classifies safe purchase stages and prohibited controls", () => {
    expect(classifyCandidateKind("立即购买", "button")).toBe("purchase_entry");
    expect(classifyCandidateKind("提交订单", "button")).toBe("submit");
    expect(classifyCandidateKind("立即支付", "button")).toBe("payment");
    expect(classifyPageStage("验证码 请拖动滑块", "活动")).toBe("captcha");
    expect(classifyPageStage("选择票档 普通票", "活动")).toBe("ticket");
  });

  it("removes attendee names, phone numbers and credential-like text before model calls", () => {
    const value = redactPageText(
      "购票人 张三 手机13800138000 cookie=session-value 普通票",
      ["张三"]
    );
    expect(value).not.toContain("张三");
    expect(value).not.toContain("13800138000");
    expect(value.toLowerCase()).not.toContain("session-value");
    expect(value).toContain("普通票");
  });
});
