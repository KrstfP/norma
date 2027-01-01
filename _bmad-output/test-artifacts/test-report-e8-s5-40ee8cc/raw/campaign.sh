#!/bin/bash
cd /home/christophe/norma; R=/home/christophe/norma/_bmad-output/test-artifacts/test-report-e8-s5-40ee8cc/raw
machine(){ { echo "== $1"; date -u; uptime; vcgencmd measure_temp; vcgencmd get_throttled; docker ps --format '{{.Names}} {{.Image}} {{.Status}}'; } >> $R/machine.txt 2>&1; }
step(){ n=$1; shift; machine "before $n"; { echo "$ $*"; bash -c "$*"; } > $R/$n.txt 2>&1; echo "$n exit=$? $(date -u +%H:%M:%S)" >> $R/exit-codes.txt; }
PW='docker run --rm --init --ipc=host -u 1000:1000 -e HOME=/tmp -v $PWD:$PWD -v $HOME/.local/share/uv:$HOME/.local/share/uv:ro -w $PWD/frontend sdrlab-browser-tests npx playwright test --reporter=list --output=/tmp/out'
echo "start $(date -u) commit $(git rev-parse HEAD)" > $R/exit-codes.txt
step checks-frontend '(cd frontend && npm run lint && npm run build && npm test)'
step browser-story "$PW radio-sound"
step browser-all "$PW"
step rds-alone "$PW radio-rds -g 8.3-E2E-002 --repeat-each=3"
step checks-backend '(cd backend && uv run ruff check && uv run ruff format --check && uv run lint-imports && uv run pytest --ignore=tests/acceptance -q --cov=sdrlab.core --cov-fail-under=80)'
step api '(cd backend && uv run --no-sync pytest -v --durations=5 tests/acceptance)'
machine end
cat $R/exit-codes.txt
