import { useEffect, useRef, useState } from "react";
import { ApiError } from "@/api/client";
import { ChartAltIcon, DocsIcon, PaperPlaneIcon, PlusIcon, SearchIcon, TaskIcon } from "@/icons";
import { UI_COPY, type Lang } from "./plusModes";
import { refreshProviders, usePlusProvider, watchSelection } from "./usePlusProvider";
import type { PlusPreview } from "./plusApi";
import PlusReview from "./PlusReview";
import { AGENT_MODES, QUESTION_LIMIT, previewAgent, runAgent, type AgentInput, type AgentMode, type AgentResult } from "./OfficeAgentApi";
import { agentCopy } from "./OfficeAgentCopy";
import OfficeAgentAnswer from "./OfficeAgentAnswer";

const examples = { BRIEF: TaskIcon, DOCUMENT: DocsIcon, TREND: ChartAltIcon, SEARCH: SearchIcon };
type Question = Pick<AgentInput, "mode" | "text">;
type Review = PlusPreview & { expiresAt: number; input: AgentInput };
type Context = { id: string; until: number };

export default function OfficeAgent({ lang, localModel }: { lang: Lang; localModel: string }) {
  const ui = agentCopy[lang];
  const common = UI_COPY[lang];
  const { provider, model, ready, external } = usePlusProvider(localModel);
  const [text, setText] = useState("");
  const [mode, setMode] = useState<AgentMode>("AUTO");
  const [history, setHistory] = useState<Question[]>([]);
  const [answer, setAnswer] = useState<{ result: AgentResult; question: string } | null>(null);
  const [context, setContext] = useState<Context | null>(null);
  const [follow, setFollow] = useState(false);
  const [review, setReview] = useState<Review | null>(null);
  const [phase, setPhase] = useState<"preview" | "run" | "idle">("idle");
  const [error, setError] = useState("");
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const historyRef = useRef<HTMLDetailsElement>(null);
  const outputRef = useRef<HTMLDivElement>(null);
  const request = useRef<AbortController | null>(null);
  const busy = phase !== "idle";
  const canRun = ready && !busy && !!text.trim() && text.length <= QUESTION_LIMIT;

  function stop(message = "") {
    request.current?.abort();
    request.current = null;
    setPhase("idle");
    setError(message);
    setReview(null);
  }

  useEffect(() => () => request.current?.abort(), []);
  useEffect(() => watchSelection(() => {
    stop();
    setContext(null);
    setFollow(false);
    setAnswer(null);
  }), []);
  useEffect(() => {
    if (!context) return;
    const timer = window.setTimeout(() => {
      setContext(null);
      setFollow(false);
      if (follow && !request.current) {
        setReview(null);
        setError(ui.expired);
      }
    }, Math.max(0, context.until - Date.now()));
    return () => window.clearTimeout(timer);
  }, [context, follow, ui.expired]);
  useEffect(() => {
    if (review || answer || error) outputRef.current?.scrollIntoView({ block: "nearest" });
  }, [review, answer, error]);

  function prefill(question: Question, withContext = false) {
    if (busy || review) return;
    setError("");
    setText(question.text);
    setMode(question.mode);
    setFollow(withContext && !!context);
    if (historyRef.current) historyRef.current.open = false;
    inputRef.current?.focus();
  }

  async function submit(approved?: Review) {
    if (!canRun || request.current || approved !== (review ?? undefined)) return;
    if (approved && (!external || approved.provider !== provider || approved.model !== model || approved.expiresAt <= Date.now())) {
      stop(ui.reviewExpired);
      return;
    }
    if (follow && (!context || context.until <= Date.now())) {
      setContext(null);
      setFollow(false);
      stop(ui.expired);
      return;
    }
    const input: AgentInput = approved?.input ?? {
      mode, text: text.trim(), provider, model, previousRunId: follow ? context?.id : undefined,
    };
    const previewing = external && !approved;
    const controller = new AbortController();
    request.current = controller;
    setPhase(previewing ? "preview" : "run");
    setReview(null);
    setError("");
    try {
      const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(previewing ? 20000 : 60000)]);
      if (previewing) {
        const preview = await previewAgent(input, signal);
        if (!controller.signal.aborted) setReview({ ...preview, input, expiresAt: Date.now() + preview.expiresSeconds * 1000 });
        return;
      }
      const result = await runAgent(input, signal, approved?.ticket);
      if (controller.signal.aborted) return;
      setAnswer({ result, question: input.text });
      setHistory(old => [{ mode: input.mode, text: input.text }, ...old.filter(q => q.text !== input.text)].slice(0, 5));
      setContext(result.runId ? { id: result.runId, until: Date.now() + 15 * 60000 } : null);
      setFollow(!!result.runId);
      setText("");
      setMode("AUTO");
    } catch (e) {
      if (controller.signal.aborted) return;
      const message = e instanceof ApiError ? (e.status === 404 ? ui.unavailable : e.message) : common.errorDefault;
      setError(approved ? message + " " + ui.uncertain : message);
    } finally {
      if (request.current === controller) {
        request.current = null;
        setPhase("idle");
        if (approved) refreshProviders();
      }
    }
  }

  return (
    <section data-testid="office-agent" aria-labelledby="office-agent-title" className="omnis-panel min-w-0 space-y-3 rounded-[20px] bg-white px-4 py-3.5 text-[13px] text-gray-700 dark:bg-white/[0.03] dark:text-gray-200 dark:ring-1 dark:ring-gray-800 dark:ring-inset">
      <header className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 id="office-agent-title" className="text-[16px] font-bold tracking-[-0.3px] text-gray-900 dark:text-white">{ui.title}</h3>
          <p className="mt-1 text-xs leading-5 break-keep text-gray-500 dark:text-gray-400">{ui.lead}</p>
        </div>
        <button type="button" data-testid="office-agent-new" disabled={busy || !!review}
          onClick={() => { prefill({ mode: "AUTO", text: "" }); setAnswer(null); setContext(null); }}
          className="inline-flex min-h-9 items-center gap-1 rounded-lg px-2 font-semibold text-brand-600 hover:bg-brand-50 disabled:opacity-50 dark:text-brand-300 dark:hover:bg-white/5">
          <PlusIcon className="size-4" aria-hidden />{ui.fresh}
        </button>
      </header>
      <form autoComplete="off" onSubmit={e => { e.preventDefault(); void submit(); }}>
        <fieldset disabled={busy || !!review} className="min-w-0 space-y-2">
          <div className="rounded-2xl border border-brand-200 bg-white p-2 focus-within:border-brand-400 focus-within:ring-3 focus-within:ring-brand-500/10 dark:border-gray-700 dark:bg-gray-900">
            <textarea ref={inputRef} data-testid="office-agent-input" aria-label={ui.question} placeholder={ui.placeholder} rows={2}
              value={text} maxLength={QUESTION_LIMIT} required spellCheck={false} autoComplete="off"
              onChange={e => { setText(e.target.value); setError(""); }}
              onKeyDown={e => {
                if (!e.nativeEvent.isComposing && e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
                  e.preventDefault();
                  void submit();
                }
              }}
              className="block w-full resize-y border-0 bg-transparent px-2 py-1.5 text-sm leading-6 text-gray-900 placeholder:text-gray-400 focus:ring-0 focus:outline-none dark:text-white" />
            <div className="mt-1 flex flex-wrap items-center gap-2">
              <select data-testid="office-agent-mode" aria-label={ui.mode} value={mode} onChange={e => { setMode(e.target.value as AgentMode); setError(""); }}
                className="h-9 max-w-full cursor-pointer rounded-lg border-0 bg-gray-50 px-2 font-semibold dark:bg-gray-800">
                {AGENT_MODES.map(m => <option key={m} value={m}>{ui.modes[m]}</option>)}
              </select>
              {context && <label className="flex cursor-pointer items-center gap-1.5 text-xs">
                <input type="checkbox" data-testid="office-agent-context" checked={follow} onChange={e => setFollow(e.target.checked)} className="size-4 accent-brand-500" />
                {ui.follow} · {lang === "ko" ? "15분" : "15 min"}
              </label>}
              <span className="ms-auto text-xs text-gray-500 tabular-nums dark:text-gray-400">
                <span className="me-3 hidden @min-[660px]:inline">Ctrl + Enter</span>{text.length} / {QUESTION_LIMIT}
              </span>
              <button type="submit" data-testid="office-agent-run" disabled={!canRun || !!review}
                className="inline-flex min-h-10 items-center justify-center gap-2 rounded-xl bg-brand-500 px-4 font-semibold text-white hover:bg-brand-600 disabled:cursor-not-allowed disabled:opacity-50">
                {external ? common.preview : ui.run}<PaperPlaneIcon className="size-4" aria-hidden />
              </button>
            </div>
          </div>
          {external && <p className="text-xs text-warning-700 dark:text-warning-300">{ui.external}</p>}
          <div className="flex flex-wrap items-center gap-1.5">
            {(Object.keys(examples) as (keyof typeof examples)[]).map(m => {
              const Icon = examples[m];
              const [label, example] = ui.examples[m];
              return <button type="button" key={m} data-testid={"office-agent-example-" + m} title={example}
                onClick={() => prefill({ mode: m, text: example })}
                className="inline-flex min-h-9 items-center gap-1.5 rounded-lg bg-gray-50 px-2.5 text-xs font-medium hover:bg-brand-50 hover:text-brand-700 dark:bg-white/5 dark:hover:bg-white/10 dark:hover:text-brand-200">
                <Icon aria-hidden className="size-4 text-brand-500 dark:text-brand-300" />{label}
              </button>;
            })}
          </div>
          <details className="text-xs text-gray-600 dark:text-gray-300">
            <summary className="cursor-pointer py-1 font-semibold">{lang === "ko" ? "내 문서를 검색하려면" : "Search your own documents"}</summary>
            <p className="py-2 leading-5">{lang === "ko"
              ? "로컬 모델에서 문서함에 ‘사내 IT 로컬 회의실 안내.txt’처럼 ‘사내 IT 로컬 ’로 시작하는 사무용 TXT를 올리세요. UTF-8, 4 KB 이하, 한 줄 220자 이내로 작성하고 문서 모드에서 핵심어로 검색하세요. 열람 권한이 있는 자료만 검색합니다. 외부 모델의 본문 검색은 사내 IT 예시 6종에 한정합니다. 민감한 자료는 넣지 마세요."
              : "For local search, upload an office TXT named ‘사내 IT 로컬 Topic.txt’ to Documents. Use UTF-8, at most 4 KB and 220 characters per line. Search by keyword in Document mode. Access rules apply. External providers only use six demo files. Exclude sensitive material."}</p>
          </details>
          {!!history.length && <details ref={historyRef} data-testid="office-agent-history" className="text-xs">
            <summary className="cursor-pointer py-1 font-semibold">{ui.history} · {history.length}</summary>
            <div className="mt-1 rounded-lg bg-gray-50 p-2 dark:bg-white/5">
              <div className="flex flex-wrap items-center justify-between gap-1 px-2 py-1">
                <span className="text-gray-500 dark:text-gray-400">{ui.memory}</span>
                <button type="button" onClick={() => setHistory([])} className="font-semibold underline">{ui.erase}</button>
              </div>
              {history.map(q => <button type="button" key={q.text} onClick={() => prefill(q)}
                className="block min-h-8 w-full truncate rounded px-2 text-start hover:bg-brand-50 dark:hover:bg-white/5">{q.text}</button>)}
            </div>
          </details>}
        </fieldset>
      </form>
      <div ref={outputRef} className="min-w-0 scroll-m-4 [overflow-wrap:anywhere] empty:hidden">
        {busy && <div role="status" className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-brand-50 px-3 py-2 text-brand-700 dark:bg-brand-500/10 dark:text-brand-200">
          <span>{phase === "preview" ? common.previewing : common.running}…</span>
          <button type="button" data-testid="office-agent-cancel" className="min-h-8 px-2 font-semibold underline"
            onClick={() => { stop(external && phase === "run" ? common.cloudCancel : common.cancelled); if (external) refreshProviders(); }}>{common.cancel}</button>
        </div>}
        {review && <PlusReview review={review} lang={lang} disabled={!canRun} onBack={() => { stop(); window.requestAnimationFrame(() => inputRef.current?.focus()); }} onConfirm={() => void submit(review)} />}
        {error && <p role="alert" data-testid="office-agent-error" className="mb-2 text-error-600 dark:text-error-300">{error}</p>}
        {answer && <div hidden={!!review || busy}>
          <OfficeAgentAnswer key={answer.result.runId} result={answer.result} question={answer.question} lang={lang}
            onFollow={question => prefill({ mode: "AUTO", text: question }, true)} />
        </div>}
      </div>
    </section>
  );
}
