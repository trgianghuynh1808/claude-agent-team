#!/usr/bin/env bash
# Mở tmux với planner ở bên trái và các pane theo dõi ở bên phải.
# Dùng: .claude/team.sh [thư-mục-dự-án]     (chạy lại thì gắn vào phiên đang có)
# Thoát hẳn: tmux kill-session -t <tên>   |   rời tạm: Ctrl+b rồi d
set -euo pipefail
ROOT="$(cd "${1:-$(pwd)}" && pwd)"
cd "$ROOT"
S="team-$(basename "$ROOT" | sed 's/[^A-Za-z0-9_-]/_/g')"
CMD="${TEAM_CMD:-claude --agent planner}"
command -v tmux >/dev/null || { echo "cần cài tmux"; exit 1; }
mkdir -p .claude/logs

if tmux has-session -t "$S" 2>/dev/null; then
  exec tmux attach -t "$S"
fi

tmux new-session -d -s "$S" -c "$ROOT" -x 240 -y 60
# Chuột: bật để cuộn bằng bánh xe và bấm chọn pane, nhưng bỏ "kéo để tô chữ" (làm hỏng kéo-thả file).
# Chép chữ: giữ Shift khi kéo. Tắt hẳn chuột: TEAM_MOUSE=0 .claude/team.sh
tmux set-option -t "$S" mouse "$([ "${TEAM_MOUSE:-1}" = "0" ] && echo off || echo on)"
tmux unbind -n MouseDrag1Pane 2>/dev/null || true
tmux unbind -n MouseDragEnd1Pane 2>/dev/null || true
tmux set-option -t "$S" pane-border-status top
tmux set-option -t "$S" pane-border-format " #{@label} "

L="$(tmux display-message -p -t "$S:0" '#{pane_id}')"                       # trái: planner
R1="$(tmux split-window -h -l 45% -t "$L" -c "$ROOT" -P -F '#{pane_id}')"    # phải trên: bên trong subagent
R2="$(tmux split-window -v -l 32% -t "$R1" -c "$ROOT" -P -F '#{pane_id}')"   # phải dưới: bảng kế hoạch

tmux set-option -p -t "$L" @label "planner (bạn làm việc ở đây)"
tmux set-option -p -t "$R1" @label "bên trong subagent (trực tiếp)"
tmux set-option -p -t "$R2" @label "kế hoạch và tiến độ"

tmux send-keys -t "$R1" "python3 -I .claude/hooks/follow-agents.py --root '$ROOT'" C-m
tmux send-keys -t "$R2" "python3 -I .claude/hooks/show-plan.py --root '$ROOT'" C-m
tmux send-keys -t "$L" "$CMD" C-m
tmux select-pane -t "$L"

[ "${TEAM_NO_ATTACH:-}" = "1" ] && exit 0
exec tmux attach -t "$S"
