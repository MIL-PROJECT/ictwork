import {
  AiIcon, ArrowRightIcon, CalendarAltIcon, ChatIcon, ChipIcon, CheckCircleIcon, DashboardAltIcon, DocsIcon, GroupIcon,
  IntegrationAltIcon, ListIcon, PaperPlaneIcon, PencilIcon, TaskIcon,
} from "@/icons";
import { cn } from "@/utils";
import type { ComponentType, SVGProps } from "react";
import { useTranslation } from "react-i18next";
import { PLUS_MODES, TEXT_REQUIRED, openPlus, type PlusMode } from "./plusApi";
import PlusProviderPicker from "./PlusProviderPicker";
import OfficeAgent from "./OfficeAgent";
import { ASK_EXAMPLES, MODE_COPY, UI_COPY, plusLang } from "./plusModes";

const ICONS: Record<PlusMode, ComponentType<SVGProps<SVGSVGElement>>> = {
  ASK: ChatIcon, TODAY: TaskIcon, APPROVAL: CheckCircleIcon, SCHEDULE: CalendarAltIcon, PEOPLE: GroupIcon, ASSET: ChipIcon,
  DOCS: DocsIcon, OPS: DashboardAltIcon, DIAGRAM: IntegrationAltIcon, WRITE: PencilIcon, MINUTES: ListIcon, REPLY: PaperPlaneIcon,
};
const LOOKUP = PLUS_MODES.filter((m) => !TEXT_REQUIRED.has(m));
const COMPOSE = PLUS_MODES.filter((m) => m !== "ASK" && TEXT_REQUIRED.has(m));

export default function PlusHome({ model }: { model: string }) {
  const { i18n } = useTranslation();
  const lang = plusLang(i18n.resolvedLanguage ?? i18n.language);
  const ui = UI_COPY[lang];
  const copy = MODE_COPY[lang];

  const card = (m: PlusMode, compose: boolean) => {
    const Icon = ICONS[m];
    return (
      <li key={m} className="min-w-0">
        <button
          type="button"
          data-testid={`plus-guide-${m}`}
          aria-label={`${copy[m].name} ${ui.start}`}
          title={copy[m].example}
          onClick={() => openPlus({ mode: m })}
          className="group flex h-full w-full items-start gap-2.5 rounded-2xl bg-white p-3.5 text-start ring-1 ring-gray-100 transition-shadow ring-inset hover:shadow-theme-md hover:ring-brand-200 focus-visible:outline-2 focus-visible:outline-brand-500 dark:bg-white/[0.03] dark:ring-gray-800 dark:hover:ring-brand-500"
        >
          <span aria-hidden className={cn("grid size-9 shrink-0 place-items-center rounded-xl [&_svg]:size-[18px]",
            compose ? "bg-brand-500 text-white" : "bg-brand-50 text-brand-500 dark:bg-white/10 dark:text-brand-300")}>
            <Icon />
          </span>
          <span className="min-w-0 flex-1">
            <span className="flex items-center justify-between gap-1 text-sm leading-snug font-bold tracking-[-0.2px] text-gray-900 dark:text-white/90">
              {copy[m].name}
              <ArrowRightIcon aria-hidden className="size-4 shrink-0 text-gray-400 group-hover:text-brand-500" />
            </span>
            <span className="mt-1 block text-[12.5px] leading-relaxed break-keep text-gray-500 dark:text-gray-400">{copy[m].purpose}</span>
          </span>
        </button>
      </li>
    );
  };

  const group = (key: "lookup" | "compose", modes: readonly PlusMode[]) => (
    <section aria-labelledby={`plus-home-${key}`}>
      <div className="mb-2 flex items-baseline gap-2.5">
        <h3 id={`plus-home-${key}`} className="text-[15px] font-bold tracking-[-0.3px] text-gray-900 dark:text-white/90">{ui[key]}</h3>
        <span className="text-[12px] text-gray-400 dark:text-gray-500">{key === "lookup" ? ui.lookupHint : ui.composeHint}</span>
        <span className="ms-auto text-[12px] font-semibold text-gray-400 tabular-nums dark:text-gray-500">{modes.length}</span>
      </div>
      <ul className={cn("grid gap-2.5", key === "lookup" ? "@min-[480px]:grid-cols-2 @min-[940px]:grid-cols-4" : "@min-[690px]:grid-cols-3")}>
        {modes.map((m) => card(m, key === "compose"))}
      </ul>
    </section>
  );

  return (
    <div data-testid="plus-home" className="@container flex min-w-0 flex-col gap-4 p-0.5">
      <section aria-labelledby="plus-home-title" className="omnis-panel rounded-[20px] bg-white px-4 py-3.5 dark:bg-white/[0.03] dark:ring-1 dark:ring-gray-800 dark:ring-inset">
        <div className="grid items-start gap-3 @min-[760px]:grid-cols-[minmax(0,1fr)_minmax(360px,44%)_auto]">
          <div className="flex items-center gap-3 @min-[760px]:pt-2">
            <span aria-hidden className="grid size-10 shrink-0 place-items-center rounded-xl bg-brand-500 text-white [&_svg]:size-5"><AiIcon /></span>
            <div>
              <h2 id="plus-home-title" className="text-[17px] leading-snug font-bold tracking-[-0.4px] text-gray-900 dark:text-white/90">{ui.homeTitle}</h2>
              <p className="mt-0.5 text-[12.5px] break-keep text-gray-500 dark:text-gray-400">{ui.homeLead}</p>
            </div>
          </div>
          <PlusProviderPicker lang={lang} localModel={model} />
          <button type="button" onClick={() => openPlus({})} className="inline-flex h-9 items-center justify-center gap-1.5 rounded-lg bg-brand-500 px-4 text-[13px] font-semibold text-white hover:bg-brand-600 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-500 @min-[760px]:mt-[23px]">
            {ui.openPanel}<ArrowRightIcon className="size-4" aria-hidden />
          </button>
        </div>
        <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-gray-100 pt-3 dark:border-gray-800">
          <button type="button" data-testid="plus-guide-ASK" onClick={() => openPlus({ mode: "ASK" })}
            className="me-2 inline-flex min-h-9 items-center gap-2 rounded-lg text-sm font-bold text-brand-600 hover:underline dark:text-brand-300">
            <ChatIcon aria-hidden className="size-4" />{copy.ASK.name}<ArrowRightIcon aria-hidden className="size-4" />
          </button>
          {ASK_EXAMPLES[lang].map((example, i) => (
            <button type="button" key={i} data-testid={`plus-ask-example-${i}`} onClick={() => openPlus({ mode: "ASK", text: example })}
              className="min-h-9 rounded-full bg-brand-50 px-3 py-1.5 text-start text-[12.5px] font-medium text-brand-700 hover:bg-brand-100 dark:bg-white/5 dark:text-brand-200 dark:hover:bg-white/10">
              {example}
            </button>
          ))}
        </div>
      </section>
      <OfficeAgent lang={lang} localModel={model} />
      {group("lookup", LOOKUP)}
      {group("compose", COMPOSE)}
    </div>
  );
}
