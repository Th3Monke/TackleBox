//go:build !windows

package main

import (
	"fmt"
	"os"
	"strings"
)

var li, lt float64

func usage() (float64, float64) {
	b, _ := os.ReadFile("/proc/stat")
	var u, n, s, i, w float64
	fmt.Sscanf(string(b), "cpu %f %f %f %f %f", &u, &n, &s, &i, &w)
	t, id, cpu := u+n+s+i+w, i+w, 0.0
	if lt > 0 && t > lt {
		cpu = 100 * (1 - (id-li)/(t-lt))
	}
	li, lt = id, t
	b, _ = os.ReadFile("/proc/meminfo")
	var tot, av float64
	for _, l := range strings.Split(string(b), "\n") {
		fmt.Sscanf(l, "MemTotal: %f", &tot)
		fmt.Sscanf(l, "MemAvailable: %f", &av)
	}
	if tot == 0 {
		return cpu, 0
	}
	return cpu, 100 * (1 - av/tot)
}

func song() string { return "" }
