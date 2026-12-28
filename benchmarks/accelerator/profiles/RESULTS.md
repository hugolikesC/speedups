# Saving and reusing whole-job choices

In-process CPython on Darwin arm64. Times are microseconds. A fresh plan binds to existing functions. No interpreter startup, imports, disk access or transfer is included. All four methods return the complete held result.

## One-off setup and profile size

R selects the reference and A selects the accelerator. Fit includes the package's internal calibration. First save is the capture charged once. Save and Load show medians of eight standalone probes. Prepare generates training examples.

| Build | Task | Choices | Bytes | Prepare | Fit | Internal | First save | Save | Load |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | headers | all=R | 111 | 33.291 | 399.416 | 395.000 | 10.791 | 2.938 | 8.479 |
| 3.13.18 | sensor | packet=R, block=A | 137 | 883.250 | 10015.833 | 10012.792 | 6.958 | 2.979 | 6.896 |
| 3.13.18 | pricing | all=A | 113 | 263.875 | 7676.500 | 7671.875 | 8.708 | 2.688 | 6.250 |
| 3.15.3 | headers | all=R | 111 | 34.167 | 390.708 | 385.875 | 10.291 | 2.646 | 6.271 |
| 3.15.3 | sensor | packet=R, block=A | 137 | 800.500 | 9625.542 | 9621.791 | 8.291 | 3.062 | 6.979 |
| 3.15.3 | pricing | all=A | 113 | 238.458 | 6820.542 | 6816.125 | 7.875 | 2.584 | 6.104 |

## Repeating the held mix

One cycle runs each listed job once. First divides reference time by fit, first save and one cycle of Reload. Steady excludes fit and first save. Retune / Reload compares steady calls. Above one favors Reload.

Break-even columns count whole cycles. BE charges Fit and First save against Reference. With prep adds example generation once. Vs retune uses repeated Retune as baseline. Live BE charges only Fit against Reference while keeping the trained plan. Never means no measured positive savings in this mix.

| Build | Task | Jobs | First × | Steady × | Retune / Reload | BE | With prep | Vs retune | Live BE |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | headers | 2 | 0.001 | 0.016 | 42.571 | never | never | 1 | never |
| 3.13.18 | sensor | 4 | 0.290 | 13.987 | 195.803 | 4 | 4 | 1 | 4 |
| 3.13.18 | pricing | 4 | 0.147 | 0.549 | 11.745 | never | never | 1 | never |
| 3.15.3 | headers | 2 | 0.001 | 0.015 | 43.492 | never | never | 1 | never |
| 3.15.3 | sensor | 4 | 0.282 | 14.127 | 196.680 | 4 | 5 | 1 | 4 |
| 3.15.3 | pricing | 4 | 0.145 | 0.511 | 11.066 | never | never | 1 | never |

## Repeating each job alone

Input gives bytes or the watched stream's demand pattern. Live and Reload use the saved choice. Retune A counts fresh accelerated choices in the four scored rounds. BE is the number of independent calls including one initial fit and capture. The last column compares Reload to Reference before rounding.

| Build | Job | Input | Choice | Retune A | Reference | Live | Reload | Retune | Ref / Reload | Retune / Reload | BE | Reload |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | headers 1 | 40 | R | 0/4 | 0.146 | 0.271 | 9.104 | 382.354 | 0.016 | 41.996 | never | loss |
| 3.13.18 | headers 2 | 96 | R | 0/4 | 0.146 | 0.208 | 8.604 | 371.521 | 0.017 | 43.180 | never | loss |
| 3.13.18 | sensor 1 | 32 | R | 0/4 | 4.604 | 4.854 | 25.291 | 10825.500 | 0.182 | 428.029 | never | loss |
| 3.13.18 | sensor 2 | 96 | R | 0/4 | 12.479 | 12.562 | 24.834 | 10233.729 | 0.503 | 412.094 | never | loss |
| 3.13.18 | sensor 3 | 7168 | A | 4/4 | 888.813 | 63.062 | 77.520 | 10263.563 | 11.466 | 132.398 | 13 | win |
| 3.13.18 | sensor 4 | 16384 | A | 4/4 | 2067.126 | 72.855 | 84.916 | 10297.376 | 24.343 | 121.265 | 6 | win |
| 3.13.18 | pricing 1 | repeat | A | 4/4 | 387.709 | 177.750 | 188.479 | 7710.042 | 2.057 | 40.907 | 39 | win |
| 3.13.18 | pricing 2 | repeat | A | 4/4 | 388.063 | 176.750 | 188.728 | 7704.667 | 2.056 | 40.824 | 39 | win |
| 3.13.18 | pricing 3 | turnover | A | 4/4 | 383.271 | 1202.188 | 1216.042 | 8763.667 | 0.315 | 7.207 | never | loss |
| 3.13.18 | pricing 4 | turnover | A | 4/4 | 383.750 | 1208.062 | 1214.417 | 8797.626 | 0.316 | 7.244 | never | loss |
| 3.15.3 | headers 1 | 40 | R | 0/4 | 0.125 | 0.250 | 8.583 | 364.438 | 0.015 | 42.460 | never | loss |
| 3.15.3 | headers 2 | 96 | R | 0/4 | 0.125 | 0.250 | 8.083 | 360.396 | 0.015 | 44.587 | never | loss |
| 3.15.3 | sensor 1 | 32 | R | 0/4 | 4.229 | 4.375 | 16.459 | 9625.542 | 0.257 | 584.837 | never | loss |
| 3.15.3 | sensor 2 | 96 | R | 0/4 | 11.625 | 11.854 | 23.208 | 9626.521 | 0.501 | 414.793 | never | loss |
| 3.15.3 | sensor 3 | 7168 | A | 4/4 | 835.417 | 61.604 | 73.166 | 9652.500 | 11.418 | 131.926 | 13 | win |
| 3.15.3 | sensor 4 | 16384 | A | 4/4 | 1916.729 | 70.396 | 83.103 | 9632.042 | 23.064 | 115.904 | 6 | win |
| 3.15.3 | pricing 1 | repeat | A | 4/4 | 325.938 | 169.521 | 182.104 | 6984.417 | 1.790 | 38.354 | 48 | win |
| 3.15.3 | pricing 2 | repeat | A | 4/4 | 322.938 | 166.542 | 180.208 | 6922.771 | 1.792 | 38.415 | 48 | win |
| 3.15.3 | pricing 3 | turnover | A | 4/4 | 366.687 | 1158.208 | 1169.999 | 7960.771 | 0.313 | 6.804 | never | loss |
| 3.15.3 | pricing 4 | turnover | A | 4/4 | 365.188 | 1155.062 | 1171.147 | 8048.750 | 0.312 | 6.873 | never | loss |

Break-even is a constant-cost projection. Tiny gaps can be noise, particularly if both paths call the reference. A saved choice can age poorly if demand, hardware or implementations change. [Plan](PLAN.md) · [Instructions](README.md)
