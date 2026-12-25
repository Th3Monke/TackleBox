package main

import (
	"regexp"
	"strings"
)

var tabCount = regexp.MustCompile(`^\(\d+\+?\) `)

func songTitle(title, app string) string {
	if app == "spotify" {
		return title
	}
	if i := strings.LastIndex(title, " - YouTube"); i > 0 {
		return tabCount.ReplaceAllString(title[:i], "")
	}
	return ""
}
