#!/bin/bash
# 闂查奔鑷姩鍥炲绯荤粺鍋滄鑴氭湰

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
cd "$REPO_ROOT"

echo "姝ｅ湪鍋滄闂查奔鑷姩鍥炲绯荤粺..."

if pgrep -f "Start.py" > /dev/null; then
    pkill -f "Start.py"
    sleep 2

    if pgrep -f "Start.py" > /dev/null; then
        echo "姝ｅ湪寮哄埗鍋滄..."
        pkill -9 -f "Start.py"
    fi

    echo "宸插仠姝?
else
    echo "绋嬪簭鏈湪杩愯"
fi
