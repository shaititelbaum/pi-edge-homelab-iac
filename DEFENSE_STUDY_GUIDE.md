# Defense Study Guide — `pi-edge-homelab-iac`

Quick interview & code-review defense notes for major infrastructure changes in this repository.

---

## Pushover Homelab Health Monitor & Zero-Port-Forward Remote WoL (2027-01-02)

### 60-Second Defense Brief
1. **Why this approach:** A lightweight Python script (`homelab_health_alert.py`) driven by a 15-minute `systemd` timer monitors the three highest-impact homelab failure modes (Pi 5 SD fill `>= 85%`, TerraMaster NAS NFS mount drop/hang, and stopped core Docker containers) with local state deduplication (`/tmp/homelab-alert-state.json`) so it fires once on failure and once on recovery via outbound Pushover HTTPS — zero Alertmanager RAM overhead and zero open WAN ports. Similarly, pinning Desktop-PC DHCP (`192.168.50.100`) and triggering Layer-2 Wake-on-LAN from inside the LAN (router UI or Pi 5 Home Assistant) over WireGuard avoids exposing WAN ports or hitting router ARP expiry.
2. **What would have been simpler:** Adding Prometheus Alertmanager (another always-on container + webhook bridge for Pushover) or forwarding UDP port `9` and port `20388` on the router for WAN Wake-on-LAN.
3. **Where it could break / edge cases:** If `/tmp` clears on Pi reboot during an ongoing outage, one duplicate alert fires after reboot (acceptable fail-safe); if the WAN link itself is down, outbound Pushover calls fail until connectivity returns (handled cleanly on the next 15-minute timer tick); secrets live strictly in `chmod 600` `/home/shai/.config/homelab-alerts.env` (never in Git).

| Component | What Changed | Why | Defense |
| :--- | :--- | :--- | :--- |
| `automation/homelab_health_alert.py` + `systemd` timer | 15m checks for `/` disk, `/mnt/nas_shai` NFS, and core containers → Pushover | Catch silent NFS drops (TOS ACL side-effects) or SD fill before services crash | Standard library only (zero pip deps), `chmod 600` env file, state-deduplicated to prevent alert fatigue |
| `ansible/site.yml` (`tags: [monitoring, alerts]`) | Declaratively deploys script + unit + timer | Zero ClickOps drift on Pi rebuild | Idempotent Ansible copy + `systemd` module |
| `docs/router/router-config.md` | Documented pinned Desktop-PC DHCP + Router/Pi 5 WoL over WireGuard | Keep port forwarding completely disabled on ASUS RT-BE90U | Layer-2 WoL broadcasts don't cross Layer-3 WireGuard tunnels and router ARP expires ~15m after shutdown, so LAN-originated WoL over VPN is both safer and more reliable |
| `automation/windows/` + `automation/homeassistant/` + `docs/wollow/wolow-config.md` | Sanitized `WindowsMonitor.py`, task installer (`%LOCALAPPDATA%\Programs\`), HA SSH power controls & Pushover helper, and Wolow blueprint | Full reproducibility across PC & Pi rebuilds with zero secrets in Git | Portable apps moved to user-writable `%LOCALAPPDATA%\Programs\` (avoids `Program Files` ACL write errors for logs); real `config.json` & Wolow CSV stay off-repo/NAS-only |
