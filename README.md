# 인스타 에이전트 (한국어판) · Instagram agent skill, Korean edition

Claude skills and scripts that run an Instagram account — **localized for Korean**.
Thirteen skills, five Python tools that actually run, no API key, no signup, no scraping.

원문은 Jake Schincariol의 [instagram-agent-skill](https://github.com/Jakeschincariol/instagram-agent-skill) (MIT)입니다.
이 저장소는 그 구조와 라이선스를 그대로 두고 **한국어 발화 시간 계산, 한국어 AI투·번역투 사전, 표시 폭 기준 125칸 컷,
해시태그 5개 상한, 26개 훅 공식의 한국어 템플릿, 조사 처리**를 더한 판입니다. 영어 대본·캡션도 그대로 처리합니다.
원문에서 무엇을 왜 바꿨는지는 [§6](#6-한국어판에서-바꾼-것)의 표에 있습니다.

**English summary.** This is a Korean localization of an MIT-licensed Claude skill pack for Instagram:
13 skill prompts plus 5 dependency-free Python tools (hook scorer, beat-sheet timing, caption linter,
AI-slop cleaner and detector). The upstream tools measure speech timing in words per minute, which does not
work for Korean; this fork measures syllables per second (기본 5.0음절/초), handles Korean particles when it
replaces stock phrases, counts the 125-character feed window by display width instead of characters
(한글 1자 = 2칸), and adds a Korean slop lexicon and Korean hook templates. Attribution and the MIT licence
of the original are kept. All 17 test cases in `docs/run-tests.sh` pass — see `docs/test-run.txt`.

> **이 팩은 게시하지 않습니다.** 스킬은 글을 쓰고, 스크립트는 검사합니다. 올리는 건 사람입니다.
> 자동 게시·자동 댓글·자동 DM은 인스타그램 이용약관 위반이고 계정 제한으로 이어집니다. 이건 제한이 아니라 설계입니다.

```bash
git clone https://github.com/surlah/instagram-agent-ko.git
cd instagram-agent-ko
cp -r skills/ig-* ~/.claude/skills/          # 스킬 13개
python3 scripts/hookscore.py --hook "계약서 한 줄 빠뜨려서 1,800만 원 날렸습니다."
bash docs/run-tests.sh                        # 17개 항목 검증
```

---

## 1. 폴더

```
instagram-agent-ko/
├── README.md                  ← 지금 이 파일
├── voice.md                   ← 보이스 프로필 템플릿 (모든 스킬이 읽음). 먼저 이걸 채우세요
├── scripts/
│   ├── kotext.py              ← 공용 모듈(음절 계산·조사 처리·보이지 않는 문자). 5개 스크립트가 같이 씀
│   ├── hookscore.py           ← 훅 5항목 채점 + 26개 공식 분류 + 감점
│   ├── beats.py               ← 대본 → 시간 배분표(비트 시트)
│   ├── caption.py             ← 캡션 검사 + 피드에 보이는 125칸 미리보기
│   ├── humanize.py            ← 보이지 않는 문자·타이포·상투어 제거
│   ├── detect.py              ← AI 흔적 5항목 채점
│   ├── data/
│   │   ├── hooks-ko.json      ← 26개 훅 공식(한국어 템플릿·예시·분류 정규식) + 감점 8개
│   │   └── slop-ko.json       ← 상투어 사전 180단어·130표현·31구조 (한국어 84·72·15 포함)
│   └── tools/
│       └── build_lexicon.py   ← 사전 재생성기(영어 원문 + 한국어 추가분 병합)
├── skills/                    ← 원문 13개 스킬 폴더(SKILL.md + 영어 원문 스크립트). MIT 그대로 보존
├── examples/                  ← 실행 가능한 한국어 샘플(훅·대본·캡션·AI 초안)과 결과
└── docs/
    ├── run-tests.sh           ← 검증 러너(17개 항목)
    └── test-run.txt           ← 실제 실행 로그
```

`scripts/`의 다섯 스크립트는 `kotext.py`와 `data/`를 함께 씁니다. 하나만 다른 폴더로 복사하면
`kotext.py`도 같이 복사해야 합니다.

> `skills/ig-*/` 안의 `.py`·`.json`은 **영어 원문**입니다(업스트림 그대로). 한국어판은 `scripts/`만 쓰면 됩니다.
> 원문 스킬 본문은 자기 폴더의 `python3 hookscore.py`를 부르므로, 클로드에게
> "스크립트는 `scripts/hookscore.py`, 공식 데이터는 `scripts/data/hooks-ko.json`을 쓴다"고 한 줄 붙이세요.

---

## 2. 설치

### A. 클로드 코드 (스크립트까지 전부)

```bash
git clone https://github.com/surlah/instagram-agent-ko.git
cd instagram-agent-ko
claude
```
이 폴더에서 클로드를 열고 "skills/ig-reel/SKILL.md 읽고 진행해"라고 하면 됩니다.
스킬을 전역으로 인식시키려면 `~/.claude/skills/`에 `skills/ig-*` 폴더를 복사합니다.

### B. claude.ai Projects (브라우저에서 기획·문구)

1. Projects → New project
2. Instructions에 이 README의 **§4 표**와 `voice.md`를 붙여넣기
3. Knowledge에 `voice.md`, `skills/ig-reel/SKILL.md`, `skills/ig-human/SKILL.md`, `scripts/data/hooks-ko.json` 업로드
4. 대화창에 `주제: OO / 포맷: 릴스` 입력

> 브라우저에서는 파이썬이 안 돌아갑니다. 훅 채점·비트 시트·캡션 검사는 클로드 코드나 터미널에서 하세요.

### C. 스크립트만 쓰기

```bash
python3 scripts/hookscore.py --hook "계약서 한 줄 빠뜨려서 1,800만 원 날렸습니다."
```
파이썬 3.9+ 면 됩니다. 설치할 패키지 없음, 네트워크 안 씀, 아무것도 업로드하지 않습니다.

---

## 3. 30초 사용 예 (실제 실행 결과)

```bash
$ python3 scripts/hookscore.py examples/hooks-ko.txt
훅 순위 (HOOK RANKING)
->  73.0 STRONG  계약서 한 줄 빠뜨려서 1,800만 원 날렸습니다.
        약점: 겨냥 (62)   공식: #1 비용 고백
    69.2 OK      첫 릴스 30개는 원래 망하는 게 정상이라고 아무도 말해주지 않습니다.
        약점: 겨냥 (62)   공식: #3 아무도 안 알려준 것
    ...
    24.9 WEAK    안녕하세요 여러분, 오늘은 릴스 훅에 대해 알려드리겠습니다.
        치명: 인사로 시작했습니다. 피드에 인사 들으러 온 사람은 없습니다.
     0.0 WEAK    스크롤 멈추지 마세요! 지금부터 알려드릴게요.
        치명: 예고 뒤에 본론이 옵니다. 본론을 앞으로.
        치명: ‘스크롤 멈추지 마세요’. 멈추게 하는 건 요청이 아니라 주장입니다.
```

이 팩이 하는 일은 이 한 줄로 요약됩니다. **찍기 전에 약한 훅을 죽입니다.** 어느 훅이 터질지는 예측하지 않습니다(§7).

---

## 4. 스킬 13개

각 스킬은 `skills/<이름>/SKILL.md`에 있습니다. 클로드에게 "이 파일 읽고 진행해"라고 하면 그 모드로 동작합니다.

| 명령 | 하는 일 | 입력 → 출력 | 언제 |
|---|---|---|---|
| **`ig-reel`** | 아이디어 하나를 릴스로. 26개 공식에서 훅 3개를 뽑아 채점하고, 대본·화면 문구·비트 시트까지 | 아이디어 한 줄 → 훅 3개 순위 + 30초 대본 + 화면 카드 + 비트 시트 | "릴스 하나 만들어줘", "첫 문장 뭐라고 하지" |
| **`ig-viral`** | 분야에서 지금 터지는 릴스를 찾아 **계정 자체 중위값 대비 배수**로 줄 세우고 공식을 이름 붙임 | 계정 6~12개 → `swipe.md`(배수 순위·공식·구조 비교) | "요즘 뭐가 먹히지", 월 1회 |
| **`ig-caption`** | 캡션 작성. 피드에 실제로 보이는 125칸을 먼저 보여주고 검사 | 초안 → 캡션 + 검사표(READY/REVIEW/FIX) | 릴스·캐러셀 문구가 필요할 때 |
| **`ig-carousel`** | 캐러셀 6~10장. 표지 6단어, 슬라이드 한 장에 한 아이디어, 1080×1350 | 주제 → 장별 카피 + 캡션 + 제작용 HTML | "캐러셀", "스와이프형으로" |
| **`ig-story`** | 하루 스토리 3~7장. 스티커마다 하는 일이 다르고, DM 퍼널은 '상대가 먼저 말할 때'만 | 오늘 있었던 일 → 장면별 문구·스티커·후속 답장 | 매일, "스토리 뭐 올리지" |
| **`ig-profile`** | 프로필을 12항목 100점으로 채점하고 **잃은 점수 순서대로** 다시 씀 | 프로필 캡처 → 점수표 + 이름칸·바이오·고정 3개·하이라이트·링크 재작성 | "프로필 왜 안 팔리지" |
| **`ig-plan`** | 주간 계획. 무엇을·어떤 포맷으로·언제·누구와 상호작용할지 | 지난주 실제 사건 + 주제 3–4개 → 월–일 표 + 교류 10계정 | 일요일, "이번 주 뭐 올리지" |
| **`ig-human`** | `humanize.py`+`detect.py`로 기계 흔적 제거·채점. 문장 구조는 고치지 않고 표시만 | 초안 → 정리본 + 리포트 + 점수 전/후 | 캡션·대본·댓글·DM 내보내기 전 **항상** |
| **`ig-comment`** | 남의 게시물 댓글. 게시물 종류에 따라 9유형 중 고름. "🔥🔥🔥" 금지 | 게시물 텍스트/캡처 → 댓글 2개(다른 유형) + 추천 이유 | 하루 20분 교류 시간 |
| **`ig-reply`** | 내 게시물 댓글을 6분류(키워드·리드·실질·질문·응원·노이즈)하고 순서대로 답변 | 댓글 목록 → 분류 개수 + 답변 블록. 큰 질문은 **릴스로** | 게시 후 1시간 |
| **`ig-dm`** | 키워드 전달, 첫 메시지, 협업 제안, 팔로업 **2회**까지 | 상대·계기·원하는 것 → 메시지 + 글자 수 + 발송일 | "DM 뭐라고 보내지" |
| **`ig-repurpose`** | 롱폼 하나(유튜브·팟캐스트·뉴스레터)를 일주일치 릴스·캐러셀로 분해 | 대본/요약 → 주장·숫자·이야기·기제·실수·인용 목록 + 주간 배치 | 긴 영상 하나가 있을 때 |
| **`ig-audit`** | 이미 올린 것 부검. 조회수가 아니라 **outlier 배수·3초 유지율·보내기/도달**로 | 인사이트 캡처 → 상위5/하위5 + 원인 + "그만 만들 것" | 월 1회, "왜 망했지" |

**호출 예**
```
/ig-reel 프로필 이름 칸 하나 바꿨더니 팔로우가 세 배 늘었다
/ig-caption 방금 릴스, 검색어는 "프로필 이름", "릴스 운영"
/ig-human 이 캡션 다듬어줘
```

---

## 5. 스크립트 5개

### 5-1. `hookscore.py` — 훅 채점

```bash
python3 scripts/hookscore.py hooks.txt                 # 한 줄에 훅 하나, 순위
python3 scripts/hookscore.py --hook "한 줄"            # 하나만
python3 scripts/hookscore.py hooks.txt --json          # 자동화용
pbpaste | python3 scripts/hookscore.py -
```

다섯 항목, 각 0~100점. **가장 약한 항목이 총점을 끌어내립니다**(평균 60% + 최솟값 40%).
그리고 아래 감점이 붙습니다.

| 항목 | 무엇을 보나 | 한국어 기준 |
|---|---|---|
| **길이 LENGTH** | 3초 안에 말할 수 있는가 | 2.0–4.4초(10–22음절)가 이상적. 30자 넘으면 −12 |
| **구체성 SPECIFICITY** | 숫자·이름·금액이 있는가 | 숫자, 수사+단위("세 줄"), "1,800만 원" |
| **걸린 것 STAKES** | 잃을 것이 있는가 | 그만·실패·손해·후회·비밀·안/못·금액 |
| **앞배치 FRONTLOAD** | 핵심이 문장 앞에 있는가 | 1~3번째 어절이면 100, 7번째부터 40 |
| **겨냥 ADDRESS** | 한 사람에게 말하는가 | 당신·여러분·-세요 100 / 1인칭 70 / 주어 생략 평서문 62 / 3인칭 35 |

**26개 공식 분류**: `data/hooks-ko.json`의 `classify_order`(구체적인 것부터)를 훑어
`match_ko`(한국어)와 `match`(영어)를 봅니다. 못 맞히면 "분류 안 됨"이라고 말합니다. 이게 정상입니다.
실제 릴스의 절반은 공식이 아니라 그냥 이야기입니다.

**감점 8개**: 대상 없는 "여러분", "알고 계셨나요?", "정말 중요합니다", "요즘 핫한", 광고체,
훅에서의 팔로우 요청, "~인 것 같아요", "무조건·100% 보장". 항목별 −4에서 −6, 최대 −12.

**치명(dealbreaker) 5+5개**: 인사로 시작, 자기소개로 시작, "이번 영상에서는", "지금부터 알려드릴게요",
"스크롤 멈추지 마세요", 훅 안의 해시태그·이모지. 하나당 −15.

```bash
$ python3 scripts/hookscore.py --hook "계약서 한 줄 빠뜨려서 1,800만 원 날렸습니다."
  길이    100.0   18음절, 28자, ~3.6초
  구체성  100.0   구체적 근거 2개: 한 줄, 1,800만
  걸린 것  70.0   긴장 표지 1개: 금액
  앞배치   70.0   핵심이 5번째, 앞으로 당길 수 있음
  겨냥     62.0   주어가 생략된 화자 경험으로 읽힘
  합계     73.0 STRONG
  공식  #1 비용 고백 — 주의: 숫자가 아닌 비용은 금액이 아닙니다.
```

### 5-2. `beats.py` — 대본을 초 단위로

```bash
python3 scripts/beats.py examples/script-30s-ko.txt --target 30
python3 scripts/beats.py script.txt --sps 5.5          # 내 말이 빠르면
```

한국어는 **음절 수 ÷ 초당 음절 수(기본 5.0 = 분당 300자)** 로 시간을 잽니다.
영어는 단어/분(기본 165). 숫자는 토큰당 2음절로 근사합니다.

네 가지를 잡습니다.
1. 훅이 3초를 넘음 → "15음절 이하로 줄이세요"
2. 한 비트가 4초를 넘음 → 화면을 바꾸거나 줄을 나누세요
3. 구체적인 것이 없는 비트 3개 연속
4. 마지막이 훅으로 돌아오지 않음(루프 없음)

```bash
비트 시트  ·  146음절  ·  ~29.2초 (5.0음절/초 기준)  ·  목표 30.0초
  0:00.0   3.4s  HOOK   여기 3년 된 릴스 대본이 하나 있습니다.
                        ^ 훅이 3.4초, 3초를 넘음
  0:03.4   3.2s         첫 문장은 늘 안녕하세요 여러분입니다.
  ...
  0:22.4   3.2s         지금 쓰는 릴스는 이렇게 탄생한 겁니다.
  0:25.6   3.6s  CTA    다음 편에는 그 세 줄을 그대로 보여드립니다.
  - 1번 비트를 말하는 데 3.4초 걸립니다. 15음절 이하로 줄이세요.
  - 6, 7번 비트가 4초를 넘습니다. 정지 화면이 사람이 나가는 자리입니다.
  - 길이가 목표 안에 있습니다 (29.2초 / 목표 30.0초).
```

### 5-3. `caption.py` — 125칸 미리보기 + 검사

```bash
python3 scripts/caption.py caption.txt
python3 scripts/caption.py caption.txt --keywords "프로필 이름,릴스 운영"
python3 scripts/caption.py caption.txt --truncate 100
```

**한국어 보정**: 인스타의 125자는 픽셀 폭 기준이라 한글은 라틴 문자보다 두 배 넓습니다.
그래서 기본값을 **표시 폭 125칸(한글 1자 = 2칸, 한글만이면 약 62자)** 으로 잡았습니다.
영어만 있으면 원문과 똑같이 125자입니다.

```bash
  피드에 보이는 부분 (표시 폭 기준)
  +------------------------------------------------------+
  | 프로필 이름 칸 하나만 바꿨더니 팔로우가 세 배 늘었습 |
  | 니다.                                                |
  ...
  +----------------------------------------- ... 더 보기 +

  PASS  길이       262 / 2200자
  PASS  첫 줄      첫 줄 57칸, 통째로 보입니다
  WARN  첫 줄      인사나 시기 언급으로 시작합니다   ← 나쁜 캡션에서
  PASS  훅 구체성   보이는 구간에 숫자·이름 2개
  FAIL  해시태그   10개, 인스타 상한 5개 초과
  WARN  링크       캡션은 클릭되지 않습니다
  PASS  요청       요청 하나: 댓글 키워드
  판정  REVIEW / READY / FIX
```

**해시태그 상한은 5개**입니다(인스타가 2025-12-18에 30개에서 내렸습니다). 넘으면 FAIL.
한국어 일반 태그(#소통 #맞팔 #좋반 #일상 #추천 …)는 "아무것도 설명하지 않는 태그"로 WARN입니다.

**요청(CTA)은 하나.** "댓글로 알려주세요"는 한 번만 셉니다(겹치는 매치 제거). 두 개면 WARN — 두 개는 없음과 같습니다.

### 5-4. `humanize.py` — 기계 흔적 제거

```bash
python3 scripts/humanize.py draft.txt --report
python3 scripts/humanize.py draft.txt -o clean.txt --report
python3 scripts/humanize.py draft.txt --json
```

세 단계로 지웁니다.

1. **보이지 않는 문자 22종** — 제로폭 공백·조이너, 워드 조이너, 소프트 하이픈, BOM, 유니코드 태그 문자,
   **한글 채움 문자(U+3164, U+FFA0, U+115F, U+1160)**. 복사·붙여넣기에서 살아남고 편집기에서 안 보입니다.
2. **타이포그래피** — 줄표(—)→쉼표, 붙임표(–)→하이픈, 굽은따옴표→곧은따옴표, 말줄임표→세 점,
   전각 문장부호(，．！？％（）)→반각. **가운뎃점(·)은 한국어 정상 표기라 남깁니다**(디자인·AI).
3. **상투어** — 사전 180단어·130표현. 한국어 항목은 **조사를 붙여 잡고 조사를 보존**합니다
   ("솔루션을" → "해결책을", "다양한" → "여러"). 링크 안은 건드리지 않습니다.

```bash
$ python3 scripts/humanize.py examples/draft-ai-ko.txt --report
기계 흔적 18개 제거, 문장 구조 1종 표시(직접 고칠 것)
1. 보이지 않는 문자   1x U+200B ZERO WIDTH SPACE → delete, 1x U+FFA0 한글 채움 문자 → delete ...
2. 타이포그래피       1x — EM DASH → ,
3. 상투어 사전        1x 결론적으로 → (삭제), 1x 다양한 → 여러, 1x 솔루션 → 해결책 ...
4. 문장 구조          단정 회피(hedging) — 확신이 있으면 단정하세요
```

**구조는 고치지 않습니다.** 3개 나열, "X가 아니라 Y", 해시태그 벽, 이모지 불릿, 어미 통일은
표시만 합니다. 문장 모양을 바꾸는 건 판단이라 정규식이 아니라 사람 몫입니다.

### 5-5. `detect.py` — AI 흔적 5항목

```bash
python3 scripts/detect.py draft.txt
python3 scripts/detect.py before.txt after.txt      # 전/후 델타
```

```bash
  문장 리듬   BURSTINESS   82.5  문장 11개, 길이 변동 0.42 (어절 기준, 0.40 이상이 사람 같음)
  구체성     SPECIFICITY 100.0  구체적 표지 6개, 100어절당 10.0개
  상투어     SLOP         100.0  상투어 0개
  지문      FINGERPRINT  100.0  보이지 않는 문자 0개, 줄표 0개
  목소리     VOICE         69.0  어미 종류 4가지, 인칭 표지 1.7
  총점      HUMAN SCORE   82.5   PASS
```

한국어에서 **VOICE는 '어미의 다양성'** 을 봅니다. 기계는 `~습니다/~합니다`로 끝맺기를 통일하고,
사람은 `~요/~는데/~거든/~잖아`를 섞습니다. 한 종류가 70%를 넘고 2종류 이하면 감점입니다.
(합니다체 낭독 자체는 벌하지 않습니다 — 나레이션 채널은 그게 정상입니다.)

**판정**: 총점 70 이상 **그리고** 모든 항목 55 이상이면 PASS. 하나라도 무너지면 REVIEW/FLAGGED.
탐지기는 신호 하나로 판정하기 때문입니다.

---

## 6. 한국어판에서 바꾼 것

| 항목 | 원문(영어) | 한국어판 | 왜 |
|---|---|---|---|
| 발화 시간 | 단어 수 ÷ 165 | 음절 수 ÷ 5.0(분당 300자) + 영어 단어 | 한국어는 어절 길이가 제각각 |
| 비트 분할 | `.!?` | `.!?。？！` + 음절 기준 | 한국어 문장부호·길이 |
| 구체성 | 숫자·대문자 고유명사 | 숫자 + **수사+단위("세 줄")** + 금액 | 한국어는 수사를 소리 내어 씀 |
| 걸린 것 | 영어 부정·손실 어휘 | 한국어 표지 + **안/못** 부정 | "안 붙는다"가 긴장 |
| 겨냥 | you/your | 당신·여러분·-세요 + **주어 생략 평서문 62점** | 한국어는 주어를 자주 뺌 |
| 훅 공식 | 26개 영어 | 26개 한국어 템플릿·예시·`match_ko` + 감점 8 | 그대로 번역하면 말이 안 됨 |
| AI투 사전 | 154항목 | +한국어 84단어·72표현·15구조 | 번역투("~에 대해", "결론적으로") |
| 조사 처리 | `\b` 단어 경계 | 조사 꼬리 인식 + **조사 보존 치환** | "솔루션을"을 놓치지 않으려고 |
| 보이지 않는 문자 | 18종 | +한글 채움 문자 4종 = 22종 | 한국어 텍스트 워터마크 |
| 타이포 | 이모지·줄표 | +전각 문장부호, **가운뎃점은 보존** | 디자인·AI 표기 |
| 캡션 창 | 125자 | **표시 폭 125칸**(한글 2칸 ≈ 62자) | 한글은 두 배 넓음 |
| 해시태그 | 5개 상한 | 5개 + 한국어 일반 태그 목록 | #소통 #맞팔 |
| AI 판정 | 5항목 | 5항목 유지, VOICE=어미 다양성 | 한국어의 기계체는 어미 |

---

## 7. 검증 결과

전체 로그: [`docs/test-run.txt`](docs/test-run.txt) · 재실행: `bash docs/run-tests.sh`

| # | 항목 | 결과 |
|---|---|---|
| 1 | `hookscore.py --hook` (한국어 단일) | **통과** — 5항목·총점·공식·감점 출력 |
| 2 | `hookscore.py` 8개 순위 | **통과** — 좋은 훅 73.0/69.2, 인사·스크롤 훅 24.9/0.0 |
| 3 | `hookscore.py --json` | **통과** — `checks/flags/formula/penalties/score/verdict/weakest` |
| 4 | `beats.py` 한국어 30초 대본 | **통과** — 146음절 29.2초, 훅 3.4초·비트 4.4초 플래그 |
| 5 | `beats.py` 영어 대본 | **통과** — 영어 헤더로 전환 |
| 6 | `caption.py` 좋은 캡션 | **통과** — READY, 표시 폭 125칸 안에서 노출 |
| 7 | `caption.py` 나쁜 캡션 | **통과** — FIX, 해시태그 10개 FAIL·인사 첫 줄 WARN·요청 다수 WARN |
| 8 | `caption.py --json` | **통과** — `visible_chars / visible_units / verdict` |
| 9 | `humanize.py` 한국어 AI 초안 | **통과** — 보이지 않는 문자·줄표·상투어 제거, 구조 표시 |
| 10 | `humanize.py` 타이포그래피 | **통과** — 전각→반각, 가운뎃점 보존(`디자인·AI`) |
| 11 | `humanize.py --json` | **통과** — `{text, report}` |
| 12 | `detect.py` 전/후 비교 | **통과** — 델타 출력 |
| 13 | `detect.py` 한국어 좋은 캡션 | **통과** — 5항목·총점·판정 |
| 14 | `detect.py --json` | **통과** — `checks/human_score/source/verdict` |
| 15 | `detect.py` 영어 초안 | **통과** — 영어 상투어 밀도 검출 |
| 16 | 26개 공식 분류 표본 | **통과** — 조건·비용·아무도 안 알려준 것 등 분류 |
| 17 | 실제 인스타 게시·자동화 | **하지 않음(설계)** |

### 아직 확인하지 않은 것 (정직하게)

- 한국어 채점 기준은 **원문의 영어 측정(AUC 등)을 다시 검증한 것이 아닙니다.** 음절 5.0/초,
  이상 길이 2.0~4.4초 같은 값은 한국어 낭독 기준(분당 300자)에서 온 추정입니다.
  첫 20편을 찍으면서 `--sps`를 본인 속도로 맞추세요.
- 공식 분류는 원문과 마찬가지로 **자주 포기합니다.** 실제 훅의 절반은 공식이 아닙니다.
- `detect.py`는 GPTZero·카피킬러가 아닙니다. 같은 신호를 보는 로컬 휴리스틱이고,
  "탐지 불가"를 약속하지 않습니다.
- 실제 인스타 UI에서의 125칸 절단은 기기·폰트·줄바꿈에 따라 조금씩 다릅니다. 여유를 두세요.

---

## 8. 하지 않는 것

- **게시·예약·자동 댓글·자동 DM·팔로우 자동화를 하지 않습니다.** 인스타그램 이용약관 위반이고 계정이 제한됩니다.
  키워드 자동 답장만 예외이고, 그것도 인스타 공식 도구·승인 파트너로만, **상대가 먼저 댓글을 남겼을 때** 동작합니다.
- **`ig-viral`은 읽습니다, 긁지 않습니다.** 계정 10개 남짓, 사람 속도, 사용자가 자기 브라우저로. 비밀번호를 묻지 않습니다.
- **수치를 지어내지 않습니다.** 숫자가 없으면 `{{your number}}`로 남기고 표시합니다.
- **탐지기 판정을 대신하지 않습니다.** 원문의 고지 그대로입니다.

## 9. 자주 막히는 곳

| 증상 | 원인 | 해결 |
|---|---|---|
| 시간이 실제와 다르다 | 낭독 속도 차이 | `--sps 5.5`(빠름) / `--sps 4.5`(느림). 한 번 재서 고정 |
| 좋은 훅이 60점대에 머문다 | 겨냥 항목 | 주어를 살리거나 "당신/여러분"을 넣고 재실행 |
| 상투어가 지워지지 않는다 | 사전에 없음 | `data/slop-ko.json`에 추가(한국어는 `"ko": true`), 또는 `scripts/tools/build_lexicon.py`의 `KO_WORDS`에 넣고 재실행 |
| 내 말투 단어가 지워진다 | 사전 과잉 | 그 항목을 지우세요. 사전은 편집하라고 있는 파일입니다 |
| 캡션이 한국어인데 125자가 다 보인다 | 표시 폭 계산 | 정상입니다. 박스는 폭 기준, 글자 수는 `길이` 항목이 따로 셉니다 |
| `kotext` 모듈을 못 찾는다 | 스크립트만 복사 | `kotext.py`와 `data/`를 같이 복사 |

---

## 10. 출처·라이선스

- 원문: [Jakeschincariol/instagram-agent-skill](https://github.com/Jakeschincariol/instagram-agent-skill) — MIT, © Jake Schincariol ([opusjake.ai](https://opusjake.ai))
- 한국어판: 위 MIT 조건에 따라 수정·재배포합니다. 원문의 저작권 고지를 `LICENSE`에 그대로 두고,
  한국어 보정분의 저작권을 한 줄 더했습니다.
- 원문이 밝힌 측정(AUC 0.83 / 0.56, 훅 74개)은 **영어 쇼츠 기준**입니다. 한국어판은 그 수치를 주장하지 않습니다.
- 이슈·수정 제안은 [Issues](https://github.com/surlah/instagram-agent-ko/issues)로. 한국어로 쓰셔도 됩니다.
