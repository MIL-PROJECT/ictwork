import { useEffect, useRef, useState } from "react";
import { RATINGS, sendPlusFeedback, type FeedbackSummary, type PlusRating } from "./plusApi";
import type { Lang } from "./plusModes";
import { cn } from "@/utils";

const labels = {
  ko: {
    title: "이 결과를 업무에 활용할 수 있나요?", USEFUL: "그대로 활용 가능", EDIT: "수정 필요", UNSUITABLE: "부적합",
    error: "평가를 저장하지 못했습니다. 다시 선택하세요.", hint: "이 세션에서만 집계하며 선택을 바꿀 수 있습니다.",
    summary: (s: FeedbackSummary) => "이번 세션 평가 " + s.total + "건 · 그대로 활용 " + s.useful + " · 수정 " + s.edit + " · 부적합 " + s.unsuitable,
  },
  en: {
    title: "Can you use this result?", USEFUL: "Ready to use", EDIT: "Needs editing", UNSUITABLE: "Unsuitable",
    error: "Could not save your rating. Select a rating again.", hint: "Session only. You can change your rating.",
    summary: (s: FeedbackSummary) => "Session ratings " + s.total + " · Ready " + s.useful + " · Edit " + s.edit + " · Unsuitable " + s.unsuitable,
  },
};

export default function PlusFeedback({ lang, runId, model }: { lang: Lang; runId: string; model: string }) {
  const ui = labels[lang];
  const [verdict, setVerdict] = useState<{ rating: PlusRating; stats: FeedbackSummary } | null>(null);
  const [status, setStatus] = useState<"idle" | "sending" | "error">("idle");
  const request = useRef<AbortController | null>(null);

  useEffect(() => () => request.current?.abort(), []);

  async function rate(rating: PlusRating) {
    if (request.current || verdict?.rating === rating) return;
    const controller = new AbortController();
    request.current = controller;
    setStatus("sending");
    try {
      const stats = await sendPlusFeedback(runId, rating, AbortSignal.any([controller.signal, AbortSignal.timeout(12000)]));
      setVerdict({ rating, stats });
      setStatus("idle");
    } catch {
      if (!controller.signal.aborted) setStatus("error");
    } finally {
      request.current = null;
    }
  }

  return (
    <fieldset disabled={status === "sending"} className="min-w-0 border-t border-gray-100 pt-3 text-[13px] dark:border-gray-800">
      <legend className="float-start mb-2 w-full font-semibold text-gray-800 dark:text-gray-100">{ui.title}</legend>
      <div className="clear-both flex flex-wrap gap-1.5">
        {RATINGS.map((rating) => (
          <button type="button" key={rating} data-testid={"plus-feedback-" + rating} aria-pressed={verdict?.rating === rating}
            onClick={() => void rate(rating)}
            className={cn("min-h-9 rounded-full px-3 text-xs font-semibold disabled:opacity-60",
              verdict?.rating === rating ? "bg-brand-500 text-white" : "bg-gray-100 text-gray-700 hover:bg-brand-50 dark:bg-white/5 dark:text-gray-200 dark:hover:bg-white/10")}>
            {ui[rating]}
          </button>
        ))}
      </div>
      <p role="status" data-testid="plus-feedback-summary" className="mt-2 text-xs leading-relaxed text-gray-500 [overflow-wrap:anywhere] dark:text-gray-400">
        {verdict ? model + " · " + ui.summary(verdict.stats) : ui.hint}
      </p>
      {status === "error" && <p role="alert" className="mt-1 text-xs text-error-600 dark:text-error-300">{ui.error}</p>}
    </fieldset>
  );
}
