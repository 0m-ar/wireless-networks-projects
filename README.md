# Adaptive UDP Rate Control over Wireless Mesh Backhaul

Omar Abdallah Mohammad Alsaeed · Wireless Networks · An-Najah National University

A Python controller adjusts the UDP sending rate between iperf3 sessions, using the loss and goodput that the receiver reports. The project tests it on a home mesh and in matched simulations.

## Files

| | |
|---|---|
| Paper | [PDF](Omar%20Abdallah%20Mohammad%20Alsaeed.pdf), [LaTeX sources](Omar-Alsaeed/sources/Overleaf.zip) |
| Presentation | [11 slides](Presentation.pptx) |
| Camera demonstration | [Two-Hop-Cameras.html](Omar-Alsaeed/Two-Hop-Cameras.html). Download it and open it in a browser |
| Code, measurements and results | [Adaptive-UDP-Rate-Control.zip](Adaptive-UDP-Rate-Control.zip) |
| Guide and reproduction steps | [Omar-Alsaeed/README.md](Omar-Alsaeed/README.md) |

## Main findings

- Fixed pacing delivered more data in both eligible home mesh pairs. In one pair, the adaptive rate reduced packet loss from 15.13% to 0.25%.
- In 100 matched simulations with a new 50 Mbps load and four missing receiver reports, temporary backoff reduced median paired loss by 6.55 percentage points, at a goodput cost of 0.44 Mbps.
- The two-hop camera study uses synthetic traffic and a simplified airtime model. It does not measure video quality.

This repository is a fork of the [course repository](https://github.com/AuthorGate/wireless-networks-projects). The branch here shows only this project.
