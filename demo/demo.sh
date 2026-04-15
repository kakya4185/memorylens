#!/bin/bash
# 30-second demo. Run this in front of the judges.
set -e

cd "$(dirname "$0")"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  🧠 MemoryLens DevTool Demo"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
sleep 1

echo "$ cat sample_prompt.txt | wc -w"
wc -w < sample_prompt.txt
sleep 2

echo ""
echo "$ memorylens analyze sample_prompt.txt"
memorylens analyze sample_prompt.txt
sleep 2

echo ""
echo "$ memorylens check sample_prompt.txt --max-tokens 200"
memorylens check sample_prompt.txt --max-tokens 200 || true
sleep 2

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Same result. Less tokens. Lower cost."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
