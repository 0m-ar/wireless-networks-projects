"""Run, tune and evaluate the same session-based controller on paired traces."""

import argparse
import csv
import itertools
import json
import statistics as st
from dataclasses import replace
from pathlib import Path

from .collect import PROJECT_ROOT
from .rate_control import Policy, calibrate, gate, p95
from .rate_sim import Simulator, FINAL, TUNING

STRATEGIES = (
    "adaptive",
    "calibrated",
    "conservative",
    "tcp-reference",
    "low-reference",
    "floor-aimd",
)
DEFAULT = PROJECT_ROOT / "config/rate-control.json"


def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False), encoding="utf8")


def table(path, rows):
    if not rows:
        return
    with path.open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def settings(file):
    cfg = json.loads(Path(file).read_text(encoding="utf8"))
    if not (
        isinstance(cfg["session_s"], int)
        and 0 < cfg["session_s"] <= cfg["slot_s"]
        and 0 < cfg["rate_floor"] <= cfg["rate_ceiling"]
        and cfg["windows"] >= 3
        and 0 < cfg["min_delivery_ratio"] <= 1
        and 0 <= cfg["loss_budget_pct"] <= 100
        and 0 < cfg["decrease_factor"] < 1
        and cfg["increase_mbps"] > 0
        and cfg["clean_windows"] >= 1
        and 0 < cfg["conservative_fraction"] <= 1
        and 0 < cfg["sim"]["dt_s"] <= cfg["session_s"]
        and cfg["sim"]["buffer_mbit"] >= 0
        and cfg["sim"]["base_capacity_mbps"] > 0
        and cfg["sim"]["setup_s"] >= 0
        and cfg["sim"]["feedback_s"] >= 0
        and cfg["search_steps"] >= 0
    ):
        raise ValueError("Invalid experiment settings")
    return cfg


def burst(backend, rate, cfg):
    t = backend.now()
    obs = backend.measure(rate)
    backend.until(t + cfg["slot_s"])
    return obs


def trial(backend, cfg, strategy, initial, scenario, seed, on_row=None, max_bad=None, policy_factory=Policy):
    policy = policy_factory(strategy, initial, cfg)
    t0 = backend.now()
    rows, pooled_rtt = [], []
    bad = 0
    for i in range(cfg["windows"]):
        obs = burst(backend, policy.rate, cfg)
        obs = replace(obs, start=obs.start - t0, end=obs.end - t0)
        invalid = gate(obs, cfg)
        action = policy.update(obs)
        row = dict(
            scenario=scenario,
            seed=seed,
            strategy=strategy,
            window=i,
            **obs.row(),
            elapsed_s=backend.now() - t0,
            invalid=invalid,
            decision=action,
            next_rate=policy.rate,
        )
        if not invalid:
            pooled_rtt.extend(obs.rtts.get("phone", []))
        rows.append(row)
        if on_row:
            on_row(row)
        bad = bad + 1 if invalid else 0
        if max_bad and bad >= max_bad:
            break
    ok = [r for r in rows if not r["invalid"]]
    wall = rows[-1]["elapsed_s"]
    packets = sum(r["packets"] for r in ok)
    rates = [r["offered"] for r in rows]
    summary = dict(
        scenario=scenario,
        seed=seed,
        strategy=strategy,
        windows=len(rows),
        valid=len(ok),
        wall_s=wall,
        verified_wall_mbps=sum(r["received_bits"] for r in ok) / 1e6 / wall,
        loss_pct=100 * sum(r["lost"] for r in ok) / packets if packets else None,
        phone_rtt_ms=st.mean(pooled_rtt) if pooled_rtt else None,
        phone_p95_ms=p95(pooled_rtt),
        rate_change_mbps=st.mean(abs(b - a) for a, b in zip(rates, rates[1:]))
        if len(rates) > 1
        else 0,
        cut_lag_s=None,
        recovery_lag_s=None,
    )
    # Descriptive event metrics only. Count the first new offered rate after the change,
    # and receipt of two consecutive bursts recovering 90% of pre-event active goodput.
    if scenario in ("step-down", "competition", "missing"):
        drop = cfg["windows"] * cfg["slot_s"] / 3
        release = 2 * drop
        before = [r for r in ok if r["end"] <= drop]
        if before:
            ref_rate = before[-1]["offered"]
            last = release if scenario != "step-down" else wall
            summary["cut_lag_s"] = next(
                (
                    r["start"] - drop
                    for r in rows
                    if drop <= r["start"] < last and r["offered"] < ref_rate
                ),
                None,
            )
            if scenario != "step-down":
                target = 0.9 * st.median(r["goodput_mbps"] for r in before)
                for a, b in zip(rows, rows[1:]):
                    if a["start"] >= release and all(
                        not x["invalid"] and x["goodput_mbps"] >= target for x in (a, b)
                    ):
                        summary["recovery_lag_s"] = b["end"] - release
                        break
    return rows, summary


def simulation(cfg, out):
    calibrations = {}

    def initial(seed):
        if seed not in calibrations:
            engine = Simulator(cfg, "stable", seed)
            rate, status, trace = calibrate(lambda x: burst(engine, x, cfg), cfg)
            calibrations[seed] = dict(
                rate=rate, status=status, probe_wall_s=engine.now(), trace=trace
            )
        return calibrations[seed]["rate"]

    tuning = []
    for step, beta in itertools.product((8, 12, 20), (0.65, 0.8)):
        candidate = dict(cfg, increase_mbps=step, decrease_factor=beta)
        observations = [
            trial(
                Simulator(candidate, s, seed),
                candidate,
                "adaptive",
                initial(seed),
                s,
                seed,
            )[1]
            for s in TUNING
            for seed in (11, 12, 13)
        ]
        tuning.append(
            dict(
                increase_mbps=step,
                decrease_factor=beta,
                goodput=st.mean(x["verified_wall_mbps"] for x in observations),
                loss=st.mean(x["loss_pct"] for x in observations),
            )
        )
    floor = 0.95 * max(x["goodput"] for x in tuning)
    best = min(
        (x for x in tuning if x["goodput"] >= floor),
        key=lambda x: (x["loss"], -x["goodput"]),
    )
    locked = dict(
        cfg,
        increase_mbps=best["increase_mbps"],
        decrease_factor=best["decrease_factor"],
    )
    dump(out / "locked.json", locked)
    table(out / "tuning.csv", tuning)
    rows, summaries = [], []
    for scenario, seed, policy in itertools.product(FINAL, range(101, 106), STRATEGIES):
        win, sm = trial(
            Simulator(locked, scenario, seed),
            locked,
            policy,
            initial(seed),
            scenario,
            seed,
        )
        paid = policy in ("adaptive", "calibrated", "conservative")
        sm["setup_calibration_s"] = calibrations[seed]["probe_wall_s"] if paid else 0
        sm["calibration_status"] = calibrations[seed]["status"] if paid else "not used"
        sm["first_use_wall_mbps"] = (
            sm["verified_wall_mbps"]
            * sm["wall_s"]
            / (sm["wall_s"] + sm["setup_calibration_s"])
        )
        rows.extend(win)
        summaries.append(sm)
    table(out / "windows.csv", rows)
    table(out / "trials.csv", summaries)
    agg = []
    for scenario, policy in itertools.product(FINAL, STRATEGIES):
        group = [
            s
            for s in summaries
            if s["scenario"] == scenario and s["strategy"] == policy
        ]
        record = dict(scenario=scenario, strategy=policy, seeds=len(group))
        for key in (
            "verified_wall_mbps",
            "first_use_wall_mbps",
            "loss_pct",
            "phone_rtt_ms",
            "phone_p95_ms",
            "rate_change_mbps",
            "cut_lag_s",
            "recovery_lag_s",
            "valid",
        ):
            vals = [s[key] for s in group if s[key] is not None]
            record.update(
                {
                    key + suffix: fn(vals) if vals else None
                    for suffix, fn in [
                        ("_median", st.median),
                        ("_min", min),
                        ("_max", max),
                    ]
                }
            )
            record[key + "_n"] = len(vals)
        agg.append(record)
    table(out / "comparison.csv", agg)
    dump(out / "calibration.json", calibrations)
    dump(
        out / "manifest.json",
        dict(
            scenarios=FINAL,
            tune_scenarios=TUNING,
            strategies=STRATEGIES,
            evaluation_seeds=list(range(101, 106)),
            tune_seeds=[11, 12, 13],
            n_trials=len(summaries),
            n_windows=len(rows),
            source="abstract simulation",
        ),
    )
    print(
        "Locked:", best, "Evaluation:", len(summaries), "trials,", len(rows), "windows"
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", type=Path, default=DEFAULT)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    cfg = settings(a.config)
    a.out.mkdir(parents=True, exist_ok=False)
    simulation(cfg, a.out)


if __name__ == "__main__":
    main()
