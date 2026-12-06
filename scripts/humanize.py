#!/usr/bin/env python3
"""
humanize.py - 초안에서 기계 냄새를 지웁니다.

세 단계, 이 순서로:

  1. 보이지 않는 문자  사람 키보드가 만들지 않는 문자를 지웁니다. 제로폭 공백·조이너,
                     워드 조이너, 소프트 하이픈, BOM, 유니코드 태그 문자, 보이지 않는
                     구분자, 줄바꿈 없는 공백. 한국어에는 한글 채움 문자(U+3164,
                     U+115F/U+1160, U+FFA0)가 더 있습니다. 복사·붙여넣기에서 살아남고
                     모든 편집기에서 보이지 않는, 생성 텍스트의 가장 기계적인 흔적입니다.
  2. 타이포그래피      줄표(—)는 쉼표로, 붙임표(–)는 하이픈으로, 굽은따옴표는 곧은따옴표로,
                     말줄임표는 세 점으로, 전각 문장부호(，．！？（）)는 반각으로.
  3. 어휘              slop-ko.json의 상투어를 평범한 말로 바꿉니다. 대소문자는 살리고
                     링크는 건드리지 않습니다. 한국어 항목은 조사가 붙은 형태('솔루션을')도
                     잡고 조사를 그대로 남깁니다.

문장 구조(3개 나열, 'X가 아니라 Y', 해시태그 벽, 이모지 불릿)는 고치지 않고
보고만 합니다. 문장 모양을 바꾸는 건 판단이 필요한 일이라 정규식이 아니라 사람 몫입니다.

사용법
  python3 humanize.py draft.txt
  python3 humanize.py draft.txt --report
  pbpaste | python3 humanize.py - --report
  python3 humanize.py draft.txt --json
  python3 humanize.py draft.txt -o clean.txt
"""

import argparse
import json
import os
import re
import sys
import unicodedata

import kotext as kt

URL_RE = re.compile(r"https?://\S+|www\.\S+|\S+@\S+\.\S+")
SENT_RE = re.compile(r"[^.!?\n]+[.!?]*")


def _cp(spec):
    """'U+200B' -> 0x200b;  'U+E0000-U+E007F' -> (start, end)."""
    if "-" in spec:
        a, b = spec.split("-")
        return (int(a[2:], 16), int(b[2:], 16))
    return int(spec[2:], 16)


def protect_urls(text):
    """링크를 자리표시자로 바꿔 어떤 단계도 링크 안을 고치지 않게 합니다."""
    found = []

    def stash(m):
        found.append(m.group(0))
        return f"\x00URL{len(found) - 1}\x00"

    return URL_RE.sub(stash, text), found


def restore_urls(text, found):
    for i, url in enumerate(found):
        text = text.replace(f"\x00URL{i}\x00", url)
    return text


def pass_invisible(text, lex):
    hits = []
    for entry in lex["invisible"]:
        cp = _cp(entry["cp"])
        if isinstance(cp, tuple):
            pattern = "[" + re.escape(chr(cp[0])) + "-" + re.escape(chr(cp[1])) + "]"
        else:
            pattern = re.escape(chr(cp))
        n = len(re.findall(pattern, text))
        if n:
            hits.append({"name": entry["cp"] + " " + entry["name"], "count": n,
                         "action": entry["action"]})
            text = re.sub(pattern, "" if entry["action"] == "delete" else " ", text)
    stray = [c for c in text if unicodedata.category(c) == "Cf"]
    if stray:
        hits.append({"name": "기타 보이지 않는 포맷 문자", "count": len(stray), "action": "delete"})
        text = "".join(c for c in text if unicodedata.category(c) != "Cf")
    return text, hits


def pass_typographic(text, lex):
    hits = []
    for entry in lex["typographic"]:
        ch = entry["from"]
        n = text.count(ch)
        if not n:
            continue
        hits.append({"name": f"{ch} {entry['name']}", "count": n,
                     "to": entry["to"].strip() or "(공백)"})
        if ch == "—":
            text = re.sub(r"\s*—\s*", ", ", text)
        elif ch == "–":
            text = re.sub(r"\s*–\s*(?=\d)", "-", text)
            text = re.sub(r"\s+–\s+", ", ", text)
            text = text.replace("–", "-")
        else:
            text = text.replace(ch, entry["to"])
    text = re.sub(r",\s*([,.;:!?])", r"\1", text)
    text = re.sub(r",\s*\n", "\n", text)
    return text, hits


def _match_case(src, repl):
    if not repl:
        return repl
    if src.isupper() and len(src) > 1:
        return repl.upper()
    if src[0].isupper():
        return repl[0].upper() + repl[1:]
    return repl


def pass_lexical(text, lex):
    """상투어 교체. 긴 표현부터 처리해 문구가 단어보다 먼저 이기게 합니다."""
    hits = []
    entries = sorted(lex["phrases"] + lex["words"], key=lambda e: len(e["find"]), reverse=True)
    for entry in entries:
        find = entry["find"]
        ko = bool(entry.get("ko"))
        pattern = kt.lex_pattern(find, ko)
        found = pattern.findall(text)
        if not found:
            continue
        hits.append({"find": find, "replace": entry["replace"] or "(삭제)",
                     "count": len(found), "family": entry["family"]})
        if ko:
            def repl(m, repl_word=entry["replace"]):
                if not repl_word:
                    return ""
                josa = m.group("josa") or ""
                core = m.group(0)[: len(m.group(0)) - len(josa)]
                return _match_case(core, repl_word) + josa
            text = pattern.sub(repl, text)
        else:
            text = pattern.sub(lambda m, r=entry["replace"]: _match_case(m.group(0), r), text)

    # 삭제 뒤 정리. 절을 통째로 지우면 문장부호가 혼자 남거나("시스템. ."),
    # 줄이 쉼표로 시작합니다. 그게 원래 상투어보다 더 나쁘게 읽힙니다.
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"(?m)^[ \t]*(?:[,.;:]+[ \t]*)+", "", text)
    text = re.sub(r"(?m)^[ \t](?=\S)", "", text)
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    text = re.sub(r",\s*([,.;:!?])", r"\1", text)
    text = text.replace("...", "\x00ELL\x00")
    text = re.sub(r"\.\s*\.+", ".", text)
    text = re.sub(r"([!?])\s*\.", r"\1", text)
    text = text.replace("\x00ELL\x00", "...")
    text = re.sub(r"(?m)^[ \t]+$", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    # 줄표가 쉼표가 되고 뒤에 접속어가 오면 이어 붙은 문장이 됩니다. 마침표로 승격.
    text = re.sub(r",\s*(also|so|still|basically|in the end)\s*,\s*",
                  lambda m: ". " + m.group(1)[0].upper() + m.group(1)[1:] + ", ", text)
    return text, hits


def scan_structures(text, lex):
    flags = []
    for s in lex["structures"]:
        try:
            pattern = re.compile(s["regex"], re.MULTILINE)
        except re.error:
            continue
        found = pattern.findall(text)
        if found:
            flags.append({"name": s["name"], "count": len(found), "fix": s["fix"]})
    # 문장 길이가 너무 고른 것도 구조입니다.
    if kt.is_korean(text):
        lens = [len(kt.eojeol(s)) for s in kt.sentences(text)]
    else:
        lens = [len(s.split()) for s in SENT_RE.findall(text) if len(s.split()) > 2]
    if len(lens) >= 4:
        mean = sum(lens) / len(lens)
        var = sum((n - mean) ** 2 for n in lens) / len(lens)
        cv = (var ** 0.5) / mean if mean else 0
        if cv < 0.35:
            flags.append({
                "name": f"문장 길이가 고름 (변동계수 {cv:.2f})",
                "count": len(lens),
                "fix": "한 문장은 반으로 끊고, 하나는 길게 늘어뜨리세요. 기계는 고르게 씁니다.",
            })
    return flags


def restore_capitals(original, text):
    """오프너를 지우면 다음 단어가 소문자로 남습니다.

    처음부터 문장을 대문자로 쓰는 글쓴이에게만 고칩니다. 일부러 소문자로 쓰는
    목소리는 스타일이지 흔적이 아니고, 그걸 덮어쓰는 건 이 스크립트가 막으려는 일입니다.
    """
    starts = re.findall(r"(?:^|[.!?]\s+|\n)\s*([A-Za-z])", original)
    if not starts or sum(1 for c in starts if c.isupper()) * 2 < len(starts):
        return text
    return re.sub(r"(?:^|(?<=[.!?] )|(?<=[.!?]\n)|(?<=\n))\s*([a-z])",
                  lambda m: m.group(0)[:-1] + m.group(1).upper(), text)


def humanize(text, lex):
    raw_for_case = text
    text, urls = protect_urls(text)
    text, inv = pass_invisible(text, lex)
    text, typo = pass_typographic(text, lex)
    text, lexi = pass_lexical(text, lex)
    text = restore_capitals(raw_for_case, text)
    text = restore_urls(text, urls)
    return text.strip() + "\n", {
        "invisible": inv,
        "typographic": typo,
        "lexical": lexi,
        "structures": scan_structures(text, lex),
    }


def render_report(report, out=sys.stderr):
    def head(title):
        print(f"\n{title}\n" + "-" * max(kt.width_units(title), 12), file=out)

    total = (sum(h["count"] for h in report["invisible"])
             + sum(h["count"] for h in report["typographic"])
             + sum(h["count"] for h in report["lexical"]))

    head("휴먼라이즈 리포트")
    print(f"기계 흔적 {total}개 제거, 문장 구조 {len(report['structures'])}종 표시(직접 고칠 것)", file=out)

    if report["invisible"]:
        head("1. 보이지 않는 문자")
        for h in report["invisible"]:
            print(f"  {h['count']:>3}x  {h['name']}  -> {h['action']}", file=out)
    if report["typographic"]:
        head("2. 타이포그래피")
        for h in report["typographic"]:
            print(f"  {h['count']:>3}x  {h['name']}  -> {h['to']}", file=out)
    if report["lexical"]:
        head("3. 상투어 사전")
        for h in report["lexical"]:
            print(f"  {h['count']:>3}x  {h['find']}  -> {h['replace']}   [{h['family']}]", file=out)
    if report["structures"]:
        head("4. 문장 구조  (자동 수정 안 함 - 직접 다시 쓰세요)")
        for h in report["structures"]:
            print(f"  {h['count']:>3}x  {h['name']}\n        {h['fix']}", file=out)
    if not any(report.values()):
        head("깨끗함")
        print("  지울 것이 없습니다.", file=out)
    print("", file=out)


def main():
    ap = argparse.ArgumentParser(description="초안에서 기계 흔적을 지웁니다.")
    ap.add_argument("input", nargs="?", default="-", help="파일, 또는 - (표준입력)")
    ap.add_argument("-o", "--out", help="정리된 텍스트를 여기에 저장(stdout 대신)")
    ap.add_argument("--report", action="store_true", help="무엇이 바뀌었는지 stderr로 출력")
    ap.add_argument("--json", action="store_true", help="{text, report}를 JSON으로")
    ap.add_argument("--lexicon", default=None, help="slop-ko.json 경로")
    args = ap.parse_args()

    raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    lex = kt.load_lexicon(args.lexicon)
    clean, report = humanize(raw, lex)

    if args.json:
        print(json.dumps({"text": clean, "report": report}, indent=2, ensure_ascii=False))
        return
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(clean)
        print(f"저장: {args.out}", file=sys.stderr)
    else:
        sys.stdout.write(clean)
    if args.report:
        render_report(report)


if __name__ == "__main__":
    main()
