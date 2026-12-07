"""mywifi - WiFi presence + location from 3 ESP32-S3 boards. Built from scratch, to learn from.

Run:   cd ~/wifi-sensing-kit && .venv/bin/python mywifi/server.py      then open http://127.0.0.1:8950
Stop the kit's server first: both listen for the boards on UDP port 5005.
Needs only Python + numpy (both already in the kit's .venv). The board firmware stays as flashed.

How it fits together (each part is one section below):
  1 SETTINGS  your board MACs and room size
  2 RECEIVE   a thread catches the boards' UDP packets (~50/s per link)
  3 PARSE     packet bytes -> 52 signal strengths, one per WiFi subcarrier (the "CSI")
  4 FEATURES  every 0.5 s: last 1.5 s of every link -> one list of numbers (a "fingerprint")
  5 MODEL     KNN: compare the fingerprint with the recorded ones, vote -> who's here / where
  6 WEB       a tiny web server: the page (index.html) gets live updates and sends your clicks
              + the A&T Wall Hacks dashboard (wallhacks.html) at /wallhacks/, fed by the same answers
"""
import json, os, socket, struct, threading, time
from collections import deque, Counter
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import numpy as np

# ===================================================================== 1 SETTINGS
# Who sent each packet is identified by MAC address (from config.yaml / discover.py).
SENDERS = {
    "ROUTER_BSSID": "R",           # router (from discover.py --router)
    "BOARD_1_MAC": "1",            # board 1 (red)
    "BOARD_2_MAC": "2",            # board 2 (green)
    "BOARD_3_MAC": "3",            # board 3 (blue)
}
ROOM_W, ROOM_L = 4.0, 6.0         # room size in metres (across, along) - measure yours
UDP_PORT, WEB_PORT = 5005, 8950
WINDOW_S = 1.5                    # seconds of signal per decision
K = 7                             # neighbours that vote
HERE = os.path.dirname(os.path.abspath(__file__))
SETUP_FILE, DATA_FILE = os.path.join(HERE, "setup.json"), os.path.join(HERE, "data.npz")
VALID = np.r_[1:27, 38:64]        # the 52 subcarriers that carry signal (0 = centre, 27-37 = guard band)

lock = threading.Lock()


# ===================================================================== 2 + 3 RECEIVE and PARSE
class Link:
    """One sender -> receiver path, e.g. "R>2" (router heard by board 2) or "1>3" (board 1 heard by board 3)."""
    def __init__(self):
        self.t, self.amp = deque(maxlen=200), deque(maxlen=200)
        self.sizes = Counter()                      # packet sizes seen; only the most common one is used,
        self.base = None                            # because different packet types have different shapes

    def add(self, size, amp, now):
        self.sizes[size] += 1
        if sum(self.sizes.values()) > 20 and size != self.sizes.most_common(1)[0][0]:
            return
        self.t.append(now); self.amp.append(amp)

    def recent(self, now):
        return [a for t, a in zip(self.t, self.amp) if now - t <= WINDOW_S]


links: dict[str, Link] = {}


def parse(pkt):
    """Packet layout (RuView firmware + the kit's patch):
         bytes 0-3  magic number 0xC5110001 = "this is a CSI packet"
         byte  4    which board received it (1, 2, 3)
         byte  19   bit 7 set = the sender's MAC is in the last 6 bytes
         bytes 20.. pairs of int8 numbers (imaginary, real), one pair per subcarrier"""
    if len(pkt) < 20 + 128 + 6 or struct.unpack_from("<I", pkt)[0] != 0xC5110001 or not pkt[19] & 0x80:
        return None
    receiver = str(pkt[4])
    sender = SENDERS.get(":".join(f"{b:02x}" for b in pkt[-6:]))
    if sender is None or sender == receiver:        # someone else's WiFi, or a board hearing itself
        return None
    iq = np.frombuffer(pkt[20:20 + 128], np.int8).astype(np.float32)
    im, re = iq[0::2], iq[1::2]
    amp = np.sqrt(im * im + re * re)[VALID]         # strength of each subcarrier
    amp = amp / (amp.mean() + 1e-6)                 # the chip's auto-volume jumps around: keep only the SHAPE
    return f"{sender}>{receiver}", len(pkt), amp


def receive_forever():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("0.0.0.0", UDP_PORT))
    print(f"listening for boards on UDP {UDP_PORT}", flush=True)
    while True:
        pkt, _ = s.recvfrom(4096)
        p = parse(pkt)
        if p:
            with lock:
                links.setdefault(p[0], Link()).add(p[1], p[2], time.time())


# ===================================================================== 4 FEATURES
def fingerprint(frames_by_link, link_order):
    """Per link: the average shape squeezed to 13 numbers (WHERE a body is changes the shape)
    + how much it wobbles + how fast it changes (WHETHER something moves)."""
    out = []
    for name in link_order:
        A = np.array(frames_by_link.get(name) or [np.ones(52)])
        out += [*A.mean(0).reshape(13, 4).mean(1), A.std(0).mean(),
                np.abs(np.diff(A, axis=0)).mean() if len(A) > 1 else 0.0]
    return np.array(out, np.float32)


# ===================================================================== 5 MODEL (state + KNN)
setup = {"router": [ROOM_L / 2, 0.3], "boards": {"1": [0.5, 3.5], "2": [ROOM_L - 0.5, 3.5], "3": [ROOM_L / 2, ROOM_W - 0.3]},
         "spots": {}}                               # spot id -> {"name", "x", "y"} in metres
data = {"X": [], "y": [], "links": None}            # recorded fingerprints + their labels ("empty" or a spot id)
recording = None                                    # {"label", "until"} while recording
recent_votes = deque(maxlen=6)                      # last 3 s of KNN votes, for a steady answer
state = {"answer": None, "motion": {}, "status": "starting"}


def load():
    global setup
    if os.path.exists(SETUP_FILE):
        setup = json.load(open(SETUP_FILE))
    if os.path.exists(DATA_FILE):
        d = np.load(DATA_FILE, allow_pickle=True)
        data.update(X=list(d["X"]), y=list(d["y"]), links=list(d["links"]))


def save():
    json.dump(setup, open(SETUP_FILE, "w"), indent=1)
    if data["X"]:
        np.savez(DATA_FILE, X=np.array(data["X"]), y=np.array(data["y"]), links=np.array(data["links"]))
    elif os.path.exists(DATA_FILE):
        os.remove(DATA_FILE)


def predict(fp):
    """KNN: scale every feature the same, find the K closest recorded fingerprints, count their labels."""
    X, y = np.array(data["X"]), np.array(data["y"])
    mu, sd = X.mean(0), X.std(0) + 1e-6
    d = np.linalg.norm((X - mu) / sd - (fp - mu) / sd, axis=1)
    recent_votes.extend(y[np.argsort(d)[:K]].tolist())
    n = len(recent_votes)
    probs = {l: c / n for l, c in Counter(recent_votes).items()}
    best = max(probs, key=probs.get)
    # where: average of the spots' positions, weighted by how many votes each got
    spot_p = {l: p for l, p in probs.items() if l in setup["spots"]}
    pos = None
    if best != "empty" and spot_p:
        tot = sum(spot_p.values())
        pos = [sum(setup["spots"][l][k] * p for l, p in spot_p.items()) / tot for k in ("x", "y")]
    return {"here": best != "empty", "best": best, "sure": probs[best], "pos": pos,
            "name": setup["spots"].get(best, {}).get("name", "")}


def think_forever():
    """Every 0.5 s: link motion for the map, a fingerprint, then record it or predict from it."""
    global recording
    while True:
        time.sleep(0.5)
        now = time.time()
        with lock:
            frames = {n: l.recent(now) for n, l in links.items()}
        frames = {n: f for n, f in frames.items() if len(f) >= 5}
        # line glow: how much each link wobbles above its own quietest level
        motion = {}
        for n, f in frames.items():
            m, L = float(np.array(f).std(0).mean()), links[n]
            L.base = m if L.base is None else min(m, L.base + 0.0005)
            motion[n] = round(min(1.0, (m - L.base) / (L.base * 1.5 + 0.02)), 3)
        state["motion"] = motion
        if len(frames) < 3:
            state.update(status="waiting for boards", answer=None); continue
        if data["links"] is None:
            order = sorted(frames)
        else:
            order = data["links"]
            if sum(n in frames for n in order) < len(order) - 1:
                state.update(status="waiting for all boards", answer=None); continue
        fp = fingerprint(frames, order)
        if recording:
            if now > recording["until"]:
                recording = None; save()
            else:
                data["links"] = order
                data["X"].append(fp); data["y"].append(recording["label"])
                state["status"] = "recording"; continue
        labels = set(data["y"])
        if "empty" not in labels or len(labels) < 2:
            state.update(status="not calibrated: record the empty room and at least one spot", answer=None); continue
        state.update(status="ok", answer=predict(fp))


# ===================================================================== 6 WEB
class Web(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def reply(self, body, ctype="application/json"):
        b = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(200); self.send_header("Content-Type", ctype); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        self.path = self.path.split("?")[0]         # ignore ?demo etc. (the Wall Hacks page reads it itself)
        if self.path == "/":
            return self.reply(open(os.path.join(HERE, "index.html"), "rb").read(), "text/html; charset=utf-8")
        if self.path == "/wallhacks":
            self.send_response(301); self.send_header("Location", "/wallhacks/"); self.end_headers(); return
        if self.path == "/wallhacks/":
            return self.reply(open(os.path.join(HERE, "wallhacks.html"), "rb").read(), "text/html; charset=utf-8")
        if self.path == "/wallhacks/stream":
            return self.wallhacks_stream()
        if self.path == "/stream":                  # live updates, 4 per second (server-sent events)
            self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
            try:
                while True:
                    msg = {**state, "setup": setup, "room": [ROOM_L, ROOM_W],
                           "counts": dict(Counter(data["y"])),
                           "recording": recording and {"label": recording["label"], "left": round(recording["until"] - time.time())}}
                    self.wfile.write(f"data: {json.dumps(msg)}\n\n".encode()); self.wfile.flush()
                    time.sleep(0.25)
            except (BrokenPipeError, ConnectionResetError):
                return
        self.send_error(404)

    def wallhacks_stream(self):
        """The same answer, in the format the Wall Hacks page understands:
        a "config" event (room size in metres) then {"present", "x", "y", "activity", ...} 5 times a second.
        x = metres along the room, y = metres across - the same as the mywifi map."""
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
        cfg = {"xmin": 0, "xmax": ROOM_L, "ymin": 0, "ymax": ROOM_W, "meanErr": 0.75, "units": "m", "live": True}
        try:
            self.wfile.write(f"event: config\ndata: {json.dumps(cfg)}\n\n".encode())
            while True:
                a = state["answer"]
                if state["status"] == "ok" and a:
                    msg = {"present": a["here"], "x": a["pos"][0] if a["pos"] else None, "y": a["pos"][1] if a["pos"] else None,
                           "activity": a["name"] if a["here"] else None, "activity_conf": round(a["sure"], 2)}
                else:
                    msg = {"present": False, "status": state["status"]}
                self.wfile.write(f"data: {json.dumps(msg)}\n\n".encode()); self.wfile.flush()
                time.sleep(0.2)
        except (BrokenPipeError, ConnectionResetError):
            return

    def do_POST(self):
        global recording
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        if self.path == "/api/layout":              # you dragged a board or the router
            setup["router"], setup["boards"] = body["router"], body["boards"]; save()
        elif self.path == "/api/spot":              # you clicked the map to add a spot
            sid = f"s{len(setup['spots']) + 1}"
            setup["spots"][sid] = {"name": f"Spot {len(setup['spots']) + 1}", "x": body["x"], "y": body["y"]}; save()
        elif self.path == "/api/record":            # record the empty room or a spot for N seconds
            recording = {"label": body["label"], "until": time.time() + float(body.get("seconds", 15))}
            recent_votes.clear()
        elif self.path == "/api/clear":             # forget all recordings and spots
            data.update(X=[], y=[], links=None); setup["spots"] = {}; recent_votes.clear(); save()
        self.reply({"ok": True})


if __name__ == "__main__":
    load()
    threading.Thread(target=receive_forever, daemon=True).start()
    threading.Thread(target=think_forever, daemon=True).start()
    print(f"open http://127.0.0.1:{WEB_PORT}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", WEB_PORT), Web).serve_forever()
