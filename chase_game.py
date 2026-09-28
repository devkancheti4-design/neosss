"""The chase: raw computing from players hunting and evading in 3D.

- Players move freely in a 3D space (a ball). Nobody decides who gets tagged.
- "It" hunts: it predicts where every other player is heading and chases the
  one it can reach soonest.
- Everyone else evades: each predicts where the hunter is heading and moves
  away from it, harder the closer it is.
- When "it" catches someone, that player becomes "it" (the one just caught
  can't tag straight back for a moment).
- The space is a gentle bowl, so players settle inside it rather than piling
  against the edge.
- The input only disturbs the game: the reading pushes every player in its own
  way, shaping the space they run in. The game is never reset; each input
  lands on a game already in motion.
- The hive reads the game out: where players are and were, how they move, and
  who got tagged how often. With read="energy" it reads only what the movement
  gives off, never where anyone is: per player, the kinetic energy, the
  distance run, how sharply it speeds up or slows down, how much it turns, and
  how often it got tagged, all summed over the play.

Several separate games run side by side only to go faster; each one plays
continuously through its own share of the data.
"""
import torch


class ChaseGame:
    def __init__(self, n_players, n_games, reading_dim, ticks=20, push=0.02, hunt=0.04, flee=0.03,
                 fear=0.3, lead=3.0, catch=0.05, speed=0.05, hunter_speed=0.07, friction=0.8, bowl=0.05,
                 chase=True, one_free=False, read="state", device="cpu", seed=0):
        g = torch.Generator().manual_seed(seed)
        self.N, self.G, self.T = n_players, n_games, ticks
        self.push, self.hunt, self.flee, self.fear = push, hunt, flee, fear
        self.lead, self.catch, self.speed, self.hunter_speed = lead, catch, speed, hunter_speed
        self.friction, self.chase, self.dev, self.bowl = friction, chase, device, bowl
        self.one_free = one_free        # True: everyone hunts, one player is free
        self.read = read                # "state": positions and motion; "energy": only what the movement gives off
        self.W = (torch.randn(reading_dim, n_players * 3, generator=g) / reading_dim ** 0.5).to(device)
        p = torch.randn(n_games, n_players, 3, generator=g)
        self.pos = (p / p.norm(dim=2, keepdim=True) * torch.rand(n_games, n_players, 1, generator=g) ** (1 / 3)).to(device)
        self.vel = torch.zeros_like(self.pos)
        self.it = torch.randint(n_players, (n_games,), generator=g).to(device)
        self.immune = torch.full((n_games,), -1, device=device)
        self.cool = torch.zeros(n_games, device=device)
        self.rows = torch.arange(n_games, device=device)
        self.tags_total = 0

    def present(self, H):
        """One input per game: the game runs for a while under its push. Returns what the hive reads."""
        return self.play(self.push * torch.tanh(H @ self.W).view(self.G, self.N, 3))

    def play(self, push):
        """The game runs for a while under the given push (games x players x 3).
        The game itself carries on from where it was; only this input's push can be learned through."""
        self.pos, self.vel = self.pos.detach(), self.vel.detach()
        tags = torch.zeros(self.G, self.N, device=self.dev)
        seen = torch.zeros_like(self.pos)
        energy = torch.zeros(self.G, self.N, 4, device=self.dev)
        r = self.rows
        for _ in range(self.T):
            acc = push - self.bowl * self.pos
            if self.chase and self.one_free:
                acc, target = self._all_hunt_one(acc, push)
            elif self.chase:
                hp, hv = self.pos[r, self.it], self.vel[r, self.it]
                heading = self.pos + self.lead * self.vel                       # where everyone is heading
                with torch.no_grad():
                    d = (heading - hp[:, None]).norm(dim=2)
                    d[r, self.it] = float("inf")
                    blocked = self.cool > 0
                    d[r[blocked], self.immune[blocked]] = float("inf")
                    target = d.argmin(1)
                way = heading[r, target] - hp
                away = self.pos - (hp + self.lead * hv)[:, None]               # from where the hunter is heading
                dist = away.norm(dim=2, keepdim=True) + 1e-6
                acc = acc + self.flee * away / dist * torch.exp(-dist / self.fear)
                acc[r, self.it] = push[r, self.it] - self.bowl * hp + self.hunt * way / (way.norm(dim=1, keepdim=True) + 1e-6)
            before = self.vel
            self.vel = self.friction * self.vel + acc
            top = torch.full((self.G, self.N, 1), self.speed, device=self.dev)
            if self.chase and not self.one_free:
                top[r, self.it] = self.hunter_speed
            elif self.chase:
                top[:] = self.hunter_speed
                top[r, self.it] = self.speed * 1.5                           # the free player runs a bit faster
            v = self.vel.norm(dim=2, keepdim=True)
            self.vel = self.vel * torch.clamp(top / (v + 1e-9), max=1.0)
            self.pos = self.pos + self.vel
            rad = self.pos.norm(dim=2, keepdim=True)
            out = rad > 1
            n = self.pos / (rad + 1e-9)
            self.pos = torch.where(out, n, self.pos)                            # the edge of the space
            self.vel = torch.where(out, self.vel - (self.vel * n).sum(2, keepdim=True).clamp(min=0) * n, self.vel)
            if self.chase and self.one_free:
                self._catch_free(tags)
            elif self.chase:
                self.cool = (self.cool - 1).clamp(min=0)
                with torch.no_grad():
                    caught = (self.pos[r, target] - self.pos[r, self.it]).norm(dim=1) < self.catch
                if caught.any():
                    g = r[caught]
                    tags[g, target[g]] += 1
                    self.immune = torch.where(caught, self.it, self.immune)
                    self.cool = torch.where(caught, torch.full_like(self.cool, 5), self.cool)
                    self.it = torch.where(caught, target, self.it)
                    self.tags_total += int(caught.sum())
            seen += self.pos
            if self.read in ("energy", "both"):
                speed = self.vel.norm(dim=2)
                turn = 1 - (self.vel * before).sum(2) / (speed * before.norm(dim=2) + 1e-9)
                energy = energy + torch.stack([speed ** 2, speed, (self.vel - before).pow(2).sum(2), turn], 2)
        if self.read == "energy":
            return torch.cat([energy.flatten(1), tags], 1)
        if self.read == "both":
            return torch.cat([energy.flatten(1), tags, self.pos.flatten(1)], 1)
        return torch.cat([self.pos.flatten(1), (seen / self.T).flatten(1), self.vel.flatten(1), tags], 1)

    def _all_hunt_one(self, acc, push):
        """Everyone hunts the free player (self.it here), aiming where it's heading; it evades them all."""
        r = self.rows
        fp, fv = self.pos[r, self.it], self.vel[r, self.it]
        way = (fp + self.lead * fv)[:, None] - self.pos
        acc = acc + self.hunt * way / (way.norm(dim=2, keepdim=True) + 1e-6)
        away = fp[:, None] - (self.pos + self.lead * self.vel)                  # from where each hunter is heading
        dist = away.norm(dim=2, keepdim=True) + 1e-6
        w = self.flee * away / dist * torch.exp(-dist / self.fear)
        w[r, self.it] = 0
        acc[r, self.it] = push[r, self.it] - self.bowl * fp + w.sum(1)
        return acc, None

    def _catch_free(self, tags):
        """The hunter nearest the free player catches it if close enough, and becomes the free one."""
        r = self.rows
        self.cool = (self.cool - 1).clamp(min=0)
        with torch.no_grad():
            d = (self.pos - self.pos[r, self.it][:, None]).norm(dim=2)
        d[r, self.it] = float("inf")
        blocked = self.cool > 0
        d[r[blocked], self.immune[blocked]] = float("inf")
        near = d.argmin(1)
        caught = d[r, near] < self.catch
        if caught.any():
            g = r[caught]
            tags[g, near[g]] += 1
            self.immune = torch.where(caught, self.it, self.immune)
            self.cool = torch.where(caught, torch.full_like(self.cool, 5), self.cool)
            self.it = torch.where(caught, near, self.it)
            self.tags_total += int(caught.sum())
