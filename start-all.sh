#!/bin/bash
# Stayscape — one-shot: server + public tunnel (run once after Mac reboot)
#   bash start-all.sh
pkill -f "stayscape_watchdog" 2>/dev/null
pkill -f "stayscape_tunnel" 2>/dev/null
pkill -f "uvicorn app.main:app" 2>/dev/null
sleep 1
nohup /tmp/stayscape_watchdog.sh > /dev/null 2>&1 &
nohup /tmp/stayscape_tunnel.sh > /dev/null 2>&1 &
sleep 10
URL=$(grep -o "https://[a-z0-9-]*\.trycloudflare\.com" /tmp/stayscape_tunnel.log | tail -1)
echo "Server:  $(curl -s -o /dev/null -w '%{http_code}' http://localhost:8000/api/health)"
echo "Public:  $URL"
