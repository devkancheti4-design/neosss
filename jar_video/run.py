"""Render one scene headless:  Blender -b -P run.py -- <scene> [pct] [frames: all | 1,40,80] [out_dir]"""
import importlib
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "lib"), os.path.join(HERE, "scenes")]
argv = sys.argv[sys.argv.index("--") + 1:]
name = argv[0]
pct = int(argv[1]) if len(argv) > 1 else 50
frames = None if len(argv) < 3 or argv[2] == "all" else [int(x) for x in argv[2].split(",")]
out = argv[3] if len(argv) > 3 else os.path.join(HERE, "render", name + ("_test" if frames else ""))
import jarlib  # noqa: E402
mod = importlib.import_module(name)
t0 = time.time()
mod.build(pct)
print(f"BUILD {name} {time.time() - t0:.1f}s, frames 1-{jarlib.bpy.context.scene.frame_end}", flush=True)
t0 = time.time()
jarlib.render(out, frames, fmt="PNG" if name == "wall" else "JPEG")
n = len(frames) if frames else jarlib.bpy.context.scene.frame_end
print(f"RENDERED {name}: {n} frames in {time.time() - t0:.1f}s ({(time.time() - t0) / max(1, n):.2f} s/frame) -> {out}", flush=True)
