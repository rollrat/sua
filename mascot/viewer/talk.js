// 말풍선에 나오는 말.  h: 시각
const pick = a => a[Math.floor(Math.random() * a.length)], day = () => { const d = new Date(); return (d.getMonth() + 1) * 100 + d.getDate(); };
export function hello() {
  const h = new Date().getHours(), k = day(); if (k === 1224 || k === 1225) return '메리 크리스마스! ♥'; if (k === 101) return '새해 복 많이 받아!';
  return h < 5 ? '아직 안 자?' : h < 11 ? '좋은 아침!' : h < 17 ? '왔어? 안녕!' : h < 22 ? '오늘 하루도 수고했어' : '늦었는데 조금만 하고 자자';
}
export function chat() {
  const h = new Date().getHours(), L = ['잠깐 창밖 좀 봐 봐', '물 한 잔 마실까?', '어깨에 힘 빼고~', '오늘 뭐 하고 있어?', '심심하면 머리 쓰다듬어 줘', '노래 틀어 주면 기타 칠게'];
  if (h < 6 || h >= 23) L.push('하암… 졸려', '이제 잘 시간 아니야?', '내일 하면 안 돼?'); else if (h < 11) L.push('아침은 먹었어?'); else if (h < 14) L.push('점심 뭐 먹을까?', '밥은 먹었지?'); else if (h < 17) L.push('간식 먹고 싶다', '나른한 오후네'); else L.push('저녁 맛있는 거 먹자');
  return pick(L);
}
export const REST = ['한 시간 넘게 앉아 있었어.\n같이 기지개 켜자!', '눈 좀 쉬게 해 줘.\n먼 데 한번 보고 오자', '꽤 오래 했네.\n물 마시고 올까?'];
export const PET = ['헤헤', '간지러워', '…조금 더 해도 돼', '기분 좋다'];
export const OUTFIT = { uniform: '역시 교복이 편해', winter: '따뜻해!', library: '책 냄새 나는 옷이야', magic: '마법 보여 줄까?', pajama: '포근해… 졸려', santa: '선물 받을 사람~', courier: '배달 왔습니다!', boss: '안전 제일! 오늘도 가동 시작~', coat: '이제 하나도 안 추워', hoodie: '이게 제일 편해~', picnic: '도시락 싸서 나갈까?', hanbok: '새해 복 많이 받아!', rainy: '웅덩이 밟으러 가자!', star: '오늘은 별이 잘 보일 거야', relic: '탐사 준비 완료! 출발~', fox: '여우불이 길을 알려 줄 거야' };
export { pick };
