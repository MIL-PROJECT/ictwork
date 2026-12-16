from lab import *
import datetime,hashlib,xml.etree.ElementTree as ET
tag=sys.argv[1]
args=['gradle',tag,'bootWar','-x','buildFrontend','test']
for test in ('ai.review.*','ai.AiAnalysisApiTest','work.WorkRequestFieldsTest','work.WorkCompleteApprovalTest','work.WorkConcurrencyTest'):
    args+=['--tests','kr.ictwork.'+test]
start=datetime.datetime.now().astimezone().isoformat()
code=sp.call([sys.executable,P/'capstone/lab.py',*args])
result=dict(cmd='python capstone/lab.py '+' '.join(args),exit=code,started=start,ended=datetime.datetime.now().astimezone().isoformat())
if code==0:
    folder=E/('test-'+tag);folder.mkdir(exist_ok=True)
    result['war']=hashlib.sha256(next((B/'build/libs').glob('*.war')).read_bytes()).hexdigest()
    tests=[]
    for f in (B/'build/test-results/test').glob('*.xml'):
        doc=ET.parse(f);suite=doc.getroot()
        tests.append({k:suite.get(k) for k in ('name','tests','skipped','failures','errors')})
        suite.attrib.pop('hostname',None)
        for node in list(suite):
            if node.tag.startswith('system-'):suite.remove(node)
        doc.write(folder/f.name, encoding='utf-8',xml_declaration=True)
    result['suites']=tests
(E/(tag+'-build.json')).write_text(json.dumps(result,indent=2),encoding='utf8')
print(result)
sys.exit(code)
