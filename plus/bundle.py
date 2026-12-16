"""Export a redacted, self-checking evidence archive. No local service state."""
from harness import *
import shutil,hashlib,zipfile,xml.etree.ElementTree as ET,re
dest=R.parent/'dist'
out=D/'audit';out.mkdir(exist_ok=True)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(name,data): (out/name).write_text(json.dumps(data,ensure_ascii=False,indent=1),encoding='utf8')
def read(name):return json.loads((E/name).read_text(encoding='utf8'))
for name in ['summary','repeat','package','video-check','deck-pages','OMNIS_발표대본-pages','OMNIS_검증보고서-pages','recovery','installed-accept','installed-preview','installed-ai','lab-ai','qa1','qa2','held','confirm','confirm-extra','no-inference','hybrid-work','fallback-work','before-fix-hybrid-work','before-fix-fallback-work','ask-run1','ask-run2','ask-run3']:
    shutil.copyfile(E/(name+'.json'),out/(name+'.json'))
shutil.copyfile(E/'qa-comparison.csv',out/'qa-comparison.csv')
for file in ['questions.json','extra.json','recalculate.py']:shutil.copyfile(P/'plus'/file,out/file)
for key in ('legacy2','legacy-extra','legacy-run1','legacy-run2','legacy-run3'):
    rows=read(key+'.json')
    for r in rows:
        ans=r.pop('answer')
        r['answerSHA256']=hashlib.sha256(ans.encode()).hexdigest()
        if r['passCheck']:
            r['matchedLines']=[x for x in ans.splitlines() if x.startswith(('개수:','- 단위:')) or '30분' in x or '겹치면 기존' in x][:4]
    save(key+'.json',rows)
junit=out/'junit';junit.mkdir(exist_ok=True)
for f in (B/'build/test-results/test').glob('TEST-*.xml'):
    tree=ET.parse(f)
    suite=tree.getroot()
    suite.attrib.pop('hostname',None)
    for node in list(suite):
        if node.tag!='testcase':suite.remove(node)
    tree.write(junit/f.name,encoding='utf-8',xml_declaration=True)
pics=out/'screens';pics.mkdir(exist_ok=True)
for shot in ['home','answer','feedback','filled','phone','picker-OPENAI','picker-ANTHROPIC','picker-GEMINI','preview-OPENAI','preview-ANTHROPIC','preview-GEMINI']:
    shutil.copyfile(E/'app'/(shot+'.png'),pics/(shot+'.png'))
for name in ['deck','video','OMNIS_발표대본','OMNIS_검증보고서']:
    shutil.copyfile(R.parent/(name+'-review.png'),pics/(name+'-review.png'))
meta=read('package.json')
pkg=dest/'OMNIS-AI-Plus-Studio-Setup.exe'
assert sha(pkg)==meta['sha256'] and sha(dest/'OMNIS_시연_5분.mp4')==read('video-check.json')['sha256']
for name,file in [('deck','OMNIS_발표자료'),('OMNIS_검증보고서','OMNIS_검증보고서'),('OMNIS_발표대본','OMNIS_발표대본')]:
    assert sha(dest/(file+'.pdf'))==read(name+'-pages.json')['sha256']
def hashes(folder):return ''.join(sha(p)+'  '+p.relative_to(folder).as_posix()+'\n' for p in sorted(folder.rglob('*')) if p.is_file() and p.name!='SHA256SUMS')
(out/'README.md').write_text("""# OMNIS AI+ Studio 검증 자료
2026-12-15  |  Windows PC 1대  |  합성 사무 자료  |  Qwen2.5 3B

압축을 풀고 Python 3.11 이상에서 python recalculate.py를 실행하면 파일 해시, 질문 수치와 보류, 작성 조건, 집계와 복구 기록을 다시 검사한다. 표준 라이브러리만 사용하며 모델이나 계정 연결은 필요 없다. 새로운 추론은 하지 않는다.

## 실험 순서
1. questions.json에 개발 16건, 표현 변형 8건, 보류 4건을 기록했다. qa1은 표현 수정 전 결과다. 17, 21, 22, 23번을 수정하여 qa2에서 다시 확인했다. legacy2는 전체 답변을 살핀 기존 로컬 채팅 비교다. 기존 6번은 다른 문서에 있는 30분 때문에 자동 일치했으나 맥락이 맞지 않아 제외했다. 기존의 긴급 2건은 신청 기간과 상태 조건이 정확히 같지 않아도 인정했다.
2. extra.json의 추가 표현 8건과 보류 2건은 legacy-extra와 held에서 비교했다. qa-comparison.csv에는 평가 기준과 실행 ID를 담았다. 추가 질문도 같은 개발자가 만든 합성 자료다. confirm과 confirm-extra는 회의록 보완 후 최종 빌드 재검사다.
3. 각 run1~3은 추가 질문 10개를 순서대로 반복한 측정이다. 기존 채팅과 ASK의 순서를 번갈아 바꿨다. repeat.json의 stable은 같은 질문에서 세 번 받은 본문 전체가 일치한 문항 수다. 기존 경로의 시간은 대화 생성부터 스트림 완료까지이며 결과 재조회는 제외한다. no-inference는 실험용 추론 프로세스를 끈 상태의 동일 질문이다.
4. hybrid-work는 모델과 규칙 조합, fallback-work는 모델 장애 시 원문 유지 초안이다. before-fix는 결정 문구 보완 전이다. 제목과 원문 보존, 회신 문구, 회의록 문장별 분류 검사는 사용자 만족도나 업무 해결률을 뜻하지 않는다.
5. recovery는 초기 장애와 재시작 시험이다. installed-ai와 installed-accept는 최종 설치본의 12가지 결과와 UI 및 API 점검을 담았다. installed-preview에는 외부 API를 호출하지 않은 미리보기 내용만 들어 있다. junit에는 실제 Gradle XML의 테스트별 기록을 넣고 호스트명과 표준 출력을 제외했다.
6. package.json에는 최종 설치 파일과 WAR의 SHA-256, 설치본과 대조한 항목 수를 기록했다. 초판 설치 후 Studio의 백엔드만 새 빌드로 갱신하고 다시 묶은 설치 파일과 전체 해시를 대조했다. 수정한 설치 파일을 다른 컴퓨터에서 실행하는 시험은 하지 않았다. 영상은 같은 합성 환경에서 촬영한 UI를 편집했다. 일부 장면은 회의록 분류 보완 이전이다.

기존 채팅 응답 원문은 질문과 무관한 검색 자료를 포함해 본문 해시와 판정에 필요한 일부 구절만 담았다. 기존 응답의 맥락 판정은 CSV 기록을 사용한다. 자동 재검산으로 의미 적합성이나 운영 신뢰성을 입증할 수 없다. 실사용 키, 쿠키, 세션 토큰, 데이터베이스, 서비스 로그는 포함하지 않는다.
""",encoding='utf8')
for p in out.rglob('*'):
    if p.suffix in ('.json','.csv','.xml','.md','.py'):
        s=p.read_text(encoding='utf8')
        assert not re.search(r'(?i)Bearer\s+[a-z\d_.-]{10,}|sk-[a-z0-9_-]{16,}|AIza[a-zA-Z0-9_-]{20,}|JSESSIONID=|XSRF-TOKEN=|[A-Z]:\\Users\\|no-live-key-test-only|fixture-no-secret|DO_NOT_INCLUDE|Local-Demo-Init|010-1234-1234|"(?:ticket|apiKey|password)"\s*:',s),p.name
(out/'SHA256SUMS').write_text(hashes(out),encoding='utf8')
sp.run([sys.executable,str(out/'recalculate.py')],check=True)
def archive(file,folder,items):
    with zipfile.ZipFile(file,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for path in sorted(items):
            if path.is_file():z.write(path,path.relative_to(folder).as_posix())
    with zipfile.ZipFile(file) as z:
        assert z.testzip() is None
        print(file.name,len(z.namelist()),file.stat().st_size)
archive(dest/'OMNIS_실행증거.zip',out,out.rglob('*'))
items=[p for p in dest.glob('OMNIS_*') if p.suffix in ('.docx','.pptx','.pdf','.mp4','.srt') or p.name=='OMNIS_실행증거.zip']
assert len(items)==9
archive(dest/'OMNIS_제출자료.zip',dest,items)
(dest/'SHA256SUMS').write_text(hashes(dest),encoding='utf8')
