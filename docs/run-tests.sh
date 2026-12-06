#!/usr/bin/env bash
# 인스타 에이전트 한국어판 — 검증 러너 (2026-12-06)
# 사용: bash docs/run-tests.sh  (팩 루트에서)
set -u
cd "$(dirname "$0")/.." || exit 1
OUT=docs/test-run.txt
{
  echo "인스타 에이전트 한국어판 — 스크립트 검증 로그"
  echo "실행: $(date '+%Y-%m-%d %H:%M:%S %Z')"
  echo "환경: $(python3 -V 2>&1) / $(uname -sm)"
  echo "=================================================="

  echo; echo "## 1. hookscore.py --hook (한국어 단일)"
  python3 scripts/hookscore.py --hook "계약서 한 줄 빠뜨려서 1,800만 원 날렸습니다."; echo "exit=$?"

  echo; echo "## 2. hookscore.py 파일 순위 (8개, 좋은 훅/나쁜 훅 혼합)"
  python3 scripts/hookscore.py examples/hooks-ko.txt; echo "exit=$?"

  echo; echo "## 3. hookscore.py --json"
  python3 scripts/hookscore.py --hook "조회수는 나오는데 팔로우가 안 붙는다면, 다음 40초면 고칩니다." --json \
    | python3 -c "import json,sys; d=json.load(sys.stdin); print(sorted(d)); print('formula:', d['formula']); print('score:', d['score'], d['verdict'])"

  echo; echo "## 4. hookscore.py 잉글리시 (겸용 확인)"
  python3 scripts/hookscore.py --hook 'I lost $18,000 because of one missing contract.' | tail -12

  echo; echo "## 5. beats.py (한국어 30초 대본)"
  python3 scripts/beats.py examples/script-30s-ko.txt --target 30; echo "exit=$?"

  echo; echo "## 6. beats.py (영어 대본)"
  printf 'I lost $18,000 on one missing clause. Here is the line I now put in every contract. Payment on delivery, not approval.\n' \
    | python3 scripts/beats.py - --target 15; echo "exit=$?"

  echo; echo "## 7. caption.py (좋은 캡션 + 검색어)"
  python3 scripts/caption.py examples/caption-good-ko.txt --keywords "프로필 이름,인스타 검색"; echo "exit=$?"

  echo; echo "## 8. caption.py (나쁜 캡션)"
  python3 scripts/caption.py examples/caption-bad-ko.txt; echo "exit=$?"

  echo; echo "## 9. caption.py --json"
  python3 scripts/caption.py examples/caption-good-ko.txt --json \
    | python3 -c "import json,sys; d=json.load(sys.stdin); print(sorted(d)); print('visible_chars', d['visible_chars'], '/ units', d['visible_units'], '/', d['verdict'])"

  echo; echo "## 10. humanize.py (한국어 AI 초안) --report"
  python3 scripts/humanize.py examples/draft-ai-ko.txt -o examples/draft-ai-ko.clean.txt --report 2>&1; echo "exit=$?"
  echo "--- 정리본"; cat examples/draft-ai-ko.clean.txt

  echo; echo "## 11. humanize.py (타이포그래피: 전각 문장부호, 가운뎃점 보존)"
  printf '디자인·AI（테스트）～30％！ 그리고… 다음—단계\n' | python3 scripts/humanize.py -

  echo; echo "## 12. humanize.py --json"
  printf '결론적으로 매우 중요한 솔루션을 제공합니다.\n' | python3 scripts/humanize.py - --json \
    | python3 -c "import json,sys; d=json.load(sys.stdin); print(sorted(d)); print(repr(d['text']))"

  echo; echo "## 13. detect.py (한국어 전/후)"
  python3 scripts/detect.py examples/draft-ai-ko.txt examples/draft-ai-ko.clean.txt; echo "exit=$?"

  echo; echo "## 14. detect.py (한국어 좋은 캡션)"
  python3 scripts/detect.py examples/caption-good-ko.txt; echo "exit=$?"

  echo; echo "## 15. detect.py --json"
  python3 scripts/detect.py examples/caption-good-ko.txt --json \
    | python3 -c "import json,sys; d=json.load(sys.stdin); print(sorted(d)); print(d['human_score'], d['verdict'])"

  echo; echo "## 16. detect.py (영어 상투어 초안, 겸용 확인)"
  printf "In today's fast-paced world, it is worth noting that creators must leverage robust systems. Moreover, a comprehensive approach is crucial. Ultimately, consistency is key.\n" \
    | python3 scripts/detect.py - | tail -14

  echo; echo "## 17. 26개 공식 분류 표본"
  for h in \
    "계약서 한 줄 빠뜨려서 1,800만 원 날렸습니다." \
    "첫 릴스 30개는 원래 망하는 게 정상이라고 아무도 말해주지 않습니다." \
    "캡션을 잘못 쓰고 있습니다. 당신 잘못은 아닙니다." \
    "조회수는 나오는데 팔로우가 안 붙는다면, 다음 40초면 고칩니다." \
    "가장 빠르게 자신감을 얻는 방법은 반박할 수 없는 증거를 쌓는 겁니다." \
    "프로필 이름 칸 하나만 바꿨더니 팔로우가 세 배 늘었습니다." ; do
    python3 scripts/hookscore.py --hook "$h" --json \
      | python3 -c "import json,sys; d=json.load(sys.stdin); f=d['formula']; print(('#'+str(f['id'])+' '+f['name_ko']) if f else '분류 안 됨', '|', d['score'], d['verdict'], '|', d['hook'])"
  done
  echo; echo "=== 끝 ==="
} 2>&1 | tee "$OUT"
echo; echo "저장: $OUT ($(wc -l < "$OUT") lines)"
