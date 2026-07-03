import { mkdir, writeFile } from "node:fs/promises";
import { resolve } from "node:path";
import { chromium } from "playwright-core";

const chromePath = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const expectedUrl = "https://show.bilibili.com/platform/home.html";
const reportDir = resolve("04_tests/test_reports");
const screenshotPath = resolve(reportDir, "20260623_bilibili_desktop_entry_v01.png");
const resultPath = resolve(reportDir, "20260623_bilibili_desktop_entry_v01.json");

await mkdir(reportDir, { recursive: true });

const browser = await chromium.launch({
  executablePath: chromePath,
  headless: true,
  chromiumSandbox: true,
  args: ["--no-proxy-server"]
});

try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 940 } });
  const response = await page.goto(expectedUrl, {
    waitUntil: "domcontentloaded",
    timeout: 30_000
  });
  await page.screenshot({ path: screenshotPath, fullPage: false });

  const result = {
    expectedUrl,
    finalUrl: page.url(),
    title: await page.title(),
    httpStatus: response?.status() ?? null,
    officialDomain: new URL(page.url()).hostname.endsWith("bilibili.com"),
    screenshotPath
  };
  await writeFile(resultPath, `${JSON.stringify(result, null, 2)}\n`, "utf8");
  console.log(JSON.stringify(result));

  if (!result.officialDomain || !result.finalUrl.startsWith("https://show.bilibili.com/")) {
    process.exitCode = 1;
  }
} finally {
  await browser.close();
}

