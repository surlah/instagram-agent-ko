#!/usr/bin/env python3
"""slop-ko.json 생성기 — 원문 영어 사전(skills/ig-human/slop.json) + 한국어 AI투·번역투 병합.

사전을 고칠 때는 두 가지 방법이 있습니다.
  1) scripts/data/slop-ko.json을 직접 편집 (간단)
  2) 이 파일의 KO_WORDS/KO_PHRASES/KO_STRUCTURES에 추가하고 다시 실행 (영어 원문 갱신도 같이 반영)
실행: python3 scripts/tools/build_lexicon.py
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(ROOT, "skills", "ig-human", "slop.json")
OUT = os.path.join(ROOT, "scripts", "data", "slop-ko.json")

base = json.load(open(SRC, encoding="utf-8"))

KO_WORDS = [
    # 동사·서술
    ("활용하세요", "쓰세요", "verbs"), ("활용합니다", "씁니다", "verbs"),
    ("활용하면", "쓰면", "verbs"), ("활용한", "쓴", "verbs"),
    ("제공합니다", "줍니다", "verbs"), ("제공하세요", "드리세요", "verbs"),
    ("진행합니다", "합니다", "verbs"), ("진행하세요", "하세요", "verbs"),
    ("도출했습니다", "뽑았습니다", "verbs"), ("도출", "뽑기", "verbs"),
    ("최적화된", "맞춘", "verbs"), ("최적화", "정리", "verbs"),
    ("극대화", "최대한", "verbs"), ("고도화", "다듬기", "verbs"),
    ("강조합니다", "말합니다", "verbs"), ("시사합니다", "보여줍니다", "verbs"),
    # 형용사
    ("혁신적인", "새로운", "adjectives"), ("획기적인", "새로운", "adjectives"),
    ("압도적인", "큰", "adjectives"), ("폭발적인", "큰", "adjectives"),
    ("놀라운", "대단한", "adjectives"), ("매력적인", "끌리는", "adjectives"),
    ("효율적인", "빠른", "adjectives"), ("체계적인", "정리된", "adjectives"),
    ("전문적인", "제대로 된", "adjectives"), ("다채로운", "여러", "adjectives"),
    ("풍부한", "많은", "adjectives"), ("심층적인", "깊은", "adjectives"),
    ("완벽한", "제대로 된", "adjectives"), ("차별화된", "다른", "adjectives"),
    ("최상의", "가장 좋은", "adjectives"), ("강력한", "센", "adjectives"),
    ("유용한", "쓸모 있는", "adjectives"), ("직관적인", "알아보기 쉬운", "adjectives"),
    ("간편한", "쉬운", "adjectives"), ("편리한", "쉬운", "adjectives"),
    ("손쉬운", "쉬운", "adjectives"), ("방대한", "큰", "adjectives"),
    ("무한한", "끝없는", "adjectives"), ("다양한", "여러", "adjectives"),
    ("수많은", "많은", "adjectives"), ("뛰어난", "좋은", "adjectives"),
    ("탁월한", "좋은", "adjectives"), ("치명적인", "큰", "adjectives"),
    ("획일적인", "비슷한", "adjectives"), ("막강한", "센", "adjectives"),
    # 명사
    ("솔루션", "해결책", "nouns"), ("인사이트", "통찰", "nouns"),
    ("프로세스", "과정", "nouns"), ("니즈", "필요", "nouns"),
    ("퍼널", "흐름", "nouns"), ("임팩트", "영향", "nouns"),
    ("디테일", "세부", "nouns"), ("밸류", "가치", "nouns"),
    ("리소스", "자원", "nouns"), ("스케줄", "일정", "nouns"),
    ("로드맵", "계획", "nouns"), ("프레임워크", "틀", "nouns"),
    ("패러다임", "방식", "nouns"), ("에코시스템", "환경", "nouns"),
    ("시너지", "맞물림", "nouns"), ("인프라", "기반", "nouns"),
    ("케이스", "사례", "nouns"), ("꿀팁", "팁", "nouns"),
    ("필수템", "필수품", "nouns"), ("인생템", "잘 쓰는 것", "nouns"),
    # 연결어·부사
    ("따라서", "그래서", "connectives"), ("그러므로", "그래서", "connectives"),
    ("그러나", "하지만", "connectives"), ("또한", "그리고", "connectives"),
    ("나아가", "그리고", "connectives"), ("게다가", "거기에", "connectives"),
    ("더욱이", "거기에", "connectives"), ("즉", "결국", "connectives"),
    ("예컨대", "예를 들어", "connectives"), ("아울러", "그리고", "connectives"),
    ("매우", "아주", "connectives"), ("대단히", "아주", "connectives"),
    ("상당히", "꽤", "connectives"), ("굉장히", "아주", "connectives"),
    ("지극히", "아주", "connectives"), ("극히", "아주", "connectives"),
    ("다소", "조금", "connectives"), ("무수히", "아주 많이", "connectives"),
]

KO_PHRASES = [
    # 도입 (openers)
    ("결론적으로", "", "openers"), ("요약하자면", "", "openers"),
    ("정리하자면", "", "openers"), ("이에 따라", "그래서", "openers"),
    ("이를 통해", "이걸로", "openers"), ("이와 같이", "이렇게", "openers"),
    ("다시 말해", "", "openers"), ("바꿔 말하면", "", "openers"),
    ("말하자면", "", "openers"), ("쉽게 말해", "", "openers"),
    ("여러분도 아시다시피", "", "openers"), ("잘 알려져 있듯이", "", "openers"),
    ("누구나 알다시피", "", "openers"), ("지금부터", "", "openers"),
    ("지금부터 알려드리겠습니다", "", "openers"), ("이번 영상에서는", "", "openers"),
    ("오늘 영상에서는", "", "openers"), ("본격적으로", "", "openers"),
    ("먼저 알아보겠습니다", "", "openers"), ("살펴보겠습니다", "봅니다", "openers"),
    ("알아보겠습니다", "봅니다", "openers"),
    ("소개해 드리겠습니다", "보여드립니다", "openers"),
    ("정리해 보겠습니다", "정리합니다", "openers"),
    ("도움이 되셨다면", "", "openers"), ("도움이 되었길 바랍니다", "", "openers"),
    ("시사하는 바가 큽니다", "", "openers"), ("중요한 것은", "핵심은", "openers"),
    ("핵심 포인트는", "핵심은", "openers"),
    ("핵심은 다음과 같습니다", "핵심은 이렇습니다", "openers"),
    ("다음과 같습니다", "이렇습니다", "openers"),
    ("위와 같이", "이렇게", "openers"), ("아래와 같이", "이렇게", "openers"),
    ("다양한 방법으로", "여러 방법으로", "openers"),
    ("긍정적인 영향을 미칩니다", "좋아집니다", "openers"),
    ("부정적인 영향을 미칩니다", "나빠집니다", "openers"),
    ("큰 도움이 됩니다", "도움이 됩니다", "openers"),
    ("필수적입니다", "필요합니다", "openers"),
    ("효과적입니다", "좋습니다", "openers"),
    ("권장드립니다", "추천합니다", "openers"),
    ("고려해 보시기 바랍니다", "생각해 보세요", "openers"),
    ("확인하시기 바랍니다", "확인해 보세요", "openers"),
    ("참고하시기 바랍니다", "참고하세요", "openers"),
    ("명심하시기 바랍니다", "기억하세요", "openers"),
    # 인스타 특유의 도입·마무리
    ("스크롤 내리지 마세요", "", "openers"),
    ("스크롤 멈추지 마세요", "", "openers"),
    ("끝까지 보세요", "", "openers"), ("마지막까지 보세요", "", "openers"),
    ("놓치지 마세요", "", "closers"),
    ("지금 바로 확인해 보세요", "", "closers"),
    ("지금 바로 시작해 보세요", "", "closers"),
    ("더 이상 고민하지 마세요", "", "closers"),
    ("여러분의 선택입니다", "", "closers"),
    ("생각해 볼 문제입니다", "", "closers"),
    ("한 번쯤 고민해 볼 만합니다", "", "closers"),
    ("다음에 또 만나요", "", "closers"),
    ("이상으로 마치겠습니다", "", "closers"),
    ("긴 글 읽어주셔서 감사합니다", "", "closers"),
    ("끝까지 읽어주셔서 감사합니다", "", "closers"),
    ("도움이 되셨다면 공유해 주세요", "", "closers"),
    ("팔로우하고 더 보기", "", "closers"),
    ("태그해서 알려주세요", "", "closers"),
    ("주변에 공유해 주세요", "", "closers"),
    ("저장해 두고 나중에 보세요", "", "closers"),
    # 유행어·상투어 (nouns/connectives)
    ("요즘 뜨는", "요즘 인기 있는", "openers"),
    ("요즘 대세인", "요즘 인기 있는", "openers"),
    ("베스트 프랙티스", "잘 쓰는 방법", "nouns"),
    ("킬러 콘텐츠", "핵심 콘텐츠", "nouns"),
    ("게임 체인저", "판을 바꾼 것", "nouns"),
    ("액션 플랜", "할 일", "nouns"),
    ("핫한", "인기 있는", "adjectives"),
    ("역대급", "아주 좋은", "adjectives"),
    ("미친 퀄리티", "좋은 퀄리티", "adjectives"),
]

KO_STRUCTURES = [
    ("not-just-ko", r"(?i)(단순한|그냥)\s*\S+\s*(이|가)\s*아니라[^.!?\n]{2,40}(입니다|이에요|예요|거든요)",
     "‘X가 아니라 Y’ 뒤집기", "정말 하려는 말 한 가지만 남기세요. 앞 절반은 삭제."),
    ("not-only-ko", r"(?i)\S+\s*(일|을)\s*뿐만\s*아니라[^.!?\n]{2,40}(도|까지)",
     "‘~뿐만 아니라 ~도’", "두 문장으로 나누거나 약한 쪽을 버리세요."),
    ("isnt-about-ko", r"(?i)(그건|이건)\s*\S+\s*문제가\s*아니라[^.!?\n]{2,40}문제",
     "‘X 문제가 아니라 Y 문제’", "Y부터 말하세요. 뒤집는 구조가 티입니다."),
    ("result-question-ko", r"(?m)^\s*(결과는|핵심은|문제는|반전은|정답은)\?\s*$",
     "한 단어 수사적 질문 줄", "따로 떼지 말고 바로 답을 붙여 쓰세요."),
    ("heres-what-ko", r"(?i)(배운\s*점은|느낀\s*점은)\s*(다음과\s*같습니다|이렇습니다)",
     "‘배운 점은 이렇습니다’", "교훈을 바로 말하세요. 예고를 빼세요."),
    ("triad-ko", r"(?m)^[^.!?\n]{2,30},\s*[^.!?\n]{2,30},\s*[^.!?\n]{2,30}(입니다|예요|습니다|어요)\.",
     "3개 나열 리듬", "2개나 4개로. 3개는 모델이 가장 좋아하는 리듬입니다."),
    ("emoji-bullets-ko", r"(?m)^\s*[\U0001F300-\U0001FAFF✅➡⬅✔✨]\s*\S",
     "이모지 불릿 목록", "하이픈이나 줄바꿈을 쓰세요. 캡션에서 가장 템플릿처럼 보이는 부분입니다."),
    ("hashtag-wall-ko", r"(?:#\w+[ \t]*){5,}",
     "해시태그 벽(5개 이상)", "인스타는 2025-12-18부터 게시물당 5개가 상한입니다. 3개면 충분합니다."),
    ("as-ai-ko", r"(?i)(AI로서|인공지능\s*비서로서|언어\s*모델로서)",
     "모델 자기 언급", "그 문장을 지우세요."),
    ("essay-closer-ko", r"(?im)^\s*(결론적으로|이상으로|마무리하겠습니다|정리하겠습니다)",
     "에세이 마무리 도입", "게시물에는 결론 단락이 필요 없습니다."),
    ("engagement-bait-ko", r"(?i)(어떠세요\?|어떻게\s*생각하세요\?|공감하시나요\?|여러분은\?)\s*$",
     "반사적 참여 유도", "바로 위 내용에만 해당하는, 나만 할 수 있는 질문을 하세요."),
    ("stop-scroll-ko", r"(?im)^\s*(스크롤\s*내리지\s*마|스크롤\s*멈추|잠깐만\s*멈춰)",
     "‘스크롤 멈추지 마세요’ 도입", "멈추게 하는 것은 요청이 아니라 주장 그 자체여야 합니다."),
    ("in-this-video-ko", r"(?i)(이번\s*영상에서는|오늘\s*영상에서는|지금부터\s*알려\s*드릴|이\s*영상에서\s*보여\s*드릴)",
     "영상 예고 도입", "지우고 결론부터 시작하세요. 첫 2초가 전부를 정합니다."),
    ("follow-bait-ko", r"(?i)(팔로우\s*눌러|좋아요\s*눌러|구독\s*눌러|태그해서\s*알려|저장해\s*두고\s*나중에)",
     "반사적 팔로우·태그 요청", "이 게시물이 실제로 벌어 줄 한 가지 행동만 요청하세요."),
    ("hedge-ko", r"(?i)(것\s*같습니다|것\s*같아요|것으로\s*보입니다|수\s*있을\s*것입니다)",
     "단정 회피(hedging)", "확신이 있으면 단정하세요. 캡션에서 ‘~인 것 같아요’는 정보를 지웁니다."),
]

KO_TYPO = [
    {"from": "，", "name": "FULLWIDTH COMMA", "to": ",", "ko": True},
    {"from": "．", "name": "FULLWIDTH FULL STOP", "to": ".", "ko": True},
    {"from": "！", "name": "FULLWIDTH EXCLAMATION", "to": "!", "ko": True},
    {"from": "？", "name": "FULLWIDTH QUESTION", "to": "?", "ko": True},
    {"from": "：", "name": "FULLWIDTH COLON", "to": ":", "ko": True},
    {"from": "；", "name": "FULLWIDTH SEMICOLON", "to": ";", "ko": True},
    {"from": "（", "name": "FULLWIDTH PAREN OPEN", "to": "(", "ko": True},
    {"from": "）", "name": "FULLWIDTH PAREN CLOSE", "to": ")", "ko": True},
    {"from": "～", "name": "FULLWIDTH TILDE", "to": "~", "ko": True},
    {"from": "∼", "name": "TILDE OPERATOR", "to": "~", "ko": True},
    {"from": "⋯", "name": "MIDLINE HORIZONTAL ELLIPSIS", "to": "...", "ko": True},
    {"from": "。", "name": "IDEOGRAPHIC FULL STOP", "to": ".", "ko": True},
    {"from": "％", "name": "FULLWIDTH PERCENT", "to": "%", "ko": True},
    {"from": "＃", "name": "FULLWIDTH NUMBER SIGN", "to": "#", "ko": True},
    {"from": "＆", "name": "FULLWIDTH AMPERSAND", "to": "&", "ko": True},
    {"from": "＋", "name": "FULLWIDTH PLUS", "to": "+", "ko": True},
    {"from": "\u3000", "name": "IDEOGRAPHIC SPACE", "to": " ", "ko": True},
]

KO_INVISIBLE = [
    {"cp": "U+3164", "name": "HANGUL FILLER (한글 채움 문자)", "action": "delete"},
    {"cp": "U+FFA0", "name": "HALFWIDTH HANGUL FILLER", "action": "delete"},
    {"cp": "U+115F", "name": "HANGUL CHOSEONG FILLER", "action": "delete"},
    {"cp": "U+1160", "name": "HANGUL JUNGSEONG FILLER", "action": "delete"},
]

out = {
    "version": "3-ko",
    "note": (
        "원문 영어 AI투 사전(154개 항목)에 한국어 AI투·번역투를 더한 합본입니다. "
        "words/phrases는 자동 치환, structures는 플래그만 합니다(문장 모양은 판단이 필요해서). "
        "한국어 항목은 'ko': true이며, 조사가 붙은 형태('솔루션을')도 잡고 조사는 보존합니다. "
        "가운뎃점(·)은 한국어에서 정상 표기라 치환 목록에서 뺐습니다. "
        "원문: Jakeschincariol/instagram-agent-skill (MIT)."
    ),
    "invisible": base["invisible"] + KO_INVISIBLE,
    # 가운뎃점(·)은 한국어에서 정상 표기(디자인·AI)라 치환 목록에서 뺍니다.
    "typographic": [t for t in base["typographic"] if t["from"] != "·"] + KO_TYPO,
    "words": base["words"] + [
        {"find": f, "replace": r, "family": fam, "ko": True} for f, r, fam in KO_WORDS
    ],
    "phrases": base["phrases"] + [
        {"find": f, "replace": r, "family": fam, "ko": True} for f, r, fam in KO_PHRASES
    ],
    "structures": base["structures"] + [
        {"id": i, "regex": rx, "name": n, "fix": fix, "ko": True} for i, rx, n, fix in KO_STRUCTURES
    ],
}

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=2)

print("words", len(out["words"]), "phrases", len(out["phrases"]),
      "structures", len(out["structures"]), "invisible", len(out["invisible"]),
      "typographic", len(out["typographic"]))
print("bytes", os.path.getsize(OUT))
