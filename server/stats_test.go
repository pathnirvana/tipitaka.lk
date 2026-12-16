package main

import (
	"io"
	"net/http"
	"net/http/httptest"
	"path/filepath"
	"strings"
	"testing"
)

func TestCountry(t *testing.T) {
	s := &stats{}
	for _, c := range []struct{ remote, header, want string }{
		{"127.0.0.1:4000", "LK", "LK"}, {"127.0.0.1:4000", "th", "TH"}, {"127.0.0.1:4000", "XX", ""}, {"127.0.0.1:4000", "T1", ""},
		{"127.0.0.1:4000", "", ""}, {"127.0.0.1:4000", "LKA", ""},
		{"203.0.113.5:4000", "LK", ""}, // not through nginx: the header is anybody's
	} {
		r := httptest.NewRequest("GET", "/", nil)
		r.RemoteAddr = c.remote
		if c.header != "" {
			r.Header.Set("CF-IPCountry", c.header)
		}
		if got := s.country(r); got != c.want {
			t.Errorf("%s %q: %q, want %q", c.remote, c.header, got, c.want)
		}
	}
}

func TestStats(t *testing.T) {
	dir := t.TempDir()
	app := newTestApp(t, "../e2e/fixtures")
	if err := app.stats.start(filepath.Join(dir, "metrics.db"), "secret"); err != nil {
		t.Fatal(err)
	}
	h := app.Handler()
	const browser = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/141.0 Safari/537.36"
	do := func(method, url, ua, body string) (*http.Response, string) {
		req := httptest.NewRequest(method, url, strings.NewReader(body))
		req.RemoteAddr = "127.0.0.1:5000"
		req.Header.Set("CF-IPCountry", "LK")
		req.Header.Set("User-Agent", ua)
		rec := httptest.NewRecorder()
		h.ServeHTTP(rec, req)
		b, _ := io.ReadAll(rec.Result().Body)
		return rec.Result(), string(b)
	}

	visit := `{"visit":{"new":true,"day":true,"week":true,"month":true,"os":"android","form":"phone"},
		"pages":{"Home":3,"fts":1,"nonsense":5},"terms":[["fts","  ධම්ම   චක්ක "],["title","metta"],["bogus","x"]],
		"ops":{"text.entries":2,"lookup":1,"meta":4,"meta.info":3,"drop_table":1},"features":{"audio":2,"scan":1,"hack":9},"words":["ධම්මො"]}`
	if res, _ := do("POST", "/api/beacon", browser, visit); res.StatusCode != 204 {
		t.Fatal(res.StatusCode)
	}
	do("POST", "/api/beacon", browser, `{"visit":{"new":false,"day":true,"week":false,"month":false,"os":"plan9","form":"car"}}`)
	do("POST", "/api/beacon", "Googlebot/2.1", visit)     // a crawler api request, not a visit
	do("GET", "/api/q/tree.node?key=dn-1-1", browser, "") // people's requests come in the beacons
	do("GET", "/api/q/tree.node?key=dn-1-1", "Googlebot/2.1", "")
	do("GET", "/dn-1-1", "Googlebot/2.1", "")
	do("GET", "/sitemap.xml", "bingbot/2.0", "")
	app.stats.save()

	counts := map[string]int64{}
	rows, err := app.stats.db.Query(`SELECT metric, value, country, n FROM counts`)
	if err != nil {
		t.Fatal(err)
	}
	for rows.Next() {
		var m, v, c string
		var n int64
		rows.Scan(&m, &v, &c, &n)
		counts[m+"|"+v+"|"+c] = n
	}
	rows.Close()
	for k, want := range map[string]int64{
		"visit|new|LK": 1, "visit|returning|LK": 1, "users|day|LK": 2, "users|week|LK": 1, "users|month|LK": 1,
		"os:day|android|": 1, "os:week|android|": 1, "os:month|android|": 1, "os:day|other|": 1, "form:day|phone|": 1, "form:week|phone|": 1,
		"page|Home|LK": 3, "page|fts|LK": 1, "search|fts|LK": 1, "search|title|LK": 1,
		"term:fts|ධම්ම චක්ක|": 1, "term:title|metta|": 1, "api|text.entries|LK": 2, "api|lookup|LK": 1, "term:lookup|ධම්මො|": 1,
		"feature|audio|LK": 2, "feature|scan|LK": 1, "crawler|api|": 2, "crawler|page|": 1, "crawler|sitemap|": 1,
	} {
		if counts[k] != want {
			t.Errorf("%s: %d, want %d", k, counts[k], want)
		}
	}
	for k := range counts {
		if strings.Contains(k, "nonsense") || strings.Contains(k, "bogus") || strings.Contains(k, "meta") || strings.Contains(k, "drop_table") ||
			strings.Contains(k, "hack") || strings.Contains(k, "plan9") || strings.Contains(k, "car") {
			t.Errorf("only the known pages, searches, features and devices are counted: %s", k)
		}
	}

	if res, _ := do("GET", "/stats", browser, ""); res.StatusCode != 401 {
		t.Fatalf("stats without the password: %d", res.StatusCode)
	}
	req := httptest.NewRequest("GET", "/stats?by=month", nil)
	req.SetBasicAuth("me", "secret")
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	page := rec.Body.String()
	for _, want := range []string{"unique visitors", "🇱🇰 LK", "ධම්ම චක්ක", "ධම්මො", "texts", "full text search", "Devices", "Android", "phone", "recitation played"} {
		if rec.Code != 200 || !strings.Contains(page, want) {
			t.Errorf("stats page: %d, no %q", rec.Code, want)
		}
	}
}
