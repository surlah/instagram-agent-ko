#!/usr/bin/env python3
"""
hookscore.py - 릴스 첫 문장(훅)을 다섯 가지 기준으로 채점하고, 여러 개를 비교 정렬합니다.

이것이 하는 일: 내 컴퓨터에서 텍스트만 보고 계산하는 다섯 가지 로컬 휴리스틱.
주의를 붙잡는 훅이 공통으로 가진 성질을 봅니다. 3초 안에 말할 수 있는 길이,
구체적인 근거 하나, 걸려 있는 것(손실·위험), 앞쪽에 놓인 핵심, 겨냥한 시청자.

이것이 하지 않는 일: 조회수 예측. 원문(영어판)은 실제 쇼츠 훅 74개로 재 봤고,
일부러 나쁘게 쓴 훅을 걸러내는 데는 AUC 0.83이었지만, 같은 크리에이터의
잘 된 훅과 안 된 훅을 가르는 데는 AUC 0.56(동전 던지기)이었습니다.
한국어판은 그 측정을 다시 하지 않았습니다. 그러니 이렇게 쓰세요.
"찍기 전에 명백히 약한 훅을 죽인다. 어느 쪽이 터질지는 내 리텐션 그래프를 믿는다."

각 항목은 0~100점, 높을수록 좋습니다.

사용법
  python3 hookscore.py hooks.txt              # 한 줄에 훅 하나, 순위로 정렬
  python3 hookscore.py --hook "계약서 한 줄 때문에 1,800만 원 날렸습니다."
  pbpaste | python3 hookscore.py -
  python3 hookscore.py hooks.txt --json

26개 공식 중 어느 것인지도 항상 같이 나옵니다(못 맞히면 '분류 안 됨').
"""

import argparse
import json
import re
import statistics
import sys

import kotext as kt

CHECKS = ["LENGTH", "SPECIFICITY", "STAKES", "FRONTLOAD", "ADDRESS"]
CHECK_KO = {
    "LENGTH": "길이",
    "SPECIFICITY": "구체성",
    "STAKES": "걸린 것",
    "FRONTLOAD": "앞배치",
    "ADDRESS": "겨냥",
}

NUM_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")
PROPER_RE = re.compile(r"(?<!^)\b[A-Z][a-z]{2,}\b")
HASHTAG_RE = re.compile(r"(?:^|\s)#\w+")
EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF☀-➿←-⇿️]")

# 한국어 수사·단위. '한/이/사' 같은 한 글자는 일반 단어와 겹쳐서 넣지 않습니다.
KO_NUMERALS = {
    "열", "스물", "서른", "마흔", "쉰", "예순", "일흔", "여든", "아흔",
    "백", "천", "만", "억", "조", "반", "두", "세", "네", "다섯", "여섯",
    "일곱", "여덟", "아홉", "열한", "열두", "스무",
}
KO_UNITS = (
    "개", "명", "번", "초", "분", "시간", "일", "주", "개월", "년", "원", "만원",
    "억", "달러", "퍼센트", "프로", "배", "권", "장", "컷", "자", "위", "층", "호",
    "가지", "줄", "편", "회",
)
KO_MONEY = {"원", "만원", "억", "달러", "프로", "퍼센트", "배", "개월"}

KO_STAKES = [
    "그만", "하지 마", "하지마", "안 됩", "안됩", "안 되", "못 ", "없", "없이",
    "틀렸", "틀린", "실패", "망했", "손해", "후회", "비밀", "숨겼", "감췄",
    "거짓", "낭비", "버렸", "잃", "끊", "그쳤", "포기", "늦", "아깝", "위험",
    "경고", "사고", "삭제", "잘못", "실수", "처음", "마지막", "모르", "절대",
    "대신", "근데", "하지만", "문제", "진짜", "딱", "단 ", "까지", "전에",
]
KO_STAKES_EXACT = {"안", "못", "단"}

KO_WEAK_OPENERS = [
    "안녕하세요", "여러분", "저는", "제가", "오늘은", "요즘", "그래서", "일단",
    "자,", "혹시", "이번", "먼저", "우리가", "저희", "우선", "사실", "다들",
    "많은 분들", "이 영상", "지금부터", "제 얘기는", "오늘 알려드릴",
]

KO_IMPERATIVE = re.compile(r"(세요|십시오|해라|하자|하지\s*마|하지마|보세요|드세요)\s*[.!?]?$")
KO_VIEWER = re.compile(r"(당신|여러분|너|네가|니가|님)")
KO_SELF = re.compile(r"(^|\s)(나는|내가|저는|제가|나의|내|제|우리|저희)(\s|$|는|가|의)")

DEALBREAKERS_KO = [
    (re.compile(r"^\s*안녕하세요"), "인사로 시작했습니다. 피드에 인사 들으러 온 사람은 없습니다."),
    (re.compile(r"^\s*(여러분|저는|제가)\b"), "자기소개·호명으로 시작했습니다. 1초를 비웠습니다."),
    (re.compile(r"(이번|오늘)\s*영상"), "영상 예고. 지우고 결론부터 시작하세요."),
    (re.compile(r"지금부터\s*(알려|보여|말씀)"), "예고 뒤에 본론이 옵니다. 본론을 앞으로."),
    (re.compile(r"소개해\s*드릴"), "소개 예고. 소개할 것을 먼저 보여주세요."),
    (re.compile(r"^\s*스크롤\s*(멈추|내리지)"), "‘스크롤 멈추지 마세요’. 멈추게 하는 건 요청이 아니라 주장입니다."),
    (re.compile(r"(팔로우|좋아요|구독)\s*(눌러|부탁|해\s*주)"), "훅에서 팔로우를 요청했습니다. 아직 준 게 없습니다."),
    (HASHTAG_RE, "훅에 해시태그. 해시태그는 캡션 맨 아래, 그것도 5개까지입니다."),
    (EMOJI_RE, "훅에 이모지. 훅 크기의 화면 글은 말 아니면 이모지, 둘 다는 안 됩니다."),
]

DEALBREAKERS_EN = [
    (re.compile(r"(?i)^\s*(?:stop scrolling|don'?t scroll)"),
     "Opens with \"stop scrolling\". Asking for attention proves you have not earned it."),
    (re.compile(r"(?i)\b(?:in (?:this|today'?s) (?:video|reel)|i'?m going to show you|i'?ll show you how)\b"),
     "Video preamble. Delete it and open on the payoff."),
    (re.compile(r"(?i)^\s*(?:hey |hi |what'?s up |welcome )"),
     "Greeting. Nobody came to the feed to be greeted."),
    (HASHTAG_RE, "Hashtag in the hook. Hashtags belong at the bottom of the caption, if anywhere."),
    (EMOJI_RE, "Emoji in the hook. On-screen text at hook size has room for words or for an emoji, not both."),
]


def clamp(n):
    return kt.clamp(n)


def ko_markers(text):
    """한국어 문장에서 구체적 근거(숫자·수사+단위·금액)를 찾습니다(공유 유틸)."""
    return kt.concrete_markers(text)


def check_length(text, korean):
    """훅은 엄지가 움직이기 전에 끝나야 합니다. 한국어는 음절로 잽니다."""
    if korean:
        secs = kt.spoken_seconds(text)
        syl = kt.syllables(text)
        chars = len(text.strip())
        if 2.0 <= secs <= 4.4:
            score = 100.0
        elif secs < 2.0:
            score = clamp(100 - (2.0 - secs) * 45)
        else:
            score = clamp(100 - (secs - 4.4) * 18)
        if chars > 30:            # 화면 큰 글씨 두 줄
            score -= 12
        return clamp(score), f"{syl:.0f}음절, {chars}자, 말하면 ~{secs:.1f}초 (2.0~4.4초가 이상적)"
    n = len(re.findall(r"[A-Za-z0-9$%'’-]+", re.sub(r"(?<=\d),(?=\d)", "", text)))
    secs = n / 2.75
    chars = len(text.strip())
    if 5 <= n <= 12:
        score = 100.0
    elif n < 5:
        score = clamp(100 - (5 - n) * 20)
    else:
        score = clamp(100 - (n - 12) * 11)
    if chars > 60:
        score -= 12
    return clamp(score), f"{n} words, {chars} chars, ~{secs:.1f}s spoken (want 5-12 words)"


def check_specificity(text, korean):
    """구체적인 것 하나가 추상적인 셋을 이깁니다."""
    if korean:
        markers = ko_markers(text)
        propers = sorted(set(PROPER_RE.findall(text)))
        hits = len(markers) + len(propers)
        score = 15.0 if hits == 0 else clamp(45 + hits * 30)
        found = ", ".join(markers[:3] + propers[:2])
        return clamp(score), (f"구체적 근거 {hits}개" + (f": {found}" if found else
                             " - 숫자도 이름도 없습니다. 확인할 것이 없으면 넘깁니다."))
    nums = [n.strip() for n in NUM_RE.findall(text) if n.strip()]
    propers = set(PROPER_RE.findall(text))
    low = [w.lower().strip("'’") for w in re.findall(r"[A-Za-z0-9$%'’-]+", text)]
    spoken = [w for w in low if w in {
        "zero", "two", "three", "four", "five", "six", "seven", "eight", "nine",
        "ten", "eleven", "twelve", "fifteen", "twenty", "thirty", "forty", "fifty",
        "hundred", "thousand", "million", "dozen", "half", "twice", "triple",
    } or w in {"dollars", "bucks", "grand", "percent", "revenue", "profit", "salary"}]
    hits = len(nums) + len(propers) + len(spoken)
    score = 15.0 if hits == 0 else clamp(45 + hits * 30)
    found = ", ".join(nums[:2] + sorted(propers)[:2] + spoken[:2])
    return clamp(score), (f"{hits} concrete marker(s)" + (f": {found}" if found else
                          " - no number, no name, nothing checkable"))


def check_stakes(text, korean):
    """긴장, 비용, 부정. 시청자가 잃을 수 있는 것."""
    if korean:
        markers = []
        for m in KO_STAKES:
            if m in KO_STAKES_EXACT:
                if m in kt.eojeol(text):
                    markers.append(m.strip())
            elif m in text:
                markers.append(m.strip())
        if NUM_RE.search(text) and any(u in text for u in ("원", "만원", "억", "달러")):
            markers.append("금액")
        # 한국어는 부정을 '안/못'이 동사 앞에 붙여 표현합니다(안 붙는다, 못 한다).
        if re.search(r"(?:^|\s)(안|못)\s+\S", text):
            markers.append("부정")
        markers = sorted(set(markers))
        n = len(markers)
        score = {0: 20.0, 1: 70.0}.get(n, 100.0)
        detail = f"긴장 표지 {n}개" + (f": {', '.join(markers[:4])}" if markers else
                                      " - 이 문장에는 걸린 것이 없습니다")
        return clamp(score), detail
    low = [x.lower().strip("'’") for x in re.findall(r"[A-Za-z0-9$%'’-]+", text)]
    stakes = {
        "stop", "never", "wrong", "mistake", "mistakes", "lost", "lose", "losing",
        "cost", "costs", "broke", "broken", "failed", "failure", "fail", "nobody",
        "no", "not", "don't", "dont", "doesn't", "didn't", "can't", "won't",
        "quit", "quitting", "fired", "deleted", "delete", "killed", "kills", "kill",
        "replaced", "replaces", "cut", "beat", "free", "paid", "charged", "hired",
        "saved", "first", "banned", "illegal", "worst", "hate", "hated", "wasted",
        "waste", "scam", "lie", "lied", "lying", "truth", "secret", "hidden",
        "stole", "stolen", "before", "until", "instead", "but", "except", "unless",
        "problem", "risk", "danger", "warning", "regret", "wish", "should",
        "shouldn't", "still", "already", "only", "without", "versus", "vs",
        "actually",
    }
    hits = [x for x in low if x in stakes]
    markers = sorted(set(hits))
    if re.search(r"\$\s?\d", text):
        markers.append("a price")
    n = len(markers)
    score = {0: 20.0, 1: 70.0}.get(n, 100.0)
    detail = f"{n} tension marker(s)" + (f": {', '.join(markers[:4])}" if markers else
                                         " - nothing is at stake in this line")
    return clamp(score), detail


def check_frontload(text, korean):
    """재미있는 단어가 아홉 번째에 있으면 늦습니다."""
    toks = kt.eojeol(text) if korean else re.findall(r"[A-Za-z0-9$%'’-]+", text)
    if not toks:
        return 0.0, "빈 문장" if korean else "empty"
    low = [t.lower().strip("'’") for t in toks]
    opener = " ".join(low[:2])
    penalty, hit_opener = 0, None
    if korean:
        for weak in KO_WEAK_OPENERS:
            w = weak.rstrip(",").lower()
            if low[0].startswith(w) or opener.startswith(w):
                penalty, hit_opener = 30, weak
                break
    else:
        for weak in ("so", "ok", "okay", "hey", "hi", "hello", "guys", "yo",
                     "alright", "welcome", "today", "basically", "honestly", "look",
                     "listen", "um", "just", "let", "lets", "let's", "i wanted",
                     "i want", "one of", "have you", "did you", "do you", "are you",
                     "in this", "in today", "the thing", "a lot", "there is",
                     "there are", "this is", "it is", "as a", "when it", "you know"):
            if opener.startswith(weak) or low[0] == weak:
                penalty, hit_opener = 30, weak
                break

    payload = None
    for i, tok in enumerate(toks):
        if korean:
            core = tok.strip(".,!?\"'()[]…·")
            hit = (any(core.startswith(m) for m in KO_STAKES if len(m) > 1)
                   or core in KO_STAKES_EXACT
                   or any(core.startswith(n) for n in KO_NUMERALS)
                   or (core.endswith(KO_UNITS) and len(core) >= 3)
                   or NUM_RE.match(core))
        else:
            hit = (tok.lower() in {"stop", "never", "wrong", "lost", "cost", "nobody"}
                   or NUM_RE.match(tok) or (i and PROPER_RE.match(tok)))
        if hit:
            payload = i
            break

    if payload is None:
        base = 30.0
        where = "핵심 단어가 문장 어디에도 없습니다" if korean else "no payload word anywhere in the line"
    elif payload <= 3:
        base = 100.0
        where = f"핵심이 {payload + 1}번째 어절" if korean else f"payload at word {payload + 1}"
    elif payload <= 6:
        base = 70.0
        where = (f"핵심이 {payload + 1}번째, 앞으로 당길 수 있음" if korean
                 else f"payload at word {payload + 1}, could move forward")
    else:
        base = 40.0
        where = (f"핵심이 {payload + 1}번째, 너무 늦음" if korean
                 else f"payload at word {payload + 1}, too late")
    detail = where + ((f'; 약한 도입 "{hit_opener}"') if (hit_opener and korean)
                      else (f'; weak opener "{hit_opener}"' if hit_opener else ""))
    return clamp(base - penalty), detail


def check_address(text, korean):
    """한 명에게 말하고 있는가, 공중에 떠 있는가."""
    if korean:
        if KO_VIEWER.search(text) or re.search(r"세요\s*[.!?]?$", text):
            return 100.0, "시청자에게 직접 말함"
        if KO_IMPERATIVE.search(text):
            return 90.0, "명령형으로 시작"
        if KO_SELF.search(text) or re.search(r"(^|\s)(나|저|내|제)(는|가|의|\s)", text):
            return 70.0, "1인칭, 시청자는 지목 안 됨"
        # 한국어는 주어를 자주 생략합니다. 서술형 평서문은 화자 경험으로 읽힙니다.
        if re.search(r"(습니다|해요|어요|아요)\s*[.!?]?$", text):
            return 62.0, "주어가 생략된 화자 경험으로 읽힘"
        return 35.0, "3인칭, 방에 아무도 없음"
    low = text.lower()
    w = [x.lower().strip("'’") for x in re.findall(r"[A-Za-z0-9$%'’-]+", text)]
    if re.search(r"\b(you|your|you're|youre|yourself)\b", low):
        return 100.0, "speaks to the viewer"
    imperative = {"stop", "steal", "copy", "delete", "try", "watch", "read", "save",
                  "use", "build", "make", "write", "send", "take", "start", "quit",
                  "never", "always", "don't", "dont", "do", "put", "run", "check"}
    if w and w[0] in imperative:
        return 90.0, f'imperative opener ("{w[0]}")'
    if re.search(r"\b(i|my|me|we|our)\b", low):
        return 70.0, "first person, no viewer named"
    return 35.0, "third person, nobody in the room"


def classify(text):
    """26개 공식 중 어느 것인지. 못 맞히면 None(그게 정상입니다)."""
    data = kt.load_hooks()
    for hid in data["classify_order"]:
        hook = next(h for h in data["hooks"] if h["id"] == hid)
        for key in ("match_ko", "match"):
            pat = hook.get(key)
            if not pat:
                continue
            try:
                if re.search(pat, text, re.IGNORECASE):
                    return hook
            except re.error:
                continue
    return None


def penalty_hits(text):
    out = []
    for p in kt.load_hooks().get("penalties", []):
        try:
            if re.search(p["pattern"], text):
                out.append(p)
        except re.error:
            continue
    return out


def run(text, korean=None):
    if korean is None:
        korean = kt.is_korean(text)
    results = {
        "LENGTH": check_length(text, korean),
        "SPECIFICITY": check_specificity(text, korean),
        "STAKES": check_stakes(text, korean),
        "FRONTLOAD": check_frontload(text, korean),
        "ADDRESS": check_address(text, korean),
    }
    dealbreakers = DEALBREAKERS_KO if korean else DEALBREAKERS_EN
    flags = [msg for pattern, msg in dealbreakers if pattern.search(text)]
    pens = penalty_hits(text)
    scores = [results[c][0] for c in CHECKS]
    overall = statistics.mean(scores) * 0.6 + min(scores) * 0.4
    overall -= len(flags) * 15
    overall -= min(sum(p["weight"] for p in pens), 12)
    overall = clamp(overall)
    verdict = ("STRONG" if overall >= 70 and min(scores) >= 55 and not flags else
               ("OK" if overall >= 50 else "WEAK"))
    return results, overall, verdict, flags, pens


def render_one(text, results, overall, verdict, flags, pens, formula, out=sys.stdout):
    print("\n훅 점수 (HOOK SCORE)", file=out)
    print("=" * 62, file=out)
    print(f'  "{text.strip()}"\n', file=out)
    for name in CHECKS:
        score, detail = results[name]
        print(f"  {CHECK_KO[name]:<6}{name:<12} {kt.bar(score)} {score:5.1f}", file=out)
        print(f"  {'':<19}{detail}", file=out)
    print("-" * 62, file=out)
    print(f"  {'합계':<6}{'HOOK SCORE':<12} {kt.bar(overall)} {overall:5.1f}   {verdict}", file=out)
    if formula:
        print(f"\n  공식  #{formula['id']} {formula['name_ko']} ({formula['name_en']})", file=out)
        print(f"        주의: {formula['trap_ko']}", file=out)
    else:
        print("\n  공식  분류 안 됨 — 26개 공식에 없는 모양이거나, 그냥 이야기입니다.", file=out)
    for f in flags:
        print(f"\n  감점(치명)  {f}", file=out)
    for p in pens:
        print(f"  감점 -{p['weight']}  {p['why']}", file=out)
    if verdict != "STRONG":
        weakest = min(CHECKS, key=lambda c: results[c][0])
        print(f"\n  가장 약한 항목: {CHECK_KO[weakest]}({weakest}). 이것만 고치고 다시 돌리세요.", file=out)
    print("", file=out)


def render_table(rows, out=sys.stdout):
    print("\n훅 순위 (HOOK RANKING)\n" + "=" * 78, file=out)
    for i, r in enumerate(rows, 1):
        mark = "->" if i == 1 else "  "
        hook = r["hook"] if len(r["hook"]) <= 46 else r["hook"][:43] + "..."
        print(f"{mark} {r['score']:5.1f} {r['verdict']:<7} {hook}", file=out)
        print(f"        약점: {CHECK_KO[r['weakest']]} ({r['checks'][r['weakest']]['score']:.0f})"
              + (f"   공식: #{r['formula']['id']} {r['formula']['name_ko']}" if r["formula"] else ""),
              file=out)
        for f in r["flags"]:
            print(f"        치명: {f}", file=out)
        for p in r["penalties"]:
            print(f"        감점 -{p['weight']}: {p['why']}", file=out)
    print("\n1등으로 찍으세요. 1등이 50점 아래면 이 중에 훅이 없습니다.\n", file=out)


def main():
    ap = argparse.ArgumentParser(description="릴스 훅을 다섯 가지 성질로 채점합니다.")
    ap.add_argument("input", nargs="?", default="-", help="한 줄에 훅 하나인 파일, 또는 -")
    ap.add_argument("--hook", help="명령줄에서 훅 하나 바로 채점")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.hook:
        lines = [args.hook]
    else:
        raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
        lines = [l.strip() for l in raw.splitlines() if l.strip()]
    if not lines:
        print("채점할 훅이 없습니다", file=sys.stderr)
        sys.exit(2)

    payload = []
    for line in lines:
        results, overall, verdict, flags, pens = run(line)
        formula = classify(line)
        payload.append({
            "hook": line,
            "checks": {k: {"score": round(v[0], 1), "detail": v[1]} for k, v in results.items()},
            "weakest": min(CHECKS, key=lambda c: results[c][0]),
            "flags": flags,
            "penalties": pens,
            "formula": ({"id": formula["id"], "name_ko": formula["name_ko"],
                         "name_en": formula["name_en"]} if formula else None),
            "score": round(overall, 1),
            "verdict": verdict,
        })

    if args.json:
        print(json.dumps(payload if len(payload) > 1 else payload[0], indent=2, ensure_ascii=False))
        return

    if len(payload) == 1:
        results, overall, verdict, flags, pens = run(lines[0])
        render_one(lines[0], results, overall, verdict, flags, pens, classify(lines[0]))
    else:
        render_table(sorted(payload, key=lambda r: -r["score"]))

    sys.exit(0 if max(p["score"] for p in payload) >= 70 else 1)


if __name__ == "__main__":
    main()
