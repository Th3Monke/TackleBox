package main

import (
	"os"
	"os/exec"
	"path/filepath"
)

func openWindow(u string) {
	data := filepath.Join(os.Getenv("LOCALAPPDATA"), "Tacklebox")
	for _, rel := range []string{`Microsoft\Edge\Application\msedge.exe`, `Google\Chrome\Application\chrome.exe`} {
		for _, env := range []string{"ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"} {
			exe := filepath.Join(os.Getenv(env), rel)
			if _, err := os.Stat(exe); os.Getenv(env) != "" && err == nil {
				if exec.Command(exe, "--app="+u, "--user-data-dir="+data, "--window-size=1120,860", "--no-first-run", "--no-default-browser-check").Start() == nil {
					return
				}
			}
		}
	}
	exec.Command("rundll32", "url.dll,FileProtocolHandler", u).Start()
}
