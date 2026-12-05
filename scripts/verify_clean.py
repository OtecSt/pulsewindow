"""Rebuild only this disposable project's cluster from an isolated source copy."""
from pathlib import Path
import subprocess,shutil,tempfile
R=Path(__file__).resolve().parents[1]
copy=Path(tempfile.mkdtemp(prefix='pulsewindow-verify-'))/'source'
shutil.copytree(R,copy,ignore=shutil.ignore_patterns('.git','.local','.presentation-draft','.codex-finalizer','evidence','deliverables','*.zip','__pycache__'))
log=R/'evidence/clean-install.txt'
with log.open('w') as f:
 f.write('Isolated source checkout; own disposable Kind cluster recreated. Existing unrelated Docker projects untouched.\n');f.flush()
 subprocess.run(['kind','delete','cluster','--name','pulsewindow'],check=True,stdout=f,stderr=subprocess.STDOUT)
 subprocess.run(['bash','scripts/deploy.sh'],cwd=copy,check=True,stdout=f,stderr=subprocess.STDOUT)
 shutil.copyfile(copy/'.local/kubeconfig',R/'.local/kubeconfig')
 subprocess.run(['python3','tests/smoke.py'],cwd=copy,check=True,stdout=f,stderr=subprocess.STDOUT)
 subprocess.run(['kubectl','--kubeconfig',str(R/'.local/kubeconfig'),'-n','pulsewindow','get','pods,hpa'],check=True,stdout=f,stderr=subprocess.STDOUT)
 f.write('\nPASS: isolated build, fresh cluster installation, readiness and concurrent smoke tests.\n')
(R/'.local/verification-source.txt').write_text(str(copy))
print('PASS clean install',flush=True)
