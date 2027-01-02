import datetime
import json
import os
import socket
import sys
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
LOG_FILE = os.path.join(BASE_DIR, "events.log")
MAX_LOG_LINES = 500

EVENTS = {
    "startup": ("Computer Startup", "המחשב הופעל עכשיו.", "pushover"),
    "shutdown": ("Computer Shutdown", "המחשב עומד להיסגר כעת.", "falling"),
    "sleep": ("Computer Sleep", "המחשב נכנס למצב שינה.", "falling"),
    "wake": ("Computer Wake", "המחשב התעורר ממצב שינה.", "pushover"),
}


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def log_event(event_type, message):
    entry = json.dumps(
        {
            "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
            "event_type": event_type,
            "message": message,
        },
        ensure_ascii=False,
    )
    lines = []
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, "r", encoding="utf-8", errors="replace") as f:
            lines = [line.rstrip("\r\n") for line in f if line.strip()]
    lines.append(entry)
    if len(lines) > MAX_LOG_LINES:
        lines = lines[-MAX_LOG_LINES:]
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def send_pushover_message(config, title, message, sound="pushover"):
    push = config["pushover"]
    host = socket.gethostname()
    now_str = datetime.datetime.now().strftime("%H:%M:%S")
    data = urllib.parse.urlencode(
        {
            "token": push["api_token"],
            "user": push["user_key"],
            "title": f"{title} ({host})",
            "message": f"{message} [{now_str}]",
            "sound": sound,
        }
    ).encode("utf-8")

    try:
        req = urllib.request.Request("https://api.pushover.net/1/messages.json", data=data)
        with urllib.request.urlopen(req, timeout=10) as response:
            if response.status == 200:
                print(f"[INFO] Notification sent: {title}")
                return True
            print(f"[WARN] Pushover response status: {response.status}")
    except Exception as e:
        print(f"[ERROR] Failed to send notification: {e}")
    return False


def parse_event(argv):
    if len(argv) > 2 and argv[1].lower() == "--event":
        return argv[2].lower()
    if len(argv) > 1 and argv[1].lower() in ("/shutdown", "--shutdown"):
        return "shutdown"
    return "startup"


def main():
    config = load_config()
    key = parse_event(sys.argv)
    title, message, sound = EVENTS.get(key, EVENTS["startup"])
    log_event(title, message)
    send_pushover_message(config, title, message, sound=sound)


if __name__ == "__main__":
    main()
