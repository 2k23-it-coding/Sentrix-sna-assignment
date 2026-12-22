import os,time,threading,json,sqlite3,shutil,collections,urllib.request,urllib.error,secrets,math
from datetime import datetime,timezone
from contextlib import contextmanager
from fastapi import FastAPI,HTTPException,Request
from fastapi.responses import FileResponse
from pydantic import BaseModel,Field
from typing import Literal
api=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
local=os.getenv('LOCAL_TEST')=='1'
lock=threading.Lock()
busy=threading.Lock()
calls=collections.deque()
token=secrets.token_urlsafe(24)
def stamp():return datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
@contextmanager
def db():
    if local:c=sqlite3.connect('test.db')
    else:
        import pymysql
        c=pymysql.connect(unix_socket='/run/mysqld/mysqld.sock',user='sentrix148',password=os.environ['DB_PASSWORD'],database='sentrix148',charset='utf8mb4',connect_timeout=4,read_timeout=5,write_timeout=5)
    try:
        yield c.cursor()
        c.commit()
    finally:c.close()
def query(cur,q,args=()):
    cur.execute(q.replace('%s','?') if local else q,args)
    return cur
def setup():
    if local:
        with db() as c:
            for table in ['runs','samples']:
                c.execute('CREATE TABLE IF NOT EXISTS '+table+' (id INTEGER PRIMARY KEY, payload TEXT)')
    with db() as c:c.execute('SELECT id FROM runs LIMIT 1')
def store(table,data,limit):
    with db() as c:
        query(c,'INSERT INTO '+table+' (payload) VALUES (%s)',(json.dumps(data,ensure_ascii=False),))
        key=c.lastrowid
        query(c,'DELETE FROM '+table+' WHERE id<=%s',(key-limit,))
    return key
def recent(table,count):
    with db() as c:
        c.execute('SELECT id,payload FROM '+table+' ORDER BY id DESC LIMIT '+str(count))
        return [dict(json.loads(v),id=k) for k,v in c.fetchall()]
def cpu():
    a=list(map(int,open('/proc/stat').readline().split()[1:9]))
    return sum(a),a[3]+a[4]
def measure():
    t,i=cpu();time.sleep(.32);u,j=cpu()
    mem={x.split(':')[0]:int(x.split()[1]) for x in open('/proc/meminfo')}
    disk=shutil.disk_usage('/')
    return dict(time=stamp(),cpu=round(100*(1-(j-i)/max(1,u-t)),1),ram=round(100*(1-mem['MemAvailable']/mem['MemTotal']),1),disk=round(100*disk.used/disk.total,1),free=mem['MemAvailable']//1024)
def poll():
    while True:
        try:
            x=measure()
            x['alerts']=[k for k in ('cpu','ram','disk') if x[k]>=85]
            store('samples',x,1440)
        except Exception:print('Telemetry sample failed',flush=True)
        time.sleep(60)
@api.on_event('startup')
def start():
    setup();threading.Thread(target=poll,daemon=True).start()
@api.middleware('http')
async def protect(req:Request,next):
    if req.headers.get('host','').split(':')[0] not in ('127.0.0.1','localhost','testserver'):return error()
    if req.method=='POST':
        if req.headers.get('x-console')!=token or not req.headers.get('content-length','').isdigit() or int(req.headers['content-length'])>4096:return error()
    r=await next(req)
    r.headers.update({'Cache-Control':'no-store','Content-Security-Policy':"default-src 'self'; frame-ancestors 'none'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; base-uri 'none'"})
    return r
def error():
    from fastapi.responses import PlainTextResponse
    return PlainTextResponse('Access denied',403)
@api.get('/')
def home():return FileResponse('index.html')
@api.get('/state')
def state():
    return dict(token=token,samples=recent('samples',60)[::-1],runs=recent('runs',20),db='SQLite test' if local else 'MySQL',providers=[k for k,v in providers().items() if v[0]])
def providers():
    a=os.getenv('CF_ACCOUNT','')
    return {'OpenRouter':(os.getenv('ROUTER_KEY'),'https://openrouter.ai/api/v1','openrouter/free'),
      'Groq':(os.getenv('GROQ_KEY'),'https://api.groq.com/openai/v1','llama-3.3-70b-versatile'),
      'Cloudflare':(os.getenv('CF_KEY') if a else None,'https://api.cloudflare.com/client/v4/accounts/'+a+'/ai/v1','@cf/meta/llama-3.1-8b-instruct-fast')}
def infer(role,context,choice,trace):
    for name,(key,base,model) in providers().items():
        if choice not in ('Auto',name) or not key:continue
        now=time.monotonic()
        while calls and calls[0]<now-86400:calls.popleft()
        if len(calls)>=36 or sum(t>now-60 for t in calls)>=8:
            trace.append('Process budget reached');break
        calls.append(now)
        msg={'model':model,'max_tokens':420,'messages':[{'role':'system','content':'Defensive teaching console. '+role+' Use only supplied evidence. Authentication events are fictional. Never claim a live incident, perform changes, or provide attack instructions. Use plain text.'},{'role':'user','content':json.dumps(context,ensure_ascii=False)}]}
        try:
            req=urllib.request.Request(base+'/chat/completions',json.dumps(msg).encode(),{'Content-Type':'application/json','Authorization':'Bearer '+key})
            with urllib.request.urlopen(req,timeout=16) as r:data=json.load(r)
            answer=data['choices'][0]['message']['content'].strip()
            if answer:
                trace.append(name+' / '+str(data.get('model',model))[:95]);return answer[:2400]
        except urllib.error.HTTPError as e:trace.append(name+' HTTP '+str(e.code))
        except Exception:trace.append(name+' unavailable')
    return ''
class Job(BaseModel):
    prompt:str=Field(min_length=1,max_length=600)
    scenario:Literal['burst','routine','review']
    provider:Literal['Auto','Groq','Cloudflare','OpenRouter','Offline']
def correlate(s):
    seq={'burst':'FFFFFS','routine':'SS','review':'FFS'}[s]
    events=[{'second':10*i,'event':'Failed sign-in' if v=='F' else 'Successful sign-in','user':'student-demo'} for i,v in enumerate(seq)]
    failures=seq.count('F')
    return dict(source='Synthetic authentication exercise',events=events,failures=failures,severity='High' if failures>=5 else 'Review' if failures else 'Low')
@api.post('/run')
def run(j:Job):
    if not busy.acquire(False):raise HTTPException(429,'Analysis already running')
    try:
        trace=[];rows=recent('samples',5)
        if not rows:raise HTTPException(503,'Waiting for the first sample')
        plan=infer('Planner. Choose tools based on the request. Reply with exactly AUTH, HOST or BOTH. Use BOTH if unclear.',j.prompt,j.provider,trace).strip().upper()
        ai_plan=plan in ('AUTH','HOST','BOTH')
        if not ai_plan:plan='BOTH'
        evidence={}
        if plan!='HOST':evidence['auth']=correlate(j.scenario)
        if plan!='AUTH':evidence['host']=rows[0]
        summary=infer('Analyst. Summarize observations, severity and uncertainty in up to 75 words. Use the user language.',[j.prompt,evidence],j.provider,trace)
        advice=infer('Reviewer. Check the analysis against evidence. Give two safe administrator checks in 65 words, in the user language.',[j.prompt,evidence,summary],j.provider,trace) if summary else ''
        result=dict(time=stamp(),prompt=j.prompt,scenario=j.scenario,plan=plan,planner='LLM' if ai_plan else 'Default',evidence=evidence,trace=trace,
          summary=summary or 'Rules only. Review the measured values and simulated event counts below. No model analysis returned.',
          advice=advice or 'Local checklist: verify the sample source and compare repeat measurements before taking action.',
          mode='AI' if summary and advice else 'Partial AI' if summary else 'Rules only')
        result['id']=store('runs',result,200)
        return result
    finally:busy.release()
