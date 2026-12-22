from pathlib import Path
import time,resource,subprocess,sys,json
root=Path('corpus')/sys.argv[1]
start=time.perf_counter()
p=subprocess.run(['spannercg','index','.'],cwd=root,capture_output=True,text=True)
r=resource.getrusage(resource.RUSAGE_CHILDREN)
print(json.dumps(dict(seconds=time.perf_counter()-start,cpu=r.ru_utime+r.ru_stime,rss=r.ru_maxrss,log=(p.stdout+p.stderr)[-450:])))
p.check_returncode()
