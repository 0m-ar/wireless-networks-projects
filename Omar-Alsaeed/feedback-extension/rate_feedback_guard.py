"""V5 research extension for the V4 archived wireless-backhaul simulator.

Run from the extracted project root, with src on PYTHONPATH:
  PYTHONPATH=src python /path/to/rate_feedback_guard.py --self-test
  PYTHONPATH=src python /path/to/rate_feedback_guard.py --out data/simulation/feedback-v5
This extension does not change the archived controllers, PHY data or field trials.
"""
import argparse
import itertools
import json
import statistics as st
import unittest
from pathlib import Path

from backhaul_lab.collect import PROJECT_ROOT
from backhaul_lab.rate_control import Observation, gate, meets
from backhaul_lab.rate_experiment import settings, trial, table, dump
from backhaul_lab.rate_study import StudyPolicy, StudySimulator, calibration

# Archived V4 coded-link service proxies (Mbps), not new PHY measurements.
LOS = 40 * 8 * 5 / 6
WALL = {0: 40 * 6 * 5 / 6 * (1 - 4 / 1024), 6: 120.0, 12: 60.0}
SCENARIOS = ("stable", "competition", "missing", "wall-switch", "wall-switch-competition")
POLICIES = ("adaptive", "goodput-following", "guard-floor", "guard-probe")
METRICS = ("verified_wall_mbps", "loss_pct", "phone_p95_ms",
           "event_counted_loss_pct", "event_valid_fraction",
           "event_counter_fraction", "event_counted_received_mbit",
           "counted_wall_mbps", "wall_s", "event_recovery_s",
           "first_use_wall_mbps", "event_rate_median", "event_invalid_actions")


class FeedbackGuard(StudyPolicy):
    """Act on invalid feedback without treating missing counters as measured loss."""
    def __init__(self, name, start, cfg):
        super().__init__("adaptive", start, cfg)
        self.guard_name = name
        self.floor = cfg["rate_floor"] if name == "guard-floor" else min(1.0, cfg["rate_floor"])

    def update(self, obs):
        invalid = gate(obs, self.cfg)
        if invalid:
            self.clean = 0
            self.rate = max(self.floor, self.rate * 0.5)
            return "guard-invalid-cut"
        if not meets(obs, self.cfg):
            self.clean = 0
            self.rate = max(self.floor, self.rate * self.cfg["decrease_factor"])
            return "guard-decrease"
        self.clean += 1
        if self.clean < self.cfg["clean_windows"]:
            return "guard-hold-clean"
        self.clean = 0
        step = self.cfg["increase_mbps"]
        if self.rate < self.cfg["rate_floor"]:
            step = min(step, max(1.0, self.rate * 0.25))
        self.rate = min(self.cfg["rate_ceiling"], self.rate + step)
        return "guard-increase"


def factory(name, start, cfg):
    return FeedbackGuard(name, start, cfg) if name.startswith("guard-") else StudyPolicy(name, start, cfg)


def median_or_none(values):
    return st.median(values) if values else None


def summarize(rows, summary, cfg, cal):
    # The simulation uses a fixed number of bursts, NOT a fixed elapsed duration.
    # Assign event phase by actual burst start, not by array index.
    onset = cfg["windows"] * cfg["slot_s"] / 3
    release = 2 * onset
    event = [r for r in rows if onset <= r["start"] < release]
    counted = [r for r in event if r["packets"] > 0]
    packets = sum(r["packets"] for r in counted)
    all_counted = [r for r in rows if r["packets"] > 0]
    before = [r["goodput_mbps"] for r in rows
              if r["end"] <= onset and not r["invalid"]]
    target = 0.9 * st.median(before) if before else None
    recovery = next((b["end"] - release for a, b in zip(rows, rows[1:])
                     if target is not None and a["start"] >= release
                     and not a["invalid"] and not b["invalid"]
                     and min(a["goodput_mbps"], b["goodput_mbps"]) >= target), None)
    summary.update(
        event_started=len(event),
        event_counted=len(counted),
        event_valid=sum(not r["invalid"] for r in event),
        event_valid_fraction=sum(not r["invalid"] for r in event) / len(event) if event else None,
        event_counter_fraction=len(counted) / len(event) if event else None,
        event_counted_loss_pct=100 * sum(r["lost"] for r in counted) / packets if packets else None,
        event_counted_received_mbit=sum(r["received_bits"] for r in counted) / 1e6,
        counted_wall_mbps=sum(r["received_bits"] for r in all_counted) / 1e6 / summary["wall_s"],
        event_rate_median=median_or_none([r["offered"] for r in event]),
        event_invalid_actions=sum(r["decision"] == "guard-invalid-cut" for r in event),
        event_recovery_s=recovery,
        calibration_status=cal["status"],
        first_use_wall_mbps=summary["verified_wall_mbps"] * summary["wall_s"]
                            / (summary["wall_s"] + cal["probe_wall_s"]),
    )
    # Missing feedback can erase counters entirely. These counted metrics are not ground truth
    # for unobserved packets; do not interpret them without event_counter_fraction.


def campaign(out, seeds, config):
    base = settings(config)
    out.mkdir(parents=True, exist_ok=False)
    manifest = dict(status="running", source="archived V4 PHY service proxies; no new PHY run",
                    los_mbps=LOS, wall_mbps=WALL, seeds=list(seeds), policies=POLICIES,
                    scenarios=SCENARIOS, guard_factor=0.5, probe_floor_mbps=1,
                    limitations=["fluid queue, not 802.11 MAC", "fixed burst count; elapsed times differ",
                                 "simulated counters on invalid timing are diagnostic, not endpoint observations",
                                 "missing counters are excluded, not zero loss",
                                 "guard settings are a preselected candidate, not optimized",
                                 "no new field measurements"])
    dump(out / "manifest.json", manifest)
    results = []
    for margin, scenario, seed in itertools.product(WALL, SCENARIOS, seeds):
        cfg = dict(base, windows=48 if scenario.startswith("wall-switch") else 24)
        cfg["sim"] = dict(base["sim"], base_capacity_mbps=LOS)
        cfg["study"] = dict(margin=0.9, wall_ratio=WALL[margin] / LOS)
        cal = calibration(cfg, scenario, seed)
        for name in POLICIES:
            rows, summary = trial(StudySimulator(cfg, scenario, seed), cfg, name,
                                  cal["rate"], scenario, seed, policy_factory=factory)
            summarize(rows, summary, cfg, cal)
            summary["margin_db"] = margin
            results.append(summary)
    table(out / "trials.csv", results)
    groups = []
    for margin, scenario, name in itertools.product(WALL, SCENARIOS, POLICIES):
        g = [r for r in results if (r["margin_db"], r["scenario"], r["strategy"])
             == (margin, scenario, name)]
        row = dict(margin_db=margin, scenario=scenario, strategy=name, n=len(g))
        for key in METRICS:
            vals = [r[key] for r in g if r[key] is not None]
            row[key + "_median"] = median_or_none(vals)
            row[key + "_n"] = len(vals)
        groups.append(row)
    table(out / "comparison.csv", groups)
    lookup = {(r["margin_db"], r["scenario"], r["seed"], r["strategy"]): r for r in results}
    paired = []
    for margin, scenario, name in itertools.product(WALL, SCENARIOS, POLICIES[1:]):
        row = dict(margin_db=margin, scenario=scenario, strategy=name, baseline="adaptive")
        for key in METRICS:
            vals = []
            for seed in seeds:
                a = lookup[margin, scenario, seed, name][key]
                b = lookup[margin, scenario, seed, "adaptive"][key]
                if a is not None and b is not None:
                    vals.append(a - b)
            row[key + "_paired_delta_median"] = median_or_none(vals)
            row[key + "_n"] = len(vals)
        paired.append(row)
    table(out / "paired.csv", paired)
    manifest.update(status="completed", trials=len(results))
    dump(out / "manifest.json", manifest)


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.cfg = dict(rate_floor=20, rate_ceiling=320, increase_mbps=12,
                        decrease_factor=0.72, clean_windows=2, session_s=4,
                        active_rtt_budget_ms=None, loss_budget_pct=1,
                        min_delivery_ratio=0.95)
        self.bad = Observation(0, 4, 40, error="missing")

    def clean(self, rate):
        return Observation(0, 4, rate, active=4, received_bits=4 * rate * 1e6,
                           packets=100, lost=0, jitter=0, sender_mbps=rate)

    def test_baseline_holds(self):
        p = factory("adaptive", 80, self.cfg)
        p.update(self.bad)
        self.assertEqual(p.rate, 80)

    def test_guard_floor_and_probe(self):
        for name, expected in (("guard-floor", 20), ("guard-probe", 1)):
            p = factory(name, 80, self.cfg)
            for _ in range(10):
                self.assertEqual(p.update(self.bad), "guard-invalid-cut")
            self.assertEqual(p.rate, expected)

    def test_slow_recovery_below_floor(self):
        p = factory("guard-probe", 20, self.cfg)
        for _ in range(5):
            p.update(self.bad)
        self.assertEqual(p.rate, 1)
        p.update(self.clean(1))
        self.assertEqual(p.rate, 1)
        p.update(self.clean(1))
        self.assertEqual(p.rate, 2)

    def test_valid_loss_stays_bounded(self):
        p = factory("guard-probe", 20, self.cfg)
        o = self.clean(20)
        o.lost = 30
        self.assertEqual(p.update(o), "guard-decrease")
        self.assertAlmostEqual(p.rate, 14.4)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--out", type=Path)
    p.add_argument("--seeds", type=int, default=100)
    p.add_argument("--config", type=Path, default=PROJECT_ROOT / "data/simulation/rate-v1/locked.json")
    a = p.parse_args()
    if a.self_test:
        result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(GuardTests))
        raise SystemExit(0 if result.wasSuccessful() else 1)
    if not a.out or a.seeds < 2:
        p.error("--out and at least two seeds required")
    campaign(a.out, range(1001, 1001 + a.seeds), a.config)


if __name__ == "__main__":
    main()
