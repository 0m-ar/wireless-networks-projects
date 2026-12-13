"""Shared measurement contract, bounded calibration and session-by-session control."""

from dataclasses import asdict, dataclass, field
from math import ceil, isfinite
from statistics import mean
from typing import Protocol


@dataclass
class Observation:
    start: float
    end: float  # receiver feedback available, before inter-session wait
    offered: float
    active: float = 0
    received_bits: float = 0
    packets: int = 0
    lost: int = 0
    jitter: float | None = None
    rtts: dict[str, list[float]] = field(default_factory=dict)
    error: str = ""
    sender_mbps: float | None = None
    endpoint_rtt_uncertain: bool = True

    @property
    def goodput(self):
        return self.received_bits / self.active / 1e6 if self.active else None

    @property
    def loss(self):
        return 100 * self.lost / self.packets if self.packets else None

    def row(self):
        row = asdict(self)
        row.pop("rtts")
        for target in ("main", "satellite", "phone"):
            samples = self.rtts.get(target, [])
            row[target + "_rtt_ms"] = mean(samples) if samples else None
            row[target + "_p95_ms"] = p95(samples)
            row[target + "_samples"] = len(samples)
        row["rtt_quality"] = (
            "sparse concurrent ping"
            if any(row[k + "_samples"] < 5 for k in ("main", "satellite", "phone"))
            else "available"
        )
        return dict(
            row,
            goodput_mbps=self.goodput,
            loss_pct=self.loss,
            session_overhead_s=max(0, self.end - self.start - self.active),
        )


def p95(samples):
    return sorted(samples)[ceil(0.95 * len(samples)) - 1] if samples else None


class Backend(Protocol):
    def measure(self, rate: float) -> Observation: ...
    def now(self) -> float: ...
    def until(self, deadline: float) -> None: ...


def gate(o, cfg):
    if o.error:
        return o.error
    if (
        not all(
            isfinite(v) for v in (o.start, o.end, o.active, o.received_bits, o.offered)
        )
        or o.end <= o.start
        or o.offered <= 0
        or o.received_bits < 0
        or abs(o.active - cfg["session_s"]) > max(0.5, cfg["session_s"] * 0.12)
    ):
        return "invalid timing or bytes"
    if (
        o.packets <= 0
        or not 0 <= o.lost <= o.packets
        or o.jitter is None
        or not isfinite(o.jitter)
        or o.jitter < 0
    ):
        return "invalid receiver counters"
    if (
        o.sender_mbps is None
        or not isfinite(o.sender_mbps)
        or not 0.90 <= o.sender_mbps / o.offered <= 1.10
    ):
        return "sender did not sustain requested rate"
    if cfg["active_rtt_budget_ms"] is not None and len(o.rtts.get("phone", [])) < 5:
        return "insufficient loaded RTT samples"
    return ""


def meets(o, cfg):
    return (
        o.loss <= cfg["loss_budget_pct"]
        and o.goodput >= o.offered * cfg["min_delivery_ratio"]
        and (
            cfg["active_rtt_budget_ms"] is None
            or p95(o.rtts["phone"]) <= cfg["active_rtt_budget_ms"]
        )
    )


def calibrate(probe, cfg):
    """Verify floor, bisect a bounded interval, then confirm the selected rate."""
    low, high = cfg["rate_floor"], cfg["rate_ceiling"]
    trace = []

    def assess(rate):
        for _ in range(2):
            o = probe(rate)
            invalid = gate(o, cfg)
            trace.append(dict(o.row(), invalid=invalid))
            if not invalid:
                return meets(o, cfg)
        return None

    if assess(low) is not True:
        return low, "uncertain: floor unconfirmed", trace
    result = assess(high)
    if result is None:
        return low, "uncertain: missing feedback", trace
    if result:
        low = high
    else:
        for _ in range(cfg["search_steps"]):
            mid = (high + low) / 2
            result = assess(mid)
            if result is None:
                return low, "uncertain: missing feedback", trace
            if result:
                low = mid
            else:
                high = mid
    if assess(low) is not True:
        return cfg["rate_floor"], "uncertain: confirmation disagreed", trace
    return low, "confirmed tested rate", trace


class Policy:
    def __init__(self, name, start, cfg):
        self.name, self.cfg, self.clean = name, cfg, 0
        rates = {
            "adaptive": start,
            "calibrated": start,
            "conservative": start * cfg["conservative_fraction"],
            "tcp-reference": cfg["tcp_reference_mbps"],
            "low-reference": 20,
            "floor-aimd": cfg["rate_floor"],
        }
        self.rate = max(cfg["rate_floor"], min(cfg["rate_ceiling"], rates[name]))

    def update(self, o):
        if gate(o, self.cfg):
            self.clean = 0
            return "hold-invalid"
        if self.name not in ("adaptive", "floor-aimd"):
            return "fixed"
        if not meets(o, self.cfg):
            self.clean = 0
            self.rate = max(
                self.cfg["rate_floor"], self.rate * self.cfg["decrease_factor"]
            )
            return "decrease"
        self.clean += 1
        if self.clean >= self.cfg["clean_windows"]:
            self.clean = 0
            self.rate = min(
                self.cfg["rate_ceiling"], self.rate + self.cfg["increase_mbps"]
            )
            return "increase"
        return "hold-clean"
