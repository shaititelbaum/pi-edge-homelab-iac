# 🍓 Pi-Edge Homelab Infrastructure-as-Code (Linux, Ansible & Observability)

![Linux](https://img.shields.io/badge/Linux-ARM64_%2F_RHCSA-red)
![Ansible](https://img.shields.io/badge/Ansible-Configuration--as--Code-black)
![Docker](https://img.shields.io/badge/Docker-19%2B_Containers-blue)
![Observability](https://img.shields.io/badge/Prometheus-Grafana-orange)
[![CI - Security, Lint & IaC Validation](https://github.com/shaititelbaum/pi-edge-homelab-iac/actions/workflows/ci.yml/badge.svg)](https://github.com/shaititelbaum/pi-edge-homelab-iac/actions/workflows/ci.yml)

Infrastructure-as-Code (IaC), Linux kernel/networking automation, hybrid storage tiering, and Prometheus/Grafana observability powering my 24/7 bare-metal **Raspberry Pi (`smpi`) + 3.7TB NFSv4 NAS** home production server.

> Companion repository to **[`smarthome-iot-aws-pipeline`](https://github.com/shaititelbaum/smarthome-iot-aws-pipeline)** (4x ESP32-S3 dual-radar IoT mesh + Terraform/LocalStack AWS Kinesis & S3 Glacier pipeline). Live Pi 5 & TerraMaster NAS uptime metrics from Prometheus are pushed outbound every 15 minutes (0 open router ports) to **[`https://shai.services`](https://shai.services)** via AWS Lambda & DynamoDB.

---

## 🏗 System Architecture

```mermaid
flowchart TD
    subgraph Network_Layer["1. Linux Kernel Networking & Access (RHCSA)"]
        WAN["Wi-Fi 7 Primary Router + Bridged AP\n(192.168.50.0/24 Subnet)"]
        USB_Radio["External Alfa USB Radio\n(wlan1 / MediaTek mt7921u)"]
        Hotspot["systemd: hotspot.service + fix_wifi.sh\n(modprobe recovery, nmcli unmanaged, iptables NAT MASQUERADE)"]
        VPN["WireGuard (wg0) & Tailscale Mesh"]
        PiHole["Pi-hole DNS Sinkhole (:8081)\nWildcard *.pi -> 192.168.50.199"]
        Caddy["Caddy L7 Reverse Proxy (:80)\n+ Homepage Dashboard (home.pi)"]
        WAN --> Hotspot --> USB_Radio
        PiHole -. "*.pi DNS" .-> Caddy
    end

    subgraph Edge_Compute["2. Raspberry Pi Edge Server (smpi - ARM64 Linux, Ansible-Managed)"]
        subgraph Cloud_Stack["Stateful Cloud & AI Photo Stack"]
            Immich["Immich Server + ML Container"]
            PG["PostgreSQL (VectorChord) + Redis\n(Tier 1: Local Disk for High IOPS)"]
            Nextcloud["Nextcloud + Syncthing"]
            Immich --> PG
        end

        subgraph Media_NVR["Edge Computer Vision & Media"]
            Frigate["Frigate NVR (shm_size: 256mb + tmpfs)\nDual-Stream RTSP Object Detection"]
            Jellyfin["Jellyfin Media Server"]
            Telethon["fetch_tv.py (Asyncio/Telethon)\nState Checkpointing + 15m Cron"]
            Telethon --> Jellyfin
        end

        subgraph Automation["Disaster Recovery & Observability"]
            Backup["backup_to_nas.sh (Nightly Cron)\nmountpoint -q Guard + 7-Day Pruning"]
            PromGraf["Prometheus + Grafana + Node Exporter + cAdvisor"]
        end
    end

    subgraph Storage_Tier["3. Hybrid Storage & 3-Tier Backup (TNAS-41C0 - 192.168.50.179)"]
        NFS["/mnt/nas_shai (3.7TB RAID + Internal SSD Cache via NFSv4)\nBulk Photos, Nextcloud Data, 7-Day NVR Video, Tar Snapshots"]
        ColdUSB["External 1TB SanDisk Extreme USB SSD (/Volume1/@usb/usbshare1)\nOff-Array Cold Backup Tier"]
        NFS -->|Off-Array Replication| ColdUSB
    end

    Immich -->|Tier 2 Bulk Media| NFS
    Nextcloud -->|Tier 2 User Files| NFS
    Frigate -->|Continuous Video| NFS
    Backup -->|Local Snapshot| NFS
```

---

## 📊 Live Observability & 3-Tier Storage Latency Proof (Prometheus + Grafana)

Deployed declaratively via Ansible (`--tags monitoring`) with auto-provisioned dashboards (`grafana-dashboards.yml` + `node-exporter-full.json`), scraping both the **Raspberry Pi (`smpi`)** and the **TerraMaster NAS (`TNAS-41C0` at `192.168.50.179:9100`)**:

```mermaid
flowchart LR
    T1["Tier 1: Pi Local Storage (mmcblk0)\n891 us (<1ms) Read Wait\nPostgres VectorChord & ML Cache"] -->|"backup_to_nas.sh\n(mountpoint -q Guard)"| T2["Tier 2: TerraMaster NAS (TNAS-41C0)\n2x 2TB IronWolf RAID + 120GB SSD Cache (NFSv4)\n~9-14ms Wait | -350 io/s NVR Writes"]
    T2 -->|"Off-Array Cold Backup"| T3["Tier 3: External USB SSD\n1TB SanDisk Extreme (/Volume1/@usb/usbshare1)\nIsolated from RAID Failures"]
```

* **Tier 1 — Pi 5 Local Disk (`mmcblk0`):** `891 µs` (< 1 ms) mean read wait time on Raspberry Pi 5 (8GB) $\rightarrow$ ideal for high-IOPS PostgreSQL (`VectorChord`) & AI model caches.
* **Tier 2 — 3.7TB NAS RAID + 120GB SSD Cache (`TNAS-41C0`):** TerraMaster NAS with **2x 2TB Seagate IronWolf SATA III** drives in RAID + **120GB SATA III internal SSD cache** (`13.9 weeks` uptime, steady `-350 io/s` Frigate NVR write stream at `~9–14 ms` wait time) $\rightarrow$ ideal for bulk photos, Nextcloud, NVR video, and nightly `pi-server` tar snapshots.
* **Tier 3 — Cold External USB SSD (`/Volume1/@usb/usbshare1`):** **1TB SanDisk Extreme** external USB SSD attached to the NAS providing physical isolation from RAID/controller failures.
* **Power Resilience (UPS):** Entire compute, storage, and network stack (Pi 5, TerraMaster NAS, router, and IP camera) is backed by a **Tadiran Pro 1000VA / 600W Gen3 UPS** to prevent RAID/PostgreSQL corruption on dirty shutdowns and maintain continuous NVR recording during power outages.

| Raspberry Pi Edge Node (`smpi`) — System Overview | Raspberry Pi (`smpi`) — Local Disk IOPS & `<1ms` Latency |
| :---: | :---: |
| ![Pi Overview](docs/screenshots/grafana-pi-overview.png) | ![Pi Storage](docs/screenshots/grafana-pi-storage.png) |

| TerraMaster NAS (`TNAS-41C0`) — System Overview | TerraMaster NAS (`TNAS-41C0`) — RAID IOPS & Throughput |
| :---: | :---: |
| ![NAS Overview](docs/screenshots/grafana-nas-overview.png) | ![NAS Storage](docs/screenshots/grafana-nas-storage.png) |

---

## 🔧 4 Real-World Engineering Case Studies ("Problem $\rightarrow$ Fix")

### 1. Hybrid Storage Tiering & Unmounted-NFS Root Disk Protection
* **The Problem:** Running a vector database (`PostgreSQL + VectorChord`) and AI ML caches over NFS causes severe latency and locking crashes, while storing terabytes of photos and 24/7 NVR footage locally exhausts Pi storage. Worse, if the NAS drops offline overnight, a naive cron backup writing to `/mnt/nas_shai` silently fills `/` until the server crashes.
* **The Engineering Fix:** Pinned high-IOPS workloads (`immich_postgres` and ML cache) to local disk while mounting the 3.7TB NAS via `/etc/fstab` (`defaults,timeo=900,retrans=5,_netdev`). Engineered `automation/backup_to_nas.sh` to verify `mountpoint -q` before writing, attempt auto-remount, abort safely on failure, and enforce 7-day retention (`find -mtime +7`).

### 2. Self-Healing Linux Wireless Router & Kernel Module Recovery
* **The Problem:** Operating an external Alfa USB Wi-Fi adapter (`wlan1`, MediaTek `mt7921u`) as an isolated NAT hotspot (`192.168.10.1/24`) failed on reboot whenever `NetworkManager` hijacked the interface, `dnsmasq` collided with `Pi-hole`/`udhcpd`, or the USB driver hung.
* **The Engineering Fix (`networking/hotspot.service` & `networking/fix_wifi.sh`):** Built a custom `systemd` unit with `ExecStartPre`/`ExecStartPost` hooks and a recovery script that masks `dnsmasq`, hot-reloads `mt7921u` (`modprobe -r` / `modprobe`), sets `nmcli device set wlan1 managed no`, enables IPv4 forwarding, and idempotently applies `iptables` NAT masquerading.

### 3. Edge Computer Vision Resource Tuning & Subnet CIDR Migration
* **The Problem:** Decoding full-res RTSP streams for AI object detection saturates ARM64 CPU cores and causes heavy disk wear. Additionally, upgrading to a Wi-Fi 7 primary router + bridged AP migrated the LAN from `192.168.1.0/24` to `192.168.50.0/24`.
* **The Engineering Fix (`compose/media-nvr-stack/`):** Configured dual-stream RTSP ingestion from a **Reolink E1 Zoom V2 5MP** camera in Frigate (`896x512 @ 5fps` `Preview_01_sub` substream for CPU detection; `Preview_01_main` main stream direct-to-disk on NFS), allocated `shm_size: "256mb"` + `tmpfs` RAM cache, and parameterized host/NAS IPs via `.env` and Ansible inventory.

### 4. Zero-Trust Remote Access & Multi-User Least-Privilege Isolation
* **The Problem:** Accessing sensitive home services remotely—live **Frigate NVR security cameras**, **Immich** family photos, **Nextcloud** files, and **NAS** shares—via traditional router port-forwarding exposes the home network to brute-force and exploit risks. Additionally, multiple family members share the same underlying NAS and cloud apps.
* **The Engineering Fix:**
  * **Zero Open WAN Ports (`Tailscale` + `WireGuard`):** Deployed `tailscaled` and `wg-quick@wg0` on the Pi so all remote access to Frigate NVR, Immich, Nextcloud, Grafana, and SSH traverses an encrypted mesh/VPN tunnel with zero ports exposed to the public internet.
  * **Multi-User RBAC & Non-Root Isolation:** Enforced per-user ACLs and isolated shares on the TerraMaster NAS, separate user accounts across Immich and Nextcloud, and non-root container UIDs (`UID 1000` for Jellyfin/Syncthing, `UID 999` `0700` for PostgreSQL).

---

## 🌐 Internal Layer-7 Reverse Proxy & Dashboard (`*.pi` via Caddy + Homepage)

Deployed declaratively via Ansible (`--tags ingress`) using **Caddy v2** (`network_mode: host` on port `80`), **Homepage** (`ghcr.io/gethomepage/homepage` on port `3005`), and **Pi-hole v6** wildcard DNS (`address=/.pi/192.168.50.199`, admin UI relocated to port `8081` so Caddy owns port `80` without disrupting `network_mode: host` containers):

![Homepage Internal Ingress Dashboard](docs/screenshots/homepage-dashboard.png)

| Internal URL | Upstream Target (`127.0.0.1`) | Notes |
| :--- | :--- | :--- |
| **`http://home.pi`** | Homepage (`:3005`) | Landing dashboard + live Pi 5 resource & service status dots (also default `:80` IP fallback) |
| **`http://ha.pi`** | Home Assistant (`:8123`) | Trusted local reverse proxy (`127.0.0.1`, `::1`) + native WebSocket proxying |
| **`http://esphome.pi`** | ESPHome (`:6052`) | ESP32-S3 OTA dashboard & live serial logs |
| **`http://immich.pi`** | Immich (`:2283`) | Self-hosted AI photo & video cloud |
| **`http://grafana.pi`** | Grafana (`:3000`) | Auto-provisioned Pi 5 & NAS dashboards |
| **`http://prometheus.pi`** | Prometheus (`:9090`) | Metrics scraper & TSDB |
| **`http://frigate.pi`** | Frigate NVR (`:5000`) | Live camera streams & AI object detection |
| **`http://jellyfin.pi`** | Jellyfin (`:8096`) | Home media streaming server |
| **`http://nextcloud.pi`** | Nextcloud (`:8080`) | `nextcloud.pi` registered in `trusted_domains` + `127.0.0.1` in `trusted_proxies` |
| **`http://syncthing.pi`** | Syncthing (`:8384`) | Caddy rewrites upstream `Host` header to satisfy Syncthing DNS-rebinding checks |
| **`http://pihole.pi`** | Pi-hole v6 (`:8081`) | Bare `/` redirects cleanly to `/admin/` (`FTLCONF_webserver_port=8081o,[::]:8081o`) |
| **`http://nas.pi`** | TerraMaster NAS (`192.168.50.179:8181`) | TNAS-41C0 TOS web UI + live 3.7TB free-space widget in Homepage |

> **DNS Resolution:** Point your router LAN DHCP DNS to `192.168.50.199` (Pi-hole) for whole-LAN `*.pi` resolution, configure macOS Split DNS (`/etc/resolver/pi` with `nameserver 192.168.50.199`), or add Tailscale Split DNS (`pi` $\rightarrow$ `100.102.219.71`) with subnet routing (`192.168.50.0/24`) for remote access (`FTLCONF_dns_listeningMode=ALL`).

---

## 📂 Repository Structure

```text
pi-edge-homelab-iac/
├── README.md
├── .env.example
├── .gitignore
├── .github/
│   └── workflows/
│       └── ci.yml                             # Gitleaks secret scan, yamllint, Ansible syntax, Compose & ShellCheck
├── ansible/
│   ├── inventory.ini                          # Target Raspberry Pi host inventory
│   └── site.yml                               # Declarative Ansible playbook (NFS, systemd, cron, monitoring, ingress)
├── compose/
│   ├── cloud-stack/docker-compose.yml         # Immich v4, VectorChord PG14, Nextcloud 35, Syncthing, Pi-hole (port 8081)
│   ├── ingress-stack/                         # Caddy L7 reverse proxy, Homepage dashboard & *.pi wildcard DNS rule
│   │   ├── docker-compose.yml
│   │   ├── Caddyfile
│   │   ├── 02-homelab-wildcard.conf
│   │   └── homepage/                          # settings.yaml, services.yaml, widgets.yaml, bookmarks.yaml
│   ├── media-nvr-stack/                       # Frigate NVR (tmpfs + 256MB shm) & Jellyfin
│   └── monitoring-stack/                      # Prometheus, Grafana, Node Exporter, cAdvisor
├── networking/
│   ├── hotspot.service                        # Custom systemd unit for isolated NAT hotspot (wlan1)
│   └── fix_wifi.sh                            # Self-healing mt7921u kernel module & iptables recovery
├── docs/
│   ├── router/router-config.md                # Sanitized ASUS RT-BE90U DDNS, DHCP, WireGuard & WoL blueprint
│   ├── wollow/wolow-config.md                 # Sanitized Wolow + zero-port-forward remote PC control guide
│   └── screenshots/                           # Grafana & Homepage observability screenshots
└── automation/
    ├── backup_to_nas.sh                       # Mountpoint-guarded NAS backup + 7d retention + S3 hook
    ├── fetch_tv.py                            # Asyncio/Telethon media ingestion daemon
    ├── auto_download.sh                       # 15-minute cron wrapper
    ├── homelab_health_alert.py                # State-deduplicated Pushover health monitor (SD, NAS NFS, Docker)
    ├── homelab-health-alert.service           # systemd oneshot unit for health monitor
    ├── homelab-health-alert.timer             # 15-minute systemd timer
    ├── homeassistant/                         # HA Pushover helper + sanitized Desktop PC SSH/WoL blueprint
    └── windows/                               # WindowsMonitor.py (Pushover), config.json.example & task installer
```

---

## 🚀 Quick Start

```bash
# 1. Dry-run Ansible Configuration-as-Code against the Raspberry Pi
cd ansible
ansible-playbook -i inventory.ini site.yml --check --diff

# 2. Deploy & Launch Prometheus + Grafana Observability Stack via Ansible
ansible-playbook -i inventory.ini site.yml --tags monitoring
# Open Grafana at http://grafana.pi (or port 3000)

# 3. Deploy & Launch Caddy L7 Reverse Proxy + Homepage Dashboard + *.pi DNS via Ansible
ansible-playbook -i inventory.ini site.yml --tags ingress
# Open Homepage at http://home.pi (or http://192.168.50.199)
```
