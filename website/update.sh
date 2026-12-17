#!/bin/sh
# Pull the latest code and restart the website only. Takes a backup first.
set -eu
cd /opt/dairyerp/website
docker ps -q -f name=^akashweb$ | grep -q . && sh backup.sh
git pull --ff-only
docker compose up -d --build
docker compose ps
