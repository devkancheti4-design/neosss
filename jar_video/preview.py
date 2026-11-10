"""Preview from the scenes rendered so far (consecutive from the start), with walls and soundtrack, all at 720p
(light on memory: frames are decoded and composited at 1280x720).   python3 preview.py  ->  out/preview.mp4"""
import os
import subprocess

import numpy as np
from PIL import Image

import edit

W, H = 1280, 720
avail = []
for sc, wall in edit.ORDER:
    if not os.path.exists(os.path.join(edit.HERE, "inter", sc + ".mp4")):
        break
    avail.append((sc, wall))
edit.ORDER = avail
lengths = {sc: edit.nframes(sc) for sc, _ in avail}
frames, events = edit.timeline(lengths)


class Reader:
    def __init__(self, scene):
        self.p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-threads", "2", "-i",
                                   os.path.join(edit.HERE, "inter", scene + ".mp4"), "-vf", f"scale={W}:{H}",
                                   "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.k = -1

    def frame(self, k):
        while self.k < k:
            self.last = np.frombuffer(self.p.stdout.read(W * H * 3), np.uint8).reshape(H, W, 3)
            self.k += 1
        return self.last

    def close(self):
        self.p.stdout.close()
        self.p.wait()


out = os.path.join(edit.HERE, "out", "preview.mp4")
enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                        "-r", "30", "-i", "-", "-i", os.path.join(edit.HERE, "out", "soundtrack.wav"), "-threads", "4",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac",
                        "-b:a", "160k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
reader, cur = None, None
for fr in frames:
    if fr["base"] is not None:
        sc, k = fr["base"]
        if sc != cur:
            if reader:
                reader.close()
            reader, cur = Reader(sc), sc
        img = reader.frame(k).astype(np.float32)
    else:
        img = np.zeros((H, W, 3), np.float32)
    if fr["ov"] is not None:
        wall, j = fr["ov"]
        o = Image.open(os.path.join(edit.HERE, "render", f"wall_{wall}", f"{j:04d}.png")).convert("RGBA").resize((W, H))
        o = np.asarray(o, np.float32)
        a = o[..., 3:4] / 255.0
        img = img * (1 - a) + o[..., :3] * a
    img *= fr["fade"]
    enc.stdin.write(np.clip(img + 0.5, 0, 255).astype(np.uint8).tobytes())
if reader:
    reader.close()
enc.stdin.close()
enc.wait()
print(f"{out}: scenes {[s for s, _ in avail]}, {len(frames) / 30:.1f} s, {os.path.getsize(out) / 1e6:.1f} MB")
