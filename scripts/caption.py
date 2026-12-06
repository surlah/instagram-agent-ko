#!/usr/bin/env python3
"""
caption.py - 인스타 캡션을 검사하고, "더 보기" 앞에 피드가 실제로 보여주는 부분을 그대로 보여줍니다.

인스타는 피드에서 캡션을 125자 남짓 보여주고 나머지는 탭 뒤로 숨깁니다.
캡션이 실패하는 거의 모든 경우가 그 지점에서 실패합니다. 훅이 세 번째 문장에 있거나,
첫 줄이 인사이거나, 시작이 해시태그인 경우입니다. 이 스크립트는 그 창을 상자로 찍어
스크롤하는 낯선 사람의 눈으로 읽게 하고, 점검할 만한 것을 검사합니다.

한국어 보정
  인스타의 125자는 픽셀 폭 기준이라 한글은 라틴 문자보다 두 배 넓습니다.
  그래서 기본값은 '표시 폭 125칸'이고, 한글은 한 자를 2칸으로 셉니다.
  한글만 있는 캡션이면 약 62자에서 잘립니다. 영어만 있으면 125자 그대로입니다.
  --truncate 로 숫자를 바꿀 수 있습니다.

해시태그 상한
  인스타는 2025-12-18부터 게시물당 해시태그를 5개로 제한했습니다(이전 30개).
  5개를 넘으면 실패로 표시합니다.

사용법
  python3 caption.py caption.txt
  python3 caption.py caption.txt --keywords "제안서 템플릿,프리랜서 견적"
  pbpaste | python3 caption.py -
  python3 caption.py caption.txt --json
"""

import argparse
import json
import re
import sys

import kotext as kt

LIMIT = 2200             # 인스타 캡션 하드 리밋(글자 수).
TRUNCATE = 125           # 피드에서 "더 보기"로 잘리는 표시 폭.
HASHTAG_LIMIT = 5        # 2025-12-18부터 게시물당 5개.

HASHTAG_RE = re.compile(r"(?:^|\s)(#[0-9A-Za-z가-힣_]+)")
MENTION_RE = re.compile(r"(?:^|\s)(@[0-9A-Za-z_.가-힣]+)")
LINK_RE = re.compile(r"https?://\S+|\bwww\.\S+|\b[a-z0-9-]+\.(?:com|co|io|net|org|ai|app|kr)/\S*",
                     re.IGNORECASE)
EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF☀-➿←-⇿️]")
NUM_KO = re.compile(r"\d[\d,]*(?:\.\d+)?")

ASKS = [
    (re.compile(r"(댓글|댓글로|댓글에)[^.\n]{0,14}(남겨|써\s*주|달아|알려|적어)"), "댓글 키워드"),
    (re.compile(r"(디엠|DM|dm)\s*(주|보내|남겨|주세요)"), "DM"),
    (re.compile(r"저장\s*(해|해\s*두|해\s*주|버튼)"), "저장"),
    (re.compile(r"(공유|보내)\s*(해\s*주|해\s*줘|해\s*보)"), "공유"),
    (re.compile(r"팔로우\S{0,3}\s*(눌러|해\s*주|하세요|하면|부탁)"), "팔로우"),
    (re.compile(r"(프로필|바이오)\s*(에|의)?\s*링크|링크\s*(는|가|를)?\s*(프로필|바이오)"), "프로필 링크"),
    (re.compile(r"(스와이프|넘겨|옆으로\s*넘)"), "스와이프"),
    (re.compile(r"(알려\s*줘|어떤가요|어떻게\s*생각|골라\s*주|댓글로\s*말해)"), "질문에 답하기"),
    (re.compile(r"(끝까지|마지막까지)\s*보|(확인|시작)해\s*보세요"), "끝까지 보기·확인"),
]

ASKS_EN = [
    (re.compile(r"(?i)\bcomment (?:the word |\")?[A-Z0-9]{2,}\b"), "comment a keyword"),
    (re.compile(r"(?i)\b(?:dm|message) me\b"), "DM me"),
    (re.compile(r"(?i)\bsave (?:this|it)\b"), "save this"),
    (re.compile(r"(?i)\bshare (?:this|it)\b"), "share this"),
    (re.compile(r"(?i)\bfollow (?:me|for)\b"), "follow"),
    (re.compile(r"(?i)\blink in (?:my )?bio\b"), "link in bio"),
    (re.compile(r"(?i)\b(?:swipe|tap) (?:through|left|right|for|to)\b"), "swipe or tap"),
    (re.compile(r"(?i)\btell me\b|\bwhat would you\b|\bwhich one\b"), "answer a question"),
]

FILLER_TAGS = {
    "#viral", "#fyp", "#explore", "#explorepage", "#foryou", "#foryoupage",
    "#trending", "#instagood", "#love", "#follow", "#like4like", "#reels",
    "#reelsinstagram", "#viralreels", "#instadaily",
    "#소통", "#맞팔", "#선팔", "#좋반", "#좋아요", "#팔로우", "#인스타",
    "#인스타그램", "#데일리", "#일상", "#일상스타그램", "#릴스", "#추천",
    "#추천뜨면", "#맞구독", "#반사", "#좋스타", "#팔로우미", "#소통해요",
}


def visible_window(text, limit):
    """피드에 보이는 부분. 표시 폭 기준으로 자릅니다(한글 2칸)."""
    out, w = [], 0
    for ch in text:
        cw = 2 if kt.is_wide(ch) else 1
        if w + cw > limit:
            break
        out.append(ch)
        w += cw
    return "".join(out)


def wrap_width(text, width):
    lines, cur, w = [], "", 0
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur, w = "", 0
            continue
        cw = 2 if kt.is_wide(ch) else 1
        if w + cw > width:
            lines.append(cur)
            cur, w = "", 0
        cur += ch
        w += cw
    lines.append(cur)
    return lines


def pad(s, width):
    return s + " " * max(0, width - kt.width_units(s))


def render_box(window, truncated, out=sys.stdout, width=52):
    print("\n  피드에 보이는 부분 (표시 폭 기준)", file=out)
    print("  +" + "-" * (width + 2) + "+", file=out)
    lines = []
    for raw in window.split("\n"):
        lines.extend(wrap_width(raw, width) or [""])
    for line in lines[:8]:
        print(f"  | {pad(line, width)} |", file=out)
    tail = "... 더 보기" if truncated else "(캡션 전체가 다 보임)"
    dashes = max(0, width + 2 - kt.width_units(tail) - 2)
    print("  +" + "-" * dashes + f" {tail} " + "+", file=out)


def analyse(text, cut=TRUNCATE, keywords=None):
    text = text.rstrip()
    stripped = text.strip()
    chars = len(stripped)
    korean = kt.is_korean(stripped)
    lines = stripped.split("\n")
    first_line = lines[0].strip() if lines else ""
    tags = HASHTAG_RE.findall(stripped)
    mentions = MENTION_RE.findall(stripped)
    links = LINK_RE.findall(stripped)
    emoji = EMOJI_RE.findall(stripped)
    window = visible_window(stripped, cut)
    truncated = kt.width_units(stripped) > cut
    asks = []
    spans = []
    for pattern, name in (ASKS if korean else ASKS_EN):
        m = pattern.search(stripped)
        if not m:
            continue
        # 겹치는 매치("댓글로 알려주세요" = 댓글 키워드 + 답하기)는 한 번만 셉니다.
        if any(m.start() < e and m.end() > s for s, e in spans):
            continue
        spans.append((m.start(), m.end()))
        asks.append(name)
    filler = [t for t in tags if t.lower() in FILLER_TAGS]
    keywords = [k.strip() for k in (keywords or []) if k.strip()]
    window_units = kt.width_units(window)

    checks = []

    def add(name, status, detail):
        checks.append({"check": name, "status": status, "detail": detail})

    add("길이", "FAIL" if chars > LIMIT else "PASS",
        f"{chars} / {LIMIT}자" + (f", {chars - LIMIT}자 초과" if chars > LIMIT else ""))

    if not first_line:
        add("첫 줄", "FAIL", "빈 줄로 시작합니다")
    elif first_line.startswith("#") or first_line.startswith("@"):
        add("첫 줄", "FAIL", "해시태그나 멘션으로 시작합니다. 가장 값비싼 자리를 라벨에 썼습니다")
    elif re.match(r"^(안녕하세요|안녕하십니까|여러분|오늘은|요즘)", first_line):
        add("첫 줄", "WARN", "인사나 시기 언급으로 시작합니다. 피드에서 가장 값비싼 자리입니다")
    elif kt.width_units(first_line) > cut:
        add("첫 줄", "WARN",
            f"첫 줄이 {kt.width_units(first_line)}칸이라 {cut}칸에서 문장 중간에 잘립니다. "
            "절벽에서 끊는 건 좋고, 종속절에서 끊는 건 나쁩니다")
    else:
        add("첫 줄", "PASS", f"첫 줄 {kt.width_units(first_line)}칸, 통째로 보입니다")

    concrete = len(NUM_KO.findall(window)) + len(re.findall(r"(?<!^)\b[A-Z][a-z]{2,}\b", window))
    concrete += len([w for w in kt.eojeol(window) if re.search(
        r"(개|명|번|초|분|시간|일|주|개월|년|원|만원|억|달러|퍼센트|프로|배|권|장|컷|자|위|가지)$", w)])
    add("훅 구체성", "PASS" if concrete else "WARN",
        f"보이는 구간에 숫자·이름 {concrete}개"
        + ("" if concrete else " - 탭하기 전에 확인할 것이 없습니다"))

    if len(tags) > HASHTAG_LIMIT:
        add("해시태그", "FAIL", f"{len(tags)}개, 인스타 상한 {HASHTAG_LIMIT}개 초과. "
                              "다섯 개를 넘는 태그는 세지 않고, 블록만 낡아 보입니다")
    elif len(tags) == HASHTAG_LIMIT and filler:
        add("해시태그", "WARN", f"{len(tags)}개로 상한인데 그중 {len(filler)}개가 일반 태그. "
                              "다섯 개는 주제에 쓰세요")
    elif filler:
        add("해시태그", "WARN", f"{len(tags)}개 중 {len(filler)}개가 일반 태그 "
                              f"({', '.join(filler[:3])}). 아무것도 설명하지 않습니다")
    else:
        add("해시태그", "PASS", f"{len(tags)}개" + (f": {' '.join(tags)}" if tags else ""))

    if not tags:
        add("태그 위치", "PASS", "놓을 태그가 없습니다")
    elif any(re.search(r"(?:^|\s)" + re.escape(t) + r"\b", window) for t in tags):
        add("태그 위치", "WARN", "보이는 구간에 해시태그가 있습니다. 피드 자리를 라벨에 쓰고 있습니다")
    else:
        add("태그 위치", "PASS", "태그는 접힌 아래에 있습니다")

    add("링크", "WARN" if links else "PASS",
        f"본문에 링크 {len(links)}개. 캡션은 클릭되지 않습니다. 프로필이나 DM으로 옮기세요"
        if links else "본문에 죽은 링크 없음")

    if len(asks) == 1:
        add("요청", "PASS", f"요청 하나: {asks[0]}")
    elif not asks:
        add("요청", "WARN", "요청이 없습니다. 이 게시물이 뭘 위한 건지 정하세요")
    else:
        add("요청", "WARN", f"요청 {len(asks)}개 ({', '.join(asks)}). 둘은 없음과 같습니다")

    density = len(emoji) * 100 / max(chars, 1)
    add("이모지", "WARN" if density > 4 else "PASS",
        f"{len(emoji)}개, 100자당 {density:.1f}개" + (" - 장식으로 읽힙니다" if density > 4 else ""))

    if keywords:
        low = stripped.lower()
        found = [k for k in keywords if k.lower() in low]
        missing = [k for k in keywords if k.lower() not in low]
        in_window = [k for k in found if k.lower() in window.lower()]
        status = "PASS" if not missing else ("WARN" if found else "FAIL")
        add("검색어", status,
            f"{len(found)}/{len(keywords)}개 포함"
            + (f", 그중 {len(in_window)}개가 보이는 구간" if found else "")
            + (f". 빠짐: {', '.join(missing)}" if missing else ""))

    fails = sum(1 for c in checks if c["status"] == "FAIL")
    warns = sum(1 for c in checks if c["status"] == "WARN")
    verdict = "FIX" if fails else ("REVIEW" if warns else "READY")

    return {
        "characters": chars, "limit": LIMIT, "truncate_units": cut,
        "visible_units": window_units, "visible_chars": len(window),
        "visible": window, "truncated": truncated,
        "korean": korean,
        "first_line_chars": len(first_line),
        "hashtags": tags, "mentions": mentions, "links": links,
        "emoji": len(emoji), "asks": asks,
        "checks": checks, "verdict": verdict,
    }


def render(a, out=sys.stdout):
    head = (f"캡션 검사  ·  {a['characters']} / {a['limit']}자  ·  "
            f"태그 {len(a['hashtags'])}개  ·  요청 {len(a['asks'])}개")
    print("\n" + head, file=out)
    print("=" * max(len(head) + 6, 62), file=out)
    render_box(a["visible"], a["truncated"], out=out)
    print("", file=out)
    for c in a["checks"]:
        print(f"  {c['status']:<5} {c['check']:<8} {c['detail']}", file=out)
    print("-" * max(len(head) + 6, 62), file=out)
    tail = (f"  첫 줄은 한글 기준 약 {a['truncate_units'] // 2}자에서 잘립니다"
            if a["korean"] else "")
    print(f"  판정  {a['verdict']}" + (f"   ({tail.strip()})" if tail else "") + "\n", file=out)


def main():
    ap = argparse.ArgumentParser(description="인스타 캡션을 검사합니다.")
    ap.add_argument("input", nargs="?", default="-", help="캡션 파일, 또는 - (표준입력)")
    ap.add_argument("--truncate", type=int, default=TRUNCATE,
                    help=f"'더 보기' 앞 표시 폭 (기본 {TRUNCATE}, 한글은 2칸)")
    ap.add_argument("--keywords", default="", help="검색되길 원하는 말, 쉼표로 구분")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    a = analyse(raw, cut=args.truncate, keywords=args.keywords.split(","))
    if args.json:
        print(json.dumps(a, indent=2, ensure_ascii=False))
    else:
        render(a)
    sys.exit(0 if a["verdict"] == "READY" else 1)


if __name__ == "__main__":
    main()
