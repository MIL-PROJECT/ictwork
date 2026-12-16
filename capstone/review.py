"""Visible text-only review of the de-identified draft, from an empty workspace."""
import os,sys,subprocess as sp,shutil,pathlib,datetime,json,hashlib
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
root=pathlib.Path(os.environ.get('W15_ROOT',r'C:\Users\admin\alex\alex_study\llmops\output\omnis-capstone\W15-1215-01'))
out=root/'work/review'; name=sys.argv[1]; empty=root/'runtime'/('review-'+name)
empty.mkdir(exist_ok=True)
brief=(out/'brief.txt').read_text(encoding='utf8')
assert all(k not in brief for k in ('김경은','202524201','C:\\','@','password','token='))
intro="""한국어로 독립 검수. 첨부 문장은 기말 PDF를 익명화한 추출문이라 공백이 사라졌고 스크린샷은 빠졌다. 그래서 이미지 품질은 평가 제외. 파일이나 도구, 인터넷, 터미널을 일절 사용하지 말고 아래 글만 읽어라. 수업 배점 문제와 사용자 가치 15, 핵심기능과 재현 25, 검증과 결과해석 25, 운영위험과 실패대응 20, 결론과 전달 15. 각 항목별 증거와 만점을 장담하기 어려운 감점위험을 명시하고 우선순위 수정 3개를 쪽번호와 함께 1200자 이내로 제시해줘. 점수 추정 금지. 실제 사용자가 아닌 가상 사무실 과업이다. """
cmd=([shutil.which('agy.exe'),'--model','gemini-4-neon-high','--mode','plan','--sandbox','--disable-slash-commands','--print-timeout','180s','--print'] if name=='gemini' else [root/'runtime/cli/dist-package/node.exe',root/'runtime/cli/dist-package/index.js','--mode','ask','-p','--output-format','text'])
print('OMNIS  /  '+name+'  /  PDF 11쪽 텍스트 독립 검수 진행',flush=True)
try:
    res=sp.run([*cmd,intro+brief],cwd=empty,capture_output=True,timeout=220)
    text=res.stdout.decode('utf-8','replace').strip()
    err=res.stderr.decode('utf-8','replace')
    (empty/'stderr.log').write_text(err,encoding='utf8')
    if res.returncode==0 and text:
        (out/(name+'.md')).write_text(text,encoding='utf8');print(text)
    else:print('exit',res.returncode,err[:180],text[:180])
    (out/(name+'.json')).write_text(json.dumps(dict(time=datetime.datetime.now().astimezone().isoformat(),provider=name,returncode=res.returncode,input_sha=hashlib.sha256(brief.encode()).hexdigest(),output_length=len(text))),encoding='utf8')
except Exception as e: print(type(e).__name__)
