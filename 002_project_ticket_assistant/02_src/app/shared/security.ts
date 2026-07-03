import type { TaskEvent } from "./types.js";

const SECRET_PATTERNS = [
  /(?:api[_-]?key|authorization|cookie|token)\s*[:=]\s*[^\s,;]+/gi,
  /\b\d{17}[\dXx]\b/g,
  /\b1\d{10}\b/g
];

export function redactText(value: string): string {
  return SECRET_PATTERNS.reduce((result, pattern) => result.replace(pattern, "[REDACTED]"), value);
}

export function redactEvent(event: TaskEvent): TaskEvent {
  return {
    ...event,
    message: redactText(event.message),
    details: event.details
      ? JSON.parse(redactText(JSON.stringify(event.details))) as Record<string, unknown>
      : undefined
  };
}

export function hasProxyEnvironment(env: NodeJS.ProcessEnv = process.env): boolean {
  return ["HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"]
    .some((key) => Boolean(env[key]?.trim()));
}
