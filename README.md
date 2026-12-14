# 🍓 Pi-Edge Homelab Infrastructure-as-Code (Linux, Ansible & Observability)

![Linux](https://img.shields.io/badge/Linux-ARM64_%2F_RHCSA-red)
![Ansible](https://img.shields.io/badge/Ansible-Configuration--as--Code-black)
![Docker](https://img.shields.io/badge/Docker-17%2B_Containers-blue)
![Observability](https://img.shields.io/badge/Prometheus-Grafana-orange)
[![CI - Security, Lint & IaC Validation](https://github.com/shaititelbaum/pi-edge-homelab-iac/actions/workflows/ci.yml/badge.svg)](https://github.com/shaititelbaum/pi-edge-homelab-iac/actions/workflows/ci.yml)

Infrastructure-as-Code (IaC), Linux kernel/networking automation, hybrid storage tiering, and Prometheus/Grafana observability powering my 24/7 bare-metal **Raspberry Pi (`smpi`) + 3.7TB NFSv4 NAS** home production server.

> Companion repository to **[`smarthome-iot-aws-pipeline`](https://github.com/shaititelbaum/smarthome-iot-aws-pipeline)** (4x ESP32-S3 dual-radar IoT mesh + Terraform/LocalStack AWS Kinesis & S3 Glacier pipeline).

---

## 🏗 System Architecture

```mermaid
flowchart TD
    subgraph Network_Layer["1. Linux Kernel Networking & Access (RHCSA)"]
        WAN["Wi-Fi 7 Primary Router + Bridged AP\n(192.168.50.0/24 Subnet)"]
        USB_Radio["External Alfa USB Radio\n(wlan1 / MediaTek mt7921u)"]
        Hotspot["systemd: hotspot.service + fix_wifi.sh\n(modprobe recovery, nmcli unmanaged, iptables NAT MASQUERADE)"]
        VPN["WireGuard (wg0) & Tailscale Mesh"]
        PiHole["Pi-hole DNS Sinkhole"]
        WAN --> Hotspot --> USB_Radio
    end

    subgraph Edge_Compute["2. Raspberry Pi Edge Server (smpi - ARM64 Linux, Ansible-Managed)"]
        subgraph Cloud_Stack["Stateful Cloud & AI Photo Stack"]
            Immich["Immich Server + ML Container"]
            PG["PostgreSQL (pgvecto-rs) + Redis\n(Tier 1: Local Disk for High IOPS)"]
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

    subgraph Storage_Tier["3. Hybrid Storage Tier (3.7TB NFSv4 NAS - 192.168.50.179)"]
        NFS["/mnt/nas_shai (NFSv4: timeo=900,retrans=5,_netdev)\nBulk Photos, Nextcloud Data, 7-Day NVR Video, Tar Snapshots"]
    end

    Immich -->|Tier 2 Bulk Media| NFS
    Nextcloud -->|Tier 2 User Files| NFS
    Frigate -->|Continuous Video| NFS
    Backup -->|Local Snapshot| NFS
```

---

## 📊 Live Observability & Storage Latency Proof (Prometheus + Grafana)

Deployed declaratively via Ansible (`--tags monitoring`) with auto-provisioned dashboards (`grafana-dashboards.yml` + `node-exporter-full.json`), scraping both the **Raspberry Pi (`smpi`)** and the **TerraMaster NAS (`TNAS-41C0` at `192.168.50.179:9100`)**:

* **Why Hybrid Storage Tiering Works (Telemetry Proof):**
  * **Tier 1 — Pi Local Disk (`mmcblk0`):** `891 µs` (< 1 ms) mean read wait time $\rightarrow$ ideal for high-IOPS PostgreSQL (`pgvecto-rs`) & AI model caches.
  * **Tier 2 — 3.7TB NAS RAID (`TNAS-41C0`):** `13.9 weeks` uptime, `12.2–21.8 ms` mean read wait time (and `8.9K io/s` burst capacity) $\rightarrow$ ideal for bulk photos, Nextcloud, Frigate NVR video, and tar snapshots.

| Raspberry Pi Edge Node (`smpi`) — System Overview | Raspberry Pi (`smpi`) — Local Disk IOPS & `<1ms` Latency |
| :---: | :---: |
| ![Pi Overview](docs/screenshots/grafana-pi-overview.png) | ![Pi Storage](docs/screenshots/grafana-pi-storage.png) |

| TerraMaster NAS (`TNAS-41C0`) — System Overview | TerraMaster NAS (`TNAS-41C0`) — RAID IOPS & Throughput |
| :---: | :---: |
| ![NAS Overview](docs/screenshots/grafana-nas-overview.png) | ![NAS Storage](docs/screenshots/grafana-nas-storage.png) |

---

## 🔧 3 Real-World Engineering Case Studies ("Problem $\rightarrow$ Fix")

### 1. Hybrid Storage Tiering & Unmounted-NFS Root Disk Protection
* **The Problem:** Running a vector database (`tensorchord/pgvecto-rs`) and AI ML caches over NFS causes severe latency and locking crashes, while storing terabytes of photos and 24/7 NVR footage locally exhausts Pi storage. Worse, if the NAS drops offline overnight, a naive cron backup writing to `/mnt/nas_shai` silently fills `/` until the server crashes.
* **The Engineering Fix:** Pinned high-IOPS workloads (`immich_postgres` and ML cache) to local disk while mounting the 3.7TB NAS via `/etc/fstab` (`defaults,timeo=900,retrans=5,_netdev`). Engineered `automation/backup_to_nas.sh` to verify `mountpoint -q` before writing, attempt auto-remount, abort safely on failure, and enforce 7-day retention (`find -mtime +7`).

### 2. Self-Healing Linux Wireless Router & Kernel Module Recovery
* **The Problem:** Operating an external Alfa USB Wi-Fi adapter (`wlan1`, MediaTek `mt7921u`) as an isolated NAT hotspot (`192.168.10.1/24`) failed on reboot whenever `NetworkManager` hijacked the interface, `dnsmasq` collided with `Pi-hole`/`udhcpd`, or the USB driver hung.
* **The Engineering Fix (`networking/hotspot.service` & `networking/fix_wifi.sh`):** Built a custom `systemd` unit with `ExecStartPre`/`ExecStartPost` hooks and a recovery script that masks `dnsmasq`, hot-reloads `mt7921u` (`modprobe -r` / `modprobe`), sets `nmcli device set wlan1 managed no`, enables IPv4 forwarding, and idempotently applies `iptables` NAT masquerading.

### 3. Edge Computer Vision Resource Tuning & Subnet CIDR Migration
* **The Problem:** Decoding full-res RTSP streams for AI object detection saturates ARM64 CPU cores and causes heavy disk wear. Additionally, upgrading to a Wi-Fi 7 primary router + bridged AP migrated the LAN from `192.168.1.0/24` to `192.168.50.0/24`.
* **The Engineering Fix (`compose/media-nvr-stack/`):** Configured dual-stream RTSP in Frigate (`896x512 @ 5fps` substream for CPU detection; main stream direct-to-disk on NFS), allocated `shm_size: "256mb"` + `tmpfs` RAM cache, and parameterized host/NAS IPs via `.env` and Ansible inventory.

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
│   └── site.yml                               # Declarative Ansible playbook (NFS, systemd, cron, monitoring)
├── compose/
│   ├── cloud-stack/docker-compose.yml         # Immich, pgvecto-rs, Nextcloud, Syncthing, Pi-hole
│   ├── media-nvr-stack/                       # Frigate NVR (tmpfs + 256MB shm) & Jellyfin
│   └── monitoring-stack/                      # Prometheus, Grafana, Node Exporter, cAdvisor
├── networking/
│   ├── hotspot.service                        # Custom systemd unit for isolated NAT hotspot (wlan1)
│   └── fix_wifi.sh                            # Self-healing mt7921u kernel module & iptables recovery
└── automation/
    ├── backup_to_nas.sh                       # Mountpoint-guarded NAS backup + 7d retention + S3 hook
    ├── fetch_tv.py                            # Asyncio/Telethon media ingestion daemon
    └── auto_download.sh                       # 15-minute cron wrapper
```

---

## 🚀 Quick Start

```bash
# 1. Dry-run Ansible Configuration-as-Code against the Raspberry Pi
cd ansible
ansible-playbook -i inventory.ini site.yml --check --diff

# 2. Deploy & Launch Prometheus + Grafana Observability Stack via Ansible
ansible-playbook -i inventory.ini site.yml --tags monitoring
# Open Grafana on port 3000 ("Node Exporter Full" dashboard is auto-provisioned!)
```
