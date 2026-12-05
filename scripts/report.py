from pathlib import Path
import json,csv,re
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from PIL import Image
R=Path(__file__).resolve().parents[1];O=R/'deliverables';O.mkdir(exist_ok=True)
s=json.loads((R/'evidence/summary.json').read_text());q=json.loads((R/'evidence/quality.json').read_text());cache=json.loads((R/'evidence/cache-benchmark.json').read_text())
d=Document();sec=d.sections[0];sec.page_width=Inches(8.5);sec.page_height=Inches(11)
sec.top_margin=sec.bottom_margin=sec.left_margin=sec.right_margin=Inches(1)
for name,size in [('Normal',12),('Title',19),('Heading 1',15),('Heading 2',13),('Caption',10),('Footer',10)]:
 st=d.styles[name];st.font.name='Times New Roman';st.font.size=Pt(size);st.font.color.rgb=RGBColor(0,0,0)
 st.paragraph_format.space_after=Pt(6);st.paragraph_format.line_spacing=1.1
 if name.startswith('Heading'):st.paragraph_format.keep_with_next=True
for e in d.styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'):e.set(qn('w:val'),'nil')
d.core_properties.author='Пегов Александр Александрович';d.core_properties.title='Разработка и развертывание высоконагруженного сервиса с ИИ-оптимизацией на Go в Kubernetes'
sec.different_first_page_header_footer=True
p=sec.footer.paragraphs[0];p.alignment=2;field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');p._p.append(field)
def para(t):return d.add_paragraph(t)
def head(t):d.add_heading(t,1)
def page(t):d.add_page_break();head(t)
def table(headers,rows):
 t=d.add_table(rows=1,cols=len(headers));t.style='Table Grid';t.autofit=False
 for c,x in zip(t.rows[0].cells,headers):c.text=x
 repeat=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(repeat)
 for row in rows:
  for c,x in zip(t.add_row().cells,row):c.text=str(x)
 for i,row in enumerate(t.rows):
  for c in row.cells:
   for p in c.paragraphs:
    p.paragraph_format.space_after=Pt(3);p.paragraph_format.line_spacing=1.0
    for run in p.runs:run.font.size=Pt(10.5);run.bold=i==0
 return t
def shot(name,caption,maxh=2.3):
 p=R/'evidence/screenshots'/name
 if not p.exists():return
 im=Image.open(p);w,h=im.size;width=min(6.5,maxh*w/h)
 d.add_picture(str(p),width=Inches(width));p=d.add_paragraph(caption,'Caption');p.paragraph_format.space_after=Pt(8)
def link(label,url):
 p=d.add_paragraph();rel=p.part.relate_to(url,RT.HYPERLINK,is_external=True);a=OxmlElement('w:hyperlink');a.set(qn('r:id'),rel);rr=OxmlElement('w:r');tt=OxmlElement('w:t');tt.text=label;rr.append(tt);a.append(rr);p._p.append(a)

def coverline(text,size=14,bold=False,before=0,after=0,align=WD_ALIGN_PARAGRAPH.CENTER):
 p=d.add_paragraph();p.alignment=align
 p.paragraph_format.space_before=Pt(before);p.paragraph_format.space_after=Pt(after)
 p.paragraph_format.line_spacing=1.15
 run=p.add_run(text);run.font.size=Pt(size);run.bold=bold
 return p
coverline('Онлайн-магистратура МИФИ\n«Разработка программного обеспечения»',16,True,after=8)
coverline('Отчёт по домашнему заданию',14,before=92,after=20)
coverline('Разработка и развертывание\nвысоконагруженного сервиса\nс ИИ-оптимизацией на Go в Kubernetes',18,True,after=16)
coverline('Проект PulseWindow',14,after=0)
p=coverline('Выполнил:\nПегов Александр Александрович',14,before=66,align=WD_ALIGN_PARAGRAPH.LEFT)
p.paragraph_format.left_indent=Inches(3.0)
coverline('2026',14,before=108)
d.add_page_break()
head('Задача и критерии проверки')
para('Сервис принимает CPU и RPS от независимых источников, прогнозирует следующее значение средним последних 50 событий и отмечает отклонения более двух стандартных отклонений. Аналитика реализована на Go без обучаемой модели. Название «ИИ-оптимизация» в задании трактуется как указанная в нём статистическая обработка.')
para('Локальный Kind позволяет повторить развёртывание без облачного аккаунта. Проверяются обработка не менее 1000 успешных запросов/с, автоматическое масштабирование, наблюдаемость и эффект кэша. Числа ниже относятся к синтетическим испытаниям на одной машине.')
para('Критерии приёмки:500 RPS около5мин и отдельный прогон≥1000 успешных RPS; p95<50ms с публикацией p99 и максимума; успешность≥99% запросов за испытание без вывода о месячном SLA; >70% попаданий прогноза в выбранные допуски CPU/RPS; FPR<10% с публикацией precision и recall.')

head('1. Архитектура и конкурентность')
para('Клиент обращается к NGINX Ingress. В каждой Go-реплике HTTP-обработчик проверяет JSON и передаёт событие в channel ёмкостью1024. Восемь workers рассчитывают статистику и фиксируют состояние в Redis. Ответ200 означает завершение обработки, а не только постановку в очередь. Переполнение очереди и отказ хранилища возвращают503.')
para('Источник задаётся source_id, повторная отправка распознаётся по event_id и SHA-256 канонического JSON. Все реплики используют общее окно. Go читает версию, вычисляет результат и отправляет CAS-транзакцию: Redis записывает новое состояние только при совпадении ожидаемой версии. При конфликте Go повторяет расчёт, максимум32раза. Lua выполняет фиксацию, сами формулы остаются в Go.')
para('Порядок событий определяется фиксацией CAS. Timestamp проверяется на корректность RFC3339, но не используется для пересортировки. Квитанции повторов действуют2минуты. Поздний повтор после TTL может снова изменить окно. Эти границы включены в контракт API.')
para('Проверки через Ingress подтвердили100 конкурентных событий одного источника без потери версий и20 одновременных повторов с единственным изменением окна. Отдельные тесты проверяют прогрев, нулевую дисперсию, переполнение очереди и остановку workers. После изменения кэша повторены race-тесты и smoke-проверки.')


page('2. Контейнер и развёртывание')
para('Dockerfile собирает статический бинарный файл в golang:1.26-bookworm и переносит его в Alpine3.23. Окончательный образ занимает8 840 285байт, существенно меньше300МБ. Контейнер работает от UID10001 с read-only root filesystem и без Linux capabilities.')
para('Kind использует Kubernetes1.37.0 и отдельный kubeconfig. Порт127.0.0.1:8088 направлен на NodePort30080 NGINX. Развёрнуты Deployment, Service, ConfigMap, Secret, Ingress и probes. Readiness проверяет критический Redis. CPU request25m выбран для демонстрации HPA на локальной машине:70% здесь считается от request, а не от полного ядра [1].')
shot('05-pods.png','Рисунок1. Готовые компоненты кластера и5 реплик приложения под нагрузкой.',2.1)
para('Два экземпляра Redis установлены одним зафиксированным Helm-чартом Bitnami. State:256MiB,noeviction,AOF иPVC1GiB. Cache:32MiB,allkeys-lru,без persistence. Поэтому вытеснение кэша не удаляет окно. Для учебной совместимости использован официальный архивный образ bitnamilegacy, не предназначенный для обновляемой production-инсталляции [2].')
para('Проверка вытеснения:40 записей по1MiB в кэш32MiB вызвали17 вытеснений. State-Redis не вытеснил ни одного ключа, версия контрольного источника не изменилась. Тестовые ключи удалены; исходный результат вevidence/cache-pressure.json.')
shot('09-redis.png','Рисунок2. Фактические политики вытеснения. Размер на снимке относится к первому образу.',1.4)

page('3. Формулы и качество аналитики')
para('Для каждого показателя прогноз равен среднему 50 предыдущих значений. Стандартное отклонение вычисляется с делителемN. Новое событие сравнивается с предыдущим окном и только затем включается в него. Аномалия: |x−μ|>2σ хотя бы для CPU или RPS. Первые50 событий имеют статус warming_up. Приσ=0 совпадающее значение нормально, отличающееся аномально; конечный JSON z-score равен0, действует отдельный флаг.')
para('Синтетический набор воспроизводим: seed20261204, по6000 событий steady/trend/regime, после прогрева5950 оценок. Шумы CPUσ1,5 иRPSσ24, размеченный выброс раз в97 событий. В режиме regime середина ряда меняет уровень40→70 CPU и1000→1800 RPS. Смена нормального режима не размечается выбросом, поэтому временные ложные тревоги учитываются.')
table(['Режим','CPU попадания','RPS попадания','FPR','Precision'],[[a['name'],f"{a['cpu_accuracy']*100:.2f}%",f"{a['rps_accuracy']*100:.2f}%",f"{a['false_positive_rate']*100:.2f}%",f"{a['precision']*100:.2f}%"] for a in q['scores']])
para('Допуск CPU:±10 процентных пунктов. ДопускRPS:±max(20,10% факта). Эти допуски выбраны для проекта. Recall=100% на данном наборе, MAE CPU1,49–1,58п.п., RPS28,93–32,58. Precision15,60–17,13% означает много ложных тревог среди всех тревог при редких реальных выбросах. Называть долю попаданий прогноза точностью детектора нельзя.')
shot('07-quality.png','Рисунок3. Результаты контрольной программы качества.',1.9)
shot('06-tests.png','Рисунок4. Фрагмент сохранённого вывода тестов Go и интеграционной проверки.',1.4)

page('4. Испытания потока')
para('Locust2.48.0 запускает100 пользователей из отдельного Docker-контейнера в сети Kind. Запросы проходят NGINX, передают уникальные event_id и разные source_id. Целевая частота задаётся constant_throughput. После10с прогрева статистика сбрасывается, измерение длится около300с. Оценивается фактический успешныйRPS. Генератор и сервер делят ресурсы Docker:10CPU,7,75GiB RAM.')
table(['Прогон','Запросы / ошибки','Успешные RPS','p50/p95/p99,ms'],[[a,f"{s['final-'+a]['requests']} / {s['final-'+a]['failures']}",f"{s['final-'+a]['successful_rps']:.2f}",f"{s['final-'+a]['p50_ms']:.0f}/{s['final-'+a]['p95_ms']:.0f}/{s['final-'+a]['p99_ms']:.0f}"] for a in ['500','1050']])
para('В таблице показана окончательная версия. Для1050 RPS успешность99,986%,44 транспортные ошибки connection closed учтены в знаменателе. Locust завершился с кодом1 из-за ошибок. Максимум184ms: задержка каждого запроса ниже50ms не гарантируется. Исходный прогон доL1 давал1043,75 успешных RPS иp95=16ms; его скриншоты приведены ниже. Все CSV/HTML и stdout обеих версий приложены.')
shot('10-load-500.png','Рисунок5. Итог первого испытания500 RPS.',2.0)
shot('10-load-1050.png','Рисунок6. Итог первого испытания1050 RPS, включая ошибки.',2.0)

page('5. Профилирование и кэш')
para('20-секундный CPU-профиль снят с одной реплики во время нагрузки1050 RPS. Профиль содержит880ms CPU-сэмплов:35,23% flat приходятся наSyscall6, далее видны копирование памяти иJSON. Это профиль CPU, он не измеряет время ожидания Redis. Доступ6060 открыт через port-forward, через Ingress pprof не публикуется [3].')
shot('08-profile.png','Рисунок7. Начало pprof top, исходный бинарный профиль приложен.',1.8)
para('Первая версия Redis-кэша дала10,52% снижения средней клиентской задержки при последовательном чтении. В насыщенном wrk-тесте результат ухудшился. Поэтому добавлен L1 до1024 сериализованных снимков на реплику. Срок L1 ограничен исходным as_of+1s. При записи текущая реплика инвалидирует оба уровня. Другие реплики обновляются по TTL; это сознательно допускаемая устарелость до1с.')
para(f"Повторное сравнение:8 раундов по5с, ABBA ABBA, неизменное окно50, одно постоянное HTTP-соединение через NGINX. На время сравнения HPA зафиксирован на5 репликах, затем восстановлен2–5. Среднее без кэша {cache['off_mean_ms']:.4f}ms, с кэшем {cache['on_mean_ms']:.4f}ms, снижение {cache['reduction_percent']:.2f}%. Это эффект двухуровневого кэша. В отдельном насыщенном wrk32-соединения тесте средняя задержка выросла с13,455 до17,065ms: универсальное ускорение не подтверждено.")
shot('12-cache.png','Рисунок8. Итог сопоставимой проверки кэша. Полные раунды приложены.',1.5)

page('6. Мониторинг потока и аномалий')
para('Приложение экспортирует счётчики принятых событий, повторов и ошибок, гистограмму длительностиHTTP, глубину очереди и попадания в кэш. Метки маршрутов фиксированы: source_id иevent_id не попадают в Prometheus labels. Scrape/evaluation выполняются каждые5с. Три дашборда отделяют поток, аналитику и масштабирование.')
shot('01-grafana-traffic.png','Рисунок9. Grafana: успешные события/с, серверныйp95, HTTP-ошибки и очередь.',2.6)
shot('02-grafana-analytics.png','Рисунок10. Grafana: аномалии, их доля и число обработанных событий.',2.6)
para('Серверная гистограмма не включает все клиентские и сетевые задержки, поэтому еёp95 может отличаться от Locust. Отсутствие HTTP-ошибок на графике не опровергает HTTP0 у клиента: эти попытки могли не получить HTTP-ответ. На исходном снимке кэш не читался, поэтому панель hit-ratio показывалаNo data.')

page('7. Масштабирование и оповещения')
para('HPA использует CPU70%, minReplicas2/maxReplicas5. В исходном500-RPS испытании число готовых реплик автоматически достигло5. Сохранены периодические снимки состояния и события SuccessfulRescale. После прекращения нагрузки действует downscale stabilization60с. Запросы чтения в cache-тестах создают отдельную нагрузку, их нельзя смешивать с графиком приёма.')
shot('03-grafana-scaling.png','Рисунок11. Grafana: реальные и желаемые реплики, CPU процесса, память Go.',2.6)
para('Правило sum(increase(pulse_anomaly_events_total[1m]))>5 считает аномальные события, а не два независимых флага CPU/RPS. Prometheus передаёт сработавшее правило Alertmanager. Локальный receiver показывает тревогу вUI; внешняя доставка по email илиTelegram не настроена [4].')
shot('04-alertmanager.png','Рисунок12. Реальная активная тревога PulseWindowAnomalies.',2.1)

page('8. Ограничения, ошибки и применение')
para('Один узел Kind и один state-Redis остаются точками отказа. AOF с обычной периодической синхронизацией не гарантирует сохранность каждого ответа200 при аварии питания. Двухминутная дедупликация не является вечным exactly-once. Источники хранятся безTTL: на долгом горизонте нужны лимиты кардинальности и архивирование. Глобальные показатели испытаний не гарантируют производительность одного особо горячего источника с конфликтами CAS.')
para('В отладке устранены: нехватка автоматических подсетей Docker, случайный vendor-режим Go, отсутствие локального образа в Kind, требованиеhost у F5NGINX и несовместимость scrape_timeout10с с интервалом5с. Решения: отдельная подсеть, каталогhelm, kind load, hostlocalhost, timeout4с. Полный список и неустановленные причины ошибок находятся вdocs/troubleshooting.md.')
para('Практический сценарий: краткосрочная диагностикаCPU/RPS группы API-инстансов или датчиков. Окно50 быстро показывает локальный уровень, но зависит от частоты событий:50 событий не равно50секундам. Среднее запаздывает при скачке и загрязняется выбросами. Для эксплуатации полезны отдельные базовые уровни по устройствам, устойчивые оценки median/MAD и подтверждение тревоги несколькими событиями. Это предложения, в сдаваемой версии порог остаётся2σ по ТЗ.')
para('Первая чистая установка выявила тайм-аут POST сразу после обновления Deployment. Перезапуск перенесён на начало установки, добавлен POST-пробник готовности с безопасным повтором event_id и preStop 10 с. Повторная чистая установка и smoke-тест прошли. В отдельном rolling-restart тесте осталось29 закрытий соединений на94155 запросов,p95=7ms. Нулевая потеря соединений не заявляется; клиенту нужен идемпотентный повтор. Полные результаты находятся вdocs/rollout.md.')
head('Повторение результата')
para('README содержит запуск scripts/deploy.sh, smoke-тесты и scripts/load.sh. Чарты и манифесты приложены. Данные прогонов сохранены вCSV/HTML/stdout, качество вJSON, временные рядыHPA вNDJSON. Скриншоты отражают реальные UI и сохранённый stdout, открытый в браузере для съёмки; верхняя панель браузера обрезана. Сами численные результаты не перерисовывались.')
para('Дляproduction потребуются поддерживаемые образы, аутентификация, сетевые ограничения, репликация хранилища и испытания отказов. Облачный вариант задания опционален и здесь не разворачивался.')

page('9. Материалы и источники')
para('Итог: сервис принимает поток, выполняет статистический анализ наGo, хранит общее состояние нескольких реплик и масштабируется поCPU. Фактические результаты и их границы сохранены вместе с исходным кодом. Целевые допуски качества, p95 и доля успешных запросов определены явно, поэтому их можно повторно проверить.')
table(['Материал','Путь в репозитории'],[['Запуск и контракт','README.md'],['Полный код, зависимости','cmd/, internal/, go.mod, go.sum'],['Kubernetes и Helm','k8s/, helm/charts/'],['Проверки и нагрузка','tests/, scripts/'],['Качество, профили, сырые результаты','evidence/'],['Дашборды','dashboards/'],['Матрица и ограничения','docs/acceptance.md'],['Отчёт и презентация','deliverables/']])
link('Репозиторий PulseWindow','https://github.com/OtecSt/pulsewindow')
head('Официальные источники')
link('[1] Kubernetes. Horizontal Pod Autoscaling','https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/')
link('[2] Bitnami. Changes to the public catalog','https://github.com/bitnami/containers/issues/83267')
link('[3] Go. net/http/pprof','https://pkg.go.dev/net/http/pprof')
link('[4] Prometheus. Alerting rules','https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/')
link('Kind. Quick Start','https://kind.sigs.k8s.io/docs/user/quick-start/')
link('NGINX Ingress Controller. Installation with Helm','https://docs.nginx.com/nginx-ingress-controller/install/helm/')
para('Фактические измерения: локальные файлыevidence, декабрь2026. Чарты и значения версий закреплены в проекте. Ссылки описывают механизмы инструментов; они не являются источником результатов данного теста.')
# Apply one type family and ordinary spacing consistently in the final report.
for st in d.styles:
 if st.type==1:
  st.font.name='Times New Roman'
  rf=st.element.get_or_add_rPr().get_or_add_rFonts()
  for key in list(rf.attrib):
   if 'Theme' in key:del rf.attrib[key]
for p in list(d.paragraphs)+[p for t in d.tables for row in t.rows for c in row.cells for p in c.paragraphs]:
 for run in p.runs:
  if not run.text:continue
  run.text=re.sub(r'(?<=[А-Яа-яЁё])(?=[0-9])|(?<=[0-9])(?=[А-Яа-яЁё])',' ',run.text)
  run.text=re.sub(r'(?<=[А-Яа-яЁё])(?=[A-Za-z])|(?<=[A-Za-z])(?=[А-Яа-яЁё])',' ',run.text)
  for label in ('Kubernetes','Alpine','NodePort','UID','request','seed','RPS','CPU','Precision','HTTP','Locust','stabilization','scrape_timeout','timeout','minReplicas','maxReplicas'):
   run.text=re.sub(r'(?<='+label+r')(?=\d)',' ',run.text)
  run.text=re.sub(r'(?<=\d)(?=ms\b|MiB\b|GiB\b|MB\b|s\b)',' ',run.text)
  run.text=re.sub(r'(?<=[A-Za-zА-Яа-яЁё]):(?=[A-Za-zА-Яа-яЁё0-9±])',': ',run.text)
  run.text=re.sub(r',(?=[A-Za-zА-Яа-яЁё])',', ',run.text)
  run.text=run.text.replace('%,','%, ').replace('10CPU','10 CPU').replace('hostlocalhost','host localhost').replace('F5NGINX','F5 NGINX')
  run.text=run.text.replace('σ0','σ 0').replace('CPUσ','CPU σ').replace('RPSσ','RPS σ').replace('σ1','σ 1').replace('σ2','σ 2').replace('делителемN','делителем N')
  run.text=run.text.replace('golang: 1.26','golang:1.26')
  run.font.name='Times New Roman'
  rf=run._r.get_or_add_rPr().get_or_add_rFonts()
  for key in list(rf.attrib):
   if 'Theme' in key:del rf.attrib[key]
d.styles['Subtitle'].font.color.rgb=RGBColor(0,0,0)
d.save(O/'PulseWindow_report.docx')
print(O/'PulseWindow_report.docx')
