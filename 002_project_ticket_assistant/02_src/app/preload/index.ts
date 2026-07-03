import { contextBridge, ipcRenderer } from "electron";
import type {
  AppSettings,
  BrowserSessionStatus,
  ModelConfig,
  ModelTestResult,
  PreflightResult,
  RuntimeStatus,
  TaskConfig
} from "../shared/types.js";

const api = {
  getSettings: (): Promise<AppSettings> => ipcRenderer.invoke("settings:get"),
  saveSettings: (value: ModelConfig & { apiKey?: string }): Promise<AppSettings> =>
    ipcRenderer.invoke("settings:save", value),
  testModel: (): Promise<ModelTestResult> => ipcRenderer.invoke("model:test"),
  preflight: (task: TaskConfig): Promise<PreflightResult> => ipcRenderer.invoke("task:preflight", task),
  start: (task: TaskConfig): Promise<RuntimeStatus> => ipcRenderer.invoke("task:start", task),
  status: (): Promise<RuntimeStatus> => ipcRenderer.invoke("task:status"),
  pause: (): Promise<RuntimeStatus> => ipcRenderer.invoke("task:pause"),
  resume: (): Promise<RuntimeStatus> => ipcRenderer.invoke("task:resume"),
  stop: (): Promise<RuntimeStatus> => ipcRenderer.invoke("task:stop"),
  openLogin: (platform: TaskConfig["platform"]): Promise<boolean> => ipcRenderer.invoke("browser:open-login", platform),
  sessionStatus: (platform: TaskConfig["platform"]): Promise<BrowserSessionStatus> =>
    ipcRenderer.invoke("browser:session-status", platform),
  clearBrowserProfile: (): Promise<BrowserSessionStatus> =>
    ipcRenderer.invoke("browser:clear-profile")
};

contextBridge.exposeInMainWorld("ticketAssistant", api);
export type TicketAssistantApi = typeof api;
