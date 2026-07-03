import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

describe("desktop web browser layout", () => {
  const source = readFileSync("02_src/app/automation/browser.ts", "utf8");

  it("uses the native desktop viewport for both platforms", () => {
    expect(source).toContain("viewport: null");
    expect(source).not.toMatch(/fitDesktopWindow\([^)]*platform/);
  });

  it("uses one desktop Chrome window size", () => {
    expect(source).toContain("fitDesktopWindow");
    expect(source).toContain("width: 1440");
    expect(source).toContain("height: 940");
  });

  it("enables the Chromium sandbox without adding an unsupported flag", () => {
    expect(source).toContain("chromiumSandbox: true");
    expect(source).not.toContain('"--no-sandbox"');
  });
});
