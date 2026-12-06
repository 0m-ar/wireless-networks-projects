# Adaptive UDP Rate Control over Wireless Mesh Backhaul Paths Using iperf3

Omar Abdallah Mohammad Alsaeed · Wireless Networks · An-Najah National University

The Python controller sets the offered rate for successive iperf3 UDP sessions using receiver feedback. The project evaluates it on a home mesh and in a queue simulation informed by Sionna RT and a coded Sionna PHY proxy.

| Project file | Contents |
| --- | --- |
| [Article](Omar%20Abdallah%20Mohammad%20Alsaeed.pdf) | Four-page scientific report |
| [Presentation](Presentation.pptx) | Editable slides, native PowerPoint animations and Palestinian Arabic speaker notes |
| [Project and experiments](Adaptive-UDP-Rate-Control.zip) | Controller source, study code, raw measurements, modeled results, confidence intervals, figures, logs and reproduction instructions |
| [Overleaf sources](sources/Overleaf.zip) | Main LaTeX file and both figures |
| [Presentation sources](sources/Presentation-source.zip) | Generator, chart data, notes, visual assets and playback verification |

## Results

The coded-link study covers 48 configurations and supplies service estimates to 27,000 controller trials. During a simulated wall switch with competing traffic at a 6 dB SNR penalty, calibrated fixed pacing delivered 132.08 Mbps with 24.72% loss, AIMD delivered 90.60 Mbps with 6.84% loss, and goodput-following delivered 94.96 Mbps with 3.65% loss. At 12 dB, 59 of 100 AIMD trials had no valid feedback during the event. Whole-trial loss over valid reports therefore obscures the severity of this case.

The model uses a flat, single-stream channel and 5G NR LDPC as a coding proxy. Physical end-to-end measurements are reported separately. In one of two eligible home trial pairs, AIMD reduced loss from 15.13% to 0.25%. Fixed pacing delivered higher wall-clock goodput in both pairs.

Inside the project archive, start with `docs/sionna-phy-study-results.md` for the main simulation and `docs/sionna-phy-extension.md` for reproduction. The archive retains the original queue experiments and the earlier service mapping for parameter selection and matched comparisons.

## Original course submission instructions

To submit your project to this repository, you need to do the following:

1- Fork this Repo: The external user visits this repository on GitHub and clicks the Fork button to create a copy of it under their own account.

2- Upload the File: In their forked version, they click Add file -> Upload files, drop their file in, and commit the changes.

3- Submit a Pull Request (PR): The user clicks the Pull requests tab in the original repository and submits a new PR from their fork.

Note: The format of your project file should be in PDF and name of your submitted file should be containing your full name only.
