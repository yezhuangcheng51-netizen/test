import { safeStorage } from "electron";
import { mkdir, readFile, rm, writeFile } from "node:fs/promises";
import { dirname } from "node:path";

export class CredentialStore {
  constructor(private readonly encryptedFile: string) {}

  async setApiKey(value: string): Promise<void> {
    if (!value.trim()) throw new Error("API Key 不能为空");
    if (!safeStorage.isEncryptionAvailable()) throw new Error("Windows 安全存储不可用");
    await mkdir(dirname(this.encryptedFile), { recursive: true });
    await writeFile(this.encryptedFile, safeStorage.encryptString(value.trim()), { mode: 0o600 });
  }

  async getApiKey(): Promise<string | null> {
    try {
      if (!safeStorage.isEncryptionAvailable()) return null;
      return safeStorage.decryptString(await readFile(this.encryptedFile));
    } catch {
      return null;
    }
  }

  async deleteApiKey(): Promise<void> {
    await rm(this.encryptedFile, { force: true });
  }
}
