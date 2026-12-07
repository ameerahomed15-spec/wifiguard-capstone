"""Wall Hacks: turn the kit's room map into our presence + location dashboard (README step 13).

    python3 scripts/apply_presence_dashboard.py [path-to-wifi-sensing-kit]     (default ~/wifi-sensing-kit)

What it changes in kit/web (originals are kept as *-original.html):
  - room.html: title "Is anyone here?", answer shown as "Someone here · near Spot N" or "Nobody here",
    menu links to the camera/movement pages removed
  - index.html: opens room.html directly, so http://127.0.0.1:8932 is the presence page
Undo: scripts/undo_presence_dashboard.sh
"""
import pathlib, shutil, sys

kit = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "~/wifi-sensing-kit").expanduser()
w = kit / "kit" / "web"
for f in ("index", "room"):
    if not (w / f"{f}-original.html").exists():
        shutil.copy(w / f"{f}.html", w / f"{f}-original.html")
r = (w / "room-original.html").read_text(encoding="utf-8")
for a, b in [
    ('<title>WiFi Room Map</title>', '<title>WiFi Presence</title>'),
    ('<div class="title">Where am <span class="acc">I</span>?</div>', '<div class="title">Is anyone <span class="acc">here</span>?</div>'),
    ('<div id="nav"><a href="/">signals</a> · room map · <a href="/movement.html">movement</a></div>', '<div id="nav">ESP32 presence + location</div>'),
    ('$("#where-b").textContent = name; $("#where-s").textContent = `${Math.round(100 * e.confidence)}% sure${dist}`;',
     'const here = e.best !== "empty", pc = Math.round(100 * e.confidence); $("#where-b").textContent = here ? "Someone here" : "Nobody here"; $("#where-b").style.color = here ? "#38e1ff" : "#9aa3b8"; $("#where-s").textContent = here ? `near ${name} · ${pc}% sure${dist}` : `${pc}% sure`;'),
]:
    assert a in r, "could not find (different kit version?): " + a[:50]
    r = r.replace(a, b)
(w / "room.html").write_text(r, encoding="utf-8")
(w / "index.html").write_text('<!doctype html><meta http-equiv="refresh" content="0;url=/room.html">', encoding="utf-8")
print("done: http://127.0.0.1:8932 is now presence + location only")
