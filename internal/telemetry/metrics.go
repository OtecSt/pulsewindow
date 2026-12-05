package telemetry

import (
	"github.com/prometheus/client_golang/prometheus"
	"github.com/prometheus/client_golang/prometheus/promhttp"
	"net/http"
	"pulsewindow/internal/stream"
	"strconv"
	"time"
)

type Metrics struct {
	Registry                                   *prometheus.Registry
	Requests                                   *prometheus.CounterVec
	Latency                                    *prometheus.HistogramVec
	Processed, Anomalies, Duplicates, Failures prometheus.Counter
	Queue                                      prometheus.Gauge
	Cache                                      *prometheus.CounterVec
}

func New() *Metrics {
	m := &Metrics{Registry: prometheus.NewRegistry(), Requests: prometheus.NewCounterVec(prometheus.CounterOpts{Name: "pulse_http_requests_total", Help: "Completed requests."}, []string{"route", "status"}), Latency: prometheus.NewHistogramVec(prometheus.HistogramOpts{Name: "pulse_http_duration_seconds", Help: "HTTP latency.", Buckets: []float64{.001, .002, .005, .01, .025, .05, .1, .25, .5, 1, 2}}, []string{"route"}), Processed: prometheus.NewCounter(prometheus.CounterOpts{Name: "pulse_events_processed_total", Help: "New events atomically committed."}), Anomalies: prometheus.NewCounter(prometheus.CounterOpts{Name: "pulse_anomaly_events_total", Help: "Committed events anomalous in CPU or RPS."}), Duplicates: prometheus.NewCounter(prometheus.CounterOpts{Name: "pulse_duplicates_total", Help: "Duplicate events returned without updating state."}), Failures: prometheus.NewCounter(prometheus.CounterOpts{Name: "pulse_worker_errors_total", Help: "Failed worker tasks."}), Queue: prometheus.NewGauge(prometheus.GaugeOpts{Name: "pulse_queue_depth", Help: "Queued worker tasks."}), Cache: prometheus.NewCounterVec(prometheus.CounterOpts{Name: "pulse_cache_requests_total", Help: "Analysis cache outcomes."}, []string{"result"})}
	m.Registry.MustRegister(m.Requests, m.Latency, m.Processed, m.Anomalies, m.Duplicates, m.Failures, m.Queue, m.Cache, prometheus.NewGoCollector(), prometheus.NewProcessCollector(prometheus.ProcessCollectorOpts{}))
	return m
}
func (m *Metrics) Observe(out stream.Outcome, err error) {
	if err != nil {
		m.Failures.Inc()
		return
	}
	if out.Duplicate {
		m.Duplicates.Inc()
		return
	}
	m.Processed.Inc()
	if out.Result.CPUAnomaly || out.Result.RPSAnomaly {
		m.Anomalies.Inc()
	}
}

type response struct {
	http.ResponseWriter
	code int
}

func (w *response) WriteHeader(code int) {
	if w.code == 0 {
		w.code = code
		w.ResponseWriter.WriteHeader(code)
	}
}
func (w *response) Write(b []byte) (int, error) {
	if w.code == 0 {
		w.WriteHeader(200)
	}
	return w.ResponseWriter.Write(b)
}
func (m *Metrics) Wrap(route string, next http.HandlerFunc) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		start := time.Now()
		rw := &response{ResponseWriter: w}
		next(rw, r)
		if rw.code == 0 {
			rw.code = 200
		}
		m.Requests.WithLabelValues(route, strconv.Itoa(rw.code)).Inc()
		m.Latency.WithLabelValues(route).Observe(time.Since(start).Seconds())
	}
}
func (m *Metrics) Handler() http.Handler {
	return promhttp.HandlerFor(m.Registry, promhttp.HandlerOpts{})
}
