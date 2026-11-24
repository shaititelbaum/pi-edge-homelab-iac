#!/bin/bash
# ==============================================================================
# 15-Minute Cron Wrapper for Media Ingestion & Jellyfin Permission Normalization
# ==============================================================================
set -uo pipefail

WORKDIR="/home/shai/pi-server/jellyfin"
TARGET_DIR="/mnt/nas_shai/media/tvshows"

cd "$WORKDIR" || exit 1
/home/shai/.local/bin/telegram-download --config telegram-download.json

# Organize newly ingested media episodes into structured library directories
find "$WORKDIR" -type f -iname "Fauda*" \( -name "*.mkv" -o -name "*.mp4" \) \
    -exec mv -v {} "$TARGET_DIR/Fauda/Season 05/" \;

# Ensure read/execute permissions for non-root Jellyfin container (UID 1000)
sudo chmod -R 755 "$TARGET_DIR"
