"""Results chart for the LinkedIn post (SVG, converted to PNG with rsvg-convert).
Every number is from RESEARCH.md section 11."""
import subprocess

C = {"Jar": "#3366ee", "Mamba-style": "#dd7700", "Transformer": "#7711ee", "LSTM": "#9a9a9a"}
W, H = 1500, 640
PANELS = [
    ("Remember 1 of 32 symbols", "trained at 100 steps, tested at 1,000", "recall accuracy (chance 3.1%)", 110,
     [("Jar", 100, "100%"), ("Mamba-style", 82.9, "82.9%"), ("Transformer", 3.7, "3.7%"), ("LSTM", 2.8, "2.8%")]),
    ("Runs that still recall ≥ 90% at 1,000 steps", "8-32 symbols, fresh random seeds", "share of runs", 110,
     [("Jar", 100, "12/12"), ("Mamba-style", 50, "3/6"), ("Transformer", 0, "0/6"), ("LSTM", 0, "0/6")]),
    ("Time to process 1,000 steps", "streaming, 1 CPU thread, lower is better", "milliseconds", 140,
     [("Jar", 45.8, "46 ms"), ("Mamba-style", 65.6, "66 ms"), ("Transformer", 124.6, "125 ms")]),
]
font = "font-family='Helvetica, Arial, sans-serif'"
out = [f"<svg xmlns='http://www.w3.org/2000/svg' width='{W}' height='{H}' viewBox='0 0 {W} {H}'>",
       f"<rect width='{W}' height='{H}' fill='white'/>",
       f"<text x='{W / 2}' y='42' text-anchor='middle' font-size='26' font-weight='bold' fill='#222' {font}>"
       "Gradient-free 'jar' vs backprop models on long-delay memory</text>"]
x0, top, bottom = 70, 150, 520
widths = [480, 480, 380]
for (title, sub, ylab, ymax, bars), pw in zip(PANELS, widths):
    cx = x0 + pw / 2
    out.append(f"<text x='{cx}' y='92' text-anchor='middle' font-size='18' font-weight='bold' fill='#222' {font}>{title}</text>")
    out.append(f"<text x='{cx}' y='116' text-anchor='middle' font-size='14' fill='#555' {font}>{sub}</text>")
    out.append(f"<text transform='translate({x0 - 42},{(top + bottom) / 2}) rotate(-90)' text-anchor='middle' "
               f"font-size='13' fill='#555' {font}>{ylab}</text>")
    ticks = (0, 35, 70, 105, 140) if ymax == 140 else (0, 25, 50, 75, 100)
    for v in ticks:
        y = bottom - (bottom - top) * v / ymax
        lab = f"{v}%" if ymax != 140 else f"{v}"
        out.append(f"<line x1='{x0}' x2='{x0 + pw - 20}' y1='{y}' y2='{y}' stroke='#e6e6e6'/>")
        out.append(f"<text x='{x0 - 8}' y='{y + 4}' text-anchor='end' font-size='12' fill='#777' {font}>{lab}</text>")
    slot = (pw - 20) / len(bars)
    for i, (name, v, lab) in enumerate(bars):
        bw = slot * 0.62
        bx = x0 + i * slot + (slot - bw) / 2
        bh = (bottom - top) * v / ymax
        out.append(f"<rect x='{bx}' y='{bottom - bh}' width='{bw}' height='{bh}' rx='6' fill='{C[name]}'/>")
        out.append(f"<text x='{bx + bw / 2}' y='{bottom - bh - 10}' text-anchor='middle' font-size='17' font-weight='bold' fill='#222' {font}>{lab}</text>")
        out.append(f"<text x='{bx + bw / 2}' y='{bottom + 24}' text-anchor='middle' font-size='14' fill='#333' {font}>{name}</text>")
    x0 += pw + 30
out.append(f"<text x='{W / 2}' y='590' text-anchor='middle' font-size='13' fill='#555' {font}>Jar: no gradients. "
           "Transformer, Mamba-style and LSTM: trained with backprop, learning rate tuned.</text>")
out.append(f"<text x='{W / 2}' y='612' text-anchor='middle' font-size='13' fill='#555' {font}>A transformer trained directly "
           "at 1,000 steps reaches 100%. LSTM and reservoir run faster but fail the task.</text>")
out.append("</svg>")
open("post/jar_results.svg", "w").write("\n".join(out))
subprocess.run(["rsvg-convert", "-w", "2400", "-o", "post/jar_results.png", "post/jar_results.svg"], check=True)
print("saved post/jar_results.png")
