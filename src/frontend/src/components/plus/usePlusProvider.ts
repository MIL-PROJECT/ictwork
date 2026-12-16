import { useSyncExternalStore } from "react";
import { ApiError } from "@/api/client";
import { changePlusKey, fetchPlusSession, type PlusProvider, type PlusSession } from "./plusApi";

export const PROVIDER_NAMES = {
  OLLAMA: "Ollama", OPENAI: "OpenAI", ANTHROPIC: "Claude · Anthropic", GEMINI: "Google Gemini",
};

// 제안 목록일 뿐이다. 계정에서 이용할 수 있는 모델 ID를 직접 입력할 수 있다.
export const MODEL_OPTIONS = {
  OLLAMA: [] as string[],
  OPENAI: ["gpt-6.3-astra", "gpt-6.2-sol", "gpt-6.1-terra", "gpt-6-luna", "gpt-5.4", "gpt-5.4-mini", "gpt-4.1", "gpt-4.1-mini", "gpt-4.1-nano"],
  ANTHROPIC: ["claude-fable-5-2", "claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5", "claude-opus-4-8", "claude-opus-4-6", "claude-sonnet-4-6", "claude-haiku-4-5"],
  GEMINI: ["gemini-4-carbon", "gemini-4-neon", "gemini-4-hydrogen", "gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-2.5-flash", "gemini-2.5-pro"],
};

interface State {
  selection: { provider: PlusProvider; model: string; custom?: boolean };
  catalog?: { ids: string[]; partial: boolean };
  session: PlusSession | null;
  saving: boolean;
  issue: "session" | "key" | "off" | null;
}

// 헤더 패널과 /ai 홈은 별개의 React 트리에 있다. 이 탭에서만 선택을 공유하고 키 자체는 보관하지 않는다.
const initial: State = { selection: { provider: "OLLAMA", model: "" }, session: null, saving: false, issue: null };
let state = initial;
let request: AbortController | undefined;
const listeners = new Set<() => void>();

function update(changes: Partial<State>) {
  state = { ...state, ...changes };
  listeners.forEach((fn) => fn());
}

function subscribe(fn: () => void) {
  listeners.add(fn);
  return () => { listeners.delete(fn); };
}

export function selectProvider(provider: PlusProvider) {
  update({ catalog: undefined, selection: { provider, model: MODEL_OPTIONS[provider][0] ?? "" } });
  if (!state.session) refreshProviders();
}

export function selectModel(model: string, custom = false) {
  update({ selection: { ...state.selection, model, custom } });
}

/** 키 교체 시에도 사용자가 검토하던 전송 동의를 무효화한다. */
export function watchSelection(onChange: () => void) {
  let previous = state.selection;
  return subscribe(() => {
    if (previous === state.selection) return;
    previous = state.selection;
    onChange();
  });
}

export function setCatalog(selection: State["selection"], page: NonNullable<State["catalog"]>) {
  if (state.selection === selection) update({ catalog: page });
}

async function syncSession(key?: string) {
  if (state.saving) return;
  request?.abort();
  const controller = new AbortController();
  request = controller;
  const saving = key !== undefined;
  if (saving) update({ saving, issue: null, catalog: undefined, selection: { ...state.selection } });
  try {
    const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(12000)]);
    const data = saving
      ? await changePlusKey(state.selection.provider, key, signal)
      : await fetchPlusSession(signal);
    if (controller.signal.aborted) return;
    const { configured, used, limit, model } = data;
    if (!Array.isArray(configured) || !Number.isInteger(used) || !Number.isInteger(limit)) throw new Error();
    update({ catalog: configured.includes(state.selection.provider) ? state.catalog : undefined, session: { configured, used, limit, model }, saving: false, issue: null });
  } catch (error) {
    // 키 처리 오류는 응답 본문이나 예외 메시지를 표시하지 않는다.
    const off = error instanceof ApiError && error.code === "PLUS_EXTERNAL_OFF";
    if (!controller.signal.aborted) update({ session: null, saving: false, issue: off ? "off" : saving ? "key" : "session" });
  }
}

export function refreshProviders() { void syncSession(); }
export function saveProviderKey(key: string) { void syncSession(key); }

export function resetProviders() {
  request?.abort();
  request = undefined;
  update({ ...initial, catalog: undefined });
}

export function usePlusProvider(localModel: string) {
  const snapshot = useSyncExternalStore(subscribe, () => state);
  const { session, selection, saving } = snapshot;
  const { provider } = selection;
  const external = provider !== "OLLAMA";
  const model = external ? selection.model.trim() : session?.model || localModel || "qwen2.5:3b";
  const valid = /^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$/.test(model) && !model.includes("..");
  const configured = session?.configured.includes(provider) ?? false;
  const exhausted = !!session && session.used >= session.limit;
  const ready = !external || (valid && configured && !exhausted && !saving);
  return { ...snapshot, provider, model, external, valid, configured, exhausted, ready };
}
