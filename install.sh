#!/usr/bin/env bash
# Cài bộ agent team (planner/coder/reviewer/worker) vào một dự án.
# Dùng: ./install.sh [thư-mục-dự-án]     (mặc định: thư mục hiện tại)
#       ./install.sh --check             (chỉ kiểm tra máy đã đủ công cụ chưa)
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

check() {
  local ok=1
  for c in git python3 claude; do
    if command -v "$c" >/dev/null; then echo "  ok   $c"; else echo "  THIẾU $c (bắt buộc)"; ok=0; fi
  done
  for c in tmux gh node; do
    if command -v "$c" >/dev/null; then echo "  ok   $c"; else echo "  thiếu $c (tuỳ chọn, xem docs/SETUP.md)"; fi
  done
  [ "$ok" = 1 ]
}

if [ "${1:-}" = "--check" ]; then check; exit $?; fi

echo "Kiểm tra công cụ:"; check || { echo "Cài các mục THIẾU rồi chạy lại."; exit 1; }

DEST="$(cd "${1:-$(pwd)}" && pwd)"
[ "$DEST" = "$HERE" ] && { echo "Hãy chỉ định thư mục dự án, không phải repo này."; exit 1; }
mkdir -p "$DEST/.claude"

# agents + hooks + team.sh: ghi đè (đây là phần công cụ, cập nhật bằng git pull rồi chạy lại)
cp -r "$HERE/template/.claude/agents" "$HERE/template/.claude/hooks" "$DEST/.claude/"
cp "$HERE/template/.claude/team.sh" "$DEST/.claude/team.sh"
chmod +x "$DEST/.claude/team.sh"
mkdir -p "$DEST/.claude/logs"

# settings.json: gộp, không làm mất cấu hình sẵn có của dự án
python3 -I - "$HERE/template/.claude/settings.json" "$DEST/.claude/settings.json" <<'PY'
import json, os, sys
src, dst = (json.load(open(sys.argv[1])), sys.argv[2])
cur = json.load(open(dst)) if os.path.exists(dst) else {}
cur.setdefault("agent", src["agent"])
for ev, entries in src["hooks"].items():
    have = cur.setdefault("hooks", {}).setdefault(ev, [])
    for e in entries:
        if e not in have:
            have.append(e)
json.dump(cur, open(dst, "w"), indent=2, ensure_ascii=False)
open(dst, "a").write("\n")
PY

# không commit log của team
GI="$DEST/.gitignore"
grep -qxF ".claude/logs/" "$GI" 2>/dev/null || echo ".claude/logs/" >> "$GI"
grep -qxF ".claude/handoff/" "$GI" 2>/dev/null || echo ".claude/handoff/" >> "$GI"

# lệnh m (vào phiên team từ điện thoại): dùng chung cho mọi dự án, không đè lệnh m khác của bạn
BIN="$HOME/.local/bin"
if [ -e "$BIN/m" ] && ! grep -q "claude-agent-team" "$BIN/m"; then
  echo "Bỏ qua lệnh m: $BIN/m đã có và không thuộc bộ này."
else
  mkdir -p "$BIN" && cp "$HERE/bin/m" "$BIN/m" && chmod +x "$BIN/m"
fi

echo
echo "Đã cài vào: $DEST/.claude"
echo "Chạy:  cd \"$DEST\" && .claude/team.sh     (có tmux)"
echo "  hoặc cd \"$DEST\" && claude --agent planner"
echo "Từ điện thoại: ssh vào máy này rồi gõ  m     (xem docs/PHONE.md)"
