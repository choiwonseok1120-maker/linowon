# 필요한 이미지 목록 (Mung Cat 리뉴얼)

모든 이미지는 `images/` 폴더에 아래 **파일 이름 그대로** 저장합니다.
공통 규칙:
- 사진 같은 자연스러운 스타일, 밝고 따뜻한 톤, 일본(도쿄) 분위기.
- **실존 인물·얼굴이 보이는 사람, 상표, 회사 로고, 읽을 수 있는 글자/간판은 넣지 않는다.**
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
