//go:build testhooks

package main

import (
	"os"
	"strings"
)

func init() {
	findPort = func() string {
		b, _ := os.ReadFile(os.Getenv("TB_PORT"))
		return string(b)
	}
	rewrite = func(u string) string { return os.Getenv("TB_FW") + "/" + strings.TrimPrefix(u, "https://") }
}
