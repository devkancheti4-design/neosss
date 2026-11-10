"""Render everything at full size, resumable:  python3 pipeline.py [pct]
  walls  -> render/wall_<k>/####.png   (transparent overlays, kept for the compositor)
  scenes -> render/<scene>/####.jpg -> inter/<scene>.mp4 (x264 CRF 12), then the JPEGs are deleted (disk is tight)."""
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
B = "/Applications/Blender.app/Contents/MacOS/Blender"
PCT = sys.argv[1] if len(sys.argv) > 1 else "100"
SCENES = ["s01_open", "s02_how", "s03_family", "s04_structure", "s05_forget", "s06_transformers", "s07_memjar",
          "s08_memrecall", "s09_next", "s10_outro"]
WALLS = [("01", "HOW A JAR WORKS"), ("02", "THE JAR FAMILY"), ("03", "FLAGSHIP · LEARNS STRUCTURE"),
         ("04", "FLAGSHIP · NEVER FORGETS"), ("05", "JAR × TRANSFORMERS"), ("06", "MEMJAR · EXACT MEMORY"),
         ("07", "MEMRECALL · OPEN SOURCE"), ("08", "WHAT'S NEXT")]
os.makedirs(os.path.join(HERE, "inter"), exist_ok=True)


def run(cmd, env=None):
    t0 = time.time()
    p = subprocess.run(cmd, cwd=HERE, env=env, capture_output=True, text=True)
    tail = [l for l in (p.stdout + p.stderr).splitlines() if any(k in l for k in ("RENDERED", "Error", "Traceback"))]
    print(f"  {' '.join(cmd[:6])[:90]} -> exit {p.returncode}, {time.time() - t0:.0f}s {tail[-2:]}", flush=True)
    if p.returncode:
        print((p.stdout + p.stderr)[-3000:], flush=True)
        raise SystemExit(1)


for num, title in WALLS:
    out = os.path.join(HERE, "render", f"wall_{num}")
    if os.path.exists(out) and len([x for x in os.listdir(out) if x.endswith(".png")]) == 76:
        continue
    print(f"wall {num} {title}", flush=True)
    run([B, "-b", "-P", "run.py", "--", "wall", PCT, "all", out], dict(os.environ, WALL_TITLE=title, WALL_NUM=num))

for sc in SCENES:
    mp4 = os.path.join(HERE, "inter", sc + ".mp4")
    if os.path.exists(mp4):
        continue
    out = os.path.join(HERE, "render", sc)
    print(f"scene {sc}", flush=True)
    run([B, "-b", "-P", "run.py", "--", sc, PCT, "all", out])
    run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", os.path.join(out, "%04d.jpg"), "-c:v", "libx264",
         "-preset", "slow", "-crf", "12", "-pix_fmt", "yuv420p", mp4])
    shutil.rmtree(out)
    print(f"  {sc}: {os.path.getsize(mp4) / 1e6:.1f} MB", flush=True)
print("ALL RENDERED", flush=True)
