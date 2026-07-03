import { existsSync, readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

describe("packaged preload contract", () => {
  it("main loads a CommonJS preload", () => {
    const source = readFileSync("02_src/app/main/index.ts", "utf8");
    expect(source).toContain("../preload/index.cjs");
  });

  it("build script emits CommonJS instead of an ESM preload", () => {
    const pkg = JSON.parse(readFileSync("package.json", "utf8")) as {
      scripts: Record<string, string>;
    };
    expect(pkg.scripts["build:preload"]).toContain("--format=cjs");
    expect(pkg.scripts["build:preload"]).toContain("index.cjs");
  });

  it("built preload contains Electron require and no top-level ESM import", () => {
    if (!existsSync("dist-electron/preload/index.cjs")) return;
    const built = readFileSync("dist-electron/preload/index.cjs", "utf8");
    expect(built).toMatch(/require\(["']electron["']\)/);
    expect(built).not.toMatch(/^import\s/m);
  });
});
