"""The fluid: the core that decides how the neural network gets steered.

The neural network does the work: it reads the input and gives the answer.
Underneath it runs the fluid, a never-stopping flow of tags across the
network's weights (every player is a weight). One tagger: each instant, the
weight the ground change hits hardest is "it". The tags fly at infinite speed,
so nobody sees who tagged whom; what comes out is where they settle, and that
decides what happens: which weights move, how far, and where new players join.

Unlike live_tag.py, the fluid has memory. It keeps flowing from one instant to
the next, mixing this instant's tags with where the flow already was, fading
with real time. It is never reset.
"""
import math

import torch

import live_tag as lt


class FluidTag(lt.LiveTag):
    def start(self, stream):
        super().start(stream)
        self.fluid = torch.full((self.players,), 1.0 / self.players, device=lt.DEV)
        return self

    def _decide(self, its, dt):
        now = self._cascade(its)                                   # this instant, at infinite speed
        keep = math.exp(-dt / self.memory)
        self.fluid = keep * self.fluid + (1 - keep) * now / now.sum()
        tags = self.fluid / self.fluid.sum() * now.sum() * self.tag_rate * dt
        return torch.poisson(tags.cpu(), generator=self.g).to(lt.DEV)

    def _join(self):
        n = self.players
        super()._join()
        if self.players > n:                                       # a new player steps into the flow
            self.fluid = torch.cat([self.fluid, torch.zeros(self.players - n, device=lt.DEV)])
