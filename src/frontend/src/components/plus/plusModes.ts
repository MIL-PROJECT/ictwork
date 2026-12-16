import type { PlusMode } from "./plusApi";

// 모드별 이름·용도·예시 입력, 화면별 추천 모드. 로케일 파일은 이 작업 범위 밖이라 ko/en 문구를 여기 둔다

export type Lang = "ko" | "en";
export const plusLang = (language: string | undefined): Lang => (language?.startsWith("en") ? "en" : "ko");

export const ASK_EXAMPLES = {
  ko: ["오늘 긴급 업무가 몇 건인가요?", "오늘 회의 시간은 얼마나 겹치나요?", "구성도는 몇 개인가요?"],
  en: ["How many urgent tasks are there today?", "How much do today's meetings overlap?", "How many diagrams are there?"],
};

interface ModeCopy { name: string; purpose: string; example: string; placeholder: string }

export const MODE_COPY: Record<Lang, Record<PlusMode, ModeCopy>> = {
  ko: {
    ASK: { name: "근거 질의응답", purpose: "조회 권한이 있는 업무·일정·사무 자료에서 답과 근거를 찾습니다.", example: ASK_EXAMPLES.ko[0], placeholder: "업무·일정·사무 자료에 관한 질문을 입력하세요 (필수)" },
    TODAY: { name: "오늘의 업무 브리핑", purpose: "내 처리 건, 기한, 결재 대기를 한 번에 정리합니다.", example: "긴급", placeholder: "관심 있는 업무나 검색어 (비워 두면 전체)" },
    APPROVAL: { name: "결재 검토 체크리스트", purpose: "결재 문서를 열기 전에 확인할 항목을 뽑습니다.", example: "회의실", placeholder: "결재 문서 제목이나 검색어 (선택)" },
    SCHEDULE: { name: "일정 충돌·준비", purpose: "겹치는 일정과 준비할 일을 찾습니다.", example: "회의", placeholder: "일정 이름이나 기간 (선택)" },
    PEOPLE: { name: "조직·인력 찾기", purpose: "담당 부서와 연락할 사람을 찾습니다.", example: "문서", placeholder: "업무 분야나 부서 (선택)" },
    ASSET: { name: "사무 IT 자산 현황", purpose: "PC·프린터 등 사무 자산의 상태와 점검 대상을 봅니다.", example: "노트북", placeholder: "자산 종류나 위치 (선택)" },
    DOCS: { name: "문서 찾기·정리", purpose: "관련 지침과 문서를 찾아 요점을 정리합니다.", example: "교육", placeholder: "문서 주제나 제목 (선택)" },
    OPS: { name: "사무 서비스 현황", purpose: "사무 서비스별 상태와 가동률을 정리합니다.", example: "회의실", placeholder: "서비스 이름 (선택)" },
    DIAGRAM: { name: "구성도 목록 요약", purpose: "사무 구성도의 이름, 버전, 최근 수정 정보를 정리합니다.", example: "사무", placeholder: "구성도 이름 (선택)" },
    WRITE: { name: "업무 요청 초안", purpose: "상황 설명을 업무 요청서 초안으로 바꿉니다.", example: "3층 회의실 프로젝터가 켜지지 않습니다. 금요일 오전 보고 전까지 교체나 수리가 필요합니다.", placeholder: "요청할 상황을 적어 주세요 (필수)" },
    MINUTES: { name: "회의록 → 할 일", purpose: "회의록에서 할 일, 담당, 기한을 뽑습니다.", example: "주간 회의 메모: 백업 점검 결과 공유, 프린터 교체 예산 확인 필요, 다음 회의 전까지 계정 정리 목록 작성.", placeholder: "회의록이나 메모를 붙여 넣으세요 (필수)" },
    REPLY: { name: "민원·요청 회신", purpose: "받은 문의에 보낼 회신 초안을 씁니다.", example: "지난주 신청한 프린터 토너 교체가 언제 처리되는지 궁금합니다.", placeholder: "받은 문의 원문을 붙여 넣으세요 (필수)" },
  },
  en: {
    ASK: { name: "Grounded Q&A", purpose: "Find answers and supporting records in the work, calendar and office data you can access.", example: ASK_EXAMPLES.en[0], placeholder: "Ask about work, calendars or office records (required)" },
    TODAY: { name: "Today's briefing", purpose: "Summarizes your work items, due dates and pending approvals.", example: "deadline", placeholder: "Topic or keyword (leave empty for everything)" },
    APPROVAL: { name: "Approval checklist", purpose: "Lists what to check before you open an approval.", example: "purchase", placeholder: "Approval title or keyword (optional)" },
    SCHEDULE: { name: "Schedule conflicts", purpose: "Finds overlapping events and what to prepare.", example: "meeting", placeholder: "Event name or period (optional)" },
    PEOPLE: { name: "Find people", purpose: "Finds the team and person to contact.", example: "network", placeholder: "Work area or team (optional)" },
    ASSET: { name: "Office IT assets", purpose: "Shows the status of PCs, printers and other office assets.", example: "laptop", placeholder: "Asset type or location (optional)" },
    DOCS: { name: "Find documents", purpose: "Finds related guides and documents and sums them up.", example: "security", placeholder: "Document topic or title (optional)" },
    OPS: { name: "Office services", purpose: "Sums up the status and uptime of each office service.", example: "meeting room", placeholder: "Service name (optional)" },
    DIAGRAM: { name: "Diagram list", purpose: "Lists office diagrams with name, version and last change.", example: "office", placeholder: "Diagram name (optional)" },
    WRITE: { name: "Request draft", purpose: "Turns a description into a work request draft.", example: "The projector in the 3rd floor meeting room won't turn on. It needs repair before Friday morning's briefing.", placeholder: "Describe the situation (required)" },
    MINUTES: { name: "Minutes to tasks", purpose: "Pulls tasks, owners and due dates out of meeting notes.", example: "Weekly notes: share backup check results, confirm printer budget, list accounts to clean up before next meeting.", placeholder: "Paste meeting notes (required)" },
    REPLY: { name: "Reply to a request", purpose: "Drafts a reply to an inquiry you received.", example: "When will the toner replacement I requested last week be done?", placeholder: "Paste the inquiry (required)" },
  },
};

export const UI_COPY = {
  ko: {
    open: "AI 업무지원", openLabel: "AI 업무지원 열기", title: "AI 업무지원", close: "닫기",
    expand: "넓게 보기", collapse: "옆 패널로", lookup: "찾아보기", compose: "글 쓰기",
    lookupHint: "검색어는 비워 둬도 됩니다", composeHint: "원문을 넣어야 실행됩니다",
    writeAsk: "질문·글쓰기", writeAskHint: "질문이나 원문을 입력하세요", needQuestion: "질문을 입력해 주세요.",
    answer: "답변 (편집 가능)", preview: "전송 내용 확인", previewing: "전송할 내용을 준비하는 중",
    cloudCancel: "응답 대기를 중단했습니다. 이미 전송된 요청은 비용이 발생할 수 있습니다.",
    legacy: "기존 질의응답", help: "모델 선택은 AI 업무지원에만 적용됩니다. 외부 모델은 전송 내용을 확인하고 동의한 뒤에만 호출합니다. 예시 자료만 사용하세요.",
    recommended: "이 화면 추천", useExample: "예시 넣기", searchExample: "예시로 검색", run: "실행", rerun: "다시 실행", retry: "다시 시도", cancel: "취소",
    running: "근거를 모으고 초안을 쓰는 중", cancelled: "실행을 취소했습니다.", needText: "원문을 입력해야 이 모드를 실행할 수 있습니다.",
    tooLong: "2,000자까지 입력할 수 있습니다.", focus: (id: number) => `처리 건 #${id}만 브리핑`, focusOff: "전체 보기",
    facts: "확인된 사실", sources: "근거 원문", actions: "추천 다음 행동", draft: "생성 초안 (편집 가능)",
    copy: "복사", copied: "복사했습니다", copyFail: "복사하지 못했습니다. 초안을 직접 선택해 복사하세요.",
    insert: "요청 폼에 넣기", empty: "모드를 고르고 실행하면 근거와 초안이 여기 나옵니다.",
    notAvailable: "이 서버에는 AI 기능이 없습니다.", errorDefault: "AI 실행에 실패했습니다. 잠시 후 다시 시도하세요.",
    localDraft: "로컬 모델에 연결하지 못해 규칙 기반 초안을 만들었습니다.", draftNote: "초안은 참고용입니다. 승인·등록·변경은 직접 하세요.",
    guideTitle: "AI 업무지원 모드", guideLead: "헤더의 AI 업무지원 버튼으로 어느 화면에서든 엽니다. 지금 화면에 맞는 모드를 먼저 추천합니다.",
    seconds: (s: number) => `${s}초`,
    homeTab: "AI 업무지원", homeTitle: "AI 업무지원", homeLead: "내 권한 안의 자료를 바탕으로 답변과 초안을 만듭니다.",
    start: "시작", openPanel: "AI 업무지원 열기",
  },
  en: {
    open: "AI support", openLabel: "Open AI work assistant", title: "AI work assistant", close: "Close",
    expand: "Expand", collapse: "Side panel", lookup: "Look up", compose: "Write",
    lookupHint: "Keyword is optional", composeHint: "Needs your text",
    writeAsk: "Ask & write", writeAskHint: "Enter a question or text", needQuestion: "Enter your question.",
    answer: "Answer (editable)", preview: "Review before sending", previewing: "Preparing your preview",
    cloudCancel: "Stopped waiting for a response. Requests already sent may still incur charges.",
    legacy: "Original Q&A", help: "The model selection applies only to AI. External requests require a preview and your consent. Use sample data only.",
    recommended: "Suggested here", useExample: "Use example", searchExample: "Search example", run: "Run", rerun: "Run again", retry: "Try again", cancel: "Cancel",
    running: "Collecting sources and drafting", cancelled: "Run cancelled.", needText: "Enter text to run this mode.",
    tooLong: "Up to 2,000 characters.", focus: (id: number) => `Brief item #${id} only`, focusOff: "Show all",
    facts: "Facts", sources: "Sources", actions: "Suggested next steps", draft: "Draft (editable)",
    copy: "Copy", copied: "Copied", copyFail: "Couldn't copy. Select the draft and copy it yourself.",
    insert: "Insert into request form", empty: "Pick a mode and run it. Sources and a draft appear here.",
    notAvailable: "AI is not available on this server.", errorDefault: "AI failed. Try again in a moment.",
    localDraft: "The local model was unavailable, so this is a rule-based draft.", draftNote: "Drafts are for reference. Approve, register or change things yourself.",
    guideTitle: "AI work modes", guideLead: "Open AI from the header on any screen. It suggests the mode that fits the current screen.",
    seconds: (s: number) => `${s}s`,
    homeTab: "AI support", homeTitle: "AI work assistant", homeLead: "Answers and drafts based on records you can access.",
    start: "Start", openPanel: "Open AI",
  },
} as const;
export type PlusUiCopy = (typeof UI_COPY)[Lang];

/** 지금 화면에 맞는 기본 모드. 처리 건 상세(/work/items/:id)는 TODAY + 그 건 id */
export function recommendMode(pathname: string): { mode: PlusMode; focusId: number | null } {
  const item = /^\/work\/items\/(\d+)/.exec(pathname);
  if (item) return { mode: "TODAY", focusId: Number(item[1]) };
  const rules: [RegExp, PlusMode][] = [
    [/^\/(approvals\/(request|new)|work\/requests\/\d+\/edit)/, "WRITE"],
    [/^\/(approvals\/receipts|work\/requests)/, "REPLY"],
    [/^\/approvals/, "APPROVAL"],
    [/^\/(calendar|duty)/, "SCHEDULE"],
    [/^\/(department\/(org-chart|people)|admin\/(personnel|organization))/, "PEOPLE"],
    [/^\/(department|admin)\/equipment/, "ASSET"],
    [/^\/operations/, "OPS"],
    [/^\/department\/diagrams/, "DIAGRAM"],
    [/^\/(department\/(docs|services)|directives)/, "DOCS"],
  ];
  for (const [re, mode] of rules) if (re.test(pathname)) return { mode, focusId: null };
  return { mode: "TODAY", focusId: null };
}
