import { mkdir, readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";
import type { ModelConfig } from "../shared/types.js";

export class SettingsStore {
  private readonly path: string;
  constructor(userData: string) {
    this.path = join(userData, "settings", "model.json");
  }
  async load(): Promise<ModelConfig> {
    try {
      return JSON.parse(await readFile(this.path, "utf8")) as ModelConfig;
    } catch {
      return { baseUrl: "https://api.deepseek.com/v1", model: "deepseek-chat" };
    }
  }
  async save(value: ModelConfig): Promise<void> {
    await mkdir(join(this.path, ".."), { recursive: true });
    await writeFile(this.path, JSON.stringify(value, null, 2), { encoding: "utf8", mode: 0o600 });
  }
}
