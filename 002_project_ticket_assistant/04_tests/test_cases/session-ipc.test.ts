import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

describe("browser session IPC", () => {
  const main = readFileSync("02_src/app/main/index.ts", "utf8");
  const preload = readFileSync("02_src/app/preload/index.ts", "utf8");

  it("exposes session status and profile clearing through the isolated preload bridge", () => {
    expect(main).toContain('ipcMain.handle("browser:session-status"');
    expect(main).toContain('ipcMain.handle("browser:clear-profile"');
    expect(preload).toContain('ipcRenderer.invoke("browser:session-status"');
    expect(preload).toContain('ipcRenderer.invoke("browser:clear-profile"');
  });

  it("starts the deterministic orchestrator with the visual recognizer", () => {
    expect(main).toContain("orchestrator.start(task, harness)");
    expect(main).not.toContain("harness.start(task)");
  });
});
