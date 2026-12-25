// 옷장 창. 고르면 main.js를 거쳐 캐릭터가 바로 갈아입는다
import { ROWS, PRESETS, keep, clean, presetOf, random } from './wear-data.js';
const host = window.host, el = (tag, o = {}, ...kids) => { const e = Object.assign(document.createElement(tag), o); e.append(...kids); return e; }, NATIVE = { topC: '#a5a5aa', skirt: '#262a52,#6f7399', shoesC: '#2a2930' };
let look; try { look = clean(JSON.parse(new URLSearchParams(location.search).get('look'))); } catch { look = clean({}); }
const send = l => { look = clean(l); host.look(look); draw(); }, press = (b, on) => { b.setAttribute('aria-pressed', on); return b; };
const DICE = '<svg viewBox="0 0 48 100" fill="none" stroke="currentColor" stroke-width="3"><rect x="7" y="33" width="34" height="34" rx="7"/><g fill="currentColor" stroke="none"><circle cx="17" cy="43" r="3"/><circle cx="31" cy="43" r="3"/><circle cx="24" cy="50" r="3"/><circle cx="17" cy="57" r="3"/><circle cx="31" cy="57" r="3"/></g></svg>';
function swatch(key, c) { if (key === 'skyC') return c[1]; const col = c[1] ? (key === 'skirt' || key === 'stripeC' ? c[1] + ',' + c[2] : c[1]) : NATIVE[key], [a, b] = col.split(','); return b ? `repeating-linear-gradient(90deg,${a} 0 5px,${b} 5px 7px)` : a; }
function draw() {
  const at = document.activeElement?.dataset?.id, set = presetOf(look);
  const dice = el('button', { type: 'button', onclick: () => send(random(look)) }); dice.innerHTML = DICE; dice.append('랜덤'); dice.dataset.id = 'random';
  document.querySelector('#sets').replaceChildren(...PRESETS.map(([id, name, l]) => { const b = press(el('button', { type: 'button', onclick: () => send({ ...l, ...keep(look) }) }, el('img', { src: `ui/${id}.png`, alt: '' }), name), id === set); b.dataset.id = 'set-' + id; return b; }), dice);
  document.querySelector('#rows').replaceChildren(...ROWS.filter(r => !r.when || r.when(look)).map(r => {
    const o = el('div', { className: 'o' }), C = r.color && r.colors(look), key = typeof r.color === 'function' ? r.color(look) : r.color;
    if (r.kinds) o.append(el('div', { className: 'k' }, ...r.kinds.map(([v, n]) => { const b = press(el('button', { type: 'button', onclick: () => send({ ...look, [r.key]: v }) }, v === 'none' ? el('span', { className: 'no' }) : el('img', { src: `ui/${r.key}-${v}.png`, alt: '' }), n), look[r.key] === v); b.dataset.id = r.key + v; return b; })));
    if (C) o.append(el('div', { className: 'c' }, ...Object.entries(C).map(([v, c]) => { const b = press(el('button', { type: 'button', title: c[0], ariaLabel: `${r.name} ${c[0]}`, onclick: () => send({ ...look, [key]: v }) }), look[key] === v); b.style.background = swatch(key, c); b.dataset.id = key + v; return b; })));
    const row = el('section', { className: 'row' }, el('h2', { textContent: r.name }), o); return row;
  })); drawMine(); if (at) document.querySelector(`[data-id="${at}"]`)?.focus();
}
let kept = [];
function drawMine() {
  document.querySelector('#mine').replaceChildren(...kept.map((m, i) => { const on = JSON.stringify(clean(m.look)) === JSON.stringify(look), name = el('input', { value: m.name, maxLength: 12, ariaLabel: '코디 이름', onchange: e => host.mine('name', { i, name: e.target.value }), onkeydown: e => { if (e.key === 'Enter') e.target.blur(); } });
    return el('div', { className: on ? 'now' : '' }, press(el('button', { type: 'button', className: 'w', ariaLabel: m.name + ' 입기', onclick: () => send(m.look) }, el('img', { src: m.img, alt: '' })), on), name, el('button', { type: 'button', className: 'x', textContent: '×', ariaLabel: m.name + ' 지우기', onclick: () => host.mine('drop', { i }) })); }), ...(kept.length < 12 ? [el('button', { type: 'button', className: 'add', textContent: '지금 옷 저장', onclick: () => host.mine('keep') })] : []));
}
host.on('mine', m => { kept = m; drawMine(); }); host.mine('list');
host.on('look', l => { const n = clean(l); if (JSON.stringify(n) !== JSON.stringify(look)) { look = n; draw(); } }); draw();
