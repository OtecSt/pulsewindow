package httpapi

import (
	"testing"
	"time"
)

func TestCacheFreshnessAndInvalidation(t *testing.T) {
	var c localCache
	c.put("old", []byte("stale"), time.Now().Add(-2*time.Second))
	if _, ok := c.get("old"); ok {
		t.Fatal("expired snapshot served")
	}
	c.put("fresh", []byte("ok"), time.Now())
	if raw, ok := c.get("fresh"); !ok || string(raw) != "ok" {
		t.Fatal("fresh snapshot missing")
	}
	c.invalidate("fresh")
	if _, ok := c.get("fresh"); ok {
		t.Fatal("invalidation failed")
	}
	c.entries = map[string]cachedAnalysis{"expired": {raw: []byte("x"), expires: time.Now().Add(-time.Second)}}
	if _, ok := c.get("expired"); ok {
		t.Fatal("expired local entry served")
	}
}
func TestCacheBound(t *testing.T) {
	var c localCache
	for i := 0; i < 2000; i++ {
		c.put(time.Unix(int64(i), 0).String(), []byte("ok"), time.Now())
	}
	if len(c.entries) > 1024 {
		t.Fatal("cache grew beyond limit")
	}
}
