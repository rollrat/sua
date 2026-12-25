const { contextBridge, ipcRenderer: ipc } = require('electron');
contextBridge.exposeInMainWorld('host', {
  view: { h: 2.1, w: 1.8, foot: .07 },
  walk: v => ipc.send('walk', v), press: v => ipc.send('press', v), solid: v => ipc.send('solid', v), menu: () => ipc.send('menu'), outfit: v => ipc.send('outfit', v), climb: () => ipc.send('climb'), down: () => ipc.send('down'),
  on: (name, f) => { if (['state', 'poke', 'do', 'hear'].includes(name)) ipc.on(name, (_, v) => f(v)); }
});
