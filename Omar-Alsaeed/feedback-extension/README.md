# Feedback-aware UDP backhaul controller (V5 candidate)

This is a research extension of PR #39, not a replacement for the submitted archive. The original simulation, coded-link results and field traces are unchanged.

## Research question
Can conservative fallback after invalid receiver feedback reduce modeled event loss and restore valid measurement coverage under severe wireless backhaul contention, without an unacceptable goodput or recovery penalty?

The archived V4 replay reported severe observation censoring at a 12 dB wall penalty plus competition: AIMD held its rate on invalid feedback. The minimum offered rate of 20 Mbps may also exceed the nominal residual service of about 6.67 Mbps. This extension compares:

- Original AIMD (hold-invalid).
- Original goodput-following (hold-invalid).
- Guard-floor: halve rate on invalid feedback; retain the original floor.
- Guard-probe: same invalid-feedback response, temporarily permit a 1 Mbps probe floor and use gradual recovery below the original floor.

The 0.5 emergency factor and 1 Mbps floor are design choices, not empirically optimized. No live-network claim is made. The policy treats invalid feedback as uncertainty, not proof of congestion.

## Run
From the repository root (Linux, WSL or Git Bash with Python 3.10+):

```bash
unzip Adaptive-UDP-Rate-Control.zip -d /tmp/backhaul-v4
cd /tmp/backhaul-v4/wireless-networks-projects
export PYTHONPATH="$PWD/src"
python /path/to/repo/Omar-Alsaeed/feedback-extension/rate_feedback_guard.py --self-test
python /path/to/repo/Omar-Alsaeed/feedback-extension/rate_feedback_guard.py --seeds 2 --out data/simulation/feedback-smoke
python /path/to/repo/Omar-Alsaeed/feedback-extension/rate_feedback_guard.py --seeds 100 --out data/simulation/feedback-v5
```

Replace /path/to/repo with the checked-out repository path. The default locked configuration is taken from the extracted V4 archive. The full campaign is 3 margins x 5 scenarios x 4 policies x 100 paired seeds = 6000 trials. The output directory must be new. The original Sionna PHY service proxies are reused, not regenerated.

## Evaluation and limitations

- Compare verified wall goodput, valid-report packet loss, valid feedback fraction, counted-event packet loss, counter coverage, RTT, elapsed recovery and calibration overhead.
- Count timing-invalid simulated receiver counters for model diagnostics only. If counters are absent, loss is unknown; report counter coverage. Never interpret missing observations as zero loss.
- Use actual burst start times to assign event phases. Like V4, the run uses a fixed burst count, so wall duration can differ by policy; check wall time and event coverage.
- Compare paired seed differences against original AIMD. A full research evaluation should additionally run an equal-elapsed-horizon robustness check, sweep fallback factors and floors on separate training seeds, and add confidence intervals and plots.
- The model is an abstract queue fed by coded-link service proxies, not a full 802.11 MAC or a new test on the HX510.
- No novelty or performance improvement is claimed before experiments are run and inspected.
