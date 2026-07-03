import { describe, expect, it, vi } from "vitest";
import { runBoundedSaleRefresh } from "../../02_src/app/automation/orchestrator";

describe("bounded sale refresh runner", () => {
  it("stops refreshing as soon as a purchase entry appears", async () => {
    const stages = ["not_started", "not_started", "purchase_entry"] as const;
    let index = 0;
    const reload = vi.fn(async () => {});
    const sleep = vi.fn(async () => {});
    const result = await runBoundedSaleRefresh({
      inspect: async () => ({ stage: stages[index++] }),
      reload,
      sleep,
      random: () => 0
    });
    expect(result.stage).toBe("purchase_entry");
    expect(result.refreshCount).toBe(2);
    expect(reload).toHaveBeenCalledTimes(2);
    expect(sleep).toHaveBeenCalledWith(800);
  });

  it("stops immediately on captcha without reloading", async () => {
    const reload = vi.fn(async () => {});
    const result = await runBoundedSaleRefresh({
      inspect: async () => ({ stage: "captcha" }),
      reload,
      sleep: async () => {},
      random: () => 0
    });
    expect(result.stage).toBe("captcha");
    expect(result.refreshCount).toBe(0);
    expect(reload).not.toHaveBeenCalled();
  });

  it("never exceeds fifteen reloads", async () => {
    const reload = vi.fn(async () => {});
    const result = await runBoundedSaleRefresh({
      inspect: async () => ({ stage: "not_started" }),
      reload,
      sleep: async () => {},
      random: () => 0
    });
    expect(result.stage).toBe("not_started");
    expect(result.refreshCount).toBe(15);
    expect(reload).toHaveBeenCalledTimes(15);
  });
});
