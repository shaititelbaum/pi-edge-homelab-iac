# 🍓 Pi-Edge Homelab & Hybrid-Cloud Infrastructure (IaC)

![Linux](https://img.shields.io/badge/Linux-ARM64_%2F_RHCSA-red)
![Ansible](https://img.shields.io/badge/Ansible-Configuration--as--Code-black)
![Terraform](https://img.shields.io/badge/Terraform-AWS_%2F_LocalStack-purple)
![Docker](https://img.shields.io/badge/Docker-13%2B_Containers-blue)
![Observability](https://img.shields.io/badge/Prometheus-Grafana-orange)
![IoT](https://img.shields.io/badge/ESP32--S3-mmWave_Radar_Mesh-teal)

Welcome to **`pi-edge-homelab-iac`**—the Infrastructure-as-Code (IaC), Linux kernel/networking automation, observability stack, and AWS hybrid-cloud bridge powering my 24/7 bare-metal **Raspberry Pi (`smpi`) + 3.7TB NFSv4 NAS** home production environment.

> **Why this repository exists:** Unlike ephemeral tutorial labs, this environment runs 24/7 in production serving real family photo/AI cloud workloads, computer vision NVR security streams, a 4-node ESP32-S3 dual-radar IoT sensor mesh, and an isolated NAT Wi-Fi router. Every script, configuration, and architectural pattern in this repository was engineered to solve a real-world hardware, storage I/O, or Linux networking bottleneck.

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

        subgraph IoT_CV["Edge IoT & Computer Vision Stack"]
            ESP["4x ESP32-S3 Nodes (ESP-IDF YAML)\nDual 256k-Baud UART Radars (LD2450 + LD2410C) + I2S Mic"]
            MQTT["Eclipse Mosquitto MQTT Broker"]
            HA["Home Assistant Core"]
            Frigate["Frigate NVR (shm_size: 256mb + tmpfs)\nDual-Stream RTSP Object Detection"]
            ESP -->|Telemetry| MQTT --> HA
        end

        subgraph Automation["Automation & Observability"]
            Telethon["fetch_tv.py (Asyncio/Telethon)\nState Checkpointing + 15m Cron"]
            Backup["backup_to_nas.sh (Nightly Cron)\nmountpoint -q Guard + 7-Day Pruning"]
            PromGraf["Prometheus + Grafana + Node Exporter + cAdvisor"]
        end
    end

    subgraph Storage_Tier["3. Hybrid Storage Tier (3.7TB NFSv4 NAS - 192.168.50.179)"]
        NFS["/mnt/nas_shai (NFSv4: timeo=900,retrans=5,_netdev)\nBulk Photos, Nextcloud Data, 7-Day NVR Video, Tar Snapshots"]
    end

    subgraph AWS_Bridge["4. Hybrid Cloud Bridge (Terraform + AWS / LocalStack $0 Emulator)"]
        S3["Amazon S3 DR Bucket\nLifecycle: Standard -> Standard-IA (7d) -> Glacier (30d) -> Expire (90d)"]
        Kinesis["Amazon Kinesis Data Stream\n(smarthome-radar-telemetry)"]
        DDB["Amazon DynamoDB\n(RadarOccupancyEvents)"]
    end

    Immich -->|Tier 2 Bulk Media| NFS
    Nextcloud -->|Tier 2 User Files| NFS
    Frigate -->|Continuous Video| NFS
    Backup -->|Local Snapshot| NFS
    Backup -->|Offsite DR Sync| S3
    MQTT -->|mqtt_to_kinesis.py (boto3)| Kinesis --> DDB
```

---

## 🔧 4 Real-World Engineering Case Studies ("Problem $\rightarrow$ Fix")

### Case Study 1: Hybrid Storage Tiering & Unmounted-NFS Root Disk Protection
* **The Problem:** Running a vector database (`tensorchord/pgvecto-rs` for Immich facial/clip embeddings) and AI machine-learning model caches over a network NFS mount causes severe latency and SQLite/Postgres file-locking crashes. Conversely, storing terabytes of raw photos and 24/7 NVR camera footage locally quickly exhausts local Pi storage. Worse, if the NAS temporarily drops offline overnight, a naive cron backup writing to `/mnt/nas_shai` will silently write into the unmounted local directory and fill up `/` (100% disk full outage).
* **The Engineering Fix:**
  1. **IOPS vs. Capacity Tiering (`compose/cloud-stack/docker-compose.yml`):** Pinned high-IOPS workloads (`immich_postgres` and `immich_machine_learning` model cache) to local low-latency disk while mounting the 3.7TB NAS (`192.168.50.179:/Volume1/storage`) via `/etc/fstab` with resilient NFSv4 options (`defaults,timeo=900,retrans=5,_netdev`).
  2. **Mountpoint-Guarded Backups (`automation/backup_to_nas.sh`):** Engineered the nightly backup pipeline to explicitly verify `mountpoint -q /mnt/nas_shai` prior to archiving, attempt auto-remediation (`sudo mount`), abort safely if unreachable, prune local snapshots older than 7 days (`find -mtime +7`), and sync offsite copies to an S3 bucket governed by Terraform Glacier Lifecycle rules.

### Case Study 2: Self-Healing Linux Wireless Router & Kernel Module Recovery
* **The Problem:** Operating an external Alfa USB Wi-Fi adapter (`wlan1`, MediaTek `mt7921u` driver) as a dedicated low-latency hotspot (`192.168.10.1/24`) frequently failed on reboot whenever `NetworkManager` hijacked the interface, `dnsmasq` collided with `Pi-hole`/`udhcpd`, or the USB kernel driver hung under heavy load.
* **The Engineering Fix (`networking/hotspot.service` & `networking/fix_wifi.sh`):**
  * Built a custom `systemd` unit utilizing `ExecStartPre` and `ExecStartPost` hooks combined with an automated recovery script (`fix_wifi.sh`) that:
    1. Stops and masks conflicting `dnsmasq` units.
    2. Hot-reloads the kernel module (`modprobe -r mt7921u && modprobe mt7921u`) and waits for USB bus re-enumeration.
    3. Forces `NetworkManager` to release interface ownership (`nmcli device set wlan1 managed no`).
    4. Enables kernel IPv4 packet forwarding (`net.ipv4.ip_forward=1`) and idempotently enforces `iptables` NAT masquerading (`POSTROUTING -o eth0 -j MASQUERADE`).

### Case Study 3: Edge Computer Vision Resource Tuning & Subnet CIDR Migration
* **The Problem:**
  1. Decoding high-resolution RTSP security camera streams for AI object detection on an ARM64 SBC saturates CPU cores and causes heavy SD/SSD write wear from temporary video segmenting.
  2. Upgrading the home network to a Wi-Fi 7 primary router + bridged Access Point (AP) topology migrated the LAN CIDR from `192.168.1.0/24` to `192.168.50.0/24`, breaking container cross-talk, NFS mounts, and RTSP endpoints.
* **The Engineering Fix (`compose/media-nvr-stack/`):**
  * Configured dual-stream RTSP ingestion in Frigate: `Preview_01_sub` (`896x512 @ 5fps`) handles low-CPU object detection (`person`, `dog`), while `Preview_01_main` streams direct-to-disk recordings straight to the NFSv4 NAS.
  * Allocated `shm_size: "256mb"` and mounted `/tmp/cache` in RAM (`tmpfs`) to eliminate local disk wear.
  * Abstracted host and subnet IPs into `.env` variables and Ansible inventory variables for zero-downtime subnet portability.

### Case Study 4: Declarative IoT Sensor Mesh & Hybrid Cloud Streaming (`ESPHome` $\rightarrow$ `MQTT` $\rightarrow$ `AWS Kinesis`)
* **The Problem:** Standard PIR motion sensors fail to detect stationary or sleeping occupants. Furthermore, local IoT sensor events and NAS backups needed an "AWS-Ready" cloud ingestion & disaster recovery architecture that could be developed and validated locally for **$0.00**.
* **The Engineering Fix (`iot-esphome/node-1.yaml` & `aws-bridge/`):**
  * Configured 4 custom **ESP32-S3** nodes using declarative `ESP-IDF` YAML with dual 256,000-baud hardware UART buses driving both a multi-target tracking radar (`LD2450`) and a static breathing-presence radar (`LD2410C`), plus an `INMP441` I2S digital microphone.
  * Built a **Terraform + LocalStack** cloud bridge (`aws-bridge/terraform/main.tf`) and Python `boto3` worker (`aws-bridge/mqtt_to_kinesis.py`) that streams live MQTT occupancy events into an **Amazon Kinesis Data Stream** and **DynamoDB** table while managing **S3 Glacier Lifecycle policies** for NAS backups.

---

## 📂 Repository Structure

```text
pi-edge-homelab-iac/
├── README.md                                  # Architecture, case studies & runbook
├── LINKEDIN_AND_CV_SHOWCASE.md                # Ready-to-use CV bullets & LinkedIn posts (1-3-1 format)
├── .env.example                               # Sanitized environment variables template
├── .gitignore                                 # Prevents secrets, DBs, and session files from leaking
├── ansible/
│   ├── inventory.ini                          # Target Raspberry Pi host inventory (192.168.50.199)
│   └── site.yml                               # Declarative Ansible playbook (NFS, systemd, cron, sysctl)
├── compose/
│   ├── cloud-stack/
│   │   └── docker-compose.yml                 # Immich, pgvecto-rs, ML, Redis, Nextcloud, Syncthing, Pi-hole
│   ├── smarthome-stack/
│   │   └── docker-compose.yml                 # Home Assistant, Eclipse Mosquitto MQTT, ESPHome
│   ├── media-nvr-stack/
│   │   ├── docker-compose.yml                 # Frigate NVR (tmpfs + 256MB shm) & Jellyfin
│   │   └── frigate-config.yml                 # Dual-stream RTSP AI detection & 7-day NAS recording
│   └── monitoring-stack/
│       ├── docker-compose.monitoring.yml      # Prometheus, Grafana, Node Exporter, cAdvisor
│       ├── prometheus.yml                     # Scrape configs for host & containers
│       └── grafana-datasources.yml            # Auto-provisioned Prometheus datasource
├── iot-esphome/
│   ├── node-1.yaml                            # ESP32-S3 dual-UART mmWave radar (LD2450+LD2410C) + I2S mic
│   └── secrets.yaml.example                   # Template for Wi-Fi credentials
├── networking/
│   ├── hotspot.service                        # Custom systemd unit for isolated NAT hotspot (wlan1)
│   └── fix_wifi.sh                            # Self-healing mt7921u kernel module & iptables recovery
├── automation/
│   ├── backup_to_nas.sh                       # Mountpoint-guarded NAS backup + 7d retention + S3 sync
│   ├── fetch_tv.py                            # Asyncio/Telethon media ingestion daemon with checkpointing
│   └── auto_download.sh                       # 15-minute cron wrapper & permission normalizer
└── aws-bridge/
    ├── docker-compose.localstack.yml          # $0 Local AWS Cloud Emulator (S3, Kinesis, DynamoDB, IAM)
    ├── requirements.txt                       # Python dependencies (boto3, paho-mqtt, telethon)
    ├── mqtt_to_kinesis.py                     # Python boto3 bridge streaming ESP32 MQTT events to Kinesis
    └── terraform/
        └── main.tf                            # Terraform IaC: S3 Glacier Lifecycle, Kinesis, DynamoDB, IAM
```

---

## 🚀 Quick Start & Verification Runbook

### 1. Run Ansible Playbook (Configuration-as-Code)
```bash
cd ansible
# Dry-run check against Raspberry Pi (192.168.50.199) without modifying live state:
ansible-playbook -i inventory.ini site.yml --check --diff

# Apply configuration live:
ansible-playbook -i inventory.ini site.yml
```

### 2. Launch Prometheus + Grafana Observability Stack
```bash
cd compose/monitoring-stack
docker compose -f docker-compose.monitoring.yml up -d
# Open Grafana at http://192.168.50.199:3000 (Import Dashboard ID 1860 for Node Exporter Full)
```

### 3. Test the $0 "AWS-Ready" Cloud Bridge (LocalStack + Terraform + Kinesis)
```bash
# 1. Start LocalStack AWS Emulator locally in Docker ($0 cost):
cd aws-bridge
docker compose -f docker-compose.localstack.yml up -d

# 2. Provision AWS S3 Glacier Lifecycle Bucket, Kinesis Stream, DynamoDB & IAM via Terraform:
cd terraform
terraform init
terraform apply -auto-approve

# 3. Stream 4-Node ESP32 Radar Telemetry into AWS Kinesis & DynamoDB:
cd ..
python3 mqtt_to_kinesis.py --demo
```
