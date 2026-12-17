#!/bin/sh
# Safe copy of the website's leads, text and photos. Runs every night from cron; keeps 30 days.
set -eu
cd /opt/dairyerp/website
out=/opt/dairyerp/backups/website_$(date +%Y%m%d_%H%M).tar.gz
mkdir -p /opt/dairyerp/backups
docker exec akashweb python -c "import sqlite3; a = sqlite3.connect('/data/website.db'); b = sqlite3.connect('/data/backup.db'); a.backup(b)"
tar -czf "$out" --exclude=website.db data
chmod 600 "$out"
rm -f data/backup.db
find /opt/dairyerp/backups -name 'website_*.tar.gz' -mtime +30 -delete
