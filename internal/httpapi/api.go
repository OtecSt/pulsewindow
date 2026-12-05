package httpapi

import (
	"context"
	"encoding/json"
	"errors"
	"github.com/redis/go-redis/v9"
	"io"
	"net/http"
	"pulsewindow/internal/analytics"
	"pulsewindow/internal/stream"
	"pulsewindow/internal/telemetry"
	"regexp"
	"time"
)

var identifier = regexp.MustCompile(`^[a-zA-Z0-9_-]{1,64}$`)

type API struct {
	Engine  *stream.Engine
	Store   *stream.Store
	Cache   *redis.Client
	Metrics *telemetry.Metrics
	local   localCache
}

func send(w http.ResponseWriter, status int, value any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	json.NewEncoder(w).Encode(value)
}
func failure(w http.ResponseWriter, status int, message string) {
	send(w, status, map[string]string{"error": message})
}
func (a *API) Ingest(w http.ResponseWriter, r *http.Request) {
	r.Body = http.MaxBytesReader(w, r.Body, 4096)
	defer r.Body.Close()
	var event stream.Event
	decoder := json.NewDecoder(r.Body)
	decoder.DisallowUnknownFields()
	if err := decoder.Decode(&event); err != nil {
		failure(w, 400, "invalid JSON or body larger than 4 KiB")
		return
	}
	if err := decoder.Decode(&struct{}{}); err != io.EOF {
		failure(w, 400, "expected a single JSON object")
		return
	}
	if !identifier.MatchString(event.SourceID) || !identifier.MatchString(event.EventID) || event.Timestamp.IsZero() || event.CPU < 0 || event.CPU > 100 || event.RPS < 0 || event.RPS > 1e9 {
		failure(w, 400, "invalid source_id, event_id, timestamp, CPU or RPS")
		return
	}
	ctx, cancel := context.WithTimeout(r.Context(), 2*time.Second)
	defer cancel()
	out, err := a.Engine.Submit(ctx, event)
	if errors.Is(err, stream.ErrConflict) {
		failure(w, 409, err.Error())
		return
	}
	if err != nil {
		w.Header().Set("Retry-After", "1")
		failure(w, 503, "processing unavailable; retry the same event_id")
		return
	}
	// Cache freshness is bounded by its one-second TTL if this best-effort invalidation fails.
	if !out.Duplicate {
		a.local.invalidate("analysis:" + event.SourceID)
		invalidate, stop := context.WithTimeout(context.Background(), 100*time.Millisecond)
		a.Cache.Del(invalidate, "analysis:"+event.SourceID)
		stop()
	}
	send(w, 200, out)
}

type Analysis struct {
	SourceID    string               `json:"source_id"`
	Version     uint64               `json:"version"`
	WindowCount int                  `json:"window_count"`
	CPU         analytics.Statistics `json:"cpu"`
	RPS         analytics.Statistics `json:"rps"`
	AsOf        time.Time            `json:"as_of"`
}

func (a *API) Analyze(w http.ResponseWriter, r *http.Request) {
	source := r.URL.Query().Get("source_id")
	if !identifier.MatchString(source) {
		failure(w, 400, "invalid source_id")
		return
	}
	ctx, cancel := context.WithTimeout(r.Context(), 2*time.Second)
	defer cancel()
	key := "analysis:" + source
	enabled := r.URL.Query().Get("cache") != "off"
	if enabled {
		if raw, ok := a.local.get(key); ok {
			a.Metrics.Cache.WithLabelValues("local_hit").Inc()
			w.Header().Set("Content-Type", "application/json")
			w.Header().Set("X-Cache", "L1-HIT")
			w.Write(raw)
			return
		}
		if raw, err := a.Cache.Get(ctx, key).Bytes(); err == nil {
			a.Metrics.Cache.WithLabelValues("hit").Inc()
			var snapshot Analysis
			if json.Unmarshal(raw, &snapshot) == nil {
				a.local.put(key, raw, snapshot.AsOf)
			}
			w.Header().Set("Content-Type", "application/json")
			w.Header().Set("X-Cache", "HIT")
			w.Write(raw)
			return
		}
		a.Metrics.Cache.WithLabelValues("miss").Inc()
	} else {
		a.Metrics.Cache.WithLabelValues("bypass").Inc()
	}
	state, err := a.Store.Read(ctx, source)
	if errors.Is(err, redis.Nil) {
		failure(w, 404, "source not found")
		return
	}
	if err != nil {
		failure(w, 503, "state storage unavailable")
		return
	}
	cpu, rps := analytics.WindowStats(state.Window)
	out := Analysis{SourceID: source, Version: state.Version, WindowCount: len(state.Window), CPU: cpu, RPS: rps, AsOf: time.Now().UTC()}
	raw, _ := json.Marshal(out)
	if enabled {
		a.Cache.Set(ctx, key, raw, time.Second)
		a.local.put(key, raw, out.AsOf)
	}
	w.Header().Set("Content-Type", "application/json")
	w.Header().Set("X-Cache", "MISS")
	w.Write(raw)
}
func (a *API) Ready(w http.ResponseWriter, r *http.Request) {
	ctx, cancel := context.WithTimeout(r.Context(), time.Second)
	defer cancel()
	if a.Store.Client.Ping(ctx).Err() != nil {
		failure(w, 503, "state storage unavailable")
		return
	}
	send(w, 200, map[string]string{"status": "ready"})
}
func (a *API) Handler() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("POST /events", a.Metrics.Wrap("/events", a.Ingest))
	mux.HandleFunc("GET /analyze", a.Metrics.Wrap("/analyze", a.Analyze))
	mux.Handle("GET /metrics", a.Metrics.Handler())
	mux.HandleFunc("GET /readyz", a.Ready)
	mux.HandleFunc("GET /healthz", func(w http.ResponseWriter, r *http.Request) { send(w, 200, map[string]string{"status": "ok"}) })
	return mux
}
