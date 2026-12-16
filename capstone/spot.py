from journey import *
def check():
    with take('correction') as p:
        u=User();i=11;rec=inspect(i,u);js('precheck11.json',rec);q=on(p,i)
        def correct(i,q,name):
            q('impact-edit').click();q('impact-priority-URGENT').check()
            q('impact-decision-note').fill('추가 연락으로 전 좌석 사용 불가와 회의 중단을 확인했습니다.')
            snap(p,name);save(p,'edit-confirm','decide')
            nxt=inspect(i,u);js(name+'.json',nxt)
            logcase('EDIT-'+name,'manual URGENT',[nxt['priority'],nxt['history'][-1]['action']],nxt['priority']=='URGENT' and nxt['history'][-1]['action']=='EDIT',target=i)
        if q('impact-edit').is_visible():correct(i,q,'new-edit')
        d=dev()[8]['input'];j=User('sender').request(d['title'],d['description'])
        q=on(p,j);x=run(p,d['serviceImpact'])
        after=inspect(j,u);snap(p,'new-quoted')
        logcase('QUOTE-CMD','NORMAL, no auto action',[x,after['priority'],after['status']],x['result']['decision']=='NORMAL' and after['priority']=='NORMAL' and after['status']=='RECEIVED' and not after['approvalInProgress'],target=j)
        i=feeds()['demo'];q=on(p,i);r=run(p,extra);q('impact-input').fill('다른 설명');p.wait_for_timeout(400);snap(p,'new-stale')
        v=q('impact-accept').is_visible()
        logcase('INVALIDATE-SETTLED','old decision not actionable',dict(visible=v,stamp=q('impact-decision').get_attribute('data-fresh')),not v or not q('impact-accept').is_enabled(),target=i)
        j=User('sender').request('설명 확인','현재 이용에 지장이 없습니다. 점검 일정만 확인해 주세요.')
        q=on(p,j);v=run(p,'현재 이용 중입니다.')
        correct(j,q,'edit-screen')
if __name__=='__main__':check()
