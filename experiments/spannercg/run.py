import os,re,json,subprocess as sp,sys,time,resource
from pathlib import Path
repo,mode=sys.argv[1:]
tasks=json.load(sys.stdin)
os.chdir('corpus/'+repo)
os.environ['SPANNERCG_NO_DAEMON']='1'
clock=time.perf_counter
def rg(pat,files=['.'],listing=False):
    args=['rg','-l' if listing else '-n','-H','--sort','path','-g','*.py','-UP',pat,*files]
    p=sp.run(args,text=True,capture_output=True)
    if p.returncode>1:raise RuntimeError(p.stderr)
    logs.append([args,p.stdout])
    return p.stdout.splitlines()
def search(s,d):
    found=set()
    active=[s]
    for step in range(d):
        if not active:break
        names='(?:'+'|'.join(active)+')'
        aliases=rg(r'\b'+names+r'\s+as\s+\w+')
        alt=[m.group(1) for l in aliases if (m:=re.search(r'\b'+names+r'\s+as\s+(\w+)',l))]
        pat=r'(?<!def )\b(?:'+'|'.join(active+alt)+r')\s*\('
        files=[x.removeprefix('./') for x in rg(pat,listing=True)]
        found.update(files)
        if not files or step==d-1:break
        active=[];owners={}
        for line in rg(r'^(?:async def |def |class )|'+pat,files):
            path,_,body=line.split(':',2)
            m=re.match(r'^(?:async )?(def|class) (\w+)',body)
            if m:owners[path]=m[2] if m[1]=='def' else None
            if re.search(pat,body) and owners.get(path):active.append(owners[path])
        active=sorted(set(active))
    return sorted(found)
def rpc(i,method,params):
    msg=dict(jsonrpc='2.0',method=method,params=params)
    if i:msg['id']=i
    print(json.dumps(msg),file=p.stdin,flush=True)
    while i:
        reply=json.loads(p.stdout.readline())
        if reply.get('id')==i:return reply['result']
def graph(i,s,f,d):
    req=dict(name='spannercg_'+('callers' if d==1 else 'impact'),arguments=dict(symbol=s,file=f,**({'depth':d} if d>1 else {'limit':100})))
    r=rpc(i,'tools/call',req)
    assert not r.get('isError'),r
    text='\n'.join(x['text'] for x in r['content'])
    logs.append([req,text])
    out=set()
    for l in text.splitlines():
        if d==1 and (not l.startswith('- ') or 'via import' in l):continue
        for path in re.findall(r'([\w./-]+\.py):',l):
            if d>1 and path==f and l.startswith('**'):
                contents=text.split(l,1)[1].strip().split('\n')[0]
                if re.fullmatch(re.escape(s)+r':\d+',contents):continue
            if Path(path).is_file():out.add(path)
    return sorted(out)
start=clock()
if mode=='cg':
    p=sp.Popen(['spannercg','serve','--mcp','--no-watch'],text=True,stdin=sp.PIPE,stdout=sp.PIPE)
    rpc(1,'initialize',dict(protocolVersion='2024-11-05',capabilities={},clientInfo=dict(name='bench',version='1')))
    rpc(None,'notifications/initialized',{})
rows=[]
for i,(s,f,d) in enumerate(tasks,2):
    logs=[]
    before=clock()
    found=search(s,d) if mode=='rg' else graph(i,s,f,d)
    rows.append(dict(found=found,logs=logs,seconds=clock()-before))
elapsed=clock()-start
if mode=='cg':
    p.stdin.close()
    try:p.wait(timeout=2)
    except sp.TimeoutExpired:p.terminate();p.wait()
r=resource.getrusage(resource.RUSAGE_CHILDREN)
print(json.dumps(dict(seconds=elapsed,cpu=r.ru_utime+r.ru_stime,rss=r.ru_maxrss,rows=rows)))
