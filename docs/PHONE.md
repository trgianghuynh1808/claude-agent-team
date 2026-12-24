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

Điện thoại và máy tính xem chung một phiên: phóng to pane ở máy này thì máy kia cũng thấy. Bấm `Ctrl+b` `z` để trả lại 3 pane.
Đổi sang phiên khác: `Ctrl+b` `s`. Đừng thoát bằng `Ctrl+c` hay `Ctrl+d`, vì chúng tác động vào Claude đang chạy.

## Lệnh tắt trong Termux

Tạo file `$PREFIX/bin/c` với nội dung sau (thay `USER` và `IP`), rồi `chmod +x $PREFIX/bin/c`:

```bash
#!/data/data/com.termux/files/usr/bin/sh
exec ssh -t -o ServerAliveInterval=30 USER@IP "bash -lc 'm $1'"
```

Sau đó gõ `c` hoặc `c <tên>`. Dán khối nhiều dòng vào Termux dễ bị ngắt dòng, nên để script sẵn trên máy rồi tải về bằng `ssh USER@IP cat <file>`.

## Hay gặp

- **Không gõ được tiếng Việt có dấu**: vuốt hàng phím phụ (`ESC`, `CTRL`...) sang trái để mở ô nhập chữ, hoặc soạn ở app khác rồi dán.
- **Đứng hình, không vào lại được**: kiểm tra Tailscale còn **Connected** không, rồi thoát Termux và vào lại. Team trên máy vẫn chạy.
- **Thông báo không tự hiện**: Android có thể tắt app chạy nền. Đặt pin của ntfy, Tailscale và Termux thành không hạn chế, bật tự khởi chạy.
- Thông báo ntfy không cần Tailscale, chỉ SSH mới cần.

## Thông báo

```bash
python3 -I .claude/hooks/notify.py setup   # in ra topic, đăng ký topic đó trong app ntfy
python3 -I .claude/hooks/notify.py test
```

Chỉ báo khi cần bạn:

- **cần bạn trả lời**: ngay khi planner hỏi, chờ duyệt hoặc nhờ bạn làm gì đó. Nhận biết theo câu chữ ở cuối câu trả lời nên đôi khi có thể sót hoặc thừa.
- **đã xong**: việc chạy nền vừa xong hết và planner đã báo cáo.
- **cần cấp quyền**: Claude chờ cấp quyền, sau khoảng 6 giây.

Planner trả lời bình thường thì không báo.

Topic dùng chung cho mọi dự án, lưu ở `~/.config/claude-agent-team/ntfy.json`. Đừng commit hay chia sẻ topic. Tắt: xoá file đó.
