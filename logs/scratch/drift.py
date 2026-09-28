import sys, time, torch
sys.path.insert(0, '/Users/kanchetidevieswar/neosss')
import bench_real as br, bench_tag_core as bt
from tag_core import TagCore, Reader
(Xtr, ytr), (Xva, yva), _ = data = br.load('mnist')
read = Reader(784, 2048); Hva = read(Xva)
for ridge, window in [(0.01, 4096), (0.1, 4096), (1.0, 4096), (0.1, 16384)]:
    core = TagCore(1024, 10, ridge=ridge, window=window).start(bt.stream(Xtr, ytr, read))
    row, t = [], time.time()
    for p in range(1, 12001):
        core.play()
        if p % 3000 == 0:
            fit = 100 * (core.R.pow(2).mean().item())
            row.append(f"{p//1000}k: val {100*br.acc(core.predict(Hva), yva):.1f} |A| {core.A.norm(dim=1).mean().item():.1f} win-err {fit:.2f}")
    print(f"ridge={ridge:<5} window={window:<6} " + " | ".join(row) + f"  ({time.time()-t:.0f}s)", flush=True)
