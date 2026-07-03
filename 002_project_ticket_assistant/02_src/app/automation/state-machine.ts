import type { StopReason, TaskConfig, TaskEvent, TaskState } from "../shared/types.js";
import { redactEvent } from "../shared/security.js";

const TRANSITIONS: Record<TaskState, readonly TaskState[]> = {
  idle: ["preflight"],
  preflight: ["waiting_sale", "failed", "stopped"],
  waiting_sale: ["selecting_date", "paused", "manual_takeover", "stopped", "failed"],
  selecting_date: ["selecting_session", "manual_takeover", "failed", "stopped"],
  selecting_session: ["selecting_ticket", "manual_takeover", "failed", "stopped"],
  selecting_ticket: ["selecting_attendee", "manual_takeover", "failed", "stopped"],
  selecting_attendee: ["before_submit", "manual_takeover", "failed", "stopped"],
  before_submit: ["manual_takeover", "stopped"],
  manual_takeover: ["stopped"],
  paused: ["waiting_sale", "stopped"],
  stopped: [],
  failed: []
};

export class TicketStateMachine {
  private state: TaskState = "idle";
  private events: TaskEvent[] = [];
  private stopReason?: StopReason;

  constructor(readonly task: TaskConfig) {}

  get current(): TaskState {
    return this.state;
  }

  get history(): readonly TaskEvent[] {
    return this.events;
  }

  transition(next: TaskState, message: string, level: TaskEvent["level"] = "info"): void {
    if (!TRANSITIONS[this.state].includes(next)) {
      throw new Error(`非法状态转换: ${this.state} -> ${next}`);
    }
    this.state = next;
    this.events.push(redactEvent({ at: new Date().toISOString(), state: next, level, message }));
  }

  requireTakeover(reason: StopReason, message: string): void {
    this.stopReason = reason;
    if (this.state !== "manual_takeover") {
      this.transition("manual_takeover", message, "warning");
    }
  }

  get reason(): StopReason | undefined {
    return this.stopReason;
  }
}

export function choosePriority(available: readonly string[], priorities: readonly string[]): string | undefined {
  return priorities.find((wanted) =>
    available.some((candidate) => candidate.trim().toLowerCase() === wanted.trim().toLowerCase())
  );
}
