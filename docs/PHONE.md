# Điều khiển team từ điện thoại Android

Cần: máy chạy team đã có Tailscale, SSH và tmux.

1. Trên máy: chạy lại `./install.sh <dự-án>` để có lệnh `m` và hook thông báo.
2. Trên điện thoại: cài Tailscale (cùng tailnet), Termux và ntfy.
3. Trong Termux: `pkg install openssh`, `ssh-keygen -t ed25519`, thêm public key vào `~/.ssh/authorized_keys` trên máy.
4. SSH vào máy rồi gõ `m`.

| Lệnh | Việc |
|---|---|
| `m` | vào phiên team hoạt động gần nhất |
| `m <tên>` | vào phiên `team-<tên>` |
| `m <thư-mục>` | mở dự án, tự chạy `team.sh` nếu chưa có phiên |
| `m -l` | liệt kê phiên |
| `Ctrl+b` `Tab` | pane kế tiếp, đầy màn hình |
| `Ctrl+b` `z` | hiện lại cả 3 pane |
| `Ctrl+b` `d` | rời phiên, team vẫn chạy |

## Thông báo

```bash
python3 -I .claude/hooks/notify.py setup   # in ra topic, đăng ký topic đó trong app ntfy
python3 -I .claude/hooks/notify.py test
```

Báo khi Claude chờ cấp quyền (sau khoảng 6 giây) hoặc planner dừng chờ bạn (sau khoảng 60 giây không gõ gì).
Topic dùng chung cho mọi dự án, lưu ở `~/.config/claude-agent-team/ntfy.json`. Đừng commit hay chia sẻ topic. Tắt: xoá file đó.
