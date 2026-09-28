import sys; sys.path.insert(0, '/Users/kanchetidevieswar/neosss')
import numpy as np
import progressive_experiments as pe
from progressive_tag import ProgressiveTag
from recursive_experiments import NET
pe.PASSES, pe.EVERY = 60000, 5000
window, sure, seed = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3])
source, turns = pe.STREAMS["moons, rotating"]
data, tests = pe.Stream(source, turns, seed), pe.Stream(source, turns, seed + 999)
levels = 0 if window == 0 else 2
game = ProgressiveTag(NET, NET.init(np.random.default_rng(seed)), levels=levels, windows=(window, 20), sure=sure, seed=seed)
curve = []
for t in range(1, pe.PASSES + 1):
    game.play(*data.draw(t, pe.BATCH))
    if t % pe.EVERY == 0:
        Xt, yt = tests.draw(t, 1000); curve.append(NET.accuracy(game.theta, Xt, yt))
kept = ", ".join(f"b{i+1} {b.p.kept}/{b.p.passes}" for i, b in enumerate(game.brains))
print(f"window={window:4d} sure={sure:.1f} seed={seed}  mean {100*np.mean(curve):5.1f}%  end {100*np.mean(curve[-3:]):5.1f}%  {kept}")
