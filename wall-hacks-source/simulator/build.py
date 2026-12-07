"""Build the simulator from the kit's real room.html: same page, simulated server. Usage: build.py ROOM_HTML BG_PNG MOCK_JS OUT"""
import base64, io, re, sys
from PIL import Image

room, bg, mock, out = sys.argv[1:5]
h = open(room, encoding="utf-8").read()

def rep(old, new):
    global h
    assert h.count(old) == 1, f"expected 1 of {old[:70]!r}, found {h.count(old)}"
    h = h.replace(old, new)

# ---- the page's own parts: <style>, the stage markup, the script ----
style = re.search(r"<style>(.*?)</style>", h, re.S).group(1)
body = re.search(r"<body>(.*?)<script>", h, re.S).group(1)
script = re.search(r"<script>(.*?)</script>", h, re.S).group(1)

style = re.sub(r"@font-face[^\n]*\n", "", style)
style = style.replace(":root {", ":root { color-scheme:dark;", 1).replace('font-family:"JetBrains Mono";', 'font-family:"JetBrains Mono", ui-monospace, Menlo, monospace;')
style += """
.simpill { position:absolute; left:120px; top:164px; font-family:"JetBrains Mono"; font-size:18px; letter-spacing:.06em; color:var(--test); }
#nav { color:var(--ink-3); }
"""

im = Image.open(bg).convert("RGB"); buf = io.BytesIO(); im.save(buf, "JPEG", quality=82)
bg_uri = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
body = body.replace('src="assets/bg-16x9.png"', f'src="{bg_uri}"')
assert bg_uri in body
body = body.replace('<div class="title">Where am <span class="acc">I</span>?</div>',
                    '<div class="title">Is anyone <span class="acc">here</span>?</div>\n  <div class="simpill">SIMULATION · NO ESP32 HARDWARE · DRAG THE PERSON</div>')
body = body.replace('<button class="tab" data-mode="calib">Calibrate</button>',
                    '<button class="tab" data-mode="calib">Calibrate</button>\n    <button class="btn" id="simPerson">Person leaves</button>')
body = body.replace('<div id="nav"><a href="/">signals</a> · room map · <a href="/movement.html">movement</a></div>',
                    '<div id="nav">ESP32 presence + location · simulation of the A&amp;T Wall Hacks system</div>')
assert "Is anyone" in body and "simPerson" in body and "simulation of" in body

def srep(old, new):
    global script
    assert script.count(old) == 1, f"script: expected 1 of {old[:70]!r}, found {script.count(old)}"
    script = script.replace(old, new)

# presence wording (the same change as our presence-only setup)
srep('$("#where-b").textContent = name; $("#where-s").textContent = `${Math.round(100 * e.confidence)}% sure${dist}`;',
     'const here = e.best !== "empty", pc = Math.round(100 * e.confidence); $("#where-b").textContent = here ? "Someone here" : "Nobody here"; $("#where-b").style.color = here ? "#38e1ff" : "#9aa3b8"; $("#where-s").textContent = here ? `near ${name} · ${pc}% sure${dist}` : `${pc}% sure`;')
# the simulated person moves for each recording, and comes back afterwards
srep('const empty = label === "empty"; recording = label; renderSpots();',
     'const empty = label === "empty"; recording = label; renderSpots(); SIM.prepare(label, spot); simBtn();')
srep('if (abortGuided) { ov.classList.remove("on"); recording = null; return false; }',
     'if (abortGuided) { ov.classList.remove("on"); recording = null; SIM.done(); simBtn(); return false; }')
srep('ov.classList.remove("on"); recording = null; pendingSpots = pendingSpots.filter(s => s.label !== label); renderSpots();',
     'ov.classList.remove("on"); recording = null; SIM.done(); simBtn(); pendingSpots = pendingSpots.filter(s => s.label !== label); renderSpots();')
srep('  renderSpots();\n}\n$$(".tab")', '  renderSpots(); simBtn();\n}\n$$(".tab")')
# drag the person in Live mode
srep('  if (mode === "place") {\n    const items',
     '  if (mode === "live" && !recording) { personDrag = true; SIM.person = toM(fromS(x, y)); simBtn(); return; }\n  if (mode === "place") {\n    const items')
srep('addEventListener("pointermove", e => { if (!drag) return;',
     'addEventListener("pointermove", e => { if (personDrag) { const [x, y] = stagePoint(e); SIM.person = toM(fromS(x, y)); simBtn(); return; } if (!drag) return;')
srep('addEventListener("pointerup", () => { if (drag)', 'addEventListener("pointerup", () => { personDrag = false; if (drag)')
srep('let mode = "live",', 'let personDrag = false; let mode = "live",')
# draw the person (white ring) under the router and boards
srep('  // router + boards on top', '''  // the simulated person: white ring (the "truth"); hidden while outside the room
  if (SIM.inRoom(SIM.person)) { const [px, py] = toS(fromM(SIM.person)); ctx.save(); ctx.strokeStyle = recording ? "#ffb547" : "#eef1f8"; ctx.lineWidth = 4;
    ctx.fillStyle = "rgba(238,241,248,.14)"; ctx.beginPath(); ctx.arc(px, py, 20, 0, 7); ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#9aa3b8"; ctx.font = "500 15px Inter"; ctx.textAlign = "center"; ctx.fillText("person", px, py - 30); ctx.restore(); }
  // router + boards on top''')
script += '''
/* ---------- simulation: the person leaves / comes back ---------- */
function simBtn() { const b = $("#simPerson"); b.hidden = mode !== "live"; b.textContent = SIM.inRoom(SIM.person) ? "Person leaves" : "Person comes back"; b.disabled = !!recording; b.style.opacity = recording ? .45 : 1; }
$("#simPerson").onclick = () => { if (recording) return; SIM.person = SIM.inRoom(SIM.person) ? null : { X: ROOM.width_m / 2, Y: ROOM.length_m / 2 }; simBtn(); };
simBtn();
'''

page = f"""<title>Wall Hacks Simulator</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@500;700&family=JetBrains+Mono:wght@400;600&display=swap">
<style>{style}</style>
{body}<script>
{open(mock, encoding="utf-8").read()}
</script>
<script>{script}</script>
"""
open(out, "w", encoding="utf-8").write(page)
print("ok", len(page))
