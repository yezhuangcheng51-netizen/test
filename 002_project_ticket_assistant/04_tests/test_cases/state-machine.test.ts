import { describe, expect, it } from "vitest";
import { choosePriority, TicketStateMachine } from "../../02_src/app/automation/state-machine";
import type { TaskConfig } from "../../02_src/app/shared/types";

const task: TaskConfig = {
  platform: "damai",
  eventUrl: "https://www.damai.cn/item/1",
  saleAt: new Date(Date.now() + 10000).toISOString(),
  quantity: 1,
  datePriorities: ["周六"],
  sessionPriorities: ["全天"],
  ticketPriorities: ["普通票"],
  attendeeDisplayNames: ["张三"],
  stopAt: "before_submit",
  manualLoginConfirmed: true,
  platformRulesConfirmed: false,
  realPageMode: false
};

describe("TicketStateMachine", () => {
  it("rejects illegal transitions", () => {
    const machine = new TicketStateMachine(task);
    expect(() => machine.transition("selecting_ticket", "bad")).toThrow(/非法状态转换/);
  });

  it("requires manual takeover at safety boundaries", () => {
    const machine = new TicketStateMachine(task);
    machine.transition("preflight", "ok");
    machine.transition("waiting_sale", "wait");
    machine.requireTakeover("captcha", "captcha");
    expect(machine.current).toBe("manual_takeover");
    expect(machine.reason).toBe("captcha");
  });

  it("chooses only configured priorities", () => {
    expect(choosePriority(["VIP", "普通票"], ["早鸟票", "普通票"])).toBe("普通票");
    expect(choosePriority(["VIP"], ["普通票"])).toBeUndefined();
  });
});
