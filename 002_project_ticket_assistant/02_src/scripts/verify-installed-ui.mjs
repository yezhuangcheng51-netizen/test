import { chromium } from "playwright-core";

const endpoint = process.argv[2] ?? "http://127.0.0.1:9334";
let browser;
for (let attempt = 0; attempt < 20; attempt += 1) {
  try {
    browser = await chromium.connectOverCDP(endpoint);
    break;
  } catch {
    await new Promise((resolve) => setTimeout(resolve, 500));
  }
}

if (!browser) throw new Error(`无法连接已安装应用的调试端口: ${endpoint}`);

try {
  const pages = browser.contexts().flatMap((context) => context.pages());
  const page = pages.find((candidate) => candidate.url().startsWith("file:")) ?? pages[0];
  if (!page) throw new Error("已安装应用没有可检查的渲染页面");
  await page.waitForLoadState("domcontentloaded");
  const title = await page.title();
  const body = await page.locator("body").innerText();
  const result = {
    title,
    hasTaskConfiguration: body.includes("任务配置"),
    hasEnvironmentPreflight: body.includes("环境预检"),
    hasModelConnection: body.includes("模型连接"),
    hasVisualModelTest: body.includes("测试模型识别能力"),
    hasSessionCleanup: body.includes("清除专用浏览器登录数据"),
    hasRefreshStatus: body.includes("有限刷新")
  };
  if (!Object.values(result).every(Boolean)) {
    throw new Error(`安装版界面缺少预期内容: ${JSON.stringify(result)}`);
  }
  console.log(JSON.stringify(result, null, 2));
} finally {
  await browser.close();
}
