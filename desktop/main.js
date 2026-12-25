// Tacklebox desktop window. The Go helper finds the Flipper; this shows the app.
const { app, BrowserWindow, ipcMain, shell, Menu, globalShortcut } = require('electron');
const { spawn } = require('child_process');
const path = require('path');

let win, helper, full;
if (!app.requestSingleInstanceLock()) app.quit();
app.on('second-instance', () => { if (win) { if (win.isMinimized()) win.restore(); win.focus(); } });

function startHelper() {
  const name = process.platform === 'win32' ? 'tacklebox-helper.exe' : 'tacklebox-helper';
  const file = process.env.TB_HELPER || path.join(app.isPackaged ? process.resourcesPath : __dirname, name);
  return new Promise((ok, no) => {
    helper = spawn(file, [], { stdio: ['pipe', 'pipe', 'ignore'], windowsHide: true });
    let out = '';
    helper.stdout.on('data', d => { out += d; const m = /^(http:\/\/127\.0\.0\.1:\d+\/\?t=[0-9a-f]+)\s/.exec(out); if (m) ok(m[1]); });
    helper.on('error', no);
    helper.on('exit', () => no(new Error('The USB helper closed')));
  });
}

app.whenReady().then(async () => {
  Menu.setApplicationMenu(null);
  win = new BrowserWindow({
    width: 1220, height: 820, minWidth: 860, minHeight: 600, frame: false, show: false,
    backgroundColor: '#000000', title: 'Tacklebox', icon: path.join(__dirname, 'icon.png'),
    webPreferences: { preload: path.join(__dirname, 'preload.js'), contextIsolation: true, sandbox: true, nodeIntegration: false }
  });
  win.once('ready-to-show', () => win.show());
  const session = win.webContents.session;
  // Bluetooth: the app shows its own list of devices and asks for the pairing code.
  let pickDevice = null;
  win.webContents.on('select-bluetooth-device', (e, list, cb) => { e.preventDefault(); pickDevice = cb; win.webContents.send('bt', { list: list.map(d => ({ id: d.deviceId, name: d.deviceName })) }); });
  ipcMain.on('bt-pick', (e, id) => { if (e.sender === win.webContents && pickDevice) { pickDevice(String(id || '')); pickDevice = null; } });
  let pair = null;
  session.setBluetoothPairingHandler((d, cb) => { pair = { cb, kind: d.pairingKind }; win.webContents.send('bt', { pin: d.pairingKind === 'providePin' ? 'type' : 'confirm', code: d.pin || '' }); });
  ipcMain.on('bt-pin', (e, v) => { if (e.sender !== win.webContents || !pair) return; const p = pair; pair = null; p.cb(v ? (p.kind === 'providePin' ? { confirmed: true, pin: String(v) } : { confirmed: true }) : { confirmed: false }); });
  // Keyboard shortcuts that run macros from anywhere.
  ipcMain.handle('keys', (e, list) => {
    if (e.sender !== win.webContents || !Array.isArray(list)) return [];
    globalShortcut.unregisterAll();
    return list.slice(0, 50).filter(k => typeof k === 'string' && /^(((Control|Alt|Shift)\+)+([A-Z0-9]|num\d)|((Control|Alt|Shift)\+)*F\d{1,2})$/.test(k)).filter(k => { try { return !globalShortcut.register(k, () => win && win.webContents.send('key', k)); } catch { return true; } });
  });
  session.setPermissionRequestHandler((_w, what, cb) => cb(what === 'fullscreen'));
  // Links open in the normal browser; the app window never leaves the app.
  win.webContents.setWindowOpenHandler(({ url }) => { if (/^https:\/\//.test(url)) shell.openExternal(url); return { action: 'deny' }; });
  let home = '';
  win.webContents.on('will-navigate', (e, url) => { if (url !== home) e.preventDefault(); });
  try {
    home = await startHelper();
    await win.loadURL(home);
  } catch (e) {
    win.loadURL('data:text/html,' + encodeURIComponent('<body style="background:#000;color:#ff8b29;font:20px sans-serif;padding:40px"><h1>Tacklebox could not start</h1><p>' + String(e.message).replace(/[<&]/g, '') + '</p><p>Your antivirus may have blocked its USB helper. Allow Tacklebox, then open it again.</p>'));
    win.show();
  }
});
ipcMain.on('win', (e, what) => {
  if (!win || e.sender !== win.webContents) return;
  if (what === 'min') win.minimize();
  if (what === 'max') win.isMaximized() ? win.unmaximize() : win.maximize();
  if (what === 'mini') { full = win.getBounds(); if (win.isMaximized()) win.unmaximize(); win.setMinimumSize(360, 210); win.setSize(500, 262); win.setAlwaysOnTop(true, 'floating'); }
  if (what === 'full') { win.setAlwaysOnTop(false); win.setMinimumSize(860, 600); if (full) win.setBounds(full); }
  if (what === 'close') win.close();
});
app.on('window-all-closed', () => app.quit());
app.on('will-quit', () => globalShortcut.unregisterAll());
app.on('quit', () => { if (helper) { helper.stdin.end(); helper.kill(); } });
