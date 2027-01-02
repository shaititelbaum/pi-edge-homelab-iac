#!/usr/bin/env python3
"""Home Assistant helper to send Pushover alerts using /config/secrets.yaml."""

import sys
import urllib.parse
import urllib.request


def load_secrets(path="/config/secrets.yaml"):
    out = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if ":" in line and not line.lstrip().startswith("#"):
                k, v = line.split(":", 1)
                out[k.strip()] = v.strip().strip("\"'")
    return out


def main():
    title = sys.argv[1] if len(sys.argv) > 1 else "Homelab Alert"
    message = sys.argv[2] if len(sys.argv) > 2 else ""
    sound = sys.argv[3] if len(sys.argv) > 3 else "pushover"
    sec = load_secrets()
    data = urllib.parse.urlencode(
        {
            "token": sec["pushover_api_token"],
            "user": sec["pushover_user_key"],
            "title": title,
            "message": message,
            "sound": sound,
        }
    ).encode("utf-8")
    req = urllib.request.Request("https://api.pushover.net/1/messages.json", data=data)
    with urllib.request.urlopen(req, timeout=10) as resp:
        if resp.status != 200:
            sys.exit(1)


if __name__ == "__main__":
    main()
