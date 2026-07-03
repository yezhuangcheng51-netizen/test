import { useEffect, useMemo, useState } from "react";
import type {
  AppSettings,
  BrowserSessionStatus,
  PreflightResult,
  RuntimeStatus,
  TaskConfig
} from "../shared/types";
import { PLATFORM_HOME_URLS } from "../shared/platform-urls";

function toLocalInput(iso: string): string {
  const d = new Date(iso);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

function fromLocalInput(local: string): string {
  return new Date(local).toISOString();
}

const defaultSaleAt = new Date(Date.now() + 60 * 60 * 1000).toISOString();
const initialTask: TaskConfig = {
  platform: "damai",
  eventUrl: "https://www.damai.cn/",
  saleAt: defaultSaleAt,
  quantity: 1,
  datePriorities: ["首日"],
  sessionPriorities: ["全天场"],
  ticketPriorities: ["普通票"],
  attendeeDisplayNames: ["默认观演人"],
  stopAt: "before_submit",
  manualLoginConfirmed: true,
  platformRulesConfirmed: false,
  realPageMode: false
};

const states = ["preflight", "waiting_sale", "selecting_date", "selecting_session", "selecting_ticket", "selecting_attendee", "before_submit"];

export function App() {
  const bridgeAvailable = Boolean(window.ticketAssistant);
  const [task, setTask] = useState(initialTask);
  const [runtime, setRuntime] = useState<RuntimeStatus>({ state: "idle", active: false, events: [] });
  const [preflight, setPreflight] = useState<PreflightResult>();
  const [settings, setSettings] = useState<AppSettings>({ baseUrl: "", model: "", hasApiKey: false });
  const [apiKey, setApiKey] = useState("");
  const [error, setError] = useState("");
  const [modelMessage, setModelMessage] = useState("");
  const [session, setSession] = useState<BrowserSessionStatus>();

  useEffect(() => {
    if (!bridgeAvailable) return;
    void window.ticketAssistant.getSettings()
      .then(setSettings)
      .catch((cause: unknown) => setError(cause instanceof Error ? cause.message : String(cause)));
  }, [bridgeAvailable]);
  useEffect(() => {
    if (!bridgeAvailable) return;
    void window.ticketAssistant.sessionStatus(task.platform).then(setSession).catch(() => {});
  }, [bridgeAvailable, task.platform]);
  useEffect(() => {
    if (!runtime.active) return;
    const id = setInterval(() => void window.ticketAssistant.status().then(setRuntime), 1000);
    return () => clearInterval(id);
  }, [runtime.active]);

  const countdown = useMemo(() => {
    const seconds = Math.max(0, Math.floor((new Date(task.saleAt).getTime() - Date.now()) / 1000));
    return `${String(Math.floor(seconds / 3600)).padStart(2, "0")}:${String(Math.floor(seconds % 3600 / 60)).padStart(2, "0")}:${String(seconds % 60).padStart(2, "0")}`;
  }, [task.saleAt, runtime]);

  const list = (value: string) => value.split(/\n|,/).map((x) => x.trim()).filter(Boolean);
  const update = <K extends keyof TaskConfig>(key: K, value: TaskConfig[K]) => setTask((old) => ({ ...old, [key]: value }));
  const run = async (action: () => Promise<RuntimeStatus | PreflightResult>) => {
    setError("");
    try {
      const result = await action();
      if ("checks" in result) setPreflight(result);
      else setRuntime(result);
      new Audio("data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=").play().catch(() => {});
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : String(cause);
      setError(message.replace(/^Error invoking remote method '[^']+': Error:\s*/, ""));
    }
  };

  const saveModel = async () => {
    setError("");
    setModelMessage("");
    try {
      const saved = await window.ticketAssistant.saveSettings({
        baseUrl: settings.baseUrl,
        model: settings.model,
        apiKey
      });
      setSettings(saved);
      setApiKey("");
      setModelMessage("模型配置已保存");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : String(cause));
    }
  };

  const testModel = async () => {
    setError("");
    setModelMessage("");
    try {
      const result = await window.ticketAssistant.testModel();
      setModelMessage(`${result.message}：${result.model}`);
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : String(cause);
      setError(message.replace(/^Error invoking remote method '[^']+': Error:\s*/, ""));
    }
  };

  const openLogin = async () => {
    setError("");
    try {
      await window.ticketAssistant.openLogin(task.platform);
      setSession(await window.ticketAssistant.sessionStatus(task.platform));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : String(cause));
    }
  };

  const clearProfile = async () => {
    if (!window.confirm("将关闭助手启动的 Chrome，并清除其中的大麦和会员购登录状态。不会影响日常 Chrome。是否继续？")) return;
    setError("");
    try {
      setSession(await window.ticketAssistant.clearBrowserProfile());
      setRuntime({ state: "idle", active: false, events: [] });
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : String(cause));
    }
  };

  if (!bridgeAvailable) {
    return <main className="bridge-error">
      <div>
        <span className="eyebrow">STARTUP DIAGNOSTIC</span>
        <h1>漫展购票辅助无法初始化</h1>
        <p>Electron 安全桥接未加载。请重新安装最新版本；如果问题仍然存在，请提供应用错误日志。</p>
        <code>window.ticketAssistant is unavailable</code>
      </div>
    </main>;
  }

  return <main className="app-shell">
    <header className="topbar">
      <div><span className="eyebrow">HUMAN-IN-THE-LOOP</span><h1>漫展购票辅助</h1></div>
      <div className="safety-chip"><span /> 提交与支付始终人工完成</div>
    </header>

    <section className="hero">
      <div>
        <p>大麦 · 哔哩哔哩会员购</p>
        <h2>把准备工作交给 Agent，<br />把最终决定留给你。</h2>
      </div>
      <div className="countdown"><small>距离设定开售时间</small><strong>{countdown}</strong><span>{runtime.state}</span></div>
    </section>

    {error && <div className="alert error">{error}</div>}

    <div className="grid">
      <section className="panel task-panel">
        <div className="panel-title"><span>01</span><h3>任务配置</h3></div>
        <div className="segmented">
          {(["damai", "bilibili"] as const).map((platform) =>
            <button key={platform} className={task.platform === platform ? "active" : ""} onClick={() => {
              update("platform", platform);
              update("eventUrl", PLATFORM_HOME_URLS[platform]);
            }}>{platform === "damai" ? "大麦" : "哔哩哔哩会员购"}</button>)}
        </div>
        <label>活动链接<input value={task.eventUrl} onChange={(e) => update("eventUrl", e.target.value)} /></label>
        <div className="row">
          <label>开售时间<input type="datetime-local" value={toLocalInput(task.saleAt)} onChange={(e) => update("saleAt", fromLocalInput(e.target.value))} /></label>
          <label>数量<input type="number" min="1" max="1" value={task.quantity} disabled /></label>
        </div>
        <div className="row three">
          <label>日期优先级<textarea value={task.datePriorities.join("\n")} onChange={(e) => update("datePriorities", list(e.target.value))} placeholder={"首日\n次日\n12月24日"} rows={3} /><span className="hint">{task.datePriorities.length} 个优先级，换行分隔</span></label>
          <label>场次优先级<textarea value={task.sessionPriorities.join("\n")} onChange={(e) => update("sessionPriorities", list(e.target.value))} placeholder={"全天场\n上午场\n晚场"} rows={3} /><span className="hint">{task.sessionPriorities.length} 个优先级，换行分隔</span></label>
          <label>票档优先级<textarea value={task.ticketPriorities.join("\n")} onChange={(e) => update("ticketPriorities", list(e.target.value))} placeholder={"普通票\nVIP票\n早鸟票"} rows={3} /><span className="hint">{task.ticketPriorities.length} 个优先级，换行分隔</span></label>
        </div>
        <label>平台已保存观演人显示名（仅1名）<textarea value={task.attendeeDisplayNames.join("\n")} onChange={(e) => update("attendeeDisplayNames", list(e.target.value).slice(0, 1))} placeholder="如：张三" rows={2} /><span className="hint">填写平台已保存的显示名，与页面文本完全一致</span></label>
        <div className="checks">
          <label><input type="checkbox" checked={task.manualLoginConfirmed} onChange={(e) => update("manualLoginConfirmed", e.target.checked as true)} /> 我已在 Chrome 中手动登录</label>
          <label><input type="checkbox" checked={task.platformRulesConfirmed} onChange={(e) => update("platformRulesConfirmed", e.target.checked)} /> 我已确认当前平台规则允许此辅助方式</label>
          <label><input type="checkbox" checked={task.realPageMode} onChange={(e) => update("realPageMode", e.target.checked)} /> 启用真实页面辅助（默认关闭）</label>
        </div>
      </section>

      <aside className="side-stack">
        <section className="panel">
          <div className="panel-title"><span>02</span><h3>环境预检</h3></div>
          <button className="secondary" onClick={() => void openLogin()}>打开登录页面</button>
          <div className="session-state">
            <span>专用浏览器数据：{session?.profileExists ? "已保留" : "未创建"}</span>
            <span>浏览器：{session?.browserOpen ? "已打开" : "已关闭"}</span>
            <span>登录推测：{session?.likelyLoggedIn ? "存在平台 Cookie" : "需在打开后确认"}</span>
          </div>
          <button className="danger compact" onClick={() => void clearProfile()}>清除专用浏览器登录数据</button>
          <button className="primary" onClick={() => void run(() => window.ticketAssistant.preflight(task))}>运行预检</button>
          <div className="check-list">{preflight?.checks.map((check) =>
            <div key={check.name} className={check.ok ? "ok" : "bad"}><i>{check.ok ? "✓" : "!"}</i><span>{check.message}</span></div>)}</div>
        </section>

        <section className="panel">
          <div className="panel-title"><span>03</span><h3>模型连接</h3></div>
          <label>Base URL<input value={settings.baseUrl} onChange={(e) => setSettings({ ...settings, baseUrl: e.target.value })} /></label>
          <label>模型<input value={settings.model} onChange={(e) => setSettings({ ...settings, model: e.target.value })} /></label>
          <label>API Key<input type="password" placeholder={settings.hasApiKey ? "已由 Windows 安全存储加密" : "使用 Windows DPAPI 加密保存"} value={apiKey} onChange={(e) => setApiKey(e.target.value)} /></label>
          <button className="secondary" onClick={() => void saveModel()}>保存模型配置</button>
          <button className="secondary" onClick={() => void testModel()}>测试模型识别能力</button>
          {modelMessage && <div className="model-success">{modelMessage}</div>}
        </section>
      </aside>
    </div>

    <section className="panel execution">
      <div className="panel-title"><span>04</span><h3>执行与人工接管</h3></div>
      <div className="timeline">{states.map((state, index) => {
        const current = Math.max(0, states.indexOf(runtime.state));
        return <div className={index <= current && runtime.state !== "idle" ? "done" : ""} key={state}><b>{index + 1}</b><span>{state}</span></div>;
      })}</div>
      <div className="actions">
        <button className="primary start" onClick={() => void run(() => window.ticketAssistant.start(task))}>启动任务</button>
        <button className="secondary" onClick={() => void run(() => window.ticketAssistant.pause())}>暂停</button>
        <button className="secondary" onClick={() => void run(() => window.ticketAssistant.resume())}>继续</button>
        <button className="danger" onClick={() => void run(() => window.ticketAssistant.stop())}>终止</button>
      </div>
      <div className="runtime-metrics">
        <span>页面阶段：{runtime.pageStage ?? "未识别"}</span>
        <span>有限刷新：{runtime.refreshCount ?? 0} / 15</span>
        <span>识别置信度：{runtime.recognition ? `${Math.round(runtime.recognition.confidence * 100)}%` : "未调用模型"}</span>
        <span>接管原因：{runtime.stopReason ?? "无"}</span>
      </div>
      {runtime.recognition && <div className="recognition-result">
        <strong>视觉模型判断</strong>
        <span>{runtime.recognition.reason}</span>
        <small>候选控件：{runtime.recognition.candidateId ?? "无"}；模型只提出候选，本地控制器负责校验。</small>
      </div>}
      <div className="log">
        {runtime.events.length === 0 ? <p>等待任务启动。日志不会记录 Cookie、Token、证件或手机号。</p> :
          runtime.events.slice().reverse().map((event, i) =>
            <div key={`${event.at}-${i}`}><time>{new Date(event.at).toLocaleTimeString()}</time><span className={event.level}>{event.message}</span></div>)}
      </div>
    </section>
  </main>;
}
