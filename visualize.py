"""Record a tag network training live and write an animated HTML replay."""
import json

import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from experiments import DATASETS
from tagnet import TagNetwork

STEPS = 3000
GRID = 40
PROBES = 14


def record(name, seed=0):
    make, n_nodes = DATASETS[name]
    X, y = make(seed)
    X = StandardScaler().fit_transform(X)
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, random_state=seed, stratify=y)
    lo, hi = X.min(0) - 0.4, X.max(0) + 0.4
    gx, gy = np.meshgrid(np.linspace(lo[0], hi[0], GRID), np.linspace(lo[1], hi[1], GRID))
    grid = np.c_[gx.ravel(), gy.ravel()]
    probes = Xte[np.random.default_rng(seed).choice(len(Xte), PROBES, replace=False)]

    net = TagNetwork(n_nodes, 2, seed=seed).init_from(Xtr)
    loop = net.live(Xtr, ytr)
    marks = set(np.unique(np.round(np.geomspace(1, STEPS, 90)).astype(int)).tolist()) | {0}
    frames = []
    for step in range(STEPS + 1):
        if step:
            next(loop)
        if step in marks:
            _, path, _ = net.journey(probes)
            frames.append({
                "step": step,
                "acc": round(float((net.predict(Xte) == yte).mean()), 4),
                "speed": round(net.speed(), 5),
                "pos": np.round(net.pos, 3).tolist(),
                "vel": np.round(net.vel, 4).tolist(),
                "val": np.round(net.val[:, 1], 3).tolist(),
                "grid": np.round(99 * net.predict_proba(grid)[:, 1]).astype(int).tolist(),
                "paths": np.round(path, 3).tolist(),
            })
    return {
        "bounds": [lo.tolist(), hi.tolist()], "gridN": GRID,
        "points": np.round(Xtr, 3).tolist(), "labels": ytr.tolist(),
        "frames": frames,
    }


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Tag Network Live</title>
<style>
:root { --bg:#f7f6f2; --panel:#ffffff; --ink:#1d1d1b; --muted:#6b6a64; --line:#dddbd3;
        --a:#2f6fd0; --b:#e0762b; --accent:#1d1d1b; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
        --bg:#141413; --panel:#1f1f1d; --ink:#ecebe6; --muted:#9c9a92; --line:#34332f;
        --a:#6ea1f0; --b:#f29a58; --accent:#ecebe6; } }
:root[data-theme="dark"] { --bg:#141413; --panel:#1f1f1d; --ink:#ecebe6; --muted:#9c9a92; --line:#34332f;
        --a:#6ea1f0; --b:#f29a58; --accent:#ecebe6; }
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--ink);
       font:15px/1.5 ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif; }
main { max-width:980px; margin:0 auto; padding:28px 16px 40px; }
h1 { font-size:22px; margin:0 0 4px; letter-spacing:-0.01em; }
p.lede { margin:0 0 20px; color:var(--muted); max-width:70ch; }
.wrap { display:grid; grid-template-columns:minmax(0,1fr) 250px; gap:20px; align-items:start; }
@media (max-width:760px) { .wrap { grid-template-columns:1fr; } }
.stage { background:var(--panel); border:1px solid var(--line); border-radius:10px; padding:10px; }
canvas { width:100%; aspect-ratio:1; display:block; border-radius:6px; }
.side { display:flex; flex-direction:column; gap:14px; }
.card { background:var(--panel); border:1px solid var(--line); border-radius:10px; padding:14px; }
.tabs { display:flex; gap:6px; flex-wrap:wrap; }
button { font:inherit; color:var(--ink); background:transparent; border:1px solid var(--line);
         border-radius:7px; padding:5px 11px; cursor:pointer; }
button[aria-pressed="true"] { background:var(--accent); color:var(--bg); border-color:var(--accent); }
.stat { display:flex; justify-content:space-between; font-variant-numeric:tabular-nums; }
.stat b { font-weight:600; }
.big { font-size:28px; font-weight:600; font-variant-numeric:tabular-nums; }
.label { color:var(--muted); font-size:13px; }
input[type=range] { width:100%; accent-color:var(--a); }
.legend div { display:flex; align-items:center; gap:8px; font-size:13px; color:var(--muted); margin:3px 0; }
.sw { width:12px; height:12px; border-radius:50%; flex:none; }
.controls { display:flex; gap:8px; align-items:center; margin-top:10px; }
</style></head>
<body><main>
<h1>Tag network, training live</h1>
<p class="lede">The ground is the data space. The big dots are the weights, playing as moving players;
each arrow shows how a player is moving. Each thin trail is one input's journey: it keeps with its
group and matches how it sees them move, while they play along with it. The answer comes from
everyone it played with along the way. No opponents, no winner, nothing backpropagated.</p>
<div class="wrap">
  <div class="stage">
    <canvas id="c" width="760" height="760"></canvas>
    <div class="controls">
      <button id="play" aria-pressed="true">Pause</button>
      <input id="scrub" type="range" min="0" value="0" aria-label="Training step">
    </div>
  </div>
  <div class="side">
    <div class="card"><div class="label">Dataset</div><div class="tabs" id="tabs"></div></div>
    <div class="card">
      <div class="label">Test accuracy</div><div class="big" id="acc">-</div>
      <div class="stat"><span class="label">Training step</span><b id="step">0</b></div>
      <div class="stat"><span class="label">Avg player speed</span><b id="speed">0</b></div>
    </div>
    <div class="card legend">
      <div><span class="sw" style="background:var(--a)"></span>says class A</div>
      <div><span class="sw" style="background:var(--b)"></span>says class B</div>
      <div><span class="sw" style="border:1.5px solid var(--muted)"></span>undecided weight-player</div>
      <div><span style="width:12px;border-top:1.5px solid var(--muted)"></span>arrow: how it is moving</div>
      <div><span style="width:12px;border-top:1.5px solid var(--ink)"></span>an input's journey</div>
    </div>
  </div>
</div>
</main>
<script>
const DATA = __DATA__;
const cv = document.getElementById('c'), ctx = cv.getContext('2d');
const bg = document.createElement('canvas');
const scrub = document.getElementById('scrub'), playBtn = document.getElementById('play');
let name = Object.keys(DATA)[0], f = 0, playing = true, last = 0;

function css(v) { return getComputedStyle(document.documentElement).getPropertyValue(v).trim(); }
function hex(c) { c = c.replace('#',''); return [0,2,4].map(i => parseInt(c.slice(i,i+2),16)); }
function mix(p) { const a = hex(css('--a')), b = hex(css('--b'));
  return a.map((x,i) => Math.round(x + (b[i]-x)*p)); }

const tabs = document.getElementById('tabs');
Object.keys(DATA).forEach(k => { const b = document.createElement('button');
  b.textContent = k; b.onclick = () => { name = k; f = 0; playing = true;
  playBtn.textContent = 'Pause'; playBtn.setAttribute('aria-pressed', true); setup(); }; tabs.appendChild(b); });

function setup() {
  [...tabs.children].forEach(b => b.setAttribute('aria-pressed', b.textContent === name));
  scrub.max = DATA[name].frames.length - 1; draw();
}

function draw() {
  const D = DATA[name], F = D.frames[f], W = cv.width, H = cv.height;
  const [lo, hi] = D.bounds;
  const sx = x => (x - lo[0]) / (hi[0] - lo[0]) * W, sy = y => H - (y - lo[1]) / (hi[1] - lo[1]) * H;
  ctx.clearRect(0, 0, W, H);
  const n = D.gridN, img = bg.getContext('2d').createImageData(n, n);
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
    const p = F.grid[i * n + j] / 99, c = mix(p), o = ((n - 1 - i) * n + j) * 4;
    img.data.set([c[0], c[1], c[2], 255 * (0.08 + 0.22 * Math.abs(p - 0.5) * 2)], o);
  }
  bg.width = bg.height = n; bg.getContext('2d').putImageData(img, 0, 0);
  ctx.imageSmoothingEnabled = true; ctx.drawImage(bg, 0, 0, W, H);
  const A = css('--a'), B = css('--b');
  D.points.forEach((pt, k) => { ctx.fillStyle = D.labels[k] ? B : A; ctx.globalAlpha = 0.35;
    ctx.beginPath(); ctx.arc(sx(pt[0]), sy(pt[1]), 2.2, 0, 7); ctx.fill(); });
  ctx.globalAlpha = 1;
  ctx.strokeStyle = css('--ink'); ctx.lineWidth = 1.4;
  F.paths.forEach(path => { ctx.globalAlpha = 0.75; ctx.beginPath();
    path.forEach((q, t) => t ? ctx.lineTo(sx(q[0]), sy(q[1])) : ctx.moveTo(sx(q[0]), sy(q[1])));
    ctx.stroke(); const s = path[0]; ctx.globalAlpha = 1;
    ctx.fillStyle = css('--ink'); ctx.beginPath(); ctx.arc(sx(s[0]), sy(s[1]), 3, 0, 7); ctx.fill(); });
  F.pos.forEach((q, k) => {
    const v = F.vel[k], p = F.val[k], c = mix(p), und = Math.abs(p - 0.5) < 0.1;
    ctx.strokeStyle = css('--ink'); ctx.globalAlpha = 0.6; ctx.lineWidth = 1.2; ctx.beginPath();
    const vx = sx(q[0] + v[0] * 6) - sx(q[0]), vy = sy(q[1] + v[1] * 6) - sy(q[1]);
    const len = Math.hypot(vx, vy), cap = len > 30 ? 30 / len : 1;
    ctx.moveTo(sx(q[0]), sy(q[1])); ctx.lineTo(sx(q[0]) + vx * cap, sy(q[1]) + vy * cap); ctx.stroke();
    ctx.globalAlpha = 1; ctx.beginPath(); ctx.arc(sx(q[0]), sy(q[1]), 7, 0, 7);
    ctx.fillStyle = und ? css('--panel') : `rgb(${c})`; ctx.fill();
    ctx.lineWidth = 1.5; ctx.strokeStyle = und ? css('--muted') : css('--panel'); ctx.stroke();
  });
  document.getElementById('acc').textContent = (F.acc * 100).toFixed(1) + '%';
  document.getElementById('step').textContent = F.step.toLocaleString();
  document.getElementById('speed').textContent = F.speed.toFixed(4);
  scrub.value = f;
}

scrub.oninput = () => { f = +scrub.value; draw(); };
playBtn.onclick = () => { playing = !playing; playBtn.textContent = playing ? 'Pause' : 'Play';
  playBtn.setAttribute('aria-pressed', playing); if (playing && f >= DATA[name].frames.length - 1) f = 0; };
function tick(t) { if (playing && t - last > 110) { last = t;
  if (f < DATA[name].frames.length - 1) { f++; draw(); } else { playing = false; playBtn.textContent = 'Replay';
    playBtn.setAttribute('aria-pressed', false); } } requestAnimationFrame(tick); }
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', draw);
setup(); requestAnimationFrame(tick);
</script></body></html>
"""

if __name__ == "__main__":
    data = {name: record(name) for name in ["spirals", "moons", "circles"]}
    for name, d in data.items():
        print(f"{name:8s} final test acc {100 * d['frames'][-1]['acc']:.1f}%  frames {len(d['frames'])}")
    with open("tagnet_live.html", "w") as fh:
        fh.write(PAGE.replace("__DATA__", json.dumps(data, separators=(",", ":"))))
    print("wrote tagnet_live.html")
