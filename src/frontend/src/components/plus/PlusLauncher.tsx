import { AiIcon } from "@/icons";
import { useAuth } from "@/context/AuthContext";
import { cn } from "@/utils";
import { useCallback, useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { useLocation } from "react-router";
import PlusPanel from "./PlusPanel";
import { usePlusConfig } from "./usePlusEnabled";
import { refreshProviders, resetProviders } from "./usePlusProvider";
import { PLUS_OPEN_EVENT, PLUS_TEXT_LIMIT, isPlusMode, type PlusMode, type PlusOpenDetail } from "./plusApi";
import { MODE_COPY, UI_COPY, plusLang, recommendMode } from "./plusModes";

/**
 * 상단바 [AI+] 단추와 작업 패널. 일반 화면 어디서든 열고, 지금 화면에 맞는 모드를 먼저 고른다.
 * window 'omnis-plus' 이벤트({mode,text})로도 열린다. 내용 없는 이벤트는 열기/닫기 전환
 */
export default function PlusLauncher() {
  const { i18n } = useTranslation();
  const lang = plusLang(i18n.resolvedLanguage ?? i18n.language);
  const ui = UI_COPY[lang];
  const { pathname } = useLocation();
  const { enabled, model } = usePlusConfig();
  const { user } = useAuth();
  useEffect(() => {
    if (!enabled || !user?.loginId) return;
    refreshProviders();
    window.addEventListener("focus", refreshProviders);
    return () => {
      window.removeEventListener("focus", refreshProviders);
      resetProviders();
    };
  }, [enabled, user?.loginId]);
  const [open, setOpen] = useState(false);
  const [expanded, setExpanded] = useState(false);
  const [mode, setMode] = useState<PlusMode>("TODAY");
  const [text, setText] = useState("");
  const [focusId, setFocusId] = useState<number | null>(null);
  // 열 때마다 새 번호: 패널을 새로 그려 이전 결과·진행 중 요청을 버린다
  const [session, setSession] = useState(0);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const triggerRef = useRef<HTMLElement | null>(null);
  const recommended = recommendMode(pathname);

  const pathRef = useRef(pathname);
  useEffect(() => { pathRef.current = pathname; }, [pathname]);

  const openWith = useCallback((detail: PlusOpenDetail) => {
    const focused = document.activeElement;
    if (focused instanceof HTMLElement && !focused.closest('[data-testid="plus-panel"]')) triggerRef.current = focused;
    const rec = recommendMode(pathRef.current);
    const next = isPlusMode(detail.mode) ? detail.mode : rec.mode;
    setMode(next);
    setText(typeof detail.text === "string" ? detail.text.slice(0, PLUS_TEXT_LIMIT) : "");
    setFocusId(next === "TODAY" ? rec.focusId : null);
    setSession((n) => n + 1);
    setOpen(true);
  }, []);
  const close = useCallback(() => {
    // 닫으면 입력·결과를 모두 버린다(패널이 언마운트되며 요청도 끊김). 권한 밖 내용을 남기지 않는다
    setOpen(false); setExpanded(false); setText("");
    const trigger = triggerRef.current;
    (trigger?.isConnected && trigger !== document.body ? trigger : buttonRef.current)?.focus();
    triggerRef.current = null;
  }, []);

  const openRef = useRef(open);
  useEffect(() => { openRef.current = open; }, [open]);
  useEffect(() => {
    if (!enabled) return;
    const onOpen = (event: Event) => {
      const detail = ((event as CustomEvent<PlusOpenDetail | null>).detail ?? {}) as PlusOpenDetail;
      const empty = detail.mode === undefined && detail.text === undefined;
      if (empty && openRef.current) { setOpen(false); setExpanded(false); setText(""); }
      else openWith(detail);
    };
    window.addEventListener(PLUS_OPEN_EVENT, onOpen);
    return () => window.removeEventListener(PLUS_OPEN_EVENT, onOpen);
  }, [enabled, openWith]);
  if (!enabled) return null;
  return (
    <>
      <button
        ref={buttonRef}
        type="button"
        data-testid="plus-open"
        onClick={() => (open ? close() : openWith({}))}
        aria-expanded={open}
        aria-haspopup="dialog"
        aria-label={ui.openLabel}
        title={`${ui.recommended}: ${MODE_COPY[lang][recommended.mode].name}`}
        className={cn(
          "inline-flex h-9 items-center gap-1.5 rounded-full px-3.5 text-[12.5px] font-bold whitespace-nowrap shadow-theme-md focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-500",
          open ? "bg-brand-600 text-white" : "bg-brand-500 text-white hover:bg-brand-600 dark:bg-brand-500/90 dark:hover:bg-brand-500",
        )}
      >
        <AiIcon className="size-4" aria-hidden="true" />
        {ui.open}
      </button>
      {open && (
        <PlusPanel
          key={session}
          localModel={model}
          lang={lang}
          ui={ui}
          mode={mode}
          text={text}
          focusId={focusId}
          recommended={recommended.mode}
          pathname={pathname}
          expanded={expanded}
          onMode={setMode}
          onText={setText}
          onFocusId={setFocusId}
          onExpanded={setExpanded}
          onClose={close}
        />
      )}
    </>
  );
}
