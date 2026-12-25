// 옷장에 있는 것들. 색은 [바탕, 무늬]; null이면 원래 텍스처 그대로
export const KNIT = { gray: ['회색', null], red: ['빨강', '#bd2126', '#f2e6cc'], cream: ['크림', '#efe4cf', '#a9805a'], navy: ['네이비', '#2e3a63', '#f2e6cc'], green: ['초록', '#2f6a50', '#f2e6cc'], sky: ['하늘', '#9cc4e8', '#ffffff'], pink: ['분홍', '#f0b0bf', '#ffffff'], black: ['검정', '#34323c', '#d9d6df'] };
export const SKIRT = { navy: ['남색', null], charcoal: ['차콜', '#2b2a30', '#dbd1c2'], camel: ['카멜', '#6b4a30', '#ecd7b0'], red: ['빨강', '#5e1420', '#e7b9a6'], green: ['초록', '#17382c', '#c9d8b4'], gray: ['연회색', '#74767f', '#f0f0f3'], santa: ['산타 (흰 털 밑단)', '#b5212b', '#b5212b', '#f8f5f0'] };
export const PANTS = { sky: ['하늘', '#9cc4e8', '#ffffff'], pink: ['분홍', '#f0b0bf', '#ffffff'], cream: ['크림', '#efe4cf', '#a9805a'], denim: ['청바지', '#48648f', '#7d97bd'], navy: ['네이비', '#2e3a63', '#f2e6cc'], gray: ['회색', '#8d8f99', '#f0f0f3'], black: ['검정', '#34323c', '#5a5764'] };
export const SLIP = { pink: ['분홍', '#f5b9c8'], white: ['흰색', '#f4f1ee'], gray: ['회색', '#a9abb6'], brown: ['갈색', '#a87a55'] };
export const TIGHTS = { black: ['검정', '#2d2a33'], gray: ['회색', '#77757f'], brown: ['갈색', '#4d352c'], white: ['흰색', '#efecef'] };
export const LEATHER = { black: ['검정', null, '#3a3840'], brown: ['갈색', '#754a30'], wine: ['와인', '#6e2230'], beige: ['베이지', '#b99872'] };
export const SCARF = { cream: ['크림', '#f2e6cc'], red: ['빨강', '#c0282c'], navy: ['네이비', '#33406c'], green: ['초록', '#35705a'], sky: ['하늘', '#a5cbea'], gray: ['회색', '#9b9ca6'], white: ['흰색', '#f8f5f0'] };
export const STRIPE = { red: ['빨강과 금색', '#9e2030', '#e0ab45'], green: ['초록과 은색', '#1f5a43', '#c3cbd1'], blue: ['파랑과 청동', '#27407f', '#b98a57'], yellow: ['노랑과 검정', '#e5b53a', '#35313a'] };
export const LINING = { red: ['빨강 안감', '#9e2030'], green: ['초록 안감', '#1f6a4c'], blue: ['파랑 안감', '#2d4c9a'], yellow: ['노랑 안감', '#dfae35'], purple: ['보라 안감', '#6a4596'] };
export const FRAME = { black: ['검정', '#26242c'], gold: ['금색', '#c79a4b'], silver: ['은색', '#aeb4c0'], brown: ['갈색', '#6d4027'], red: ['빨강', '#b3262e'] };
// 옷장의 한 줄: 무엇을 고르는지, 종류, 그리고 종류마다 고를 수 있는 색
export const ROWS = [
  { key: 'hat', name: '모자', kinds: [['none', '없음'], ['wizard', '마법사'], ['santa', '산타'], ['night', '수면 모자']], color: 'outerC', colors: l => l.hat === 'wizard' && l.outer === 'none' ? LINING : null },
  { key: 'hair', name: '머리', kinds: [['A', '생머리'], ['P', '포니테일'], ['T', '양갈래'], ['R', '땋은 머리'], ['B', '단발'], ['N', '똥머리']] },
  { key: 'glasses', name: '안경', kinds: [['none', '없음'], ['round', '동그란'], ['square', '뿔테'], ['half', '반무테'], ['sun', '선글라스']], color: 'frame', colors: l => l.glasses === 'none' ? null : FRAME },
  { key: 'scarf', name: '목도리', kinds: [['none', '없음'], ['on', '무지'], ['stripe', '줄무늬']], color: l => l.scarf === 'stripe' ? 'stripeC' : 'scarfC', colors: l => ({ on: SCARF, stripe: STRIPE })[l.scarf] || null },
  { key: 'outer', name: '겉옷', kinds: [['none', '없음'], ['robe', '로브']], color: 'outerC', colors: l => l.outer === 'robe' ? LINING : null },
  { key: 'top', name: '상의', kinds: [['vest', '조끼'], ['sweater', '스웨터'], ['pajama', '잠옷']], color: 'topC', colors: () => KNIT },
  { key: 'bottom', name: '하의', kinds: [['skirt', '치마'], ['pants', '바지']], color: l => l.bottom === 'pants' ? 'pantsC' : 'skirt', colors: l => l.bottom === 'pants' ? PANTS : SKIRT },
  { key: 'legs', name: '다리', kinds: [['socks', '양말'], ['tights', '타이츠']], color: 'tightsC', colors: l => l.legs === 'tights' ? TIGHTS : null },
  { key: 'shoes', name: '신발', kinds: [['loafer', '로퍼'], ['boots', '부츠'], ['slipper', '슬리퍼']], color: l => l.shoes === 'slipper' ? 'slipC' : 'shoesC', colors: l => l.shoes === 'slipper' ? SLIP : LEATHER },
  { key: 'rider', name: '머리 위', kinds: [['none', '없음'], ['clawd', '클로드'], ['doggo', '도마뱀 강아지'], ['papu', '파풀라투스']] }
];
export const BASE = { top: 'vest', topC: 'gray', bottom: 'skirt', skirt: 'navy', pantsC: 'sky', slipC: 'pink', legs: 'socks', tightsC: 'black', shoes: 'loafer', shoesC: 'black', scarf: 'none', scarfC: 'cream', stripeC: 'red', outer: 'none', outerC: 'red', hat: 'none', glasses: 'none', frame: 'black', hair: 'A', rider: 'none' };
export const keep = l => ({ hair: l.hair, rider: l.rider });          // 옷 세트를 바꿔도 남는 것
export const PRESETS = [['uniform', '교복', { ...BASE }], ['winter', '겨울 사복', { ...BASE, top: 'sweater', topC: 'red', skirt: 'charcoal', legs: 'tights', shoes: 'boots', shoesC: 'brown', scarf: 'on' }], ['library', '도서부', { ...BASE, top: 'sweater', topC: 'cream', skirt: 'camel', legs: 'tights', tightsC: 'brown', shoesC: 'brown', glasses: 'round', frame: 'gold' }], ['magic', '마법학교', { ...BASE, skirt: 'charcoal', legs: 'tights', scarf: 'stripe', outer: 'robe', hat: 'wizard', glasses: 'round' }], ['pajama', '잠옷', { ...BASE, top: 'pajama', topC: 'sky', bottom: 'pants', pantsC: 'sky', shoes: 'slipper', hat: 'night' }], ['santa', '산타', { ...BASE, top: 'sweater', topC: 'red', skirt: 'santa', legs: 'tights', tightsC: 'white', shoes: 'boots', scarf: 'on', scarfC: 'white', hat: 'santa' }]];
const own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
export function clean(l) {          // 저장된 값에서 아는 것만 받아들인다
  const o = { ...BASE }; for (const r of ROWS) { if (r.kinds?.some(k => k[0] === l?.[r.key])) o[r.key] = l[r.key]; } for (const [k, C] of [['topC', KNIT], ['skirt', SKIRT], ['pantsC', PANTS], ['slipC', SLIP], ['tightsC', TIGHTS], ['shoesC', LEATHER], ['scarfC', SCARF], ['stripeC', STRIPE], ['outerC', LINING], ['frame', FRAME]]) if (own(C, l?.[k])) o[k] = l[k]; return o;
}
const FACE = [['top', 'topC', 'bottom', 'legs', 'shoes', 'scarf', 'outer', 'hat', 'glasses'], l => l.bottom === 'pants' ? l.pantsC : l.skirt, l => l.shoes === 'slipper' ? l.slipC : l.shoesC, l => l.legs === 'tights' && l.tightsC, l => l.scarf === 'on' && l.scarfC, l => l.scarf === 'stripe' && l.stripeC, l => (l.outer !== 'none' || l.hat === 'wizard') && l.outerC, l => l.glasses !== 'none' && l.frame];
export const same = (a, b) => FACE[0].every(k => a[k] === b[k]) && FACE.slice(1).every(f => f(a) === f(b));          // 머리 모양과 머리 위 친구는 세트에 들지 않는다
export const presetOf = l => PRESETS.find(p => same(p[2], l))?.[0] || null;
export function random(l) { const pick = a => a[Math.floor(Math.random() * a.length)], k = o => pick(Object.keys(o)); return { ...l, top: pick(['vest', 'sweater', 'sweater', 'pajama']), topC: k(KNIT), bottom: pick(['skirt', 'skirt', 'pants']), skirt: k(SKIRT), pantsC: k(PANTS), slipC: k(SLIP), legs: pick(['socks', 'tights']), tightsC: k(TIGHTS), shoes: pick(['loafer', 'loafer', 'boots', 'slipper']), shoesC: k(LEATHER), scarf: pick(['none', 'none', 'on', 'stripe']), scarfC: k(SCARF), stripeC: k(STRIPE), outer: pick(['none', 'none', 'robe']), outerC: k(LINING), hat: pick(['none', 'none', 'none', 'wizard', 'santa', 'night']), glasses: pick(['none', 'none', 'round', 'square', 'half', 'sun']), frame: k(FRAME) }; }
