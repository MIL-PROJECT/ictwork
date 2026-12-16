import {
  analyzeImpact,
  closeReview,
  decideImpact,
  fetchReview,
  fetchReviewSupport,
  HANDOFF_MAX,
  type ImpactDecision,
  recordHandoff,
  type ReviewEvent,
  type ReviewPriority,
  type ReviewState,
  type ReviewSupport,
} from "@/api/review";
import { formatDateTime, TEXTAREA_CLASS } from "@/components/work/format";
import { clip, cn } from "@/utils";
import { type ReactNode, useCallback, useEffect, useId, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import "./review.css";
import {
  acceptResponse,
  canAcceptAsIs,
  charCount,
  errorCodeOf,
  handoffValid,
  isFeatureOff,
  lastDecision,
  newestFirst,
  normalizeInput,
  type ReviewErrorKind,
  reviewErrorKind,
  type Run,
  type RunContext,
  shortRun,
  staleReason,
} from "./reviewState";

/**
 * 처리 건 영향 검토 (capstone/contract.md, design-notes.md): 원문 → 현재 영향 → 결정을 첫 화면 한 줄에,
 * 출처·인계·처리 이력·사후 확인은 접이식으로. 저장은 사람이 채택·수정 후 반영·보류를 고를 때만.
 * 기능이 꺼진 서버(404·403)에서는 아무것도 그리지 않아 기존 상세 화면이 그대로 남는다
 */
export interface ImpactReviewProps {
  itemId: number;
  version: number; // 기존 처리 건 API의 실제 version
  canProcess: boolean; // 처리 건 부서원: 결정 반영 단추를 보인다
  requestContent: string; // 요청 원문(사유)
  requestHref: string; // 요청 상세 주소
  onChanged: () => Promise<void> | void; // 처리 건 다시 읽기
  onManual?: () => void; // 기존 우선순위 바꾸기 창 (분석 없이 직접)
}

type Load<T> = { status: "loading" } | { status: "off" } | { status: "error"; kind: ReviewErrorKind; code: string | null } | { status: "ready"; data: T };
type Failure = { kind: ReviewErrorKind; code: string | null };
type DecideAction = "ACCEPT" | "EDIT" | "HOLD";

const INPUT_MAX = 1000;
const NOTE_MAX = 500;

const failureOf = (err: unknown): Failure => ({ kind: reviewErrorKind(err), code: errorCodeOf(err) });

// 판정마다 도장 색: 긴급은 신호 빨강, 확인 필요는 황토, 일반은 차분한 초록
const STAMP_TONE: Record<ImpactDecision, string> = {
  URGENT: "text-error-700 dark:text-error-400",
  REVIEW: "text-yellow-800 dark:text-yellow-400",
  NORMAL: "text-success-700 dark:text-success-400",
};

export default function ImpactReview({ itemId, version, canProcess, requestContent, requestHref, onChanged, onManual }: ImpactReviewProps) {
  const { t } = useTranslation("review");
  const uid = useId();
  const [review, setReview] = useState<Load<ReviewState>>({ status: "loading" });
  const [support, setSupport] = useState<Load<ReviewSupport>>({ status: "loading" });

  // 분석
  const [input, setInput] = useState("");
  const [run, setRun] = useState<Run | null>(null);
  const [fresh, setFresh] = useState(false);
  const [running, setRunning] = useState(false);
  const [analyzeError, setAnalyzeError] = useState<Failure | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [sourceOpen, setSourceOpen] = useState(false);

  // 결정
  const [form, setForm] = useState<"EDIT" | "HOLD" | null>(null);
  const [editPriority, setEditPriority] = useState<ReviewPriority | null>(null);
  const [decisionNote, setDecisionNote] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState<DecideAction | "HANDOFF" | "CLOSE" | null>(null);
  const [actionError, setActionError] = useState<Failure | null>(null);
  const [decidedRunId, setDecidedRunId] = useState<string | null>(null);

  // 인계: null이면 서버 초안 그대로, 버리면 버린 글을 discarded에 둔다
  const [draft, setDraft] = useState<string | null>(null);
  const [discarded, setDiscarded] = useState<string | null>(null);
  const [handoffError, setHandoffError] = useState<Failure | null>(null);

  const [closeNote, setCloseNote] = useState("");

  const abortRef = useRef<AbortController | null>(null);
  const seqRef = useRef(0);
  const busyRef = useRef(false);
  const reviewSeq = useRef(0);
  const supportSeq = useRef(0);
  // 늦게 온 분석 응답을 지금 화면과 견주기 위한 최신 값 (그린 뒤에 갱신)
  const latestRef = useRef<RunContext>({ itemId, version, input });
  useEffect(() => {
    latestRef.current = { itemId, version, input };
  });

  // 기능이 꺼진 서버로 확인되면 버전이 바뀌어도 다시 묻지 않는다 (403마다 사용자 다시 읽기가 반복되지 않게)
  const offRef = useRef(false);
  // 응답 콜백 안에서만 상태를 바꾼다 (효과에서 불러도 동기 setState가 아니게)
  const loadReview = useCallback(async () => {
    if (offRef.current) return;
    const seq = ++reviewSeq.current;
    await fetchReview(itemId).then(
      (data) => {
        if (seq === reviewSeq.current) setReview({ status: "ready", data });
      },
      (err: unknown) => {
        if (seq !== reviewSeq.current) return;
        if (isFeatureOff(err)) offRef.current = true;
        setReview(isFeatureOff(err) ? { status: "off" } : { status: "error", ...failureOf(err) });
      },
    );
  }, [itemId]);

  const loadSupport = useCallback(async () => {
    const seq = ++supportSeq.current;
    await fetchReviewSupport(itemId).then(
      (data) => {
        if (seq === supportSeq.current) setSupport({ status: "ready", data });
      },
      (err: unknown) => {
        if (seq !== supportSeq.current) return;
        // 근거 조회 실패는 분석·결정과 따로: 이 구역에만 알린다
        setSupport(isFeatureOff(err) ? { status: "off" } : { status: "error", ...failureOf(err) });
      },
    );
  }, [itemId]);

  // 처리 건 버전이 바뀌면(다른 처리·다른 사람) 이력·권한을 다시 읽는다
  useEffect(() => {
    void loadReview();
  }, [loadReview, version]);

  const enabled = review.status === "ready";
  useEffect(() => {
    if (enabled) void loadSupport();
  }, [enabled, loadSupport]);

  // 화면을 떠나면 진행 중 분석을 멈춘다
  useEffect(
    () => () => {
      abortRef.current?.abort(new DOMException("unmount", "AbortError"));
    },
    [],
  );

  const reloadAll = async () => {
    await Promise.all([Promise.resolve(onChanged()), loadReview(), loadSupport()]);
  };

  const analyze = async () => {
    if (abortRef.current || busyRef.current) return; // 겹쳐 누르기 막기
    const text = normalizeInput(input);
    const seq = ++seqRef.current;
    const sent = { itemId, version, input: text, seq };
    const controller = new AbortController();
    abortRef.current = controller;
    setRunning(true);
    setAnalyzeError(null);
    setActionError(null);
    setNotice(null);
    setForm(null);
    setFormError(null);
    setFresh(false);
    try {
      const response = await analyzeImpact(itemId, { version, serviceImpact: text }, controller.signal);
      const verdict = acceptResponse(sent, { ...latestRef.current, seq: seqRef.current });
      if (verdict === "superseded") return;
      if (verdict !== null || response.version !== sent.version) {
        setNotice(t("stale.dropped"));
        return;
      }
      setRun({ ...response, itemId, input: text });
      setFresh(true);
      setEditPriority(response.result.decision === "REVIEW" ? null : response.result.decision);
      setDecisionNote("");
      void loadReview(); // 분석 생성 이력
    } catch (err) {
      if (seq !== seqRef.current) return;
      const failure = failureOf(err);
      if (failure.kind === "cancelled") {
        const reason = controller.signal.reason;
        if (!(reason instanceof DOMException && reason.message === "unmount")) setNotice(t("cancelled"));
        return;
      }
      setAnalyzeError(failure);
      if (failure.kind === "conflict") void reloadAll();
    } finally {
      if (abortRef.current === controller) abortRef.current = null;
      if (seq === seqRef.current) setRunning(false);
    }
  };

  const cancel = () => {
    abortRef.current?.abort(new DOMException("user", "AbortError"));
  };

  const decide = async (action: DecideAction) => {
    if (!run || busyRef.current) return;
    if (staleReason(run, { itemId, version, input }) !== null || decidedRunId === run.runId) return;
    const suggested = run.result.decision;
    const priority: ReviewPriority | null =
      action === "ACCEPT" ? (suggested === "REVIEW" ? null : suggested) : action === "EDIT" ? editPriority : null;
    if (action === "ACCEPT" && priority === null) return;
    const note = decisionNote.trim();
    if (action === "EDIT" && (priority === null || note === "")) {
      setFormError(t("editNoteRequired"));
      return;
    }
    busyRef.current = true;
    setBusy(action);
    setActionError(null);
    setFormError(null);
    try {
      await decideImpact(itemId, { version, runId: run.runId, action, priority, note: action === "ACCEPT" ? "" : note });
      setDecidedRunId(run.runId);
      setForm(null);
      setDecisionNote("");
      setNotice(t(`done.${action}`));
      await reloadAll();
    } catch (err) {
      const failure = failureOf(err);
      setActionError(failure);
      if (failure.kind === "conflict") await reloadAll();
    } finally {
      busyRef.current = false;
      setBusy(null);
    }
  };

  const supportDraft = support.status === "ready" ? support.data.draft : "";
  const draftText = draft ?? supportDraft;
  const draftLength = charCount(draftText);

  const submitHandoff = async () => {
    if (busyRef.current || !handoffValid(draftText, HANDOFF_MAX)) return;
    busyRef.current = true;
    setBusy("HANDOFF");
    setHandoffError(null);
    try {
      await recordHandoff(itemId, { version, note: draftText.trim() });
      setDraft(""); // 같은 인계를 두 번 남기지 않게 비운다
      setDiscarded(null);
      setNotice(t("done.handoff"));
      await Promise.all([loadReview(), Promise.resolve(onChanged())]);
    } catch (err) {
      const failure = failureOf(err);
      setHandoffError(failure);
      if (failure.kind === "conflict") await reloadAll();
    } finally {
      busyRef.current = false;
      setBusy(null);
    }
  };

  const submitClose = async () => {
    if (busyRef.current) return;
    busyRef.current = true;
    setBusy("CLOSE");
    setActionError(null);
    try {
      await closeReview(itemId, { version, note: closeNote.trim() });
      setCloseNote("");
      setNotice(t("done.CLOSE"));
      await reloadAll();
    } catch (err) {
      const failure = failureOf(err);
      setActionError(failure);
      if (failure.kind === "conflict") await reloadAll();
    } finally {
      busyRef.current = false;
      setBusy(null);
    }
  };

  // 기능 꺼짐·아직 모름: 기존 화면만
  if (review.status === "off" || review.status === "loading") return null;

  if (review.status === "error") {
    return (
      <section data-testid="impact-review" data-state="error" className="impact-review omnis-panel rounded-[20px] bg-white px-[22px] py-4 dark:bg-white/3 dark:ring-1 dark:ring-gray-800 dark:ring-inset">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p role="alert" className="text-sm text-gray-700 dark:text-gray-300">
            <strong className="me-2 font-semibold text-gray-900 dark:text-white/90">{t("title")}</strong>
            {t("loadFailed")}
          </p>
          <Btn tone="plain" testId="impact-review-retry" onClick={() => void loadReview()}>
            {t("retry")}
          </Btn>
        </div>
      </section>
    );
  }

  const data = review.data;
  const stale = run ? staleReason(run, { itemId, version, input }) : null;
  const decided = run !== null && decidedRunId === run.runId;
  const result = run?.result ?? null;
  const last = lastDecision(data.history);
  const canDecide = canProcess && !data.closed && result !== null && stale === null && !decided;
  const inputId = `${uid}-input`;
  const inputHelpId = `${uid}-input-help`;

  return (
    <section
      data-testid="impact-review"
      data-state="ready"
      aria-labelledby={`${uid}-title`}
      className="impact-review omnis-panel @container overflow-hidden rounded-[20px] bg-white dark:bg-white/3 dark:ring-1 dark:ring-gray-800 dark:ring-inset"
    >
      <header className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2 px-[22px] pt-4 pb-3">
        <div className="min-w-0">
          <h2 id={`${uid}-title`} className="text-[15.5px] leading-snug font-bold tracking-[-0.3px] text-gray-900 dark:text-white/90">
            {t("title")}
          </h2>
          <p data-guide="" className="mt-0.5 text-xs text-gray-500 dark:text-gray-400">
            {t("subtitle")}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          {data.closed && <Tag tone="muted">{t("closedBadge")}</Tag>}
          {result?.fallback && <Tag tone="warn">{t("fallbackBadge")}</Tag>}
          {result && stale !== null && !decided && <Tag tone="muted">{t("staleBadge")}</Tag>}
        </div>
      </header>

      {/* 첫 화면: 원문 → 현재 영향 → 결정 (넓으면 세 칸, 좁거나 확대하면 차례로 쌓임) */}
      <div
        data-testid={result ? "impact-result" : "impact-empty"}
        data-decision={result?.decision}
        data-run-id={run?.runId}
        data-stale={result ? String(stale !== null) : undefined}
        data-decided={result ? String(decided) : undefined}
        aria-busy={running}
        className="grid grid-cols-1 border-t border-gray-100 dark:border-gray-800 @3xl:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)_minmax(15.5rem,0.9fr)]"
      >
        <Column title={t("columns.source")} id={`${uid}-source`}>
          {/* 인용 원문(요청 증상에서 가져온 구절), 보낸 보완 답변, 요청 원문 전체를 서로 섞지 않고 따로 표시한다 */}
          {result && result.quote ? (
            <>
              <h4 className="mb-1 text-xs text-gray-500 dark:text-gray-400">{t("quoteLabel")}</h4>
              <blockquote data-testid="impact-quote" className="impact-quote">
                {result.quote}
              </blockquote>
            </>
          ) : (
            <p className="impact-prose text-gray-500 dark:text-gray-400">{t(result ? "noQuote" : "sourceBefore")}</p>
          )}
          {run && run.input !== "" && (
            <div className="mt-3">
              <h4 className="mb-1 text-xs text-gray-500 dark:text-gray-400">{t("submittedInput")}</h4>
              <p data-testid="impact-submitted-input" className="impact-prose rounded-lg bg-gray-50 px-3 py-2 whitespace-pre-wrap dark:bg-white/5">
                {run.input}
              </p>
            </div>
          )}
          {sourceOpen && (
            <div id={`${uid}-full-source`} data-testid="impact-source-full" className="impact-prose mt-3 max-h-64 overflow-y-auto rounded-lg bg-gray-50 px-3 py-2.5 whitespace-pre-wrap dark:bg-white/5">
              {requestContent}
            </div>
          )}
          <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm">
            <button
              type="button"
              data-testid="impact-open-source"
              aria-expanded={sourceOpen}
              aria-controls={`${uid}-full-source`}
              onClick={() => setSourceOpen((v) => !v)}
              className="font-medium text-brand-600 underline-offset-2 hover:underline dark:text-brand-300"
            >
              {t(sourceOpen ? "closeSource" : "openSource")}
            </button>
            <Link to={requestHref} className="text-gray-500 underline-offset-2 hover:underline dark:text-gray-400">
              {t("requestPage")}
            </Link>
          </div>
        </Column>

        <Column title={t("columns.impact")} id={`${uid}-impact`} divided>
          {running ? (
            <p role="status" className="impact-prose text-gray-500 dark:text-gray-400">
              {t("impactRunning")}
            </p>
          ) : result ? (
            <>
              {/* 주 표시는 화면이 정한 안전한 문장만. 모델이 쓴 설명은 단정할 수 있어 아래 접힘 안에 "사실 확인 필요"로 따로 둔다 */}
              <p data-testid="impact-text" className="impact-prose whitespace-pre-wrap">
                {result.decision === "REVIEW"
                  ? t("safe.review")
                  : result.quote
                    ? t(`safe.${result.decision}`, { quote: result.quote })
                    : t(`safe.${result.decision}NoQuote`)}
              </p>
              {result.decision !== "REVIEW" && (
                <p data-testid="impact-limit" className="mt-1.5 text-xs text-gray-500 dark:text-gray-400">
                  {t("safe.limit")}
                </p>
              )}
              {result.decision === "REVIEW" && (
                <div className="mt-4">
                  <h4 className="text-sm font-semibold text-gray-800 dark:text-white/90">{t("questionsTitle")}</h4>
                  <ul data-testid="impact-questions" className="impact-prose mt-1.5 list-disc space-y-1 ps-5 marker:text-gray-400">
                    <li>{t("safe.q1")}</li>
                    <li>{t("safe.q2")}</li>
                  </ul>
                  <p data-guide="" className="mt-1.5 text-xs text-gray-500 dark:text-gray-400">
                    {t("questionsHint")}
                  </p>
                </div>
              )}
              {(result.fallback || result.provider === "LOCAL") && (
                <p data-testid="impact-fallback-inline" className="mt-3 rounded-lg bg-yellow-50 px-3 py-2 text-sm text-yellow-900 dark:bg-yellow-500/10 dark:text-yellow-300">
                  {t(result.fallback ? "sources.fallback" : "safe.local")}
                  {result.errorCode && <span className="ms-1 text-xs opacity-80">({t("errors.code", { code: result.errorCode })})</span>}
                </p>
              )}
              {(result.impact.trim() !== "" || result.questions.length > 0) && (
                <details data-testid="impact-model-raw" className="impact-fold mt-3 rounded-lg ring-1 ring-gray-200 ring-inset dark:ring-gray-700">
                  <summary className="flex min-h-9 items-center gap-2 px-3 py-1.5 text-sm font-medium text-gray-700 dark:text-gray-300">
                    <span>{t("model.toggle")}</span>
                    <span className="ms-auto" />
                  </summary>
                  <div className="space-y-2 border-t border-gray-100 px-3 pt-2 pb-3 dark:border-gray-800">
                    <p className="text-xs text-gray-500 dark:text-gray-400">{t("model.help")}</p>
                    {result.impact.trim() !== "" && (
                      <p data-testid="impact-model-text" className="impact-prose whitespace-pre-wrap text-gray-600 dark:text-gray-400">
                        {result.impact}
                      </p>
                    )}
                    {result.questions.length > 0 && (
                      <div>
                        <h4 className="text-xs font-bold text-gray-600 dark:text-gray-400">{t("model.questions")}</h4>
                        <ul data-testid="impact-model-questions" className="impact-prose mt-1 list-disc space-y-0.5 ps-5 text-gray-600 marker:text-gray-400 dark:text-gray-400">
                          {result.questions.map((q, i) => (
                            <li key={i}>{q}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                </details>
              )}
            </>
          ) : (
            <p className="impact-prose text-gray-500 dark:text-gray-400">{t("impactEmpty")}</p>
          )}
        </Column>

        <Column title={t("columns.decision")} id={`${uid}-decision`} divided>
          {result ? (
            <div className="space-y-3">
              <div className="flex flex-wrap items-center gap-3">
                <div data-testid="impact-decision" data-fresh={String(fresh)} className={cn("impact-stamp", STAMP_TONE[result.decision])}>
                  <span className="impact-stamp-head">{t("suggestion")}</span>
                  <span className="impact-stamp-word">{t(`decisions.${result.decision}`)}</span>
                </div>
                <p className="min-w-0 flex-1 basis-40 text-sm text-gray-600 dark:text-gray-400">{t(`decisionHint.${result.decision}`)}</p>
              </div>

              {decided ? (
                <p className="text-sm text-gray-600 dark:text-gray-400">{t("decided")}</p>
              ) : stale !== null ? (
                <p data-testid="impact-stale" role="status" className="rounded-lg bg-yellow-50 px-3 py-2 text-sm text-yellow-900 dark:bg-yellow-500/10 dark:text-yellow-300">
                  {t(`stale.${stale}`)}
                </p>
              ) : !canProcess ? (
                <p className="text-sm text-gray-500 dark:text-gray-400">{t("readOnly")}</p>
              ) : data.closed ? (
                <p className="text-sm text-gray-500 dark:text-gray-400">{t("closedNote")}</p>
              ) : (
                <DecisionControls
                  decision={result.decision}
                  form={form}
                  busy={busy}
                  canDecide={canDecide}
                  editPriority={editPriority}
                  note={decisionNote}
                  formError={formError}
                  uid={uid}
                  onAccept={() => void decide("ACCEPT")}
                  onOpen={(f) => {
                    setForm(f);
                    setFormError(null);
                  }}
                  onBack={() => {
                    setForm(null);
                    setFormError(null);
                  }}
                  onPriority={setEditPriority}
                  onNote={setDecisionNote}
                  onConfirm={(a) => void decide(a)}
                />
              )}
            </div>
          ) : (
            <div className="space-y-3">
              {last ? (
                <div data-testid="impact-last-decision" className="text-sm text-gray-700 dark:text-gray-300">
                  <p className="font-semibold text-gray-900 dark:text-white/90">
                    {t("lastDecision")}: {t(`history.actions.${last.action}`)}
                    {last.priority && ` (${t(`decisions.${last.priority}`)})`}
                  </p>
                  <p className="mt-0.5 text-xs text-gray-500 tabular-nums dark:text-gray-400">
                    {last.actor}, {formatDateTime(last.at)}
                  </p>
                  {last.note && <p className="impact-prose mt-1.5 whitespace-pre-wrap">{last.note}</p>}
                </div>
              ) : (
                <p className="text-sm text-gray-500 dark:text-gray-400">{t("noDecision")}</p>
              )}
            </div>
          )}
          {onManual && !data.closed && (
            <div className="mt-4 border-t border-dashed border-gray-200 pt-3 dark:border-gray-700">
              <Btn tone="link" testId="impact-manual" onClick={onManual}>
                {t("manual")}
              </Btn>
              <p data-guide="" className="mt-0.5 text-xs text-gray-500 dark:text-gray-400">
                {t("manualHint")}
              </p>
            </div>
          )}
        </Column>
      </div>

      {/* 알림·오류: 분석과 결정 결과를 한 곳에서 읽는다 */}
      <div className="px-[22px]">
        <p data-testid="impact-notice" role="status" aria-live="polite" className={cn("text-sm text-brand-700 dark:text-brand-300", notice ? "mt-3" : "sr-only")}>
          {notice ?? ""}
        </p>
        {actionError && <ErrorLine testId="impact-action-error" failure={actionError} />}
      </div>

      {/* 보완 입력과 분석 */}
      <div className="mt-3 border-t border-gray-100 px-[22px] py-4 dark:border-gray-800">
        {data.canAnalyze && !data.closed ? (
          <div className="grid gap-3 @3xl:grid-cols-[minmax(0,1fr)_auto] @3xl:items-end">
            <div className="min-w-0">
              <label htmlFor={inputId} className="mb-1 block text-sm font-semibold text-gray-800 dark:text-white/90">
                {t("input.label")}
              </label>
              <p id={inputHelpId} data-guide="" className="mb-1.5 text-xs text-gray-500 dark:text-gray-400">
                {t("input.help")}
              </p>
              <textarea
                id={inputId}
                data-testid="impact-input"
                rows={2}
                value={input}
                aria-describedby={inputHelpId}
                onChange={(e) => setInput(clip(e, INPUT_MAX))}
                className={cn(TEXTAREA_CLASS, "min-h-[3.5rem] resize-y leading-relaxed break-keep")}
              />
              <p className="mt-1 text-end text-xs text-gray-400 tabular-nums">{t("input.count", { count: charCount(input), max: INPUT_MAX })}</p>
            </div>
            <div className="flex flex-wrap items-center gap-2 @3xl:pb-6">
              {running && (
                <Btn tone="plain" testId="impact-cancel" onClick={cancel}>
                  {t("cancel")}
                </Btn>
              )}
              <Btn tone="primary" testId="impact-analyze" disabled={running || busy !== null} busy={running} onClick={() => void analyze()}>
                {t("analyze")}
              </Btn>
            </div>
            {analyzeError && (
              <div className="@3xl:col-span-2">
                <ErrorLine
                  testId="impact-error"
                  failure={analyzeError}
                  action={
                    <Btn tone="plain" testId="impact-retry" disabled={running} onClick={() => void analyze()}>
                      {t("retry")}
                    </Btn>
                  }
                />
              </div>
            )}
          </div>
        ) : (
          <p className="text-sm text-gray-500 dark:text-gray-400">{t(data.closed ? "closedNote" : "cannotAnalyze")}</p>
        )}
      </div>

      {/* 접이식: 출처와 근거, 인계, 처리 이력, 사후 확인 */}
      <div className="divide-y divide-gray-100 border-t border-gray-100 dark:divide-gray-800 dark:border-gray-800">
        <Fold
          testId="impact-sources"
          title={t("sources.title")}
          meta={support.status === "ready" ? t("sources.summaryCount", { facts: support.data.facts.length, similar: support.data.similar.length }) : undefined}
        >
          <SourcesBody support={support} result={result} runId={run?.runId ?? null} onRetry={() => void loadSupport()} />
        </Fold>

        <Fold testId="impact-handoff" title={t("handoff.title")} meta={draftText.trim() ? t("handoff.summaryReady") : t("handoff.summaryEmpty")}>
          {support.status === "ready" && support.data.next && (
            <div className="mb-3">
              <h4 className="text-xs font-bold text-gray-600 dark:text-gray-400">{t("handoff.next")}</h4>
              <p className="impact-prose mt-0.5">{support.data.next}</p>
            </div>
          )}
          {support.status === "error" && <ErrorLine testId="impact-handoff-support-error" failure={support} text={t("sources.supportFailed")} />}
          {data.canAnalyze && !data.closed ? (
            <div className="space-y-2">
              <label htmlFor={`${uid}-draft`} className="block text-sm font-semibold text-gray-800 dark:text-white/90">
                {t("handoff.draftLabel")}
              </label>
              <p id={`${uid}-draft-help`} data-guide="" className="text-xs text-gray-500 dark:text-gray-400">
                {t("handoff.draftHelp", { max: HANDOFF_MAX })}
              </p>
              <textarea
                id={`${uid}-draft`}
                data-testid="impact-handoff-draft"
                rows={5}
                value={draftText}
                placeholder={support.status === "loading" ? t("sources.supportLoading") : t("handoff.empty")}
                aria-describedby={`${uid}-draft-help`}
                onChange={(e) => setDraft(clip(e, HANDOFF_MAX))}
                className={cn(TEXTAREA_CLASS, "resize-y leading-relaxed break-keep")}
              />
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className={cn("text-xs tabular-nums", draftLength > HANDOFF_MAX ? "text-error-600" : "text-gray-400")}>
                  {draftLength > HANDOFF_MAX ? t("handoff.tooLong", { max: HANDOFF_MAX }) : t("input.count", { count: draftLength, max: HANDOFF_MAX })}
                </span>
                <div className="flex flex-wrap gap-2">
                  {discarded !== null ? (
                    <Btn
                      tone="plain"
                      testId="impact-handoff-restore"
                      onClick={() => {
                        setDraft(discarded);
                        setDiscarded(null);
                      }}
                    >
                      {t("handoff.restore")}
                    </Btn>
                  ) : (
                    <Btn
                      tone="plain"
                      testId="impact-handoff-discard"
                      disabled={draftText === "" || busy === "HANDOFF"}
                      onClick={() => {
                        setDiscarded(draftText);
                        setDraft("");
                        setNotice(t("handoff.discarded"));
                      }}
                    >
                      {t("handoff.discard")}
                    </Btn>
                  )}
                  <Btn tone="primary" testId="impact-handoff-record" disabled={!handoffValid(draftText, HANDOFF_MAX) || busy !== null} busy={busy === "HANDOFF"} onClick={() => void submitHandoff()}>
                    {t("handoff.record")}
                  </Btn>
                </div>
              </div>
              {handoffError && <ErrorLine testId="impact-handoff-error" failure={handoffError} />}
            </div>
          ) : (
            <p className="text-sm text-gray-500 dark:text-gray-400">{t("handoff.noPermission")}</p>
          )}
        </Fold>

        <Fold testId="impact-history" title={t("history.title")} meta={t("history.count", { count: data.history.length })}>
          <HistoryList history={data.history} />
        </Fold>

        {data.canClose && !data.closed && (
          <Fold testId="impact-close-fold" title={t("close.title")} defaultOpen>
            <p data-guide="" className="mb-2 text-sm text-gray-600 dark:text-gray-400">
              {t("close.help")}
            </p>
            <label htmlFor={`${uid}-close`} className="mb-1 block text-sm font-semibold text-gray-800 dark:text-white/90">
              {t("close.note")}
            </label>
            <textarea
              id={`${uid}-close`}
              data-testid="impact-close-note"
              rows={2}
              value={closeNote}
              onChange={(e) => setCloseNote(clip(e, NOTE_MAX))}
              className={cn(TEXTAREA_CLASS, "resize-y break-keep")}
            />
            <div className="mt-2 flex justify-end">
              <Btn tone="primary" testId="impact-close" disabled={busy !== null} busy={busy === "CLOSE"} onClick={() => void submitClose()}>
                {t("close.submit")}
              </Btn>
            </div>
          </Fold>
        )}
      </div>
    </section>
  );
}

/** 결정 단추와 수정·보류 입력 */
function DecisionControls({
  decision,
  form,
  busy,
  canDecide,
  editPriority,
  note,
  formError,
  uid,
  onAccept,
  onOpen,
  onBack,
  onPriority,
  onNote,
  onConfirm,
}: {
  decision: ImpactDecision;
  form: "EDIT" | "HOLD" | null;
  busy: string | null;
  canDecide: boolean;
  editPriority: ReviewPriority | null;
  note: string;
  formError: string | null;
  uid: string;
  onAccept: () => void;
  onOpen: (form: "EDIT" | "HOLD") => void;
  onBack: () => void;
  onPriority: (p: ReviewPriority) => void;
  onNote: (note: string) => void;
  onConfirm: (action: "EDIT" | "HOLD") => void;
}) {
  const { t } = useTranslation("review");
  const acceptable = canAcceptAsIs(decision);
  const locked = !canDecide || busy !== null;

  if (form) {
    const noteId = `${uid}-decision-note`;
    return (
      <div data-testid={form === "EDIT" ? "impact-edit-form" : "impact-hold-form"} className="space-y-2.5 rounded-xl bg-gray-50 p-3 dark:bg-white/5">
        {form === "EDIT" && (
          <fieldset>
            <legend className="mb-1.5 text-sm font-semibold text-gray-800 dark:text-white/90">{t("editPriority")}</legend>
            <div className="flex flex-wrap gap-4">
              {(["NORMAL", "URGENT"] as const).map((p) => (
                <label key={p} className="flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300">
                  <input type="radio" name={`${uid}-priority`} data-testid={`impact-priority-${p}`} checked={editPriority === p} onChange={() => onPriority(p)} />
                  {t(`decisions.${p}`)}
                </label>
              ))}
            </div>
          </fieldset>
        )}
        <div>
          <label htmlFor={noteId} className="mb-1 block text-sm font-semibold text-gray-800 dark:text-white/90">
            {t(form === "EDIT" ? "editNote" : "holdNote")}
          </label>
          <textarea
            id={noteId}
            data-testid="impact-decision-note"
            rows={2}
            value={note}
            required={form === "EDIT"}
            aria-invalid={formError ? true : undefined}
            onChange={(e) => onNote(clip(e, NOTE_MAX))}
            className={cn(TEXTAREA_CLASS, "resize-y break-keep")}
          />
        </div>
        {formError && (
          <p role="alert" className="text-sm text-error-600 dark:text-error-400">
            {formError}
          </p>
        )}
        <div className="flex flex-wrap justify-end gap-2">
          <Btn tone="plain" testId="impact-form-back" disabled={busy !== null} onClick={onBack}>
            {t("actions.cancelForm")}
          </Btn>
          <Btn
            tone="primary"
            testId={form === "EDIT" ? "impact-edit-confirm" : "impact-hold-confirm"}
            disabled={locked || (form === "EDIT" && (editPriority === null || note.trim() === ""))}
            busy={busy === form}
            onClick={() => onConfirm(form)}
          >
            {t(form === "EDIT" ? "actions.confirmEdit" : "actions.confirmHold")}
          </Btn>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap gap-2">
        <Btn tone="primary" testId="impact-accept" disabled={locked || !acceptable} busy={busy === "ACCEPT"} describedBy={acceptable ? undefined : `${uid}-no-accept`} onClick={onAccept}>
          {t("actions.accept")}
        </Btn>
        <Btn tone="plain" testId="impact-edit" disabled={locked} onClick={() => onOpen("EDIT")}>
          {t("actions.edit")}
        </Btn>
        <Btn tone="plain" testId="impact-hold" disabled={locked} onClick={() => onOpen("HOLD")}>
          {t("actions.hold")}
        </Btn>
      </div>
      {!acceptable && (
        <p id={`${uid}-no-accept`} className="text-xs text-gray-500 dark:text-gray-400">
          {t("reviewNoAccept")}
        </p>
      )}
    </div>
  );
}

/** 출처와 근거: 근거 자료(별도 조회)와 이번 분석 정보 */
function SourcesBody({ support, result, runId, onRetry }: { support: Load<ReviewSupport>; result: Run["result"] | null; runId: string | null; onRetry: () => void }) {
  const { t } = useTranslation("review");
  return (
    <div className="grid gap-5 @3xl:grid-cols-2">
      <div className="min-w-0 space-y-4">
        {support.status === "loading" && <p className="text-sm text-gray-500 dark:text-gray-400">{t("sources.supportLoading")}</p>}
        {support.status === "error" && (
          <ErrorLine
            testId="impact-support-error"
            failure={support}
            text={t("sources.supportFailed")}
            action={
              <Btn tone="plain" testId="impact-support-retry" onClick={onRetry}>
                {t("retry")}
              </Btn>
            }
          />
        )}
        {support.status === "ready" && (
          <>
            {support.data.facts.length > 0 && (
              <div>
                <h4 className="text-xs font-bold text-gray-600 dark:text-gray-400">{t("sources.facts")}</h4>
                <ul data-testid="impact-facts" className="impact-prose mt-1 list-disc space-y-0.5 ps-5 marker:text-gray-400">
                  {support.data.facts.map((f, i) => (
                    <li key={i}>{f}</li>
                  ))}
                </ul>
              </div>
            )}
            {support.data.missing.length > 0 && (
              <div>
                <h4 className="text-xs font-bold text-gray-600 dark:text-gray-400">{t("sources.missing")}</h4>
                <ul data-testid="impact-missing" className="impact-prose mt-1 list-disc space-y-0.5 ps-5 marker:text-yellow-600">
                  {support.data.missing.map((m, i) => (
                    <li key={i}>{m}</li>
                  ))}
                </ul>
              </div>
            )}
            <div>
              <h4 className="text-xs font-bold text-gray-600 dark:text-gray-400">{t("sources.similar")}</h4>
              {support.data.similarError ? (
                <p data-testid="impact-similar-error" className="mt-1 text-sm text-gray-600 dark:text-gray-400">
                  {t("sources.similarFailed")}: {support.data.similarError}
                </p>
              ) : support.data.similar.length === 0 ? (
                <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">{t("sources.similarEmpty")}</p>
              ) : (
                <ul data-testid="impact-similar" className="mt-1.5 space-y-2">
                  {support.data.similar.map((s) => (
                    <li key={s.id} className="text-sm">
                      {s.href.startsWith("/") ? (
                        <Link to={s.href} className="font-medium text-brand-600 underline-offset-2 hover:underline dark:text-brand-300">
                          {s.title}
                        </Link>
                      ) : (
                        <span className="font-medium text-gray-800 dark:text-white/90">{s.title}</span>
                      )}
                      <span className="ms-2 text-xs text-gray-500 dark:text-gray-400">{s.status}</span>
                      {s.reason && <p className="impact-prose text-gray-600 dark:text-gray-400">{s.reason}</p>}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </>
        )}
      </div>
      <div className="min-w-0">
        <h4 className="text-xs font-bold text-gray-600 dark:text-gray-400">{t("sources.run")}</h4>
        {result ? (
          <>
            {result.fallback && (
              <p data-testid="impact-fallback" className="mt-1 rounded-lg bg-yellow-50 px-3 py-2 text-sm text-yellow-900 dark:bg-yellow-500/10 dark:text-yellow-300">
                {t("sources.fallback")}
                {result.errorCode && <span className="ms-1 text-xs opacity-80">({t("errors.code", { code: result.errorCode })})</span>}
              </p>
            )}
            <dl data-testid="impact-run" className="mt-2 grid grid-cols-[auto_minmax(0,1fr)] gap-x-4 gap-y-1 text-sm">
              <Meta label={t("sources.provider")}>{t(`sources.providers.${result.provider}`, { defaultValue: result.provider })}</Meta>
              <Meta label={t("sources.model")}>{result.model}</Meta>
              <Meta label={t("sources.prompt")}>{result.promptVersion}</Meta>
              <Meta label={t("sources.latency")}>{t("sources.latencyValue", { seconds: (result.latencyMs / 1000).toFixed(1) })}</Meta>
              <Meta label={t("sources.tokens")}>{t("sources.tokensValue", { in: result.tokensIn, out: result.tokensOut })}</Meta>
              {runId && <Meta label={t("sources.runId")}>{shortRun(runId)}</Meta>}
            </dl>
          </>
        ) : (
          <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">{t("sources.noRun")}</p>
        )}
      </div>
    </div>
  );
}

/** 처리 이력 (감사): 새 것이 위로, 누가·언제·무엇을 */
function HistoryList({ history }: { history: ReviewEvent[] }) {
  const { t } = useTranslation("review");
  if (history.length === 0) return <p className="text-sm text-gray-500 dark:text-gray-400">{t("history.empty")}</p>;
  return (
    <ol className="space-y-0">
      {newestFirst(history).map((e, i) => (
        <li
          key={`${e.at}-${e.action}-${i}`}
          data-testid="impact-history-event"
          data-action={e.action}
          className="grid grid-cols-1 gap-x-4 gap-y-0.5 border-b border-gray-100 py-2.5 last:border-b-0 sm:grid-cols-[8.5rem_minmax(0,1fr)] dark:border-gray-800"
        >
          <time dateTime={e.at} className="text-xs text-gray-500 tabular-nums dark:text-gray-400">
            {formatDateTime(e.at)}
          </time>
          <div className="min-w-0">
            <p className="text-sm text-gray-800 dark:text-white/90">
              <strong className="font-semibold">{t(`history.actions.${e.action}`, { defaultValue: e.action })}</strong>
              <span className="ms-2 text-gray-500 dark:text-gray-400">{e.actor}</span>
              {e.decision && <span className="ms-2 text-xs text-gray-500 dark:text-gray-400">{t("history.suggested", { decision: t(`decisions.${e.decision}`) })}</span>}
              {e.priority && <span className="ms-2 text-xs font-medium text-gray-700 dark:text-gray-300">{t("history.applied", { priority: t(`decisions.${e.priority}`) })}</span>}
              {e.runId && <span className="ms-2 text-xs text-gray-400">{t("history.run", { run: shortRun(e.runId) })}</span>}
            </p>
            {e.note && e.action === "GENERATE" && (
              // 생성 이력의 글은 모델이 쓴 의견: 사람 결정 메모와 구분해 표시
              <div data-testid="impact-history-model-note" className="mt-1 rounded-md bg-gray-50 px-2.5 py-1.5 dark:bg-white/5">
                <p className="text-[11.5px] font-medium text-gray-500 dark:text-gray-400">{t("model.historyLabel")}</p>
                <p className="impact-prose whitespace-pre-wrap text-gray-600 dark:text-gray-400">{e.note}</p>
              </div>
            )}
            {e.note && e.action !== "GENERATE" && <p className="impact-prose mt-0.5 whitespace-pre-wrap">{e.note}</p>}
          </div>
        </li>
      ))}
    </ol>
  );
}

function Column({ title, id, divided, children }: { title: string; id: string; divided?: boolean; children: ReactNode }) {
  return (
    <section aria-labelledby={id} className={cn("min-w-0 px-[22px] py-4", divided && "border-t border-gray-100 dark:border-gray-800 @3xl:border-t-0 @3xl:border-s")}>
      <h3 id={id} className="mb-2 text-xs font-bold text-gray-600 dark:text-gray-400">
        {title}
      </h3>
      {children}
    </section>
  );
}

function Fold({ testId, title, meta, defaultOpen, children }: { testId: string; title: string; meta?: string; defaultOpen?: boolean; children: ReactNode }) {
  return (
    <details data-testid={testId} className="impact-fold" open={defaultOpen}>
      <summary className="flex min-h-11 items-center gap-3 px-[22px] py-2.5 hover:bg-gray-50 dark:hover:bg-white/3">
        <span className="text-sm font-semibold text-gray-800 dark:text-white/90">{title}</span>
        {meta && <span className="ms-auto text-xs text-gray-500 tabular-nums dark:text-gray-400">{meta}</span>}
        {!meta && <span className="ms-auto" />}
      </summary>
      <div className="px-[22px] pt-1 pb-4">{children}</div>
    </details>
  );
}

function Meta({ label, children }: { label: string; children: ReactNode }) {
  return (
    <>
      <dt className="text-gray-500 dark:text-gray-400">{label}</dt>
      <dd className="min-w-0 text-gray-800 tabular-nums dark:text-white/90">{children}</dd>
    </>
  );
}

function Tag({ tone, children }: { tone: "muted" | "warn"; children: ReactNode }) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-md px-2 py-0.5 text-xs font-medium",
        tone === "muted" && "bg-gray-100 text-gray-600 dark:bg-white/5 dark:text-gray-400",
        tone === "warn" && "bg-yellow-50 text-yellow-800 dark:bg-yellow-500/10 dark:text-yellow-300",
      )}
    >
      {children}
    </span>
  );
}

function ErrorLine({ testId, failure, text, action }: { testId: string; failure: Failure; text?: string; action?: ReactNode }) {
  const { t } = useTranslation("review");
  return (
    <div data-testid={testId} data-kind={failure.kind} role="alert" className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-2 rounded-lg bg-error-50 px-3 py-2 dark:bg-error-500/10">
      <p className="min-w-0 flex-1 basis-60 text-sm text-error-700 dark:text-error-400">
        {text ?? t(`errors.${failure.kind}`)}
        {failure.code && <span className="ms-2 text-xs opacity-80">{t("errors.code", { code: failure.code })}</span>}
      </p>
      {action}
    </div>
  );
}

function Btn({
  tone,
  testId,
  disabled,
  busy,
  describedBy,
  onClick,
  children,
}: {
  tone: "primary" | "plain" | "link";
  testId: string;
  disabled?: boolean;
  busy?: boolean;
  describedBy?: string;
  onClick: () => void;
  children: ReactNode;
}) {
  return (
    <button
      type="button"
      data-testid={testId}
      disabled={disabled}
      aria-busy={busy || undefined}
      aria-describedby={describedBy}
      onClick={onClick}
      className={cn(
        "inline-flex items-center justify-center gap-2 text-sm font-medium disabled:cursor-not-allowed disabled:opacity-50",
        tone !== "link" && "min-h-9 rounded-lg px-4 py-2",
        tone === "primary" && "bg-brand-500 text-white hover:bg-brand-600 dark:bg-brand-500 dark:hover:bg-brand-600",
        tone === "plain" && "bg-white text-gray-700 ring-1 ring-gray-300 ring-inset hover:bg-gray-50 dark:bg-gray-800 dark:text-gray-300 dark:ring-gray-700",
        tone === "link" && "text-brand-600 underline-offset-2 hover:underline dark:text-brand-300",
      )}
    >
      {busy && <span aria-hidden className="size-3.5 animate-spin rounded-full border-2 border-current border-t-transparent motion-reduce:animate-none" />}
      {children}
    </button>
  );
}
