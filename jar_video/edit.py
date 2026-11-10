"""The edit: scene order, chapter walls and fades -> a frame-by-frame timeline (shared by assemble.py and audio.py).

A wall overlay has 76 frames: 1-18 close (laid over the last 18 frames of the scene before), 19-58 hold (alone),
59-76 open (laid over the first 18 frames of the scene after). Before the outro there is a dip to black instead."""
import json
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30
CLOSE, HOLD_END, WALL = 18, 58, 76
ORDER = [("s01_open", None), ("s02_how", "01"), ("s03_family", "02"), ("s04_structure", "03"), ("s05_forget", "04"),
         ("s06_transformers", "05"), ("s07_memjar", "06"), ("s08_memrecall", "07"), ("s09_next", "08"),
         ("s10_outro", "dip")]
DIP_OUT, DIP_BLACK, DIP_IN = 12, 6, 12
FADE_IN, FADE_OUT = 15, 36


def nframes(scene):
    mp4 = os.path.join(HERE, "inter", scene + ".mp4")
    out = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                          "stream=nb_read_frames", "-of", "csv=p=0", mp4], capture_output=True, text=True).stdout
    return int(out.strip())


def timeline(lengths=None):
    """Returns (frames, events). frames: list of dicts {base: (scene, k) | None, ov: (wall, j) | None, fade: 0..1}."""
    frames, events = [], {"walls": [], "scenes": [], "dip": None}
    for i, (sc, wall) in enumerate(ORDER):
        n = lengths[sc] if lengths else nframes(sc)
        if wall not in (None, "dip"):
            for j in range(CLOSE):                                    # the wall closes over the previous scene's end
                frames[len(frames) - CLOSE + j]["ov"] = (wall, j + 1)
            events["walls"].append({"wall": wall, "close": len(frames) - CLOSE, "lock": len(frames) - 1,
                                    "title": len(frames) + 2, "open": len(frames) + (HOLD_END - CLOSE)})
            for j in range(CLOSE, HOLD_END):
                frames.append({"base": None, "ov": (wall, j + 1), "fade": 1.0})
        if wall == "dip":
            for j in range(DIP_OUT):
                frames[len(frames) - DIP_OUT + j]["fade"] = 1.0 - (j + 1) / DIP_OUT
            events["dip"] = len(frames)
            for _ in range(DIP_BLACK):
                frames.append({"base": None, "ov": None, "fade": 0.0})
        start = len(frames)
        events["scenes"].append({"scene": sc, "start": start, "frames": n})
        for k in range(n):
            frames.append({"base": (sc, k), "ov": None, "fade": 1.0})
        if wall not in (None, "dip"):
            for j in range(WALL - HOLD_END):                          # the wall opens over this scene's start
                frames[start + j]["ov"] = (wall, HOLD_END + j + 1)
        if wall == "dip":
            for j in range(DIP_IN):
                frames[start + j]["fade"] = (j + 1) / DIP_IN
    for j in range(FADE_IN):
        frames[j]["fade"] *= (j + 1) / FADE_IN
    for j in range(FADE_OUT):
        frames[len(frames) - FADE_OUT + j]["fade"] *= 1.0 - (j + 1) / FADE_OUT
    events["total"] = len(frames)
    return frames, events


if __name__ == "__main__":
    lengths = {sc: nframes(sc) for sc, _ in ORDER}
    fr, ev = timeline(lengths)
    json.dump({"lengths": lengths, "events": ev}, open(os.path.join(HERE, "out", "timeline.json"), "w"), indent=1)
    print(f"{len(fr)} frames = {len(fr) / FPS:.1f} s")
