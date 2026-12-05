# Источники и закреплённые версии

- Go: https://pkg.go.dev/net/http/pprof — GET profile?seconds=N, профиль CPU; в проекте toolchain1.26.11.
- Kind: https://kind.sigs.k8s.io/docs/user/quick-start/ — локальный кластер, загрузка образов. Kind0.33.0, node1.37.0 закреплён digest в kind.yaml.
- HPA: https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/ — CPU utilization относительно request; metrics-server.
- NGINX: https://docs.nginx.com/nginx-ingress-controller/install/helm/ — F5 community NGINX controller, chart2.9.1.
- Bitnami: https://github.com/bitnami/containers/issues/83267 — перенос каталога, legacy images. Redis chart22.0.7/image8.2.1-debian-12-r0, учебный стенд.
- Prometheus: https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/ — правила и состояния firing. Chart31.0.2.
- Grafana: chart10.5.15, приложение12.3.1; provisioning в k8s/grafana-values.yaml.
- Locust2.48.0: фиксированный контейнер и сырые CSV/HTML в evidence.

Это источники описания инструментов. Числа производительности получены локально и подтверждаются исходными результатами, а не документацией поставщиков.
