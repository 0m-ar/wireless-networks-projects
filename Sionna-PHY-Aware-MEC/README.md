# Sionna-in-the-Loop Edge Computing: PHY-Aware Task Offloading in EdgeCloudSim

**Student:** Abdalrheem Hasan Mohammad Salah  
**Instructor:** Dr. Jehad M. Hamamreh (WISLAB)  
**Institution:** Computer Science Department, An-Najah National University  
**Course:** Wireless Communications / Wireless Networks Projects

## 📌 Idea
EdgeCloudSim decides for every task whether it runs on an edge VM (over the WLAN) or in the cloud (over the WAN). Its WLAN model is an empirical throughput table that only depends on the number of users on an access point. It has no physical layer: no carrier frequency, no path loss, no SINR, no MCS, no BLER. A user behind a building gets the same rate as a user in line of sight.

In this stage of the project I added that physical layer with **NVIDIA Sionna 2.2.0**:

| Step | Tool | Output |
|---|---|---|
| Ray tracing of the site, 14 small cells, 3.5 GHz and 28 GHz | Sionna RT (`RadioMapSolver`) | path gain to every 4 m cell |
| UL/DL SINR with reuse-3 co-channel interference | Python | SINR per user position |
| 5G NR link adaptation (BLER target 0.1) | Sionna SYS (`PHYAbstraction`, `InnerLoopLinkAdaptation`) | MCS, BLER, SE_eff = Qm·R·(1−BLER), radio outage |
| Validation of the abstraction | Sionna PHY (5G NR PUSCH, LDPC, LS estimation, LMMSE) | BLER vs SNR |
| Coupling with EdgeCloudSim | Java `SionnaNetworkModel` | per-device WLAN delay, outage ⇒ failure |
| New orchestrator | Java `PHY_AWARE` | edge / cloud decision that knows the radio link |

`PHY_AWARE` extends my earlier `HYBRID_BASED` policy (policy 4 in `edgecloudsim/SampleEdgeOrchestrator.java`) with three rules:
1. **Radio-outage guard:** a device with no usable link to its AP sends the task to the cloud.
2. **Zero delay is invalid:** in EdgeCloudSim a delay of 0 means the link cannot carry the task. `HYBRID_BASED` scored it as the best path.
3. **WAN admission control:** devices with a good radio link only use the cloud while the WAN offers more than 5 Mbit/s, which keeps the WAN free for devices in outage.

## 🏫 Two sites
* **City centre:** the OpenStreetMap-based Munich scene shipped with Sionna.
* **An-Najah National University, New Campus (Nablus):** built directly from OpenStreetMap (82 buildings, `sionna/build_najah_scene.py`), no Blender needed. Heights are taken from `building:levels` (3.5 m per floor).

## 📊 Key results (EdgeCloudSim, 3 iterations, failed tasks %)

**City centre, 3.5 GHz** (9.8% of positions in radio outage)

| Devices | HYBRID_BASED | NETWORK_BASED | PHY_AWARE |
|---|---|---|---|
| 1200 | 11.32 | 6.04 | **1.18** |
| 1600 | 11.79 | 7.80 | **2.23** |
| 2000 | 10.87 | 8.92 | **6.24** |

**An-Najah campus, 3.5 GHz** (interference-limited: median DL SINR 14.8 dB, 12.8% outage)

| Devices | HYBRID_BASED | NETWORK_BASED | PHY_AWARE |
|---|---|---|---|
| 1200 | 12.60 | 5.96 | **3.24** |
| 1600 | 12.21 | 7.04 | **6.91** |
| 2000 | 12.27 | 9.01 | **8.20** |

* Tasks lost on the radio link drop from about 10–12% (`HYBRID_BASED`) to ≤ 0.11% with `PHY_AWARE`.
* At high load the price is a longer service time, because more tasks stay on the edge.
* On the campus at 1600 devices `PHY_AWARE` practically ties `NETWORK_BASED` (6.91% vs 7.04%).
* At 28 GHz, 50% of the city-centre positions are in outage. Then the WAN becomes the bottleneck and `NETWORK_BASED` (25.0%) beats `PHY_AWARE` (36.3%): no offloading policy can make up for the coverage hole.

## 🔍 Robustness checks (review, November 2026)
Two assumptions shape the main result, so both were tested (city centre, 3.5 GHz, `run_review.sh`;
mean of 2 runs for `NETWORK_BASED` / `PHY_AWARE`, 1 run for `HYBRID_BASED`; failed tasks %):

**1. "No ray-traced path" samples.** `check_rate_tables.py` shows that 453 of the 549 outage samples
(82.5%) of the city-centre 3.5 GHz table have *no path at all* to their AP, at a median distance of only
100 m. `repair_nopath.py` gives these samples the 3GPP TR 38.901 UMi NLOS path loss and the table's own
Sionna SYS mapping, which lowers outage from 9.8% to 2.0% (`*_nopathfix.csv`).

| Devices | HYBRID_BASED | NETWORK_BASED | PHY_AWARE |
|---|---|---|---|
| 1200 | 4.31 | 1.71 | **1.07** |
| 2000 | 4.19 | **3.77** | 4.23 |

**2. Cloud over a separate backhaul.** By default a device in radio outage still reaches the cloud.
With `-Dsionna.cloudViaRadio=true` the cloud path also needs the small-cell link:

| Devices | HYBRID_BASED | NETWORK_BASED | PHY_AWARE |
|---|---|---|---|
| 1200 | 11.60 | 11.40 | 11.83 |
| 2000 | 14.19 | 13.43 | 13.96 |

**What this means.** Most of the large gain of `PHY_AWARE` comes from rescuing outage users through a
second path to the cloud. Without that path all policies converge (the outage users are lost anyway).
With fewer ray-tracing holes `PHY_AWARE` still has the lowest failure rate at 1200 devices
(−37% vs `NETWORK_BASED`, −75% vs `HYBRID_BASED`) and ties at 2000. The radio-outage guard is therefore
most useful when a macro-cell, a second AP or another RAT can take over, which is the natural next step
(multi-connectivity). Raw logs: `results/raw_edgecloudsim_logs_review.zip`; table: `results/data/ecs_table_review.txt`.

Other review notes
* `parse_results.py` now prints 95% confidence intervals; with 3 runs they are about ±0.6–1.2 points
  at 3.5 GHz, so differences below ~1 point (e.g. the campus at 1600 devices) are not significant.
* The SYS abstraction is 1–2 dB optimistic against the Sionna PHY PUSCH curves at low MCS;
  `SINR_OFFSET_DB=1.5 python sionna_radio.py` makes link adaptation conservative.
* Devices stay on their EdgeCloudSim AP (no best-server association or handover), which also raises outage.


## 📁 Structure
```
sionna/          Python (Sionna 2.2.0)
  Sionna_MEC_Colab.ipynb   self-contained notebook: upload it to Colab and Run all
  sionna_radio.py          ray tracing + SINR + Sionna SYS -> rate tables (SCENE=munich | najah)
  sionna_phy_bler.py       5G NR PUSCH link-level BLER
  build_najah_scene.py     An-Najah campus scene from OpenStreetMap (osm_najah.json -> najah_scene/)
  plot_radio.py, plot_najah.py, parse_results.py
  check_rate_tables.py     outage / "no ray-traced path" diagnostics of the rate tables
  repair_nopath.py         3GPP UMi fallback for no-path samples -> rate_table_*_nopathfix.csv
edgecloudsim/    Java files for src/edu/boun/edgecloudsim/applications/tutorial3/
  SionnaNetworkModel.java, SampleEdgeOrchestrator.java (5 policies incl. PHY_AWARE), SampleScenarioFactory.java
  config/                  EdgeCloudSim tutorial-3 configuration used for every run
  sionna/rate_table_*.csv  rate tables used by the simulations (+ *_nopathfix.csv for the review)
  run_job.sh, run_campaign.sh, jobs.txt          main campaign
  run_review.sh, jobs_review.txt                 review ablations (cloud via radio, no-path fix)
report/          IEEE article (PDF) and its LaTeX source (Overleaf)
results/         parsed results (data/ecs_table.txt), campus study (najah/), raw EdgeCloudSim logs (all figures are in report/latex/Figures)
```

## 🛠️ How to run
1. **Radio part:** `pip install -r requirements.txt` (Python 3.11+), then from `sionna/`:
   ```
   python sionna_radio.py                                                       # city centre
   python build_najah_scene.py
   SCENE=najah OUT=out_najah REF_RATE=531248044.97 python sionna_radio.py       # An-Najah campus
   python sionna_phy_bler.py && python plot_radio.py
   ```
   A GPU is optional, since ray tracing also runs on the CPU through LLVM. On Windows, use WSL2 or the Colab notebook.
2. **EdgeCloudSim part (JDK 17+):** tested with EdgeCloudSim commit `83969dd` (Oct 2026). Copy the Java files into `src/edu/boun/edgecloudsim/applications/tutorial3/`, the rate tables to `scripts/tutorial3/sionna/` and `config/*` to `scripts/tutorial3/config/`. Then compile:
   ```
   javac -classpath "lib/*" -d bin $(find src -name '*.java')
   ```
3. In `default_config.properties`, set:
   * `simulation_scenarios`: `SIONNA_FR1`, `SIONNA_FR2`, `SIONNA_NAJAH_FR1`, `SIONNA_NAJAH_FR2` or `DEFAULT_SCENARIO`
   * `orchestrator_policies=RANDOM,NETWORK_BASED,UTILIZATION_BASED,HYBRID_BASED,PHY_AWARE`
4. Run:
   ```
   java -Dsionna.dir=scripts/tutorial3/sionna -cp "bin:lib/*" edu.boun.edgecloudsim.applications.tutorial3.MainApp <config> <edge_devices.xml> <applications.xml> <out_dir> <iteration>
   ```
   On Windows, use `;` instead of `:` in the classpath.
   A whole campaign: `ECS_HOME=$(pwd) sh run_campaign.sh` (jobs in `jobs.txt`, 2 in parallel).
   One 2000-device run takes about 7 minutes on one CPU core.
5. **Switches added in the review** (JVM `-D` options, all off by default):

   | Switch | Effect |
   |---|---|
   | `-Dsionna.cloudViaRadio=true` | cloud traffic also needs the device's small-cell link |
   | `-Dsionna.tableSuffix=_nopathfix` | use the 3GPP-repaired rate tables |
   | `-Dphy.rules=13` | `PHY_AWARE` rule ablation (any subset of 1, 2, 3) |

   `ECS_HOME=$(pwd) sh run_review.sh` reproduces the robustness checks.
6. **Analysis:** `RUNS=<EdgeCloudSim>/runs python sionna/parse_results.py` writes `out/ecs_table.txt`
   (with 95% CIs), `out/ecs_table_review.txt` and the figures in `fig/`;
   `python sionna/check_rate_tables.py` prints the outage diagnostics.

## 🔗 References
* C. Sonmez, A. Ozgovde, C. Ersoy, "EdgeCloudSim: An environment for performance evaluation of edge computing systems," *Trans. Emerg. Telecommun. Technol.*, 2018. [GitHub](https://github.com/CagataySonmez/EdgeCloudSim)
* J. Hoydis et al., "Sionna RT: Differentiable ray tracing for radio propagation modeling," IEEE Globecom Workshops, 2023. [Sionna](https://github.com/NVlabs/sionna)
* Map data © OpenStreetMap contributors (ODbL).
