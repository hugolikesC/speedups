# One accelerator on complete online streams

**99 of 99** assigned applications have matching complete evidence. Against the fastest alternative, **0** pass the Robust gate and **0** also pass the Large gate on both builds.

Direct recomputes each answer. Frame shares equal items in one frame. Across has an unbounded per-stream cache and a reverse index for field changes. Special is each application's own implementation. Integrated uses the same automatic accelerator recipe throughout. General takes the fastest median of Direct, Frame and Across. Best also includes Special. Both use hindsight independently for each stream.

Ratios divide the control median by Integrated. Above 1 favors Integrated. Each call starts with the full immutable input and includes setup, all frames and immediate release. Each median uses ten balanced calls after warmup. Times sum matched medians. Sum × divides those sums. GM weights streams equally. W/T/L counts Integrated wins, ties and losses before rounding. N counts streams on that build.

## Repeated wins

Ordinary requires a strict win on both ordinary seeds and both builds. Robust adds an adverse floor of 0.5× on each job. Large adds an ordinary two-seed geometric mean of at least 2× on each build. Strict requires wins on all eight jobs. Counts overlap. Each column uses the same complete applications.

| Control | Complete | Ordinary | Robust | Large | Strict |
| --- | --- | --- | --- | --- | --- |
| Direct | 99 | 52 | 39 | 15 | 4 |
| Frame | 99 | 40 | 32 | 5 | 0 |
| Across | 99 | 7 | 7 | 1 | 7 |
| Special | 99 | 0 | 0 | 0 | 0 |
| General | 99 | 0 | 0 | 0 | 0 |
| Best | 99 | 0 | 0 | 0 | 0 |

## Ordinary streams

| Build | Control | N | Control ms | Integrated ms | Sum × | GM × | Min × | Max × | W/T/L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13 | Direct | 198 | 568.991 | 500.742 | 1.136 | 1.224 | 0.289 | 6.828 | 107/0/91 |
| 3.13 | Frame | 198 | 460.959 | 500.742 | 0.921 | 0.960 | 0.311 | 5.832 | 85/0/113 |
| 3.13 | Across | 198 | 329.368 | 500.742 | 0.658 | 0.482 | 0.280 | 2.022 | 14/0/184 |
| 3.13 | Special | 198 | 74.233 | 500.742 | 0.148 | 0.130 | 0.019 | 0.859 | 0/0/198 |
| 3.13 | General | 198 | 246.465 | 500.742 | 0.492 | 0.446 | 0.280 | 0.951 | 0/0/198 |
| 3.13 | Best | 198 | 73.544 | 500.742 | 0.147 | 0.129 | 0.019 | 0.485 | 0/0/198 |
| 3.15 | Direct | 198 | 559.386 | 513.401 | 1.090 | 1.160 | 0.285 | 5.356 | 107/0/91 |
| 3.15 | Frame | 198 | 454.493 | 513.401 | 0.885 | 0.926 | 0.298 | 5.163 | 83/0/115 |
| 3.15 | Across | 198 | 339.100 | 513.401 | 0.660 | 0.488 | 0.279 | 2.154 | 15/0/183 |
| 3.15 | Special | 198 | 72.425 | 513.401 | 0.141 | 0.124 | 0.017 | 0.852 | 0/0/198 |
| 3.15 | General | 198 | 249.550 | 513.401 | 0.486 | 0.449 | 0.279 | 1.037 | 1/0/197 |
| 3.15 | Best | 198 | 71.695 | 513.401 | 0.140 | 0.123 | 0.017 | 0.456 | 0/0/198 |

| Build | Family | Control | N | Control ms | Integrated ms | Sum × | GM × | Min × | Max × | W/T/L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13 | PLAIN | General | 66 | 43.013 | 101.917 | 0.422 | 0.393 | 0.280 | 0.617 | 0/0/66 |
| 3.13 | PLAIN | Best | 66 | 23.811 | 101.917 | 0.234 | 0.194 | 0.034 | 0.485 | 0/0/66 |
| 3.13 | WATCH | General | 66 | 103.358 | 205.373 | 0.503 | 0.447 | 0.289 | 0.861 | 0/0/66 |
| 3.13 | WATCH | Best | 66 | 27.245 | 205.373 | 0.133 | 0.101 | 0.028 | 0.434 | 0/0/66 |
| 3.13 | RANK | General | 66 | 100.094 | 193.452 | 0.517 | 0.507 | 0.342 | 0.951 | 0/0/66 |
| 3.13 | RANK | Best | 66 | 22.489 | 193.452 | 0.116 | 0.109 | 0.019 | 0.416 | 0/0/66 |
| 3.15 | PLAIN | General | 66 | 42.612 | 102.770 | 0.415 | 0.391 | 0.279 | 0.605 | 0/0/66 |
| 3.15 | PLAIN | Best | 66 | 24.005 | 102.770 | 0.234 | 0.191 | 0.029 | 0.456 | 0/0/66 |
| 3.15 | WATCH | General | 66 | 105.286 | 213.995 | 0.492 | 0.451 | 0.285 | 0.860 | 0/0/66 |
| 3.15 | WATCH | Best | 66 | 26.488 | 213.995 | 0.124 | 0.096 | 0.025 | 0.449 | 0/0/66 |
| 3.15 | RANK | General | 66 | 101.652 | 196.636 | 0.517 | 0.512 | 0.317 | 1.037 | 1/0/65 |
| 3.15 | RANK | Best | 66 | 21.203 | 196.636 | 0.108 | 0.102 | 0.017 | 0.387 | 0/0/66 |

## Adverse streams

| Build | Control | N | Control ms | Integrated ms | Sum × | GM × | Min × | Max × | W/T/L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13 | Direct | 198 | 553.479 | 809.659 | 0.684 | 0.642 | 0.222 | 1.691 | 9/0/189 |
| 3.13 | Frame | 198 | 551.501 | 809.659 | 0.681 | 0.637 | 0.266 | 0.964 | 0/0/198 |
| 3.13 | Across | 198 | 810.845 | 809.659 | 1.001 | 0.877 | 0.241 | 2.157 | 91/0/107 |
| 3.13 | Special | 198 | 203.334 | 809.659 | 0.251 | 0.189 | 0.014 | 0.737 | 0/0/198 |
| 3.13 | General | 198 | 512.435 | 809.659 | 0.633 | 0.578 | 0.222 | 0.906 | 0/0/198 |
| 3.13 | Best | 198 | 202.973 | 809.659 | 0.251 | 0.188 | 0.014 | 0.721 | 0/0/198 |
| 3.15 | Direct | 198 | 536.093 | 797.761 | 0.672 | 0.633 | 0.197 | 1.702 | 8/0/190 |
| 3.15 | Frame | 198 | 536.711 | 797.761 | 0.673 | 0.636 | 0.255 | 0.956 | 0/0/198 |
| 3.15 | Across | 198 | 822.916 | 797.761 | 1.032 | 0.902 | 0.236 | 2.322 | 94/0/104 |
| 3.15 | Special | 198 | 193.666 | 797.761 | 0.243 | 0.185 | 0.013 | 0.722 | 0/0/198 |
| 3.15 | General | 198 | 496.028 | 797.761 | 0.622 | 0.574 | 0.197 | 0.898 | 0/0/198 |
| 3.15 | Best | 198 | 193.530 | 797.761 | 0.243 | 0.185 | 0.013 | 0.698 | 0/0/198 |

| Build | Family | Control | N | Control ms | Integrated ms | Sum × | GM × | Min × | Max × | W/T/L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13 | PLAIN | General | 66 | 153.547 | 266.687 | 0.576 | 0.493 | 0.222 | 0.870 | 0/0/66 |
| 3.13 | PLAIN | Best | 66 | 71.841 | 266.687 | 0.269 | 0.155 | 0.014 | 0.721 | 0/0/66 |
| 3.13 | WATCH | General | 66 | 208.370 | 329.149 | 0.633 | 0.588 | 0.246 | 0.906 | 0/0/66 |
| 3.13 | WATCH | Best | 66 | 72.714 | 329.149 | 0.221 | 0.182 | 0.041 | 0.647 | 0/0/66 |
| 3.13 | RANK | General | 66 | 150.519 | 213.823 | 0.704 | 0.669 | 0.353 | 0.890 | 0/0/66 |
| 3.13 | RANK | Best | 66 | 58.417 | 213.823 | 0.273 | 0.238 | 0.049 | 0.697 | 0/0/66 |
| 3.15 | PLAIN | General | 66 | 137.428 | 250.501 | 0.549 | 0.477 | 0.197 | 0.832 | 0/0/66 |
| 3.15 | PLAIN | Best | 66 | 69.108 | 250.501 | 0.276 | 0.159 | 0.013 | 0.698 | 0/0/66 |
| 3.15 | WATCH | General | 66 | 208.779 | 334.906 | 0.623 | 0.586 | 0.246 | 0.877 | 0/0/66 |
| 3.15 | WATCH | Best | 66 | 68.722 | 334.906 | 0.205 | 0.174 | 0.040 | 0.541 | 0/0/66 |
| 3.15 | RANK | General | 66 | 149.821 | 212.355 | 0.706 | 0.675 | 0.368 | 0.898 | 0/0/66 |
| 3.15 | RANK | Best | 66 | 55.700 | 212.355 | 0.262 | 0.230 | 0.048 | 0.687 | 0/0/66 |

## Which alternative set the baseline?

Count each source of the Best comparison, resolving ties by column order. The final columns identify the smallest Best ratio in each row.

| Build | Traffic | Direct | Frame | Across | Special | Lowest job | Control |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13 | ordinary | 0 | 0 | 3 | 195 | AJ/86710781 | Special |
| 3.13 | adverse | 3 | 0 | 0 | 195 | BF/86710781 | Special |
| 3.15 | ordinary | 0 | 0 | 3 | 195 | AJ/86710781 | Special |
| 3.15 | adverse | 1 | 0 | 0 | 197 | BF/15552943 | Special |

## Work outside the timer

A separate pass counted score and post calls. Work matched across builds and appears once per input. The direct method calls each stage once per requested position. Frame calls each stage once per distinct item in the frame. The last four columns separate the two stages for Across and Integrated. The application specialist has no callback requirement. Counts exclude cache operations, ordering and output work.

| Family | Traffic | Jobs | Direct each | Frame each | Across score | Across post | Integrated score | Integrated post |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PLAIN | ordinary | 66 | 347477 | 268051 | 72402 | 22069 | 73337 | 54026 |
| PLAIN | adverse | 66 | 341846 | 333681 | 314337 | 92994 | 323582 | 297305 |
| WATCH | ordinary | 66 | 354601 | 228774 | 97210 | 19959 | 98868 | 58651 |
| WATCH | adverse | 66 | 345439 | 298112 | 277882 | 55556 | 302829 | 274666 |
| RANK | ordinary | 66 | 364842 | 245989 | 90780 | 26415 | 97914 | 61491 |
| RANK | adverse | 66 | 338517 | 258884 | 246605 | 43563 | 264716 | 257170 |

Integrated strategy counts use one observation after each frame.

| Family | Traffic | Frames | direct | reuse | replay | patch | batch |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PLAIN | ordinary | 2003 | 255 | 1678 | 70 | 0 | 0 |
| PLAIN | adverse | 1956 | 1689 | 267 | 0 | 0 | 0 |
| WATCH | ordinary | 2156 | 194 | 1394 | 111 | 411 | 46 |
| WATCH | adverse | 2108 | 1385 | 433 | 0 | 0 | 290 |
| RANK | ordinary | 2122 | 288 | 1075 | 167 | 592 | 0 |
| RANK | adverse | 2023 | 1184 | 166 | 0 | 0 | 673 |

## Complete applications

The first three ratio columns show the lower ordinary geometric mean across builds for each comparator. Remaining minima use Best across both seeds and builds. Order is descending by the weaker ordinary Best product, then the worst adverse ratio and original assignment order. A Large application may also be Strict.

| Slot | Family | Application | Gate | Direct × | General × | Best × | Ord min × | Adv min × |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [J](J/workload.py) | PLAIN | Package label layouts and sheet withdrawals | — | 1.4062 | 0.4622 | 0.4545 | 0.4530 | 0.6220 |
| [G](G/workload.py) | PLAIN | Photo caption pagination | — | 5.1475 | 0.4742 | 0.4494 | 0.4458 | 0.6792 |
| [Q](Q/workload.py) | WATCH | Warehouse cart travel and three picks | — | 0.8553 | 0.8536 | 0.4334 | 0.4322 | 0.4495 |
| [AN](AN/workload.py) | PLAIN | Source index block requests | — | 1.7956 | 0.4083 | 0.3920 | 0.3906 | 0.3327 |
| [CG](CG/workload.py) | PLAIN | Community hall room offers | — | 3.0038 | 0.3724 | 0.3724 | 0.3628 | 0.4353 |
| [BE](BE/workload.py) | RANK | Carton label wrap proofs | — | 2.2465 | 0.4858 | 0.3691 | 0.3585 | 0.4990 |
| [AH](AH/workload.py) | PLAIN | Freight platform offers | — | 2.4366 | 0.4142 | 0.3683 | 0.3578 | 0.4491 |
| [AZ](AZ/workload.py) | PLAIN | Conveyor bin packing previews | — | 2.5718 | 0.4105 | 0.3566 | 0.3546 | 0.3422 |
| [X](X/workload.py) | RANK | Community hall room changeover review | — | 1.2513 | 0.4654 | 0.3215 | 0.3104 | 0.6731 |
| [AE](AE/workload.py) | PLAIN | Brush impact overlay on masked canvas layers | — | 0.7638 | 0.4925 | 0.3171 | 0.3144 | 0.4642 |
| [AK](AK/workload.py) | PLAIN | Isometric terrain editor shade palette | — | 1.3272 | 0.3328 | 0.3011 | 0.2957 | 0.3207 |
| [BU](BU/workload.py) | PLAIN | Model train timetable slots on two loops | — | 4.2574 | 0.5309 | 0.2931 | 0.2863 | 0.3043 |
| [AV](AV/workload.py) | RANK | Custom furniture assembly dispatch review | — | 0.8133 | 0.4417 | 0.2864 | 0.2471 | 0.2984 |
| [AW](AW/workload.py) | PLAIN | Running event checkpoint pace sheets | — | 0.7431 | 0.3073 | 0.2837 | 0.2768 | 0.2158 |
| [BI](BI/workload.py) | PLAIN | Store replenishment by full cases | — | 0.6511 | 0.3188 | 0.2818 | 0.2817 | 0.3094 |
| [AB](AB/workload.py) | PLAIN | Theatre rehearsal booking extensions | — | 1.2564 | 0.3424 | 0.2786 | 0.2743 | 0.2315 |
| [CA](CA/workload.py) | PLAIN | Pottery stock by expected fill volume | — | 0.9414 | 0.3799 | 0.2784 | 0.2721 | 0.3924 |
| [Y](Y/workload.py) | PLAIN | Printer farm batch reservation minutes | — | 1.9051 | 0.3950 | 0.2658 | 0.2627 | 0.4533 |
| [CP](CP/workload.py) | PLAIN | Rental car turnaround slots | — | 1.3376 | 0.3365 | 0.2634 | 0.2590 | 0.0894 |
| [P](P/workload.py) | PLAIN | Attraction standby forecasts | — | 1.2389 | 0.3281 | 0.2605 | 0.2571 | 0.2515 |
| [V](V/workload.py) | PLAIN | Recipe pantry top-up quotes | — | 0.5314 | 0.5314 | 0.2552 | 0.2529 | 0.2484 |
| [AA](AA/workload.py) | RANK | Home energy report panels | — | 0.7143 | 0.4509 | 0.2463 | 0.2432 | 0.3352 |
| [AS](AS/workload.py) | RANK | Drawing layer preview priorities | — | 0.6550 | 0.6550 | 0.2356 | 0.2318 | 0.2475 |
| [S](S/workload.py) | PLAIN | Tile ribbon match results | — | 5.1617 | 0.5952 | 0.2347 | 0.2314 | 0.1837 |
| [BX](BX/workload.py) | PLAIN | Hobby store paint shade search | — | 0.4991 | 0.3553 | 0.2209 | 0.2201 | 0.2810 |
| [T](T/workload.py) | WATCH | Freight timetable and platform transfers | — | 1.7903 | 0.3938 | 0.2193 | 0.2183 | 0.1066 |
| [CJ](CJ/workload.py) | PLAIN | Home meter interval charges | — | 0.4046 | 0.4046 | 0.2129 | 0.2113 | 0.2549 |
| [Z](Z/workload.py) | WATCH | Source browser index refresh badges | — | 5.1154 | 0.5174 | 0.2075 | 0.2018 | 0.2204 |
| [M](M/workload.py) | PLAIN | Book series proof edits and print run paper orders | — | 0.5361 | 0.3773 | 0.1936 | 0.1913 | 0.3283 |
| [AX](AX/workload.py) | WATCH | Supermarket drinks case replenishment | — | 0.7493 | 0.7493 | 0.1931 | 0.1875 | 0.3323 |
| [BZ](BZ/workload.py) | RANK | Expedited warehouse picks | — | 0.6674 | 0.6674 | 0.1881 | 0.1859 | 0.3352 |
| [AT](AT/workload.py) | PLAIN | Television guide start slots | — | 1.4240 | 0.4267 | 0.1880 | 0.1804 | 0.1030 |
| [BC](BC/workload.py) | PLAIN | Daily campground staffing | — | 0.4793 | 0.4793 | 0.1823 | 0.1797 | 0.1905 |
| [BO](BO/workload.py) | PLAIN | Photo catalogue - city after dark | — | 1.0074 | 0.2969 | 0.1681 | 0.1611 | 0.0773 |
| [BP](BP/workload.py) | WATCH | Photo catalogue caption pagination | — | 1.6986 | 0.4573 | 0.1565 | 0.1469 | 0.1700 |
| [CD](CD/workload.py) | PLAIN | League fixture form comparison | — | 1.8025 | 0.3782 | 0.1540 | 0.1538 | 0.0457 |
| [D](D/workload.py) | PLAIN | Cycling routes and rest stops | — | 1.4203 | 0.4585 | 0.1486 | 0.1486 | 0.1624 |
| [K](K/workload.py) | WATCH | Office equipment pickup slots | — | 2.5581 | 0.4433 | 0.1449 | 0.1358 | 0.2027 |
| [BJ](BJ/workload.py) | WATCH | Hobby shop offline paint swatch search | — | 0.4644 | 0.3841 | 0.1403 | 0.1365 | 0.1197 |
| [CK](CK/workload.py) | WATCH | Theatre rehearsal time to reschedule | — | 4.0354 | 0.4961 | 0.1384 | 0.1361 | 0.1959 |
| [CO](CO/workload.py) | RANK | Television guide placement review | — | 0.8426 | 0.4247 | 0.1377 | 0.1334 | 0.2892 |
| [AF](AF/workload.py) | WATCH | TV guide next start badges | — | 1.3078 | 0.4663 | 0.1366 | 0.1362 | 0.1575 |
| [C](C/workload.py) | RANK | Supermarket refill priorities from sales counters | — | 0.9926 | 0.4831 | 0.1354 | 0.1295 | 0.2281 |
| [BB](BB/workload.py) | RANK | Figure caption pagination review | — | 1.1028 | 0.4974 | 0.1341 | 0.1334 | 0.3428 |
| [CC](CC/workload.py) | RANK | Freight transfer platforms | — | 0.7494 | 0.4160 | 0.1302 | 0.1225 | 0.3057 |
| [AD](AD/workload.py) | RANK | City library shelving and reservation carts | — | 2.9168 | 0.6032 | 0.1287 | 0.1284 | 0.1480 |
| [CI](CI/workload.py) | RANK | Local file and symbol quick open | — | 0.6916 | 0.6016 | 0.1236 | 0.1122 | 0.3058 |
| [I](I/workload.py) | RANK | Garden centre rain display | — | 3.2281 | 0.9455 | 0.1227 | 0.1219 | 0.2101 |
| [BW](BW/workload.py) | RANK | Retail express carton allocation | — | 4.6540 | 0.6163 | 0.1221 | 0.1067 | 0.2699 |
| [AM](AM/workload.py) | RANK | Print farm pickup board | — | 1.8995 | 0.6005 | 0.1215 | 0.1197 | 0.3150 |
| [CT](CT/workload.py) | WATCH | Cycling loop and rest stop previews | — | 1.3450 | 0.4114 | 0.1144 | 0.1106 | 0.2292 |
| [AG](AG/workload.py) | RANK | Rental car turnaround dispatch | — | 1.8376 | 0.5085 | 0.1104 | 0.1065 | 0.2036 |
| [AC](AC/workload.py) | WATCH | Clothing catalogue dispatch days | — | 1.1539 | 0.3625 | 0.1083 | 0.1064 | 0.2345 |
| [BD](BD/workload.py) | WATCH | Garden centre visit rainfall display | — | 1.1110 | 0.4105 | 0.1067 | 0.0973 | 0.1565 |
| [W](W/workload.py) | WATCH | Isometric tile editor cutaway faces | — | 0.9701 | 0.4254 | 0.1028 | 0.1025 | 0.0804 |
| [E](E/workload.py) | WATCH | Conveyor tote loads for a carousel packer | — | 0.8353 | 0.3910 | 0.1016 | 0.0879 | 0.3500 |
| [AU](AU/workload.py) | WATCH | Rental car turnaround quotes | — | 1.5009 | 0.3904 | 0.0991 | 0.0987 | 0.5312 |
| [BY](BY/workload.py) | WATCH | Park attraction wait forecasts | — | 2.2868 | 0.4234 | 0.0960 | 0.0894 | 0.1504 |
| [AR](AR/workload.py) | WATCH | City library returns and reservations | — | 3.3437 | 0.4568 | 0.0928 | 0.0831 | 0.0403 |
| [O](O/workload.py) | RANK | Hobby store paint matching | — | 0.7219 | 0.7004 | 0.0928 | 0.0802 | 0.2897 |
| [AO](AO/workload.py) | WATCH | Home meter import and export heatmap | — | 0.5255 | 0.4746 | 0.0909 | 0.0906 | 0.1047 |
| [CH](CH/workload.py) | WATCH | Printer farm batch completion previews | — | 0.5496 | 0.4307 | 0.0905 | 0.0898 | 0.4795 |
| [BV](BV/workload.py) | WATCH | Paper packs for book collections | — | 0.7819 | 0.3919 | 0.0891 | 0.0859 | 0.2083 |
| [CE](CE/workload.py) | WATCH | Dessert cup tray planner | — | 0.8028 | 0.8028 | 0.0864 | 0.0844 | 0.1340 |
| [A](A/workload.py) | PLAIN | Custom cabinet assembly queues | — | 2.0506 | 0.3475 | 0.0842 | 0.0834 | 0.0203 |
| [CN](CN/workload.py) | WATCH | Layered drawing brush opacity previews | — | 0.8040 | 0.4341 | 0.0839 | 0.0816 | 0.1240 |
| [BN](BN/workload.py) | RANK | Harbour game - best delivery turns | — | 0.8465 | 0.4390 | 0.0838 | 0.0765 | 0.2003 |
| [R](R/workload.py) | RANK | Pottery lot packing priority | — | 2.3138 | 0.5021 | 0.0822 | 0.0818 | 0.2036 |
| [CR](CR/workload.py) | RANK | Running event checkpoint scan forecast | — | 0.7144 | 0.4133 | 0.0813 | 0.0812 | 0.2338 |
| [L](L/workload.py) | RANK | Model train transfer board | — | 0.7971 | 0.7971 | 0.0806 | 0.0756 | 0.3026 |
| [CL](CL/workload.py) | RANK | Seasonal clothing offers by colour and size | — | 1.6098 | 0.4681 | 0.0773 | 0.0762 | 0.2060 |
| [AP](AP/workload.py) | RANK | Theatre rehearsal booking shortlist | — | 0.9326 | 0.4204 | 0.0745 | 0.0623 | 0.2195 |
| [N](N/workload.py) | WATCH | Eight-store carton allocation | — | 1.2474 | 0.4386 | 0.0736 | 0.0723 | 0.2074 |
| [BT](BT/workload.py) | RANK | Meeting room equipment loans | — | 2.4086 | 0.5386 | 0.0721 | 0.0696 | 0.1429 |
| [F](F/workload.py) | RANK | Photo catalogue tag filters and shortlist | — | 0.6245 | 0.4391 | 0.0717 | 0.0645 | 0.1688 |
| [CU](CU/workload.py) | RANK | Conveyor bin packing | — | 0.4800 | 0.3366 | 0.0716 | 0.0649 | 0.2579 |
| [BH](BH/workload.py) | RANK | Book reprint planning board | — | 1.6435 | 0.4176 | 0.0704 | 0.0666 | 0.2030 |
| [AI](AI/workload.py) | WATCH | Live soccer form across scoreboard panels | — | 1.5206 | 0.4007 | 0.0688 | 0.0667 | 0.0777 |
| [BA](BA/workload.py) | WATCH | Photo contact sheet filters and hour sorting | — | 0.2850 | 0.2850 | 0.0668 | 0.0657 | 0.3184 |
| [CQ](CQ/workload.py) | WATCH | Custom furniture assembly estimates | — | 1.2180 | 0.3702 | 0.0650 | 0.0648 | 0.0632 |
| [BL](BL/workload.py) | PLAIN | Warehouse tote retrieval reservations | — | 1.2281 | 0.4682 | 0.0639 | 0.0622 | 0.0224 |
| [B](B/workload.py) | WATCH | Running event checkpoint boards | — | 1.4374 | 0.4288 | 0.0634 | 0.0631 | 0.0764 |
| [BQ](BQ/workload.py) | RANK | Campground turnover dispatch | — | 0.5253 | 0.4282 | 0.0600 | 0.0586 | 0.2450 |
| [AQ](AQ/workload.py) | PLAIN | Clothing catalogue parcel bands | — | 0.4504 | 0.3183 | 0.0598 | 0.0596 | 0.0607 |
| [BR](BR/workload.py) | PLAIN | Garden centre wind history displays | — | 0.7585 | 0.2799 | 0.0561 | 0.0559 | 0.0155 |
| [AL](AL/workload.py) | WATCH | Community hall room suggestions and spare seats | — | 0.5800 | 0.3655 | 0.0551 | 0.0508 | 0.2549 |
| [AY](AY/workload.py) | RANK | Cycling routes with rest stops | — | 0.8512 | 0.4254 | 0.0536 | 0.0533 | 0.1052 |
| [BM](BM/workload.py) | WATCH | Pottery stock badges for matching tableware | — | 1.4017 | 0.3968 | 0.0524 | 0.0518 | 0.1122 |
| [BK](BK/workload.py) | RANK | Park attraction wait forecasts | — | 1.4312 | 0.4804 | 0.0522 | 0.0511 | 0.1629 |
| [BG](BG/workload.py) | WATCH | Model railway journey previews | — | 1.2181 | 0.5991 | 0.0521 | 0.0511 | 0.2951 |
| [U](U/workload.py) | RANK | League fixture balance shortlist | — | 0.6953 | 0.4148 | 0.0497 | 0.0434 | 0.1143 |
| [CF](CF/workload.py) | RANK | Darkest visible faces in an isometric tile editor | — | 0.8764 | 0.4513 | 0.0476 | 0.0463 | 0.0478 |
| [CM](CM/workload.py) | PLAIN | Library shelving and reservation work units | — | 0.8012 | 0.3041 | 0.0453 | 0.0437 | 0.0181 |
| [BS](BS/workload.py) | WATCH | Package label font fitting | — | 0.4642 | 0.2991 | 0.0422 | 0.0389 | 0.1917 |
| [CS](CS/workload.py) | PLAIN | Supermarket shelf refill counters | — | 1.1876 | 0.3750 | 0.0392 | 0.0382 | 0.0140 |
| [H](H/workload.py) | WATCH | Campground daily service staffing | — | 1.4246 | 0.4546 | 0.0385 | 0.0383 | 0.0571 |
| [CB](CB/workload.py) | WATCH | Tabletop tile game score sheet replay | — | 1.9336 | 0.4198 | 0.0297 | 0.0251 | 0.0975 |
| [BF](BF/workload.py) | PLAIN | Office meeting equipment availability | — | 0.6169 | 0.2987 | 0.0294 | 0.0289 | 0.0126 |
| [AJ](AJ/workload.py) | RANK | Pantry bowl recipe shortlist | — | 0.5126 | 0.4159 | 0.0174 | 0.0171 | 0.0640 |

## Incomplete applications

All assigned applications have complete paired evidence.

[Plan](PLAN.md) · [Freeze](sources.json) · [Admission](eligibility.json) · [CPython 3.13.18](py313.json) · [CPython 3.15.3](py315.json)

The seeds are 15552943 and 86710781. The two streams per seed share an application, and the same machine runs both interpreters. Synthetic programs and repeated seeds cannot establish gains on arbitrary real software. The strongest controls can spend more memory and can rely on valid input. Timings include the public accelerator's internal checks.
