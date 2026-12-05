import os,subprocess
from pathlib import Path
r=Path(__file__).resolve().parents[1]
for rate in [1050,500]:
 folder=r/f'evidence/final-load-{rate}';folder.mkdir(exist_ok=True)
 cmd=['docker','run','--rm','--name',f'pulsewindow-final-{rate}','--network','pulsewindow-net','-v',str(r)+':/work','-w','/work','-e',f'TARGET_RPS={rate}','-e','LOAD_USERS=100','-e',f'RUN_ID=final-{rate}','locustio/locust:2.48.0','-f','tests/locustfile.py','--headless','--host','http://pulsewindow-control-plane:30080','--users','100','--spawn-rate','100','--run-time','310s','--csv',f'evidence/final-load-{rate}/locust','--csv-full-history','--html',f'evidence/final-load-{rate}/report.html']
 with (folder/'console.txt').open('w') as f:result=subprocess.run(cmd,cwd=r,stdout=f,stderr=subprocess.STDOUT)
 (folder/'exit-code.txt').write_text(str(result.returncode))
