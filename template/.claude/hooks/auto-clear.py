#!/usr/bin/env python3
"""Hook Stop: sau khi planner ship xong, tự gõ /clear vào pane tmux của planner.

Planner (không có Bash) ghi file đánh dấu .claude/logs/ship-done bằng Write ở bước cuối của "duyệt".
Hook này chạy cuối lượt: thấy file thì xoá nó rồi gửi /clear sau ~2 giây (đợi ô nhập rảnh).
Không ở trong tmux ($TMUX_PANE trống) thì chỉ xoá file đánh dấu, không làm gì khác.
"""
import json, os, subprocess, sys

try:
    payload = json.load(sys.stdin)
except Exception:
    payload = {}
root = os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd()
marker = os.path.join(root, ".claude", "logs", "ship-done")
if not os.path.exists(marker):
    sys.exit(0)
try:
    os.remove(marker)
except OSError:
    sys.exit(0)
pane = os.environ.get("TMUX_PANE")
if pane:
    subprocess.Popen(
        ["sh", "-c", 'sleep 2; tmux send-keys -t "$1" "/clear" Enter', "sh", pane],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
