import { join } from "node:path";
import { homedir } from "node:os";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { TicketOrchestrator } from "../automation/orchestrator.js";
import { RestrictedToolRegistry } from "./tools.js";
import { createTicketMcpServer } from "./server.js";

const profileRoot = join(process.env.LOCALAPPDATA || homedir(), "TicketPurchaseAssistant");
const orchestrator = new TicketOrchestrator(profileRoot);
const server = createTicketMcpServer(new RestrictedToolRegistry(orchestrator));
await server.connect(new StdioServerTransport());
