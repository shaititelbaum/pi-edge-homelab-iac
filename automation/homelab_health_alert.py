#!/usr/bin/env python3
"""Pi 5 (smpi) Homelab Health Monitor -> Pushover Alerts (state-deduplicated)."""

import json
import os
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request

ENV_FILE = "/home/shai/.config/homelab-alerts.env"
STATE_FILE = "/tmp/homelab-alert-state.json"
DISK_THRESHOLD_PCT = 85
NAS_MOUNT = "/mnt/nas_shai"
CORE_CONTAINERS = [
    "caddy",
    "pihole",
    "homeassistant",
    "immich_server",
    "immich_postgres",
    "nextcloud",
    "syncthing",
]


def load_env(path):
    env = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip("\"'")
    return env


def send_pushover(env, title, message, sound="pushover", priority=0):
    data = urllib.parse.urlencode(
        {
            "token": env["PUSHOVER_API_TOKEN"],
            "user": env["PUSHOVER_USER_KEY"],
            "title": title,
            "message": message,
            "sound": sound,
            "priority": str(priority),
        }
    ).encode("utf-8")
    req = urllib.request.Request("https://api.pushover.net/1/messages.json", data=data)
    with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.status == 200


def check_health():
    issues = {}

    usage = shutil.disk_usage("/")
    pct = round((usage.used / usage.total) * 100, 1)
    if pct >= DISK_THRESHOLD_PCT:
        issues["root_disk"] = f"Pi 5 SD card at {pct}% (>= {DISK_THRESHOLD_PCT}%)"

    if not os.path.ismount(NAS_MOUNT):
        issues["nas_mount"] = f"NAS NFS mount {NAS_MOUNT} is NOT mounted"
    else:
        try:
            subprocess.run(
                ["ls", NAS_MOUNT],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
                check=True,
            )
        except Exception:
            issues["nas_mount"] = f"NAS NFS mount {NAS_MOUNT} is unresponsive"

    try:
        out = subprocess.check_output(
            ["docker", "ps", "--format", "{{.Names}}"], text=True, timeout=10
        )
        running = set(out.splitlines())
        down = [c for c in CORE_CONTAINERS if c not in running]
        if down:
            issues["containers"] = f"Stopped containers: {', '.join(down)}"
    except Exception as e:
        issues["docker"] = f"Docker check failed: {e}"

    return issues, pct


def main():
    env = load_env(ENV_FILE)
    if "--test" in sys.argv:
        issues, pct = check_health()
        status = "All healthy" if not issues else "; ".join(issues.values())
        ok = send_pushover(
            env,
            "Homelab Monitor Active (smpi)",
            f"Pi 5 SD: {pct}% | NAS: OK | Status: {status}",
            sound="magic",
        )
        print("TEST_PUSHOVER_OK" if ok else "TEST_PUSHOVER_FAILED")
        sys.exit(0 if ok else 1)

    prev = {}
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                prev = json.load(f)
        except Exception:
            prev = {}

    curr, _ = check_health()

    new_alerts = {k: v for k, v in curr.items() if k not in prev}
    resolved = [k for k in prev if k not in curr]

    if new_alerts:
        body = "\n".join(f"- {v}" for v in new_alerts.values())
        send_pushover(env, "Homelab Alert (smpi)", body, sound="siren", priority=1)

    if resolved and not curr:
        send_pushover(
            env,
            "Homelab Recovered (smpi)",
            f"All clear (recovered: {', '.join(resolved)})",
            sound="magic",
            priority=0,
        )

    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(curr, f)


if __name__ == "__main__":
    main()
