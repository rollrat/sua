# SuaMascot

[youngbin201/sua](https://github.com/youngbin201/sua) 캐릭터를 바탕화면에 띄우는 앱입니다. 캐릭터와 뷰어 코드의 제작자는 youngbin201이고, 비상업 용도로만 쓸 수 있습니다(LICENSE.md, LICENSE-CODE.md).

![기타, 겨울 사복, 폰 보기](preview.png)

## 실행 (Windows, Node.js 필요)

```bash
cd mascot
npm install
npm start
```

`npm run pack`을 실행하면 `dist/SuaMascot-win32-x64/SuaMascot.exe`가 만들어집니다.

## 조작과 코드

- 클릭: 반응하고 옷 고르기 창이 뜸 / 드래그: 옮기기 / 우클릭 또는 트레이 아이콘: 메뉴와 종료
- 창 윗변에 떨어뜨리면 걸터앉습니다. 3분 동안 입력이 없으면 졸고, 노래가 나오면 기타를 치거나 춤을 춥니다
- 기타·폰과 손 자세: `viewer/acts.js` / 노래 감지: `viewer/music.js` / 창 위치 읽기: `win32.js`
- 행동 확률과 시간: `viewer/mascot.js`의 `next()`
- 창 이동, 메뉴, 설정: `main.js`
- 옷: `viewer/outfits.js` / 겨울 사복 메시와 텍스처는 `python make_winter.py`가 만든다

노래 감지는 PC에서 나는 소리의 크기 변화만 계산하고, 창에 걸터앉을 때는 창의 위치만 읽습니다. 둘 다 저장하거나 보내지 않습니다.

`viewer/`는 원본 뷰어를 복사해 고친 것입니다(투명 배경, 바닥 제거, 동작 추가). 추가한 코드는 Claude Code로 작성했고, 원본과 같은 비상업 라이선스를 따릅니다.
