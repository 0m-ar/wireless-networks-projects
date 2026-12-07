# Packet-level wireless backhaul simulation (stage 1)

Status: **uncompiled and unvalidated initial implementation**. No numerical ns-3 results yet. The original project and Sionna archive remain unchanged.

## Scope

This is a generic, single-channel 5 GHz 802.11ax ad-hoc IP relay abstraction of a shared wireless backhaul, not a faithful HX510 or IEEE 802.11s implementation. A static host route forces client traffic through the relay; a separate sender injects competing UDP traffic toward the root during the middle third of the run. Distances and rates are experimental settings, not measured device parameters.

## Reproduce on Linux / WSL2

Use a pinned ns-3 release (initial target 3.46). From an already configured ns-3 source tree:

```bash
cp /path/to/wireless-networks-projects/simulation/ns3/backhaul-baseline.cc scratch/
./ns3 build backhaul-baseline
./ns3 run "scratch/backhaul-baseline --distance=9 --offered=50 --competing=0 --run=1"
```

After smoke tests, run from the repository:

```bash
python3 simulation/ns3/run_baseline.py --ns3-root /path/to/ns-3 --out /tmp/backhaul-baseline-v1 --runs 5
```

The matrix requests 3 distances × 3 offered rates × 2 competing rates × 5 repetitions = 90 runs. The script preserves stdout/stderr and FlowMonitor XML separately for each run. Goodput is received UDP payload divided by the active sending interval, including packets delivered during the 5 s drain; report this convention explicitly. IP loss is the transmitted minus received packet count after the drain. Mean one-way delay is not RTT.

## Validation gates before reporting results

1. Build on a pinned ns-3 release and verify version and Wi-Fi configuration.
2. Smoke test low offered rate with no contender. Check nonzero received packets and packet conservation; inspect FlowMonitor timesForwarded and/or PCAP to verify the two-hop route.
3. Verify the contender actually transmits and produces MAC contention; check primary-flow per-phase measurements before drawing conclusions about the dynamic event.
4. Inspect queue and PHY traces; sweep drain duration and validate any residual undelivered packets. Do not infer cause of loss from packet counters alone.
5. Add receiver reports and round-trip probes as actual packets over the reverse network path, not direct simulator-global knowledge. Validate report deadlines, packet IDs, missing reports, stale feedback and time denominators.
6. Port the exact existing fixed, AIMD and goodput-following policies from the original project archive. Validate equivalence on common feedback traces before comparing with any candidate loss/RTT-aware policy.
7. Add independently controlled attenuation, external interference, and competing-traffic scenarios. Use SpectrumWifiPhy if modeling non-Wi-Fi interference, and use a clearly stated wall/propagation model. Sionna is optional for propagation calibration, not required for baseline ns-3 packet simulation.
8. Compare matched random runs, equal traffic and feedback conditions, and report goodput, loss, delay/RTT percentiles, feedback outages, and competing-flow fairness. Keep calibration separate from held-out tests. Do not claim novelty or superiority without literature and empirical support.

References:
- https://www2.nsnam.org/docs/models/html/wifi-user.html
- https://www2.nsnam.org/docs/models/html/wifi-design.html
- https://www2.nsnam.org/docs/models/html/wifi-testing.html
