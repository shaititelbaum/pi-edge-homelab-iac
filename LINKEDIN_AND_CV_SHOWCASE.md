# 🎯 Ready-to-Copy CV Bullet Points & LinkedIn Posts ("1-3-1" Format)

Everything below is written for you using our **1-3-1 Rule** (1 Visual, 3 Bullet Points, 1 Link). You do not need to invent or rewrite anything—just copy and paste whenever you update your CV or post on LinkedIn.

---

## 📄 1. Ready-to-Paste CV Project Section

Add this right below your **DogOps (AWS EKS / Terraform / ArgoCD)** project on your CV:

> **Hybrid-Storage Edge Homelab, Linux Router & IoT Telemetry Platform** | *Linux (ARM64), Ansible, Docker, Terraform, AWS (S3/Kinesis/LocalStack), Prometheus/Grafana, Python, Bash*
> * **Storage Tiering & Fault-Tolerant DR:** Architected a 13+ container edge platform (Immich AI/PostgreSQL `pgvecto-rs` vector DB, Nextcloud, Frigate NVR, Home Assistant, Pi-hole) using Ansible and Docker Compose—isolating high-IOPS databases and ML model caches on local storage while mounting a 3.7TB NFSv4 NAS for bulk media, backed by `mountpoint`-guarded Bash snapshots and Terraform-managed AWS S3 Glacier lifecycle policies.
> * **Self-Healing Linux Kernel & Network Automation:** Engineered custom `systemd` units and recovery scripts automating MediaTek (`mt7921u`) kernel module hot-reloads (`modprobe`), `NetworkManager` interface decoupling (`nmcli`), IPv4 packet forwarding (`sysctl`), and `iptables` NAT masquerading across multi-subnet migrations.
> * **Edge AI, IoT Mesh & Cloud Streaming:** Tuned shared-memory (`shm_size`) and `tmpfs` RAM caches for dual-stream RTSP computer vision detection, deployed 4 declarative ESP32-S3 dual-UART mmWave radar nodes (`ESP-IDF`), and built an asynchronous Python (`boto3` / `asyncio`) bridge streaming MQTT occupancy telemetry into Amazon Kinesis and DynamoDB.

---

## 💼 2. Three Ready-to-Post LinkedIn Updates (1-3-1 Format)

You don't have to post everything in one giant essay. Post **Post #1** first, and save **Post #2** and **Post #3** for the following weeks!

---

### LinkedIn Post #1: The Big Picture ("What I Built While Prepping for AWS SAA")
* **1 Visual to attach:** Screenshot of the Mermaid Architecture Diagram from `README.md` + a screenshot of your terminal/Portainer/Grafana showing the 13 containers and 3.7TB NAS.
* **Copy-Paste Text:**

After finishing my 10-month DevOps program at Ort Singalovsky (Fighters to High-Tech) with a 96 on my final project and earning my **RHCSA** and **CKA**, I spent the last 3 months studying for **AWS Solutions Architect Associate (SAA)**.

To keep my hands-on Linux and infrastructure skills sharp while studying cloud architecture, I turned a Raspberry Pi and a 3.7TB NAS in my living room into a 24/7 production edge homelab—and packaged the entire architecture as Infrastructure-as-Code with **Ansible, Docker Compose, Prometheus/Grafana, and Terraform**:

1️⃣ **Hybrid Storage Tiering & Disaster Recovery:** Separated high-IOPS workloads (PostgreSQL `pgvecto-rs` vector database and AI model caches) onto fast local disk while offloading terabytes of raw photos (Immich/Nextcloud) and 24/7 NVR camera footage over resilient NFSv4 mounts (`/etc/fstab`). Built a fault-tolerant backup pipeline (`mountpoint -q` verification + 7-day local retention) paired with a Terraform S3 Lifecycle policy transitioning snapshots to S3 Glacier.
2️⃣ **Linux Internals & Self-Healing Networking:** Wrote custom `systemd` services and recovery scripts (`modprobe mt7921u`, `nmcli`, `sysctl`, `iptables` NAT Masquerading) to run an isolated wireless router that automatically recovers from USB radio driver hangs and NetworkManager conflicts.
3️⃣ **Edge Computer Vision & IoT Telemetry to AWS Kinesis:** Tuned `tmpfs` RAM caches and `shm_size` for dual-stream RTSP AI object detection (Frigate), deployed 4 custom ESP32-S3 dual-UART mmWave radar nodes in declarative YAML, and built a Python `boto3` bridge streaming live MQTT sensor events into Amazon Kinesis & DynamoDB (tested locally for $0 via LocalStack).

🔗 **Full Architecture & Code on GitHub:** [Insert your GitHub repo link here]

I’m actively looking for my first opportunity as a **Junior DevOps / SRE / Cloud / Linux Systems Engineer**—if your team values someone who loves digging into Linux internals, Kubernetes, and cloud automation even in their free time, I’d love to connect!

#DevOps #Linux #RHCSA #CKA #AWS #Terraform #Ansible #Docker #Homelab #SRE #IsraelTech

---

### LinkedIn Post #2 (Short Bite-Sized Post): The Unmounted-NFS Backup Bug & S3 Lifecycles
* **1 Visual to attach:** A screenshot of `automation/backup_to_nas.sh` side-by-side with `aws-bridge/terraform/main.tf`.
* **Copy-Paste Text:**

One of the classic production Linux outages happens when an NFS storage mount drops offline overnight, and a backup cron job keeps writing `.tar.gz` archives into the unmounted `/mnt/nas` folder—silently filling up the server's root partition (`/`) until the database crashes.

While running my 13-container Raspberry Pi + 3.7TB NAS homelab and studying for **AWS SAA**, I engineered a 3-layer defense around my nightly backups:

1️⃣ **The Linux Guard (`mountpoint -q`):** Before `tar` runs a single byte, `backup_to_nas.sh` checks kernel mount state with `mountpoint -q`, attempts auto-remediation (`mount`), and aborts with a non-zero exit code if the NAS is unreachable.
2️⃣ **Tiered Local Retention:** Automatically prunes local NAS archives older than 7 days (`find -mtime +7`) while keeping high-IOPS PostgreSQL (`pgvecto-rs`) data isolated on local storage.
3️⃣ **AWS S3 Glacier Lifecycle (Terraform + LocalStack):** Provisioned an AWS S3 disaster recovery bucket in Terraform with a Lifecycle rule that transitions backups from `Standard` $\rightarrow$ `Standard-IA` (7 days) $\rightarrow$ `Glacier` (30 days) $\rightarrow$ `Expiration` (90 days), validated locally for $0 using LocalStack.

🔗 **Script & Terraform module:** [Insert GitHub link to `/automation` and `/aws-bridge`]

#DevOps #AWS #Terraform #Linux #SysAdmin #Storage #Automation

---

### LinkedIn Post #3 (Short Bite-Sized Post): Self-Healing Linux Kernel Drivers with `systemd` & `iptables`
* **1 Visual to attach:** A screenshot of `networking/hotspot.service` and `networking/fix_wifi.sh`.
* **Copy-Paste Text:**

When an external USB network adapter hangs or gets hijacked by `NetworkManager` on a Linux server, most people pull the plug and reboot.

Here’s how I used my **RHCSA** fundamentals to build a self-healing Linux NAT router on my edge server (`hotspot.service` + `fix_wifi.sh`) managed via **Ansible**:

1️⃣ **Kernel Module Hot-Reload:** Automatically masks conflicting `dnsmasq` services, clears `rfkill` blocks, and reloads the MediaTek `mt7921u` kernel driver (`modprobe -r mt7921u && modprobe mt7921u`) without rebooting the host.
2️⃣ **Interface Ownership & Packet Forwarding:** Uses `nmcli device set wlan1 managed no` inside `systemd` `ExecStartPre` hooks to prevent NetworkManager interference and enables kernel IPv4 forwarding (`net.ipv4.ip_forward=1`).
3️⃣ **Idempotent NAT Masquerading:** Enforces `iptables -t nat POSTROUTING -o eth0 -j MASQUERADE` so devices on the isolated `192.168.10.1/24` wireless subnet route cleanly through the host uplink alongside WireGuard VPN and Pi-hole DNS.

🔗 **Systemd unit & Ansible task:** [Insert GitHub link to `/networking` and `/ansible`]

#Linux #RHCSA #Networking #Systemd #Ansible #DevOps #SRE
