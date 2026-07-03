import { app, BrowserWindow, ipcMain } from "electron";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { TicketOrchestrator } from "../automation/orchestrator.js";
import { CredentialStore } from "./credentials.js";
import { SettingsStore } from "./settings.js";
import { ModelConfigSchema, TaskConfigSchema } from "../shared/types.js";
import { OpenAICompatibleHarness } from "../harness/openai-compatible.js";

let mainWindow: BrowserWindow | undefined;
let orchestrator: TicketOrchestrator;
let settings: SettingsStore;
let credentials: CredentialStore;

function createWindow(): void {
  mainWindow = new BrowserWindow({
    width: 1320,
    height: 880,
    minWidth: 1120,
    minHeight: 720,
    backgroundColor: "#07111f",
    title: "漫展购票辅助",
    webPreferences: {
      preload: join(import.meta.dirname, "../preload/index.cjs"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      webSecurity: true
    }
  });
  mainWindow.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
  mainWindow.webContents.on("will-navigate", (event, url) => {
    const current = mainWindow?.webContents.getURL();
    if (current && new URL(url).origin !== new URL(current).origin) event.preventDefault();
  });
  const devUrl = process.env.VITE_DEV_SERVER_URL;
  if (devUrl) void mainWindow.loadURL(devUrl);
  else void mainWindow.loadURL(pathToFileURL(join(import.meta.dirname, "../../dist/index.html")).toString());
}

app.whenReady().then(() => {
  orchestrator = new TicketOrchestrator(app.getPath("userData"));
  settings = new SettingsStore(app.getPath("userData"));
  credentials = new CredentialStore(join(app.getPath("userData"), "credentials", "model-key.bin"));
  registerIpc();
  createWindow();
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});

function registerIpc(): void {
  ipcMain.handle("settings:get", async () => {
    const model = await settings.load();
    return { ...model, hasApiKey: Boolean(await credentials.getApiKey()) };
  });
  ipcMain.handle("settings:save", async (_event, input) => {
    const { apiKey, ...modelInput } = input as Record<string, unknown>;
    const model = ModelConfigSchema.parse(modelInput);
    await settings.save(model);
    if (typeof apiKey === "string" && apiKey.trim()) await credentials.setApiKey(apiKey);
    return { ...model, hasApiKey: Boolean(await credentials.getApiKey()) };
  });
  ipcMain.handle("model:test", async () => {
    const apiKey = await credentials.getApiKey();
    if (!apiKey) throw new Error("请先保存 API Key");
    const harness = new OpenAICompatibleHarness(
      ModelConfigSchema.parse(await settings.load()),
      apiKey
    );
    return harness.testVisionCapability();
  });
  ipcMain.handle("task:preflight", (_event, input) => orchestrator.preflight(input));
  ipcMain.handle("task:start", async (_event, input) => {
    const task = TaskConfigSchema.parse(input);
    const apiKey = await credentials.getApiKey();
    if (!apiKey) throw new Error("请先保存国产模型 API Key");
    const harness = new OpenAICompatibleHarness(
      ModelConfigSchema.parse(await settings.load()),
      apiKey
    );
    return orchestrator.start(task, harness);
  });
  ipcMain.handle("task:status", () => orchestrator.status());
  ipcMain.handle("task:pause", () => orchestrator.pause());
  ipcMain.handle("task:resume", () => orchestrator.resume());
  ipcMain.handle("task:stop", () => orchestrator.stop());
  ipcMain.handle("browser:open-login", (_event, platform) => orchestrator.openLogin(platform));
  ipcMain.handle("browser:session-status", (_event, platform) => orchestrator.sessionStatus(platform));
  ipcMain.handle("browser:clear-profile", () => orchestrator.clearBrowserProfile());
}
