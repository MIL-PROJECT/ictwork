import { apiFetch } from "@/api/client";
import type { PlusPreview, PlusProvider, PlusResult } from "./plusApi";

export const AGENT_MODES = ["AUTO", "BRIEF", "DOCUMENT", "TREND", "SEARCH"] as const;
export type AgentMode = typeof AGENT_MODES[number];
export const QUESTION_LIMIT = 500;
export interface AgentInput {
  mode: AgentMode;
  text: string;
  provider: PlusProvider;
  model: string;
  previousRunId?: string;
}
export interface AgentResult extends PlusResult {
  mode: AgentMode;
  trace: { tool: string; label: string; count: number; ms: number }[];
  followups: string[];
  scope: string;
}

function post<T>(suffix: string, body: AgentInput & { ticket?: string }, signal: AbortSignal) {
  return apiFetch<T>("/api/ai/plus/agent" + suffix, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body), redirect: "error", cache: "no-store", signal,
  });
}

const isText = (s: unknown): s is string => typeof s === "string";
const nonempty = (s: unknown) => isText(s) && s.trim().length > 0;

export async function previewAgent(input: AgentInput, signal: AbortSignal) {
  if (input.provider === "OLLAMA") throw new Error();
  const preview = await post<PlusPreview>("/preview", input, signal);
  if (preview?.provider !== input.provider || preview.model !== input.model ||
      !nonempty(preview.ticket) || !nonempty(preview.payload) ||
      !Number.isFinite(preview.expiresSeconds) || preview.expiresSeconds <= 0) throw new Error();
  return preview;
}

export async function runAgent(input: AgentInput, signal: AbortSignal, ticket?: string) {
  const external = input.provider !== "OLLAMA";
  if (external && !nonempty(ticket)) throw new Error();
  const r = await post<AgentResult>("", external ? { ...input, ticket } : input, signal);
  // 인용 번호는 원문 배열의 위치다. 잘못된 항목을 걸러 배열 순번을 바꾸지 않는다.
  if (!AGENT_MODES.includes(r?.mode) || (external && r.provider !== input.provider) ||
      ![r.heading, r.scope, r.provider, r.model, r.draft, r.runId].every(isText) ||
      !Number.isFinite(r.elapsedMs) || (r.warning != null && !isText(r.warning)) ||
      !Array.isArray(r.sources) || !r.sources.every(s => isText(s?.title) && isText(s.detail) && isText(s.href)) ||
      !Array.isArray(r.facts) || !r.facts.every(f => isText(f?.label) && isText(f.value)) ||
      !Array.isArray(r.actions) || !r.actions.every(isText) ||
      !Array.isArray(r.followups) || !r.followups.every(isText) ||
      !Array.isArray(r.trace) || !r.trace.every(t => isText(t?.label) && isText(t.tool) && Number.isFinite(t.ms) && Number.isInteger(t.count))) {
    throw new Error();
  }
  return r;
}
