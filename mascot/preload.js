const { contextBridge, ipcRenderer: ipc } = require('electron');
contextBridge.exposeInMainWorld('host', {
  view: { h: 2.1, w: 1.8, foot: .07 },
  shot: v => ipc.send('shot', v), mine: (what, v) => ipc.send('mine', what, v), size: v => ipc.send('size', v), fly: sec => ipc.send('fly', sec), land: () => ipc.send('land'), frame: () => ipc.send('frame'), walk: v => ipc.send('walk', v), press: v => ipc.send('press', v), solid: v => ipc.send('solid', v), menu: () => ipc.send('menu'), look: v => ipc.send('look', v), wardrobe: () => ipc.send('wardrobe'), caught: v => ipc.send('caught', v), dex: () => ipc.send('dex'), fac: v => ipc.send('fac', v), fixed: i => ipc.send('fixed', i), boost: () => ipc.send('boost'), climb: () => ipc.send('climb'), down: () => ipc.send('down'),
  on: (name, f) => { if (['state', 'poke', 'do', 'hear', 'look', 'mine', 'dex', 'fac'].includes(name)) ipc.on(name, (_, v) => f(v)); }
});
