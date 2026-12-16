import { ApiError } from "@/api/client";
import type { AnalyzeResponse, ImpactDecision, ReviewEvent } from "@/api/review";

// 영향 검토 화면의 순수 판단 (화면 밖에서 읽고 시험하기 쉽게 따로 둔다)

/** 한 번의 분석 실행: 보낸 때의 처리 건 번호·버전·입력을 같이 들고 있어 낡았는지 가린다 */
export interface Run extends AnalyzeResponse {
  itemId: number;
  input: string; // 보낼 때의 서비스 영향 및 보완 답변(앞뒤 공백 제외)
}

export interface RunContext {
  itemId: number;
  version: number;
  input: string;
}

export type StaleReason = "item" | "version" | "input";

export const normalizeInput = (value: string) => value.trim();

/** 결과가 지금 화면과 맞지 않는 까닭. 맞으면 null. 낡은 결과는 보여 주되 반영하지 못하게 한다 */
export function staleReason(run: Pick<Run, "itemId" | "version" | "input">, now: RunContext): StaleReason | null {
  if (run.itemId !== now.itemId) return "item";
  if (run.version !== now.version) return "version";
  if (run.input !== normalizeInput(now.input)) return "input";
  return null;
}

/** 늦게 온 응답을 받아들일지: 보낸 뒤 처리 건·버전·입력이 바뀌었거나 더 새 요청이 나갔으면 버린다 */
export function acceptResponse(sent: RunContext & { seq: number }, latest: RunContext & { seq: number }): StaleReason | "superseded" | null {
  if (sent.seq !== latest.seq) return "superseded";
  return staleReason({ itemId: sent.itemId, version: sent.version, input: normalizeInput(sent.input) }, latest);
}

/** 기능이 꺼진 서버(컨트롤러 없음 404, 권한 없음 403): 검토 구역을 그리지 않고 기존 화면을 둔다 */
export const isFeatureOff = (err: unknown) => err instanceof ApiError && (err.status === 404 || err.status === 403);

export type ReviewErrorKind = "cancelled" | "timeout" | "network" | "conflict" | "invalid" | "forbidden" | "notFound" | "server";

/** 오류를 사용자에게 알릴 종류로 나눈다. cancelled는 사람이 멈춘 것이라 오류로 보이지 않는다 */
export function reviewErrorKind(err: unknown): ReviewErrorKind {
  if (err instanceof DOMException) {
    if (err.name === "TimeoutError") return "timeout";
    if (err.name === "AbortError") return "cancelled";
  }
  if (err instanceof ApiError) {
    if (err.status === 409) return "conflict";
    if (err.status === 400 || err.status === 422) return "invalid";
    if (err.status === 403) return "forbidden";
    if (err.status === 404) return "notFound";
    if (err.status === 504 || err.status === 408) return "timeout";
    return "server";
  }
  if (err instanceof TypeError) return "network";
  return "server";
}

/** 서버가 준 오류 코드(있으면 화면 끝에 작게) */
export const errorCodeOf = (err: unknown) => (err instanceof ApiError && err.code !== "UNKNOWN" ? err.code : null);

/** 채택은 원안 그대로 저장하므로 저장할 수 있는 우선순위(NORMAL·URGENT)일 때만 */
export const canAcceptAsIs = (decision: ImpactDecision) => decision !== "REVIEW";

/** 이력은 새 것이 위로. 시각이 같으면 받은 순서를 지킨다 */
export function newestFirst(history: ReviewEvent[]): ReviewEvent[] {
  return history
    .map((event, index) => ({ event, index }))
    .sort((a, b) => (a.event.at === b.event.at ? b.index - a.index : a.event.at < b.event.at ? 1 : -1))
    .map((x) => x.event);
}

const DECISION_ACTIONS: readonly ReviewEvent["action"][] = ["ACCEPT", "EDIT", "HOLD", "CLOSE"];

/** 마지막 사람 결정(채택·수정·보류·종결). 분석 생성·인계만 있으면 null */
export function lastDecision(history: ReviewEvent[]): ReviewEvent | null {
  return newestFirst(history).find((e) => DECISION_ACTIONS.includes(e.action)) ?? null;
}

/** 글자 수: 서버처럼 코드 포인트로 센다 (utils clip과 같은 기준) */
export const charCount = (text: string) => Array.from(text).length;

/** 인계 글 검사: 앞뒤 공백을 뺀 1~max자 */
export const handoffValid = (text: string, max: number) => {
  const length = charCount(text.trim());
  return length >= 1 && length <= max;
};

/** 실행 번호는 길어서 앞 8자만 보인다 */
export const shortRun = (runId: string | null) => (runId ? runId.slice(0, 8) : "");
