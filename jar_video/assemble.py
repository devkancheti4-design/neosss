"""Composite the final video: scenes + chapter-wall overlays + fades, then mux the soundtrack.
   python3 assemble.py   (needs inter/*.mp4, render/wall_*/####.png, out/soundtrack.wav from audio.py)"""
import json
import os
import subprocess

import numpy as np
from PIL import Image

import edit

HERE = edit.HERE
W, H = 1920, 1080
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)


class Reader:
    """Sequential frame reader for one scene clip."""

    def __init__(self, scene):
        self.p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", os.path.join(HERE, "inter", scene + ".mp4"),
                                   "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.k = -1

    def frame(self, k):
        while self.k < k:
            buf = self.p.stdout.read(W * H * 3)
            if len(buf) < W * H * 3:
                raise RuntimeError("clip ended early")
            self.last = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
            self.k += 1
        return self.last


def main():
    lengths = {sc: edit.nframes(sc) for sc, _ in edit.ORDER}
    frames, events = edit.timeline(lengths)
    json.dump({"lengths": lengths, "events": events}, open(os.path.join(OUT, "timeline.json"), "w"), indent=1)
    video = os.path.join(OUT, "video_only.mp4")
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(edit.FPS), "-i", "-", "-threads", "6", "-c:v", "libx264", "-preset", "slow", "-crf", "17",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", video], stdin=subprocess.PIPE)
    cache = {}
    reader, cur = None, None
    black = np.zeros((H, W, 3), np.uint8)
    for i, fr in enumerate(frames):
        if fr["base"] is not None:
            sc, k = fr["base"]
            if sc != cur:                       # one decoder at a time (memory)
                if reader:
                    reader.p.stdout.close()
                    reader.p.wait()
                reader, cur = Reader(sc), sc
            img = reader.frame(k).astype(np.float32)
        else:
            img = black.astype(np.float32)
        if fr["ov"] is not None:
            wall, j = fr["ov"]
            keyp = (wall, j)
            if keyp not in cache:
                cache.clear()
                o = np.asarray(Image.open(os.path.join(HERE, "render", f"wall_{wall}", f"{j:04d}.png")).convert("RGBA"),
                               np.float32)
                cache[keyp] = o
            o = cache[keyp]
            a = o[..., 3:4] / 255.0
            img = img * (1 - a) + o[..., :3] * a
        if fr["fade"] < 1.0:
            img = img * fr["fade"]
        enc.stdin.write(np.clip(img + 0.5, 0, 255).astype(np.uint8).tobytes())
        if i % 300 == 0:
            print(f"  {i}/{len(frames)}", flush=True)
    enc.stdin.close()
    enc.wait()
    wav = os.path.join(OUT, "soundtrack.wav")
    final = os.path.join(OUT, "the_jar_family.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a",
                    "192k", "-shortest", "-movflags", "+faststart", final], check=True)
    print(f"wrote {final}: {len(frames)} frames, {len(frames) / edit.FPS:.1f} s, {os.path.getsize(final) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
