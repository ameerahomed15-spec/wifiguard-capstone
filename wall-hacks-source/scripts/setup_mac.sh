#!/bin/bash
# Wall Hacks: one-time Mac setup (steps 2-5 of the README).
# Installs the build tools, ESP-IDF 5.5 and the wifi-sensing-kit project into ~/wifi-sensing-kit.
# Needs Homebrew first (README step 1). Takes 15-30 minutes, mostly ESP-IDF.
set -euo pipefail

echo "== build tools"
brew install python git cmake ninja dfu-util

echo "== Python certificates (fixes CERTIFICATE_VERIFY_FAILED)"
for c in /Applications/Python\ 3.*/Install\ Certificates.command; do
  [ -e "$c" ] && open "$c" && echo "   ran $c"
done

echo "== ESP-IDF 5.5 (Espressif's ESP32 toolkit)"
mkdir -p ~/esp
if [ ! -d ~/esp/esp-idf ]; then
  git clone -b v5.5 --recursive https://github.com/espressif/esp-idf.git ~/esp/esp-idf
fi
(cd ~/esp/esp-idf && ./install.sh esp32s3)

echo "== wifi-sensing-kit (RuView firmware + dashboards, MIT)"
if [ ! -d ~/wifi-sensing-kit ]; then
  git clone https://github.com/andrisgauracs/wifi-sensing-kit.git ~/wifi-sensing-kit
fi
cd ~/wifi-sensing-kit
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade certifi
SSL_CERT_FILE=$(.venv/bin/python -m certifi) .venv/bin/python install.py
[ -f config.yaml ] || cp config.example.yaml config.yaml

echo
echo "Done. Next: README step 6 (Wi-Fi password + config.yaml), then step 7 (find the boards)."
