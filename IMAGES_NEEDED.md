# 필요한 이미지 목록 (Mung Cat 리뉴얼)

모든 이미지는 `images/` 폴더에 아래 **파일 이름 그대로** 저장합니다.
공통 규칙:
- 사진 같은 자연스러운 스타일, 밝고 따뜻한 톤, 일본(도쿄) 분위기.
- **실존 인물, 상표, 회사 로고, 읽을 수 있는 글자/간판은 넣지 않는다.** (아래 9장은 얼굴이 보이는 사람도 빼고 만들었음)
  (사람이 필요하면 손이나 뒷모습 정도만)
- 형식: JPG, 300KB 이하 권장.

| 파일 이름 | 크기 | 쓰이는 곳 | 프롬프트 (영어) |
|---|---|---|---|
| `hero-home.jpg` | 1600×900 | 홈 화면 맨 위 큰 사진 | A friendly shiba-type dog and a tabby cat sitting side by side on a sunny path in a quiet Tokyo neighborhood park in the morning, cherry-tree greenery, soft natural light, shallow depth of field, photorealistic, no people, no text, no logos. Leave calm empty space on the left third for a headline. |
| `ev-firstaid.jpg` | 1200×900 | 체험 카드 "ペットの応急処置セミナー" | A calm small dog lying on a clean table while gloved hands gently wrap a soft bandage on its front paw, a simple first-aid kit with no brand markings nearby, bright clinic-like room, photorealistic, no faces, no text, no logos. |
| `ev-disaster.jpg` | 1200×900 | 체험 카드 "ペットの防災ワークショップ" | A pet emergency kit neatly laid out on a wooden floor: a pet carrier, water bottles, a bag of food, a leash, a small blanket and a collapsible bowl, a cat peeking out of the carrier, top-down soft light, photorealistic, no text, no logos. |
| `ev-hotel.jpg` | 1200×900 | 체험 카드 "ペットと泊まれるホテル紹介" | A cozy Japanese-style hotel room with tatami and a low bed, a small dog resting on a round pet bed by the window, warm evening light, photorealistic, no people, no text, no logos. |
| `ev-dogrun.jpg` | 1200×900 | 체험 카드 "ドッグラン貸切体験" | A happy medium-size dog running across an empty fenced grass dog run on a clear afternoon, motion, green lawn, photorealistic, no people, no text, no logos, no signs. |
| `cat-er.jpg` | 600×600 | 지도 카테고리 "夜間・救急病院" | A friendly veterinary clinic entrance at night with warm light inside and a small dog waiting calmly on a leash (only the owner's legs visible), photorealistic, no readable signs, no text, no logos. |
| `cat-cafe.jpg` | 600×600 | 지도 카테고리 "ペット可カフェ" | A small dog sitting under a wooden table on a sunny cafe terrace in Tokyo, a cup of coffee on the table, photorealistic, no faces, no readable text, no logos. |
| `cat-walk.jpg` | 600×600 | 지도 카테고리 "さんぽコース" | A riverside walking path in Tokyo with a dog on a leash seen from behind walking with its owner (only legs visible), morning light, photorealistic, no text, no logos. |
| `cat-hotel.jpg` | 600×600 | 지도 카테고리 "ペットホテル" | A cat curled up asleep on a soft cushion in a bright, clean pet boarding room, photorealistic, no people, no text, no logos. |

## 현재 상태 (2026-12-02)
- Codex가 9장 모두 생성. Claude가 확인함.
- `hero-home.jpg`, `cat-cafe.jpg`, `cat-walk.jpg`: 처음 버전에 도쿄 스카이트리(상표 등록된 건축물)가 보여서 다시 생성함.
- `ev-*.jpg` 4장: 해당 체험 카드에 이미 기존 사진이 연결돼 있어서 **지금은 쓰지 않는 예비 사진**입니다.
  기존 사진 대신 쓰고 싶으면 `js/app.js`의 `evx("ペットの応急処置セミナー",{img:P2…` 같은 줄에서 바꾸면 됩니다.

## Codex가 만들 수 없을 때 (사용자 안내)
1. ChatGPT 앱에서 위 표의 프롬프트를 한 줄씩 붙여 넣어 이미지를 만듭니다.
2. 다운로드한 파일 이름을 표의 **파일 이름**으로 바꿉니다.
3. 이 폴더의 `images/` 안에 넣습니다.
이미지가 아직 없어도 사이트는 기존 아이콘으로 정상 표시됩니다.

## 체험 사진 요청 방식: 9칸 한 장 (2026-12-02부터)
체험 한 개당 Codex에게 **사진 1장만** 요청합니다. 그 1장 안에 3×3으로 9장면을 배치합니다.
한 장씩 72장을 만드는 것보다 훨씬 빠르고 비용도 적게 들어요.
받은 사진은 아래 명령으로 9장으로 잘라서, 맞는 것만 골라 씁니다.

```
powershell -ExecutionPolicy Bypass -File tools\crop-grid.ps1 -In images\ev\bday-grid.jpg -Out images\ev\spare\bday
```
→ `images/ev/spare/bday-1.jpg` … `bday-9.jpg` (왼쪽 위부터 줄 순서). 고른 사진만 `images/ev/`로 옮겨 씁니다.
같은 이름의 파일이 있으면 도구가 멈춰요 (덮어쓰려면 `-Force`).

### 요청문 틀 (Codex에게 보내는 내용)
> 「{체험 이름}」 이벤트에 넣을 사진 9장을 **한 장의 이미지에 3×3으로** 배치해 줘. 내가 잘라서 쓸 거야.
> - 9칸 모두 **같은 이벤트 장소**, 각각 **다른 행동/장면**: {장면 1}, {장면 2}, … {장면 9}
> - 칸 사이에 얇은 흰 선, 칸마다 가로 4:3, 전체는 가로로 넓게(가능한 가장 큰 크기)
> - 사진 같은 스타일, 밝고 따뜻한 톤, 일본(도쿄) 분위기
> - 글자·간판·로고·상표·실존 인물 없음 (AI가 만든 보호자·강사 등 사람은 들어가도 됨. 사이트에는 "AI 이미지" 표시가 붙음)
> - `images/ev/{slug}-grid.jpg` 로 저장, 다른 파일은 건드리지 않기

### 예시: 생일 파티 (slug `bday`)
장면: 케이크 앞에서 찍은 강아지 / 여러 간식과 선물 중 하나를 고르는 강아지 / 고깔모자 쓴 고양이 /
케이크 앞 강아지와 행복한 보호자들 / 풍선으로 꾸민 대관 공간 / 선물 포장을 뜯는 강아지 /
촛불 켠 반려동물용 케이크 클로즈업 / 고깔모자 쓴 강아지 두 마리 / 보호자 품에 안긴 강아지 단체 사진
