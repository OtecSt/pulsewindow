package stream

import (
	"context"
	"sync/atomic"
	"testing"
)

type fake struct{ count atomic.Int64 }

func (f *fake) Apply(ctx context.Context, e Event) (Outcome, error) {
	if err := ctx.Err(); err != nil {
		return Outcome{}, err
	}
	f.count.Add(1)
	return Outcome{}, nil
}
func TestWorkersDrain(t *testing.T) {
	f := &fake{}
	engine := NewEngine(f, 2, 10, func(Outcome, error) {}, func(float64) {})
	for i := 0; i < 50; i++ {
		if _, err := engine.Submit(context.Background(), Event{}); err != nil {
			t.Fatal(err)
		}
	}
	engine.Close()
	if f.count.Load() != 50 {
		t.Fatal("lost acknowledged tasks")
	}
}

type blocked struct {
	release chan struct{}
	entered chan struct{}
}

func (b *blocked) Apply(ctx context.Context, e Event) (Outcome, error) {
	select {
	case b.entered <- struct{}{}:
	default:
	}
	<-b.release
	return Outcome{}, nil
}
func TestQueueOverflow(t *testing.T) {
	b := &blocked{release: make(chan struct{}), entered: make(chan struct{}, 1)}
	e := NewEngine(b, 1, 1, func(Outcome, error) {}, func(float64) {})
	done := make(chan struct{})
	go func() { e.Submit(context.Background(), Event{}); close(done) }()
	<-b.entered
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	e.Submit(ctx, Event{})
	if _, err := e.Submit(context.Background(), Event{}); err != ErrQueueFull {
		t.Fatalf("expected queue full, got %v", err)
	}
	close(b.release)
	<-done
	e.Close()
}
