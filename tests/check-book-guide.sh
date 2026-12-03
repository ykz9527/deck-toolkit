#!/usr/bin/env bash
# Check for book-guide: install fan-out under an isolated HOME, renderer contract tests,
# render of the shipped example, theme/size tokens, and a scan for content that must not ship
# in a public repo. Browser acceptance runs only when PLAYWRIGHT_MODULE points at Playwright.
set -uo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMPH="$(mktemp -d)"; trap 'rm -rf "$TMPH"' EXIT
fail=0
ok(){ echo "  OK  $1"; }
bad(){ echo " FAIL $1"; fail=1; }

echo "-- install fan-out --"
HOME="$TMPH" FORCE_CLAUDE=1 bash "$REPO/install.sh" >/dev/null 2>&1 || { echo "install.sh failed"; exit 2; }
D="$TMPH/.claude/skills/book-guide"
[ -f "$D/SKILL.md" ] && grep -q '^name: book-guide$' "$D/SKILL.md" && ok "SKILL.md name" || bad "SKILL.md name != book-guide"
[ ! -e "$D/shared" ] && ok "flat install (no shared/)" || bad "shared/ leaked"
for f in scripts/render.py scripts/figures.py scripts/check_pages.js scripts/check_tokens.py scripts/serve_book.py \
         assets/guide.css assets/guide.js assets/navigation.js assets/lecture.js assets/lecture-adapters.js \
         templates/cards.json templates/scene-model.js templates/segment-record.md templates/book-plan.md templates/compare-prompts.md scripts/prepare_source.py references/book-plan.md references/workflow.md references/guide-contract.md \
         references/content-logic.md assets/deck-template.html assets/interaction-patterns.html; do
  [ -f "$D/$f" ] && ok "$f" || bad "missing $f"
done
find "$D" -name '__pycache__' | grep -q . && bad "__pycache__ copied into install" || ok "no __pycache__"

echo "-- tokens follow the deck template (installed copy) --"
python3 -B "$D/scripts/check_tokens.py" >/dev/null && ok "check_tokens" || bad "check_tokens (run it for details)"

echo "-- renderer contract tests --"
python3 -B -m unittest discover -s "$REPO/tests/book-guide" >/dev/null 2>&1 && ok "unittest" || bad "unittest (python3 -m unittest discover -s tests/book-guide)"

echo "-- shipped examples render --"
OUT="$TMPH/out"
for ex in "$REPO"/skills/book-guide/examples/*/; do
  [ -d "$ex" ] || continue
  name="$(basename "$ex")"
  if [ -f "$ex/build_guide.py" ]; then
    before="$(sha256sum "$ex/guide.json" 2>/dev/null)"
    (cd "$TMPH" && python3 -B "$ex/build_guide.py" >/dev/null) || { bad "$name: build_guide.py"; continue; }
    [ "$before" = "$(sha256sum "$ex/guide.json")" ] && ok "$name: guide.json matches build_guide.py" || bad "$name: guide.json was stale (rebuilt now; commit it)"
  fi
  [ -f "$ex/guide.json" ] || { bad "$name: no guide.json"; continue; }
  python3 -B "$D/scripts/render.py" "$ex/guide.json" --check >/dev/null && ok "$name: --check" || { bad "$name: --check"; continue; }
  python3 -B "$D/scripts/render.py" "$ex/guide.json" --out "$OUT/$name" >/dev/null && ok "$name: render" || { bad "$name: render"; continue; }
  if [ -n "${PLAYWRIGHT_MODULE:-}" ]; then
    node "$D/scripts/check_pages.js" "$ex/guide.json" "$OUT/$name" --shots "$TMPH/shots/$name" >/dev/null 2>&1 && ok "$name: browser check" || bad "$name: browser check"
  else
    echo "  --  $name: browser check skipped (set PLAYWRIGHT_MODULE)"
  fi
done

echo "-- nothing that must not ship in a public repo --"
SCAN=("$REPO/skills/book-guide" "$REPO/tests/book-guide")
[ -d "$OUT" ] && SCAN+=("$OUT")
pat='Kubernetes|Kiada|kubelet|cokep|Cokep|in Action|Manning|Claude|Anthropic|192\.168\.|10\.[0-9]+\.[0-9]+\.[0-9]+|/home/|ghp_[A-Za-z0-9]|sk-[A-Za-z0-9]{20}|BEGIN [A-Z ]*PRIVATE KEY|@[a-z0-9.-]+\.(com|cn|org)\b'
hits="$(grep -rIEn --exclude-dir=__pycache__ "$pat" "${SCAN[@]}" 2>/dev/null)"
if [ -n "$hits" ]; then bad "sensitive or source-specific text:"; echo "$hits" | head -20; else ok "scan clean"; fi

echo "RESULT: $([ $fail -eq 0 ] && echo PASS || echo ISSUES)"
exit $fail
