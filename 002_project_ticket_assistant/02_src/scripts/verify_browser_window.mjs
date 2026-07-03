import { chromium } from "playwright-core";
import { rm } from "node:fs/promises";
import { join } from "node:path";

const chrome = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const profile = join(process.cwd(), "04_tests", "test_reports", "window_bounds_profile");
await rm(profile, { recursive: true, force: true });

const context = await chromium.launchPersistentContext(profile, {
  executablePath: chrome,
  headless: false,
  chromiumSandbox: true,
  args: ["--no-proxy-server"],
  viewport: { width: 1024, height: 800 }
});
const page = context.pages()[0] ?? await context.newPage();
const session = await context.newCDPSession(page);
const { windowId } = await session.send("Browser.getWindowForTarget");

async function setAndRead(bounds) {
  await session.send("Browser.setWindowBounds", { windowId, bounds });
  await new Promise((resolve) => setTimeout(resolve, 600));
  return (await session.send("Browser.getWindowBounds", { windowId })).bounds;
}

const desktopWeb = await setAndRead({
  left: 70, top: 50, width: 1440, height: 940, windowState: "normal"
});

console.log(JSON.stringify({ damai: desktopWeb, bilibili: desktopWeb }, null, 2));
await session.detach();
await context.close();
await rm(profile, { recursive: true, force: true });
