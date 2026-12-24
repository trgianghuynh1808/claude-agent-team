#!/usr/bin/env python3
"""Báo về điện thoại qua ntfy khi planner cần bạn. Chỉ dùng stdlib.

  notify.py hook     đọc payload từ stdin của các hook:
                       Stop          báo nếu câu trả lời hỏi bạn, hoặc việc chạy nền vừa xong hết
                       PreToolUse    AskUserQuestion, ExitPlanMode: planner mở bảng câu hỏi
                       Notification  permission_prompt: chờ cấp quyền
  notify.py setup    tạo topic ngẫu nhiên (nếu chưa có) và in ra để đăng ký trong app ntfy
  notify.py test     gửi thử một thông báo

Topic nằm ở ~/.config/claude-agent-team/ntfy.json, ngoài repo, vì ai biết topic là đọc được thông báo.
Chưa chạy setup thì hook không gửi gì. Thông báo chỉ có tên dự án, không có code hay nội dung hội thoại.
"""
import json
import os
import re
import secrets
import sys
import urllib.request

CONF = os.path.expanduser("~/.config/claude-agent-team/ntfy.json")
PERMISSION = ("cần cấp quyền", "Claude đang chờ bạn cho phép một thao tác.", 4)
ASK = ("cần bạn trả lời", "Planner đang hỏi hoặc chờ bạn quyết định.", 4)
DONE = ("đã xong", "Việc chạy nền đã xong, planner đã có báo cáo.", 3)

# Câu kể (không có dấu hỏi) nhưng vẫn giao việc cho người dùng, và các câu trông giống vậy nhưng không phải.
NEED = re.compile(r"(?:cần|chờ|đợi) bạn (?:bấm|duyệt|chọn|trả lời|xác nhận|quyết|cho phép|lúc này)|bạn (?:trả lời )?giúp"
                  r"|bạn (?:chỉ )?cần (?:bấm|duyệt|chọn|trả lời|xác nhận|quyết)|bạn (?:hãy )?(?:duyệt|xác nhận|chọn) ", re.I)
NOT_NOW = re.compile(r"\b(?:không|chưa|chẳng) (?:có|cần|phải)\b|\b(?:khi|nếu|xong|lúc báo|sẽ|rồi)\b", re.I)


def needs_user(text):
    """Câu trả lời có hỏi hay chờ người dùng không. Chỉ xét phần cuối, bỏ code, link và trích dẫn."""
    text = re.sub(r"\]\([^)\n]*\)", "]", text)
    text = re.sub(r"```.*?```|`[^`\n]*`|https?://\S+|^>.*$|\"[^\"\n]*\"|“[^”\n]*”", " ", text, flags=re.S | re.M)
    tail = text.replace("*", "").strip()[-600:]
    if "?" in tail[-350:]:
        return True
    return any(NEED.search(x) and not NOT_NOW.search(x) for x in re.split(r"(?<=[.!:])\s+|\n+", tail))


def woken_by_task(path):
    """Lượt vừa rồi do việc chạy nền đánh thức, không phải do người dùng nhắn."""
    with open(path, "rb") as f:
        f.seek(0, 2)
        f.seek(max(0, f.tell() - 1000000))
        lines = f.read().decode("utf-8", "replace").splitlines()
    for line in reversed(lines):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        if o.get("type") != "user" or o.get("isSidechain") or o.get("isMeta"):
            continue
        c = (o.get("message") or {}).get("content")
        if isinstance(c, list):
            c = " ".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
        if c and c.strip():
            return "<task-notification>" in c or "<agent-message" in c
    return False


def pick(p):
    event = p.get("hook_event_name")
    if event == "Notification":
        return PERMISSION if p.get("notification_type") == "permission_prompt" else None
    if event == "PreToolUse":
        return ASK if p.get("tool_name") in ("AskUserQuestion", "ExitPlanMode") else None
    if event == "Stop":
        if needs_user(p.get("last_assistant_message") or ""):
            return ASK
        busy = any(t.get("status") in ("running", "pending") for t in p.get("background_tasks") or [])
        if not busy and woken_by_task(p.get("transcript_path") or ""):
            return DONE
    return None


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
        t = pick(p) if conf.get("topic") else None
        if t:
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


if __name__ == "__main__":
    main()
