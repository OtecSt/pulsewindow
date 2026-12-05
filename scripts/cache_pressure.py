"""Exercise only the regenerable Redis cache, then remove our test keys."""
import subprocess,time,json,urllib.request
from pathlib import Path
R=Path(__file__).resolve().parents[1]
K=['kubectl','--kubeconfig',str(R/'.local/kubeconfig'),'-n','pulsewindow','exec']
def redis(pod,*args):return subprocess.check_output(K+[pod,'--','env','REDISCLI_AUTH=pulsewindow-local','redis-cli',*args],text=True)
def state():return json.load(urllib.request.urlopen('http://localhost:8088/analyze?source_id=bootstrap&cache=off',timeout=5))
before=state();prefix='pressure-'+str(time.time_ns())+'-';keys=[prefix+str(i) for i in range(40)]
def resp(args):return b'*'+str(len(args)).encode()+b'\r\n'+b''.join(b'$'+str(len(v)).encode()+b'\r\n'+v+b'\r\n' for v in args)
payload=b''.join(resp([b'SET',key.encode(),b'x'*(1024*1024),b'EX',b'60']) for key in keys)
try:
 raw=subprocess.check_output(K+['-i','cache-redis-master-0','--','env','REDISCLI_AUTH=pulsewindow-local','redis-cli','--pipe'],input=payload).decode()
 cache_stats=redis('cache-redis-master-0','INFO','stats');critical_stats=redis('state-redis-master-0','INFO','stats')
 after=state();assert before['version']==after['version']
 evicted=int(next(line.split(':')[1] for line in cache_stats.splitlines() if line.startswith('evicted_keys:')));assert evicted>0
 critical_evicted=int(next(line.split(':')[1] for line in critical_stats.splitlines() if line.startswith('evicted_keys:')));assert critical_evicted==0
 result=dict(test='40 x 1MiB SET EX60 into 32MiB allkeys-lru cache',pipe=raw,cache_evicted_keys=evicted,state_evicted_keys=critical_evicted,state_version_before=before['version'],state_version_after=after['version'])
 (R/'evidence/cache-pressure.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
finally:redis('cache-redis-master-0','DEL',*keys)
