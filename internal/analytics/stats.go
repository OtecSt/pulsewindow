package analytics

import "math"

const WindowSize = 50

type Sample struct {
	CPU float64 `json:"cpu"`
	RPS float64 `json:"rps"`
}
type Statistics struct {
	Mean  float64 `json:"mean"`
	Sigma float64 `json:"sigma"`
}
type Result struct {
	SourceID      string  `json:"source_id"`
	EventID       string  `json:"event_id"`
	Version       uint64  `json:"version"`
	Status        string  `json:"status"`
	WindowCount   int     `json:"window_count"`
	CPUPrediction float64 `json:"cpu_prediction"`
	RPSPrediction float64 `json:"rps_prediction"`
	CPUZ          float64 `json:"cpu_z"`
	RPSZ          float64 `json:"rps_z"`
	CPUAnomaly    bool    `json:"cpu_anomaly"`
	RPSAnomaly    bool    `json:"rps_anomaly"`
}

func Stats(values []float64) Statistics {
	if len(values) == 0 {
		return Statistics{}
	}
	var mean, m2 float64
	for i, x := range values {
		delta := x - mean
		mean += delta / float64(i+1)
		m2 += delta * (x - mean)
	}
	return Statistics{Mean: mean, Sigma: math.Sqrt(math.Max(0, m2/float64(len(values))))}
}
func WindowStats(window []Sample) (Statistics, Statistics) {
	cpu := make([]float64, len(window))
	rps := make([]float64, len(window))
	for i, s := range window {
		cpu[i] = s.CPU
		rps[i] = s.RPS
	}
	return Stats(cpu), Stats(rps)
}
func deviation(x float64, s Statistics) (float64, bool) {
	if s.Sigma <= 1e-9 {
		if math.Abs(x-s.Mean) <= 1e-9 {
			return 0, false
		}
		// JSON cannot represent infinity; the boolean marks a deviation from a constant stream.
		return 0, true
	}
	z := (x - s.Mean) / s.Sigma
	return z, math.Abs(z) > 2
}
func Evaluate(window []Sample, next Sample) Result {
	result := Result{WindowCount: len(window), Status: "warming_up"}
	cpu, rps := WindowStats(window)
	result.CPUPrediction = cpu.Mean
	result.RPSPrediction = rps.Mean
	if len(window) < WindowSize {
		return result
	}
	result.Status = "ready"
	result.CPUZ, result.CPUAnomaly = deviation(next.CPU, cpu)
	result.RPSZ, result.RPSAnomaly = deviation(next.RPS, rps)
	return result
}
func Push(window []Sample, next Sample) []Sample {
	out := make([]Sample, 0, WindowSize)
	if len(window) >= WindowSize {
		window = window[len(window)-WindowSize+1:]
	}
	out = append(out, window...)
	return append(out, next)
}
