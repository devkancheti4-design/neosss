"""The drone wind tunnel, small (the user's continuous-state test, 2026-10-11).

A drone holds a hover. 12 continuous readings at 100 Hz (dt = 0.01 s): position error x, y, z;
velocity x, y, z; roll, pitch, yaw; roll, pitch, yaw rates. 9 actions, one push at a time: hover,
thrust +/-, roll +/-, pitch +/-, yaw +/-. Wind gusts are an Ornstein-Uhlenbeck process.
  calm       drag 0.3, gusts 0.5 m/s
  crosswind  a steady 3 m/s wind along y, gusts 2.0 m/s, drag 1.0 (a different aerodynamic profile:
             the wind pushes harder and the drone answers its tilt differently)
An episode ends in a crash (|position error| > 2 m on any axis, |roll| or |pitch| > 0.6 rad, |yaw| > 1
rad), or after 1,000 steps (10 s of flight). Reward +1 per step in the air; staying up to the limit is
SUCCESS, a crash is FAILURE. The learner is never told the day.
"""
import numpy as np

D, A = 12, 9
LIM = np.array([2, 2, 2, 3, 3, 3, 0.6, 0.6, 1.0, 4, 4, 4], dtype=np.float32)   # reading scales (crash bounds for p, angles)
DAYS = ("calm", "crosswind", "calm")


class Drone:
    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)
        self.day = "calm"
        self.gust = np.zeros(3)

    def reset(self):
        self.t = 0
        self.p = self.rng.uniform(-0.1, 0.1, 3)
        self.v = np.zeros(3)
        self.ang = self.rng.uniform(-0.05, 0.05, 3)
        self.w = np.zeros(3)
        return self.sense()

    def sense(self):
        return np.concatenate([self.p, self.v, self.ang, self.w]).astype(np.float32)

    def step(self, a):
        """Returns (readings, reward, episode over, end): end is "crash" or None."""
        self.t += 1
        cw = self.day == "crosswind"
        drag, gs = (1.0, 2.0) if cw else (0.3, 0.5)
        wind = np.array([0.0, 3.0 if cw else 0.0, 0.0])
        self.gust += -0.5 * self.gust * 0.01 + gs * np.sqrt(0.01) * self.rng.normal(size=3)
        tau, uz = np.zeros(3), 0.0
        if a in (1, 2):
            uz = 4.0 if a == 1 else -4.0
        elif a >= 3:
            tau[(a - 3) // 2] = 20.0 if a % 2 == 1 else -20.0
        self.w += 0.01 * (tau - 1.0 * self.w + 2.0 * self.rng.normal(size=3))
        self.ang += 0.01 * self.w
        phi, th = self.ang[0], self.ang[1]
        acc = np.array([9.81 * np.sin(th), -9.81 * np.sin(phi), uz]) + drag * (wind + self.gust - self.v)
        self.v += 0.01 * acc
        self.p += 0.01 * self.v
        crash = bool(np.any(np.abs(self.p) > 2) or abs(self.ang[0]) > 0.6 or abs(self.ang[1]) > 0.6 or abs(self.ang[2]) > 1.0)
        return self.sense(), (0.0 if crash else 1.0), crash or self.t >= 1000, ("crash" if crash else None)
