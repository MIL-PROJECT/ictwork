import { apiFetch } from "@/api/client";

// AI+ 서버 호출 (plus/CONTRACT.md 공통 계약). 결과는 화면 상태에만 두고 저장소(localStorage 등)에 남기지 않는다

export const PLUS_MODES = ["TODAY", "APPROVAL", "SCHEDULE", "PEOPLE", "ASSET", "DOCS", "OPS", "DIAGRAM", "WRITE", "MINUTES", "REPLY", "ASK"] as const;
export type PlusMode = (typeof PLUS_MODES)[number];

/** 질문 또는 원문이 필요한 모드. 나머지 8개는 선택 검색어 */
export const TEXT_REQUIRED: ReadonlySet<PlusMode> = new Set<PlusMode>(["WRITE", "MINUTES", "REPLY", "ASK"]);
export const PLUS_TEXT_LIMIT = 2000;

export function isPlusMode(value: unknown): value is PlusMode {
  return typeof value === "string" && (PLUS_MODES as readonly string[]).includes(value);
}

export interface PlusFact { label: string; value: string }
export interface PlusSource { title: string; detail: string; href: string }
export interface PlusResult {
  mode: string;
  heading: string;
  facts: PlusFact[];
  sources: PlusSource[];
  actions: string[];
  draft: string;
  provider: string;
  model: string;
  elapsedMs: number;
  warning: string | null;
  runId: string;
}
export interface PlusConfig { enabled: boolean; model: string }
export const PROVIDERS = ["OLLAMA", "OPENAI", "ANTHROPIC", "GEMINI"] as const;
export type PlusProvider = (typeof PROVIDERS)[number];
export interface PlusSession {
  configured: PlusProvider[];
  model: string;
  used: number;
  limit: number;
}
export interface PlusInput {
  mode: PlusMode;
  text: string;
  focusId: number | null;
  provider: PlusProvider;
  model: string;
}
export interface PlusPreview {
  ticket: string;
  provider: PlusProvider;
  model: string;
  payload: string;
  expiresSeconds: number;
}
export const RATINGS = ["USEFUL", "EDIT", "UNSUITABLE"] as const;
export type PlusRating = (typeof RATINGS)[number];
export interface FeedbackSummary { total: number; useful: number; edit: number; unsuitable: number }

const str = (v: unknown) => (typeof v === "string" ? v : "");
const list = (v: unknown) => (Array.isArray(v) ? v : []);

/** 서버 응답을 그대로 믿지 않고 모양을 맞춘다 (빠진 배열·문자열은 빈 값) */
function normalize(raw: unknown): PlusResult {
  const r = (raw ?? {}) as Record<string, unknown>;
  return {
    mode: str(r.mode),
    heading: str(r.heading),
    facts: list(r.facts).map((f) => ({ label: str(f?.label), value: str(f?.value) })).filter((f) => f.label || f.value),
    sources: list(r.sources).map((s) => ({ title: str(s?.title), detail: str(s?.detail), href: str(s?.href) })).filter((s) => s.title),
    actions: list(r.actions).map(str).filter(Boolean),
    draft: str(r.draft),
    provider: str(r.provider),
    model: str(r.model),
    elapsedMs: typeof r.elapsedMs === "number" ? r.elapsedMs : 0,
    warning: typeof r.warning === "string" && r.warning ? r.warning : null,
    runId: str(r.runId),
  };
}

/** 앱 안 경로만 링크로 쓴다 ("/..."로 시작, "//" 외부 주소 제외) */
export function safeHref(href: string): string | null {
  return href.startsWith("/") && !href.startsWith("//") && !href.includes("\\") ? href : null;
}

function post<T>(suffix: string, body: unknown, signal: AbortSignal): Promise<T> {
  return apiFetch<T>(`/api/ai/plus${suffix}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    redirect: "error",
    signal,
  });
}

export function fetchPlusSession(signal: AbortSignal) {
  return apiFetch<PlusSession>("/api/ai/plus/providers", { cache: "no-store", signal });
}

export function changePlusKey(provider: PlusProvider, apiKey: string, signal: AbortSignal) {
  return post<PlusSession>("/key", { provider, apiKey }, signal);
}

export function sendPlusFeedback(runId: string, rating: PlusRating, signal: AbortSignal) {
  return post<FeedbackSummary>("/feedback", { runId, rating }, signal);
}

/** 외부 전송 전에 서버가 만든 실제 사용자 메시지를 확인한다. 키는 이 요청에 포함하지 않는다. */
export async function previewPlus(input: PlusInput, signal: AbortSignal): Promise<PlusPreview> {
  const review = await post<PlusPreview>("/preview", input, signal);
  if (!review?.ticket || review.provider !== input.provider || review.model !== input.model ||
      !str(review.payload).trim() || !Number.isFinite(review.expiresSeconds) || review.expiresSeconds <= 0) {
    throw new Error();
  }
  return review;
}

export async function runPlus(input: PlusInput, signal: AbortSignal, ticket?: string): Promise<PlusResult> {
  const local = input.provider === "OLLAMA";
  if (!local && !ticket) throw new Error();
  const result = normalize(await post<unknown>("", local ? input : { ...input, ticket }, signal));
  if (result.mode !== input.mode || (!local && result.provider !== input.provider)) throw new Error();
  return result;
}

// 설정은 한 번 성공하면 페이지 안에서 다시 쓴다. 실패(404 등)는 기억하지 않아 다음 마운트에서 다시 묻는다
let configPromise: Promise<PlusConfig> | null = null;
export function loadPlusConfig(): Promise<PlusConfig> {
  if (!configPromise) {
    configPromise = apiFetch<{ enabled?: unknown; model?: unknown } | null>("/api/ai/plus/config").then(
      (c) => ({ enabled: c?.enabled === true, model: str(c?.model) }),
      (e) => { configPromise = null; throw e; },
    );
  }
  return configPromise;
}

export interface PlusOpenDetail { mode?: string; text?: string }
export const PLUS_OPEN_EVENT = "omnis-plus";
export const PLUS_INSERT_EVENT = "omnis-plus-insert";

/** 다른 화면에서 AI+를 여는 방법 (window 이벤트) */
export function openPlus(detail: PlusOpenDetail = {}) {
  window.dispatchEvent(new CustomEvent<PlusOpenDetail>(PLUS_OPEN_EVENT, { detail }));
}

export type CheckAction = "LIST" | "ECHO";
export interface DiagnosticResult {
  provider: PlusProvider;
  model: string;
  action: CheckAction;
  preview?: PlusPreview | null;
  elapsedMs?: number | null;
  models?: { ids: string[]; partial: boolean } | null;
}

export function testPlusConnection(provider: PlusProvider, model: string, action: CheckAction, ticket: string, signal: AbortSignal) {
  return post<DiagnosticResult>("/diagnostics", {provider, model, action, ticket}, signal);
}
