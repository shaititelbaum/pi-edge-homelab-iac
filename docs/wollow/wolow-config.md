# Wolow & Zero-Port-Forward Desktop PC Power Control Blueprint

Sanitized reference for recreating the iOS **Wolow** app + **Wolow Companion** setup alongside ASUS WireGuard VPN and Home Assistant.
**Local CSV export (`device-configurations.csv`):** Kept off-repo (excluded via `.git/info/exclude`) to avoid publishing LAN MAC addresses.

---

## 1. Wolow iOS App (`Edit Device`)
- **Device Name:** `Desktop-PC`
- **MAC Address:** `<PC-MAC-ADDRESS>` (Intel I226-V Ethernet NIC; `Wake on Magic Packet` & `Wake On Magic Packet From S5` enabled)
- **Target IP / Broadcast (Field 3):** `192.168.50.255` (LAN subnet broadcast for local Wi-Fi Wake-on-LAN)
- **Status / Companion IP (Field 4):** `192.168.50.100` (pinned via ASUS RT-BE90U DHCP Manual Assignment)
- **WoL Port (Field 5):** `9` (UDP)

---

## 2. Wolow Companion (Windows PC)
- **Listening Port:** TCP/UDP `20388` (Windows Firewall inbound allowed on LAN)
- **WAN Exposure:** **None** — Port `20388` is NEVER forwarded on the router. Remote status, sleep, lock, restart, and shutdown traverse the encrypted ASUS WireGuard VPN (`<hostname>.asuscomm.com:51820`).

---

## 3. Remote Wake Architecture (Zero Open Ports, Zero Subscriptions)
Because Layer-2 WoL broadcasts do not cross Layer-3 WireGuard tunnels (`10.6.0.x` → `192.168.50.0/24`):
- **At home (Wi-Fi):** Wolow, Home Assistant (`http://ha.pi`), or ASUS Router UI all wake the PC.
- **Away (WireGuard VPN On-Demand):** Wake via **Home Assistant (`switch.desktop_pc` on Pi 5)** or **ASUS Router app (`Network Tools → Wake on LAN`)**; control Sleep / Reboot / Shutdown / Lock via Home Assistant (`button.desktop_pc_*`) or Wolow Companion (`192.168.50.100:20388`).
