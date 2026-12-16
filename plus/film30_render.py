from film30_mix import *
from playwright.sync_api import sync_playwright
from concurrent.futures import ThreadPoolExecutor
from html import escape
from PIL import Image
scenes=[s.split('|') for s in config['scenes'] if s.strip()]
frames=Path('frames');frames.mkdir(exist_ok=True)
def crop(s,w=1630,h=625):
 name,box=s.split('@');x,y,sw,sh=map(int,box.split(','));k=min(w/sw,h/sh,3.25);q=Path('clips/'+name+'.png').resolve().as_uri()
 return f'<div class="shot" style="width:{sw*k}px;height:{sh*k}px;background:url({q}) {-x*k}px {-y*k}px / {1520*k}px {760*k}px no-repeat"></div>'
def table(h,rows,foot,mark=0):
 return f'<div class="card"><h1>{h}</h1><table>'+''.join(f'<tr class="{"high" if i==mark and i else ""}">'+''.join(f'<td>{txt}</td>' for txt in row.split('|'))+'</tr>' for i,row in enumerate(rows))+'</table><p>'+foot+'</p></div>'
def statement(label,big,line,desc=''):
 return f'<div class="card"><b>{label}</b><h2>{big}</h2><h3>{line}</h3><p>{desc}</p></div>'
def content(k,note):
 if k.startswith('!'):return '<div class="mov"></div>'
 if '@' in k:
  if k.startswith('board@14'):return '<div class="two">'+crop(k,600,702)+'<div><b>통합상황판</b><h3>업무통계로 처리량을 보고<br>지시사항과 근무자를 확인합니다.</h3></div></div>'
  return crop(k)+f'<div class="note">{note}</div>'
 if k=='cover':
  return '<div class="card"><b>개인 프로젝트 · OMNIS'+'</b><div class="brand">OMNIS</div><h3>공군 정보통신 체계정비 통합관리체계</h3><p>합성 데이터 시연 · AI 합성 내레이션</p></div>'
 if k=='mosaic':
  return '<div class="grid">'+''.join(crop(x,694,290) for x in ['calendar@281,108,1212,493','approval@280,104,1216,433','equipment@279,132,1219,508','docs@285,152,1212,499'])+'</div><div class="note">업무를 시작할 때마다 이 화면을 모두 열어야 할까요?</div>'
 if k=='sum':return statement('프린터 문서  /  3행','52건 + 32건 = <em>84건</em>','원문에 적힌 합계와 두 장소의 건수를 대조했습니다.','문서 작성 시점 기준 · 현재 주간 통계와 구분')
 if k=='pair':
  return '<div class="two"><div><b>기본 질의</b><h3>한 종류씩 다시 질문</h3>'+crop('baseline@978,235,527,269',735,355)+'</div><div><b>통합 분석</b><h3>업무, 결재, 일정 통합</h3>'+crop('brief@288,132,743,354',735,355)+'</div></div>'
 if k in ['compare','latency']:
  return table('통합 분석이 16개 문항에서 검사 기준을 충족했습니다' if k=='compare' else '응답 시간 중앙값은 6 ms에서 219.5 ms로 늘었습니다',['질의 경로|자동 검사 통과|왕복 시간 중앙값','기본 질의|7 / 16|6 ms','통합 분석|16 / 16|219.5 ms'],'2026. 12. 16.  ·  예열 후 동일한 합성 16문항을 두 경로에 교대로 입력',2 if k=='compare' else 1)
 if k=='limit':return statement('자동 검사의 범위','맞는 문구, <em>맞는 근거?</em>','기대 문구와 출처 경로 또는 자료 없음 처리를 검사했습니다.','사람이 평가한 의미 정확도와 처음 보는 질문에서의 성능은 별도로 확인해야 합니다.')
 if k in ['lines','lines2']:return table('직접 근거는 4행이었습니다' if k=='lines' else '추천보다 원문을 먼저 확인합니다',['문서 위치|프린터 이용 현황 원문에서 발췌','4행  ·  직접 근거|대기 시간은 기록하지 않아 이용자가 얼마나 기다렸는지는 알 수 없습니다.','5행  ·  모델 추천|회의 안건은 안내문 게시 위치와 다음 주 대기 시간 조사 방법입니다.'],'대기 시간은 미기록   /   답변 내용이 맞아도 근거 추천 순위는 틀릴 수 있습니다.',1)
 if k=='stopped':return statement('격리 시험  /  촬영 중 기록','OLLAMA   →   <em>LOCAL</em>','전용 모델 중지 후 서버만 응답했습니다.','모델 추천은 중단됐고, 문서 조회는 계속됐습니다.')
 if k=='fallback':return table('추천을 받지 못해도 확인할 수 있는 것',['구분|정상|모델 중지','문서에 적힌 합계|84건|84건','근거 원문|프린터 문서 3행|프린터 문서 3행','모델 추천|3행 우선 확인|제공하지 않음'],'담당자는 경고를 읽고 원문을 확인합니다. 등록과 결재는 직접 처리합니다.',3)
 if k=='recovery':return table('모델 재시작 후 첫 응답은 2,114 ms였습니다',['독립 시험|정상|중지|재시작 후 첫 질의','처리 경로|OLLAMA|LOCAL|OLLAMA','응답 시간|189 ms|34 ms|2,114 ms','합계 · 출처|84건 · 3행|84건 · 3행|84건 · 3행'],'서버 기록 elapsedMs  ·  촬영과 별도로 같은 질문을 실행한 측정값',2)
 if k=='retry':return statement('재시작 뒤 같은 질문으로 재확인','상태와 근거를 <em>함께 확인</em>','모델이 응답해도 합계와 출처가 다르면 추천을 보류합니다.','첫 응답 지연만 측정했습니다. 장애 발생부터 복구까지의 전체 시간은 측정하지 않았습니다.')
 if k=='plan':return table('폐쇄망에서는 어떤 모델을 쓸 수 있을까요?',['구분|구동 방식과 확인 범위','현재 시연|로컬 Ollama에서 qwen2.5:3b로 근거 추천','도입 구상|보안 검토를 거친 독자 파운데이션 모델을 내부망에서 구동','비교 체험|외부 API는 전송할 내용을 확인한 뒤 한 건씩 승인'],'실제 군망 적용과 독자 모델 구축은 향후 검토할 사항입니다.',2)
 if k=='scope':return statement('합성 시연에서 채택한 기능','근거 조회와 <em>초안 작성</em>','최종 판단과 발송은 담당자가 합니다.','근거 추천 오류가 남아 있어 자동 결정은 보류했습니다. 외부 API 호출은 0건입니다.')
 if k=='end':return statement('OMNIS   /   다음 시험','새 문의로 <em>다시 검증</em>','근거 추천 오류와 담당자의 확인 시간을 함께 측정합니다.','재현 안내  materials/final/README.md　 ·　 실험 기록  materials/final/evidence/')
 raise Exception(k)
css="""*{box-sizing:border-box}body{font-family:'Noto Sans KR','Malgun Gothic';margin:0;color:#10294a;background:#0a1d36;letter-spacing:-1.2px;-webkit-font-smoothing:antialiased}header{height:110px;padding:0 76px;display:flex;align-items:center;color:#f7fbff;gap:34px;font-size:35px;font-weight:660}header strong{color:#73ebce;font:800 32px Arial;letter-spacing:1.6px}header span{font-size:25px;letter-spacing:0;color:#b6ccdb;margin-left:auto;font-weight:460}main{height:840px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:37px;background:#edf2f8}main.dark{background:#102b4c;color:white}b{font-size:35px;color:#007568;letter-spacing:0}.dark b,em{color:#67ebce;font-style:normal}h1{font-size:57px;font-weight:750;line-height:1.27;margin:0 0 48px}h2{font-size:99px;letter-spacing:-4px;line-height:1.3;margin:37px 0 28px}h3{font-size:45px;margin:15px 0 40px;line-height:1.5;font-weight:650}p{font-size:32px;color:#405671;margin:39px 0 0;line-height:1.44;font-weight:500}.dark p{color:#c3d5e5}.brand{font:800 190px Arial;letter-spacing:-9px;margin:45px 0 0}.shot{box-shadow:0 8px 36px #12264a1a;outline:1px solid #cedaea}.note{font-size:37px;font-weight:640;text-align:center;max-width:1820px}.card{width:1610px}.two{display:flex;align-items:center;justify-content:space-between;gap:104px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:24px}.mov{width:1680px;height:840px}table{border-collapse:collapse;width:100%;font-size:34px;letter-spacing:-.9px;text-align:left;background:#fff;line-height:1.45}td{padding:24px 35px;border-bottom:2px solid #dae3ed}td:first-child{font-weight:700;white-space:nowrap}tr:first-child{background:#153557;color:#fff;font-size:30px;font-weight:600}tr.high{background:#d0f4ec;color:#005d54;font-weight:700}"""
def make():
 with sync_playwright() as pw:
  exe=next((Path(os.environ['LOCALAPPDATA'])/'ms-playwright').glob('chromium-*/chrome-win64/chrome.exe'))
  br=pw.chromium.launch(executable_path=str(exe),headless=True,args=['--disable-background-networking','--disable-gpu'])
  p=br.new_page(viewport=dict(width=1920,height=1080))
  for i,(a,h,n,k,*note) in enumerate(scenes):
   inner=content(k,note[0] if note else '')
   dark=k in ['cover','sum','limit','stopped','retry','scope','end']
   lab={'01':'시작한 이유','02':'요청과 접수','03':'AI 업무지원','04':'답변 검증','05':'실패와 복구','06':'적용과 판단'}[n]
   right='자동 조작 녹화  ·  대기 구간 편집' if k.startswith('!') else ('실제 화면  ·  합성 자료' if '@' in k or k in ['pair','mosaic'] else 'LLMOps   /   15주차')
   body=f'<!DOCTYPE html><meta charset=utf-8><style>{css}</style><header><strong>OMNIS　/　{n}</strong>{h}<span>{right}</span></header><main class="{"dark" if dark else ""}">{inner}</main>'
   Path('sample.html').write_text(body,encoding='utf8')
   p.goto(Path('sample.html').resolve().as_uri());p.evaluate("document.fonts.ready")
   check=p.evaluate('''()=>[...document.querySelectorAll('main *,header *')].filter(v=>{let a=v.getBoundingClientRect();return a.bottom>951||a.x<0||a.right>1920||a.y<0||v.scrollWidth>v.clientWidth+3&&v.clientWidth>0}).map(v=>v.tagName+v.innerText.slice(0,30))''')
   if check:print(i,k,check)
   p.screenshot(path=frames/f'{i:02}.png')
  br.close()
fps=24
cuts=Path('cuts');cuts.mkdir(exist_ok=True)
def encode(i):
 a,h,n,k,*_=scenes[i];a=float(a)
 length=(float(scenes[i+1][0]) if i+1<len(scenes) else 300)-a
 key=f'{i:02}'
 dest=cuts/(key+'.mp4')
 src=['-framerate',fps,'-i',frames/f'{i:02}.png']
 filt=f'[0:v]format=yuv420p,tpad=stop_mode=clone:stop_duration={length+1}[v];'
 tag='v'
 if k.startswith('!'):
  name,start,dur=k[1:].split(',');dur=min(float(dur),length)
  src+=['-ss',start,'-t',dur,'-i','clips/'+name+'.webm']
  filt+=f'[1:v]setpts=PTS-STARTPTS,fps={fps}:start_time=0,scale=1680:840:flags=lanczos,setsar=1,format=yuv420p[app];[v][app]overlay=120:110:eof_action=repeat[scene];'
  tag='scene'
 subs='public/subs.ass'
 filt+=f'[{tag}]setpts=PTS+{a}/TB,ass=final/{subs},setpts=PTS-STARTPTS[vid]'
 cmd=src+['-filter_complex_threads',2,'-filter_complex',filt,'-map','[vid]','-an','-frames:v',round(length*fps),'-threads',4,'-c:v','libx264','-preset','veryfast','-crf',23,'-pix_fmt','yuv420p','-g',144,'-video_track_timescale',24000,dest]
 try:log=call(cmd)
 except sp.CalledProcessError as err:print(err.stderr[-750:]);raise
 if 'failed' in log.lower():print('warning',key,[ln for ln in log.splitlines() if 'failed' in ln.lower()][:1])
 print(key,dest.stat().st_size,flush=True)
def merge():
 loc=Path('final')/'public'
 txt=loc/'concat.txt'
 txt.write_text(''.join("file '../../cuts/"+f'{i:02}'+".mp4'\n" for i in range(len(scenes))),encoding='ascii')
 movie=loc/'submit'/(title+'.mp4')
 log=call(['-f','concat','-safe',0,'-i',txt,'-i',loc/'master.wav','-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-af','volume=-0.18dB','-b:a','96k','-ar',48000,'-movflags','+faststart','-metadata','title=OMNIS',movie])
 print(movie,movie.stat().st_size,log[-340:])
def allcuts(ids):
 with ThreadPoolExecutor(3) as ex:list(ex.map(encode,ids))
if __name__=='__main__':
 if 'mix' in sys.argv:track()
 if 'make' in sys.argv:make()
 if 'encode' in sys.argv:allcuts(range(len(scenes)))
 if 'merge' in sys.argv:
  merge()
