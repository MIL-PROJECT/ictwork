import { ApiError } from "@/api/client";
import { AiIcon, CloseLineIcon, CopyIcon } from "@/icons";
import { useFocusTrap } from "@/components/ui/modal/useFocusTrap";
import { cn } from "@/utils";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { createPortal } from "react-dom";
import { Link } from "react-router";
import PlusFeedback from "./PlusFeedback";
import PlusProviderPicker from "./PlusProviderPicker";
import PlusReview from "./PlusReview";
import { refreshProviders, usePlusProvider, watchSelection } from "./usePlusProvider";
import { PLUS_INSERT_EVENT, PLUS_MODES, PLUS_TEXT_LIMIT, TEXT_REQUIRED, previewPlus, runPlus, safeHref, type PlusPreview, type PlusMode, type PlusResult } from "./plusApi";
import { ASK_EXAMPLES, MODE_COPY, type PlusUiCopy } from "./plusModes";

export interface PlusPanelProps {
  lang: "ko" | "en";
  ui: PlusUiCopy;
  localModel: string;
  mode: PlusMode;
  text: string;
  focusId: number | null;
  recommended: PlusMode;
  pathname: string;
  expanded: boolean;
  onMode: (mode: PlusMode) => void;
  onText: (text: string) => void;
  onFocusId: (id: number | null) => void;
  onExpanded: (expanded: boolean) => void;
  onClose: () => void;
}

/** 클립보드 API가 없는 http 내부망에서도 복사되도록 선택-복사로 대신한다 */
async function copyText(value: string): Promise<boolean> {
  try {
    if (navigator.clipboard && window.isSecureContext) { await navigator.clipboard.writeText(value); return true; }
  } catch { /* 아래 대체 방식 */ }
  const area = document.createElement("textarea");
  area.value = value; area.setAttribute("readonly", ""); area.style.position = "fixed"; area.style.opacity = "0";
  document.body.appendChild(area); area.select();
  try { return document.execCommand("copy"); } catch { return false; } finally { area.remove(); }
}

const LOOKUP = PLUS_MODES.filter((m) => !TEXT_REQUIRED.has(m));
const COMPOSE: PlusMode[] = ["ASK", "WRITE", "MINUTES", "REPLY"];
type Review = PlusPreview & { expiresAt: number };

/**
 * AI+ 작업 패널: 넓은 화면은 오른쪽 패널, [넓게 보기]는 가운데 확장 창. 결과·초안은 이 컴포넌트 상태에만 있고 닫으면 사라진다.
 * 실행마다 번호(epoch)를 매겨 취소·모드 변경·재실행 뒤 늦게 온 응답은 버린다
 */
export default function PlusPanel(p: PlusPanelProps) {
  const { ui, mode, onClose } = p;
  const copy = MODE_COPY[p.lang];
  const { external, model, provider, ready } = usePlusProvider(p.localModel);
  const [review, setReview] = useState<Review | null>(null);
  const [result, setResult] = useState<PlusResult | null>(null);
  const [draft, setDraft] = useState("");
  const [phase, setPhase] = useState<"idle" | "preview" | "run">("idle");
  const busy = phase !== "idle";
  const [elapsed, setElapsed] = useState(0);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const pending = useRef<AbortController | null>(null);
  const epoch = useRef(0);
  const textRef = useRef<HTMLTextAreaElement>(null);
  const resultRef = useRef<HTMLElement>(null);
  const panelRef = useRef<HTMLDivElement>(null);
  useFocusTrap(panelRef, p.expanded);

  const required = TEXT_REQUIRED.has(mode);
  const trimmed = p.text.trim();
  const canRun = ready && !busy && (!required || trimmed.length > 0) && p.text.length <= PLUS_TEXT_LIMIT;
  const canInsert = /^\/(approvals\/(request|new)|work\/requests\/\d+\/edit)$/.test(p.pathname) && mode === "WRITE";

  // 닫힐 때(언마운트) 진행 중 요청을 끊고 늦은 응답을 무효로 만든다
  useEffect(() => () => { epoch.current++; pending.current?.abort(); }, []);
  useEffect(() => { textRef.current?.focus({ preventScroll: true }); }, []);
  useEffect(() => {
    if (result || error || review || busy) resultRef.current?.scrollIntoView({ block: "start" });
  }, [result, error, review, busy, p.expanded]);
  useEffect(() => watchSelection(() => {
    invalidate();
    setResult(null);
    setDraft("");
  }), []);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") { e.stopPropagation(); onClose(); } };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  useEffect(() => {
    if (!busy) return;
    const started = Date.now();
    const timer = window.setInterval(() => setElapsed(Math.floor((Date.now() - started) / 1000)), 500);
    return () => window.clearInterval(timer);
  }, [busy]);

  function invalidate(message = "") {
    epoch.current++; pending.current?.abort(); pending.current = null;
    setPhase("idle"); setReview(null); setError(""); setNotice(message);
  }
  function chooseMode(next: PlusMode) {
    if (next === mode) return;
    invalidate(); setResult(null); setDraft(""); p.onMode(next);
  }

  function editText(next: string) {
    invalidate();
    p.onText(next);
  }

  function example(text: string) {
    editText(text);
    if (!required && !external) void run(undefined, text);
    else textRef.current?.focus();
  }

  async function run(event?: FormEvent, override?: string, approved?: Review) {
    event?.preventDefault();
    const text = override ?? p.text;
    if (busy || pending.current || !ready || text.length > PLUS_TEXT_LIMIT) return;
    if (required && !text.trim()) { setError(mode === "ASK" ? ui.needQuestion : ui.needText); return; }
    if (approved && (approved !== review || approved.expiresAt <= Date.now())) {
      invalidate();
      setError(p.lang === "ko" ? "전송 내용을 다시 확인하세요." : "Review the message again.");
      return;
    }
    const controller = new AbortController(); pending.current = controller;
    const version = ++epoch.current;
    const input = { mode, text, focusId: mode === "TODAY" ? p.focusId : null, provider, model };
    const previewing = external && !approved;
    setPhase(previewing ? "preview" : "run"); setElapsed(0); setError(""); setNotice("");
    setReview(null); setResult(null); setDraft("");
    try {
      const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(previewing ? 20000 : 55000)]);
      if (previewing) {
        const response = await previewPlus(input, signal);
        if (version === epoch.current) setReview({ ...response, expiresAt: Date.now() + response.expiresSeconds * 1000 });
      } else {
        const response = await runPlus(input, signal, approved?.ticket);
        if (version !== epoch.current) return;
        setResult(response); setDraft(response.draft);
      }
    } catch (e) {
      if (version !== epoch.current || controller.signal.aborted) return;
      if (e instanceof ApiError && e.status === 404) setError(ui.notAvailable);
      else if (e instanceof ApiError && e.message) setError(e.message);
      else if (approved) setError(p.lang === "ko" ? "외부 응답을 확인하지 못했습니다. 비용이 발생했을 수 있습니다. 자동 재시도하지 않았습니다." : "No confirmed external response. The call may have been billed. No automatic retry.");
      else setError(ui.errorDefault);
    } finally {
      if (external && !controller.signal.aborted) refreshProviders();
      if (version === epoch.current) { setPhase("idle"); pending.current = null; }
    }
  }

  async function onCopy() {
    setNotice((await copyText(draft)) ? ui.copied : ui.copyFail);
  }
  function onInsert() {
    window.dispatchEvent(new CustomEvent(PLUS_INSERT_EVENT, { detail: { text: draft } }));
    p.onClose();
  }

  const modeButton = (m: PlusMode) => (
    <button
      key={m}
      type="button"
      data-testid={`plus-${m}`}
      aria-pressed={m === mode}
      onClick={() => chooseMode(m)}
      title={copy[m].purpose}
      className={cn(
        "relative flex min-h-10 items-center justify-center rounded-lg px-2 py-2 text-center text-[12.5px] leading-tight font-semibold break-keep transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-500",
        m === mode
          ? "bg-brand-500 text-white"
          : "bg-gray-50 text-gray-700 hover:bg-brand-50 hover:text-brand-600 dark:bg-white/[0.04] dark:text-gray-300 dark:hover:bg-white/[0.08] dark:hover:text-brand-300",
      )}
    >
      {copy[m].name}
      {m === p.recommended && <span aria-label={ui.recommended} className={cn("absolute end-2 top-2 size-1.5 rounded-full", m === mode ? "bg-white" : "bg-brand-500")} />}
    </button>
  );

  const groupLabel = (label: string, hint: string) => (
    <div className="mb-2 flex items-baseline justify-between gap-2">
      <h3 className="text-[13px] font-bold text-gray-900 dark:text-white/90">{label}</h3>
      <span className="text-[11.5px] text-gray-400 dark:text-gray-500">{hint}</span>
    </div>
  );

  const input = (
    <div className="flex min-w-0 shrink-0 flex-col gap-3">
      <div className="rounded-xl bg-gray-50 px-3 py-2.5 dark:bg-white/[0.04]">
        <PlusProviderPicker lang={p.lang} localModel={p.localModel} disabled={busy} />
      </div>
      <form onSubmit={(e) => void run(e)} className="flex min-w-0 flex-col gap-3">
        <div role="group" aria-label={ui.lookup}>
          {groupLabel(ui.lookup, ui.lookupHint)}
          <div className={cn("grid grid-cols-2 gap-1.5", !p.expanded && "sm:grid-cols-4")}>{LOOKUP.map(modeButton)}</div>
        </div>
        <div role="group" aria-label={ui.writeAsk}>
          {groupLabel(ui.writeAsk, ui.writeAskHint)}
          <div className={cn("grid grid-cols-2 gap-1.5", !p.expanded && "sm:grid-cols-4")}>{COMPOSE.map(modeButton)}</div>
        </div>
        <div className="border-t border-gray-100 pt-3 dark:border-gray-800">
          <p className="text-[13px] text-gray-600 dark:text-gray-400">{copy[mode].purpose}</p>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {(mode === "ASK" ? ASK_EXAMPLES[p.lang] : [copy[mode].example]).map((item, i) => (
              <button key={i} type="button" data-testid={i === 0 ? "plus-example" : `plus-example-${i}`}
                onClick={() => example(item)} disabled={busy}
                className="rounded-lg bg-brand-50 px-2.5 py-1.5 text-start text-[12.5px] text-brand-700 hover:bg-brand-100 dark:bg-white/5 dark:text-brand-200 dark:hover:bg-white/10">
                {mode !== "ASK" && <span className="me-2 font-semibold">{required || external ? ui.useExample : ui.searchExample}</span>}
                {item}
              </button>
            ))}
          </div>
          {mode === "TODAY" && p.focusId != null && (
            <div className="mt-2 flex items-center justify-between gap-2 rounded-lg bg-brand-50 px-3 py-2 text-[12.5px] font-semibold text-brand-700 dark:bg-brand-500/15 dark:text-brand-200">
              <span>{ui.focus(p.focusId)}</span>
              <button type="button" onClick={() => { invalidate(); setResult(null); p.onFocusId(null); }} className="text-brand-600 underline underline-offset-2 dark:text-brand-300">{ui.focusOff}</button>
            </div>
          )}
        </div>
        <label className="flex flex-col gap-1.5">
          <span className="sr-only">{copy[mode].placeholder}</span>
          <textarea
            ref={textRef}
            data-testid="plus-text"
            value={p.text}
            maxLength={PLUS_TEXT_LIMIT}
            rows={required && mode !== "ASK" ? 4 : 2}
            disabled={busy}
            required={required}
            placeholder={copy[mode].placeholder}
            onChange={(e) => editText(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) void run(e); }}
            className="w-full resize-y rounded-xl border border-gray-200 bg-white px-3.5 py-3 text-sm text-gray-800 placeholder:text-gray-400 focus:border-brand-300 focus:ring-3 focus:ring-brand-500/10 focus:outline-hidden dark:border-gray-700 dark:bg-gray-900 dark:text-white/90 dark:placeholder:text-gray-500"
          />
          <span className={cn("self-end text-[11.5px] tabular-nums", p.text.length >= PLUS_TEXT_LIMIT ? "text-error-600 dark:text-error-400" : "text-gray-400")}>
            {p.text.length.toLocaleString()} / {PLUS_TEXT_LIMIT.toLocaleString()}
          </span>
        </label>
        {required && (
          <p className="text-xs leading-5 text-gray-500 dark:text-gray-400">
            {p.lang === "ko" ? "예시나 가명만 사용하세요. 개인정보와 비밀번호는 입력하지 마세요." : "Use sample text only. Leave out personal information and passwords."}
          </p>
        )}
        <div className="flex gap-2">
          <button
            type="submit"
            data-testid="plus-run"
            disabled={!canRun}
            className="inline-flex h-11 flex-1 items-center justify-center gap-1.5 rounded-xl bg-brand-500 px-4 text-sm font-semibold text-white hover:bg-brand-600 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <AiIcon className="size-4" aria-hidden />
            {external ? ui.preview : result ? ui.rerun : ui.run}
          </button>
          {busy && (
            <button type="button" data-testid="plus-cancel" onClick={() => { invalidate(external && phase === "run" ? ui.cloudCancel : ui.cancelled); if (external) refreshProviders(); }} className="h-11 rounded-xl border border-gray-200 px-4 text-sm font-semibold text-gray-700 hover:bg-gray-50 dark:border-gray-700 dark:text-gray-300 dark:hover:bg-white/5">
              {ui.cancel}
            </button>
          )}
        </div>
      </form>
    </div>
  );

  const draftEditor = (
    <div>
      <label htmlFor="plus-draft" className="mb-2 block text-[13px] font-bold text-gray-900 dark:text-white/90">{mode === "ASK" ? ui.answer : ui.draft}</label>
      <textarea
        id="plus-draft"
        data-testid="plus-draft"
        value={draft}
        rows={mode === "ASK" ? 5 : p.expanded ? 12 : 9}
        onChange={(e) => setDraft(e.target.value)}
        className="w-full resize-y rounded-xl border border-gray-200 bg-white px-3.5 py-3 text-sm leading-relaxed text-gray-800 focus:border-brand-300 focus:ring-3 focus:ring-brand-500/10 focus:outline-hidden dark:border-gray-700 dark:bg-gray-900 dark:text-white/90"
      />
      <p className="mt-1 text-[11.5px] text-gray-400 dark:text-gray-500">{ui.draftNote}</p>
      <div className="mt-2 flex flex-wrap gap-2">
        <button type="button" data-testid="plus-copy" onClick={() => void onCopy()} disabled={!draft} className="inline-flex h-10 items-center gap-1.5 rounded-xl border border-gray-200 px-3.5 text-[13px] font-semibold text-gray-700 hover:bg-gray-50 disabled:opacity-50 dark:border-gray-700 dark:text-gray-300 dark:hover:bg-white/5">
          <CopyIcon className="size-4" aria-hidden />{ui.copy}
        </button>
        <button type="button" onClick={() => void run()} disabled={!canRun} className="inline-flex h-10 items-center rounded-xl border border-gray-200 px-3.5 text-[13px] font-semibold text-gray-700 hover:bg-gray-50 disabled:opacity-50 dark:border-gray-700 dark:text-gray-300 dark:hover:bg-white/5">
          {external ? ui.preview : ui.rerun}
        </button>
        {canInsert && (
          <button type="button" data-testid="plus-insert" onClick={onInsert} disabled={!draft.trim()} className="inline-flex h-10 items-center rounded-xl bg-brand-500 px-3.5 text-[13px] font-semibold text-white hover:bg-brand-600 disabled:opacity-50">
            {ui.insert}
          </button>
        )}
      </div>
    </div>
  );

  const output = (
    <section ref={resultRef} aria-label={ui.title} aria-busy={busy} className="flex min-w-0 shrink-0 scroll-mt-4 flex-col gap-4 [overflow-wrap:anywhere]">
      {review && (
        <PlusReview review={review} lang={p.lang} disabled={!canRun}
          onConfirm={() => void run(undefined, undefined, review)}
          onBack={() => { invalidate(); textRef.current?.focus(); }} />
      )}
      {busy && (
        <div role="status" className="rounded-2xl bg-brand-50 p-4 dark:bg-brand-500/10">
          <div className="flex items-center justify-between text-[13px] font-semibold text-brand-700 dark:text-brand-200">
            <span>{phase === "preview" ? ui.previewing : ui.running}</span><span className="tabular-nums">{ui.seconds(elapsed)}</span>
          </div>
          <div className="mt-2.5 h-1 overflow-hidden rounded-full bg-brand-100 dark:bg-white/10">
            <div className="h-full rounded-full bg-brand-500 transition-[width] duration-500 motion-reduce:transition-none" style={{ width: `${Math.min(95, 8 + elapsed * 3.5)}%` }} />
          </div>
        </div>
      )}
      {error && (
        <div role="alert" className="flex items-start justify-between gap-3 rounded-2xl bg-error-50 p-4 text-[13px] text-error-700 dark:bg-error-500/15 dark:text-error-300">
          <span>{error}</span>
          {canRun && <button type="button" onClick={() => void run()} className="shrink-0 font-semibold underline underline-offset-2">{external ? ui.preview : ui.retry}</button>}
        </div>
      )}
      {notice && <p role="status" className="text-[12.5px] text-gray-500 dark:text-gray-400">{notice}</p>}
      {!result && !busy && !error && !review && p.expanded && (
        <div className="grid place-items-center gap-2 rounded-2xl border border-dashed border-gray-200 px-6 py-10 text-center dark:border-gray-800">
          <span aria-hidden className="grid size-10 place-items-center rounded-xl bg-brand-50 text-brand-500 [&_svg]:size-5 dark:bg-white/10 dark:text-brand-300"><AiIcon /></span>
          <p className="max-w-[28ch] text-[13px] text-gray-500 dark:text-gray-400">{ui.empty}</p>
        </div>
      )}
      {result && (
        <div data-testid="plus-result" className="flex flex-col gap-4">
          <header>
            <h3 className="text-[15.5px] leading-snug font-bold tracking-[-0.3px] text-gray-900 dark:text-white/90">{result.heading || copy[mode].name}</h3>
            <p className="mt-0.5 text-xs text-gray-400 dark:text-gray-500">
              {[result.provider, result.model, result.elapsedMs ? `${(result.elapsedMs / 1000).toFixed(1)}s` : ""].filter(Boolean).join(" / ")}
            </p>
            {result.warning && <p className="mt-2 rounded-lg bg-warning-50 px-3 py-2 text-[12.5px] text-warning-700 dark:bg-warning-500/15 dark:text-warning-300">{result.warning}</p>}
            {!result.warning && result.provider === "LOCAL" && <p className="mt-2 text-[12.5px] text-gray-500 dark:text-gray-400">{ui.localDraft}</p>}
          </header>
          {mode === "ASK" && draftEditor}

          {result.facts.length > 0 && (
            <div>
              <h4 className="mb-2 text-[13px] font-bold text-gray-900 dark:text-white/90">{ui.facts}</h4>
              <dl className="grid grid-cols-2 gap-1.5">
                {result.facts.map((f, i) => (
                  <div key={`${f.label}-${i}`} className="rounded-xl bg-gray-50 px-3 py-2.5 dark:bg-white/[0.04]">
                    <dt className="text-[11.5px] text-gray-500 dark:text-gray-400">{f.label}</dt>
                    <dd className="mt-0.5 text-sm font-semibold break-words text-gray-900 dark:text-white/90">{f.value}</dd>
                  </div>
                ))}
              </dl>
            </div>
          )}

          {result.sources.length > 0 && (
            <div>
              <h4 className="mb-2 text-[13px] font-bold text-gray-900 dark:text-white/90">{ui.sources}</h4>
              <ul className="divide-y divide-gray-100 rounded-xl border border-gray-100 dark:divide-gray-800 dark:border-gray-800">
                {result.sources.map((s, i) => {
                  const href = safeHref(s.href);
                  const body = <><span className="block text-[13px] font-semibold text-gray-900 dark:text-white/90">{s.title}</span>{s.detail && <span className="mt-0.5 block text-xs text-gray-500 dark:text-gray-400">{s.detail}</span>}</>;
                  return (
                    <li key={`${s.title}-${i}`}>
                      {href
                        ? <Link to={href} onClick={() => p.onExpanded(false)} className="block px-3.5 py-2.5 hover:bg-gray-50 focus-visible:bg-gray-50 dark:hover:bg-white/5 dark:focus-visible:bg-white/5 [&>span:first-child]:text-brand-600 dark:[&>span:first-child]:text-brand-300">{body}</Link>
                        : <div className="px-3.5 py-2.5">{body}</div>}
                    </li>
                  );
                })}
              </ul>
            </div>
          )}

          {result.actions.length > 0 && (
            <div>
              <h4 className="mb-2 text-[13px] font-bold text-gray-900 dark:text-white/90">{ui.actions}</h4>
              <ul className="flex flex-col gap-1.5">
                {result.actions.map((a, i) => (
                  <li key={`${a}-${i}`} className="flex gap-2 text-[13px] text-gray-700 dark:text-gray-300">
                    <span aria-hidden className="mt-[7px] size-1.5 shrink-0 rounded-full bg-brand-500" />{a}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {mode !== "ASK" && draftEditor}
          {result.runId && <PlusFeedback key={result.runId} lang={p.lang} runId={result.runId} model={result.model} />}
        </div>
      )}
    </section>
  );

  const head = (
    <div className="flex shrink-0 items-center gap-3 border-b border-gray-100 px-5 py-3 dark:border-gray-800">
      <span aria-hidden className="grid size-[34px] shrink-0 place-items-center rounded-xl bg-brand-50 text-brand-500 [&_svg]:size-[18px] dark:bg-white/10 dark:text-brand-300"><AiIcon /></span>
      <div className="min-w-0 flex-1">
        <h2 id="plus-title" className="truncate text-[15.5px] leading-snug font-bold tracking-[-0.3px] text-gray-900 dark:text-white/90">{ui.title}</h2>
        <span className="mt-0.5 block truncate text-xs text-gray-400 dark:text-gray-500">{ui.recommended}: {copy[p.recommended].name}</span>
      </div>
      <button type="button" onClick={() => p.onExpanded(!p.expanded)} className="hidden h-9 rounded-lg px-3 text-[12.5px] font-semibold text-gray-600 hover:bg-gray-100 sm:inline-flex sm:items-center dark:text-gray-300 dark:hover:bg-white/5">
        {p.expanded ? ui.collapse : ui.expand}
      </button>
      <button type="button" data-testid="plus-close" onClick={p.onClose} aria-label={ui.close} className="grid size-9 place-items-center rounded-lg text-gray-500 hover:bg-gray-100 dark:text-gray-400 dark:hover:bg-white/5">
        <CloseLineIcon className="size-5" aria-hidden />
      </button>
    </div>
  );

  const panel = (
    <div className={p.expanded ? "fixed inset-0 z-[100001] flex items-center justify-center bg-gray-900/40 p-4 print:hidden dark:bg-black/60" : "contents"}
      onMouseDown={(e) => { if (p.expanded && e.target === e.currentTarget) p.onClose(); }}>
      <div ref={panelRef} role="dialog" aria-modal={p.expanded || undefined} aria-labelledby="plus-title" data-testid="plus-panel"
        className={cn("flex w-full flex-col overflow-hidden bg-white shadow-theme-xl print:hidden dark:bg-gray-900",
          p.expanded ? "h-[calc(100dvh/var(--app-zoom)-32px)] max-w-[1120px] rounded-[20px] dark:ring-1 dark:ring-gray-800"
            : "fixed end-0 top-0 z-[100001] h-[calc(100dvh/var(--app-zoom))] border-s border-gray-200 sm:max-w-[560px] dark:border-gray-800")}>
        {head}
        <div className={cn("custom-scrollbar min-h-0 flex-1 overflow-y-auto overscroll-contain",
          p.expanded && "lg:grid lg:grid-cols-[minmax(360px,440px)_minmax(0,1fr)] lg:overflow-hidden")}>
          <div className={cn("custom-scrollbar min-h-0 min-w-0 p-4 sm:p-5",
            p.expanded && "border-gray-100 lg:overflow-y-auto lg:border-e dark:border-gray-800")}>{input}</div>
          <div className={cn("custom-scrollbar min-h-0 min-w-0 px-4 pb-4 sm:px-5 sm:pb-5",
            p.expanded && "lg:overflow-y-auto lg:pt-5")}>{output}</div>
        </div>
      </div>
    </div>
  );
  // 상단바의 backdrop-filter가 fixed 위치의 기준을 바꾸므로 body로 옮겨 그린다
  return createPortal(panel, document.body);
}
