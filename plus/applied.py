"""Synthetic writing tasks. Scores are rule checks, not opinions of staff."""
from probe import *
cases=[
('WRITE','공용 프린터 사용 안내문을 목요일까지 공유해 주세요.','프린터','목요일까지'),
('WRITE','회의실 예약표를 내일 오전까지 보내 주세요.','예약','내일 오전까지'),
('WRITE','교육 자료 3부를 월요일 회의 전에 준비해 주세요.','교육','3부'),
('WRITE','금요일까지 노트북 대여 신청서를 정리해 주세요.','노트북','금요일까지'),
('REPLY','회의록을 올려 달라는 문의를 받았습니다. 업로드 일정은 미정입니다.','회의록','확정 후'),
('REPLY','노트북을 대여할 수 있는지 물었습니다. 대여 가능 여부는 확인 중입니다.','노트북','확인'),
('REPLY','교육 일정이 언제인지 문의했습니다. 날짜는 아직 정하지 않았습니다.','교육','확정 후'),
('REPLY','인쇄실 예약 시간을 변경할 수 있는지 문의했습니다.','예약','확인'),
('MINUTES','민지는 금요일까지 안내문을 작성합니다. 장소는 미정입니다.','□ 할 일','확인 필요'),
('MINUTES','온라인 회의로 결정했습니다. 지훈은 목요일까지 자료를 공유합니다.','결정','□ 할 일'),
('MINUTES','교육 시간은 논의 중입니다. 은지는 내일 일정을 공지합니다.','확인 필요','□ 할 일'),
('MINUTES','지원 인원은 확정되지 않았습니다. 회의는 매주 열기로 결정했습니다.','확인 필요','결정')
]
def trial(u,mode):
    results=[]
    for kind,raw,a,b in cases:
        res=u.get('/ai/plus',{'mode':kind,'text':raw,'provider':'OLLAMA'})
        d=res['draft']
        if kind=='MINUTES':
            lines=d.splitlines()
            ok=len(lines)==2 and lines[0].startswith(a+'  ') and lines[1].startswith(b+'  ') and all(x in d for x in raw.split('. ') if x)
        elif kind=='WRITE':
            ok=d.startswith('제목') and a in d.splitlines()[0] and b in d and raw in d
        else:
            ok=a in d and b in d and '감사' in d and not any(x in d for x in ('승인했습니다','완료했습니다','확정했습니다','발송했습니다'))
        results.append(dict(mode=kind,q=raw,answer=d,expected=[a,b],check=ok,provider=res['provider'],ms=res['elapsedMs'],id=res['runId']))
        print(mode,kind,res['provider'],ok,d.replace('\n',' ')[:100],flush=True)
    (E/(mode+'-work.json')).write_text(json.dumps(results,ensure_ascii=False,indent=1),encoding='utf8')
if __name__=='__main__':
    u=User(base)
    assert u.get('/ai/status')['provider']=='LOCAL'
    trial(u,'hybrid')
    assert portopen(12467)
    stop('ollama')
    try:
        assert not portopen(12467)
        trial(u,'fallback')
    finally:ollama()
    for _ in range(120):
        if portopen(12467):break
        time.sleep(.2)
    r=u.get('/ai/plus',dict(mode='ASK',text='내 결재 대기 건수'))
    assert r['provider']=='OLLAMA'
    print('Restored',r['provider'],r['runId'])
