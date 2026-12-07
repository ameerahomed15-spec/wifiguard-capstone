#!/bin/bash
# Wall Hacks: put the kit's original dashboard pages back.
set -euo pipefail
W=${KIT:-$HOME/wifi-sensing-kit}/kit/web
cp "$W/index-original.html" "$W/index.html"
cp "$W/room-original.html" "$W/room.html"
echo "restored the original kit pages"
