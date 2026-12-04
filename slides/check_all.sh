#!/usr/bin/env bash
# Builds both decks and runs every check. Usage: ./check_all.sh [--motion]
# --motion also plays every click in real time (about four minutes).
set -u
cd "$(dirname "$0")"
PY=${DECK_PY:-/data/minjun_dev/sites/deckenv/bin/python}
export PLAYWRIGHT_BROWSERS_PATH=${PLAYWRIGHT_BROWSERS_PATH:-/data/minjun_dev/sites/pw}
export DECK_SHOTS=${DECK_SHOTS:-$PWD/shots}
fail=0
run() { echo "== $*"; "$@" | tail -n "${TAIL:-3}" || fail=1; }
run "$PY" build.py
DECK_VARIANT=short run "$PY" build.py
TAIL=4 run "$PY" check.py              # every click state rendered; text overlaps and out-of-bounds
run "$PY" check_margin.py              # side margins and the band above the footer
run "$PY" check_emphasis.py            # the click's own text is the largest; writes outline.md
run "$PY" check_numbers.py             # numbers not found verbatim in ../paper/main.tex
if [ "${1:-}" = "--motion" ]; then run "$PY" check_motion.py; rm -f "$DECK_SHOTS"/rt-*.png; fi
"$PY" build.py | head -1               # leave index.html as the long deck
exit $fail
