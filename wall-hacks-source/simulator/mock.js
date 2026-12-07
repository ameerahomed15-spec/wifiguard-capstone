// ===== Simulated kit server (replaces the ESP32 boards + kit/server.py) =====
// Same answers the real page gets from /api/config, /api/layout, /api/calib/* and /stream,
// computed from a simulated person instead of real Wi-Fi. KNN works like the real one:
// every 0.5 s one fingerprint (how disturbed each of the 9 links is); k = 7 nearest recorded ones vote.
(() => {
  "use strict";
  const ROOM = { width_m: 4, length_m: 6 };
  const BOARDS = [{ id: "1", colour: "red" }, { id: "2", colour: "green" }, { id: "3", colour: "blue" }];
  const LINKS = ["R>1", "R>2", "R>3", "1>2", "2>1", "1>3", "3>1", "2>3", "3>2"];
  const K = 7;
  // the triangle layout from our Nov 11 setup (plan px = 100 px per metre; u = across, v = along)
  let layout = { router: { u: 260, v: 280 }, nodes: { "1": { u: 60, v: 120 }, "2": { u: 330, v: 550 }, "3": { u: 360, v: 60 } } };
  try { const s = JSON.parse(localStorage.getItem("wh-sim-layout")); if (s && s.router) layout = s; } catch (e) {}

  const gauss = () => Math.sqrt(-2 * Math.log(Math.random() + 1e-9)) * Math.cos(2 * Math.PI * Math.random());
  const M = p => ({ X: p.u / 100, Y: p.v / 100 });
  const pos = id => M(id === "R" ? layout.router : layout.nodes[id]);
  const inRoom = p => p && p.X >= 0 && p.X <= ROOM.width_m && p.Y >= 0 && p.Y <= ROOM.length_m;
  function segDist(p, a, b) {
    const dx = b.X - a.X, dy = b.Y - a.Y, t = Math.max(0, Math.min(1, ((p.X - a.X) * dx + (p.Y - a.Y) * dy) / (dx * dx + dy * dy || 1)));
    return Math.hypot(p.X - (a.X + t * dx), p.Y - (a.Y + t * dy));
  }

  const SIM = window.SIM = {
    person: { X: 2.0, Y: 3.0 },   // metres; outside the room = nobody there
    wander: null,                 // during "Go to Spot" recordings the person moves naturally around the spot
    listeners: [],
    calib: { spots: {}, data: [], recordingUntil: 0, label: null, round: 0 },
    recent: [],
  };

  // the page calls these around each recording: the person leaves, or goes to the spot and moves naturally
  SIM.prepare = (label, spot) => {
    if (SIM.saved === undefined) SIM.saved = SIM.person;
    if (label === "empty") { SIM.wander = null; SIM.person = null; }
    else { const m = M({ u: spot.x, v: spot.y }); SIM.wander = { X: m.X, Y: m.Y, t: 0 }; }
  };
  SIM.done = () => { SIM.wander = null; if (SIM.saved !== undefined) { SIM.person = SIM.saved; SIM.saved = undefined; } };
  SIM.inRoom = inRoom;

  // ---- the signal: how much the body disturbs each link right now ----
  function linkMotion(p) {
    const here = inRoom(p);
    return LINKS.map(k => {
      const [a, b] = k.split(">");
      let m = 0.09 + 0.012 * Math.abs(gauss());
      if (here) { const d = segDist(p, pos(a), pos(b)); m += (0.32 * Math.exp(-((d / 0.5) ** 2)) + 0.09 * Math.exp(-((d / 1.8) ** 2))) * (0.75 + 0.5 * Math.random()); }
      return m;
    });
  }

  // ---- KNN, like the server's ----
  function knnVote(train, x) {
    const n = x.length, mu = new Array(n).fill(0), sd = new Array(n).fill(0);
    train.forEach(t => t.x.forEach((v, i) => mu[i] += v / train.length));
    train.forEach(t => t.x.forEach((v, i) => sd[i] += (v - mu[i]) ** 2 / train.length));
    for (let i = 0; i < n; i++) sd[i] = Math.sqrt(sd[i]) + 1e-6;
    return train.map(t => ({ y: t.y, d: Math.hypot(...t.x.map((v, i) => (v - x[i]) / sd[i])) })).sort((a, b) => a.d - b.d).slice(0, K).map(t => t.y);
  }
  const majority = ys => { const c = {}; ys.forEach(y => c[y] = (c[y] || 0) + 1); return Object.keys(c).sort((a, b) => c[b] - c[a])[0]; };
  function accuracy() {   // leave one round out, like "tested across N rounds"
    const D = SIM.calib.data, rounds = [...new Set(D.map(d => d.round))];
    if (new Set(D.map(d => d.y)).size < 2) return { acc: null };
    if (rounds.length >= 2) {
      let ok = 0, n = 0;
      for (const r of rounds) { const tr = D.filter(d => d.round !== r), te = D.filter(d => d.round === r);
        if (new Set(tr.map(d => d.y)).size < 2) continue; te.forEach(t => { n++; if (majority(knnVote(tr, t.x)) === t.y) ok++; }); }
      return n ? { acc: ok / n, acc_kind: "across_rounds", rounds: rounds.length } : { acc: null };
    }
    let ok = 0; D.forEach((t, i) => { if (majority(knnVote(D.filter((_, j) => j !== i), t.x)) === t.y) ok++; });
    return { acc: ok / D.length, acc_kind: "same_session" };
  }
  let accCache = { acc: null }, accDirty = false;

  // ---- every 0.5 s: one fingerprint -> record it, or predict from it ----
  const fp = { sum: LINKS.map(() => 0), n: 0 };
  let lastMotion = LINKS.map(() => 0.09), estimate = null;
  setInterval(() => {   // 10 Hz: what the boards report
    if (SIM.wander) { const w = SIM.wander; w.t += 0.1; SIM.person = { X: w.X + 0.25 * Math.sin(w.t * 1.3) + 0.04 * gauss(), Y: w.Y + 0.25 * Math.cos(w.t * 0.9) + 0.04 * gauss() }; }
    lastMotion = linkMotion(SIM.person);
    lastMotion.forEach((v, i) => fp.sum[i] += v); fp.n++;
    if (fp.n >= 5) { tick(fp.sum.map(v => v / fp.n)); fp.sum = LINKS.map(() => 0); fp.n = 0; }
    const msg = { t: Date.now() / 1000, links: Object.fromEntries(LINKS.map((k, i) => [k, { age: 0.1, motion: lastMotion[i], pps: 20 }])), calib: calibState(), estimate };
    SIM.listeners.forEach(l => l.onmessage && l.onmessage({ data: JSON.stringify(msg) }));
  }, 100);

  function tick(x) {
    const C = SIM.calib, now = Date.now();
    if (C.label && now < C.recordingUntil) { C.data.push({ x, y: C.label, round: C.round }); accDirty = true; estimate = null; return; }
    if (C.label && now >= C.recordingUntil) C.label = null;
    if (accDirty) { accCache = accuracy(); accDirty = false; }
    const labels = new Set(C.data.map(d => d.y));
    if (labels.size < 2) { estimate = null; return; }
    SIM.recent.push(...knnVote(C.data, x)); while (SIM.recent.length > K * 6) SIM.recent.shift();
    const c = {}; SIM.recent.forEach(y => c[y] = (c[y] || 0) + 1);
    const probs = Object.fromEntries(Object.entries(c).map(([k, v]) => [k, v / SIM.recent.length]));
    const best = Object.keys(probs).sort((a, b) => probs[b] - probs[a])[0], conf = probs[best];
    let p = null;
    if (best !== "empty") { let su = 0, sv = 0, n = 0; for (const [l, pr] of Object.entries(probs)) { const s = C.spots[l]; if (s) { su += s.x * pr; sv += s.y * pr; n += pr; } } if (n) p = [su / n, sv / n]; }
    estimate = { status: conf < 0.45 ? "unsure" : "ok", best, confidence: conf, probs, pos: p };
  }
  function calibState() {
    const C = SIM.calib, counts = {}; C.data.forEach(d => counts[d.y] = (counts[d.y] || 0) + 1);
    return { trained: Object.keys(counts).length >= 2, spots: C.spots, counts, ids: LINKS.slice(), ...accCache };
  }

  // ---- the server's API ----
  const reply = o => Promise.resolve(new Response(JSON.stringify(o), { headers: { "Content-Type": "application/json" } }));
  window.fetch = (url, opts = {}) => {
    const body = opts.body ? JSON.parse(opts.body) : {};
    if (url.startsWith("/api/config")) return reply({ boards: BOARDS, room: ROOM });
    if (url.startsWith("/api/layout")) {
      if (opts.method === "POST") { layout = body; try { localStorage.setItem("wh-sim-layout", JSON.stringify(layout)); } catch (e) {} return reply({ ok: true }); }
      return reply(JSON.parse(JSON.stringify(layout)));
    }
    if (url.startsWith("/api/calib/record")) {
      const C = SIM.calib; C.label = body.label; C.round = body.round || 0; C.recordingUntil = Date.now() + body.seconds * 1000; SIM.recent = [];
      if (body.spot) C.spots[body.label] = { name: body.spot.name, x: body.spot.x, y: body.spot.y };
      return reply({ ok: true });
    }
    if (url.startsWith("/api/calib/clear")) { SIM.calib = { spots: {}, data: [], recordingUntil: 0, label: null, round: 0 }; accCache = { acc: null }; estimate = null; SIM.recent = []; return reply({ ok: true }); }
    return reply({});
  };
  window.EventSource = function () { SIM.listeners.push(this); this.close = () => {}; };
})();
