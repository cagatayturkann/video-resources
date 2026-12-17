#!/bin/bash
# Builds the two FastAPI clones used in the test: one untouched, one with a Graphify graph.
# Usage: ./setup.sh [work-dir]   (default: ./work). Needs git, python3 and network. No AI calls, no cost.
set -euo pipefail
W=$(mkdir -p "${1:-work}" && cd "${1:-work}" && pwd)
COMMIT=fa942656050bc6f5db4b0191f8edb54cabc8a7af   # fastapi/fastapi, the commit we tested

python3 -m venv "$W/venv"
"$W/venv/bin/pip" install -q graphifyy==0.9.105
export PATH="$W/venv/bin:$PATH"

for side in plain graph; do
  d="$W/$side/fastapi"
  [ -d "$d/.git" ] && continue
  mkdir -p "$d" && git -C "$d" init -q
  git -C "$d" fetch -q --depth 1 https://github.com/fastapi/fastapi.git "$COMMIT"
  git -C "$d" checkout -q FETCH_HEAD
done

cd "$W/graph/fastapi"
graphify extract . --code-only               # local AST only: no LLM, ~12 s
graphify cluster-only . --no-label --no-viz  # no LLM
graphify install --project                   # writes .claude/ and CLAUDE.md inside this clone only
echo "ready: $W"
