#!/bin/bash
SP=/tmp/claude-1000/s/917294831630/scratchpad; R=/home/christophe/norma/_bmad-output/test-artifacts/test-report-e8-s5-40ee8cc/raw; N=/home/christophe/norma
for round in 1 2; do for n in before84 before85 story85; do
echo "== round $round, $n"
docker run --rm --init --ipc=host -u 1000:1000 -e HOME=/tmp -e MLOG=$SP/$n-$round.log -v $SP:$SP -v $N:$N:ro -v $HOME/.local/share/uv:$HOME/.local/share/uv:ro -w $SP/$n/frontend sdrlab-browser-tests npx playwright test --reporter=list --output=/tmp/out radio-rds -g 8.3-E2E-002 --repeat-each=2 2>&1 | grep -E '✓|✘|passed|failed|Error'
uptime; docker stats --no-stream --format '{{.Name}} {{.CPUPerc}}' sdrlab
done; done > $R/compare-8.3-E2E-002.txt 2>&1
