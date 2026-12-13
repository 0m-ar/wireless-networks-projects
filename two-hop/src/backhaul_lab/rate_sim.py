"""Finite drop-tail fluid queue for one controlled flow on a residual-service path."""

import math
import random
from .rate_control import Observation

FINAL = (
    "stable",
    "step-down",
    "recovery",
    "competition",
    "repeated",
    "noisy",
    "missing",
)
TUNING = ("train-step", "train-cycle")


class Simulator:
    def __init__(self, cfg, scenario, seed):
        self.cfg, self.scenario, self.seed = cfg, scenario, seed
        self.t = 0.0
        self.seq = 0
        rng = random.Random(seed)
        self.base = cfg["sim"]["base_capacity_mbps"] * rng.uniform(0.90, 1.10)
        self.horizon = cfg["windows"] * cfg["slot_s"]

    def now(self):
        return self.t

    def until(self, deadline):
        self.t = max(self.t, deadline)

    def conditions(self, t):
        f, s, b = t / self.horizon, self.scenario, self.base
        capacity, cross = b, 0.0
        spec = self.cfg["sim"]
        if s == "step-down" and f >= 1 / 3:
            capacity = b * spec["step_capacity_fraction"]
        if s == "recovery" and f < 1 / 2:
            capacity = b * spec["recovery_initial_fraction"]
        if s in ("competition", "missing") and 1 / 3 <= f < 2 / 3:
            cross = b * spec["competing_fraction"]
        if s == "repeated":
            phases = spec["repeat_capacity_fractions"]
            capacity = b * phases[min(len(phases) - 1, int(f * len(phases)))]
        if s == "train-step" and 0.25 <= f < 0.75:
            cross = b * 0.32
        if s == "train-cycle":
            capacity = b * (0.78 + 0.19 * math.cos(f * 4 * math.pi))
        return capacity, cross

    def measure(self, rate):
        c, s = self.cfg, self.cfg["sim"]
        start, duration, index = self.t, c["session_s"], self.seq
        self.seq += 1
        # Independent streams per wall-time tick or slot: no controller-dependent RNG draws.
        rng = random.Random(1000003 * self.seed + index)
        setup = s["setup_s"] * rng.uniform(0.8, 1.2)
        feedback = s["feedback_s"] * rng.uniform(0.8, 1.2)
        steps = max(1, round(duration / s["dt_s"]))
        dt = duration / steps
        q = dropped = 0.0
        rtts = {"main": [], "satellite": [], "phone": []}
        delays = []
        for i in range(steps):
            t = start + setup + i * dt
            cap, cross = self.conditions(t)
            tick = int(t / s["dt_s"])
            env = random.Random(7919 * self.seed + tick)
            noise = s["capacity_noise_fraction"] * (
                4 if self.scenario == "noisy" else 1
            )
            service = max(0.1, cap * (1 + env.uniform(-noise, noise)) - cross)
            after = max(0.0, q + (rate - service) * dt)
            dropped += max(0.0, after - s["buffer_mbit"])
            q = min(after, s["buffer_mbit"])
            delay = 1000 * q / service
            delays.append(delay)
            if i % max(1, round(0.2 / dt)) == 0:
                sd = s["noise_ms"] * (4 if self.scenario == "noisy" else 1)
                for key, base, share in (
                    ("main", 1.0, 0.0),
                    ("satellite", 4.0, 0.5),
                    ("phone", s["base_rtt_ms"], 1.0),
                ):
                    rtts[key].append(max(0.1, base + share * delay + env.gauss(0, sd)))
        # Drain this finite burst at the current residual service before receiver feedback.
        drain = q / service
        elapsed_rx = duration + drain
        self.t += setup + elapsed_rx + feedback
        bits = rate * duration * 1e6
        pkts = max(1, round(bits / (1200 * 8)))
        lost = min(pkts, round(dropped * 1e6 / (1200 * 8)))
        variation = sum(abs(b - a) for a, b in zip(delays, delays[1:])) / max(
            1, steps - 1
        )
        obs = Observation(
            start,
            self.t,
            rate,
            elapsed_rx,
            bits * (1 - lost / pkts),
            pkts,
            lost,
            variation,
            rtts,
            sender_mbps=rate,
        )
        if self.scenario == "missing" and index % 9 in (2, 3):
            return Observation(
                start, self.t, rate, error="receiver feedback unavailable"
            )
        return obs
