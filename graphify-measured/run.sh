#!/bin/bash
# 5 runs per side, alternating plain / graph, same flags on both sides. Costs about $1 in API credits with Sonnet.
# Usage: ./run.sh [work-dir]   (the same work-dir you gave setup.sh). Results: plain-N.json / graph-N.json here.
set -euo pipefail
T=$(cd "$(dirname "$0")" && pwd)
W=$(cd "${1:-work}" && pwd)
export PATH="$W/venv/bin:$PATH"   # the graph clone's hook calls `graphify`
FLAGS=(--model sonnet --output-format json --setting-sources project,local --strict-mcp-config
  --allowedTools Read Grep Glob Bash --disallowedTools Edit Write --max-budget-usd 3)
for n in 1 2 3 4 5; do
  for side in plain graph; do
    [ -s "$T/$side-$n.json" ] && continue
    ( cd "$W/$side/fastapi" && claude -p "$(cat "$T/prompt.txt")" "${FLAGS[@]}" > "$T/$side-$n.json" 2> "$T/$side-$n.err" )
    echo "done $side-$n $(date +%T)"
  done
done
python3 "$T/measure.py"
