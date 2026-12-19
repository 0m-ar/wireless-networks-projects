# Timely UDP Delivery and Recovery in Simulated Two-Hop Wi-Fi 6 Networks

Omar Abdallah Mohammad Alsaeed · Wireless Networks · An-Najah National University

Course instructor: Dr. Jehad M. Hamamreh

**Question.** When a two-hop wireless backhaul slows down, should a UDP sender find the cause before it reduces its rate? And what does the reduction cost after the path recovers?

## Start here

| | |
|---|---|
| Paper | [PDF](Omar%20Abdallah%20Mohammad%20Alsaeed.pdf), [LaTeX source and full supplement](Omar-Alsaeed/wifi6-two-hop/paper/Overleaf.zip) |
| Presentation | [Omar-Alsaeed/wifi6-two-hop/presentation](Omar-Alsaeed/wifi6-two-hop/presentation). Download the folder and open `index.html`. It runs offline in a browser |
| Simulator and controller code | [Omar-Alsaeed/wifi6-two-hop/code](Omar-Alsaeed/wifi6-two-hop/code) |
| Result tables | [Omar-Alsaeed/wifi6-two-hop/data](Omar-Alsaeed/wifi6-two-hop/data) |

## Main findings

All results come from ns-3.46.1 simulations. The five indoor scenes use channels computed with Sionna RT.

1. **A correct diagnosis did not give the best action.** In a known setup, a relay report raised the balanced recall of the cause from 0.775 to 1.000. Acting on it still delivered less data on time than reducing the rate at every alarm.
2. **Repeated control helped during the fault, in every configuration.** Track had a higher mean than the one-time cut D100 in 10 of 10 scene and radio configurations: 2.13 to 4.26 Mbit/s with HE MCS 5, and 0.13 to 1.07 Mbit/s with Minstrel-HT.
3. **Slow recovery removed the gain in 4 of 10.** In scene G7, 77 Mbit gained during the fault became a net loss of 43 Mbit over the whole run.

"On time" means within 100 ms. A fault lasts 36 s and a run lasts 96 s.

**When does Track pay off?** A later estimate from the same tables, for a busy relay at MCS 5: the fault must last about 43 to 46 s in four of five scenes, and about 25 s in the fifth. This extends a 36 s fault by calculation. No longer fault was simulated, and the earlier study V12 gives 34 to 35 s in its own scenes.

## Reproduce

Python 3.10 or newer, standard library only.

Break-even estimate, a few seconds:

    cd Omar-Alsaeed/wifi6-two-hop/analysis
    python -X utf8 breakeven.py

Numbers printed in the paper, after extracting `Omar-Alsaeed/wifi6-two-hop/paper/Overleaf.zip`:

    python -B supplement/check_manuscript.py
    python -B supplement/v13/verify.py

`Omar-Alsaeed/wifi6-two-hop/code` is the frozen V13 package, copied unchanged. Its `execute.sh` contains paths of the original machine, so a new simulation run needs those paths edited and ns-3.46.1 installed. The raw packet counters (192 MB) are not included here.

## Limits

* Simulation only. Nothing here was measured on real routers.
* Five designed scenes and ten paired runs per configuration cannot represent buildings in general.
* Track and D100 differ in the size of the cut and in the recovery. The study cannot separate the two.
* One scene, G11, missed a validation check. The check was relaxed before the evaluation, and the paper also reports results without G11.
* No comparison was made with GCC, SCReAM, NADA or BBR.

## Earlier stage: iperf3 on a home mesh

The project started with a Python controller around iperf3 and two paired tests on a home mesh. The cause of each slowdown stayed hidden there, which led to the simulations above. iperf3 itself was not modified.

* [Earlier five-page paper](https://github.com/0m-ar/wireless-networks-projects/blob/bdf49c62b450594de06a31827916adeff6af0dd2/Omar%20Abdallah%20Mohammad%20Alsaeed.pdf) and [its sources](https://github.com/0m-ar/wireless-networks-projects/blob/bdf49c62b450594de06a31827916adeff6af0dd2/Omar-Alsaeed/sources/Overleaf.zip)
* [Earlier 11-slide presentation](https://github.com/0m-ar/wireless-networks-projects/blob/bdf49c62b450594de06a31827916adeff6af0dd2/Presentation.pptx)
* [Offline camera demonstration](https://github.com/0m-ar/wireless-networks-projects/blob/bdf49c62b450594de06a31827916adeff6af0dd2/Omar-Alsaeed/Two-Hop-Cameras.html), which replays stored results of a simplified model
* [Reproduction archive](https://github.com/0m-ar/wireless-networks-projects/blob/bdf49c62b450594de06a31827916adeff6af0dd2/Adaptive-UDP-Rate-Control.zip). Start with the README.md inside it
