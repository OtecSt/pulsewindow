package analytics

import (
	"math"
	"testing"
)

func TestPreviousFiftyAndPush(t *testing.T) {
	window := make([]Sample, 50)
	for i := range window {
		window[i] = Sample{CPU: float64(i + 1), RPS: float64(i+1) * 10}
	}
	result := Evaluate(window, Sample{CPU: 100, RPS: 1000})
	if result.Status != "ready" || result.WindowCount != 50 || result.CPUPrediction != 25.5 || !result.CPUAnomaly {
		t.Fatalf("unexpected result: %+v", result)
	}
	next := Push(window, Sample{CPU: 100, RPS: 1000})
	if len(next) != 50 || next[0].CPU != 2 || next[49].CPU != 100 || window[49].CPU != 50 {
		t.Fatal("wrong window or mutated original")
	}
	if math.Abs(Stats([]float64{1, 2, 3}).Sigma-math.Sqrt(2.0/3)) > 1e-10 {
		t.Fatal("population variance")
	}
}
func TestWarmupAndConstantStream(t *testing.T) {
	if Evaluate(make([]Sample, 49), Sample{CPU: 100}).Status != "warming_up" {
		t.Fatal("warmup must cover first 50 events")
	}
	window := make([]Sample, 50)
	for i := range window {
		window[i] = Sample{CPU: 42, RPS: 1000}
	}
	if Evaluate(window, Sample{CPU: 42, RPS: 1000}).CPUAnomaly {
		t.Fatal("constant value is normal")
	}
	result := Evaluate(window, Sample{CPU: 43, RPS: 1000})
	if !result.CPUAnomaly || math.IsNaN(result.CPUZ) || math.IsInf(result.CPUZ, 0) {
		t.Fatal("zero variance handling")
	}
}
