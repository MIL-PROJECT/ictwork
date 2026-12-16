"""Loopback-only integration fault harness. Never forwards to a nonlocal origin."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from trial import *
class Local(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path!='/api/chat':return self.send_error(404)
        n=int(self.headers.get('Content-Length','0'))
        if n<=0 or n>131072:return self.send_error(400)
        raw=self.rfile.read(n)
        a=json.loads(raw)
        mode=(T/'mode').read_text().strip()
        started=stamp()
        t=time.perf_counter(); status=200
        record=dict(started=started,mode=mode,sha=hashlib.sha256(raw).hexdigest(),restricted_canary=bool('비공개대조'.encode() in raw),target=a.get('model'),input_keys=sorted(json.loads(a['messages'][1]['content']).keys()))
        if mode=='DOWN':
            status=503; body=b'{}'
        elif mode=='BAD':
            body=b'{"done":true,"prompt_eval_count":8,"eval_count":2,"message":{"content":"{"}}'
        elif mode=='DELAY':
            time.sleep(17); status=504; body=b'{}'
        elif mode=='PASS':
            h=requests.Session();h.trust_env=False
            r=h.post('http://127.0.0.1:12465/api/chat',data=raw,headers={'Content-Type':'application/json'},timeout=21,allow_redirects=False)
            status=r.status_code;body=r.content
            if status==200:
                x=r.json()
                record.update({k:x.get(k) for k in ('model','eval_count','prompt_eval_count','total_duration','load_duration','eval_duration','prompt_eval_duration')})
        else:return self.send_error(400)
        record.update(status=status,end=stamp(),elapsed_ms=round((time.perf_counter()-t)*1000))
        with (E/'transport.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps(record,ensure_ascii=False)+'\n')
        self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(body)));self.end_headers()
        try:self.wfile.write(body)
        except (ConnectionError,OSError):pass
if __name__=='__main__':
    (T/'mode').write_text('PASS')
    ThreadingHTTPServer(('127.0.0.1',12466),Local).serve_forever()