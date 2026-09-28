import sys, time, torch
sys.path.insert(0, '/Users/kanchetidevieswar/neosss')
import bench_real as br
from live_tag import LiveTag, GrowingReader, DEV
(Xtr, ytr), (Xva, yva), _ = br.load(sys.argv[1] if len(sys.argv) > 1 else 'mnist')
def stream(size=512):
    g = torch.Generator().manual_seed(0)
    while True:
        perm = torch.randperm(len(Xtr), generator=g).to(DEV)
        for i in range(0, len(Xtr) - size + 1, size):
            idx = perm[i:i+size]; yield Xtr[idx], torch.nn.functional.one_hot(ytr[idx], 10).float()
CONFIGS = [
    dict(reach_time=2.0),
    dict(reach_time=30.0, tag_rate=20000.0),
    dict(reach_time=30.0, tag_rate=20000.0, pile=2.0, players=256),
    dict(reach_time=30.0, tag_rate=20000.0, pile=2.0, players=256, reach=1.0),
]
for cfg in CONFIGS:
    core = LiveTag(GrowingReader(Xtr.shape[1], 2048), 10, **cfg).start(stream())
    t, moving = time.time(), []
    while time.time() - t < 45:
        moving.append(core.instant())
    print(f"{str(cfg):75s} val {100*br.acc(core.predict(Xva), yva):5.1f}%  players {core.players:5d}  "
          f"moving/instant {sum(moving[-200:])/len(moving[-200:]):6.0f}  instants {core.instants}", flush=True)
