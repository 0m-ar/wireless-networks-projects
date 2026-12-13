# Where do camera uploads bottleneck?

Offline companion to the wireless backhaul study. Open Two-Hop-Cameras.html in a browser. No live camera, lab router, server or internet connection is required to read the report. The English technical notes below describe the Arabic report. This experiment extends the earlier single-queue camera study. It leaves the original paper and slide deck unchanged.

## Interpretation

The modeled upload travels from the cameras to the satellite, across the wireless mesh to the main unit, then to an unconstrained recorder. This is a synthetic uplink. The home laptop-to-phone experiments ran in a different direction and did not verify the wireless band, topology or this workload.

The following are simulation medians for 24 streams and 100 Mbit/s of backhaul competition during seconds 48 to 96. The fixed sender starts at the original quiet backhaul calibration. Rates are in Mbit/s.

| Camera access | Access overflow | Backhaul overflow | Total loss | Delivered |
|---|---:|---:|---:|---:|
| 2.4 GHz, 20 MHz, separate | 80.17 | 0.00 | 66.72% | 39.92 |
| 5 GHz, 80 MHz, shared | 79.84 | 0.00 | 66.57% | 39.92 |
| Ethernet, 1 Gbit/s | 0.00 | 18.86 | 15.70% | 101.23 |

These similar wireless medians have different explanations. At zero competing load, fixed delivery was 39.92 over dual-band access and 79.84 over shared 5 GHz. External competition removes airtime from both hops on the common channel. A drop in the first queue therefore need not originate from a weak camera radio. Under the 100 Mbit/s load, the paired median difference in delivery for shared 5 GHz minus 2.4 GHz was +0.25 Mbit/s (pointwise 95% percentile interval −0.45 to +0.90). Neither wireless arrangement has a clear delivery advantage in this particular comparison.

Independent 5 GHz access at 80 MHz delivered 101.23 Mbit/s in the same case. The independent 20 MHz comparison produced identical 2.4 and 5 GHz data rates because both clean paths selected the highest mode. Changing access attempt probability from 2% to 8% moved the 2.4 GHz median from 51.12 to 21.86 Mbit/s. Changing the shared-channel access reservation from 40% to 60% moved delivery from 31.94 to 40.49 Mbit/s. These ranges are assumption checks, not confidence intervals. Do not use the results to size a real installation.

At 2.4 GHz, common-start AIMD reduced loss to 6.31% but suppressed 66.04% of source demand and delivered 37.97 Mbit/s. Changing the fixed sender to the path-aware start resulted in zero median loss at 67.91% suppression and 38.75 Mbit/s delivered. Lower loss can accompany fewer delivered bits. No encoder, decoded video, frame quality or playback continuity is modeled.

## Physical layer and queues

* Fresh Sionna RT 2.2.1 direct paths at 2.4 and 5 GHz use identical 5 m geometry, isotropic antennas at 1.5 m and 15 dBm. Path losses were 54.03 and 60.41 dB. The empty-scene coefficients passed an independent free-space check. Camera frequency and width are hypothetical settings.
* Sionna PHY 2.2.1 evaluates 3 frequency/width configurations × 8 modulation and coding choices × 1,024 words of 1,536 coded bits. Seed 13122026. Flat single-stream AWGN, perfect scalar equalization, 7 dB noise figure and 5G NR LDPC as a coding proxy. No extra access SNR penalty. Pick the highest successful service with Wilson upper 95% BLER bound at most 10%. Service equals 0.5 × bandwidth in MHz × modulation bits × code rate × (1 − BLER). The half-bandwidth scale is a modeling assumption separate from the contention model. Clean and low-SNR controls are archived.
* Backhaul reuses the archived wall-0 curve (5 GHz, 80 MHz, 20 dBm, 9 m, 20 cm concrete panel, 199.4140625 Mbit/s). The channel coefficient is reused under reciprocity. The uplink was not measured. Camera access uses 66.67 Mbit/s at 20 MHz and 266.67 at 80 MHz before airtime adjustments. Ethernet is modeled as an uncongested 1,000 Mbit/s ingress.
* Each wireless service has a seed scale uniform on [0.90,1.10] and independent tick multipliers uniform on [0.975,1.025]. The wireless access draws are common to matched alternatives and independent of backhaul. Each source shuffles equal numbers of 3 and 7 Mbit/s two-second blocks. A common cap scales aggregate demand proportionally. All n cameras remain active.
* For n contenders independently attempting in a slot with probability p, P0=(1−p)^n and P1=np(1−p)^(n−1). Access service is multiplied by P1/(1−P0+0.02P0). Empty slots cost 0.02 relative to a successful or collided transmission. These are illustrative contention parameters, with p=0.04 in the main comparison. The ideal controls omit that multiplier. This is a mean airtime approximation with two pooled queues. It does not simulate per-device contention windows, DCF, retransmissions, hidden terminals, capture, cross-band leakage or per-camera fairness.
* The competitor consumes L Mbit/s of instantaneous backhaul B first. Separate radios can use full access A and remaining backhaul B−L simultaneously. On the shared channel the access budget is s×A×(1−L/B), with s=0.50 by default. If actual access flow is z, residual backhaul is B−L−zB/A. Idle access time can go downstream. The reservation is directional and idle downstream time is not reassigned upstream. The separate 5 GHz controls require hypothetical independent radios, not a verified HX510 feature.
* Two 4 Mbit pooled drop-tail queues are updated in 50 ms fluid steps. Departures from the first can enter and leave the second within one step. Background is external backhaul-only traffic. Overflow is counted at the queue where it occurs. This is a throughput model with no measured latency or queueing delay prediction.
* Common initialization keeps the legacy quiet backhaul calibration to isolate the effect of adding access and reproduce the previous control. It can overdrive a slower access hop. The alternative path initialization uses constant per-seed mean services, quiet fresh queues and four bisections over 20 to 320 Mbit/s on 4 s probes. This changes both the path covered and the estimator. Outcomes for initialization=path are a sensitivity analysis. Calibrated is Fixed, adaptive is AIMD. All three policies receive ideal aggregate feedback every four seconds. The simulator knows overflows at both queues. Updates are checked against the original StudyPolicy with equivalent packet rounding.
* Phase metrics use actual departures. Source suppression uses requested data as denominator, access loss uses injected data and backhaul loss uses data transferred to the second queue. Total loss divides combined overflow by injected data in that phase. Do not add stage percentages. Queues carry over. Sent = delivered + access drops + backhaul drops + change in stored data, per trial. Column medians need not obey this identity. Bootstrap contrasts in paired.csv subtract the reference within each seed, then take a median. Intervals use 2,000 resamples of matched seeds. These pointwise intervals exclude uncertainty in geometry, MAC settings and equipment.

## Files and replication

The primary design is common × (dual24, shared5, wired) × 4 counts × 3 loads × 3 policies × 100 matched seeds = 10,800 policy runs. Sensitivity covers eight additional common-start configurations plus three path-aware configurations, giving 39,600 more policy runs. The 100 seeds 4001–4100 reuse the previous camera demand, so do not add these runs to previous studies as independent evidence. Each run has three consecutive phases. The two-hop manifest lists all path codes and parameters. Data files are under data/two-hop. The old camera manifest and summary are audit inputs only.

Use Python 3.12.10 and NumPy 2.5.5 for queue replay from the extracted folder. No GPU is needed for this step. Do not disable assertions.

    $env:PYTHONPATH='src'
    python -B verify_two.py
    python -B two_hop.py --out data/replay
    python -B verify_two.py data/replay
    python -B two_report.py --data data/replay --output replay.html
    Get-FileHash data/replay/summary.csv, data/two-hop/summary.csv
    node check_report.cjs replay.html

Node is only needed for the last optional test. Use a fresh output directory. The original 324 wired medians must match within 0.000001. The HTML narrative is specific to this design.

For a fresh access PHY run use the separate GPU environment specified by requirements-lock.txt, with the PyTorch cu128 wheel and a compatible GPU driver. The archived run used an NVIDIA RTX 3050 Ti Laptop GPU. Run each command in its own process. The access script overrides PHY inputs only within that process.

    $env:PYTHONPATH='src'
    $env:OMP_NUM_THREADS='2'
    python -B access_phy.py --device cuda:0 --out data/new-access
    python -B two_hop.py --access data/new-access --out data/new-queues

The archived backhaul modes and exact RT coefficients are included as fixed inputs. All checks here refer to this design and software environment. Changed PHY modes or assumptions require a new interpretation.
