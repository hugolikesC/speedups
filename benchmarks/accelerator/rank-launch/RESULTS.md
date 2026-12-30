# From process launch to the last byte

[Precommitted questions](PLAN.md) · [Input and answer fingerprints](jobs.json) · [Python 3.13 timings](py313.json) · [Python 3.15 timings](py315.json)

**Native missed the 1.10× target.** **Sortfile met the combined target.** The standalone target requires 1.50× against the best fixed Python command and 1.10× against the same executable doing all the label work eagerly. Each target must hold on both builds.

Every time includes starting the program, reading a file, ranking and collecting the output through a pipe until exit. A fresh process handles each request. The files were recently written. Installation, compilation and verification are outside the timer. All 5,292 launches returned the expected bytes with no errors.

The 15 synthetic label files have 32,768 rows each. Values are unrounded medians of 18 launches per method and file, summed within each column and rounded for display. The three other requests use 4,096 rows and 12 launches each. Both builds ran on one Apple Silicon Mac. Results can differ on another machine.

## CPython 3.13.18

The fastest fixed conventional control was Inline. Its total divided by Native was **1.0420×**. Across all seven Python commands, File was fastest. Its total divided by Sortfile was **2.7250×**. With the runtime held fixed, EagerCLI divided by Sortfile was **1.1367×**.

| Command | All 15 files, ms | Full requests, ms | Prefix requests, ms |
| --- | ---: | ---: | ---: |
| Pairs | 1392.66019 | 581.62296 | 811.03723 |
| Scan | 981.21798 | 419.46771 | 561.75027 |
| Buckets | 853.82611 | 395.32381 | 458.50229 |
| Inline | 843.90073 | 392.74165 | 451.15908 |
| Portable | 855.61054 | 394.53994 | 461.07061 |
| Native | 809.92058 | 371.81329 | 438.10729 |
| File | 716.89881 | 325.39708 | 391.50173 |
| EagerCLI | 299.05613 | 135.54606 | 163.51006 |
| Sortfile | 263.08183 | 129.25127 | 133.83056 |

A ratio above one favors the contender. The weakest file has the smallest ratio in that comparison. Counts use unrounded medians.

| Baseline | Contender | Baseline ÷ contender | Wins / ties / losses | Weakest file |
| --- | --- | ---: | ---: | ---: |
| Pairs | Native | 1.7195× | 15 / 0 / 0 | DG, 1.4444× |
| Inline | Native | 1.0420× | 9 / 0 / 6 | DC, 0.9564× |
| Inline | Portable | 0.9863× | 7 / 0 / 8 | DI, 0.8277× |
| Native | File | 1.1298× | 15 / 0 / 0 | DJ, 1.0688× |
| Inline | File | 1.1772× | 15 / 0 / 0 | DO, 1.0468× |
| Pairs | Sortfile | 5.2936× | 15 / 0 / 0 | DG, 3.8348× |
| Inline | Sortfile | 3.2077× | 15 / 0 / 0 | DG, 2.6511× |
| File | Sortfile | 2.7250× | 15 / 0 / 0 | DG, 2.2431× |
| EagerCLI | Sortfile | 1.1367× | 14 / 0 / 1 | DG, 0.9282× |

Choosing the fastest Python command separately for each file in hindsight would take 716.89881 ms in total, 2.7250× the Sortfile time. This ignores the cost of choosing.

### Label file medians in milliseconds

| Job | Pairs | Scan | Buckets | Inline | Portable | Native | File | EagerCLI | Sortfile |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [DA](inputs/DA.json) | 99.01873 | 73.38294 | 66.31852 | 64.15856 | 65.74696 | 57.12546 | 47.60392 | 22.01437 | 19.08802 |
| [DB](inputs/DB.json) | 103.10233 | 74.36754 | 73.02044 | 72.43352 | 72.49125 | 66.20623 | 58.78837 | 24.89233 | 24.30613 |
| [DC](inputs/DC.json) | 91.85425 | 59.42290 | 47.62081 | 45.98967 | 49.04906 | 48.08850 | 42.42912 | 18.34002 | 15.06773 |
| [DD](inputs/DD.json) | 93.86817 | 65.30767 | 55.84073 | 54.03460 | 50.14877 | 47.64529 | 43.94825 | 18.64769 | 14.87821 |
| [DE](inputs/DE.json) | 80.07277 | 53.29015 | 47.56323 | 45.02869 | 50.58831 | 46.75031 | 40.47340 | 14.99229 | 13.04173 |
| [DF](inputs/DF.json) | 93.01363 | 65.88529 | 63.15727 | 60.48746 | 64.72492 | 62.84546 | 55.03758 | 22.41217 | 21.07717 |
| [DG](inputs/DG.json) | 104.61567 | 73.84231 | 71.91994 | 72.32335 | 69.71556 | 72.42713 | 61.19281 | 25.32177 | 27.28048 |
| [DH](inputs/DH.json) | 102.76396 | 74.32131 | 53.02283 | 57.58221 | 52.12573 | 50.67858 | 46.79790 | 22.66479 | 17.13615 |
| [DI](inputs/DI.json) | 89.81254 | 56.94090 | 49.93444 | 47.59000 | 57.49533 | 49.24629 | 41.93035 | 18.48873 | 14.98579 |
| [DJ](inputs/DJ.json) | 90.64592 | 65.50906 | 60.85460 | 61.19758 | 60.83108 | 58.52296 | 54.75823 | 21.10377 | 19.94625 |
| [DK](inputs/DK.json) | 88.37210 | 63.00846 | 46.97356 | 49.18490 | 46.44487 | 47.64948 | 40.04017 | 18.00644 | 13.81488 |
| [DL](inputs/DL.json) | 88.08748 | 62.30715 | 49.06263 | 48.61965 | 47.31617 | 46.51419 | 41.71773 | 17.17398 | 13.24346 |
| [DM](inputs/DM.json) | 88.23606 | 63.73500 | 61.16817 | 57.73958 | 60.53208 | 54.83200 | 50.80485 | 18.79171 | 17.47621 |
| [DN](inputs/DN.json) | 91.22669 | 66.48056 | 60.05304 | 62.14117 | 61.03017 | 54.68606 | 48.01617 | 19.80165 | 17.55323 |
| [DO](inputs/DO.json) | 87.96990 | 63.41675 | 47.31590 | 45.38979 | 47.37027 | 46.70265 | 43.35996 | 16.40442 | 14.18642 |

### Room staffing medians in milliseconds

At 512 rows the first room is complete. At 513 a single row from the second room is needed. The Scan column uses two stable passes for these jobs.

| Job | Pairs | Scan | Buckets | Inline | Portable | Native |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Z409 | 46.32015 | 45.95865 | 41.92640 | 42.43479 | 44.03419 | 42.58602 |
| Z512 | 45.39783 | 45.07104 | 41.26935 | 41.04721 | 40.71996 | 41.32421 |
| Z513 | 46.10779 | 43.96704 | 42.03798 | 40.63562 | 41.07477 | 41.99354 |

## CPython 3.15.3

The fastest fixed conventional control was Inline. Its total divided by Native was **1.0466×**. Across all seven Python commands, File was fastest. Its total divided by Sortfile was **2.5049×**. With the runtime held fixed, EagerCLI divided by Sortfile was **1.1339×**.

| Command | All 15 files, ms | Full requests, ms | Prefix requests, ms |
| --- | ---: | ---: | ---: |
| Pairs | 1420.24002 | 600.83873 | 819.40129 |
| Scan | 978.40531 | 428.27740 | 550.12792 |
| Buckets | 843.58150 | 395.94492 | 447.63658 |
| Inline | 843.45156 | 396.46254 | 446.98902 |
| Portable | 841.43575 | 395.35467 | 446.08108 |
| Native | 805.92796 | 378.90885 | 427.01910 |
| File | 714.52431 | 331.01221 | 383.51210 |
| EagerCLI | 323.45725 | 144.97604 | 178.48121 |
| Sortfile | 285.25198 | 139.05356 | 146.19842 |

A ratio above one favors the contender. The weakest file has the smallest ratio in that comparison. Counts use unrounded medians.

| Baseline | Contender | Baseline ÷ contender | Wins / ties / losses | Weakest file |
| --- | --- | ---: | ---: | ---: |
| Pairs | Native | 1.7622× | 15 / 0 / 0 | DG, 1.4359× |
| Inline | Native | 1.0466× | 10 / 0 / 5 | DH, 0.8880× |
| Inline | Portable | 1.0024× | 6 / 0 / 9 | DO, 0.9118× |
| Native | File | 1.1279× | 15 / 0 / 0 | DM, 1.0116× |
| Inline | File | 1.1804× | 15 / 0 / 0 | DC, 1.0334× |
| Pairs | Sortfile | 4.9789× | 15 / 0 / 0 | DG, 3.7328× |
| Inline | Sortfile | 2.9569× | 15 / 0 / 0 | DO, 2.4496× |
| File | Sortfile | 2.5049× | 15 / 0 / 0 | DO, 2.1041× |
| EagerCLI | Sortfile | 1.1339× | 12 / 0 / 3 | DJ, 0.9802× |

Choosing the fastest Python command separately for each file in hindsight would take 714.52431 ms in total, 2.5049× the Sortfile time. This ignores the cost of choosing.

### Label file medians in milliseconds

| Job | Pairs | Scan | Buckets | Inline | Portable | Native | File | EagerCLI | Sortfile |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [DA](inputs/DA.json) | 102.19692 | 75.48796 | 68.11940 | 67.99600 | 64.68440 | 61.92610 | 50.28344 | 23.94315 | 20.20423 |
| [DB](inputs/DB.json) | 103.56071 | 75.02171 | 69.88558 | 70.35592 | 69.91831 | 66.40056 | 57.96627 | 24.39206 | 24.46994 |
| [DC](inputs/DC.json) | 88.90033 | 61.18135 | 48.28002 | 43.43965 | 43.84056 | 44.54387 | 42.03731 | 21.70754 | 14.66719 |
| [DD](inputs/DD.json) | 93.49046 | 62.65267 | 53.81596 | 60.35094 | 47.66415 | 47.00950 | 43.59000 | 20.08633 | 16.95669 |
| [DE](inputs/DE.json) | 83.30510 | 54.18571 | 47.74790 | 48.55902 | 50.80429 | 46.30460 | 41.60021 | 17.35037 | 15.36048 |
| [DF](inputs/DF.json) | 101.23417 | 70.29583 | 62.61625 | 61.83315 | 65.04292 | 64.05135 | 54.09852 | 24.32642 | 23.47408 |
| [DG](inputs/DG.json) | 99.82744 | 71.18842 | 67.78454 | 67.16198 | 66.02704 | 69.52419 | 59.66727 | 26.42352 | 26.74306 |
| [DH](inputs/DH.json) | 95.46304 | 62.94263 | 44.50606 | 42.93740 | 45.94348 | 48.35362 | 40.40652 | 21.06715 | 16.17354 |
| [DI](inputs/DI.json) | 83.05485 | 54.39956 | 47.59669 | 46.50394 | 48.63000 | 46.86517 | 41.03985 | 18.22954 | 13.72119 |
| [DJ](inputs/DJ.json) | 91.81565 | 61.91842 | 61.16356 | 59.84469 | 60.98244 | 59.62783 | 54.60567 | 21.76833 | 22.20804 |
| [DK](inputs/DK.json) | 97.38144 | 65.84531 | 50.88471 | 48.94446 | 50.61031 | 47.62467 | 41.06685 | 20.14542 | 15.98065 |
| [DL](inputs/DL.json) | 89.74515 | 64.58019 | 47.69540 | 49.10160 | 46.74346 | 45.86781 | 39.81848 | 19.11431 | 15.34808 |
| [DM](inputs/DM.json) | 91.11350 | 62.37027 | 58.28352 | 58.92608 | 58.95554 | 53.13792 | 52.52942 | 20.56521 | 18.30325 |
| [DN](inputs/DN.json) | 102.20385 | 74.36506 | 66.37558 | 69.27081 | 68.69956 | 57.37881 | 54.39104 | 24.12256 | 21.95421 |
| [DO](inputs/DO.json) | 96.94742 | 61.97023 | 48.82633 | 48.22594 | 52.88929 | 47.31194 | 41.42346 | 20.21533 | 19.68735 |

### Room staffing medians in milliseconds

At 512 rows the first room is complete. At 513 a single row from the second room is needed. The Scan column uses two stable passes for these jobs.

| Job | Pairs | Scan | Buckets | Inline | Portable | Native |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Z409 | 47.86327 | 47.43408 | 42.80521 | 44.08723 | 44.24242 | 41.78413 |
| Z512 | 49.97279 | 48.09883 | 45.04454 | 43.82994 | 46.82960 | 45.95896 |
| Z513 | 46.74667 | 47.09052 | 42.09663 | 42.16896 | 43.06852 | 42.45875 |

## Files

| Job | Application | Primary profile | Arrival | Requested | Bytes in | Bytes out |
| --- | --- | --- | --- | ---: | ---: | ---: |
| DA | Dispatch order for repair parts | unique | random | all | 2,718,142 | 2,718,142 |
| DB | Cataloguing art prints by drawer and title | pairs | random | all | 3,196,287 | 3,196,287 |
| DC | Live train departures board | few | ascending | 20 | 2,492,911 | 1,409 |
| DD | Warehouse triage for kitchenware returns | sparse | random | 64 | 2,884,951 | 5,780 |
| DE | Festival running order by start time and stage | unique | descending | 10 | 2,978,797 | 950 |
| DF | Weekly plant nursery availability | skew | random | all | 2,851,084 | 2,851,084 |
| DG | Factory machine readings by sample age | single | random | all | 2,911,722 | 2,911,722 |
| DH | Book catalogue by edition number and title | few | random | 500 | 2,917,361 | 44,896 |
| DI | Industrial spare parts inventory | sparse | ascending | 200 | 2,835,739 | 17,530 |
| DJ | Recipe ingredient restock list | skew | descending | all | 2,488,454 | 2,488,454 |
| DK | Print shop queue by pickup slot | few | random | 1 | 2,785,195 | 83 |
| DL | Audio production asset review queue | pairs | random | 25 | 2,833,074 | 2,125 |
| DM | Miniature golf tournament standings | single | random | 20 | 2,822,253 | 1,686 |
| DN | Construction supply orders by dispatch slot | unique | random | all | 2,815,318 | 2,815,318 |
| DO | Column headers in multilingual design archives | skew | random | 100 | 2,352,662 | 7,415 |
| Z409 | Room staffing, first 409 talks | eight | random | 409 | 241,939 | 24,091 |
| Z512 | Room staffing, first 512 talks | eight | random | 512 | 241,939 | 30,122 |
| Z513 | Room staffing, first 513 talks | eight | random | 513 | 241,939 | 30,181 |
