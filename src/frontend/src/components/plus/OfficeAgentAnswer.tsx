import { useState } from "react";
import { Link } from "react-router";
import { ArrowRightIcon, CopyIcon, DownloadIcon, PencilIcon } from "@/icons";
import { safeHref } from "./plusApi";
import { UI_COPY, type Lang } from "./plusModes";
import PlusFeedback from "./PlusFeedback";
import type { AgentResult } from "./OfficeAgentApi";
import { agentCopy } from "./OfficeAgentCopy";

const action = "inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-gray-200 px-3 text-xs font-semibold hover:bg-gray-50 disabled:opacity-50 dark:border-gray-700 dark:hover:bg-white/5";

async function copyAnswer(text: string) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    // 내부망 HTTP에서는 Clipboard API를 사용할 수 없다.
    const field = document.createElement("textarea");
    field.value = text;
    field.readOnly = true;
    field.style.cssText = "position:fixed;opacity:0";
    document.body.appendChild(field);
    field.select();
    try { return document.execCommand("copy"); } catch { return false; } finally { field.remove(); }
  }
}

function saveMarkdown(content: string) {
  const link = document.createElement("a");
  link.download = "OMNIS-" + new Date().toISOString().slice(0, 10) + ".md";
  link.href = URL.createObjectURL(new Blob([content], { type: "text/markdown;charset=utf-8" }));
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

interface Props {
  result: AgentResult;
  lang: Lang;
  question: string;
  onFollow: (text: string) => void;
}

export default function OfficeAgentAnswer({ result: r, lang, question, onFollow }: Props) {
  const ui = agentCopy[lang];
  const common = UI_COPY[lang];
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(r.draft);
  const [notice, setNotice] = useState("");
  const warning = r.warning || (r.provider === "LOCAL" ? ui.fallback : "");
  const meta = [ui.modes[r.mode], r.provider, r.model, (r.elapsedMs / 1000).toFixed(2) + " s"].filter(Boolean).join(" · ");
  const changed = draft !== r.draft;

  function markdown() {
    // 원문 및 답변을 일반 텍스트로 인용해 외부 이미지나 HTML을 실행하지 않는다.
    const literal = (s: string) => s.replace(/[\\<>[\]*_~`#|!]/g, "\\$&").replace(/\r?\n/g, "  \n");
    return [
      "# " + literal(r.heading), literal(meta) + (changed ? " · " + ui.edited : ""),
      "**" + ui.question + "** " + literal(question), warning && "> " + literal(warning),
      literal(draft), r.scope && "**" + ui.scope + "** " + literal(r.scope),
      "## " + common.sources,
      r.sources.map((s, i) => (i + 1) + ". " + literal([s.title, s.detail, safeHref(s.href)].filter(Boolean).join(" · "))).join("\n") || ui.none,
    ].filter(Boolean).join("\n\n");
  }

  return (
    <article data-testid="office-agent-result" className="space-y-3 border-t border-gray-100 pt-4 text-[13px] text-gray-700 [overflow-wrap:anywhere] dark:border-gray-800 dark:text-gray-200">
      <header>
        <p className="text-xs leading-relaxed text-gray-500 dark:text-gray-400">{ui.question} · {question}</p>
        <h4 className="mt-1 text-base font-bold text-gray-900 dark:text-white">{r.heading}</h4>
        <p className="mt-1 text-xs text-gray-500 tabular-nums dark:text-gray-400">{meta}</p>
      </header>
      {warning && <p data-testid="office-agent-warning" className="rounded-lg bg-warning-50 px-3 py-2 text-warning-800 dark:bg-warning-500/10 dark:text-warning-300">{warning}</p>}
      <div className="grid items-start gap-4 @min-[800px]:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
        <div className="min-w-0 space-y-3">
          {editing ? (
            <textarea aria-label={common.answer} data-testid="office-agent-draft" rows={7} value={draft} spellCheck={false}
              onChange={e => { setDraft(e.target.value); setNotice(""); }}
              className="w-full rounded-xl border border-brand-300 p-3 text-sm leading-6 dark:bg-gray-900" />
          ) : (
            <div data-testid="office-agent-answer" className="text-sm leading-7 whitespace-pre-wrap text-gray-900 dark:text-gray-100">
              {draft.split(/(\[\d+\])/).map((part, index) => {
                const n = Number(part.slice(1, -1));
                const source = index % 2 && r.sources[n - 1];
                return source ? (
                  <button key={index} type="button" title={source.title} aria-label={part + " " + source.title}
                    className="mx-0.5 rounded bg-brand-50 px-1 text-xs leading-5 font-bold text-brand-700 hover:underline dark:bg-white/10 dark:text-brand-200"
                    onClick={() => document.getElementById("office-agent-source-" + n)?.focus()}>{part}</button>
                ) : part;
              })}
            </div>
          )}
          <div className="flex flex-wrap items-center gap-1.5">
            <button className={action} type="button" data-testid="office-agent-edit" onClick={() => setEditing(!editing)}>
              <PencilIcon className="size-4" aria-hidden />{editing ? ui.view : ui.edit}
            </button>
            <button className={action} type="button" data-testid="office-agent-copy" disabled={!draft.trim()}
              onClick={async () => setNotice(await copyAnswer(draft) ? common.copied : common.copyFail)}>
              <CopyIcon className="size-4" aria-hidden />{common.copy}
            </button>
            <button className={action} type="button" data-testid="office-agent-export" disabled={!draft.trim()} onClick={() => saveMarkdown(markdown())}>
              <DownloadIcon className="size-4" aria-hidden />{ui.export}
            </button>
            {changed && <button className="px-1 text-xs underline" type="button" onClick={() => { setDraft(r.draft); setNotice(""); }}>{ui.reset}</button>}
            {notice && <span role="status" className="text-xs">{notice}</span>}
          </div>
          {r.facts.length > 0 && (
            <dl aria-label={common.facts} className="grid gap-2 @min-[460px]:grid-cols-2">
              {r.facts.map((fact, i) => <div key={i} className="rounded-xl bg-gray-50 px-3 py-2 dark:bg-white/5">
                <dt className="text-xs text-gray-500 dark:text-gray-400">{fact.label}</dt>
                <dd className="mt-0.5 font-semibold">{fact.value}</dd>
              </div>)}
            </dl>
          )}
          {r.actions.length > 0 && <div>
            <h5 className="mb-1 font-bold">{common.actions}</h5>
            <ul className="list-disc space-y-1 ps-4 marker:text-brand-500">{r.actions.map((a, i) => <li key={i}>{a}</li>)}</ul>
          </div>}
        </div>
        <aside className="min-w-0 space-y-3 rounded-xl bg-gray-50 px-3.5 py-3 dark:bg-white/5">
          <h5 className="font-bold">{common.sources} · {r.sources.length}</h5>
          <ol data-testid="office-agent-sources" className="custom-scrollbar max-h-72 space-y-2.5 overflow-y-auto">
            {r.sources.map((s, i) => {
              const href = safeHref(s.href);
              const id = "office-agent-source-" + (i + 1);
              return <li id={id} data-testid={id} key={i} tabIndex={-1} className="rounded p-1 focus:bg-brand-100 focus:outline-none dark:focus:bg-brand-500/20">
                <span className="me-1.5 font-bold text-brand-600 dark:text-brand-300">[{i + 1}]</span>
                {href ? <Link to={href} className="font-semibold text-brand-700 hover:underline dark:text-brand-200">{s.title}<ArrowRightIcon aria-hidden className="ms-1 inline size-3.5" /></Link> : <strong>{s.title}</strong>}
                {s.detail && <p className="mt-1 text-xs leading-5 text-gray-600 dark:text-gray-400">{s.detail}</p>}
              </li>;
            })}
          </ol>
          {!r.sources.length && <p>{ui.none}</p>}
          {r.scope && <p className="text-xs leading-5"><strong>{ui.scope}</strong> · {r.scope}</p>}
          <details data-testid="office-agent-trace" className="border-t border-gray-200 pt-2 text-xs dark:border-gray-700">
            <summary className="cursor-pointer py-1 font-semibold">{ui.trace} · {r.trace.length}</summary>
            <ul className="mt-1 space-y-2">{r.trace.map((step, i) => (
              <li key={i} className="flex flex-wrap justify-between gap-1">
                <span title={step.tool}>{step.label || step.tool}</span>
                <span className="tabular-nums">{step.count ? step.count + ui.matches : ui.empty} · {step.ms} ms</span>
              </li>
            ))}</ul>
          </details>
        </aside>
      </div>
      {r.followups.length > 0 && <div className="flex flex-wrap items-center gap-2">
        <h5 className="font-semibold">{ui.next}</h5>
        {r.followups.map((text, i) => <button key={i} type="button" data-testid={"office-agent-followup-" + i} onClick={() => onFollow(text)}
          className="rounded-full bg-brand-50 px-3 py-2 text-start text-xs font-medium text-brand-700 hover:bg-brand-100 dark:bg-brand-500/15 dark:text-brand-200">{text}</button>)}
      </div>}
      {r.runId && <PlusFeedback lang={lang} runId={r.runId} model={r.model} />}
    </article>
  );
}
