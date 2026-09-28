import sys; sys.path.insert(0, '/Users/kanchetidevieswar/neosss')
import numpy as np
import moves
from tagnet import TagNetwork

class ReadsTrail(TagNetwork):
    """Reads the moves backward: aims at where each node came from."""
    def chase(self, X, record=False):
        self.vel = -self.vel
        try:
            return super().chase(X, record)
        finally:
            self.vel = -self.vel

def run(cls, name, restless, read_moves, seed):
    orig = moves.TagNetwork
    moves.TagNetwork = cls
    try:
        return moves.run(name, restless, read_moves, seed)[0]
    finally:
        moves.TagNetwork = orig

print(f"{'dataset':8s} {'restless':>8s} {'ahead':>7s} {'blind':>7s} {'behind':>7s}")
for name in ["moons", "circles", "spirals", "digits"]:
    for restless in [0.4, 0.8]:
        r = {k: 100 * np.mean([run(c, name, restless, rm, s) for s in (0, 1, 2)])
             for k, c, rm in [("ahead", TagNetwork, True), ("blind", TagNetwork, False), ("behind", ReadsTrail, True)]}
        print(f"{name:8s} {restless:8.1f} {r['ahead']:6.1f}% {r['blind']:6.1f}% {r['behind']:6.1f}%", flush=True)
