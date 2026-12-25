const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('shell', { min: () => ipcRenderer.send('win', 'min'), max: () => ipcRenderer.send('win', 'max'), mini: on => ipcRenderer.send('win', on ? 'mini' : 'full'), close: () => ipcRenderer.send('win', 'close') });
