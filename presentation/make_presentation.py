"""Presentation PDF: what the jar is and what it achieved (no internals).
Every number is from RESEARCH.md. Builds presentation/jar_presentation.html, then prints it to
presentation/jar_presentation.pdf with headless Chrome.
"""
import pathlib
import subprocess

HERE = pathlib.Path(__file__).parent
BLUE, GRAY, LIGHT, INK, MUTED, GRID = "#2a78d6", "#8f8d87", "#cfcdc6", "#1d1d1f", "#52514e", "#e7e6e2"
AUTHOR = "Devieswar Kancheti"


def vbars(rows, w=600, h=380, ymax=100, unit="%", chance=None):
    """Vertical bars; rows = (label, value, color, value_text)."""
    left, bottom, top = 56, h - 44, 24
    slot = (w - left - 10) / len(rows)
    s = [f"<svg width='{w}' height='{h}' viewBox='0 0 {w} {h}'>"]
    for v in (0, 25, 50, 75, 100):
        y = bottom - (bottom - top) * v / ymax
        s.append(f"<line x1='{left}' x2='{w - 10}' y1='{y}' y2='{y}' stroke='{GRID}'/>")
        s.append(f"<text x='{left - 10}' y='{y + 5}' text-anchor='end' font-size='14' fill='{MUTED}'>{v}{unit}</text>")
    for i, (lab, v, col, txt) in enumerate(rows):
        bw = slot * 0.56
        x = left + i * slot + (slot - bw) / 2
        bh = max((bottom - top) * v / ymax, 2)
        s.append(f"<path d='M{x},{bottom} v{-(bh - 4)} q0,-4 4,-4 h{bw - 8} q4,0 4,4 v{bh - 4} z' fill='{col}'/>")
        s.append(f"<text x='{x + bw / 2}' y='{bottom - bh - 10}' text-anchor='middle' font-size='20' font-weight='700' fill='{INK}'>{txt}</text>")
        s.append(f"<text x='{x + bw / 2}' y='{bottom + 26}' text-anchor='middle' font-size='16' fill='{INK}'>{lab}</text>")
    if chance is not None:
        y = bottom - (bottom - top) * chance / ymax
        s.append(f"<line x1='{left}' x2='{w - 10}' y1='{y}' y2='{y}' stroke='{MUTED}' stroke-dasharray='5 4'/>")
    s.append("</svg>")
    return "".join(s)


def hbars(rows, w=660, h=330, xmax=140):
    """Horizontal bars; rows = (label, value, color, value_text, note)."""
    left, right = 150, 150
    bar_h, gap = 42, 22
    s = [f"<svg width='{w}' height='{h}' viewBox='0 0 {w} {h}'>"]
    for i, (lab, v, col, txt, note) in enumerate(rows):
        y = 10 + i * (bar_h + gap)
        bw = (w - left - right) * v / xmax
        s.append(f"<text x='{left - 12}' y='{y + bar_h / 2 + 6}' text-anchor='end' font-size='16' fill='{INK}'>{lab}</text>")
        s.append(f"<path d='M{left},{y} h{bw - 4} q4,0 4,4 v{bar_h - 8} q0,4 -4,4 h{-(bw - 4)} z' fill='{col}'/>")
        s.append(f"<text x='{left + bw + 10}' y='{y + bar_h / 2 + 6}' font-size='17' font-weight='700' fill='{INK}'>{txt}"
                 f"<tspan font-weight='400' font-size='14' fill='{MUTED}'>  {note}</tspan></text>")
    s.append("</svg>")
    return "".join(s)


recall_chart = vbars([("Jar", 100, BLUE, "100%"), ("Mamba-style", 82.9, GRAY, "82.9%"),
                      ("Transformer", 3.7, GRAY, "3.7%"), ("LSTM", 2.8, GRAY, "2.8%")], chance=3.1)
forget_chart = vbars([("after skill A", 100, BLUE, "100%"), ("after skill B", 100, BLUE, "100%"),
                      ("after skill C", 100, BLUE, "100%"), ("after B, no protection", 13, GRAY, "13%")],
                     w=600, chance=12.5)
speed_chart = hbars([("Jar", 45.8, BLUE, "46 ms", "solves it"), ("Mamba-style", 65.6, GRAY, "66 ms", "unreliable"),
                     ("Transformer", 124.6, GRAY, "125 ms", "solves it*"), ("LSTM", 15.1, LIGHT, "15 ms", "fails the task"),
                     ("Reservoir", 12.7, LIGHT, "13 ms", "fails the task")])

slides = []


def slide(body, n=True):
    slides.append(body)


slide(f"""
<div class="title">
  <div class="kicker">Research update · September 2026</div>
  <h1 class="big">The Jar</h1>
  <div class="sub">A gradient-free model that keeps memories perfectly,<br>far beyond the delays it was trained on</div>
  <div class="author">{AUTHOR}</div>
</div>""")

slide("""
<h2>What it is</h2>
<div class="cols">
  <div class="col">
    <p class="lead">A swarm of interacting particles that moves and reacts as data flows in.</p>
    <ul>
      <li>Its behaviour is set by a small number of <b>exact, verified rules</b>, not by backpropagation.</li>
      <li>It learns by trying settings and keeping what works: <b>no gradients anywhere</b>.</li>
      <li>A simple linear readout turns the swarm's state into an answer.</li>
    </ul>
  </div>
  <div class="col cards">
    <div class="card"><div class="ct">No gradients</div><div class="cd">Trained without backpropagation</div></div>
    <div class="card"><div class="ct">Verified rules</div><div class="cd">Every decision rule checked on every possible input</div></div>
    <div class="card"><div class="ct">Reproducible</div><div class="cd">Every run seeded, saved and re-runnable</div></div>
  </div>
</div>""")

slide("""
<h2>The challenge: long-delay memory</h2>
<div class="timeline">
  <div class="tl-box blue">One of 32 symbols</div>
  <div class="tl-noise">1,000 steps of random noise</div>
  <div class="tl-box">Which symbol was it?</div>
</div>
<ul class="wide">
  <li><b>Train</b> with a 100-step gap, then <b>test</b> with a 1,000-step gap, 10 times longer than anything seen in training.</li>
  <li>Hard for standard models: memories fade over long gaps, or the model cannot learn across them.</li>
  <li>Compared against a transformer, a Mamba-style state-space model, an LSTM (all trained with backprop, learning rate tuned) and a reservoir computer.</li>
</ul>""")

slide(f"""
<h2>Result 1: it remembers at 10× the training delay</h2>
<div class="cols">
  <div class="col chart">{recall_chart}
    <div class="cap">Recall of 1 of 32 symbols after 1,000 steps, trained with 100-step gaps. Average over fresh random runs. Dashed line: guessing (3.1%).</div></div>
  <div class="col">
    <div class="hero">100%</div>
    <div class="hero-sub">recall at 1,000 steps, in every run</div>
    <ul>
      <li>The transformer falls to guessing when the gap grows beyond training.</li>
      <li>The Mamba-style model carries over in only half its runs.</li>
      <li>The LSTM never learns the task.</li>
    </ul>
  </div>
</div>""")

slide("""
<h2>Result 2: reliable, and it scales</h2>
<div class="cols">
  <div class="col wide2">
    <table>
      <tr><th>Symbols</th><th>Particles</th><th>Runs passed</th><th>Recall at 100 / 500 / 1,000 steps</th></tr>
      <tr><td>8</td><td>64</td><td>30 / 30</td><td>100.0% / 99.9% / 100.0%</td></tr>
      <tr><td>16</td><td>64</td><td>3 / 3</td><td>100.0% / 99.9% / 100.0%</td></tr>
      <tr><td>32</td><td>64</td><td>3 / 3</td><td>99.9% / 100.0% / 100.0%</td></tr>
      <tr><td>8</td><td>128</td><td>3 / 3</td><td>100.0% / 100.0% / 100.0%</td></tr>
      <tr><td>32</td><td>128</td><td>3 / 3</td><td>99.9% / 99.9% / 100.0%</td></tr>
    </table>
    <p class="note">Pass = at least 90% recall, fixed before the runs. Checks with the answers shuffled, the symbol hidden,
    or an untrained jar all score at guessing level, so the memory is real.</p>
  </div>
  <div class="col narrow">
    <div class="hero">42 / 42</div>
    <div class="hero-sub">fresh random runs passed</div>
    <p class="small">4× more symbols and 2× more particles, with no loss in accuracy.</p>
  </div>
</div>""")

slide(f"""
<h2>Result 3: learning new skills without forgetting</h2>
<div class="cols">
  <div class="col chart">{forget_chart}
    <div class="cap">Accuracy on skill A, re-tested unchanged after each new skill is learned. Dashed line: guessing (12.5%).</div></div>
  <div class="col">
    <ul>
      <li>Three skills learned one after another.</li>
      <li>Every earlier skill re-tested afterwards returned <b>exactly</b> the accuracy it had when learned: 9 of 9 re-tests.</li>
      <li>Without this protection, the first skill dropped from 100% to 13%.</li>
      <li>Every new skill reached 100%: 9 of 9 across three runs.</li>
    </ul>
  </div>
</div>""")

slide(f"""
<h2>Result 4: fastest of the models that solve it</h2>
<div class="cols">
  <div class="col chart">{speed_chart}
    <div class="cap">Time to process 1,000 steps, one step at a time, one CPU thread. Lower is better.<br>
    * the transformer solves it only when trained directly at 1,000 steps.</div></div>
  <div class="col">
    <ul>
      <li>Among models that solve the task, the jar runs <b>2.7× faster</b> than the transformer (4.2× with 200 streams at once).</li>
      <li>The LSTM and reservoir run faster, but they fail the task.</li>
      <li>Training is slower: about 10 minutes, against 1–2 minutes for a transformer.</li>
    </ul>
  </div>
</div>""")

slide("""
<h2>Head to head</h2>
<table class="full">
  <tr><th></th><th>Jar</th><th>Transformer</th><th>Mamba-style</th><th>LSTM</th><th>Reservoir</th></tr>
  <tr><td>Trained at 100 steps, tested at 1,000</td><td class="win">100%, every run</td><td>fails (4–18%)</td><td>unreliable (39–100%)</td><td>guessing</td><td>–</td></tr>
  <tr><td>Trained directly at 1,000 steps</td><td>not needed</td><td class="win">100%</td><td>fails</td><td>fails</td><td>fails</td></tr>
  <tr><td>Keeps old skills when learning new ones</td><td class="win">yes, exactly</td><td>not tested</td><td>not tested</td><td>no (42% → 9%, untuned)</td><td>yes (never trains)</td></tr>
  <tr><td>Time for 1,000 steps (1 stream)</td><td>46 ms</td><td>125 ms</td><td>66 ms</td><td>15 ms</td><td class="win">13 ms</td></tr>
  <tr><td>Time to train a working model</td><td>~10 min</td><td>1–2 min</td><td>~1 min (unreliable)</td><td>never works</td><td class="win">~6 s</td></tr>
  <tr><td>Needs gradients</td><td class="win">no</td><td>yes</td><td>yes</td><td>yes</td><td class="win">no</td></tr>
</table>
<p class="note">All rivals trained with backprop except the reservoir; learning rates tuned for every backprop model. 3 fresh runs each.</p>""")

slide("""
<h2>Honest limits</h2>
<ul class="wide">
  <li><b>Training is slow:</b> 5–8× slower than a transformer on this task.</li>
  <li><b>Not unique at 1,000 steps:</b> a transformer trained directly at that length also reaches 100%.</li>
  <li><b>Behind backprop</b> on images, text prediction and learning from very few examples.</li>
  <li><b>Sensitive to noisy control signals:</b> when noise is mixed into the signals themselves, memory drops to guessing at high noise.</li>
  <li><b>Small scale:</b> one synthetic memory task, small models, a laptop CPU; 30 runs for the main setting, 3 per larger setting.</li>
</ul>""")

slide("""
<h2>How the results were checked</h2>
<div class="grid4">
  <div class="card"><div class="ct">Predictions first</div><div class="cd">Written down and saved before every test, then scored against the results</div></div>
  <div class="card"><div class="ct">Fixed pass mark</div><div class="cd">Success set in advance: at least 90% recall</div></div>
  <div class="card"><div class="ct">Controls</div><div class="cd">Shuffled answers, hidden symbol and untrained jar must score at guessing level</div></div>
  <div class="card"><div class="ct">Fair rivals</div><div class="cd">Same task and test data; every backprop model got learning-rate tuning</div></div>
  <div class="card"><div class="ct">Fresh runs</div><div class="cd">New random seeds never used while developing</div></div>
  <div class="card"><div class="ct">Fair timing</div><div class="cd">Same job, same batch size, warm-up, one CPU thread for every model</div></div>
  <div class="card"><div class="ct">Mistakes corrected</div><div class="cd">A flawed speed test was found, fixed and re-run in the open</div></div>
  <div class="card"><div class="ct">Everything saved</div><div class="cd">Every run, result and prediction kept and reproducible</div></div>
</div>""")

slide(f"""
<div class="title">
  <div class="kicker">Summary</div>
  <p class="summary">A gradient-free swarm, governed by verified rules, that learns a memory at short delays and keeps it
  <b>perfectly at 10× longer delays, in every run</b>, learns new skills <b>without forgetting</b>, and runs faster than
  any other model tested that solves the task.</p>
  <div class="next"><b>Next:</b> real sequence data · larger scale · faster training</div>
  <div class="author">{AUTHOR}</div>
</div>""")

CSS = f"""
@page {{ size: 1280px 720px; margin: 0; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; font-family: -apple-system, 'Helvetica Neue', Helvetica, Arial, sans-serif; color: {INK}; }}
svg text {{ font-family: -apple-system, 'Helvetica Neue', Helvetica, Arial, sans-serif; }}
.slide {{ width: 1280px; height: 720px; padding: 60px 80px; position: relative; overflow: hidden;
          page-break-after: always; background: #fcfcfb; }}
.slide:last-child {{ page-break-after: auto; }}
.bar {{ position: absolute; left: 0; top: 0; width: 100%; height: 8px; background: {BLUE}; }}
.foot {{ position: absolute; left: 80px; right: 80px; bottom: 28px; font-size: 13px; color: {MUTED};
         display: flex; justify-content: space-between; }}
h2 {{ font-size: 38px; margin: 6px 0 34px; letter-spacing: -0.5px; }}
.title {{ display: flex; flex-direction: column; justify-content: center; height: 100%; }}
.kicker {{ font-size: 20px; color: {BLUE}; font-weight: 600; letter-spacing: 0.3px; }}
.big {{ font-size: 96px; margin: 10px 0 18px; letter-spacing: -2px; }}
.sub {{ font-size: 30px; color: {MUTED}; line-height: 1.35; }}
.author {{ margin-top: 48px; font-size: 20px; font-weight: 600; }}
.cols {{ display: flex; gap: 56px; align-items: flex-start; }}
.col {{ flex: 1; }}
.col.chart {{ flex: 0 0 auto; }}
.col.wide2 {{ flex: 2.2; }} .col.narrow {{ flex: 1; padding-top: 10px; }}
p, li {{ font-size: 22px; line-height: 1.45; }}
.lead {{ font-size: 26px; font-weight: 600; margin-top: 0; }}
ul {{ padding-left: 26px; margin: 0; }} li {{ margin-bottom: 14px; }}
ul.wide li {{ margin-bottom: 18px; }}
.cards {{ display: flex; flex-direction: column; gap: 16px; }}
.card {{ background: white; border: 1px solid {GRID}; border-left: 5px solid {BLUE}; border-radius: 10px; padding: 16px 20px; }}
.ct {{ font-size: 21px; font-weight: 700; margin-bottom: 4px; }}
.cd {{ font-size: 17px; color: {MUTED}; line-height: 1.35; }}
.grid4 {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 18px; }}
.grid4 .card {{ min-height: 170px; }}
.timeline {{ display: flex; align-items: center; margin: 10px 0 44px; }}
.tl-box {{ border: 2px solid {INK}; border-radius: 10px; padding: 18px 24px; font-size: 22px; font-weight: 600; white-space: nowrap; }}
.tl-box.blue {{ border-color: {BLUE}; color: {BLUE}; }}
.tl-noise {{ flex: 1; margin: 0 14px; text-align: center; font-size: 18px; color: {MUTED}; padding: 20px 0;
             background: repeating-linear-gradient(90deg, {GRID} 0 6px, transparent 6px 12px); border-radius: 6px; }}
.hero {{ font-size: 88px; font-weight: 800; color: {BLUE}; letter-spacing: -2px; line-height: 1; }}
.hero-sub {{ font-size: 20px; color: {MUTED}; margin: 8px 0 26px; }}
.cap {{ font-size: 14px; color: {MUTED}; margin-top: 8px; max-width: 600px; line-height: 1.4; }}
table {{ border-collapse: collapse; width: 100%; font-size: 19px; }}
th {{ text-align: left; font-weight: 700; border-bottom: 2px solid {INK}; padding: 10px 12px; }}
td {{ border-bottom: 1px solid {GRID}; padding: 11px 12px; }}
table.full td:first-child {{ color: {MUTED}; width: 270px; }}
table.full {{ font-size: 18px; }}
td.win {{ color: {BLUE}; font-weight: 700; }}
.note {{ font-size: 16px; color: {MUTED}; margin-top: 18px; }}
.small {{ font-size: 19px; color: {MUTED}; }}
.summary {{ font-size: 32px; line-height: 1.45; margin: 18px 0 30px; max-width: 1050px; }}
.next {{ font-size: 22px; color: {MUTED}; }}
"""

html = [f"<!doctype html><html><head><meta charset='utf-8'><title>The Jar</title><style>{CSS}</style></head><body>"]
for i, body in enumerate(slides, 1):
    foot = "" if i == 1 else f"<div class='foot'><span>{AUTHOR} · The Jar</span><span>{i} / {len(slides)}</span></div>"
    html.append(f"<section class='slide'><div class='bar'></div>{body}{foot}</section>")
html.append("</body></html>")
(HERE / "jar_presentation.html").write_text("".join(html))
chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                f"--print-to-pdf={HERE / 'jar_presentation.pdf'}", f"file://{HERE / 'jar_presentation.html'}"],
               check=True, capture_output=True)
print("saved", HERE / "jar_presentation.pdf")
