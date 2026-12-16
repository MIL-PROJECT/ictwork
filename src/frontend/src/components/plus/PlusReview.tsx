import { useEffect, useState } from "react";
import type { PlusPreview } from "./plusApi";
import type { Lang } from "./plusModes";
import { PROVIDER_NAMES } from "./usePlusProvider";

const labels = {
  ko: {
    caption: "외부로 전송할 내용", consent: "위 내용을 확인했으며 이번 1회 전송과 API 비용에 동의합니다.",
    warning: "외부 API 비용이 발생할 수 있습니다. 실제 업무 자료·개인정보·기밀이 없는 예시인지 확인하세요.",
    note: "응답 형식 등 일부 API 설정은 표시하지 않습니다. 시간 초과도 호출 한도에 포함됩니다.",
    send: "동의하고 1회 전송", back: "입력으로 돌아가기", expired: "확인 시간이 지났습니다. 전송 내용을 다시 확인하세요.",
    seconds: "초 남음",
  },
  en: {
    caption: "Content to be sent", consent: "I reviewed the content and agree to one external call and possible API charges.",
    warning: "The external API may incur fees. Use sample data only. Exclude real records, personal information and secrets.",
    note: "Some API settings, such as the response format, are omitted. Timeouts count toward the call limit.",
    send: "Confirm and send once", back: "Back to input", expired: "Preview expired. Review the message again.",
    seconds: "s left",
  },
};

interface Props {
  review: PlusPreview & { expiresAt: number };
  lang: Lang;
  disabled: boolean;
  onConfirm: () => void;
  onBack: () => void;
}

export default function PlusReview({ review, lang, disabled, onConfirm, onBack }: Props) {
  const ui = labels[lang];
  const [accepted, setAccepted] = useState(false);
  const [seconds, setSeconds] = useState(review.expiresSeconds);
  useEffect(() => {
    const timer = window.setInterval(() => {
      const left = Math.ceil((review.expiresAt - Date.now()) / 1000);
      setSeconds(Math.max(0, left));
      if (left <= 0) window.clearInterval(timer);
    }, 1000);
    return () => window.clearInterval(timer);
  }, [review.expiresAt]);

  return (
    <div data-testid="plus-preview" className="min-w-0 space-y-3 rounded-2xl border border-warning-200 bg-warning-50/60 p-4 text-[13px] leading-relaxed text-gray-700 dark:border-warning-500/30 dark:bg-warning-500/5 dark:text-gray-200">
      <div className="flex flex-wrap items-center justify-between gap-1">
        <h3 className="font-bold [overflow-wrap:anywhere]">{PROVIDER_NAMES[review.provider]} · {review.model}</h3>
        <span className="text-xs tabular-nums">{seconds}{ui.seconds}</span>
      </div>
      <p className="font-medium text-warning-800 dark:text-warning-300">{ui.warning}</p>
      <details open>
        <summary className="cursor-pointer font-semibold">{ui.caption}</summary>
        <pre data-testid="plus-payload" tabIndex={0} className="custom-scrollbar mt-2 max-h-60 overflow-y-auto rounded-lg border border-gray-200 bg-white p-3 font-mono text-[12px] leading-relaxed whitespace-pre-wrap [overflow-wrap:anywhere] dark:border-gray-700 dark:bg-gray-900">{review.payload}</pre>
        <p className="mt-1 text-xs leading-relaxed text-gray-500 dark:text-gray-400">{ui.note}</p>
      </details>
      {seconds > 0 ? (
        <label className="flex cursor-pointer items-start gap-2 font-medium">
          <input data-testid="plus-consent" type="checkbox" checked={accepted} onChange={(e) => setAccepted(e.target.checked)}
            className="mt-0.5 size-4 shrink-0 accent-brand-500" />
          {ui.consent}
        </label>
      ) : <p role="alert">{ui.expired}</p>}
      <div className="flex flex-wrap-reverse items-center gap-2">
        <button type="button" onClick={onBack} className="h-10 rounded-lg px-2 font-semibold hover:underline">{ui.back}</button>
        <button type="button" data-testid="plus-confirm" disabled={!accepted || disabled || !seconds} onClick={onConfirm}
          className="min-h-10 flex-1 rounded-lg bg-brand-500 px-3 font-semibold text-white hover:bg-brand-600 disabled:cursor-not-allowed disabled:opacity-50">{ui.send}</button>
      </div>
    </div>
  );
}
