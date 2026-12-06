#!/usr/bin/env python3
"""
beats.py - 릴스 대본을 찍기 전에 시간 배분표(비트 시트)로 바꿉니다.

각 줄을 말하는 데 걸리는 시간을 추정해 타임코드로 쌓고, 편집에서 사람을
떠나게 만드는 네 가지를 표시합니다. 훅이 3초를 넘는 경우, 한 비트가 너무 긴 경우,
구체적인 것이 하나도 없는 줄이 연속되는 경우, 마지막이 첫 줄로 이어지지 않는 경우.

한국어는 음절 수로 시간을 잽니다(기본 5.0음절/초 = 분당 300자).
영어는 단어 수로 잽니다(기본 165단어/분). 한 문장에 섞여 있으면 둘 다 계산합니다.
기본값은 추정치입니다. 대본을 소리 내어 한 번 읽고 실제 속도로 바꾸세요.

  --sps  음절/초 (한국어. 5.0 = 분당 300자. 빠른 편이면 5.5~6.0)
  --wpm  단어/분 (영어. 대부분 150~200)

사용법
  python3 beats.py script.txt
  python3 beats.py script.txt --target 30
  python3 beats.py script.txt --sps 5.5 --target 45
  pbpaste | python3 beats.py -
  python3 beats.py script.txt --json
"""

import argparse
import json
import re
import sys

import kotext as kt

HOOK_WINDOW = 3.0        # 초. 이 시간을 넘기면 엄지는 이미 결정했습니다.
MAX_BEAT = 4.0           # 한 아이디어에 화면 변화 없이 머무는 시간.
ABSTRACT_RUN = 3         # 구체적인 것이 없는 비트가 연속되는 허용치.

STOP_KO = {
    "그", "이", "저", "것", "거", "수", "등", "및", "또", "더", "다", "좀", "잘",
    "그리고", "하지만", "그래서", "그런데", "그러면", "여기", "거기", "저기",
    "우리", "저는", "제가", "나는", "내가", "이건", "그건", "이게", "그게",
    "이렇게", "그렇게", "저렇게", "있습니다", "합니다", "입니다", "됩니다",
    "했다", "한다", "있는", "없는", "하는", "한", "할", "된", "될", "때",
}
STOP_EN = {
    "the", "a", "an", "and", "or", "but", "if", "of", "to", "in", "on", "for",
    "with", "that", "this", "it", "is", "are", "was", "were", "be", "been",
    "you", "your", "i", "my", "me", "we", "our", "they", "them", "he", "she",
    "so", "just", "not", "no", "do", "did", "does", "have", "has", "had",
    "will", "can", "at", "as", "by", "from", "out", "up", "off", "one", "all",
}


def pretty(token):
    return re.sub(r"(\d)(?=(\d{3})+$)", r"\1,", token)


def tc(seconds):
    m, s = divmod(seconds, 60)
    return f"{int(m)}:{s:04.1f}"


def concrete_count(text):
    n = len(kt.concrete_markers(text))
    n += len(re.findall(r"(?<!^)\b[A-Z][a-z]{2,}\b", text))
    return n


def split_beats(raw, sps, wpm):
    """한 줄이 한 비트. 줄이 너무 길면 문장 끝에서 나눕니다."""
    beats = []
    for line in [l.strip() for l in raw.splitlines()]:
        if not line:
            continue
        if kt.spoken_seconds(line, sps, wpm) <= MAX_BEAT * 1.5:
            beats.append(line)
            continue
        parts = [p.strip() for p in re.findall(r"[^.!?。？！\n]+[.!?。？！]*", line) if p.strip()]
        buf = ""
        for part in parts:
            candidate = (buf + " " + part).strip()
            if buf and kt.spoken_seconds(candidate, sps, wpm) > MAX_BEAT:
                beats.append(buf)
                buf = part
            else:
                buf = candidate
        if buf:
            beats.append(buf)
    return beats


def analyse(raw, sps=kt.DEFAULT_SPS, wpm=kt.DEFAULT_WPM, target=None):
    beats = split_beats(raw, sps, wpm)
    if not beats:
        return None

    rows, clock = [], 0.0
    for i, text in enumerate(beats):
        dur = kt.spoken_seconds(text, sps, wpm)
        rows.append({
            "n": i + 1,
            "start": round(clock, 2),
            "dur": round(dur, 2),
            "syllables": round(kt.syllables(text)),
            "text": text,
            "concrete": concrete_count(text),
            "label": "",
            "flags": [],
        })
        clock += dur
    total = clock

    for r in rows:
        if r["n"] == 1 or r["start"] + r["dur"] <= HOOK_WINDOW:
            r["label"] = "HOOK"
    rows[-1]["label"] = "CTA" if rows[-1]["label"] != "HOOK" else "HOOK/CTA"
    half = total / 2
    for r in rows:
        if not r["label"] and r["start"] <= half < r["start"] + r["dur"]:
            r["label"] = "MID"

    notes = []
    if rows[0]["dur"] > HOOK_WINDOW:
        rows[0]["flags"].append(f"훅이 {rows[0]['dur']:.1f}초, {HOOK_WINDOW:.0f}초를 넘음")
        notes.append(f"1번 비트를 말하는 데 {rows[0]['dur']:.1f}초 걸립니다. "
                     f"{int(HOOK_WINDOW * sps)}음절 이하로 줄이세요. "
                     "결정이 끝난 뒤에 훅이 도착하면 소용없습니다.")
    if rows[0]["concrete"] == 0:
        notes.append("1번 비트에 숫자도 이름도 없습니다. 확인할 것이 없는 훅이 스크롤을 당깁니다.")

    long_beats = [r["n"] for r in rows if r["dur"] > MAX_BEAT]
    for r in rows:
        if r["dur"] > MAX_BEAT:
            r["flags"].append(f"한 비트에 {r['dur']:.1f}초")
    if long_beats:
        notes.append(f"{', '.join(map(str, long_beats))}번 비트가 {MAX_BEAT:.0f}초를 넘습니다. "
                     "줄을 나누거나 그 안에서 화면을 바꾸세요. 정지 화면이 사람이 나가는 자리입니다.")

    run, start = 0, None
    for r in rows:
        if r["concrete"] == 0:
            run += 1
            start = start if start is not None else r["n"]
            if run == ABSTRACT_RUN:
                notes.append(f"{start}-{r['n']}번 비트에 구체적인 것이 없습니다. "
                             "숫자·이름·금액 중 하나를 넣으세요.")
        else:
            run, start = 0, None

    # 마지막 줄이 첫 줄로 돌아오는가
    korean = kt.is_korean(raw)
    if korean:
        first = {kt.lemma(w) for w in kt.eojeol(rows[0]["text"])
                 if kt.lemma(w) not in STOP_KO and len(kt.lemma(w)) > 1}
        last = {kt.lemma(w) for w in kt.eojeol(rows[-1]["text"])
                if kt.lemma(w) not in STOP_KO and len(kt.lemma(w)) > 1}
    else:
        first = {w.lower() for w in re.findall(r"[A-Za-z0-9$%'’-]+", rows[0]["text"])
                 if w.lower() not in STOP_EN}
        last = {w.lower() for w in re.findall(r"[A-Za-z0-9$%'’-]+", rows[-1]["text"])
                if w.lower() not in STOP_EN}
    loop = sorted(pretty(w) for w in first & last)
    if loop:
        notes.append(f"루프: 마지막 비트가 훅의 단어({', '.join(loop[:3])})를 다시 말합니다. "
                     "두 번째 시청은 공짜 도달입니다.")
    else:
        notes.append("루프 없음. 마지막 비트가 훅과 단어를 하나도 공유하지 않아 끝이 밋밋합니다. "
                     "1번 비트의 단어 하나를 마지막에 되받는 게 가장 싼 재시청 장치입니다.")

    if target:
        delta = total - target
        if abs(delta) <= target * 0.1:
            notes.append(f"길이가 목표 안에 있습니다 ({total:.1f}초 / 목표 {target}초).")
        elif delta > 0:
            notes.append(f"목표보다 {delta:.1f}초 깁니다. 약 {int(delta * sps)}음절을 빼세요.")
        else:
            notes.append(f"목표보다 {-delta:.1f}초 짧습니다. 약 {int(-delta * sps)}음절을 더하거나 "
                         "짧게 찍으세요. 짧은 쪽이 보통 맞습니다.")

    return {
        "sps": sps, "wpm": wpm, "target": target,
        "korean": kt.is_korean(raw),
        "total_seconds": round(total, 2),
        "total_syllables": round(sum(r["syllables"] for r in rows)),
        "beats": rows,
        "notes": notes,
    }


def render(a, out=sys.stdout):
    if a.get("korean"):
        size = f"{a['total_syllables']:.0f}음절 · {a['sps']}음절/초 기준"
    else:
        words = sum(len(re.findall(r"[A-Za-z0-9$%'’-]+", r["text"])) for r in a["beats"])
        size = f"{words}단어 · {a['wpm']:.0f}단어/분 기준"
    head = (f"비트 시트  ·  {size}  ·  ~{a['total_seconds']:.1f}초"
            + (f"  ·  목표 {a['target']}초" if a["target"] else ""))
    print("\n" + head, file=out)
    print("=" * max(len(head) + 4, 72), file=out)
    for r in a["beats"]:
        label = f"{r['label']:<7}" if r["label"] else " " * 7
        print(f"  {tc(r['start'])}  {r['dur']:4.1f}s  {label}{r['text']}", file=out)
        for f in r["flags"]:
            print(f"  {'':>6}  {'':>5}  {'':<7}^ {f}", file=out)
    print("-" * max(len(head) + 4, 72), file=out)
    for n in a["notes"]:
        print(f"  - {n}", file=out)
    print("", file=out)


def main():
    ap = argparse.ArgumentParser(description="릴스 대본을 비트 시트로 시간 계산합니다.")
    ap.add_argument("input", nargs="?", default="-", help="대본 파일, 또는 - (표준입력)")
    ap.add_argument("--sps", type=float, default=kt.DEFAULT_SPS,
                    help=f"한국어 음절/초 (기본 {kt.DEFAULT_SPS} = 분당 300자)")
    ap.add_argument("--wpm", type=float, default=kt.DEFAULT_WPM,
                    help=f"영어 단어/분 (기본 {kt.DEFAULT_WPM})")
    ap.add_argument("--target", type=float, help="목표 길이(초)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    a = analyse(raw, sps=args.sps, wpm=args.wpm, target=args.target)
    if not a:
        print("빈 대본입니다", file=sys.stderr)
        sys.exit(2)
    if args.json:
        print(json.dumps(a, indent=2, ensure_ascii=False))
    else:
        render(a)
    sys.exit(0)


if __name__ == "__main__":
    main()
