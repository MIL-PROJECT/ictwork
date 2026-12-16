from reboot import *
server('C','qwen2.5:3b',12466)
for _ in range(150):
    try:
        if requests.get(base+'/signin',timeout=2).ok:break
    except:pass
    time.sleep(.5)
a=inspect(5)
logcase('RESTART-C','final version #5 preserved',digest(a),a==json.loads((E/'final-state.json').read_text('utf8')),target=5)
sp.run([sys.executable,P/'capstone/usability.py','updated','measure','testing','more','partial'])
