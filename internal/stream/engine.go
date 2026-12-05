package stream

import (
	"context"
	"errors"
	"sync"
)

var ErrQueueFull = errors.New("worker queue is full")

type Processor interface {
	Apply(context.Context, Event) (Outcome, error)
}
type reply struct {
	out Outcome
	err error
}
type job struct {
	ctx   context.Context
	event Event
	done  chan reply
}
type Engine struct {
	queue     chan job
	wg        sync.WaitGroup
	processor Processor
	observe   func(Outcome, error)
	depth     func(float64)
}

func NewEngine(p Processor, workers, capacity int, observe func(Outcome, error), depth func(float64)) *Engine {
	e := &Engine{queue: make(chan job, capacity), processor: p, observe: observe, depth: depth}
	for i := 0; i < workers; i++ {
		e.wg.Add(1)
		go func() {
			defer e.wg.Done()
			for j := range e.queue {
				e.depth(-1)
				out, err := e.processor.Apply(j.ctx, j.event)
				e.observe(out, err)
				j.done <- reply{out: out, err: err}
			}
		}()
	}
	return e
}
func (e *Engine) Submit(ctx context.Context, event Event) (Outcome, error) {
	j := job{ctx: ctx, event: event, done: make(chan reply, 1)}
	e.depth(1)
	select {
	case e.queue <- j:
	default:
		e.depth(-1)
		return Outcome{}, ErrQueueFull
	}
	select {
	case result := <-j.done:
		return result.out, result.err
	case <-ctx.Done():
		return Outcome{}, ctx.Err()
	}
}
func (e *Engine) Close() { close(e.queue); e.wg.Wait() }
