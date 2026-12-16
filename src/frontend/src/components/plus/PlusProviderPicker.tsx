import { useId, useRef, useState } from "react";
import PlusDiagnostics from "./PlusDiagnostics";
import { KeyIcon } from "@/icons";
import { cn } from "@/utils";
import { PROVIDERS } from "./plusApi";
import type { Lang } from "./plusModes";
import { MODEL_OPTIONS, PROVIDER_NAMES, refreshProviders, saveProviderKey, selectModel, selectProvider, usePlusProvider } from "./usePlusProvider";

const labels = {
  ko: {
    provider: "AI+ 제공업체", model: "모델 ID", local: "로컬", cloud: "외부 API", key: "API 키",
    keyHint: "로그인 세션 동안 이 서버의 메모리에만 보관합니다. 로그아웃 또는 세션 만료 시 삭제됩니다.",
    keyInvalid: "공백 없이 영문·숫자·기호로 10~512자를 입력하세요.",
    modelInvalid: "영문·숫자로 시작하는 모델 ID를 입력하세요. 영문·숫자 및 . _ - 기호만 100자까지 허용하며 연속된 점은 제외합니다.",
    modelHint: "목록에서 선택하거나 사용할 모델 ID를 직접 입력하세요.",
    checking: "세션 확인 중", active: "세션 키 등록됨", save: "키 등록", remove: "키 삭제", retry: "상태 확인",
    keyError: "키를 처리하지 못했습니다. 등록 상태를 확인하세요.", sessionError: "키 등록 상태를 확인하지 못했습니다.",
    off: "외부 전송이 꺼져 있습니다. AI+ 실행 옵션과 관리자의 AI 설정을 확인하세요.",
    usage: "외부 호출", max: "이번 세션의 외부 호출 한도에 도달했습니다.",
  },
  en: {
    provider: "AI+ provider", model: "Model ID", local: "Local", cloud: "External API", key: "API key",
    keyHint: "Held in server memory until you sign out or the session expires.",
    keyInvalid: "Use 10–512 printable ASCII characters without spaces.",
    modelInvalid: "Use up to 100 letters, digits, dots, underscores or hyphens. Start with a letter or digit and avoid consecutive dots.",
    modelHint: "Choose a suggestion or enter a model ID.",
    checking: "Checking session", active: "Session key added", save: "Add key", remove: "Clear key", retry: "Check status",
    keyError: "Could not update the key. Check the session status.", sessionError: "Could not check the session key status.",
    off: "External calls are disabled. Check the AI+ launch options and the administrator’s AI settings.",
    usage: "External calls", max: "External call limit reached for this session.",
  },
};

const control = "h-9 w-full min-w-0 rounded-lg border border-gray-200 bg-white px-2.5 text-[13px] font-medium text-gray-800 focus:border-brand-400 focus:outline-2 focus:outline-brand-500/20 disabled:opacity-60 dark:border-gray-700 dark:bg-gray-900 dark:text-gray-100";
const secondary = "h-9 shrink-0 rounded-lg border border-gray-200 bg-white px-3 text-xs font-semibold text-gray-700 hover:bg-gray-100 disabled:opacity-50 dark:border-gray-700 dark:bg-gray-900 dark:text-gray-200 dark:hover:bg-white/10";

function KeyField({ lang }: { lang: Lang }) {
  const input = useRef<HTMLInputElement>(null);
  const [invalid, setInvalid] = useState(false);
  const ui = labels[lang];

  function save() {
    const field = input.current;
    if (!field) return;
    const value = field.value.trim();
    if (!/^[!-~]{10,512}$/.test(value)) {
      setInvalid(true);
      field.focus();
      return;
    }
    field.value = "";
    saveProviderKey(value);
  }

  return (
    <>
      <div className="flex items-center gap-2">
        <input ref={input} type="password" data-testid="plus-key" aria-label={ui.key} aria-invalid={invalid}
          autoComplete="off" autoCorrect="off" autoCapitalize="none" spellCheck={false}
          onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); save(); } }}
          onInput={() => setInvalid(false)} placeholder={ui.key} className={control} />
        <button type="button" data-testid="plus-save-key" onClick={save} className="h-9 shrink-0 rounded-lg bg-brand-500 px-3 text-xs font-semibold text-white hover:bg-brand-600">{ui.save}</button>
      </div>
      {invalid && <p role="alert" className="text-error-600 dark:text-error-300">{ui.keyInvalid}</p>}
    </>
  );
}

export default function PlusProviderPicker({ lang, localModel, disabled }: { lang: Lang; localModel: string; disabled?: boolean }) {
  const id = useId();
  const ui = labels[lang];
  const { selection, catalog, provider, model, external, configured, valid, exhausted, session, saving, issue } = usePlusProvider(localModel);
  const presets = MODEL_OPTIONS[provider].filter((name) => !catalog?.ids.includes(name));
  return (
    <fieldset disabled={disabled || saving} aria-label={ui.provider} className="min-w-0 space-y-2 text-xs leading-relaxed text-gray-600 dark:text-gray-300">
      <div className="grid grid-cols-[minmax(0,2fr)_minmax(0,3fr)] gap-2">
        <label className="min-w-0">
          <span className="mb-1 block text-[11.5px] font-semibold">{ui.provider}</span>
          <select data-testid="plus-provider" value={provider} onChange={(e) => {
            const selected = PROVIDERS.find((item) => item === e.target.value);
            if (selected) selectProvider(selected);
          }} className={cn(control,"cursor-pointer pe-1")}>
            {PROVIDERS.map((item) => <option key={item} value={item}>{PROVIDER_NAMES[item]}</option>)}
          </select>
        </label>
        <div className="min-w-0">
          <label htmlFor={id} className="mb-1 flex min-w-0 items-center justify-between gap-1 text-[11.5px] font-semibold">
            {ui.model}
            <span className={cn("inline-flex items-center gap-1", external ? "text-warning-700 dark:text-warning-300" : "text-success-700 dark:text-success-300")}>
              <span aria-hidden className="size-1.5 rounded-full bg-current" />{external ? ui.cloud : ui.local}
            </span>
          </label>
          {external ? <select id={id} data-testid="plus-model" value={selection.custom ? "__custom" : model}
              className={cn(control, "cursor-pointer pe-1")} title={model}
              onChange={(e) => e.target.value==="__custom" ? selectModel("",true) : selectModel(e.target.value)}>
            {catalog && catalog.ids.length>0 && <optgroup label={lang==="ko" ? "계정에서 조회한 모델" : "Account models"}>
              {catalog.ids.map((value)=><option key={value} value={value}>{value}</option>)}
            </optgroup>}
            {presets.length>0 && <optgroup label={lang==="ko" ? "추천 모델 · 권한 미확인" : "Suggested · not verified"}>
              {presets.map((value)=><option key={value} value={value}>{value}</option>)}
            </optgroup>}
            {!selection.custom && !presets.includes(model) && !catalog?.ids.includes(model) && <option value={model}>{model}</option>}
            <option value="__custom">{lang==="ko" ? "모델 ID 직접 입력…" : "Enter a model ID…"}</option>
          </select> : <input id={id} data-testid="plus-model" value={model} readOnly className={cn(control,"bg-gray-50 dark:bg-white/5")} />}
        </div>
      </div>
      {external && (
        <div className="space-y-1.5">
          {selection.custom && <input type="text" data-testid="plus-custom-model" aria-label={ui.model}
            value={selection.model} autoComplete="off" autoCapitalize="none" spellCheck={false}
            placeholder={ui.modelHint} onChange={(e) => selectModel(e.target.value,true)} className={control} />}
          {catalog && <p className="break-keep text-[11.5px]">{lang==="ko" ?
            ("계정에서 조회된 후보 "+catalog.ids.length+"개"+(catalog.partial ? " (일부 목록)" : "")+" · "+(catalog.ids.includes(model) ? "선택 모델 포함" : "선택 모델 미포함")) :
            ("Account candidates "+catalog.ids.length+(catalog.partial ? " (partial)" : "")+(catalog.ids.includes(model) ? " · listed" : " · not listed"))}</p>}
          {!valid && <p role="alert" className="text-error-600 dark:text-error-300">{ui.modelInvalid}</p>}
          {issue ? (
            <div className="flex items-center justify-between gap-2">
              <p role="alert" className="text-error-600 dark:text-error-300">{issue === "off" ? ui.off : issue === "key" ? ui.keyError : ui.sessionError}</p>
              <button type="button" onClick={refreshProviders} className={secondary}>{ui.retry}</button>
            </div>
          ) : !session ? <p role="status">{ui.checking}</p> : configured ? (
            <div className="flex items-center justify-between gap-2">
              <span role="status" className="inline-flex items-center gap-1.5 font-semibold text-success-700 dark:text-success-300"><KeyIcon className="size-4" aria-hidden />{ui.active}</span>
              <button type="button" data-testid="plus-clear-key" className={secondary} onClick={() => saveProviderKey("")}>{ui.remove}</button>
            </div>
          ) : <KeyField key={provider} lang={lang} />}
          {session && <p className="text-[11.5px] text-gray-500 dark:text-gray-400">
            <span data-testid="plus-usage" className="me-2 inline-block font-semibold text-gray-700 tabular-nums dark:text-gray-200">{ui.usage} {session.used}/{session.limit}</span>
            {ui.keyHint}
          </p>}
          {exhausted && <p role="alert" className="text-warning-700 dark:text-warning-300">{ui.max}</p>}
        </div>
      )}
      <PlusDiagnostics lang={lang} localModel={localModel} />
    </fieldset>
  );
}
