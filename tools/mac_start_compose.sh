#!/bin/bash
# 在 GUI session 里启动 docker compose,绕过 keychain 问题
set -e

UID_VAL=$(id -u)
echo "[start] uid=$UID_VAL"
echo "[start] switching to GUI session via launchctl asuser..."

cd ~/ruoyi-dev
launchctl asuser "$UID_VAL" /Applications/Docker.app/Contents/Resources/bin/docker compose up -d 2>&1
echo "[exit] $?"