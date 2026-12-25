# Tacklebox

**The easy all-in-one desktop app for Flipper Zero.** Apps, themes, remotes, firmware, files and backups in one window.

![Tacklebox home screen](docs/home.png)

## What it does

- **Tacklebox Mode:** one button gives your Flipper the anglerfish theme, with Momentum added if you need it
- **Control:** macros with keyboard shortcuts, a remote builder, a remote finder, and your phone as the remote
- **Bluetooth (new, still being tested):** use the app without the cable
- **Theme maker:** draw your own scenes and icons and share them as one file
- **NFC tag maker, script helper and PC stats** on the Flipper screen
- **Gear guide:** add-ons worth buying
- **Apps:** search the official Flipper catalog, install, update, open and remove
- **Starter packs:** install a set of apps in one click
- **Themes:** browse Momentum asset packs, install them and turn them on
- **Remotes:** thousands of TV, fan, AC and speaker remotes from Flipper-IRDB, and use them from your computer
- **Firmware:** Momentum or official in one click, checked before installing
- **GIF to Flipper:** turn a GIF into a home screen animation
- **Studio:** draw on the Flipper screen live, turn pictures into pixels, write tunes
- **Files:** drag and drop import, text editor, search, save or delete many at once
- **Undo delete:** deleted files stay on your PC for 30 days
- **Backup:** one .zip. Restoring never replaces your files
- **Live screen:** control your Flipper, take screenshots, record video, or pop it out on top of other windows
- **Tools:** find my Flipper, set the clock, SD card check, app colors
- **Advanced mode:** command line, test builds, install from a .tgz, whole SD card, device details

![Macros](docs/control.png)

![The Tacklebox theme](docs/theme.png)

![App catalog with sample apps](docs/apps.png)

![Firmware page](docs/firmware.png)

![Studio](docs/studio.png)

## Get started

1. Get `Tacklebox.exe` from [Releases](https://github.com/Th3Monke/TackleBox/releases) and open it. It needs Windows 10 or 11. The first start takes a few seconds.
2. If Windows warns you that the app is not signed, press **More info**, then **Run anyway**.
3. Close qFlipper and plug in your Flipper with a data cable.

## Website

The site lives in [tacklebox-site](https://github.com/Th3Monke/tacklebox-site).

## Build it

You need Go 1.26+, Node 22+ and bash.

```
npm install
bash build.sh
cd go
go mod tidy
GOOS=windows GOARCH=amd64 go build -trimpath -ldflags "-s -w -H windowsgui" -o ../desktop/tacklebox-helper.exe .
cd ../desktop
npx electron-builder@26 --win --x64
```

- `ui/` is the app itself: plain HTML, CSS and JavaScript
- `theme/` draws the anglerfish theme (`pip install pillow numpy heatshrink2`, then `python build_theme.py out`)
- `go/` is a small helper that finds the Flipper on USB and reaches a short list of allowed websites
- `desktop/` is the window
- `test/` runs everything against a simulated Flipper

## Good to know

- Version 3 was tested on a simulated Flipper, and Bluetooth has not been tried on a real one yet. Import a small file before you install firmware.
- Brand-new Flipper? Do its first update in qFlipper, which also sets your radio region.
- If a firmware install goes wrong, use the repair option in [qFlipper](https://flipper.net/pages/downloads).
- Only use your Flipper on things you own or have permission to test, and follow your local radio rules.
- Not made by or connected to Flipper Devices or the Momentum team.

## Credits

Made by th3monke. Uses [Electron](https://www.electronjs.org/), [coder/websocket](https://github.com/coder/websocket), [go-serial](https://github.com/bugst/go-serial), [Flipper-IRDB](https://github.com/Lucaslhm/Flipper-IRDB), [qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator), and the Jersey 10, Silkscreen and Chakra Petch fonts (SIL Open Font License). Talks to the Flipper with its open [protobuf protocol](https://github.com/flipperdevices/flipperzero-protobuf).
