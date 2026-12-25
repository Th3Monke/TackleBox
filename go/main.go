// Tacklebox: a small local helper that finds a Flipper Zero on USB and shows the app window.
package main

import (
	"bytes"
	"context"
	"crypto/rand"
	"crypto/subtle"
	_ "embed"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"net"
	"net/http"
	"net/url"
	"os"
	"strings"
	"sync"
	"time"

	"github.com/coder/websocket"
	"go.bug.st/serial"
	"go.bug.st/serial/enumerator"
)

//go:embed index.html
var page string

//go:embed phone.html
var phonePage string

// The only internet hosts the app may reach.
var hosts = map[string]bool{
	"catalog.flipperzero.one":   true,
	"update.flipperzero.one":    true,
	"up.momentum-fw.dev":        true,
	"api.github.com":            true,
	"raw.githubusercontent.com": true,
}

var rewrite = func(u string) string { return u }

var findPort = func() string {
	ports, err := enumerator.GetDetailedPortsList()
	if err != nil {
		return ""
	}
	any := ""
	for _, p := range ports {
		if p.IsUSB && strings.EqualFold(p.VID, "0483") && strings.EqualFold(p.PID, "5740") {
			if strings.HasPrefix(strings.ToLower(p.SerialNumber), "flip_") {
				return p.Name
			}
			any = p.Name
		}
	}
	return any
}

var (
	mu       sync.Mutex
	active   bool
	lastSeen = time.Now()
)

// session bridges one app window to the USB serial port.
func session(ctx context.Context, c *websocket.Conn) {
	ctx, cancel := context.WithCancel(ctx)
	defer cancel()
	var pm sync.Mutex
	var port serial.Port
	send := func(v map[string]string) {
		b, _ := json.Marshal(v)
		c.Write(ctx, websocket.MessageText, b)
	}
	closePort := func(p serial.Port) {
		pm.Lock()
		was := port != nil && port == p
		if was {
			port = nil
		}
		pm.Unlock()
		if was {
			p.Close()
			send(map[string]string{"t": "closed"})
		}
	}
	phones.setDesk(func(b []byte) { c.Write(ctx, websocket.MessageText, b) })
	defer phones.stop()
	defer func() {
		pm.Lock()
		if port != nil {
			port.Close()
			port = nil
		}
		pm.Unlock()
	}()
	go func() {
		last := ""
		note := func(k, why string) {
			if k != last {
				last = k
				send(map[string]string{"t": k, "why": why})
			}
		}
		for ctx.Err() == nil {
			pm.Lock()
			busy := port != nil
			pm.Unlock()
			if !busy {
				if name := findPort(); name != "" {
					p, err := serial.Open(name, &serial.Mode{BaudRate: 230400})
					if err == nil {
						p.SetDTR(true)
						last = ""
						pm.Lock()
						port = p
						pm.Unlock()
						send(map[string]string{"t": "open", "port": name})
						go func() {
							buf := make([]byte, 16384)
							for {
								n, err := p.Read(buf)
								if n > 0 {
									c.Write(ctx, websocket.MessageBinary, buf[:n])
								}
								if err != nil || n == 0 {
									closePort(p)
									return
								}
							}
						}()
					} else {
						var pe *serial.PortError
						if errors.As(err, &pe) && pe.Code() == serial.PortBusy {
							note("busy", "")
						} else if errors.As(err, &pe) && pe.Code() == serial.PermissionDenied {
							note("denied", err.Error())
						}
					}
				} else {
					last = ""
				}
			}
			select {
			case <-ctx.Done():
			case <-time.After(700 * time.Millisecond):
			}
		}
	}()
	for {
		typ, b, err := c.Read(ctx)
		if err != nil {
			return
		}
		pm.Lock()
		p := port
		pm.Unlock()
		if typ == websocket.MessageBinary {
			if p == nil {
				continue
			}
			for len(b) > 0 {
				n, err := p.Write(b)
				if err != nil {
					closePort(p)
					break
				}
				b = b[n:]
			}
			if len(b) == 0 {
				send(map[string]string{"t": "ack"})
			}
		} else if bytes.HasPrefix(b, []byte(`{"t":"tophone"`)) {
			phones.send(b)
		} else if strings.Contains(string(b), `"reset"`) && p != nil {
			closePort(p)
		} else if strings.Contains(string(b), `"scan"`) && p != nil {
			closePort(p)
		}
	}
}

func main() {
	raw := make([]byte, 24)
	if _, err := rand.Read(raw); err != nil {
		os.Exit(1)
	}
	token := hex.EncodeToString(raw)
	ln, err := net.Listen("tcp", "127.0.0.1:47811")
	if err != nil {
		if ln, err = net.Listen("tcp", "127.0.0.1:0"); err != nil {
			os.Exit(1)
		}
	}
	host := ln.Addr().String()
	web := &http.Client{Timeout: 10 * time.Minute, CheckRedirect: func(r *http.Request, via []*http.Request) error {
		if len(via) > 5 || r.URL.Scheme != "https" || !hosts[r.URL.Host] {
			return errors.New("blocked redirect")
		}
		return nil
	}}
	// Only this window (right address + secret) may talk to the Flipper.
	guard := func(h http.HandlerFunc) http.HandlerFunc {
		return func(w http.ResponseWriter, r *http.Request) {
			if r.Host != host || subtle.ConstantTimeCompare([]byte(r.URL.Query().Get("t")), []byte(token)) != 1 {
				http.Error(w, "Open Tacklebox from its app", http.StatusForbidden)
				return
			}
			w.Header().Set("Referrer-Policy", "no-referrer")
			w.Header().Set("X-Frame-Options", "DENY")
			w.Header().Set("Cache-Control", "no-store")
			h(w, r)
		}
	}
	mux := http.NewServeMux()
	mux.HandleFunc("/", guard(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		io.WriteString(w, strings.Replace(page, "/*TOKEN*/", `window.TB_TOKEN="`+token+`"`, 1))
	}))
	mux.HandleFunc("/net", guard(func(w http.ResponseWriter, r *http.Request) {
		u, err := url.Parse(r.URL.Query().Get("u"))
		post := r.Method == "POST"
		if err != nil || u.Scheme != "https" || !hosts[u.Host] || (post && (u.Host != "catalog.flipperzero.one" || r.Header.Get("Origin") != "http://"+host)) || (!post && r.Method != "GET") {
			http.Error(w, "not allowed", 400)
			return
		}
		var body io.Reader
		if post {
			raw, err := io.ReadAll(io.LimitReader(r.Body, 1<<20))
			if err != nil {
				return
			}
			body = bytes.NewReader(raw)
		}
		req, err := http.NewRequestWithContext(r.Context(), r.Method, rewrite(u.String()), body)
		if err != nil {
			http.Error(w, "bad address", 400)
			return
		}
		req.Header.Set("User-Agent", "Tacklebox/2.0")
		if post {
			req.Header.Set("Content-Type", "application/json")
		}
		res, err := web.Do(req)
		if err != nil {
			http.Error(w, "offline", 502)
			return
		}
		defer res.Body.Close()
		if l := res.Header.Get("Content-Length"); l != "" {
			w.Header().Set("Content-Length", l)
		}
		w.Header().Set("Content-Type", "application/octet-stream")
		w.WriteHeader(res.StatusCode)
		io.Copy(w, res.Body)
	}))
	mux.HandleFunc("/stats", guard(func(w http.ResponseWriter, r *http.Request) {
		cpu, ram := usage()
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(map[string]any{"cpu": cpu, "ram": ram, "song": song()})
	}))
	mux.HandleFunc("/phone", guard(func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "POST" || r.Header.Get("Origin") != "http://"+host {
			http.Error(w, "not allowed", 400)
			return
		}
		u := ""
		phones.stop()
		if r.URL.Query().Get("on") == "1" {
			u = phones.start()
		}
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(map[string]string{"url": u})
	}))
	mux.HandleFunc("/ws", guard(func(w http.ResponseWriter, r *http.Request) {
		c, err := websocket.Accept(w, r, nil) // checks Origin matches Host
		if err != nil {
			return
		}
		c.SetReadLimit(1 << 20)
		mu.Lock()
		if active {
			mu.Unlock()
			c.Close(websocket.StatusPolicyViolation, "already open")
			return
		}
		active = true
		mu.Unlock()
		session(r.Context(), c)
		mu.Lock()
		active = false
		lastSeen = time.Now()
		mu.Unlock()
		c.CloseNow()
	}))
	go http.Serve(ln, mux)
	// The desktop window starts this program, reads the address, and closes our input when it quits.
	os.Stdout.WriteString("http://" + host + "/?t=" + token + "\n")
	go func() {
		io.Copy(io.Discard, os.Stdin)
		os.Exit(0)
	}()
	// Quit shortly after the window closes; give the first launch longer.
	started := false
	for {
		time.Sleep(500 * time.Millisecond)
		mu.Lock()
		if active {
			started = true
		}
		idle := !active && ((started && time.Since(lastSeen) > 5*time.Second) || time.Since(lastSeen) > 90*time.Second)
		mu.Unlock()
		if idle {
			return
		}
	}
}
