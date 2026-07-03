import { z } from "zod";
import { TaskConfigSchema, type TaskConfig } from "../shared/types.js";
import type { TicketOrchestrator } from "../automation/orchestrator.js";

export const ALLOWED_TOOL_NAMES = [
  "preflight_task",
  "start_task",
  "get_task_status",
  "prepare_current_page",
  "pause_task",
  "resume_task",
  "manual_takeover",
  "stop_task"
] as const;

export type AllowedToolName = typeof ALLOWED_TOOL_NAMES[number];

export const toolSchemas = {
  preflight_task: TaskConfigSchema,
  start_task: TaskConfigSchema,
  get_task_status: z.object({}),
  prepare_current_page: z.object({}),
  pause_task: z.object({}),
  resume_task: z.object({}),
  manual_takeover: z.object({ reason: z.string().min(1) }),
  stop_task: z.object({})
};

export class RestrictedToolRegistry {
  constructor(private readonly orchestrator: TicketOrchestrator) {}

  async call(name: AllowedToolName, input: unknown): Promise<unknown> {
    if (!ALLOWED_TOOL_NAMES.includes(name)) throw new Error(`禁止的工具: ${name}`);
    switch (name) {
      case "preflight_task": return this.orchestrator.preflight(input);
      case "start_task": return this.orchestrator.start(input as TaskConfig);
      case "get_task_status": return this.orchestrator.status();
      case "prepare_current_page": return this.orchestrator.prepareCurrentPage();
      case "pause_task": return this.orchestrator.pause();
      case "resume_task": return this.orchestrator.resume();
      case "manual_takeover": return this.orchestrator.manualTakeover(
        z.object({ reason: z.string().min(1) }).parse(input).reason
      );
      case "stop_task": return this.orchestrator.stop();
    }
  }
}
