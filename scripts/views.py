from pathlib import Path
import html,json
r=Path(__file__).resolve().parents[1]
v=r/'.local/views';v.mkdir(parents=True,exist_ok=True)
def page(name,title,text,command):
 (v/(name+'.html')).write_text('<!doctype html><meta charset="utf-8"><style>body{background:#121c27;color:#e5edf5;padding:30px;font:22px Arial}h1{font-size:30px;color:#7ad5bc}small{color:#a8b7c7}pre{font:20px/1.45 monospace;white-space:pre-wrap;overflow-wrap:anywhere}code{color:#c6d6e5}</style><h1>'+html.escape(title)+'</h1><small>Сохранённый вывод выполненной проверки</small><p><code>'+html.escape(command)+'</code></p><pre>'+html.escape(text)+'</pre>')
page('05-pods','Kubernetes: приложение и HPA',(r/'evidence/kubernetes-load.txt').read_text(),'kubectl -n pulsewindow get pods,hpa')
page('06-tests','Проверки Go и конкурентной обработки','\n'.join((r/'evidence/go-tests-final.txt').read_text().splitlines()[-15:])+'\n'+ '\n'.join((r/'evidence/smoke-final.txt').read_text().splitlines()[:4]),'go test -race -v ./...; go vet ./...; python3 tests/smoke.py')
q=json.loads((r/'evidence/quality.json').read_text())
text='seed=20261204; window=50; threshold=2σ\nCPU tolerance=10 pp; RPS tolerance=max(20,10%)\n\n'
for s in q['scores']:
 text+=f"{s['name']}: {s['evaluated']} evaluated\nCPU hits={s['cpu_accuracy']:.4%}; RPS hits={s['rps_accuracy']:.4%}\nMAE CPU={s['cpu_mae']:.3f}; RPS={s['rps_mae']:.3f}\nFPR={s['false_positive_rate']:.3%}; precision={s['precision']:.3%}; recall={s['recall']:.3%}\n\n"
page('07-quality','Качество на размеченных синтетических данных',text,'go run ./cmd/quality; таблица из evidence/quality.json')
page('08-profile','pprof: 20 секунд CPU-профиля','\n'.join((r/'evidence/pprof-top.txt').read_text().splitlines()[:23]),'go tool pprof -top evidence/cpu.pprof')
page('09-redis','Два Redis: состояние и восстанавливаемый кэш','STATE:\n'+(r/'evidence/redis-state-policy.txt').read_text()+'\nCACHE:\n'+(r/'evidence/redis-cache-policy.txt').read_text()+'\nImage bytes: '+(r/'evidence/image-size-bytes.txt').read_text(),'redis-cli CONFIG GET maxmemory-policy; docker image inspect pulsewindow:local --format {{.Size}}')
for load in ['500','1050']:
 p=r/f'evidence/load-{load}/console.txt'
 if p.exists() and 'Response time percentiles' in p.read_text():
  page('10-load-'+load,'Locust: '+load+' целевых запросов/с','\n'.join(line for line in p.read_text().splitlines()[p.read_text().splitlines().index('Response time percentiles (approximated)')-8:] if not line.startswith('--------')),'100 users; 10 s warmup + 300 s measurement; POST /events through NGINX')
if (r/'evidence/cache-benchmark.json').exists():page('12-cache','Кэш: сопоставимый ABBA-тест',json.dumps({k:v for k,v in json.loads((r/'evidence/cache-benchmark.json').read_text()).items() if k!='rounds'},indent=2),'python3 scripts/cache_benchmark.py')
