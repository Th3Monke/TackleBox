// Tacklebox desktop window. The Go helper finds the Flipper; this shows the app.
const { app, BrowserWindow, ipcMain, shell, Menu } = require('electron');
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
app.on('quit', () => { if (helper) { helper.stdin.end(); helper.kill(); } });
