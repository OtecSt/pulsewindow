package stream

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"github.com/redis/go-redis/v9"
	"pulsewindow/internal/analytics"
	"time"
)

var ErrConflict = errors.New("event_id already used with a different payload")
var ErrContention = errors.New("source busy; retry with the same event_id")

type Event struct {
	SourceID  string    `json:"source_id"`
	EventID   string    `json:"event_id"`
	Timestamp time.Time `json:"timestamp"`
	CPU       float64   `json:"cpu"`
	RPS       float64   `json:"rps"`
}
type State struct {
	Version uint64             `json:"version"`
	Window  []analytics.Sample `json:"window"`
}
type Receipt struct {
	Fingerprint string           `json:"fingerprint"`
	Result      analytics.Result `json:"result"`
}
type Outcome struct {
	Result    analytics.Result `json:"result"`
	Duplicate bool             `json:"duplicate"`
}
type Store struct{ Client *redis.Client }

var commit = redis.NewScript(`
local duplicate=redis.call('GET',KEYS[2])
if duplicate then return {2,duplicate} end
local version=redis.call('HGET',KEYS[1],'version') or '0'
if version~=ARGV[1] then return {0,''} end
redis.call('SET',KEYS[2],ARGV[4],'PX',ARGV[5])
local updated=redis.pcall('HSET',KEYS[1],'version',ARGV[2],'data',ARGV[3])
if type(updated)=='table' and updated.err then
 redis.call('DEL',KEYS[2]);return redis.error_reply(updated.err)
end
return {1,''}
`)

func decodeReceipt(raw, fingerprint string) (Outcome, error) {
	var receipt Receipt
	if err := json.Unmarshal([]byte(raw), &receipt); err != nil {
		return Outcome{}, err
	}
	if receipt.Fingerprint != fingerprint {
		return Outcome{}, ErrConflict
	}
	return Outcome{Result: receipt.Result, Duplicate: true}, nil
}
func (s *Store) Apply(ctx context.Context, event Event) (Outcome, error) {
	payload, _ := json.Marshal(event)
	digest := sha256.Sum256(payload)
	fingerprint := hex.EncodeToString(digest[:])
	stateKey := "state:" + event.SourceID
	dedupKey := "event:" + event.SourceID + ":" + event.EventID
	for attempt := 0; attempt < 32; attempt++ {
		if err := ctx.Err(); err != nil {
			return Outcome{}, err
		}
		pipe := s.Client.Pipeline()
		existing := pipe.Get(ctx, dedupKey)
		current := pipe.HGet(ctx, stateKey, "data")
		_, err := pipe.Exec(ctx)
		if err != nil && !errors.Is(err, redis.Nil) {
			return Outcome{}, err
		}
		if raw, err := existing.Result(); err == nil {
			return decodeReceipt(raw, fingerprint)
		} else if !errors.Is(err, redis.Nil) {
			return Outcome{}, err
		}
		var state State
		if raw, err := current.Result(); err == nil {
			if err = json.Unmarshal([]byte(raw), &state); err != nil {
				return Outcome{}, err
			}
		} else if !errors.Is(err, redis.Nil) {
			return Outcome{}, err
		}
		sample := analytics.Sample{CPU: event.CPU, RPS: event.RPS}
		result := analytics.Evaluate(state.Window, sample)
		result.SourceID = event.SourceID
		result.EventID = event.EventID
		result.Version = state.Version + 1
		updated := State{Version: result.Version, Window: analytics.Push(state.Window, sample)}
		stateData, _ := json.Marshal(updated)
		receipt, _ := json.Marshal(Receipt{Fingerprint: fingerprint, Result: result})
		response, err := commit.Run(ctx, s.Client, []string{stateKey, dedupKey}, fmt.Sprint(state.Version), fmt.Sprint(updated.Version), stateData, receipt, 120000).Slice()
		if err != nil {
			return Outcome{}, err
		}
		switch response[0].(int64) {
		case 1:
			return Outcome{Result: result}, nil
		case 2:
			return decodeReceipt(response[1].(string), fingerprint)
		}
	}
	return Outcome{}, ErrContention
}
func (s *Store) Read(ctx context.Context, source string) (State, error) {
	var state State
	raw, err := s.Client.HGet(ctx, "state:"+source, "data").Bytes()
	if err != nil {
		return state, err
	}
	err = json.Unmarshal(raw, &state)
	return state, err
}
