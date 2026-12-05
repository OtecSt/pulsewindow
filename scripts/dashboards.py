import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
definitions=[
 ('traffic','HTTP и очередь',[
  ('Успешные события в секунду','sum(rate(pulse_http_requests_total{route="/events",status="200"}[30s]))','reqps'),
  ('Задержка p95','histogram_quantile(0.95,sum by(le)(rate(pulse_http_duration_seconds_bucket{route="/events"}[30s])))','s'),
  ('Ошибки HTTP','sum(rate(pulse_http_requests_total{status=~"4..|5.."}[30s])) or vector(0)','reqps'),
  ('Глубина очереди','sum(pulse_queue_depth)','short')]),
 ('analytics','Окно 50 и аномалии',[
  ('Аномальные события в минуту','sum(increase(pulse_anomaly_events_total[1m]))','short'),
  ('Доля аномалий','sum(rate(pulse_anomaly_events_total[1m]))/clamp_min(sum(rate(pulse_events_processed_total[1m])),0.001)','percentunit'),
  ('Обработанные события','sum(pulse_events_processed_total)','short'),
  ('Доля попаданий в кэш','sum(rate(pulse_cache_requests_total{result=~"hit|local_hit"}[1m]))/clamp_min(sum(rate(pulse_cache_requests_total{result=~"hit|local_hit|miss"}[1m])),0.001)','percentunit')]),
 ('scaling','Kubernetes и HPA',[
  ('Готовые реплики','kube_deployment_status_replicas_available{namespace="pulsewindow",deployment="pulsewindow"}','short'),
  ('Желаемые реплики HPA','kube_horizontalpodautoscaler_status_desired_replicas{namespace="pulsewindow",horizontalpodautoscaler="pulsewindow"}','short'),
  ('CPU процесса, ядра','sum(rate(process_cpu_seconds_total{namespace="pulsewindow",pod=~"pulsewindow-.*"}[30s]))','short'),
  ('Оперативная память Go','sum(go_memstats_heap_alloc_bytes{namespace="pulsewindow",pod=~"pulsewindow-.*"})','bytes')])
]
data={}
folder=ROOT/'dashboards';folder.mkdir(exist_ok=True)
for uid,title,panels in definitions:
 dashboard={'uid':'pulsewindow-'+uid,'title':'PulseWindow — '+title,'schemaVersion':39,'version':1,'refresh':'5s','timezone':'browser','time':{'from':'now-15m','to':'now'},'panels':[]}
 for i,(name,query,unit) in enumerate(panels):
  dashboard['panels'].append({'id':i+1,'title':name,'type':'timeseries','gridPos':{'x':(i%2)*12,'y':(i//2)*9,'w':12,'h':9},'datasource':{'type':'prometheus','uid':'prometheus'},'targets':[{'refId':'A','expr':query,'legendFormat':name}],'fieldConfig':{'defaults':{'unit':unit,'color':{'mode':'palette-classic'}},'overrides':[]},'options':{'legend':{'displayMode':'list','placement':'bottom'},'tooltip':{'mode':'multi'}}})
 raw=json.dumps(dashboard,ensure_ascii=False,indent=2);(folder/(uid+'.json')).write_text(raw);data[uid+'.json']=raw
manifest={'apiVersion':'v1','kind':'ConfigMap','metadata':{'name':'pulsewindow-dashboards','namespace':'pulsewindow'},'data':data}
(ROOT/'k8s/dashboards.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
