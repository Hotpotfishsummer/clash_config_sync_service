#!/bin/bash
# Wrapper script to start the service with logging
echo "[$(date)] Starting service..." >> /Users/hotpotfish/Documents/code/clash_config_sync_service/logs/startup.log
cd /Users/hotpotfish/Documents/code/clash_config_sync_service
echo "[$(date)] Working directory: $(pwd)" >> /Users/hotpotfish/Documents/code/clash_config_sync_service/logs/startup.log
echo "[$(date)] Python path: $(which python 2>&1 || echo 'not found')" >> /Users/hotpotfish/Documents/code/clash_config_sync_service/logs/startup.log
echo "[$(date)] Starting application..." >> /Users/hotpotfish/Documents/code/clash_config_sync_service/logs/startup.log
exec /opt/homebrew/Caskroom/miniconda/base/envs/clash-config-sync-service/bin/python run.py --sync --watch >> /Users/hotpotfish/Documents/code/clash_config_sync_service/logs/startup.log 2>&1
