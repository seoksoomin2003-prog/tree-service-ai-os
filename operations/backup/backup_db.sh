#!/bin/bash
set -e

echo "[*] Initializing logical database backup..."

# Define directories and files
BACKUP_DIR="/Users/soominseok/Desktop/Tree Service AI OS/operations/backup/backups"
mkdir -p "$BACKUP_DIR"

DB_HOST=${DB_HOST:-"localhost"}
DB_PORT=${DB_PORT:-"5432"}
DB_USER=${DB_USER:-"postgres"}
DB_NAME=${DB_NAME:-"arborai"}
export PGPASSWORD=${DB_PASSWORD:-"postgrespassword"}

TIMESTAMP=$(date +%Y%m%d%H%M%S)
BACKUP_FILE="$BACKUP_DIR/backup_$TIMESTAMP.sql"
HASH_FILE="$BACKUP_FILE.sha256"

# Run pg_dump
pg_dump -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -F p -f "$BACKUP_FILE"

# Verify backup file size
if [ ! -s "$BACKUP_FILE" ]; then
    echo "[-] Backup verification failed: Backup file is empty!"
    exit 1
fi

# Generate SHA256 checksum
if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$BACKUP_FILE" | awk '{print $1}' > "$HASH_FILE"
else
    shasum -a 256 "$BACKUP_FILE" | awk '{print $1}' > "$HASH_FILE"
fi

echo "[+] Database backup created successfully: $BACKUP_FILE"
echo "[+] Verification Checksum: $(cat $HASH_FILE)"
exit 0
