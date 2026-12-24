# Cài đặt trên máy mới

Mục tiêu: sang máy khác, làm theo các bước dưới là có lại đúng môi trường agent team như máy gốc.

## 0. Yêu cầu

| Công cụ | Bắt buộc | Dùng cho |
|---|---|---|
| git | có | clone, commit |
| python3 (≥ 3.8, chỉ stdlib) | có | hook, runtests, bảng theo dõi |
| Claude Code (`claude`) | có | chạy agent |
| tmux | nên có | `team.sh` (3 pane) |
| gh (GitHub CLI) | nên có | clone/push repo |
| node (nvm/fnm) | tuỳ dự án | `runtests.py` tự dùng `.nvmrc` nếu có `~/.nvm/versions/node/v<ver>` |
| playwright-cli | tuỳ dự án | reviewer chụp/kiểm tra app web |

Linux/macOS/WSL. Windows thuần: dùng WSL.

## 1. Cài công cụ

Ubuntu/Debian:
```bash
sudo apt update && sudo apt install -y git python3 tmux gh
```
macOS: `brew install git python tmux gh`

Claude Code (xem hướng dẫn chính thức nếu lệnh đổi):
```bash
curl -fsSL https://claude.ai/install.sh | bash
claude --version
```

## 2. Đăng nhập

```bash
claude        # chạy lần đầu, làm theo hướng dẫn đăng nhập tài khoản Claude
gh auth login # chọn GitHub.com, HTTPS, đăng nhập bằng trình duyệt
```
Không sao chép `~/.claude/.credentials.json` hay token giữa các máy; đăng nhập lại trên máy mới.

## 3. Lấy bộ agent

```bash
mkdir -p ~/Documents/me && cd ~/Documents/me
gh repo clone trgianghuynh1808/claude-agent-team
cd claude-agent-team
./install.sh --check
```

## 4. Cài vào dự án

```bash
cd ~/Documents/me && gh repo clone trgianghuynh1808/<dự-án-của-bạn>   # hoặc dự án có sẵn
~/Documents/me/claude-agent-team/install.sh ~/Documents/me/<dự-án-của-bạn>
```
Script sẽ: chép `agents/`, `hooks/`, `team.sh` vào `<dự-án>/.claude/`; gộp `settings.json`
(đặt `"agent": "planner"` và đăng ký hook, giữ nguyên cấu hình sẵn có); thêm `.claude/logs/` vào `.gitignore`.

Có thể commit thư mục `.claude/` vào repo dự án để máy khác chỉ cần `git clone` (bỏ qua bước 3–4), hoặc giữ tách riêng và
cài bằng script như trên.

## 5. Chạy

```bash
cd <dự-án>
.claude/team.sh            # tmux: planner (trái) | subagent trực tiếp, kế hoạch (phải)
# hoặc không tmux:
claude --agent planner
```
Rời tmux tạm: `Ctrl+b` rồi `d`; vào lại bằng chạy `team.sh` lần nữa; tắt hẳn: `tmux kill-session -t team-<tên-dự-án>`.
Dùng lệnh khác thay `claude`: `TEAM_CMD="claude --agent planner --model sonnet" .claude/team.sh`.

## 6. Kiểm tra đã hoạt động

1. `cat <dự-án>/.claude/settings.json` có `"agent": "planner"` và 6 nhóm hook.
2. Trong Claude Code gõ `/agents` thấy planner, coder, reviewer, worker-*, review-*.
3. Giao một yêu cầu nhỏ cho planner; sau khi coder/reviewer chạy, `.claude/logs/events.jsonl` và `runs.jsonl` có dòng mới.
4. `python3 -I .claude/hooks/show-plan.py --root . --once` in được bảng kế hoạch.

## 7. Cấu hình riêng theo dự án (khuyến nghị)

Tạo `.claude/PROJECT_NOTES.md`, ví dụ:
```
- Nhánh làm việc: dev; nhánh chính: main
- test_fast: npm test -- --changed
- test_full: npm test
- Commit: Conventional Commit tiếng Anh
```

## Xử lý sự cố

| Triệu chứng | Cách xử lý |
|---|---|
| Hook không ghi log | Phải chạy `claude` từ thư mục dự án (hook dùng `$CLAUDE_PROJECT_DIR/.claude/hooks`); kiểm tra `python3` có trong PATH |
| `claude --agent planner` báo không thấy agent | `.claude/agents/planner.md` phải nằm trong dự án đang mở |
| `team.sh`: cần cài tmux | `sudo apt install tmux` |
| Lỗi "sessions should be nested with care" | Đã xử lý: chạy `team.sh` trong tmux sẽ dùng `switch-client` để chuyển sang phiên team (cập nhật `team.sh` bằng `install.sh`) |
| Test dùng sai phiên bản Node | Thêm `.nvmrc` và cài đúng phiên bản bằng nvm |
| Chạy lại install.sh có mất cấu hình? | Không: `settings.json` được gộp; chỉ agents/hooks/team.sh bị ghi đè |

## Sang máy khác: tóm tắt 6 dòng

```bash
sudo apt install -y git python3 tmux gh && curl -fsSL https://claude.ai/install.sh | bash
claude   # đăng nhập
gh auth login
mkdir -p ~/Documents/me && cd ~/Documents/me && gh repo clone trgianghuynh1808/claude-agent-team
./claude-agent-team/install.sh <đường-dẫn-dự-án>
cd <đường-dẫn-dự-án> && .claude/team.sh
```

## Mouse, scrolling and drag-and-drop in tmux

`team.sh` turns tmux mouse mode on: the wheel scrolls, a click focuses a pane, and **dragging selects text inside a single pane**
and copies it to the clipboard through OSC52 (no `xclip`/`wl-copy` needed; your terminal must support OSC52).

Drag-to-select conflicts with dropping files into Claude Code, so press `Ctrl+b` then `m` to toggle between the two modes
(a message shows which one is active). Start in file-drop mode with `TEAM_SELECT=0 .claude/team.sh`; disable the mouse
entirely with `TEAM_MOUSE=0 .claude/team.sh`. Holding Shift while dragging uses the terminal's own selection instead,
which can span several panes.
Keyboard scrolling always works: `Ctrl+b` then `[`, then PgUp/PgDn/arrows, `q` to exit.
