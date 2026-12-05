import json,csv
from pathlib import Path
r=Path(__file__).resolve().parents[1]/'evidence'
out={}
for prefix in ['load','final-load']:
 for load in ['500','1050']:
  path=r/f'{prefix}-{load}/locust_stats.csv'
  if not path.exists():continue
  with path.open() as f:s=list(csv.DictReader(f))[0]
  n=int(s['Request Count']);
  if n==0:continue
  bad=int(s['Failure Count']);rps=float(s['Requests/s'])
  out[(load if prefix=='load' else 'final-'+load)]={'requests':n,'failures':bad,'successful_rps':rps-float(s['Failures/s']),'total_rps':rps,'success_percent':100*(n-bad)/n,'p50_ms':float(s['50%']),'p95_ms':float(s['95%']),'p99_ms':float(s['99%']),'max_ms':float(s['Max Response Time']),'mean_ms':float(s['Average Response Time'])}
records=[json.loads(l) for l in (r/'observations.ndjson').read_text().splitlines()]
out['max_ready_replicas']=max(x['deployment'].get('readyReplicas',0) for x in records)
(r/'summary.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
