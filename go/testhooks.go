//go:build testhooks

package main

import (
	"net"
	"os"
	"strings"
)

func init() {
	findPort = func() string {
		b, _ := os.ReadFile(os.Getenv("TB_PORT"))
		return string(b)
	}
	lanIP = func() net.IP { return net.IPv4(127, 0, 0, 1) }
	rewrite = func(u string) string { return os.Getenv("TB_FW") + "/" + strings.TrimPrefix(u, "https://") }
}
