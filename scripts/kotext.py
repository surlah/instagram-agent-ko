#!/usr/bin/env python3
"""
kotext.py - 한국어·영어 겸용 텍스트 유틸.

hookscore.py / beats.py / caption.py / humanize.py / detect.py가 같이 씁니다.
이 파일이 없으면 나머지 스크립트는 실행되지 않습니다(같은 폴더에 두세요).

한국어는 영어처럼 '단어 수 ÷ 분당 단어 수'로 시간을 잴 수 없습니다.
띄어쓰기 단위(어절)는 길이가 제각각이고, 실제 발화 길이를 결정하는 것은
음절 수이기 때문입니다. 그래서 이 모듈은 **음절 수 ÷ 초당 음절 수**로
발화 시간을 계산합니다.

기본값 근거
  - 한국어 낭독 5.0음절/초 = 분당 300자(한국어 방송·낭독의 흔한 기준).
    본인 속도가 다르면 `--sps`로 재서 넣으세요.
  - 영어 165단어/분 (원문 스크립트 기본값).
  - 숫자는 읽는 방식이 제각각이라 토큰당 2음절로 근사합니다("18,000" → "만 팔천").
    정확한 값이 필요하면 `--sps`로 본인 속도를 재서 넣으세요.
"""

import json
import os
import re
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")

DEFAULT_SPS = 5.0      # 한국어 음절/초
DEFAULT_WPM = 165.0    # 영어 단어/분

HANGUL = re.compile(r"[\uac00-\ud7a3]")
HANGUL_RUN = re.compile(r"[\uac00-\ud7a3]+")
LATIN = re.compile(r"[A-Za-z][A-Za-z'’\-]*")
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
UNIT_RE = re.compile(r"[\uac00-\ud7a3]+|[A-Za-z][A-Za-z'’\-]*|\d[\d,]*(?:\.\d+)?")
PUNCT_ONLY = re.compile(r"^[\s\W_]+$")
SENT_SPLIT = re.compile(r"[^.!?。？！\n]+[.!?。？！]*")

# 조사·어미. 어절을 비교할 때 떼어 냅니다(루프 검사·반복 검사).
JOSA = sorted([
    "에서는", "에게서", "이라고", "이라는", "으로는", "에서도", "한테서",
    "에서", "에게", "으로", "라고", "부터", "까지", "처럼", "보다", "만큼",
    "조차", "마저", "밖에", "한테", "께서", "이랑", "하고", "이든", "든지",
    "은", "는", "이", "가", "을", "를", "의", "에", "도", "로", "와", "과",
    "만", "랑", "야", "요", "죠", "네",
], key=len, reverse=True)


# ---------------------------------------------------------------- 기본 판정

def has_hangul(text):
    return bool(HANGUL.search(text))


def hangul_ratio(text):
    """글자 중 한글 비율. 0.5 이상이면 한국어 문장으로 봅니다."""
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return 0.0
    return len([c for c in letters if HANGUL.match(c)]) / len(letters)


def is_korean(text):
    return hangul_ratio(text) >= 0.4


# 구체적 근거로 세는 단위와 수사.
CONCRETE_UNITS = (
    "개", "명", "번", "초", "분", "시간", "일", "주", "개월", "년", "원", "만원",
    "억", "달러", "퍼센트", "프로", "배", "권", "장", "컷", "자", "위", "층", "호",
    "가지", "줄", "편", "회",
)
NUMERAL_HEADS = {
    "열", "스물", "서른", "마흔", "쉰", "예순", "일흔", "여든", "아흔", "백", "천",
    "만", "억", "조", "반", "두", "세", "네", "다섯", "여섯", "일곱", "여덟", "아홉",
    "한",
}
NUM_TOKEN = re.compile(r"\d[\d,]*(?:\.\d+)?")


def concrete_markers(text):
    """구체적 근거 목록: 숫자, 수사+단위('세 줄'), 단위로 끝나는 어절('30개월')."""
    toks = [t.strip(".,!?\"'()[]…·") for t in eojeol(text)]
    found = []
    for i, core in enumerate(toks):
        if not core:
            continue
        if NUM_TOKEN.search(core):
            found.append(core)
            continue
        if core in NUMERAL_HEADS:
            nxt = toks[i + 1] if i + 1 < len(toks) else ""
            if nxt and any(nxt.startswith(u) for u in CONCRETE_UNITS):
                found.append(core + " " + nxt)
            continue
        # 단위로 끝나는 어절은 앞부분이 숫자나 수사일 때만 인정합니다.
        # ('30개월'은 O, '아주'는 주로 끝나지만 X)
        for u in CONCRETE_UNITS:
            if not core.endswith(u) or len(core) <= len(u):
                continue
            head = core[: -len(u)]
            if (NUM_TOKEN.search(head) or head in NUMERAL_HEADS
                    or any(head.startswith(n) for n in NUMERAL_HEADS if len(n) > 1)):
                found.append(core)
            break
    return found


# ---------------------------------------------------------------- 세기

def units(text):
    """(한글 음절 수, 영단어 수). 숫자 토큰은 음절 2로 환산합니다."""
    ko, en = 0.0, 0.0
    for tok in UNIT_RE.findall(text):
        if HANGUL.match(tok):
            ko += len(tok)
        elif tok[0].isdigit():
            ko += 2.0
        else:
            en += 1.0
    return ko, en


def syllables(text):
    """발화 음절 근사값(숫자·영단어 환산 포함)."""
    ko, en = units(text)
    return ko + en * 1.6


def spoken_seconds(text, sps=DEFAULT_SPS, wpm=DEFAULT_WPM):
    """이 문장을 말하는 데 걸리는 시간(초)."""
    ko, en = units(text)
    return ko / sps + en * 60.0 / wpm


def eojeol(text):
    """띄어쓰기 단위 목록. 문장부호만 있는 토큰은 뺍니다."""
    return [t for t in re.split(r"\s+", text.strip()) if t and not PUNCT_ONLY.match(t)]


def sentences(text):
    """어절 2개 이상인 문장만. 제목·한 단어 줄은 리듬 계산에서 뺍니다."""
    return [s.strip() for s in SENT_SPLIT.findall(text) if len(eojeol(s)) >= 2]


def lemma(token):
    """조사·어미를 떼어 낸 비교용 형태. '계약서에서는' -> '계약서'."""
    t = token.strip(".,!?;:\"'’“”()[]{}…·").lower()
    for j in JOSA:
        if len(t) > len(j) + 1 and t.endswith(j):
            return t[: -len(j)]
    return t


# ---------------------------------------------------------------- 화면 폭

def is_wide(ch):
    return unicodedata.east_asian_width(ch) in ("W", "F")


def width_units(text):
    """반각 1·전각 2 기준 표시 폭. 인스타 피드가 글자를 자르는 방식에 가깝습니다."""
    return sum(2 if is_wide(c) else 1 for c in text)


# ---------------------------------------------------------------- 보이지 않는 문자

INVISIBLE_BASIC = re.compile(
    "[\u200b\u200c\u200d\u2060\ufeff\u00ad\u180e\u061c\u200e\u200f"
    "\u2063\u3164\uffa0\u115f\u1160]"
)
INVISIBLE_TAG = re.compile("[\U000E0000-\U000E007F]")
INVISIBLE_SPACES = re.compile("[\u00a0\u202f\u2009\u2007\u2003\u2002]")


def strip_invisible(text, to_space=False):
    """보이지 않는 문자 제거. to_space=True면 공백으로 바꿉니다."""
    text = INVISIBLE_TAG.sub("", text)
    text = INVISIBLE_BASIC.sub(" " if to_space else "", text)
    text = INVISIBLE_SPACES.sub(" " if to_space else " ", text)
    return text


def count_invisible(text):
    """(종류별 개수 dict, 전체 개수)."""
    found = {}
    for name, pat in (
        ("zero-width/joiner/filler", INVISIBLE_BASIC),
        ("unicode tag", INVISIBLE_TAG),
        ("hard space", INVISIBLE_SPACES),
    ):
        n = len(pat.findall(text))
        if n:
            found[name] = n
    # 이름 없는 포맷 문자(Cf)도 센다. 위에서 이미 센 문자는 빼고.
    stray = [c for c in text
             if unicodedata.category(c) == "Cf"
             and not (INVISIBLE_BASIC.match(c) or INVISIBLE_TAG.match(c)
                      or INVISIBLE_SPACES.match(c))]
    if stray:
        found["other format chars"] = len(stray)
    return found, sum(found.values())


# ---------------------------------------------------------------- 데이터

# 조사 꼬리. 한국어는 어절 안에서 조사가 붙어 있어 \b로는 단어 경계를 잡을 수 없습니다.
KO_TAIL = (
    "에서는|에게서|으로는|에서도|이라는|이라고|한테서|에서|에게|으로|라고|"
    "부터|까지|처럼|보다|만큼|한테|이랑|에게|은|는|이|가|을|를|의|에|도|로|"
    "와|과|만|랑|인|한|할|하는|했다|한다|합니다|해요|이며|이고|라도|"
)
END_GUARD = r"(?=[\s.,!?\"'’”’)\]}>~·…]|$)"


def lex_pattern(find, ko=False):
    """사전 항목 하나를 정규식으로. ko=True면 조사가 붙은 형태도 잡고 조사를 보존합니다."""
    core = re.escape(find).replace(r"\ ", r"\s+")
    if ko:
        return re.compile(core + r"(?P<josa>" + KO_TAIL + r")?" + END_GUARD, re.IGNORECASE)
    return re.compile(r"\b" + core + r"\b", re.IGNORECASE)


def load_json(name):
    """scripts/data/ 아래 JSON을 읽습니다. 없으면 친절하게 실패합니다."""
    path = os.path.join(DATA, name)
    if not os.path.exists(path):
        raise SystemExit(f"데이터 파일을 찾지 못했습니다: {path}")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def load_lexicon(path=None):
    if path:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    return load_json("slop-ko.json")


def load_hooks(path=None):
    if path:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    return load_json("hooks-ko.json")


# ---------------------------------------------------------------- 출력

def bar(score, width=24):
    filled = round(max(0.0, min(100.0, score)) / 100 * width)
    return "#" * filled + "." * (width - filled)


def clamp(n, lo=0.0, hi=100.0):
    return max(lo, min(hi, n))
