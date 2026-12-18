# 🍓 Pi-Edge Homelab Infrastructure-as-Code (Linux, Ansible & Observability)

![Linux](https://img.shields.io/badge/Linux-ARM64_%2F_RHCSA-red)
![Ansible](https://img.shields.io/badge/Ansible-Configuration--as--Code-black)
![Docker](https://img.shields.io/badge/Docker-17%2B_Containers-blue)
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
    T1["Tier 1: Pi Local Storage (mmcblk0)\n891 us (<1ms) Read Wait\nPostgres pgvecto-rs & ML Cache"] -->|"backup_to_nas.sh\n(mountpoint -q Guard)"| T2["Tier 2: TerraMaster NAS (TNAS-41C0)\n2x 2TB IronWolf RAID + 120GB SSD Cache (NFSv4)\n~9-14ms Wait | -350 io/s NVR Writes"]
    T2 -->|"Off-Array Cold Backup"| T3["Tier 3: External USB SSD\n1TB SanDisk Extreme (/Volume1/@usb/usbshare1)\nIsolated from RAID Failures"]
```

* **Tier 1 — Pi 5 Local Disk (`mmcblk0`):** `891 µs` (< 1 ms) mean read wait time on Raspberry Pi 5 (8GB) $\rightarrow$ ideal for high-IOPS PostgreSQL (`pgvecto-rs`) & AI model caches.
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
* **The Problem:** Running a vector database (`tensorchord/pgvecto-rs`) and AI ML caches over NFS causes severe latency and locking crashes, while storing terabytes of photos and 24/7 NVR footage locally exhausts Pi storage. Worse, if the NAS drops offline overnight, a naive cron backup writing to `/mnt/nas_shai` silently fills `/` until the server crashes.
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
