# Adaptive UDP Rate Control over Wireless Mesh Backhaul Paths Using iperf3

Omar Abdallah Mohammad Alsaeed · Wireless Networks · An-Najah National University

**Should a UDP sender slow down when receiver reports stop?** In our simulation, backing off helped when new traffic arrived. When the link stayed stable, the same rule cost 8.60 Mbps of delivered data. The project tests both situations and examines where camera uploads lose data on a two-hop mesh.

[Read the paper](Omar%20Abdallah%20Mohammad%20Alsaeed.pdf) · [Download the 10-minute presentation](https://github.com/0m-ar/wireless-networks-projects/raw/main/Presentation.pptx) · [Download the camera demo](https://github.com/0m-ar/wireless-networks-projects/raw/main/two-hop/Two-Hop-Cameras.html) · [Get all experiments](https://github.com/0m-ar/wireless-networks-projects/raw/main/Wireless-Reproduction.zip)

## Try the camera demo

Download [Two-Hop-Cameras.html](two-hop/Two-Hop-Cameras.html) and open it locally in a browser. The Arabic interface reads precomputed results and works offline. No installation or GPU is required.

1. Select **16 cameras**, **Fixed**, backhaul-only calibration and the middle 48 seconds.
2. Change competing traffic from **0** to **100 Mbps**.
3. Compare the shared 5 GHz channel with separate 2.4 GHz access. Median delivery on the shared channel falls from **79.64 to 47.19 Mbps**. Separate 2.4 GHz access stays at **47.59 Mbps**.
4. Switch to AIMD and compare how much data the sender withheld with how much the network dropped.

## What the controller does

A [Python controller](two-hop/src/backhaul_lab/rate_control.py) sets the next [iperf3](https://github.com/esnet/iperf) UDP target using the receiver report. Each burst lasts four seconds in a nominal six-second slot. A valid burst passes when packet loss is at most 1% and active receiver goodput reaches at least 95% of the requested rate.

- **Fixed** keeps the calibrated rate.
- **AIMD** adds 12 Mbps after two consecutive passes and cuts the rate by 20% after a failed valid burst. An invalid report resets the success count and holds the rate.
- **Goodput-following** caps the next rate at 95% of measured receiver goodput after a failed valid burst, within the controller's rate limits.
- **Optional fallback** cuts the rate by 20% after each consecutive pair of invalid reports. It is evaluated separately in the missing-feedback study.

The application controls the sender without modifying iperf3 or the router firmware. Wall-clock goodput includes idle time. The continuous camera workload uses a separate four-second control cycle without idle gaps.

## What the experiments found

### Home mesh

The laptop sent UDP through a TP-Link HX510 mesh to an Android phone. Two trial pairs passed calibration. Two additional attempts failed confirmation.

| Home trial | Fixed goodput | AIMD goodput | Fixed loss | AIMD loss |
| --- | ---: | ---: | ---: | ---: |
| Pair 1 | 100.04 Mbps | 92.05 Mbps | 0.71% | 0.86% |
| Pair 2 | 116.79 Mbps | 101.18 Mbps | 15.13% | 0.25% |

Fixed pacing delivered more data in both pairs. In pair 2, AIMD also reduced phone p95 RTT from 111 to 53 ms. More devices were observed during the second pair, but their traffic was unmeasured. The starting rates differed and the phone association and backhaul band were unverified. These end-to-end results cannot isolate the cause of the difference.

### Calibration and missing feedback

With a persistent 100 Mbps load in the wall scenario, median fixed-rate loss was 0% when the load was present during calibration and 48.34% when it began afterward. The [load timing report](reports/Load-Timing.html) compares matched conditions.

In the [ablation study](reports/Ablation.html), the controller missed four reports. Each row compares fallback with baseline AIMD across 100 matched runs.

| Added load | Median paired loss reduction | Median paired goodput cost |
| --- | ---: | ---: |
| 50 Mbps | 6.55 percentage points | 0.44 Mbps |
| None | 0.52 percentage points | 8.60 Mbps |

With new traffic, fallback reduced loss in all 100 pairs. The 95% bootstrap interval for the median reduction was 6.03–6.73 percentage points. Repeated cuts also slowed recovery after severe impairment. A missing report alone cannot establish congestion.

### Camera access and backhaul

The [single-queue study](reports/Camera-Gateway.html) models aggregate traffic arriving at a gateway. The [two-hop extension](two-hop/README.md) adds a camera access queue before the wireless backhaul. With 24 synthetic sources, fixed pacing, backhaul-only calibration and 100 Mbps of competing traffic, the middle 48 seconds gave the following medians.

| Camera access | Access drops (Mbps) | Relay drops (Mbps) | Delivered (Mbps) |
| --- | ---: | ---: | ---: |
| 2.4 GHz, separate channel | 80.17 | 0.00 | 39.92 |
| 5 GHz, shared channel | 79.84 | 0.00 | 39.92 |
| Ethernet | 0.00 | 18.86 | 101.23 |

The backhaul remained wireless at 5 GHz in all three cases. Without competing traffic, shared 5 GHz delivered 79.84 Mbps while separate 2.4 GHz still delivered 39.92 Mbps. Backhaul demand can therefore cause drops at the first queue when the hops share airtime.

**Model limits.** Sionna RT and Sionna PHY 2.2.1 supply propagation and coded-link estimates. The PHY uses a single stream and 5G NR LDPC as a coding proxy. Python models finite queues and approximates contention and airtime allocation. The simulation omits a full Wi-Fi MAC, retransmissions and video decoding. Its rates cannot establish a router's supported camera count or picture quality.

## Reproduce the two-hop comparison

The [simulation source](two-hop/two_hop.py), [access PHY script](two-hop/access_phy.py), [summary](two-hop/data/two-hop/summary.csv) and [paired intervals](two-hop/data/two-hop/paired.csv) are available directly in the repository. The following PowerShell commands use Python 3.12 and the archived PHY inputs. Run them from the repository root.

```powershell
Set-Location two-hop
py -3.12 -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install numpy==2.5.5
$env:PYTHONPATH = 'src'
& $py -B verify_two.py
& $py -B two_hop.py --out data/replay
& $py -B verify_two.py data/replay
& $py -B two_report.py --data data/replay --output replay.html
Get-FileHash data/replay/summary.csv, data/two-hop/summary.csv
```

Use a new output directory for each run. The verifier checks 151,200 phase rows from 50,400 runs. The simulation checks 324 medians against the earlier camera study. See [technical notes](two-hop/README.md) for fresh GPU runs, assumptions and sensitivity tests.

## Files and study counts

| Resource | Contents |
| --- | --- |
| [Paper](Omar%20Abdallah%20Mohammad%20Alsaeed.pdf) and [Overleaf sources](sources/Overleaf.zip) | Five-page article, figures, methods and comparison tables |
| [Short presentation](Presentation.pptx) | 11 slides with timed Palestinian Arabic speaker notes and the five course questions on slide 2 |
| [Extended presentation](defense/Extended.pptx) and [defense practice](defense/Defense-Practice.html) | 24 slides for reference and 39 Arabic practice questions numbered against the extended deck |
| [Complete reproduction package](Wireless-Reproduction.zip) | Original study, load timing, ablation, both camera studies, figure scripts, article sources and SHA-256 checksums |
| [Original project archive](Adaptive-UDP-Rate-Control.zip) | Initial implementation, home logs and the original 27,000 controller trials |
| [Original presentation generator](sources/Presentation-source.zip) | Historical build materials for the earlier presentation |

The initial 27,000 controller runs, 6,300 load-timing runs, 4,900 ablation runs and 10,800 single-queue camera runs cover four designs. The two-hop extension adds 10,800 primary and 39,600 sensitivity runs **using the previous camera traces and seeds**. These are paired simulations. Do not count the replays, phases or coded words as independent field measurements.

Download HTML files before opening them. GitHub's file viewer displays the source. For the full archive, extract each nested package separately and follow its README. No additional home traffic is needed for offline reproduction.

## Original course submission instructions

To submit your project to this repository, you need to do the following:

1- Fork this Repo: The external user visits this repository on GitHub and clicks the Fork button to create a copy of it under their own account.

2- Upload the File: In their forked version, they click Add file -> Upload files, drop their file in, and commit the changes.

3- Submit a Pull Request (PR): The user clicks the Pull requests tab in the original repository and submits a new PR from their fork.

Note: The format of your project file should be in PDF and name of your submitted file should be containing your full name only.
