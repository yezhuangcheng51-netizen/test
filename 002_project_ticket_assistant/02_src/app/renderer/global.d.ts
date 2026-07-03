import type { TicketAssistantApi } from "../preload/index.js";

declare global {
  interface Window {
    ticketAssistant: TicketAssistantApi;
  }
}
export {};
