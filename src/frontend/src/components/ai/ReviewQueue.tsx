import { fetchReceipts, type ItemListItem } from "@/api/work";
import { cn } from "@/utils";
import { useCallback, useEffect, useId, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";

/**
 * 업무 분석 ▸ 접수 건 영향 검토 진입점: 로그인 사용자의 실제 접수 대기 목록(기존 GET /api/work/receipts)에서
 * 검토할 처리 건을 최대 3건 보이고, 처리 건 상세(/work/items/:id?from=receipts)의 영향 검토로 보낸다. 새 API는 쓰지 않는다.
 * 이 파일만 고치도록 문구는 여기에 한국어·영어로 둔다 (다른 언어는 영어).
 * 그리는 쪽(AiWorkbench)이 GET /api/ai/review/config 의 enabled=true를 확인한 뒤에만 마운트한다: 마운트되어야 접수 목록을 읽고, 언마운트하면 요청을 끊는다
 */

const MAX = 3;

const TEXT = {
  ko: {
    title: "접수 건 영향 검토",
    help: "실제 접수 대기 건을 열어 원문과 이력을 근거로 영향을 검토합니다.",
    loading: "접수 대기 건을 불러오는 중입니다.",
    failed: "접수 대기 목록을 불러오지 못했습니다.",
    retry: "다시 시도",
    empty: "지금 검토할 접수 대기 건이 없습니다.",
    all: "업무 접수 전체 보기",
    urgent: "긴급",
    more: (n: number) => `외 ${n}건`,
    lexical:
      "분류·우선순위 탭은 입력한 낱말을 규칙과 맞춰 보는 어휘 기준 제안입니다. 실제 접수 건의 원문과 이력을 근거로 판단하려면 위의 접수 건 영향 검토에서 건을 여세요.",
  },
  en: {
    title: "Impact review of received items",
    help: "Open a real pending item to review its impact from the original request and history.",
    loading: "Loading pending items.",
    failed: "Pending items could not be loaded.",
    retry: "Try again",
    empty: "No pending items to review right now.",
    all: "View all received items",
    urgent: "Urgent",
    more: (n: number) => `${n} more`,
    lexical:
      "The Triage tab matches the words you enter against rules; it is a vocabulary-based suggestion. To judge from a real item's original request and history, open it from Impact review of received items above.",
  },
} as const;

function useText() {
  const { i18n } = useTranslation();
  const lng = i18n.resolvedLanguage ?? i18n.language ?? "ko";
  return lng.startsWith("ko") ? TEXT.ko : TEXT.en;
}

/** 접수 대기(RECEIVED) 건만, 긴급 먼저(같으면 서버 순서) */
function reviewable(items: ItemListItem[]): ItemListItem[] {
  return items
    .filter((item) => item.status === "RECEIVED")
    .map((item, index) => ({ item, index }))
    .sort((a, b) => (a.item.priority === b.item.priority ? a.index - b.index : a.item.priority === "URGENT" ? -1 : 1))
    .map((x) => x.item);
}

type State = { status: "loading" } | { status: "failed" } | { status: "ready"; items: ItemListItem[] };

export default function ReviewQueue() {
  const text = useText();
  const headingId = useId();
  const [state, setState] = useState<State>({ status: "loading" });
  const pending = useRef<AbortController | null>(null);

  // 읽기를 시작하고 그 요청의 AbortController를 돌려준다. 새로 읽으면 이전 요청의 늦은 응답은 버린다
  const load = useCallback(() => {
    pending.current?.abort();
    const controller = new AbortController();
    pending.current = controller;
    void fetchReceipts(controller.signal).then(
      (list) => {
        if (!controller.signal.aborted) setState({ status: "ready", items: reviewable(list) });
      },
      () => {
        if (!controller.signal.aborted) setState({ status: "failed" });
      },
    );
    return controller;
  }, []);

  useEffect(() => {
    const controller = load();
    return () => controller.abort();
  }, [load]);

  const retry = () => {
    setState({ status: "loading" });
    load();
  };

  const shown = state.status === "ready" ? state.items.slice(0, MAX) : [];
  const rest = state.status === "ready" ? state.items.length - shown.length : 0;

  return (
    <section
      aria-labelledby={headingId}
      data-testid="ai-review-queue"
      data-state={state.status}
      className="omnis-panel flex shrink-0 flex-wrap items-center gap-x-4 gap-y-2 rounded-[14px] bg-white px-4 py-2.5 break-keep dark:bg-gray-900 dark:ring-1 dark:ring-gray-800 dark:ring-inset"
    >
      <div className="min-w-0 basis-full sm:basis-auto">
        <h2 id={headingId} className="text-[13px] font-bold text-gray-900 dark:text-white/90">
          {text.title}
        </h2>
        <p data-guide="" className="text-[11.5px] text-gray-500 dark:text-gray-400">
          {text.help}
        </p>
      </div>

      <div className="flex min-w-0 flex-1 flex-wrap items-center gap-x-3 gap-y-1.5" aria-live="polite">
        {state.status === "loading" && <p className="text-xs text-gray-500 dark:text-gray-400">{text.loading}</p>}
        {state.status === "failed" && (
          <p role="alert" className="flex flex-wrap items-center gap-2 text-xs text-error-600 dark:text-error-400">
            {text.failed}
            <button
              type="button"
              data-testid="ai-review-queue-retry"
              onClick={retry}
              className="rounded-md px-2 py-1 font-medium text-brand-600 ring-1 ring-gray-300 ring-inset hover:bg-gray-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-500 dark:text-brand-300 dark:ring-gray-700 dark:hover:bg-white/5"
            >
              {text.retry}
            </button>
          </p>
        )}
        {state.status === "ready" && shown.length === 0 && <p className="text-xs text-gray-500 dark:text-gray-400">{text.empty}</p>}
        {shown.length > 0 && (
          <ul className="flex min-w-0 flex-wrap gap-1.5">
            {shown.map((item) => (
              <li key={item.id} className="min-w-0 max-w-full">
                <Link
                  to={`/work/items/${item.id}?from=receipts`}
                  data-testid="ai-review-queue-item"
                  title={item.title}
                  className={cn(
                    "flex max-w-full min-w-0 items-center gap-1.5 rounded-lg bg-gray-50 px-2.5 py-1.5 text-[12.5px] font-medium text-brand-600 ring-1 ring-gray-200 ring-inset hover:bg-brand-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-500 dark:bg-white/5 dark:text-brand-300 dark:ring-gray-700",
                    "sm:max-w-[16rem]",
                  )}
                >
                  {item.priority === "URGENT" && (
                    <span className="shrink-0 rounded bg-error-600 px-1 text-[10.5px] leading-4 font-semibold text-white">{text.urgent}</span>
                  )}
                  <span className="min-w-0 truncate">{item.title}</span>
                </Link>
              </li>
            ))}
          </ul>
        )}
        {rest > 0 && <span className="text-xs text-gray-500 tabular-nums dark:text-gray-400">{text.more(rest)}</span>}
      </div>

      <Link
        to="/approvals/receipts"
        className="shrink-0 text-xs font-medium text-gray-600 underline-offset-2 hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-500 dark:text-gray-400"
      >
        {text.all}
      </Link>
    </section>
  );
}

/** 분류·우선순위 탭 안내: 이 탭이 어휘(입력 낱말) 기준 규칙 제안임을 분명히 한다 */
export function LexicalTriageNote() {
  const text = useText();
  return (
    <p data-testid="ai-triage-lexical-note" className="mt-3 rounded-lg bg-gray-50 px-3 py-2 text-[11.5px] leading-relaxed break-keep text-gray-600 dark:bg-white/5 dark:text-gray-400">
      {text.lexical}
    </p>
  );
}
