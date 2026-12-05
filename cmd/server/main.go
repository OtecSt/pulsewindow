package main

import (
	"context"
	"errors"
	"github.com/redis/go-redis/v9"
	"log/slog"
	"net/http"
	"net/http/pprof"
	"os"
	"os/signal"
	"pulsewindow/internal/httpapi"
	"pulsewindow/internal/stream"
	"pulsewindow/internal/telemetry"
	"syscall"
	"time"
)

func env(key, fallback string) string {
	if value := os.Getenv(key); value != "" {
		return value
	}
	return fallback
}
func main() {
	state := redis.NewClient(&redis.Options{Addr: env("STATE_REDIS_ADDR", "state-redis-master:6379"), Password: os.Getenv("REDIS_PASSWORD"), PoolSize: 32, DialTimeout: time.Second, ReadTimeout: time.Second, WriteTimeout: time.Second})
	cache := redis.NewClient(&redis.Options{Addr: env("CACHE_REDIS_ADDR", "cache-redis-master:6379"), Password: os.Getenv("REDIS_PASSWORD"), PoolSize: 32, DialTimeout: time.Second, ReadTimeout: time.Second, WriteTimeout: time.Second})
	defer state.Close()
	defer cache.Close()
	m := telemetry.New()
	store := &stream.Store{Client: state}
	engine := stream.NewEngine(store, 8, 1024, m.Observe, m.Queue.Add)
	api := &httpapi.API{Engine: engine, Store: store, Cache: cache, Metrics: m}
	server := &http.Server{Addr: ":8080", Handler: api.Handler(), ReadHeaderTimeout: 5 * time.Second, ReadTimeout: 5 * time.Second, WriteTimeout: 5 * time.Second, IdleTimeout: 60 * time.Second, MaxHeaderBytes: 16384}
	debug := http.NewServeMux()
	debug.HandleFunc("/debug/pprof/", pprof.Index)
	debug.HandleFunc("/debug/pprof/profile", pprof.Profile)
	debug.HandleFunc("/debug/pprof/heap", pprof.Handler("heap").ServeHTTP)
	debugServer := &http.Server{Addr: ":6060", Handler: debug, ReadHeaderTimeout: 5 * time.Second}
	stopped := make(chan os.Signal, 1)
	signal.Notify(stopped, syscall.SIGTERM, syscall.SIGINT)
	defer signal.Stop(stopped)
	go func() {
		if err := debugServer.ListenAndServe(); err != nil && !errors.Is(err, http.ErrServerClosed) {
			slog.Error("debug listener", "error", err)
		}
	}()
	go func() {
		if err := server.ListenAndServe(); err != nil && !errors.Is(err, http.ErrServerClosed) {
			slog.Error("HTTP listener", "error", err)
			stopped <- syscall.SIGTERM
		}
	}()
	slog.Info("PulseWindow ready", "window", 50, "threshold", 2)
	<-stopped
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	if err := server.Shutdown(ctx); err != nil {
		server.Close()
	}
	debugServer.Shutdown(ctx)
	engine.Close()
}
