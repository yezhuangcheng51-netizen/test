import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { PLATFORM_HOME_URLS } from "../../02_src/app/shared/platform-urls";

describe("Bilibili desktop ticket entry", () => {
  const orchestrator = readFileSync("02_src/app/automation/orchestrator.ts", "utf8");
  const renderer = readFileSync("02_src/app/renderer/App.tsx", "utf8");

  it("uses the desktop ticket website instead of the mobile-first mall homepage", () => {
    expect(PLATFORM_HOME_URLS.bilibili).toBe("https://show.bilibili.com/platform/home.html");
    expect(orchestrator).toContain("PLATFORM_HOME_URLS[platform]");
    expect(renderer).toContain("PLATFORM_HOME_URLS[platform]");
    expect(orchestrator).not.toContain('"https://mall.bilibili.com/"');
    expect(renderer).not.toContain('"https://mall.bilibili.com/"');
  });
});
