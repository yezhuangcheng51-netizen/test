import { existsSync } from "node:fs";
import { rm } from "node:fs/promises";
import { join, relative, resolve } from "node:path";
import { chromium, type BrowserContext, type Page } from "playwright-core";
import { hasProxyEnvironment } from "../shared/security.js";
import type { BrowserSessionStatus, Platform } from "../shared/types.js";

export const CHROME_PATH = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

export function profilePathForRoot(profileRoot: string): string {
  return join(profileRoot, "chrome-profile");
}

export function profilePathIsSafe(profileRoot: string, profilePath: string): boolean {
  const relativePath = relative(resolve(profileRoot), resolve(profilePath));
  return Boolean(relativePath)
    && relativePath !== ".."
    && !relativePath.startsWith(`..\\`)
    && !relativePath.startsWith("../");
}

export class BrowserController {
  private context?: BrowserContext;
  private page?: Page;
  private lastActionAt = 0;

  constructor(private readonly profileRoot: string) {}

  async launch(): Promise<Page> {
    if (!existsSync(CHROME_PATH)) throw new Error("未找到本机 Google Chrome");
    if (hasProxyEnvironment()) throw new Error("检测到代理环境变量，项目要求国内直连并关闭代理");
    if (!this.context) {
      this.context = await chromium.launchPersistentContext(profilePathForRoot(this.profileRoot), {
        executablePath: CHROME_PATH,
        headless: false,
        chromiumSandbox: true,
        args: ["--no-proxy-server"],
        proxy: undefined,
        viewport: null
      });
      this.page = this.context.pages()[0] ?? await this.context.newPage();
    }
    return this.page!;
  }

  async fitDesktopWindow(): Promise<void> {
    const page = await this.launch();
    const session = await this.context!.newCDPSession(page);
    const { windowId } = await session.send("Browser.getWindowForTarget") as { windowId: number };
    const bounds = {
      left: 70,
      top: 50,
      width: 1440,
      height: 940,
      windowState: "normal" as const
    };
    await session.send("Browser.setWindowBounds", { windowId, bounds });
    await session.detach();
  }

  async safeAction<T>(action: () => Promise<T>): Promise<T> {
    const wait = Math.max(0, 800 - (Date.now() - this.lastActionAt));
    if (wait) await new Promise((resolve) => setTimeout(resolve, wait));
    const result = await action();
    this.lastActionAt = Date.now();
    return result;
  }

  async close(): Promise<void> {
    await this.context?.close();
    this.context = undefined;
    this.page = undefined;
  }

  async sessionStatus(platform?: Platform): Promise<BrowserSessionStatus> {
    const profilePath = profilePathForRoot(this.profileRoot);
    let likelyLoggedIn = false;
    if (this.context) {
      const cookies = await this.context.cookies();
      const domain = platform === "bilibili" ? "bilibili.com" : "damai.cn";
      likelyLoggedIn = cookies.some((cookie) => cookie.domain.includes(domain));
    }
    return {
      profileExists: existsSync(profilePath),
      browserOpen: Boolean(this.context),
      likelyLoggedIn,
      platform
    };
  }

  async clearProfile(): Promise<void> {
    await this.close();
    const profilePath = profilePathForRoot(this.profileRoot);
    if (!profilePathIsSafe(this.profileRoot, profilePath)) {
      throw new Error("拒绝清理应用专属目录之外的浏览器数据");
    }
    await rm(profilePath, { recursive: true, force: true });
  }
}
