"""Tag network with a hive.

- The hive handles every input and every output. For now Claude plays the hive,
  so its rules are written by hand here. In: a fixed neural network reads the
  input and the hive hands that reading to every player. Out: the hive reads
  how often each player caught the tag and turns that into the answer.
- Every player is its own little algorithm, a detector that responds to some
  inputs and not others, and every player has a place in a 3D space.
- The tag starts with the players that respond, and passes from player to
  player by distance in the 3D space: nearer players catch more easily, and only
  players responding to this input can catch. Pass and catch repeat without
  end. Nobody traces who passed to whom; only how often each player catches
  comes out. (For endless passing that has an exact answer, used here.)
- Learning, with no backprop: players take on the labels of the inputs they
  catch for; a detector that helped the answer moves toward that input and one
  that misled moves away; players that catch together and agree move closer in
  3D, and every player keeps a little room around itself.
"""
import torch

from core_torch import DEV, Core, sqdist


class HiveTag(Core):
    def __init__(self, n_players, n_classes, space=0.2, drift=0.05, **kw):
        super().__init__(n_players, n_classes, **kw)
        self.space = space          # how far a pass reaches in the 3D space
        self.drift = drift          # how fast players move in the 3D space

    def init_from(self, H):
        super().init_from(H)
        p = torch.randn(self.n, 3, generator=self.g)
        self.place = (p / p.norm(dim=1, keepdim=True) * torch.rand(self.n, 1, generator=self.g) ** (1 / 3)).to(DEV)
        return self

    def _near(self):
        S = torch.exp(-sqdist(self.place, self.place) / (2 * self.space ** 2))
        S.fill_diagonal_(0)
        return S

    def respond(self, H):
        """Hive in: every player's algorithm looks at the reading."""
        d2 = sqdist(H, self.pos)
        return torch.exp(-(d2 - d2.min(1, keepdim=True).values) / (2 * self.sigma ** 2))

    def settle(self, H):
        """How often each player catches when the tag is passed without end (B x N)."""
        r = self.respond(H)
        if not self.passes:
            return r / r.sum(1, keepdim=True)
        caught = r * (r @ self._near())
        return caught / (caught.sum(1, keepdim=True) + 1e-30)

    @torch.no_grad()
    def learn(self, H, y):
        tags = self.settle(H)
        super().learn(H, y)
        # players that catch together and agree move closer in 3D; everyone keeps a little room
        together = (tags.T @ tags) * (self.val @ self.val.T - 1.0 / self.k)
        together.fill_diagonal_(0)
        pull = together @ self.place - together.sum(1, keepdim=True) * self.place
        S = self._near()
        room = self.place * S.sum(1, keepdim=True) - S @ self.place
        step = pull / (pull.norm(dim=1, keepdim=True).mean() + 1e-12) + 0.1 * room / (room.norm(dim=1, keepdim=True).mean() + 1e-12)
        self.place = self.place + self.drift * self.space * step
        self.place = self.place / self.place.norm(dim=1, keepdim=True).clamp(min=1.0)
