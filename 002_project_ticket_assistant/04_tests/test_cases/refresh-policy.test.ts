import { describe, expect, it } from "vitest";
import {
  MAX_REFRESH_ATTEMPTS,
  REFRESH_BASE_DELAY_MS,
  REFRESH_JITTER_MS,
  refreshDelayMs
} from "../../02_src/app/automation/orchestrator";

describe("bounded sale refresh policy", () => {
  it("uses a strict limit of fifteen attempts", () => {
    expect(MAX_REFRESH_ATTEMPTS).toBe(15);
  });

  it("uses 800-1300ms delay without exceeding the jitter bound", () => {
    expect(REFRESH_BASE_DELAY_MS).toBe(800);
    expect(REFRESH_JITTER_MS).toBe(500);
    expect(refreshDelayMs(() => 0)).toBe(800);
    expect(refreshDelayMs(() => 0.9999)).toBeGreaterThanOrEqual(1299);
    expect(refreshDelayMs(() => 1)).toBe(1300);
  });
});
