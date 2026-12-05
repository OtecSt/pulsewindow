import json,subprocess,re,statistics
from pathlib import Path
r=Path(__file__).resolve().parents[1]
source=json.loads((r/'evidence/cache-benchmark.json').read_text())['source']
folder=r/'evidence/cache-wrk';folder.mkdir(exist_ok=True)
rounds=[]
for i,mode in enumerate(['off','on','on','off']):
 url='http://pulsewindow-control-plane:30080/analyze?source_id='+source+('&cache=off' if mode=='off' else '')
 cmd=['docker','run','--rm','--network','pulsewindow-net','--entrypoint','wrk','mephi-users-wrk','-t2','-c32','-d15s','--latency','-H','Host: localhost',url]
 out=subprocess.check_output(cmd,text=True);(folder/f'{i}-{mode}.txt').write_text('wrk -t2 -c32 -d15s --latency; frozen source; through NGINX\n'+out)
 match=re.search(r'Latency\s+([0-9.]+)([a-z]+)',out);value=float(match[1])*{'us':.001,'ms':1,'s':1000}[match[2]]
 rounds.append(dict(mode=mode,mean_ms=value));print(mode,value,flush=True)
off=statistics.mean(x['mean_ms'] for x in rounds if x['mode']=='off');on=statistics.mean(x['mean_ms'] for x in rounds if x['mode']=='on')
(folder/'summary.json').write_text(json.dumps(dict(method='ABBA; 2 threads,32 connections,15s per round; frozen window; through NGINX; no ingestion',rounds=rounds,off_mean_ms=off,on_mean_ms=on,reduction_percent=(off-on)/off*100),indent=2))
