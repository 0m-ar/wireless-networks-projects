# Adaptive UDP Rate Control over Wireless Mesh Backhaul Paths Using iperf3

Omar Abdallah Mohammad Alsaeed · Wireless Networks · An-Najah National University

## Submission

- [Five-page paper](../Omar%20Abdallah%20Mohammad%20Alsaeed.pdf) and [LaTeX sources](sources/Overleaf.zip)
- [11-slide presentation](../Presentation.pptx) with timed Palestinian Arabic notes
- [Offline camera demonstration](Two-Hop-Cameras.html) with results from matched simulations
- [Complete reproduction archive](../Adaptive-UDP-Rate-Control.zip) with the controller, original measurements, simulation code, results and checksums

## Demonstration

Download the HTML file and open it locally. Choose 16 cameras, Fixed pacing, backhaul-only calibration and the middle 48 seconds. Increase competing traffic from 0 to 100 Mbps. Median delivery on the shared 5 GHz channel falls from 79.64 to 47.19 Mbps. Separate 2.4 GHz access stays at 47.59 Mbps in this model.

The demo replays stored results. Sionna RT and PHY estimate link service. Python models contention, airtime and queue overflow. The experiment represents synthetic camera traffic and does not measure decoded video quality.

## Reproduction

Extract the main ZIP and start with its README.md. The nested original-study.zip includes the original controller and two eligible home trial pairs. The additional archives cover load timing, feedback ablation, continuous camera traffic and the two-hop comparison. Each includes its own run instructions.

For the two-hop replay, extract Two-Hop-Reproduction.zip in a separate directory and run these commands from that directory with Python 3.12 and NumPy 2.5.5 in PowerShell.

```powershell
$env:PYTHONPATH = 'src'
python -B verify_two.py
python -B two_hop.py --out data/replay
python -B verify_two.py data/replay
python -B two_report.py --data data/replay --output replay.html
```

Choose a fresh output directory for each run. These steps use archived link curves and require no new field measurements. The [project repository](https://github.com/0m-ar/wireless-networks-projects/tree/11c981b935d7a789e27923a58128107fdc667183) also provides browsable code and an extended presentation. The generator in sources/Presentation-source.zip documents the earlier deck. Use Presentation.pptx for the current defense.
