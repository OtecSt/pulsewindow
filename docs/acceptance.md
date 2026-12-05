# Приёмка PulseWindow

Пороги и определения зафиксированы до реализации в исходном плане пользователя. Баллы за отдельные подпункты в ТЗ не распределены, поэтому итоговую оценку определяет проверяющий.

| Требование | Реализация / доказательство |
|---|---|
| Go, goroutines/channels, ≥200–300 строк | 832 строки вместе с тестами; cmd/server, internal/stream/engine.go |
| Rolling window 50, прогноз без утечки | internal/analytics; контрольные примеры и первые 50 warming_up |
| >2σ на Go | analytics.Evaluate; σ=0 отдельно; Lua только CAS |
| Прогноз >70%, FPR<10% | evidence/quality.json, seed20261204, 3×6000 событий; определения допусков в README |
| Общее состояние двух реплик | tests/smoke.py: 100 конкурентных событий и 20 дублей |
| Контейнер<300MB | 8 839 395 байт, evidence/image-size-bytes.txt |
| Kind, NGINX,2 реплики, probes | k8s/app.yaml, kind.yaml; scripts/deploy.sh |
| HPA CPU70%, min2/max5,≥4 ready | evidence/observations.ndjson, kubernetes-load.txt, hpa-events.txt: 5 ready |
| Redis Helm / eviction | helm/charts/redis-22.0.7.tgz; state noeviction и cache allkeys-lru |
| Prometheus, 3 Grafana dashboards | k8s/prometheus-values.yaml, dashboards/, evidence/screenshots |
| Alertmanager>5/min | evidence/alerts.json + скриншот; только локальный receiver, без внешнего канала |
| 500 RPS≈5мин | Окончательная версия:150000 запросов,0 ошибок,p95=20ms,locust CSV/HTML/stdout |
| ≥1000 успешных RPS | Окончательная версия:1049.80,99.986% успешных,p95=5ms,44 закрытия соединения сохранены |
| pprof | evidence/cpu.pprof, pprof-top.txt;20s под нагрузкой |
| Эффект кэша | evidence/cache-benchmark.json:22.43% для фиксированного чтения; cache-wrk/:ухудшение26.83% при насыщении, без универсальной гарантии |
| Чистая установка | evidence/clean-install.txt: PASS после готовности чтения/записи; первый сбой сохранён |
| Отчёт, презентация,10+ скриншотов | deliverables/ и evidence/screenshots/ |

## Ограничения

Локальная одноузловая среда; Redis без реплики, HPA не устраняет SPOF. AOF не равен синхронной фиксации на диск каждого ответа: при аварии возможна потеря последних записей. Дедупликация действует2мин. Кэш допускает устарелость до1с. Источники хранятся без TTL; нужен контроль кардинальности. Нет API-аутентификации, event-time обработки, внешней доставки оповещений и испытаний production-отказоустойчивости. Измеренная доля успешных запросов не доказывает99% месячного uptime. Высокая доля попаданий прогноза при заранее выбранном допуске не означает высокую precision детектора.
