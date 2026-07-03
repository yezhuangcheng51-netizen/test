import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { classifyBodyText } from "../../02_src/app/automation/adapters/base";
import { classifyPageStage } from "../../02_src/app/automation/page-scanner";

const root = join(import.meta.dirname, "..", "fixtures");
const cases = [
  ["damai-ready.html", "ready"],
  ["bilibili-ready.html", "ready"],
  ["not-started.html", "not_started"],
  ["sold-out.html", "sold_out"],
  ["captcha.html", "captcha"],
  ["queue.html", "queue"],
  ["risk.html", "risk_control"],
  ["login.html", "login_required"],
  ["unknown.html", "unknown"]
] as const;

describe("offline platform fixtures", () => {
  for (const [file, expected] of cases) {
    it(`${file} -> ${expected}`, () => {
      expect(classifyBodyText(readFileSync(join(root, file), "utf8"))).toBe(expected);
    });
  }
});

describe("visual-recognition page stage fixtures", () => {
  const stageCases = [
    ["purchase-entry.html", "purchase_entry"],
    ["date-session.html", "session"],
    ["ticket-options.html", "ticket"],
    ["attendee.html", "attendee"],
    ["seat.html", "seat"],
    ["before-submit.html", "before_submit"]
  ] as const;
  for (const [file, expected] of stageCases) {
    it(`${file} -> ${expected}`, () => {
      expect(classifyPageStage(readFileSync(join(root, file), "utf8"), "")).toBe(expected);
    });
  }
});
