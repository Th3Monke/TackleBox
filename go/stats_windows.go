package main

import (
	"path/filepath"
	"strings"
	"sync"
	"syscall"
	"unsafe"

	"golang.org/x/sys/windows"
)

var (
	k32      = windows.NewLazySystemDLL("kernel32.dll")
	u32      = windows.NewLazySystemDLL("user32.dll")
	getTimes = k32.NewProc("GetSystemTimes")
	getMem   = k32.NewProc("GlobalMemoryStatusEx")
	getText  = u32.NewProc("GetWindowTextW")
	visible  = u32.NewProc("IsWindowVisible")
	enumWin  = u32.NewProc("EnumWindows")

	statMu              sync.Mutex
	lastIdle, lastTotal uint64
	lastCPU             float64
	found               string
	enumCB              = syscall.NewCallback(onWindow)
)

func usage() (float64, float64) {
	statMu.Lock()
	defer statMu.Unlock()
	var idle, kernel, user windows.Filetime
	r, _, _ := getTimes.Call(uintptr(unsafe.Pointer(&idle)), uintptr(unsafe.Pointer(&kernel)), uintptr(unsafe.Pointer(&user)))
	if r != 0 {
		n := func(f windows.Filetime) uint64 { return uint64(f.HighDateTime)<<32 | uint64(f.LowDateTime) }
		i, t := n(idle), n(kernel)+n(user) // kernel time already includes idle time
		if lastTotal != 0 && t > lastTotal {
			lastCPU = 100 * (1 - float64(i-lastIdle)/float64(t-lastTotal))
		}
		lastIdle, lastTotal = i, t
	}
	var m struct {
		Length, Load uint32
		Rest         [7]uint64
	}
	m.Length = uint32(unsafe.Sizeof(m))
	getMem.Call(uintptr(unsafe.Pointer(&m)))
	return max(0, min(100, lastCPU)), float64(m.Load)
}

func onWindow(h windows.HWND, _ uintptr) uintptr {
	if v, _, _ := visible.Call(uintptr(h)); v == 0 {
		return 1
	}
	var buf [300]uint16
	n, _, _ := getText.Call(uintptr(h), uintptr(unsafe.Pointer(&buf[0])), uintptr(len(buf)))
	if n == 0 {
		return 1
	}
	title := windows.UTF16ToString(buf[:n])
	if strings.Contains(title, " - YouTube") {
		if found == "" {
			found = songTitle(title, "")
		}
		return 1
	}
	if !strings.Contains(title, " - ") {
		return 1
	}
	var pid uint32
	windows.GetWindowThreadProcessId(h, &pid)
	p, err := windows.OpenProcess(windows.PROCESS_QUERY_LIMITED_INFORMATION, false, pid)
	if err != nil {
		return 1
	}
	defer windows.CloseHandle(p)
	var name [windows.MAX_PATH]uint16
	size := uint32(len(name))
	if windows.QueryFullProcessImageName(p, 0, &name[0], &size) == nil && strings.EqualFold(filepath.Base(windows.UTF16ToString(name[:size])), "Spotify.exe") {
		found = songTitle(title, "spotify")
		return 0 // Spotify wins
	}
	return 1
}

// song reads the title of the Spotify window or a YouTube tab. It stays on this PC.
func song() string {
	statMu.Lock()
	defer statMu.Unlock()
	found = ""
	enumWin.Call(enumCB, 0)
	return found
}
