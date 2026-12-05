import json
import subprocess
import time
import urllib.request
import urllib.parse
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
queries={
 'successful_rps':'sum(rate(pulse_http_requests_total{route="/events",status="200"}[30s]))',
 'p95':'histogram_quantile(0.95,sum by(le)(rate(pulse_http_duration_seconds_bucket{route="/events"}[30s])))',
 'queue':'sum(pulse_queue_depth)',
 'processed':'sum(pulse_events_processed_total)',
 'anomalies_per_minute':'sum(increase(pulse_anomaly_events_total[1m]))'
}
with (ROOT/'evidence/observations.ndjson').open('a') as output:
 for _ in range(150):
  record={'time':datetime.now(timezone.utc).isoformat()}
  raw=subprocess.check_output(['kubectl','--kubeconfig',str(ROOT/'.local/kubeconfig'),'-n','pulsewindow','get','hpa','pulsewindow','-o','json'])
  hpa=json.loads(raw);record['hpa']=hpa['status']
  raw=subprocess.check_output(['kubectl','--kubeconfig',str(ROOT/'.local/kubeconfig'),'-n','pulsewindow','get','deployment','pulsewindow','-o','json'])
  record['deployment']=json.loads(raw)['status']
  for name,query in queries.items():
   try:
    result=json.load(urllib.request.urlopen('http://localhost:19091/api/v1/query?'+urllib.parse.urlencode({'query':query}),timeout=3))
    record[name]=result['data']['result']
   except Exception as error:record[name]={'error':str(error)}
  try:record['alerts']=json.load(urllib.request.urlopen('http://localhost:19093/api/v2/alerts',timeout=3))
  except Exception as error:record['alerts']={'error':str(error)}
  output.write(json.dumps(record)+'\n');output.flush();time.sleep(5)
