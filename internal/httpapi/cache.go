package httpapi

import (
	"sync"
	"time"
)

type cachedAnalysis struct {
	raw     []byte
	expires time.Time
}

// L1 never extends the original snapshot's one-second freshness budget.
// Entries are immutable; the bounded map limits high-cardinality memory usage.
type localCache struct {
	mu      sync.Mutex
	entries map[string]cachedAnalysis
}

func (c *localCache) get(key string) ([]byte, bool) {
	c.mu.Lock()
	defer c.mu.Unlock()
	value, ok := c.entries[key]
	if !ok {
		return nil, false
	}
	if !time.Now().Before(value.expires) {
		delete(c.entries, key)
		return nil, false
	}
	return value.raw, true
}
func (c *localCache) put(key string, raw []byte, asOf time.Time) {
	expires := asOf.Add(time.Second)
	if !time.Now().Before(expires) {
		return
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	if c.entries == nil || len(c.entries) >= 1024 {
		c.entries = make(map[string]cachedAnalysis)
	}
	c.entries[key] = cachedAnalysis{raw: raw, expires: expires}
}
func (c *localCache) invalidate(key string) { c.mu.Lock(); delete(c.entries, key); c.mu.Unlock() }
