package main

import (
	"context"
	"crypto/rand"
	"crypto/subtle"
	"encoding/hex"
	"encoding/json"
	"io"
	"net"
	"net/http"
	"sync"
	"time"

	"github.com/coder/websocket"
)

// phoneHub lets phones on the same network control the Flipper. It is off until the
// person turns it on, and each time it gets a new secret link.
type phoneHub struct {
	mu    sync.Mutex
	desk  func([]byte)
	srv   *http.Server
	conns map[*websocket.Conn]chan []byte
}

var phones = &phoneHub{conns: map[*websocket.Conn]chan []byte{}}

func (h *phoneHub) setDesk(f func([]byte)) { h.mu.Lock(); h.desk = f; h.mu.Unlock() }

func (h *phoneHub) toDesk(m []byte) {
	h.mu.Lock()
	f := h.desk
	h.mu.Unlock()
	if f != nil {
		b, err := json.Marshal(map[string]any{"t": "phone", "m": json.RawMessage(m)})
		if err == nil {
			f(b)
		}
	}
}

// send passes a message to every phone, dropping it for phones that are too slow.
func (h *phoneHub) send(b []byte) {
	var v struct {
		M json.RawMessage `json:"m"`
	}
	if json.Unmarshal(b, &v) != nil {
		return
	}
	h.mu.Lock()
	defer h.mu.Unlock()
	for _, ch := range h.conns {
		select {
		case ch <- v.M:
		default:
		}
	}
}

func (h *phoneHub) stop() {
	h.mu.Lock()
	s := h.srv
	h.srv = nil
	for c := range h.conns {
		go c.CloseNow()
	}
	h.mu.Unlock()
	if s != nil {
		s.Close()
	}
}

func (h *phoneHub) count() {
	h.mu.Lock()
	n := len(h.conns)
	h.mu.Unlock()
	b, _ := json.Marshal(map[string]int{"hello": n})
	h.toDesk(b)
}

// lanIP picks the address other devices on this network can reach. No data is sent.
var lanIP = func() net.IP {
	u, err := net.Dial("udp", "8.8.8.8:80")
	if err != nil {
		return nil
	}
	defer u.Close()
	if ip := u.LocalAddr().(*net.UDPAddr).IP; ip.IsPrivate() {
		return ip
	}
	return nil
}

func (h *phoneHub) start() string {
	ip := lanIP()
	if ip == nil {
		return ""
	}
	ln, err := net.Listen("tcp", net.JoinHostPort(ip.String(), "47812"))
	if err != nil {
		if ln, err = net.Listen("tcp", net.JoinHostPort(ip.String(), "0")); err != nil {
			return ""
		}
	}
	raw := make([]byte, 16)
	if _, err := rand.Read(raw); err != nil {
		ln.Close()
		return ""
	}
	key, host := hex.EncodeToString(raw), ln.Addr().String()
	ok := func(r *http.Request) bool {
		return r.Host == host && subtle.ConstantTimeCompare([]byte(r.URL.Query().Get("k")), []byte(key)) == 1
	}
	mux := http.NewServeMux()
	mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		if !ok(r) {
			http.Error(w, "Scan the QR code in Tacklebox again", http.StatusForbidden)
			return
		}
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		w.Header().Set("Cache-Control", "no-store")
		w.Header().Set("Referrer-Policy", "no-referrer")
		io.WriteString(w, phonePage)
	})
	mux.HandleFunc("/p", func(w http.ResponseWriter, r *http.Request) {
		h.mu.Lock()
		full := len(h.conns) >= 4
		h.mu.Unlock()
		if !ok(r) || full {
			http.Error(w, "no", http.StatusForbidden)
			return
		}
		c, err := websocket.Accept(w, r, nil)
		if err != nil {
			return
		}
		c.SetReadLimit(512)
		ctx, cancel := context.WithCancel(context.Background())
		ch := make(chan []byte, 8)
		h.mu.Lock()
		h.conns[c] = ch
		h.mu.Unlock()
		defer func() {
			cancel()
			h.mu.Lock()
			delete(h.conns, c)
			h.mu.Unlock()
			c.CloseNow()
			h.count()
		}()
		go func() {
			for {
				select {
				case <-ctx.Done():
					return
				case b := <-ch:
					wc, done := context.WithTimeout(ctx, 5*time.Second)
					err := c.Write(wc, websocket.MessageText, b)
					done()
					if err != nil {
						c.CloseNow()
						return
					}
				}
			}
		}()
		h.count()
		for {
			_, b, err := c.Read(ctx)
			if err != nil {
				return
			}
			var m struct {
				K *int  `json:"k,omitempty"`
				H int   `json:"h,omitempty"`
				X int64 `json:"x,omitempty"`
			}
			if json.Unmarshal(b, &m) == nil { // only button presses and macros get through
				out, _ := json.Marshal(m)
				h.toDesk(out)
			}
		}
	})
	s := &http.Server{Handler: mux, ReadHeaderTimeout: 5 * time.Second}
	h.mu.Lock()
	h.srv = s
	h.mu.Unlock()
	go s.Serve(ln)
	return "http://" + host + "/?k=" + key
}
