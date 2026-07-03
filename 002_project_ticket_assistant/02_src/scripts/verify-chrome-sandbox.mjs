import { mkdir, rm, writeFile } from "node:fs/promises";
import { resolve } from "node:path";
import { chromium } from "playwright-core";

const projectRoot = resolve(process.cwd());
const reportRoot = resolve(projectRoot, "04_tests", "test_reports");
const profileRoot = resolve(reportRoot, ".chrome-sandbox-verification-profile");
const reportPath = resolve(reportRoot, "chrome_sandbox_verification_20260622.json");
const chromePath = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

if (!profileRoot.startsWith(`${reportRoot}\\`)) {
  throw new Error(`拒绝清理项目测试目录之外的路径: ${profileRoot}`);
}

await mkdir(reportRoot, { recursive: true });
await rm(profileRoot, { recursive: true, force: true });

let context;
try {
  context = await chromium.launchPersistentContext(profileRoot, {
    executablePath: chromePath,
    headless: false,
    chromiumSandbox: true,
    args: ["--no-proxy-server"],
    viewport: null
  });
  const page = context.pages()[0] ?? await context.newPage();
  await page.goto("chrome://version/");
  const commandLine = (await page.locator("#command_line").textContent())?.trim() ?? "";
  const unsupportedFlags = ["--no-sandbox", "--disable-setuid-sandbox"]
    .filter((flag) => commandLine.includes(flag));
  const report = {
    verifiedAt: new Date().toISOString(),
    chromePath,
    chromiumSandbox: true,
    unsupportedFlags,
    passed: unsupportedFlags.length === 0,
    commandLine
  };
  await writeFile(reportPath, `${JSON.stringify(report, null, 2)}\n`, "utf8");
  if (!report.passed) {
    throw new Error(`Chrome 仍包含不受支持的 sandbox 参数: ${unsupportedFlags.join(", ")}`);
  }
  console.log(reportPath);
} finally {
  await context?.close();
  await rm(profileRoot, { recursive: true, force: true });
}
