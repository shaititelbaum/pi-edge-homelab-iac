# Primary Router Configuration Blueprint (ASUS RT-BE90U)

Sanitized reference for rebuilding or auditing the primary LAN router.
**Full binary backup (`.cfg`):** Stored off-repo on NAS / SyncLink (**never commit `.cfg` files** — they contain Wi-Fi passphrases, admin credentials, and WireGuard private keys).

---

## 1. Hardware & Mode
- **Model:** ASUS RT-BE90U (Wi-Fi 7)
- **Operation Mode:** Wireless router
- **Router LAN IP:** `192.168.50.1`
- **Subnet:** `192.168.50.0/24`
- **Secondary AP:** D-Link DSL-245GR in AP Mode only (5GHz Channel `36`, DHCP/routing/firewall disabled)

---

## 2. LAN & DHCP (Pi-hole Integration)
- **DHCP DNS Server:** `192.168.50.199` (`smpi` / Pi-hole v6)
- **Advertise router's IP in addition to user-specified DNS:** `No` (ensures LAN clients only use Pi-hole so `*.pi` wildcard DNS works)

---

## 3. WAN & DDNS
- **Port Forwarding / DMZ:** Disabled (zero open WAN ports for homelab HTTP services)
- **DDNS:** Enabled (`WWW.ASUS.COM` → `<hostname>.asuscomm.com`)
- **HTTPS/SSL Certificate:** `Auto`

---

## 4. WireGuard VPN Server (`VPN → VPN Server → WireGuard VPN`)
- **Status:** Enabled
- **Access Intranet:** Enabled
- **Tunnel IPv4 Address:** `10.6.0.1/32`
- **Listen Port:** `51820` (UDP)
- **Registered Peers:**
  - `iPhone` (`10.6.0.2/32`, Client Allowed IPs: `0.0.0.0/0`)
  - `iPad`
  - `Mac Neo`
- **Client Notes (iOS / macOS WireGuard App):**
  - **Endpoint:** `<hostname>.asuscomm.com:51820`
  - **DNS servers:** `192.168.50.199` (Pi-hole, so `*.pi` internal domains resolve over the tunnel)
  - **Persistent keepalive:** `25` seconds
  - **On-Demand Activation:** Enabled (`Wi-Fi or cellular`, excluding home SSIDs)

---

## 5. Backup & Restore Procedure
1. **Export:** `Administration → Restore/Save/Upload Setting` → leave the debugging checkbox **unchecked** → click **Save setting**.
2. **Store:** Save the `.cfg` file to your NAS / SyncLink backup folder (never in Git).
3. **Restore:** `Administration → Restore/Save/Upload Setting` → **Restore setting → Upload** the `.cfg` file.
