import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";
import { ALLOWED_TOOL_NAMES, RestrictedToolRegistry } from "./tools.js";
import type { TaskConfig } from "../shared/types.js";

export function createTicketMcpServer(registry: RestrictedToolRegistry): McpServer {
  const server = new McpServer({ name: "ticket-purchase-assistant", version: "0.2.1" });
  const jsonText = (value: unknown) => ({ content: [{ type: "text" as const, text: JSON.stringify(value) }] });

  server.registerTool("preflight_task", { description: "Validate a ticket task without browser actions.", inputSchema: { task: z.unknown() } },
    async ({ task }) => jsonText(await registry.call("preflight_task", task)));
  server.registerTool("start_task", { description: "Start one allowlisted task. Never submits an order.", inputSchema: { task: z.unknown() } },
    async ({ task }) => jsonText(await registry.call("start_task", task as TaskConfig)));
  server.registerTool("get_task_status", { description: "Read current task state.", inputSchema: {} },
    async () => jsonText(await registry.call("get_task_status", {})));
  server.registerTool("prepare_current_page", { description: "Select allowlisted options and stop before submit.", inputSchema: {} },
    async () => jsonText(await registry.call("prepare_current_page", {})));
  server.registerTool("pause_task", { description: "Pause waiting task.", inputSchema: {} },
    async () => jsonText(await registry.call("pause_task", {})));
  server.registerTool("resume_task", { description: "Resume a paused waiting task.", inputSchema: {} },
    async () => jsonText(await registry.call("resume_task", {})));
  server.registerTool("manual_takeover", { description: "Pause and transfer control to the human user.", inputSchema: { reason: z.string() } },
    async ({ reason }) => jsonText(await registry.call("manual_takeover", { reason })));
  server.registerTool("stop_task", { description: "Stop task and close automated browser session.", inputSchema: {} },
    async () => jsonText(await registry.call("stop_task", {})));

  if (ALLOWED_TOOL_NAMES.some((name) => /submit|pay|captcha|script|network/i.test(name))) {
    throw new Error("MCP tool allowlist contains a prohibited capability");
  }
  return server;
}
