#!/bin/bash
set -e

if [ -z "$1" ]; then
    echo "[-] Usage: $0 <backup_file_path>"
    exit 1
fi

BACKUP_FILE="$1"
HASH_FILE="$BACKUP_FILE.sha256"

echo "[*] Initializing database restore procedure..."

# 1. Verify backup file exists
if [ ! -f "$BACKUP_FILE" ]; then
    echo "[-] Restore failed: Backup file not found!"
    exit 1
fi

# 2. Verify SHA256 checksum if hash file exists
if [ -f "$HASH_FILE" ]; then
    EXPECTED_HASH=$(cat "$HASH_FILE")
    if command -v sha256sum >/dev/null 2>&1; then
        ACTUAL_HASH=$(sha256sum "$BACKUP_FILE" | awk '{print $1}')
    else
        ACTUAL_HASH=$(shasum -a 256 "$BACKUP_FILE" | awk '{print $1}')
    fi
    
    if [ "$EXPECTED_HASH" != "$ACTUAL_HASH" ]; then
        echo "[-] Integrity validation failed: Checksums do not match!"
        exit 1
    fi
    echo "[+] Checksum integrity validation passed."
else
    echo "[!] Warning: No checksum file found. Skipping integrity validation."
fi

# 3. Perform restore/psql
DB_HOST=${DB_HOST:-"localhost"}
DB_PORT=${DB_PORT:-"5432"}
DB_USER=${DB_USER:-"postgres"}
DB_NAME=${DB_NAME:-"arborai"}
export PGPASSWORD=${DB_PASSWORD:-"postgrespassword"}

echo "[*] Dropping and recreating public schema..."
psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;" > /dev/null

echo "[*] Restoring data..."
psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -f "$BACKUP_FILE" > /dev/null

# 4. Verify post-restore connection and query
echo "[*] Verifying database post-restore status..."
test_query=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -c "SELECT 1;" -t | tr -d '[:space:]')

if [ "$test_query" != "1" ]; then
    echo "[-] Post-restore validation query failed!"
    exit 1
fi

echo "[+] Database restore completed and validated successfully."
exit 0
