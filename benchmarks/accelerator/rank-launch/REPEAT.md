# Can lighter Python startup close the gap?

[Plan](REPEAT-PLAN.md) · [Schedule](repeat-jobs.json) · [3.13 observations](repeat313.json) · [3.15 observations](repeat315.json) · [Original results](RESULTS.md)

**Sortfile met the combined target.** Both builds had to reach 1.50× over the fastest fixed Python control and 1.10× over EagerCLI.

File runs the original script. LeanFile uses the same compiled extension with a short inline command and skips site initialization. Inline runs Python grouping without site initialization. EagerCLI and Sortfile share one executable per build. Only Sortfile can defer folding labels within that executable.

All 1,500 primary launches and 40 diagnostics returned the exact bytes. The timer covers process creation through output collection and exit. Totals sum 15 medians of ten launches apiece. No observations were removed. Installation and compilation were separate. These are repeated synthetic workloads on one Mac with warm files.

## CPython 3.13.18

The fastest fixed Python method was **LeanFile**. Its sum was **2.6986×** the Sortfile sum. EagerCLI took **1.1413×** the Sortfile sum. The parent recorded a nice value of 12.

| Method | All files, ms | Full requests, ms | Prefixes, ms |
| --- | ---: | ---: | ---: |
| File | 655.26510 | 291.22121 | 364.04390 |
| LeanFile | 633.90048 | 291.08452 | 342.81596 |
| Inline | 764.01102 | 362.17469 | 401.83633 |
| Sortfile | 234.90204 | 117.51223 | 117.38981 |
| EagerCLI | 268.10231 | 120.60156 | 147.50075 |

Each ratio divides the control sum by the contender sum. Values above one favor the contender. Counts compare the 15 file medians.

| Control | Contender | Ratio | Wins / ties / losses | Weakest file |
| --- | --- | ---: | ---: | ---: |
| File | LeanFile | 1.0337× | 12 / 0 / 3 | DN, 0.9465× |
| File | Sortfile | 2.7895× | 15 / 0 / 0 | DJ, 2.3612× |
| LeanFile | Sortfile | 2.6986× | 15 / 0 / 0 | DJ, 2.2266× |
| Inline | Sortfile | 3.2525× | 15 / 0 / 0 | DF, 2.7190× |
| EagerCLI | Sortfile | 1.1413× | 13 / 0 / 2 | DJ, 0.9336× |

### Median milliseconds per file

| Job | File | LeanFile | Inline | Sortfile | EagerCLI |
| --- | ---: | ---: | ---: | ---: | ---: |
| [DO](inputs/DO.json) | 37.70919 | 35.89194 | 41.63227 | 11.28625 | 15.52523 |
| [DN](inputs/DN.json) | 41.80471 | 44.16942 | 59.38231 | 16.64346 | 19.29435 |
| [DM](inputs/DM.json) | 49.70854 | 48.40383 | 54.83423 | 16.62683 | 18.91492 |
| [DL](inputs/DL.json) | 39.41579 | 36.24148 | 46.52754 | 12.93225 | 15.24806 |
| [DK](inputs/DK.json) | 40.50517 | 35.82325 | 41.24190 | 12.85613 | 17.17758 |
| [DJ](inputs/DJ.json) | 49.36213 | 46.54973 | 57.31460 | 20.90588 | 19.51704 |
| [DI](inputs/DI.json) | 40.00800 | 36.85710 | 44.84254 | 12.29677 | 15.94617 |
| [DH](inputs/DH.json) | 38.17435 | 35.92171 | 39.94825 | 13.18300 | 17.34729 |
| [DG](inputs/DG.json) | 55.67000 | 54.63721 | 61.31006 | 20.68110 | 20.67073 |
| [DF](inputs/DF.json) | 52.98602 | 54.72369 | 59.78873 | 21.98960 | 22.04731 |
| [DE](inputs/DE.json) | 39.65279 | 38.00925 | 44.55550 | 12.87796 | 14.84415 |
| [DD](inputs/DD.json) | 38.62733 | 38.57233 | 47.66642 | 12.83567 | 16.28550 |
| [DC](inputs/DC.json) | 40.24273 | 37.09506 | 40.58769 | 12.49496 | 16.21185 |
| [DB](inputs/DB.json) | 49.03333 | 48.24538 | 64.28527 | 19.69667 | 20.49298 |
| [DA](inputs/DA.json) | 42.36502 | 42.75910 | 60.09371 | 17.59552 | 18.57915 |

In separate launches, isolated Python executing only `pass` took 31.95833 ms and Sortfile reading an empty file took 8.48658 ms by median. They do different work. Neither time enters the results above.

## CPython 3.15.3

The fastest fixed Python method was **LeanFile**. Its sum was **2.4443×** the Sortfile sum. EagerCLI took **1.1567×** the Sortfile sum. The parent recorded a nice value of 12.

| Method | All files, ms | Full requests, ms | Prefixes, ms |
| --- | ---: | ---: | ---: |
| File | 631.69408 | 281.53719 | 350.15689 |
| LeanFile | 601.26352 | 275.23973 | 326.02379 |
| Inline | 739.05829 | 344.57165 | 394.48664 |
| Sortfile | 245.98800 | 121.73206 | 124.25594 |
| EagerCLI | 284.52958 | 126.70294 | 157.82665 |

Each ratio divides the control sum by the contender sum. Values above one favor the contender. Counts compare the 15 file medians.

| Control | Contender | Ratio | Wins / ties / losses | Weakest file |
| --- | --- | ---: | ---: | ---: |
| File | LeanFile | 1.0506× | 13 / 0 / 2 | DF, 0.9137× |
| File | Sortfile | 2.5680× | 15 / 0 / 0 | DB, 2.1611× |
| LeanFile | Sortfile | 2.4443× | 15 / 0 / 0 | DJ, 2.1760× |
| Inline | Sortfile | 3.0044× | 15 / 0 / 0 | DG, 2.4493× |
| EagerCLI | Sortfile | 1.1567× | 12 / 0 / 3 | DB, 0.9886× |

### Median milliseconds per file

| Job | File | LeanFile | Inline | Sortfile | EagerCLI |
| --- | ---: | ---: | ---: | ---: | ---: |
| [DO](inputs/DO.json) | 38.85212 | 34.83900 | 41.65700 | 14.05781 | 17.30033 |
| [DN](inputs/DN.json) | 41.99771 | 39.16623 | 56.31092 | 17.66031 | 20.92148 |
| [DM](inputs/DM.json) | 50.15075 | 46.26833 | 52.48906 | 18.11581 | 19.93881 |
| [DL](inputs/DL.json) | 37.98594 | 37.82612 | 44.44675 | 13.42575 | 15.87154 |
| [DK](inputs/DK.json) | 36.67223 | 33.86506 | 41.61577 | 13.66396 | 18.43271 |
| [DJ](inputs/DJ.json) | 50.92273 | 45.56104 | 56.80558 | 20.93802 | 20.70502 |
| [DI](inputs/DI.json) | 38.49969 | 36.43627 | 43.57465 | 12.33646 | 17.00002 |
| [DH](inputs/DH.json) | 35.79085 | 31.05288 | 39.57904 | 13.43498 | 18.66779 |
| [DG](inputs/DG.json) | 54.92204 | 52.29892 | 57.48094 | 23.46854 | 23.38658 |
| [DF](inputs/DF.json) | 46.52275 | 50.91781 | 54.87615 | 20.17442 | 20.32258 |
| [DE](inputs/DE.json) | 37.47869 | 36.80029 | 45.37606 | 13.72969 | 16.80281 |
| [DD](inputs/DD.json) | 38.23600 | 34.47219 | 45.91160 | 12.08796 | 16.55204 |
| [DC](inputs/DC.json) | 36.49063 | 34.46365 | 39.83671 | 13.40352 | 17.26058 |
| [DB](inputs/DB.json) | 46.75546 | 47.09844 | 60.47385 | 21.63535 | 21.38887 |
| [DA](inputs/DA.json) | 40.41650 | 40.19729 | 58.62421 | 17.85542 | 19.97840 |

In separate launches, isolated Python executing only `pass` took 27.76544 ms and Sortfile reading an empty file took 7.74879 ms by median. They do different work. Neither time enters the results above.
