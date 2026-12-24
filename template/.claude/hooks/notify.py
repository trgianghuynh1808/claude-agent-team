#!/usr/bin/env python3
"""Báo về điện thoại qua ntfy khi planner chờ bạn. Chỉ dùng stdlib.

  notify.py hook     đọc payload của hook Notification từ stdin (permission_prompt, idle_prompt)
  notify.py setup    tạo topic ngẫu nhiên (nếu chưa có) và in ra để đăng ký trong app ntfy
  notify.py test     gửi thử một thông báo

Topic nằm ở ~/.config/claude-agent-team/ntfy.json, ngoài repo, vì ai biết topic là đọc được thông báo.
Chưa chạy setup thì hook không gửi gì. Thông báo chỉ có tên dự án, không có code hay nội dung hội thoại.
"""
import json
import os
import secrets
import sys
import urllib.request

CONF = os.path.expanduser("~/.config/claude-agent-team/ntfy.json")
TEXT = {
    "permission_prompt": ("cần cấp quyền", "Claude đang chờ bạn cho phép một thao tác.", 4),
    "idle_prompt": ("đang chờ bạn", "Planner đã dừng: chờ duyệt, chờ trả lời hoặc đã xong.", 3),
}


def load():
    try:
        with open(CONF, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def send(conf, title, message, priority):
    body = json.dumps({"topic": conf["topic"], "title": title, "message": message, "priority": priority}).encode()
    req = urllib.request.Request(conf.get("server") or "https://ntfy.sh", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10):
        pass


def setup():
    conf = load()
    if not conf.get("topic"):
        conf = {"server": "https://ntfy.sh", "topic": "claude-team-" + secrets.token_hex(12)}
        os.makedirs(os.path.dirname(CONF), exist_ok=True)
        with os.fdopen(os.open(CONF, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
            json.dump(conf, f, indent=2)
    print("Đăng ký topic này trong app ntfy (giữ kín như mật khẩu):\n\n  " + conf["topic"] + "\n")


def hook():
    # Không bao giờ làm phiền phiên Claude: lỗi mạng hay payload lạ thì im lặng bỏ qua.
    try:
        conf, p = load(), json.load(sys.stdin)
        t = TEXT.get(p.get("notification_type"))
        if conf.get("topic") and t:
            root = os.environ.get("CLAUDE_PROJECT_DIR") or p.get("cwd") or "?"
            send(conf, os.path.basename(root.rstrip("/")) + ": " + t[0], t[1], t[2])
    except Exception:
        pass


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "hook":
        hook()
    elif mode == "setup":
        setup()
    elif mode == "test":
        conf = load()
        if not conf.get("topic"):
            sys.exit("Chưa có topic, chạy trước: notify.py setup")
        try:
            send(conf, "Thử thông báo", "Điện thoại đã nối với claude-agent-team.", 3)
        except OSError as e:
            sys.exit("Gửi lỗi: %s" % e)
        print("Đã gửi.")
    else:
        sys.exit(__doc__)


main()
