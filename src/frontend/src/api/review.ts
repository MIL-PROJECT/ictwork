import { apiFetch } from "./client";

// 처리 건 영향 검토 (capstone/contract.md 고정 계약). base = /api/ai/review/{work_item.id}
// 기능이 꺼진 서버는 404·403을 돌려주고, 화면은 기존 상세를 그대로 둔다

/** NORMAL·URGENT는 우선순위 제안, REVIEW는 "확인 필요"(저장용 우선순위가 아님) */
export type ImpactDecision = "NORMAL" | "URGENT" | "REVIEW";
export type ReviewAction = "GENERATE" | "ACCEPT" | "EDIT" | "HOLD" | "CLOSE" | "HANDOFF";
export type ReviewPriority = "NORMAL" | "URGENT";

export interface ImpactResult {
  decision: ImpactDecision;
  quote: string;
  impact: string;
  questions: string[];
  provider: string; // OLLAMA | LOCAL
  model: string;
  fallback: boolean;
  errorCode: string | null;
  latencyMs: number;
  tokensIn: number;
  tokensOut: number;
  promptVersion: string;
}

export interface ReviewEvent {
  action: ReviewAction;
  at: string;
  actor: string;
  note: string;
  decision: ImpactDecision | null;
  priority: ReviewPriority | null;
  runId: string | null;
}

export interface ReviewState {
  history: ReviewEvent[];
  closed: boolean;
  canAnalyze: boolean;
  canClose: boolean;
}

export interface AnalyzeResponse {
  runId: string;
  version: number;
  result: ImpactResult;
}

export interface SimilarItem {
  id: number;
  title: string;
  status: string;
  reason: string;
  href: string;
}

export interface ReviewSupport {
  similar: SimilarItem[];
  draft: string;
  missing: string[];
  facts: string[];
  next: string;
  similarError: string | null;
}

export interface DecideBody {
  version: number;
  runId: string;
  action: "ACCEPT" | "EDIT" | "HOLD";
  priority: ReviewPriority | null;
  note: string;
}

/** 분석 한도: 로컬 모델이 느려도 화면이 끝없이 기다리지 않게 한다 (root 합의 20초) */
export const ANALYZE_TIMEOUT_MS = 20_000;

/** 인계 기록 글자 수 (서버 1~1000자) */
export const HANDOFF_MAX = 1000;

const base = (id: number) => `/api/ai/review/${id}`;
const post = (body: unknown, signal?: AbortSignal): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
  signal,
});

export const fetchReview = (id: number, signal?: AbortSignal) => apiFetch<ReviewState>(base(id), { signal });

export const fetchReviewSupport = (id: number, signal?: AbortSignal) => apiFetch<ReviewSupport>(`${base(id)}/support`, { signal });

export const analyzeImpact = (id: number, body: { version: number; serviceImpact: string }, signal: AbortSignal) =>
  apiFetch<AnalyzeResponse>(`${base(id)}/analyze`, post(body, AbortSignal.any([signal, AbortSignal.timeout(ANALYZE_TIMEOUT_MS)])));

export const decideImpact = (id: number, body: DecideBody) => apiFetch<void>(`${base(id)}/decide`, post(body));

/** 인계 기록: 편집한 초안을 영향 검토 이력(HANDOFF)에 남긴다. canAnalyze일 때만 (기존 지시사항 addNote는 결재 경로 사람 전용이라 쓰지 않음) */
export const recordHandoff = (id: number, body: { version: number; note: string }) => apiFetch<void>(`${base(id)}/handoff`, post(body));

export const closeReview =(id: number, body: { version: number; note: string }) => apiFetch<void>(`${base(id)}/close`, post(body));
