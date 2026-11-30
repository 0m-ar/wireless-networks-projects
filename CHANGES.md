# Review changes · November 2026

## Repository
* Root `README.md` is now a short landing page. It no longer duplicates the project README, and it
  points to `HYBRID_BASED` inside `SampleEdgeOrchestrator.java` (the old text said it was "in the root").
* Removed `Abdalrheem Hasan Salah.pdf` (byte-identical to `report/Sionna_PHY_Aware_MEC_Report.pdf`)
  and `Example Article Latex Template.zip` (unused template).
* Added `LICENSE` (GPL-3.0, as EdgeCloudSim), `.gitignore`, `Sionna-PHY-Aware-MEC/requirements.txt`.
* Added `edgecloudsim/config/` (the tutorial-3 configuration used for every run) and pinned the
  EdgeCloudSim commit (`83969dd`) in the README, so the simulations can be reproduced.

## Code
| File | Change |
|---|---|
| `sionna/check_rate_tables.py` | new: outage and "no ray-traced path" diagnostics → `results/data/rate_table_diagnostics.json` |
| `sionna/repair_nopath.py` | new: 3GPP TR 38.901 UMi NLOS fallback for no-path samples → `rate_table_*_nopathfix.csv` |
| `sionna/sionna_radio.py` | `SINR_OFFSET_DB` env var to calibrate the SYS abstraction against the PUSCH curves |
| `sionna/parse_results.py` | run tags from log names, 95% confidence intervals, review table `out/ecs_table_review.txt` |
| `edgecloudsim/SionnaNetworkModel.java` | `-Dsionna.cloudViaRadio=true`: cloud traffic also needs the small-cell link |
| `edgecloudsim/SampleScenarioFactory.java` | `-Dsionna.tableSuffix=…` selects alternative rate tables |
| `edgecloudsim/SampleEdgeOrchestrator.java` | `-Dphy.rules=…` switches the three PHY_AWARE rules on and off |
| `edgecloudsim/run_job.sh` | optional 7th argument (tag) and `EXTRA` JVM options; logs `log_<tag>_…` |
| `edgecloudsim/run_review.sh`, `jobs_review.txt` | new: the robustness campaign |

All defaults reproduce the original results (checked: `PHY_AWARE`, 2000 devices, iteration 1 gives
6.92% failed tasks, inside the published 6.24 ± 1.69%).

## New results (`results/data/ecs_table_review.txt`, logs in `results/raw_edgecloudsim_logs_review.zip`)
City centre, 3.5 GHz, failed tasks %:

| Check | Devices | HYBRID | NETWORK | PHY_AWARE |
|---|---|---|---|---|
| Baseline | 1200 | 11.32 | 6.04 | **1.18** |
|  | 2000 | 10.87 | 8.92 | **6.24** |
| 3GPP fill of no-path cells (outage 9.8% → 2.0%) | 1200 | 4.31 | 1.71 | **1.07** |
|  | 2000 | 4.19 | **3.77** | 4.23 |
| Cloud via small-cell link | 1200 | 11.60 | **11.40** | 11.83 |
|  | 2000 | 14.19 | **13.43** | 13.96 |

Main finding: most of the large `PHY_AWARE` gain comes from steering outage users to a second path
(the unchanged WAN). Without that path all policies converge; with fewer ray-tracing holes `PHY_AWARE`
still wins at 1200 devices and ties at 2000.

## Report (LaTeX)
* New subsection *Robustness Checks* with Table `tab:robust` in `Performance_Analysis.tex`.
* *Limitations* no longer claims that no modelling choice favours a policy; it now names the WAN
  assumption, the fixed AP association and the confidence intervals.
* One sentence added to the abstract and to the conclusions.
* The PDF has **not** been rebuilt here (the IEEEtran class was not available): recompile on Overleaf.

## Still open
* Best-server association / handover in the rate tables (needs a new Sionna RT run).
* More iterations (≥ 10) for tighter confidence intervals; one 2000-device run takes ~7 min per core.
* Re-run Sionna RT with more rays or diffuse reflection to check whether the no-path cells disappear.
