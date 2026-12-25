//go:build testhooks

package main

import "os"

func init() {
	findPort = func() string {
		b, _ := os.ReadFile(os.Getenv("TB_PORT"))
		return string(b)
	}
	sources["momentum"] = os.Getenv("TB_FW") + "/momentum.json"
	sources["official"] = os.Getenv("TB_FW") + "/official.json"
}
