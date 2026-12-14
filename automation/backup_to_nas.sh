#!/bin/bash
# ==============================================================================
# Fault-Tolerant Disaster Recovery & Hybrid Backup Script (NFSv4 NAS + AWS S3)
# Architectural Highlights:
#   1. Mountpoint Guard: Verifies /mnt/nas_shai is actively mounted via
#      `mountpoint -q` before writing, preventing an unmounted NFS directory
#      from filling up the Raspberry Pi's root filesystem (/).
#   2. Auto-Remediation: Attempts `sudo mount` and aborts safely on failure.
#   3. Local Retention: Prunes NAS snapshots older than 7 days.
#   4. Hybrid Cloud Hook: Syncs compressed snapshots to AWS S3 (or LocalStack S3)
#      where Terraform S3 Lifecycle rules transition archives to Glacier.
# ==============================================================================
set -uo pipefail

SOURCE_DIR="/home/shai/pi-server"
MOUNT_POINT="${NAS_MOUNT_PATH:-/mnt/nas_shai}"
BACKUP_DIR="$MOUNT_POINT/pi_backups"
DATE=$(date +%Y-%m-%d_%H-%M-%S)
BACKUP_FILE="$BACKUP_DIR/pi-server-backup_$DATE.tar.gz"

# 1. Verify NFS NAS is genuinely mounted (prevent root disk exhaustion)
if ! mountpoint -q "$MOUNT_POINT"; then
    echo "[WARN] NAS is not mounted at $MOUNT_POINT! Attempting auto-mount..."
    sudo mount "$MOUNT_POINT" || {
        echo "[ERROR] Failed to mount NAS at $MOUNT_POINT! Aborting backup to protect local root disk." >&2
        exit 1
    }
fi

sudo mkdir -p "$BACKUP_DIR"

echo "[INFO] Creating compressed archive of $SOURCE_DIR -> $BACKUP_FILE ..."
if sudo tar --exclude="pi-server/immich_data/thumbs" --exclude="pi-server/immich/nextcloud_preview_cache" -czf "$BACKUP_FILE" -C /home/shai pi-server; then
    echo "[OK] NAS backup completed successfully: $BACKUP_FILE"
else
    echo "[ERROR] Tar archive creation failed!" >&2
    exit 1
fi

# 2. Enforce 7-day rolling retention on NAS tier
sudo find "$BACKUP_DIR" -name "pi-server-backup_*.tar.gz" -mtime +7 -exec rm -f {} \;
echo "[OK] Pruned NAS backups older than 7 days."

# 3. Optional Hybrid-Cloud Offsite Sync (AWS S3 / LocalStack S3 Glacier Tier)
if command -v aws >/dev/null 2>&1 && [ -n "${S3_DR_BUCKET_NAME:-}" ]; then
    ENDPOINT_ARGS=()
    if [ -n "${AWS_ENDPOINT_URL:-}" ]; then
        ENDPOINT_ARGS=(--endpoint-url "$AWS_ENDPOINT_URL")
    fi
    echo "[INFO] Uploading offsite DR backup to s3://$S3_DR_BUCKET_NAME/ ..."
    aws "${ENDPOINT_ARGS[@]}" s3 cp "$BACKUP_FILE" "s3://$S3_DR_BUCKET_NAME/$(basename "$BACKUP_FILE")"
    echo "[OK] Synced snapshot to S3 (managed by Terraform Glacier Lifecycle rules)."
fi
