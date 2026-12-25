# Tacklebox

**The easy all-in-one desktop app for Flipper Zero.** Plug in, drop files, update firmware, back everything up.

![Tacklebox home screen](docs/home.png)

## What it does

- **Import:** drop in files or folders and they go to the right place on your Flipper
- **Files:** browse, save, rename and delete
- **Firmware:** install Momentum or the official firmware in one click. Downloads are checked before anything is installed
- **Backup:** save your files to a .zip and restore what's missing later
- **Live screen:** see and control your Flipper from your computer
- **Tools:** find my Flipper, set the clock, restart
- **Advanced mode:** test builds, install from a .tgz, the whole SD card, device details

![Firmware page](docs/firmware.png)

![Import page](docs/import.png)

## Get started

1. Download `Tacklebox.exe` [from here](https://github.com/Th3Monke/TackleBox-/raw/main/Tacklebox.exe) and open it. It needs Windows 10 or 11. If Windows warns you that the app is not signed, press **More info**, then **Run anyway**.
2. Close qFlipper if it's open.
3. Plug in your Flipper with a USB data cable.

No Flipper handy? Press **Look around without one**.

You can also open `go/index.html` in Chrome or Edge on Windows, Mac or Linux and press **Connect**. Firmware downloads may be blocked there, so use **Install from a .tgz file** in Advanced mode.

## Build it

You need Go 1.26+, Node and bash (Git Bash works).

```
npm install
bash build.sh
cd go
go mod tidy
GOOS=windows GOARCH=amd64 go build -trimpath -ldflags "-s -w -H windowsgui" -o ../Tacklebox.exe .
```

The app is plain HTML, CSS and JavaScript in `ui/`. The Go part finds the Flipper on USB, downloads firmware and opens the window.

## Good to know

- This is a first release. It was tested against a simulated Flipper, so try importing a small file before installing firmware.
- Brand-new Flipper? Do its first update in qFlipper, which also sets your radio region.
- Only use your Flipper on things you own or have permission to test, and follow your local radio rules.
- If a firmware install goes wrong and the Flipper won't start, use the repair option in [qFlipper](https://flipper.net/pages/downloads).
- Not made by or connected to Flipper Devices or the Momentum team.

## Credits

Made by th3monke. Uses [coder/websocket](https://github.com/coder/websocket), [go-serial](https://github.com/bugst/go-serial), and the Jersey 10 and Chakra Petch fonts (SIL Open Font License). Talks to the Flipper with its open [protobuf protocol](https://github.com/flipperdevices/flipperzero-protobuf).
