import concurrent.futures
import json
import time
import urllib.request
import urllib.error
BASE='http://localhost:8088'
def call(path,body=None,status=200):
 req=urllib.request.Request(BASE+path,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json'})
 try:r=urllib.request.urlopen(req,timeout=5)
 except urllib.error.HTTPError as error:r=error
 raw=r.read();assert r.status==status,(r.status,raw)
 return json.loads(raw)
def main():
 source='check-'+str(time.time_ns())
 def event(i):return {'source_id':source,'event_id':str(i),'timestamp':'2026-12-04T17:00:00Z','cpu':40,'rps':1000}
 for i in range(50):
  out=call('/events',event(i));assert out['result']['status']=='warming_up'
 out=call('/events',event(50));assert out['result']['status']=='ready' and out['result']['cpu_prediction']==40
 duplicate=call('/events',event(50));assert duplicate['duplicate'] and duplicate['result']['version']==51
 bad=event(50);bad['cpu']=99;call('/events',bad,409)
 invalid=event(51);invalid['cpu']=101;call('/events',invalid,400)
 call('/events',{'source_id':'bad'},400)
 with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
  outcomes=list(pool.map(lambda i:call('/events',event(i)),range(51,151)))
 assert len({out['result']['version'] for out in outcomes})==100
 final=call('/analyze?source_id='+source+'&cache=off')
 assert final['version']==151 and final['window_count']==50,final
 same=event(151)
 with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:outcomes=list(pool.map(lambda _:call('/events',same),range(20)))
 assert sum(not out['duplicate'] for out in outcomes)==1
 assert call('/analyze?source_id='+source+'&cache=off')['version']==152
 print('PASS: first 50 warming up; prediction uses previous 50 values')
 print('PASS: 100 concurrent same-source events committed without lost updates')
 print('PASS: 20 concurrent duplicate submissions cause exactly one update')
 print('PASS: conflicting duplicate=409; invalid data=400; shared window=50')
 print('FINAL_STATE',json.dumps(final))
if __name__=='__main__':main()
