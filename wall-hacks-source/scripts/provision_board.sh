#!/bin/bash
# Wall Hacks: give ONE board its Wi-Fi settings and node number (README step 10).
#
# Why: the kit's flash.py passes --password-file, which RuView's provision.py does not accept,
# so "setting WiFi/node failed" after every full flash. This runs provision.py directly.
#
# Usage (one board plugged in):
#   scripts/provision_board.sh <port> <node-id> <wifi-name> <mac-ip>
#   scripts/provision_board.sh /dev/cu.usbmodem101 1 MyNetwork 192.168.1.51
#
#   <port>    from: ls /dev/cu.usbmodem*   (usbmodem1234561 = factory mode: hold BOOT while plugging in)
#   <mac-ip>  from: ipconfig getifaddr en0
# The password is read from ~/.wifi-sensing-pass (README step 6).
set -euo pipefail
[ $# -eq 4 ] || { sed -n '2,13p' "$0"; exit 1; }
PORT=$1; NODE=$2; SSID=$3; IP=$4
KIT=${KIT:-$HOME/wifi-sensing-kit}
cd "$KIT/firmware/.build/RuView/firmware/esp32-csi-node"
"$KIT/.venv/bin/python" provision.py --port "$PORT" --ssid "$SSID" \
  --password "$(cat ~/.wifi-sensing-pass)" --target-ip "$IP" --target-port 5005 --node-id "$NODE"
echo "Look for: NVS provisioning complete!"
