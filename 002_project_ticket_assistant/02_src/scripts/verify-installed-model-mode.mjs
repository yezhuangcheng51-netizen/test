import { chromium } from "playwright-core";

const endpoint = process.argv[2] ?? "http://127.0.0.1:9335";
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
  await page.getByRole("button", { name: "测试模型识别能力" }).click();
  await page.waitForFunction(() => {
    const text = document.body.innerText;
    return text.includes("模型仅支持DOM文本识别")
      || text.includes("视觉模型接口连接成功")
      || text.includes("模型接口失败");
  }, undefined, { timeout: 30_000 });
  const body = await page.locator("body").innerText();
  const result = body.includes("模型仅支持DOM文本识别")
    ? "dom_text"
    : body.includes("视觉模型接口连接成功")
      ? "vision"
      : "failed";
  const message = body.split("\n").find((line) =>
    line.includes("模型仅支持DOM文本识别")
    || line.includes("视觉模型接口连接成功")
    || line.includes("模型接口失败")
  );
  console.log(JSON.stringify({ result, message }, null, 2));
  if (result === "failed") process.exitCode = 1;
} finally {
  await browser.close();
}
