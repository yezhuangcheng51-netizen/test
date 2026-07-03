import { describe, expect, it } from "vitest";
import { canPrepareCurrentPage } from "../../02_src/app/automation/orchestrator";

describe("manual takeover lock", () => {
  it("prevents page preparation from running again after manual takeover", () => {
    expect(canPrepareCurrentPage("manual_takeover")).toBe(false);
  });

  it("allows page preparation only while the task is waiting for sale", () => {
    expect(canPrepareCurrentPage("waiting_sale")).toBe(true);
    expect(canPrepareCurrentPage("paused")).toBe(false);
    expect(canPrepareCurrentPage("stopped")).toBe(false);
  });
});
