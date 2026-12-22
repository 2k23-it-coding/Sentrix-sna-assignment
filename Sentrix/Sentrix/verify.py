# Local only. No credentials, network or production database required.
import os,tempfile,sys,pathlib
source=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(source))
os.environ['LOCAL_TEST']='1'
import server as s
from fastapi.testclient import TestClient
with tempfile.TemporaryDirectory() as folder:
 os.chdir(folder)
 s.setup()
 s.store('samples',dict(s.measure(),alerts=[]),1440)
 client=TestClient(s.api)
 state=client.get('/state').json()
 job=dict(prompt='Analyze both signals',scenario='burst',provider='Offline')
 assert client.post('/run',json=job).status_code==403
 headers={'X-Console':state['token']}
 r=client.post('/run',json=job,headers=headers).json()
 assert r['mode']=='Rules only' and r['evidence']['auth']['failures']==5
 assert s.correlate('routine')['severity']=='Low'
 assert s.correlate('review')['severity']=='Review'
 for plan in ['HOST','BOTH','AUTH']:
    fake=iter([plan,'test finding','test advice'])
    s.infer=lambda *args:next(fake)
    data=client.post('/run',json=job,headers=headers).json()
    assert ('host' in data['evidence'])==(plan!='AUTH')
    assert ('auth' in data['evidence'])==(plan!='HOST')
 assert len(client.get('/state').json()['runs'])==4
 assert client.post('/run',json=dict(job,prompt='x'*601),headers=headers).status_code==422
 os.chdir(source)
 print('PASS: offline, mock AI routing, input limits, request token, SQLite history.')
