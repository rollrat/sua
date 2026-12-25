# 교복 소녀 캐릭터

> [youngbin201/sua](https://github.com/youngbin201/sua)의 포크입니다. 이 캐릭터를 윈도우 바탕화면에 띄우는 앱을 [`mascot/`](mascot/)에 추가했습니다.

회색 니트 조끼와 남색 체크 치마 교복을 입은 애니메이션풍 게임용 3D 캐릭터입니다. 완성 모델(VRM·FBX·blend), 텍스처, 모델을 만드는 파이썬 소스, 웹 뷰어가 들어 있습니다.

![긴 생머리와 포니테일](preview/hairstyles.png)

![자세](preview/poses.png)

## 완성 모델 (`export/`)

| 파일 | 머리 | 옷 | 삼각형 수 |
|---|---|---|---|
| `character.vrm` / `.fbx` / `.blend` | 긴 생머리 | 교복 | 134,411 |
| `character_ponytail.vrm` / `.fbx` / `.blend` | 포니테일 | 교복 | 125,756 |
| `character_inner.vrm` | 긴 생머리 | 흰 나시와 반바지, 맨발 (몸 비율 확인용) | 121,251 |

- **VRM 1.0**: 본 190개, 정점마다 본 4개까지. 관절 보조 본, 흔들림 체인(머리·리본·치마)과 충돌체, 표정 22개, 시선 처리가 들어 있습니다.
- **FBX**: 뼈대, 웨이트, 표정 셰이프키가 있습니다. 흔들림과 보조 본의 연동은 FBX에 담기지 않으므로 엔진에서 따로 설정해야 합니다. 연동 값은 `assets/helpers.json`에 있습니다.
- **blend**: Blender 5.3에서 저장했습니다.

표정: happy, angry, sad, relaxed, surprised, aa, ih, ou, ee, oh, blink, blinkLeft, blinkRight, smile, laugh, deadpan, shy, pout, smug, troubled, squint, winkLeft

## 뷰어로 보기

**[웹에서 바로 보기](https://youngbin201.github.io/sua/)**

내 컴퓨터에서 돌리려면:

```bash
cd viewer && python -m http.server 8000
```

브라우저에서 `http://localhost:8000`을 엽니다. 파일을 더블클릭해서 열면 브라우저가 모델을 읽지 못합니다. 라이브러리가 `viewer/lib`에 있어서 인터넷 없이도 돌아갑니다. 옷, 머리, 표정, 자세 24가지, 걷기·달리기·춤을 바꿔 볼 수 있습니다.

## 폴더

| 폴더 | 내용 |
|---|---|
| `export/` | 완성 모델 |
| `preview/` | 미리보기 이미지 |
| `textures/` | 원본 텍스처 |
| `src/` | 모델을 만드는 파이썬 소스 |
| `assets/` | 바탕 몸, 뼈대, 보조 본, 자세·춤 데이터 |
| `check/` | 옷 뚫림 검사와 전 포즈 사진 찍기 |
| `build/` | 중간 결과. 지우면 천 시뮬레이션부터 다시 계산하므로 오래 걸립니다. 지웠다면 `python collider.py`부터 실행해야 머리카락이 옷 위에 제대로 얹힙니다 |
| `viewer/` | 웹 뷰어 |

## 고쳐서 다시 뽑기

Python 3.13에서 만들었습니다. 모든 명령은 `src/`에서 실행합니다.

```bash
pip install -r requirements.txt
cd src

# 옷을 고쳤을 때만: 머리카락이 걸리는 옷 모양을 새로 만듦
python collider.py

# 형태와 텍스처
python bake.py 1 geo cloth skin face hair eye

# VRM: 교복 / 확인용 옷
python export_gltf.py 4096 character 93
python export_gltf.py 4096 character_inner 93 inner

# FBX와 blend. 위의 VRM을 읽으니까 순서를 지켜야 함
python make_blend.py fbx blend

# 포니테일. 옷과 몸은 위에서 만든 걸 그대로 사용
HAIR=P python bake.py 1 hair hairgeo
HAIR=P python export_gltf.py 4096 character_ponytail 93
HAIR=P python make_blend.py fbx blend
```

`bake.py 1` 뒤에는 다시 구울 것만 적어도 됩니다. `geo`가 형태이고 나머지는 텍스처입니다.

뷰어용 가벼운 모델에는 옷 두 벌과 머리 두 가지가 같이 들어갑니다.

```bash
HAIR=AP python export_gltf.py 2048 web 88 both && python split_web.py ../export/web.vrm ../viewer
```

고친 뒤에는 옷이 뚫리는지 검사합니다. Node.js와 Playwright가 필요합니다.

```bash
cd ../check
python poke_vrm.py uniform        # 자세마다 몸이 옷 밖으로 몇 mm 나오는지
python sheet.py uniform           # 전 포즈를 사진 한 장으로 (preview_out/에 저장)
HAIRSTYLE=P python sheet.py uniform   # 같은 걸 포니테일로
```

## 소스 지도 (`src/`)

| 파일 | 맡은 것 |
|---|---|
| `face.py`, `eyes.py`, `ear.py`, `expr.py` | 얼굴 형태, 눈·속눈썹·눈썹·입, 귀, 표정 |
| `headfit.py` | 얼굴을 새 두상에 맞추기. 얼굴 앞쪽은 그대로 두고 뒤쪽만 옮김 |
| `body.py`, `skel.py`, `pose.py` | 바탕 몸, 관절 위치, 본과 자세 계산 |
| `hair_a.py`, `collider.py` | 긴 생머리를 두상과 옷 위에 늘어뜨리기. 흔들림 체인도 여기서 정함 |
| `hair_p.py` | 포니테일: 앞머리, 묶어 올린 머리, 꼬리, 리본과 그 흔들림 |
| `style.py` | 어떤 머리를 쓸지 고르는 곳. 새 머리는 같은 함수를 가진 파일 하나를 만들고 여기에 한 줄을 더하면 됨 |
| `cloth.py`, `lower.py` | 조끼·셔츠·칼라·소매·넥타이 / 치마·속바지·양말·구두 |
| `armhole.py` | 팔을 들 때 조끼 테두리와 소매 밑 천이 따라가는 방식 (자세 24가지를 한꺼번에 놓고 풂) |
| `inner.py`, `foot.py` | 확인용 나시와 속바지 / 그때만 보이는 맨발 |
| `rig.py`, `limit.py` | 웨이트 모으기, 정점마다 본 4개로 줄이기 |
| `uvcut.py`, `atlas.py`, `paint.py`, `bake.py` | UV 펴기와 배치, 텍스처 그리기, 굽기 |
| `export_gltf.py`, `make_blend.py` | VRM / FBX·blend 내보내기, 흔들림과 충돌체 |
| `split_web.py` | 뷰어용으로 모델과 텍스처를 나눠 담기 |
| `poke.py`, `springs.py` | 옷 뚫림 계산, 흔들림 계산 (만들 때 확인용) |

소스 좌표는 cm이고 +X가 캐릭터의 왼쪽, -Y가 앞, +Z가 위입니다.

## 알려진 한계

- 팔을 높이 들거나 뒤로 젖히면 긴 생머리 일부가 소매 안으로 최대 3cm쯤 들어갑니다.
- 엔딩 포즈처럼 팔을 뒤로 크게 뻗으면 뒷머리 끝이 어깨와 팔에 걸려 들쭉날쭉해 보입니다.
- 포니테일은 팔이 머리에 닿는 자세(옆구리 늘리기, 응원 점프, 한 발 턴)에서 옆 잔머리가 소매 안으로 최대 3cm쯤 들어갑니다. 다른 자세에서는 1.5mm를 넘지 않습니다.
- 머리가 흔들리는 크기는 화면 주사율에 따라 조금 다릅니다.
- 다리를 크게 벌리는 자세에서는 두 다리 사이로 숨는 치마 주름의 무늬가 늘어납니다.
- 쪼그려 앉거나 무릎을 꿇으면 치마 천이 허벅지에 몇 mm 묻히는 곳이 있습니다. 맨살이 치마를 뚫고 나오지는 않습니다.
- 뒷짐이나 몸을 크게 비트는 자세는 어깨와 허리 모양이 조금 눌립니다.
- 웹 뷰어는 노멀맵을 쓰지 않습니다. VRM·FBX·blend에는 들어 있어서 엔진에서는 옷감 결이 조금 더 보일 수 있습니다.
- 머리카락은 두께 없는 판입니다. 엔진에서 머리 재질을 양면으로 켜야 합니다.
- Unity와 Unreal에 실제로 넣어 보지는 않았습니다.

## 만든 방법

youngbin201이 방향을 정하고, 모델링 코드·텍스처·리깅·웹 뷰어는 Anthropic의 Claude가 Claude Code에서 처음부터 끝까지 작성했습니다. 바탕 몸은 MakeHuman 메시(CC0)에서 출발해 고쳤습니다.

## 라이선스

비상업이면 자유롭게 쓰고, 고치고, 다시 배포할 수 있습니다. 제작자(`youngbin201`) 표기가 필요하고, 성적·폭력적·정치적·종교적·반사회적 용도로는 쓸 수 없습니다. 자세한 조건은 [LICENSE.md](LICENSE.md)에 있습니다.
