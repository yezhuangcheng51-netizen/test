import { extractFile, listPackage } from "@electron/asar";

const asarPath =
  "C:\\Users\\96961\\AppData\\Local\\Programs\\ticket-purchase-assistant\\resources\\app.asar";
const desktopEntry = "https://show.bilibili.com/platform/home.html";
const oldMallDefault = "https://mall.bilibili.com/";

const packageJson = JSON.parse(extractFile(asarPath, "package.json").toString("utf8"));
const files = listPackage(asarPath);
const mainPath = files.find((file) => file.replaceAll("\\", "/").endsWith("/dist-electron/main/index.js"));
if (!mainPath) {
  throw new Error(
    `Installed main bundle was not found in app.asar. Candidates: ${
      files.filter((file) => file.includes("main")).slice(0, 10).join(", ")
    }`
  );
}
const archiveMainPath = mainPath.replace(/^\\/, "");
const main = extractFile(asarPath, archiveMainPath).toString("utf8");
const javascript = files
  .filter((file) => {
    const normalized = file.replaceAll("\\", "/");
    return normalized.endsWith(".js")
      && (normalized.startsWith("/dist/") || normalized.startsWith("/dist-electron/"));
  })
  .map((file) => extractFile(asarPath, file.replace(/^\\/, "")).toString("utf8"))
  .join("\n");

const result = {
  version: packageJson.version,
  desktopEntryPresent: javascript.includes(desktopEntry),
  oldMallDefaultPresent: javascript.includes(oldMallDefault),
  mainUsesPlatformMap: main.includes("PLATFORM_HOME_URLS")
};

console.log(JSON.stringify(result));

if (
  result.version !== "0.2.2" ||
  !result.desktopEntryPresent ||
  result.oldMallDefaultPresent
) {
  process.exitCode = 1;
}
