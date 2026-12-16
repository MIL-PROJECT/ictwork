import { useEffect, useRef, useState } from "react";
import { ApiError } from "@/api/client";
import { cn } from "@/utils";
import type { Lang } from "./plusModes";
import { type CheckAction, type DiagnosticResult, testPlusConnection } from "./plusApi";
import { PROVIDER_NAMES, refreshProviders, setCatalog, usePlusProvider, watchSelection } from "./usePlusProvider";

const button = "inline-flex min-h-9 items-center justify-center gap-2 rounded-lg border px-3 text-xs font-semibold disabled:cursor-not-allowed disabled:opacity-50";
const normal = cn(button,"border-gray-200 bg-white text-gray-700 hover:bg-gray-50 dark:border-gray-700 dark:bg-gray-900 dark:text-gray-200");
const primary = cn(button,"border-brand-500 bg-brand-500 text-white hover:bg-brand-600");

export default function PlusDiagnostics({lang, localModel}: {lang: Lang; localModel: string}) {
  const ko = lang === "ko";
  const {provider,selection,external,configured,model,ready,exhausted,catalog} = usePlusProvider(localModel);
  const [busy,setBusy] = useState<CheckAction>();
  const [result,setResult] = useState<DiagnosticResult>();
  const [error,setError] = useState("");
  const current = useRef<AbortController | null>(null);
  const preview = result?.preview;
  const list = result?.action === "LIST";
  const name = PROVIDER_NAMES[provider];
  const missing = external && !configured;

  useEffect(() => {
    const abort = () => { current.current?.abort(); current.current = null; };
    const detach = watchSelection(() => { abort(); setResult(undefined); setError(""); setBusy(undefined); });
    return () => { detach(); abort(); };
  },[]);

  async function run(action: CheckAction, ticket="") {
    if (current.current || missing || (action==="ECHO" && !ready)) return;
    const ctl = new AbortController();
    current.current = ctl;
    setBusy(action); setError(""); setResult(undefined);
    const mustPreview = external && !ticket;
    const isList = action==="LIST";
    try {
      const id = isList ? "" : model;
      const response = await testPlusConnection(provider,id,action,ticket,AbortSignal.any([ctl.signal,AbortSignal.timeout(mustPreview ? 12000 : 45000)]));
      if (ctl.signal.aborted) return;
      if (response.provider!==provider || response.action!==action || response.model!==id ||
        (mustPreview ? !response.preview?.ticket :
          response.preview != null || typeof response.elapsedMs!=="number" || (isList && !Array.isArray(response.models?.ids)))) {
        throw new Error("invalid response");
      }
      if (isList && response.models) setCatalog(selection,response.models);
      setResult(response);
    } catch (e) {
      if (ctl.signal.aborted) return;
      const reason = e instanceof ApiError && e.code.startsWith("PLUS_") ? e.message :
        ko ? "서버 응답을 확인할 수 없습니다. 네트워크와 로그인 상태를 확인하세요." : "Check your network and session.";
      setError(reason);
    } finally {
      if (ticket) refreshProviders();
      if (current.current===ctl) { current.current = null; setBusy(undefined); }
    }
  }

  return <div className="space-y-2">
    <div className="flex flex-wrap items-center gap-2">
      {external && <button type="button" data-testid="plus-models" className={normal}
        disabled={!!busy || missing || exhausted} onClick={()=>void run("LIST")}>
        {ko ? "계정 모델 조회" : "List account models"}
      </button>}
      <button type="button" data-testid="plus-test" className={cn(button,"border-brand-200 bg-brand-50 text-brand-700 hover:bg-brand-100 dark:bg-white/5 dark:text-brand-300 dark:border-brand-700")}
        disabled={!!busy || !ready} onClick={()=>void run("ECHO")}>
        {external ? (ko ? "API 통신 테스트" : "Test API") : (ko ? "로컬 응답 테스트" : "Test local model")}
      </button>
      {!external && <span className="text-[11.5px] text-gray-500 dark:text-gray-400">{ko ? "외부 제공업체를 선택하면 API 키를 등록할 수 있습니다." : "Choose a cloud provider to add a key."}</span>}
    </div>
    {missing && <p>{ko ? "키를 등록한 뒤 연결을 확인하세요. 자동으로 전송하지 않습니다." : "Add a key first. No automatic requests."}</p>}
    {busy && <p role="status" className="text-brand-600 dark:text-brand-300">{ko ? "연결을 확인하고 있습니다…" : "Checking connection…"}</p>}
    {preview && <div data-testid="plus-check-preview" className="space-y-2 rounded-lg border border-warning-200 bg-warning-50 p-3 text-gray-800 dark:bg-warning-500/10 dark:text-gray-100">
      <p className="break-all font-semibold">{name}{!list && " · " + model}</p>
      <p className="break-keep">{list ? (ko ? "등록한 키로 모델 목록을 한 번 조회합니다. 업무 자료나 생성 요청은 보내지 않습니다." : "One authenticated model listing. No generation or work data.") :
        (ko ? "고정된 테스트 문구만 전송합니다. 실제 추론 요금이 발생할 수 있습니다." : "Only the fixed test prompt is sent. Inference may incur charges.")}</p>
      <pre className="whitespace-pre-wrap break-all rounded bg-white/80 p-2 text-[11px] dark:bg-white/10">{preview.payload}</pre>
      <p>{ko ? "세션의 외부 호출 1회 사용 · 120초 이내 확인" : "Uses one session request. Confirm within 120 seconds."}</p>
      <div className="flex flex-wrap gap-2">
        <button type="button" className={primary} data-testid="plus-check-confirm" onClick={()=>void run(result.action,preview.ticket)}>
          {list ? (ko ? "목록 조회 실행" : "Fetch models") : (ko ? "요금 확인 후 1회 전송" : "Accept cost and send once")}
        </button>
        <button type="button" className={normal} data-testid="plus-check-cancel" onClick={()=>setResult(undefined)}>{ko ? "취소" : "Cancel"}</button>
      </div>
    </div>}
    {error && <p role="alert" data-testid="plus-check-error" className="break-keep rounded-lg bg-error-50 p-2.5 text-error-700 dark:bg-error-500/10 dark:text-error-300">{ko ? "테스트 실패 · " : "Test failed · "}{error}</p>}
    {typeof result?.elapsedMs==="number" && <div role="status" data-testid="plus-check-result" className="break-words rounded-lg bg-success-50 px-3 py-2.5 text-success-800 dark:bg-success-500/10 dark:text-success-300">
      <p className="font-semibold">{list ? (ko ? "목록 조회 성공" : "Models retrieved") : (ko ? "모델 응답 확인 · OK" : "Model replied · OK")} · {result.elapsedMs} ms</p>
      <p className="break-all">{name}{list ? " · "+(catalog?.ids.length ?? 0)+(ko ? "개 후보" : " candidates") : " · "+result.model}</p>
      {list && <p>{ko ? "생성 권한과 응답 형식은 API 통신 테스트에서 확인하세요." : "Test API to verify generation access and output."}</p>}
    </div>}
  </div>;
}
