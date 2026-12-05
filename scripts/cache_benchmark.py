"""ABBA on a frozen 50-sample window; client latency includes NGINX."""
import http.client,json,time,statistics
from pathlib import Path
from datetime import datetime,timezone
root=Path(__file__).resolve().parents[1]
source='cache-'+str(time.time_ns())
c=http.client.HTTPConnection('localhost',8088,timeout=5)
for i in range(50):
 body=json.dumps(dict(source_id=source,event_id=str(i),timestamp=datetime.now(timezone.utc).isoformat(),cpu=40+i%5,rps=1000+i%20))
 c.request('POST','/events',body,{'Content-Type':'application/json'});r=c.getresponse();r.read();assert r.status==200
rounds=[]
for mode in ['off','on','on','off','off','on','on','off']:
 url='/analyze?source_id='+source+('&cache=off' if mode=='off' else '')
 values=[];hits=0;failures=0
 start=time.perf_counter()
 while time.perf_counter()-start<5:
  t=time.perf_counter_ns()
  try:
   c.request('GET',url);r=c.getresponse();body=r.read()
  except (http.client.RemoteDisconnected,ConnectionError):
   failures+=1;c.close();c=http.client.HTTPConnection('localhost',8088,timeout=5);continue
  elapsed=(time.perf_counter_ns()-t)/1e6
  assert r.status==200 and json.loads(body)['version']==50
  values.append(elapsed);hits+=r.getheader('X-Cache') in ('HIT','L1-HIT')
 values.sort()
 result=dict(mode=mode,failures=failures,requests=len(values),hits=hits,mean_ms=statistics.mean(values),p50_ms=statistics.median(values),p95_ms=values[int(len(values)*.95)])
 rounds.append(result);print(json.dumps(result),flush=True)
off=statistics.mean(r['mean_ms'] for r in rounds if r['mode']=='off');on=statistics.mean(r['mean_ms'] for r in rounds if r['mode']=='on')
result=dict(method='8 rounds x 5 s; ABBA ABBA; frozen 50-sample source; one persistent HTTP connection through NGINX; no ingestion during measurement',source=source,rounds=rounds,off_mean_ms=off,on_mean_ms=on,reduction_percent=(off-on)/off*100)
(root/'evidence/cache-benchmark.json').write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True)
