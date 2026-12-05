package main

import (
	"encoding/json"
	"math"
	"math/rand"
	"os"
	"pulsewindow/internal/analytics"
)

type Score struct {
	Name        string  `json:"name"`
	Evaluated   int     `json:"evaluated"`
	CPUHits     int     `json:"cpu_hits"`
	RPSHits     int     `json:"rps_hits"`
	CPUMAE      float64 `json:"cpu_mae"`
	RPSMAE      float64 `json:"rps_mae"`
	Normal      int     `json:"normal"`
	TP          int     `json:"tp"`
	FP          int     `json:"fp"`
	FN          int     `json:"fn"`
	CPUAccuracy float64 `json:"cpu_accuracy"`
	RPSAccuracy float64 `json:"rps_accuracy"`
	FPR         float64 `json:"false_positive_rate"`
	Precision   float64 `json:"precision"`
	Recall      float64 `json:"recall"`
}

func main() {
	rng := rand.New(rand.NewSource(20261204))
	scores := make([]Score, 0, 3)
	for _, name := range []string{"steady", "trend", "regime"} {
		score := Score{Name: name}
		window := []analytics.Sample{}
		for i := 0; i < 6000; i++ {
			cpu, rps := 40.0, 1000.0
			if name == "trend" {
				cpu = 30 + .002*float64(i)
				rps = 1000 + .05*float64(i)
			}
			if name == "regime" && i >= 3000 {
				cpu = 70
				rps = 1800
			}
			cpu += rng.NormFloat64() * 1.5
			rps += rng.NormFloat64() * 24
			anomaly := i >= 50 && i%97 == 0
			if anomaly {
				cpu += 25
				rps += 800
			}
			sample := analytics.Sample{CPU: cpu, RPS: rps}
			out := analytics.Evaluate(window, sample)
			if out.Status == "ready" {
				score.Evaluated++
				ce, re := math.Abs(cpu-out.CPUPrediction), math.Abs(rps-out.RPSPrediction)
				score.CPUMAE += ce
				score.RPSMAE += re
				if ce <= 10 {
					score.CPUHits++
				}
				if re <= math.Max(20, .1*math.Abs(rps)) {
					score.RPSHits++
				}
				detected := out.CPUAnomaly || out.RPSAnomaly
				if anomaly {
					if detected {
						score.TP++
					} else {
						score.FN++
					}
				} else {
					score.Normal++
					if detected {
						score.FP++
					}
				}
			}
			window = analytics.Push(window, sample)
		}
		score.CPUMAE /= float64(score.Evaluated)
		score.RPSMAE /= float64(score.Evaluated)
		score.CPUAccuracy = float64(score.CPUHits) / float64(score.Evaluated)
		score.RPSAccuracy = float64(score.RPSHits) / float64(score.Evaluated)
		score.FPR = float64(score.FP) / float64(score.Normal)
		score.Precision = float64(score.TP) / float64(score.TP+score.FP)
		score.Recall = float64(score.TP) / float64(score.TP+score.FN)
		scores = append(scores, score)
	}
	encoder := json.NewEncoder(os.Stdout)
	encoder.SetIndent("", "  ")
	encoder.Encode(map[string]any{"seed": 20261204, "window": 50, "sigma_threshold": 2, "cpu_tolerance_pp": 10, "rps_relative_tolerance": .1, "rps_absolute_floor": 20, "scores": scores})
	for _, score := range scores {
		if score.CPUAccuracy <= .7 || score.RPSAccuracy <= .7 || score.FPR >= .1 {
			os.Exit(1)
		}
	}
}
