import { mkdir, rm, writeFile } from "node:fs/promises";
import { resolve } from "node:path";
import { chromium } from "playwright-core";

const projectRoot = resolve(process.cwd());
const reportRoot = resolve(projectRoot, "04_tests", "test_reports");
const profileRoot = resolve(reportRoot, ".profile-persistence-verification");
const reportPath = resolve(reportRoot, "profile_persistence_verification_20260623.json");
const chromePath = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

if (!profileRoot.startsWith(`${reportRoot}\\`)) {
  throw new Error(`拒绝清理项目测试目录之外的路径: ${profileRoot}`);
}

await mkdir(reportRoot, { recursive: true });
await rm(profileRoot, { recursive: true, force: true });

let first;
let second;
try {
  first = await chromium.launchPersistentContext(profileRoot, {
    executablePath: chromePath,
    headless: false,
    chromiumSandbox: true,
    args: ["--no-proxy-server"],
    viewport: null
  });
  await first.addCookies([{
    name: "ticket_assistant_profile_test",
    value: "persisted",
    domain: "example.com",
    path: "/",
    expires: Math.floor(Date.now() / 1000) + 3600,
    httpOnly: true,
    secure: true,
    sameSite: "Lax"
  }]);
  await first.close();
  first = undefined;

  second = await chromium.launchPersistentContext(profileRoot, {
    executablePath: chromePath,
    headless: false,
    chromiumSandbox: true,
    args: ["--no-proxy-server"],
    viewport: null
  });
  const cookies = await second.cookies("https://example.com/");
  const persisted = cookies.some((cookie) =>
    cookie.name === "ticket_assistant_profile_test"
    && cookie.value === "persisted"
  );
  const report = {
    verifiedAt: new Date().toISOString(),
    profileRoot,
    persisted,
    cookieValueRecorded: false
  };
  await writeFile(reportPath, `${JSON.stringify(report, null, 2)}\n`, "utf8");
  if (!persisted) throw new Error("持久化 Chrome profile 未恢复测试 Cookie");
  console.log(reportPath);
} finally {
  await first?.close();
  await second?.close();
  await rm(profileRoot, { recursive: true, force: true });
}
