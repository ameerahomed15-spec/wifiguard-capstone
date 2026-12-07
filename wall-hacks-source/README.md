# Wall Hacks: camera-free presence detection with Wi-Fi

CST 498 Senior Capstone · Group 1 · North Carolina A&T State University · Fall 2026
Ameer Ahomed · Jordyn Horne · Timothy Hunter · Desmond Lee

Three ESP32-S3 boards and a normal Wi-Fi router detect whether a person is in a room, and which
calibrated spot they are nearest, from Wi-Fi Channel State Information (CSI). No camera, nothing
carried by the person. Result on our hardware (Nov 14, 2026): 75% correct across 3 test rounds
(4 spots + empty room; random guessing = 20%).

## What is in this folder

| Folder | What it is | Who wrote it |
| --- | --- | --- |
| `scripts/` | Setup, board provisioning and the presence-dashboard change | Our team |
| `config/config.example.yaml` | Settings template (Wi-Fi name, board MACs, router BSSID, room size) | From wifi-sensing-kit |
| `mywifi/` | Our standalone rewrite of the computer side: receives the boards' packets, builds a fingerprint per 0.5 s, KNN (k = 7), map dashboard, plus the A&T Wall Hacks view at `/wallhacks/` | Our team |
| `website/` | Project website (`index.html`) and the A&T Wall Hacks heat-map dashboard (`demo.html`, replay data) | Our team |
| `simulator/` | The live presence page running on simulated signals, for demos without hardware | Our team, built on the kit's room page (MIT) |
| `ml/` | Dataset track: KNN vs SVM on the LoFi dataset (setup and results) | Our team (see `ml/README.md`) |
| `docs/` | Final project report (PDF) | Our team |

The board firmware is **not** ours and is not copied here: it is RuView's open-source CSI firmware
with the wifi-sensing-kit patch, downloaded in step 5. See `CREDITS.md`.

## What you need

- 3 × ESP32-S3 dev boards with 8 MB+ flash, USB data cables, 3 USB chargers
- A 2.4 GHz Wi-Fi network
- A Mac (we used macOS; Linux also works for the kit)
- About an hour

## Setup (in the order we did it)

**1. Homebrew** (Mac package manager)

```bash
xcode-select --install
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
# then run the 2-3 "echo / eval" lines Homebrew prints at the end, and check:
brew --version
```

**2-5. Tools, ESP-IDF 5.5 and the kit** (15-30 minutes)

```bash
bash scripts/setup_mac.sh
```

**6. Wi-Fi password and network** (the password stays in a private file, never in the code)

```bash
printf '%s' 'YOUR_WIFI_PASSWORD' > ~/.wifi-sensing-pass
chmod 600 ~/.wifi-sensing-pass
open -e ~/wifi-sensing-kit/config.yaml      # set wifi: ssid: "YOUR_WIFI_NAME"
```

**7. Find the boards** (plug them into the port labeled USB)

```bash
cd ~/wifi-sensing-kit
.venv/bin/python firmware/discover.py
```

Copy the printed MACs into `boards:` in `config.yaml`. If MACs show as `None`, macOS is blocking the
boards: click **Allow** on the accessory pop-up, or set System Settings › Privacy & Security ›
Allow accessories to connect › Automatically When Unlocked.

**8-9. Build and flash**

```bash
source /path/to/wall-hacks-source/scripts/esp_env.sh     # every new Terminal used for building
cd ~/wifi-sensing-kit
.venv/bin/python firmware/build.py
.venv/bin/python firmware/flash.py
```

A board that shows as `usbmodem1234561` or "skipped" is in factory mode: unplug it, hold **BOOT**,
plug it in, hold 2 s, release.

**10. Wi-Fi settings for each board** (works around a bug: `flash.py` always prints
"setting WiFi/node failed")

```bash
ipconfig getifaddr en0                     # this Mac's IP
ls /dev/cu.usbmodem*                       # the plugged-in board's port
bash scripts/provision_board.sh /dev/cu.usbmodem101 1 YOUR_WIFI_NAME YOUR_MAC_IP
# repeat for node 2 and 3, one board plugged in at a time; look for "NVS provisioning complete!"
```

**11. Router address, then update the boards**

```bash
cd ~/wifi-sensing-kit
.venv/bin/python firmware/discover.py --router       # put the result in config.yaml as router_bssid
.venv/bin/python firmware/build.py
.venv/bin/python firmware/flash.py --app-only        # once per board; keeps the Wi-Fi settings
```

Success: `node 1 (red) running as node 1, joined 'YOUR_WIFI_NAME', streaming`.

**12-13. Start it with our presence dashboard**

```bash
python3 /path/to/wall-hacks-source/scripts/apply_presence_dashboard.py
cd ~/wifi-sensing-kit
.venv/bin/python kit/server.py
```

Put the boards on chargers around the room at chest height, spread out so the links cross the room.
Open http://127.0.0.1:8932 (click Allow if macOS asks about incoming connections).

**14. Calibrate and detect** (redo whenever the boards or furniture move)

1. **Place boards**: drag R, 1, 2, 3 to where they really are, then **Live**.
2. **Calibrate** › **Clear all**, then click 3-4 places where someone would stand or sit.
3. **Guided calibration**: leave the room during "Leave the room"; stand at each spot when named.
4. **Live**: the top shows "Someone here · near Spot N" or "Nobody here".

## Our own version: mywifi

`mywifi/` does the computer side from scratch in about 230 lines of Python (standard library + numpy):
receive, parse 52 subcarriers per packet, fingerprint each link every 0.5 s, KNN with k = 7, and a
browser dashboard with a record button per spot. Use it instead of the kit's server (not both: they
share UDP port 5005). Put your router and board MACs in `SENDERS` at the top of `server.py` first.

```bash
cp -r mywifi ~/wifi-sensing-kit/
cd ~/wifi-sensing-kit && .venv/bin/python mywifi/server.py
# http://127.0.0.1:8950  and  http://127.0.0.1:8950/wallhacks/  (?demo = simulated person)
```

We tested mywifi with recorded-style simulated packets; the numbers above come from the kit server
with our presence dashboard (step 13).

## Demo without hardware

Open `simulator/wall-hacks-simulator.html` in a browser. It is the same presence page with the same
calibration countdowns, running on simulated signals; drag the person in and out of the room.

## If the dashboard goes quiet

The boards send to the Mac's IP. If `ipconfig getifaddr en0` shows a new address, re-run step 10 for
each board with it (or reserve a fixed IP for the Mac in the router).

## Limits

One person at a time; only the room that was calibrated; presence + nearest spot, not position in
meters yet. Wi-Fi passes through walls: only test with people who have agreed.
