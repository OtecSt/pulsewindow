import itertools
import os
import random
import time
import gevent
from datetime import datetime,timezone
from locust import FastHttpUser,task,constant_throughput,events

TARGET=float(os.environ.get('TARGET_RPS','500'))
USERS=int(os.environ.get('LOAD_USERS','100'))
RUN=os.environ.get('RUN_ID','load-'+str(time.time_ns()))
ids=itertools.count()
@events.test_start.add_listener
def reset_after_warmup(environment,**kwargs):
 def reset():
  gevent.sleep(10)
  environment.runner.stats.reset_all()
  print('MEASUREMENT_START after 10-second warmup',flush=True)
 gevent.spawn(reset)

class Sensor(FastHttpUser):
 wait_time=constant_throughput(TARGET/USERS)
 def on_start(self):
  self.index=next(ids);self.sequence=0;self.rng=random.Random(20261204+self.index)
 @task
 def ingest(self):
  self.sequence+=1
  cpu=40+self.rng.gauss(0,1.5);rps=1000+self.rng.gauss(0,24)
  if self.sequence%97==0:cpu+=25;rps+=800
  body={'source_id':RUN+'-'+str(self.index),'event_id':str(self.sequence),'timestamp':datetime.now(timezone.utc).isoformat(),'cpu':cpu,'rps':rps}
  with self.client.post('/events',json=body,headers={'Host':'localhost'},name='/events',catch_response=True) as response:
   if response.status_code!=200:response.failure('HTTP '+str(response.status_code)+' '+str(response.error or ''))
   elif response.json().get('duplicate'):response.failure('unexpected duplicate')
