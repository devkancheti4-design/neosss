"""Render the progress video: results only, nothing about how the method works.

Reads curves_mnist.json (from record_curves.py) and results.json (final test
numbers), writes progress.mp4 and progress.gif.
"""
import json
import os
import shutil
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1280, 720, 30
BG, INK, MUTED, GRID = (17, 17, 19), (236, 235, 230), (150, 148, 140), (48, 48, 52)
OURS, BACKPROP, OTHER = (72, 190, 170), (238, 140, 70), (120, 120, 128)
GOOD, BAD = (72, 190, 120), (220, 80, 80)
LINKEDIN = "linkedin.com/in/devieswar-kancheti-267016391"


def font(size, bold=False):
    return ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", size, index=1 if bold else 0)


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def centered(d, y, text, f, fill):
    w = d.textlength(text, font=f)
    d.text(((W - w) / 2, y), text, font=f, fill=fill)


def title_card(t):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    a = ease(t * 2)
    col = tuple(int(BG[i] + (INK[i] - BG[i]) * a) for i in range(3))
    mut = tuple(int(BG[i] + (MUTED[i] - BG[i]) * a) for i in range(3))
    centered(d, 270, "Learning without backpropagation", font(58, True), col)
    centered(d, 355, "Early research  ·  real benchmarks: MNIST and CIFAR-10", font(28), mut)
    return im


def race(t, C):
    """Training race on MNIST: accuracy curves plus test digits the model gets right or wrong."""
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((60, 40), "MNIST: learning as images stream in", font=font(34, True), fill=INK)
    d.text((60, 86), "Validation accuracy while training, new method vs a backprop network", font=font(22), fill=MUTED)
    x0, y0, x1, y1 = 110, 150, 700, 640
    lo, hi = 0.80, 1.00
    ys = lambda v: y1 - (max(lo, min(hi, v)) - lo) / (hi - lo) * (y1 - y0)
    for v in (0.80, 0.85, 0.90, 0.95, 1.00):
        d.line([(x0, ys(v)), (x1, ys(v))], fill=GRID, width=1)
        d.text((x0 - 62, ys(v) - 12), f"{int(v * 100)}%", font=font(20), fill=MUTED)
    n = len(C["ours"])
    seen_total = (n - 1) * C["every"]
    for k in range(0, seen_total + 1, 20000):
        x = x0 + k / seen_total * (x1 - x0)
        d.text((x - 18, y1 + 10), f"{k // 1000}k", font=font(18), fill=MUTED)
    d.text(((x0 + x1) / 2 - 70, y1 + 36), "training images seen", font=font(20), fill=MUTED)
    upto = max(1, int(ease(t) * (n - 1)) + 1)
    xs = lambda i: x0 + i / (n - 1) * (x1 - x0)
    for key, col in (("backprop", BACKPROP), ("ours", OURS)):
        pts = [(xs(i), ys(v)) for i, v in enumerate(C[key][:upto])]
        if len(pts) > 1:
            d.line(pts, fill=col, width=4, joint="curve")
        d.ellipse([pts[-1][0] - 6, pts[-1][1] - 6, pts[-1][0] + 6, pts[-1][1] + 6], fill=col)
    ly = ys(0.875)
    for label, key, col in (("New method (no backprop)", "ours", OURS), ("Backprop network", "backprop", BACKPROP)):
        d.rounded_rectangle([x0 + 270, ly, x0 + 290, ly + 20], 4, fill=col)
        d.text((x0 + 300, ly - 3), f"{label}  {100 * C[key][upto - 1]:.1f}%", font=font(21), fill=INK)
        ly += 34
    gx, gy, cell = 760, 180, 60
    d.text((gx, 140), "Test digits, new method's answers", font=font(22, True), fill=INK)
    preds = C["ours_preds"][upto - 1]
    for i, (px, lab) in enumerate(zip(C["digits"], C["labels"])):
        r, c = divmod(i, 8)
        x, y = gx + c * cell, gy + r * (cell + 30)
        digit = Image.new("L", (28, 28))
        digit.putdata(px)
        im.paste(digit.resize((cell - 10, cell - 10), Image.NEAREST), (x + 5, y + 5))
        ok = preds[i] == lab
        d.rectangle([x + 2, y + 2, x + cell - 3, y + cell - 3], outline=GOOD if ok else BAD, width=3)
        d.text((x + cell / 2 - 6, y + cell + 2), str(preds[i]), font=font(20, True), fill=GOOD if ok else BAD)
    right = sum(p == l for p, l in zip(preds, C["labels"]))
    d.text((gx, gy + 4 * (cell + 30) + 6), f"{right} of {len(preds)} right", font=font(22), fill=MUTED)
    return im


def scoreboard(t, R):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((60, 40), "Final test accuracy", font=font(34, True), fill=INK)
    d.text((60, 86), "Same data splits for every method; settings picked on a held-out validation slice", font=font(22), fill=MUTED)
    rows = [("New method (no backprop)", "ours", OURS),
            ("Backprop network, 2048 hidden", "backprop", BACKPROP),
            ("Same fixed first layer + backprop last layer", "readout", OTHER),
            ("Nearest neighbours", "knn", OTHER)]
    for p, (ds, label) in enumerate((("mnist", "MNIST"), ("cifar10", "CIFAR-10"))):
        top = 160 + p * 270
        d.text((60, top), label, font=font(28, True), fill=INK)
        for i, (name, key, col) in enumerate(rows):
            y = top + 48 + i * 50
            v = R[ds][key]
            grow = ease(t * 2.2 - 0.15 * i - 0.4 * p)
            bw = int((W - 560) * v * grow)
            d.text((60, y + 6), name, font=font(20), fill=INK if key in ("ours", "backprop") else MUTED)
            d.rounded_rectangle([470, y, 470 + max(bw, 2), y + 34], 6, fill=col)
            if grow > 0.95:
                d.text((480 + bw, y + 5), f"{100 * v:.1f}%", font=font(22, True), fill=INK)
    return im


def end_card(t):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    a = ease(t * 2)
    col = tuple(int(BG[i] + (INK[i] - BG[i]) * a) for i in range(3))
    mut = tuple(int(BG[i] + (MUTED[i] - BG[i]) * a) for i in range(3))
    centered(d, 290, "Research in progress. More soon.", font(46, True), col)
    centered(d, 370, LINKEDIN, font(26), mut)
    return im


def main():
    C = json.load(open("curves_mnist.json"))
    R = json.load(open("results.json"))
    scenes = [(title_card, 2.5), (lambda t: race(t, C), 9.0), (lambda t: race(1, C), 1.5),
              (lambda t: scoreboard(t, R), 7.0), (end_card, 3.0)]
    tmp = tempfile.mkdtemp()
    k = 0
    for fn, secs in scenes:
        frames = int(secs * FPS)
        for f in range(frames):
            fn(f / max(1, frames - 1)).save(os.path.join(tmp, f"{k:05d}.png"))
            k += 1
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "%05d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "progress.mp4"], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "progress.mp4", "-vf",
                    "fps=15,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse",
                    "progress.gif"], check=True)
    shutil.rmtree(tmp)
    print(f"wrote progress.mp4 and progress.gif ({k} frames)")


if __name__ == "__main__":
    main()
