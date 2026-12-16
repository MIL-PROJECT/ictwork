from film30_sound import *
import os
config=json.loads(Path(__file__).with_name('film30.json').read_bytes())
os.chdir(os.environ['OMNIS_FILM_DIR'])
title='OMNIS_기말프로젝트_발표영상_5분'
narr=config["spoken"]
# Offsets refer to source speech before shortening pauses.
words="""
군에서 인공지능이 어디에 가장 유용할까 고민하다,|3.15 이 확인 업무에 주목했습니다.|5.58 그래서 만든 OMNIS는|7.1 공군 정보통신 체계정비 통합관리체계입니다.
먼저, 요청한 사람이 직접 진행 상황을 확인해 볼게요.|5.0 통합상황판에서 밀린 업무를 보고,|7.85 운영 현황을 열어 보니|9.38 공유 프린터에 장애가 표시돼 있습니다.
요청자는 처리할 부서를 고르고,|2.1 장소와 불편한 점을 적어 보냅니다.|5.35 요청 현황을 열면 방금 보낸 건이|8.0 어느 단계인지 알 수 있죠.
이제 담당자 화면입니다.|2.0 접수 대기 목록에서 같은 요청을 찾아 접수합니다.|6.46 업무등록대장에서 담당과 진행 상황을 확인하고,|10.37 결재가 필요한 건은 결재함에서 따로 검토합니다.
일정과 담당자, 관련 장비와 안내문도 찾을 수 있습니다.|5.85 그런데 매일 아침 이 화면을 다 열어 봐야 할까요?
여기서 AI에게 물어봤습니다.|3.14 오늘 긴급 업무와 결재 대기,|5.86 회의가 겹치는 시간을 정리해 줘.|9.0 긴급 업무 2건, 제 차례인 결재 2건,|13.55 회의는 30분이 겹칩니다.|17 번호를 누르면 근거도 보이죠.
그중 결재만 다시 볼 수도 있습니다.|4.32 요청서를 쓸 때는 상황만 알려 주면|8.64 초안을 잡아 줍니다.|12.17 기한을 고치고 실제로 보내는 건 담당자의 몫입니다.
프린터 문의로 돌아가 볼까요?|3.03 지난주 출력 작업이 몇 건인지 물어봤습니다.|7.52 문서의 세 번째 줄을 보면|9.53 공용 사무실 52건, 자료실 32건입니다.|14.97 모두 84건이 맞네요.
기본 질의에서는 업무와 결재를 따로 물어봐야 했죠.|5.22 같은 질문 16개로 비교했더니,|8.47 기본 질의는 7개,|11 통합 분석은 16개가 검사 기준을 충족했습니다.
대신 응답은 더 느려졌습니다.|4.4 이 검사는 필요한 문구와 출처를 대조합니다.|9.19 뜻까지 맞았을까요?
프린터 대기 시간을 물어보면,|2.61 기록이 없다고 제대로 답합니다.|5.7 그런데 먼저 보라고 한 건 다음 조사 계획이었죠.|11.1 직접 근거는 바로 윗줄입니다.|14.65 그래서 추천은 사람이 확인합니다.
다음 주 업무량은 어떨까요?|2.4 최근에 들어온 8건과 접수한 2건은 구분해 보여 줍니다.|7.84 비교할 기간의 기록이 부족해서 전망은 보류했습니다.
자료는 있는데 모델이 멈추면 어떻게 될까요?|4.83 시험용 모델을 끄고,|6.75 아까와 똑같이 출력 건수를 물어봤습니다.

모델을 다시 켜고 같은 질문을 보냈습니다.|4.56 추천이 돌아왔고 합계와 출처도 다시 확인했습니다.|10.81 첫 응답은 약 2초가 걸렸습니다.
이건 재시작 뒤 첫 질문에 걸린 시간입니다.|3.9 장애가 난 전체 시간은 별도로 봐야 합니다.
군의 폐쇄망 환경을 고려해서,|3.08 실제 적용 단계에는 보안 검토를 거친|6.46 독자 파운데이션 모델을 내부망에서|9.48 구동하는 방안을 생각하고 있습니다.
이번 시연은 로컬 모델로 진행했습니다.|4.15 외부 API도 선택할 수 있고,|7.23 보내기 전에 내용을 확인합니다.
처음 요청한 사람은 진행 상황을 직접 확인하고,|3.9 담당자는 근거를 보며 판단합니다.|7.19 다음엔 새로운 문의로,|9.3 추천 오류와 확인에 걸리는 시간을 함께 측정하겠습니다.
필요한 기록을 찾아주는 AI 업무지원도 더했습니다.
지시사항과 근무자도 여기서 확인하죠.
지금은 접수를 기다리고 있네요.
자동 결정은 보류했습니다.
정비를 요청하고 나면, 가장 먼저 궁금한 게 있죠.|5.21 누가 맡았는지, 또 어디까지 진행됐는지,|10.35 바로 확인할 수 있을까요?
이번엔 모델 추천 없이, 서버만 응답합니다.
근거가 모일 때까지 기다리는 거죠.

그럼 추천도 다시 받을 수 있을까요?
화면에 모델 추천을 받지 못했다는 안내가 뜹니다.|4.56 그래도 문서에 적힌 84건과 출처는 그대로 남아 있죠.|10.65 담당자는 원문을 보며 일을 이어 갈 수 있습니다.
문서에 적힌 합계와 일치합니다.""".splitlines()
def stamp(s,ass=False):
 n=round(s*100);m,x=divmod(n,6000);ss,cs=divmod(x,100)
 return f'0:{m:02}:{ss:02}.{cs:02}' if ass else f'00:{m:02}:{ss:02},{cs:02}0'
start=[.48,14.12,30.15,47.38,62.88,78.15,90.38,109.58,125.68,144.08,159.72,171.15,190.15,205.12,218.42,237.42,251.16,260.06,273.03,285.81,25.19,42.95,58.52,283.21,1.92,214.62,202.06,141,233.92,219.02,141.06]
cuts={0:[(1.1,.34),(4.82,.36)],1:[(5.13,.29)],3:[],4:[],5:[],6:[(8.36,.25),(12.97,.25),(15.94,.75)],7:[(3.21,1.08),(6.65,.32),(10.96,1.14),(13.96,.25)],8:[(2.35,.47),(6.39,.97),(14.43,.34)],9:[(4.43,.58),(10.48,.35)],10:[(3.81,.32),(8.36,.64)],11:[(5.2,.31),(10.49,.48),(14.04,.42)],12:[(7.1,.56)],13:[(4.32,.45)],14:[(4.14,.85),(11.13,1.04)],15:[(3.63,.65),(9.61,.96)],16:[(3.07,.57)],19:[(6.49,.45)],24:[(4.1,.61),(9.2,.79)],29:[(9.25,.79)]}
def track():
 work=Path('final')/'public/work';work.mkdir(exist_ok=True,parents=True)
 loc=work.parent; (loc/'submit').mkdir(exist_ok=True)
 total=np.zeros(24000*300);cues=[];raw=[];lastend=0
 order=[24,1,20,2,21,3,22,4,5,6,7,8,30,9,10,11,12,26,13,25,29,28,15,16,17,18,23,19]
 for i in order:
  f=Path(f'take/{i:02}.wav')
  with wave.open(str(f)) as w:
   x=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float)
   sr=w.getframerate();assert sr==24000
  t=start[i]
  for a,l in sorted(cuts.get(i,[]),reverse=True):
   n=int(sr*a);m=n+int(l*sr);fade=np.linspace(1,0,240);x[n-240:n]*=fade;x[m:m+240]*=fade[::-1];x=np.r_[x[:n],x[m:]]
  x[:180]*=np.linspace(0,1,180);x[-200:]*=np.linspace(1,0,200)
  x*=10**((-16-float(measure(f)['input_i']))/20)
  t0=round(t*sr)
  if t-lastend<.16:print('gap',i,round(t-lastend,2))
  assert t>lastend,(t,i,lastend)
  total[t0:t0+len(x)]=x
  end=t+len(x)/sr;lastend=end
  raw.append([round(t,2),round(end,2),i,narr[i]])
  a=[]
  for row in ('0 '+words[i]).split('|'):
   u,txt=row.split(' ',1);u=float(u)
   u-=sum(min(max(u-b,0),l) for b,l in cuts.get(i,[]))
   a.append((t+u,txt))
  for j,(m,txt) in enumerate(a):
   h=a[j+1][0] if j<len(a)-1 else min(299.95,end+.13)
   cues.append((round(m,2),round(h,2),txt))
 assert lastend<=300
 (loc/'words.json').write_text(json.dumps([raw,cues],ensure_ascii=False),encoding='utf8')
 (work/(title+'.srt')).write_text('\n\n'.join(f'{idx+1}\n{stamp(m)} --> {stamp(n)}\n{txt}' for idx,(m,n,txt) in enumerate(cues))+'\n',encoding='utf8')
 hdr="""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Text,Malgun Gothic,48,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,5,20,20,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
 (loc/'subs.ass').write_text(hdr+''.join('Dialogue: 0,'+stamp(a,True)+','+stamp(b,True)+',Text,,0,0,0,,{\\pos(960,1016)}'+txt+'\n' for a,b,txt in cues),encoding='utf8')
 gain=max(np.max(np.abs(total))/31000,1)
 with wave.open(str(loc/'track.wav'),'wb') as w:w.setparams((1,2,sr,0,'NONE',''));w.writeframes((total/gain).astype(np.int16).tobytes())
 ad=-16-float(measure(loc/'track.wav')['input_i'])
 call(['-i',loc/'track.wav','-af',f'aresample=48000,volume={ad}dB,alimiter=limit=0.81:level=false:latency=true','-ar',48000,loc/'master.wav'])
 print(loc,len(cues),measure(loc/'master.wav'))
if __name__=='__main__':
 track()
