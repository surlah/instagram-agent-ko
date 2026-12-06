#!/usr/bin/env python3
"""
detect.py - 초안이 얼마나 기계가 쓴 것처럼 보이는지 다섯 항목으로 채점합니다.

이것이 하는 일: 공개 AI 탐지기가 실제로 보는 신호를 흉내 낸 다섯 가지 로컬 휴리스틱.
문장 길이의 변화, 구체성, 상투어 밀도, 타이포그래피 지문, 목소리. 모든 점수는
내 컴퓨터에서 텍스트만으로 계산합니다. 아무것도 업로드하지 않습니다.

이것이 하지 않는 일: GPTZero·카피킬러·턴잇이 아닙니다. 그 API를 부르지 않고
그 판정을 약속할 수 없습니다. 다만 같은 신호를 보기 때문에, 여기서 고치면
그쪽 숫자도 움직이는 경향이 있습니다. 정직한 주장은 그 한 줄까지입니다.
'탐지 불가'를 파는 사람은 아무것도 팔지 않는 사람입니다.

한국어 보정
  문장 길이는 어절 수로, 밀도는 100어절당으로 잽니다.
  VOICE 항목은 한국어에서 '어미의 다양성'을 봅니다. 기계는 '~습니다/~합니다'로
  끝맺기를 통일하고, 사람은 '~요/~는데/~거든/~잖아'를 섞습니다.

각 항목 0~100점, 높을수록 사람 같습니다.

사용법
  python3 detect.py draft.txt
  pbpaste | python3 detect.py -
  python3 detect.py draft.txt --json
  python3 detect.py before.txt after.txt      # 두 초안 비교
"""

import argparse
import json
import os
import re
import statistics
import sys

import kotext as kt

SENT_RE = re.compile(r"[^.!?\n]+[.!?]*")
NUMBERS = re.compile(r"\d[\d,]*(?:\.\d+)?%?")
PROPER = re.compile(r"(?<![.!?]\s)(?<!^)\b[A-Z][a-z]{2,}\b", re.MULTILINE)

KO_CASUAL = [
    "걸", "거", "게", "좀", "그냥", "진짜", "완전", "되게", "엄청", "엄청나",
    "잖아", "거든", "더라", "네요", "는데", "ㅋ", "ㅎ", "딱", "막", "꽤",
]
KO_PERSON = re.compile(r"(^|\s)(나|나는|내|내가|저|저는|제|제가|너|네가|우리|저희|여러분|당신)(\s|는|가|의|를|에게|한테|도|만|$)")


def clamp(n):
    return kt.clamp(n)


def scale(value, human, machine):
    """`human` -> 100, `machine` -> 0 으로 사상."""
    if human == machine:
        return 50.0
    return clamp((value - machine) / (human - machine) * 100)


def sentences(text, korean):
    if korean:
        return kt.sentences(text)
    return [s.strip() for s in SENT_RE.findall(text) if len(s.split()) > 2]


def tokens(text, korean):
    return kt.eojeol(text) if korean else re.findall(r"[A-Za-z']+", text)


def check_burstiness(text, korean):
    """사람은 문장 길이를 크게 흔듭니다. 모델은 고르게 씁니다."""
    sents = sentences(text, korean)
    lens = [len(tokens(s, korean)) for s in sents]
    if len(lens) < 4:
        return 50.0, "판단하기에 너무 짧음"
    mean = statistics.mean(lens)
    cv = statistics.pstdev(lens) / mean if mean else 0
    # 한국어는 어절 수가 좁게 몰립니다(한 문장 5~10어절). 기준을 낮춰 잡습니다.
    score = scale(cv, human=0.45, machine=0.15) if korean else scale(cv, human=0.65, machine=0.20)
    unit = "어절" if korean else "words"
    want = "0.40 이상" if korean else "0.55 이상"
    return score, f"문장 {len(lens)}개, 길이 변동 {cv:.2f} ({unit} 기준, {want}이 사람 같음)"


def check_specificity(text, korean):
    """숫자·이름·구체 명사. 상투어는 추상적입니다."""
    toks = tokens(text, korean)
    if len(toks) < 20:
        return 50.0, "판단하기에 너무 짧음"
    per100 = 100 / len(toks)
    hits = len(NUMBERS.findall(text)) + len(set(PROPER.findall(text)))
    if korean:
        hits += len([w for w in toks if re.search(
            r"(개|명|번|초|분|시간|일|주|개월|년|원|만원|억|달러|퍼센트|프로|배|권|장|컷|자|위|가지)$", w)])
    density = hits * per100
    score = scale(density, human=6.0, machine=0.5)
    return score, f"구체적 표지 {hits}개, 100어절당 {density:.1f}개 (4 이상이 좋음)"


def check_slop(text, lex, korean):
    """상투어 밀도."""
    toks = tokens(text, korean)
    if not toks:
        return 50.0, "비어 있음"
    hits, found = 0, []
    for entry in lex["words"] + lex["phrases"]:
        pattern = kt.lex_pattern(entry["find"], bool(entry.get("ko")))
        n = len(pattern.findall(text))
        if n:
            hits += n
            found.append(entry["find"])
    density = hits * 100 / len(toks)
    score = scale(density, human=0.0, machine=4.0)
    detail = f"상투어 {hits}개, 100어절당 {density:.1f}개"
    if found:
        detail += " (" + ", ".join(sorted(found)[:4]) + (", ..." if len(found) > 4 else "") + ")"
    return score, detail


def check_fingerprint(text):
    """휴대폰 키보드가 만들지 않는 문자."""
    kinds, invisible = kt.count_invisible(text)
    em = text.count("—") + text.count("–")
    curly = sum(text.count(c) for c in "‘’“”")
    ellip = text.count("…")
    total = invisible * 4 + em * 2 + curly + ellip
    per1k = total * 1000 / max(len(text), 1)
    score = scale(per1k, human=0.0, machine=12.0)
    detail = (f"보이지 않는 문자 {invisible}개, 줄표 {em}개, 굽은따옴표 {curly}개, "
              f"말줄임표 {ellip}개")
    if kinds:
        detail += " [" + ", ".join(f"{k} {v}" for k, v in kinds.items()) + "]"
    return score, detail


def ending_bucket(sentence):
    """문장 끝 어미를 종류로 묶습니다. 한국어 '기계체'는 한 종류로 몰립니다."""
    tail = sentence.strip().rstrip(".!?\"'”’)")
    last = kt.eojeol(tail)
    if not last:
        return None
    w = last[-1]
    if re.search(r"(합니다|습니다|입니다|됩니다|십니다|ㅂ니다)$", w):
        return "formal"
    if re.search(r"(해요|어요|아요|예요|이에요|네요|죠|지요|세요|래요|는데요)$", w):
        return "polite"
    if re.search(r"(잖아|거든|더라|는데|다|는다|ㄴ다|냐|자)$", w):
        return "casual"
    return "other"


def check_voice(text, lex, korean):
    """수축형, 인칭, 그리고 모델이 기본값으로 쓰는 모양."""
    toks = tokens(text, korean)
    if len(toks) < 20:
        return 50.0, "판단하기에 너무 짧음"
    per100 = 100 / len(toks)

    if korean:
        casual = sum(1 for t in toks if any(t == c or t.endswith(c) for c in KO_CASUAL)) * per100
        person = len(KO_PERSON.findall(text)) * per100
        sents = sentences(text, korean)
        buckets = [b for b in (ending_bucket(s) for s in sents) if b]
        uniform = False
        diversity = 50.0
        if len(buckets) >= 4:
            kinds = len(set(buckets))
            diversity = scale(kinds, human=3.0, machine=1.0)
            top = max(buckets.count(b) for b in set(buckets)) / len(buckets)
            uniform = top >= 0.7 and kinds <= 2
        contraction_label = "구어 표지"
    else:
        casual = len(re.findall(r"\b\w+'(?:s|t|re|ve|ll|d|m)\b", text, re.IGNORECASE)) * per100
        person = len(re.findall(r"\b(i|me|my|mine|we|us|our|you|your)\b", text, re.IGNORECASE)) * per100
        uniform = False
        contraction_label = "축약형"

    tells, names = 0, []
    for s in lex["structures"]:
        try:
            n = len(re.compile(s["regex"], re.MULTILINE).findall(text))
        except re.error:
            continue
        if n:
            tells += n
            names.append(s["id"])
    bullets = [len(b.split()) for b in re.findall(r"(?m)^\s*[-*•]\s+(.+)$", text)]
    if len(bullets) >= 3 and statistics.pstdev(bullets) < 1.6:
        uniform = True
        names.append("uniform-bullets")

    if korean:
        # 한국어는 합니다체 낭독도 정상 목소리입니다. 어미가 한 종류로 몰리는지만 봅니다.
        score = (diversity * 0.30
                 + scale(person, human=3.0, machine=0.5) * 0.30
                 + scale(casual, human=2.0, machine=0.0) * 0.15
                 + clamp(100 - tells * 22) * 0.25)
    else:
        score = (scale(casual, human=3.0, machine=0.0) * 0.35
                 + scale(person, human=8.0, machine=1.0) * 0.35
                 + clamp(100 - tells * 22) * 0.30)
    if uniform:
        score -= 12
        names.append("uniform-endings" if korean else "uniform-shape")
    detail = (f"{contraction_label} {casual:.1f}, 인칭 표지 {person:.1f} (100어절당), "
              f"구조 표지 {tells}개")
    if korean and len(buckets) >= 5:
        detail += f", 어미 종류 {len(set(buckets))}가지"
    if names:
        detail += " [" + ", ".join(names[:4]) + "]"
    return clamp(score), detail


CHECKS = ["BURSTINESS", "SPECIFICITY", "SLOP DENSITY", "FINGERPRINT", "VOICE"]
CHECK_KO = {
    "BURSTINESS": "문장 리듬",
    "SPECIFICITY": "구체성",
    "SLOP DENSITY": "상투어",
    "FINGERPRINT": "지문",
    "VOICE": "목소리",
}


def run(text, lex):
    korean = kt.is_korean(text)
    results = {
        "BURSTINESS": check_burstiness(text, korean),
        "SPECIFICITY": check_specificity(text, korean),
        "SLOP DENSITY": check_slop(text, lex, korean),
        "FINGERPRINT": check_fingerprint(text),
        "VOICE": check_voice(text, lex, korean),
    }
    scores = [results[c][0] for c in CHECKS]
    overall = statistics.mean(scores) * 0.6 + min(scores) * 0.4
    verdict = ("PASS" if overall >= 70 and min(scores) >= 55 else
               ("REVIEW" if overall >= 50 else "FLAGGED"))
    return results, overall, verdict


def render(results, overall, verdict, label=None, out=sys.stdout):
    title = "AI 흔적 패널" + (f"  -  {label}" if label else "")
    print("\n" + title, file=out)
    print("=" * max(kt.width_units(title) + 6, 62), file=out)
    for name in CHECKS:
        score, detail = results[name]
        print(f"  {CHECK_KO[name]:<8}{name:<14} {kt.bar(score)} {score:5.1f}", file=out)
        print(f"  {'':<22}{detail}", file=out)
    print("-" * 62, file=out)
    print(f"  {'총점':<8}{'HUMAN SCORE':<14} {kt.bar(overall)} {overall:5.1f}   {verdict}", file=out)
    if verdict != "PASS":
        weakest = min(CHECKS, key=lambda c: results[c][0])
        print(f"\n  가장 약한 신호: {CHECK_KO[weakest]}({weakest}). 이것부터 고치세요.", file=out)
    print("", file=out)


def main():
    ap = argparse.ArgumentParser(description="초안이 얼마나 기계 같은지 채점합니다.")
    ap.add_argument("input", nargs="?", default="-", help="파일, 또는 - (표준입력)")
    ap.add_argument("compare", nargs="?", help="두 번째 파일(전/후 비교)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--lexicon", default=None)
    args = ap.parse_args()

    lex = kt.load_lexicon(args.lexicon)

    def read(p):
        return sys.stdin.read() if p == "-" else open(p, encoding="utf-8").read()

    targets = [(args.input, read(args.input))]
    if args.compare:
        targets.append((args.compare, read(args.compare)))

    payload = []
    for name, text in targets:
        results, overall, verdict = run(text, lex)
        payload.append({
            "source": name,
            "checks": {k: {"score": round(v[0], 1), "detail": v[1]} for k, v in results.items()},
            "human_score": round(overall, 1),
            "verdict": verdict,
        })

    if args.json:
        print(json.dumps(payload if args.compare else payload[0], indent=2, ensure_ascii=False))
        return

    for (name, text), p in zip(targets, payload):
        results, overall, verdict = run(text, lex)
        render(results, overall, verdict,
               label=os.path.basename(name) if args.compare else None)
    if args.compare:
        a, b = payload
        delta = b["human_score"] - a["human_score"]
        print(f"  {a['human_score']:.1f} {a['verdict']}  ->  "
              f"{b['human_score']:.1f} {b['verdict']}   ({delta:+.1f})\n")

    sys.exit(0 if payload[-1]["verdict"] == "PASS" else 1)


if __name__ == "__main__":
    main()
