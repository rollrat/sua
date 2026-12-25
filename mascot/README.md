# SuaMascot

[youngbin201/sua](https://github.com/youngbin201/sua) 캐릭터를 바탕화면에 띄우는 앱입니다. 캐릭터와 뷰어 코드의 제작자는 youngbin201이고, 비상업 용도로만 쓸 수 있습니다(LICENSE.md, LICENSE-CODE.md).

![도서부 기타, 마법학교, 겨울 사복, 옷장 창](preview.png)

## 실행 (Windows, Node.js 필요)

```bash
cd mascot
npm install
npm start
```

`npm run pack`을 실행하면 `dist/SuaMascot-win32-x64/SuaMascot.exe`가 만들어집니다.

## 조작과 코드

- 클릭: 반응하고 옷 세트와 옷장 버튼이 뜸 (옷장에서는 모자·머리·안경·목도리·겉옷·상의·하의·다리·신발과 색, 머리 위 친구(클로드, 도마뱀 강아지, 파풀라투스, 페리스, 턱스, 고퍼)을 따로 고르고 내 코디로 저장) / 드래그: 옮기기 / 우클릭 또는 트레이 아이콘: 메뉴와 종료
- Ctrl+휠: 크기 조절 / 머리 위에서 마우스를 문지르면 쓰다듬기
- 우클릭 메뉴: 공부 타이머(25·50분), 책 읽기·노트북·공부, 빗자루 타기, 머리 위 친구(클로드, 도마뱀 강아지, 파풀라투스, 페리스, 턱스, 고퍼), 말 걸기, 밤(23~6시) 잠옷, 자동 실행(기본은 꺼짐)
- 끌어서 창 윗변에 놓으면 그 창에 계속 앉아 있습니다. 창이 가려지거나 최소화되면 내려왔다가 다시 보이면 돌아가고, 다른 데로 끌거나 메뉴의 '창에서 내려오기'로 내립니다. 3분 동안 입력이 없으면 졸고, 노래가 나오면 기타를 치거나 춤을 춥니다
- 로브나 마법사 모자를 쓰면 가끔 지팡이로 마법을 씁니다 (메뉴의 마법 쓰기로도 가능)
- 네온 재킷이나 고글을 걸치면 폰 대신 홀로그램 단말기를 봅니다. 평소에는 지도, 노래가 나오면 파형이 뜨고, 고글을 쓰고 졸면 옆에 둔 단말기에 zZ가 뜹니다 (옷 세트 '심야 배달부', 직접 디자인한 옷)
- 가끔(끼니때는 더 자주) 햄버거를 먹습니다. 다섯 입에 나눠 먹고 두 손을 모읍니다 (메뉴의 햄버거 먹기로도 가능)
- 창틀 낚시: 창에 걸터앉아 바탕화면에 사는 물고기와 잡동사니 14종을 낚습니다. 잡은 것은 메뉴의 낚시 도감과 수아 방 어항에 모이고, 큰 놈이 걸리면 끌려 내려가기도 합니다 (기록은 이 PC의 설정 파일에만 저장)
- 작업표시줄 공장: 화면 아래에서 원석을 캐고, 녹이고, 조립해 상자로 내보냅니다. 상자가 쌓이면 기계가 한 대씩 늘고(레벨 5까지), 가끔 고장 나면 수아가 달려가 렌치로 고칩니다. 고장 난 기계는 직접 눌러 고쳐도 됩니다. 생김새는 세 가지(묵직한 중공업, 빽빽한 자동화 라인, 블록 기계실)이고, 바꿔도 레벨과 상자 수는 그대로입니다. 메뉴의 공장에서 생김새와 위치를 고르거나 끕니다. 자리를 비운 동안에는 고장 나지 않습니다
- 모자: 마법사, 산타, 수면 모자, 안전모, 베레모, 방울 모자(걸으면 방울이 흔들림), 볼캡(뒤로 쓰기도 됨), 버킷햇, 곰·토끼 모자(놀라면 귀가 서고 졸면 처짐), 밀짚모자(챙이 흔들림), 비 모자
- 옷 세트: 교복, 겨울 사복, 도서부, 마법학교, 잠옷, 산타, 배달부, 공장장, 코트, 후드티, 소풍(멜빵바지), 한복, 우비. 긴 코트와 한복 치마는 앉으면 무릎 위로 내려앉습니다
- 공장장 옷: 안전모·안전 조끼·작업화. 입고 있으면 공장이 조금 빨라지고 더 자주 점검하러 다닙니다
- 수아 방: 바탕화면에 문을 세우고 들어가 침대에서 자거나, 책·기타·노트북을 하거나, 어항을 봅니다. 창밖 하늘은 지금 시각을 따르고, 방에 있을 때 옷을 고르면 문을 닫고 갈아입습니다. 3분 넘게 자리를 비우면 방 침대에 가서 자고, 돌아오면 일어나 나옵니다 (창에 앉아 있을 때는 그 자리에서 좁니다)
- 기타·폰·지팡이와 손 자세: `viewer/acts.js` / 책상·책·노트북: `viewer/desk.js` / 햄버거: `viewer/burger.js` / 낚시: `viewer/fish.js`, `viewer/fishlist.js`, `viewer/dex.html` / 방: `viewer/room.js` / 공장: `viewer/factory.js`(생산), `viewer/fac3d.js`(3D 도구), `viewer/fac-heavy.js`·`fac-auto.js`·`fac-block.js`(생김새) / 공장장 도구: `viewer/boss.js` / 헤드폰·빗자루·눈: `viewer/gear.js` / 머리 위 친구: `viewer/rider.js`, `viewer/doggo.js`, `viewer/papu.js`, `viewer/pals.js` / 들기·점프·낙하·착지: `viewer/jump.js` / 말풍선 문구: `viewer/talk.js` / 노래 감지: `viewer/music.js` / 창 위치 읽기: `win32.js`
- 행동 확률과 시간: `viewer/mascot.js`의 `next()`
- 창 이동, 메뉴, 설정: `main.js`
- 옷: `viewer/outfits.js`(입히기와 색칠), `viewer/wear-data.js`(종류와 색), `viewer/glasses.js`(안경), `viewer/hat.js`·`viewer/hats.js`(모자), `viewer/slippers.js`(슬리퍼), `viewer/courier.js`(고글과 단말기), `viewer/wardrobe.html`(옷장 창) / 추가 옷 메시와 텍스처는 `python make_wear.py`가 만든다
- 머리: 긴 생머리, 포니테일, 양갈래, 땋은 양갈래, 단발, 낮은 똥머리. 뒤의 네 가지는 `python make_hair.py`가 원래 두 머리의 메시와 텍스처를 재료로 `viewer/hair.json`에 만들고, `viewer/app.js`가 모델을 읽을 때 이어 붙임

노래 감지는 PC에서 나는 소리의 크기 변화만 계산하고, 창에 걸터앉을 때는 창의 위치만 읽습니다. 둘 다 저장하거나 보내지 않습니다.

`viewer/`는 원본 뷰어를 복사해 고친 것입니다(투명 배경, 바닥 제거, 동작 추가). 추가한 코드는 Claude Code로 작성했고, 원본과 같은 비상업 라이선스를 따릅니다.

머리 위 친구는 비공식 팬 모델입니다. 클로드(Clawd)는 Anthropic, 도마뱀 강아지(Lizard Doggo)는 Coffee Stain Studios의 게임 Satisfactory, 파풀라투스는 Nexon의 메이플스토리에 나오는 캐릭터이며, 게임 파일을 쓰지 않고 코드로 새로 만들었습니다.

## 머리 위 마스코트를 만든 사람

`viewer/pals.js`의 셋은 원본 그림을 보고 3D로 새로 만든 것이며, 각 프로젝트나 만든 사람이 이 앱을 보증하는 것은 아닙니다.

- 페리스(Ferris): Karen Rustad Tölva, [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/), https://rustacean.net
- 턱스(Tux): Larry Ewing (lewing@isc.tamu.edu), The GIMP. 출처를 밝히면 쓰고 고칠 수 있음
- 고퍼(Go gopher): Renee French, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), https://go.dev/blog/gopher. 3D 모델로 고쳐 만들고 동작을 더함
