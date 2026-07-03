import { describe, expect, it } from "vitest";
import { hasProxyEnvironment, redactText } from "../../02_src/app/shared/security";
import { ALLOWED_TOOL_NAMES } from "../../02_src/app/mcp/tools";

describe("security boundaries", () => {
  it("redacts credentials, phone and id numbers", () => {
    const value = redactText("api_key=secret token=abc 手机 13800138000 身份证 110101199001011234");
    expect(value).not.toContain("secret");
    expect(value).not.toContain("13800138000");
    expect(value).not.toContain("110101199001011234");
  });

  it("detects proxy variables", () => {
    expect(hasProxyEnvironment({ HTTPS_PROXY: "http://127.0.0.1:7890" })).toBe(true);
    expect(hasProxyEnvironment({})).toBe(false);
  });

  it("does not expose prohibited MCP capabilities", () => {
    expect(ALLOWED_TOOL_NAMES.some((name) => /submit|pay|captcha|script|network/i.test(name))).toBe(false);
  });
});
