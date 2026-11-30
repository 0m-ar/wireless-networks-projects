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

`PHY_AWARE` extends my earlier `HYBRID_BASED` policy (root of this repository) with three rules:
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
* At 28 GHz, 50% of the city-centre positions are in outage. Then the WAN becomes the bottleneck, and no offloading policy can make up for the coverage hole.

## 📁 Structure
```
sionna/          Python (Sionna 2.2.0)
  Sionna_MEC_Colab.ipynb   self-contained notebook: upload it to Colab and Run all
  sionna_radio.py          ray tracing + SINR + Sionna SYS -> rate tables (SCENE=munich | najah)
  sionna_phy_bler.py       5G NR PUSCH link-level BLER
  build_najah_scene.py     An-Najah campus scene from OpenStreetMap (osm_najah.json -> najah_scene/)
  plot_radio.py, plot_najah.py, parse_results.py
edgecloudsim/    Java files for src/edu/boun/edgecloudsim/applications/tutorial3/
  SionnaNetworkModel.java, SampleEdgeOrchestrator.java (5 policies incl. PHY_AWARE), SampleScenarioFactory.java
  sionna/rate_table_*.csv  rate tables used by the simulations
  run_job.sh, run_campaign.sh, jobs.txt
report/          IEEE article (PDF) and its LaTeX source (Overleaf)
results/         parsed results (data/ecs_table.txt), campus study (najah/), raw EdgeCloudSim logs (all figures are in report/latex/Figures)
```

## 🛠️ How to run
1. **Radio part:** `pip install sionna==2.2.0 shapely trimesh mapbox_earcut` (Python 3.11+), then from `sionna/`:
   ```
   python sionna_radio.py                                                       # city centre
   python build_najah_scene.py
   SCENE=najah OUT=out_najah REF_RATE=531248044.97 python sionna_radio.py       # An-Najah campus
   python sionna_phy_bler.py && python plot_radio.py
   ```
   A GPU is optional, since ray tracing also runs on the CPU through LLVM. On Windows, use WSL2 or the Colab notebook.
2. **EdgeCloudSim part (JDK 17+):** copy the Java files into `src/edu/boun/edgecloudsim/applications/tutorial3/` of EdgeCloudSim and copy the rate tables to `scripts/tutorial3/sionna/`. Then compile:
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

## 🔗 References
* C. Sonmez, A. Ozgovde, C. Ersoy, "EdgeCloudSim: An environment for performance evaluation of edge computing systems," *Trans. Emerg. Telecommun. Technol.*, 2018. [GitHub](https://github.com/CagataySonmez/EdgeCloudSim)
* J. Hoydis et al., "Sionna RT: Differentiable ray tracing for radio propagation modeling," IEEE Globecom Workshops, 2023. [Sionna](https://github.com/NVlabs/sionna)
* Map data © OpenStreetMap contributors (ODbL).
