// 낚시 도감 창
import { FISH, RANK } from './fishlist.js';
function draw(c) {
  const el = (t, text, cls) => Object.assign(document.createElement(t), { textContent: text ?? '', className: cls || '' }), n = FISH.filter(f => c[f[0]]).length; document.querySelector('#sum').textContent = `${n} / ${FISH.length}종 · 모두 ${Object.values(c).reduce((a, o) => a + (o.n || 0), 0)}마리`;
  document.querySelector('main').replaceChildren(...FISH.map(([id, name, rank, , , text]) => { const o = c[id], a = el('article', '', (o ? 'r' + rank : 'no')), i = el('img'), h = el('h2', o ? name : '???'); i.src = `ui/fish-${id}.png`; i.alt = o ? name : '아직 못 낚음'; h.append(el('b', RANK[rank])); a.append(i, h, ...(o ? [el('p', `${o.n}마리 · 최고 ${o.best}cm`, 'n'), el('p', text)] : [el('p', '아직 못 낚았다.')])); return a; }));
}
host.on('dex', draw); draw({}); host.dex();
