# claude-agent-team

Bộ agent cho Claude Code theo mô hình nhiều vai: **planner → coder → worker → reviewer**.
Bạn chỉ nói chuyện với planner; planner lập `PLAN.md`, giao từng vòng cho coder (chia việc cho
worker easy/medium/hard theo độ khó), rồi reviewer kiểm tra và ghi `REVIEW.md`. Có log token/thời gian
và bảng theo dõi trực tiếp bằng tmux.

| Vai | Model | Việc |
|---|---|---|
| planner | sonnet | Làm rõ yêu cầu, lập `PLAN.md`, điều phối vòng lặp (không sửa code) |
| coder | sonnet | Giao task cho worker, kiểm chứng, ghi `HANDOFF.md` |
| worker-easy / medium / hard | haiku / sonnet / sonnet | Làm đúng một task |
| reviewer | sonnet | Review theo `HANDOFF.md`, ghi `REVIEW.md` (không sửa code) |
| review-runner / review-worker | haiku / sonnet | Chạy test gọn / review từng vùng |

## Cài nhanh (máy mới)

```bash
git clone https://github.com/trgianghuynh1808/claude-agent-team.git
cd claude-agent-team
./install.sh --check            # kiểm tra công cụ
./install.sh /đường/dẫn/dự-án   # cài vào dự án
cd /đường/dẫn/dự-án && .claude/team.sh
```

Hướng dẫn đầy đủ từ máy trống (cài Claude Code, đăng nhập, gh, tmux...): **[docs/SETUP.md](docs/SETUP.md)**.

## Cấu trúc

```
install.sh                  cài vào một dự án (gộp settings.json, không mất cấu hình cũ)
template/.claude/
  agents/*.md               định nghĩa 8 agent
  hooks/log.py              ghi log sự kiện/token (hook SubagentStart/Stop, PostToolUse)
  hooks/runtests.py         chạy test, output gọn, cache theo trạng thái code
  hooks/follow-agents.py    xem trực tiếp bên trong subagent
  hooks/show-plan.py        bảng tiến độ từ PLAN/HANDOFF/REVIEW
  hooks/analyze.py          tổng hợp log để tối ưu việc chia model
  settings.json             đặt agent mặc định = planner + đăng ký hook
  team.sh                   mở tmux: planner | subagent trực tiếp | kế hoạch
docs/SETUP.md               hướng dẫn cài trên máy mới
```

## Tuỳ biến theo dự án

Tạo `<dự-án>/.claude/PROJECT_NOTES.md` (nhánh làm việc, lệnh test, quy ước commit...). Mọi agent đọc file này
đầu tiên và nó ưu tiên hơn mặc định.

## Phân tích chi phí

```bash
python3 -I .claude/hooks/analyze.py .
```

## Cập nhật

`git pull` trong repo này rồi chạy lại `./install.sh <dự-án>` (ghi đè agents/hooks, gộp settings).
