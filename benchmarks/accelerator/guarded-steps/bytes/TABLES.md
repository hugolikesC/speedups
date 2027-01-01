# ByteStep on macOS ARM64

Generated from [two passes](measurements) with the [audit](audit.py) and the original [plan](PLAN.md). Each cell uses a separate median of three measurements per file, method and input. The better Python score is selected per job and per clock. All times are in milliseconds.

CPython 3.15.3, Apple clang version 21.0.0 (clang-2100.4.1.1), rustc 1.100.1 (20ddd0171 2026-11-25), Darwin 27.3 arm64. Executable SHA-256 `863b939269d9723a1443d80e4504595f7a4af80c857f81f51d3a0896f1b8ebdf`.

## Process launch to exit

Arithmetic means of per-file medians.

| Panel | Input | Pass | solve | control | best | automatic | native | checked | fast |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| J | source | 1 | 63.153326 | 52.587254 | 50.460215 | 14.320441 | 15.169028 | 11.842500 | 12.419188 |
| J | source | 2 | 62.793344 | 50.646295 | 49.056215 | 14.061826 | 14.649396 | 11.860333 | 12.399736 |
| J | uniform | 1 | 70.715094 | 55.675587 | 53.591864 | 15.202767 | 16.770285 | 14.165795 | 13.741903 |
| J | uniform | 2 | 67.380052 | 53.639083 | 51.642722 | 14.665260 | 15.852107 | 12.836969 | 14.468652 |
| J | tiny | 1 | 38.558483 | 38.342497 | 36.334448 | 12.238486 | 12.255257 | 9.602389 | 10.071299 |
| J | tiny | 2 | 33.597580 | 34.649496 | 33.382351 | 10.337028 | 10.827445 | 8.848594 | 8.356181 |
| I | source | 1 | 66.410479 | 53.514281 | 52.591740 | 14.780896 | 15.694524 | 12.447834 | 12.467330 |
| I | source | 2 | 65.463059 | 53.926601 | 53.227215 | 13.994792 | 15.010622 | 12.198302 | 12.397472 |
| I | uniform | 1 | 67.519979 | 55.737837 | 54.422365 | 15.140024 | 16.482403 | 13.327844 | 13.718865 |
| I | uniform | 2 | 67.878563 | 55.115809 | 53.713701 | 15.259087 | 17.089833 | 12.752628 | 13.433299 |
| I | tiny | 1 | 33.810521 | 34.548219 | 33.638021 | 10.192996 | 10.520010 | 8.950188 | 8.740687 |
| I | tiny | 2 | 35.914528 | 39.969577 | 35.488882 | 11.094076 | 12.312528 | 11.708059 | 9.325698 |
| I+J | source | 1 | 64.781903 | 53.050767 | 51.525977 | 14.550669 | 15.431776 | 12.145167 | 12.443259 |
| I+J | source | 2 | 64.128201 | 52.286448 | 51.141715 | 14.028309 | 14.830009 | 12.029318 | 12.398604 |
| I+J | uniform | 1 | 69.117537 | 55.706712 | 54.007115 | 15.171396 | 16.626344 | 13.746819 | 13.730384 |
| I+J | uniform | 2 | 67.629307 | 54.377446 | 52.678212 | 14.962174 | 16.470970 | 12.794799 | 13.950976 |
| I+J | tiny | 1 | 36.184502 | 36.445358 | 34.986234 | 11.215741 | 11.387634 | 9.276288 | 9.405993 |
| I+J | tiny | 2 | 34.756054 | 37.309537 | 34.435616 | 10.715552 | 11.569986 | 10.278326 | 8.840939 |

Ratios divide control time by automatic time. Above one favors ByteStep. Wins use a strict inequality. Both counts files that won on both passes. Worst shows the largest automatic time divided by its control. A worst ratio below one means the entire group improved.

| Panel | Input | Control | Pass 1 | Pass 2 | Wins 1 | Wins 2 | Both | Both >2× | Both >10× | Worst |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| J | source | solve | 4.41001 | 4.46552 | 12 | 12 | 12 | 12 | 0 | j4 pass 2 0.323414× |
| J | source | best | 3.52365 | 3.48861 | 12 | 12 | 12 | 12 | 0 | j6 pass 1 0.357261× |
| J | source | native | 1.05926 | 1.04178 | 9 | 6 | 5 | 0 | 0 | j8 pass 1 1.23268× |
| J | source | checked | 0.826965 | 0.843442 | 2 | 1 | 0 | 0 | 0 | j8 pass 2 1.46974× |
| J | source | fast | 0.867235 | 0.881801 | 1 | 2 | 0 | 0 | 0 | j8 pass 1 1.50561× |
| J | uniform | solve | 4.65146 | 4.59453 | 12 | 12 | 12 | 12 | 0 | j4 pass 2 0.286388× |
| J | uniform | best | 3.52514 | 3.52143 | 12 | 12 | 12 | 12 | 0 | j12 pass 1 0.364454× |
| J | uniform | native | 1.10311 | 1.08093 | 9 | 9 | 8 | 0 | 0 | j3 pass 1 1.0963× |
| J | uniform | checked | 0.931791 | 0.875332 | 3 | 2 | 1 | 0 | 0 | j3 pass 2 1.59311× |
| J | uniform | fast | 0.903908 | 0.986594 | 4 | 2 | 0 | 0 | 0 | j10 pass 1 1.49459× |
| J | tiny | solve | 3.15059 | 3.25022 | 12 | 12 | 12 | 12 | 0 | j6 pass 1 0.468231× |
| J | tiny | best | 2.96887 | 3.2294 | 12 | 12 | 12 | 11 | 0 | j6 pass 1 0.594112× |
| J | tiny | native | 1.00137 | 1.04744 | 9 | 10 | 7 | 0 | 0 | j6 pass 1 1.52397× |
| J | tiny | checked | 0.784606 | 0.856009 | 1 | 0 | 0 | 0 | 0 | j6 pass 1 2.0158× |
| J | tiny | fast | 0.82292 | 0.808374 | 0 | 0 | 0 | 0 | 0 | j4 pass 1 1.49453× |
| I | source | solve | 4.49299 | 4.67767 | 12 | 12 | 12 | 12 | 0 | i9 pass 1 0.28037× |
| I | source | best | 3.55809 | 3.80336 | 12 | 12 | 12 | 12 | 0 | i4 pass 1 0.353994× |
| I | source | native | 1.06181 | 1.07259 | 9 | 7 | 5 | 0 | 0 | i9 pass 1 1.13335× |
| I | source | checked | 0.842157 | 0.871632 | 1 | 1 | 1 | 0 | 0 | i9 pass 1 1.51764× |
| I | source | fast | 0.843476 | 0.885863 | 2 | 2 | 1 | 0 | 0 | i10 pass 1 1.77451× |
| I | uniform | solve | 4.4597 | 4.4484 | 12 | 12 | 12 | 12 | 0 | i1 pass 1 0.274895× |
| I | uniform | best | 3.5946 | 3.52011 | 12 | 12 | 12 | 12 | 0 | i4 pass 1 0.381035× |
| I | uniform | native | 1.08866 | 1.11998 | 9 | 9 | 7 | 0 | 0 | i4 pass 1 1.07508× |
| I | uniform | checked | 0.880305 | 0.83574 | 1 | 1 | 0 | 0 | 0 | i5 pass 2 1.35664× |
| I | uniform | fast | 0.906132 | 0.880347 | 2 | 2 | 1 | 0 | 0 | i11 pass 2 1.44315× |
| I | tiny | solve | 3.31703 | 3.23727 | 12 | 12 | 12 | 12 | 0 | i9 pass 2 0.345695× |
| I | tiny | best | 3.30011 | 3.1989 | 12 | 12 | 12 | 12 | 0 | i9 pass 2 0.345695× |
| I | tiny | native | 1.03208 | 1.10983 | 8 | 9 | 6 | 0 | 0 | i12 pass 1 1.06478× |
| I | tiny | checked | 0.878072 | 1.05534 | 0 | 2 | 0 | 0 | 0 | i12 pass 1 1.27627× |
| I | tiny | fast | 0.857519 | 0.840602 | 0 | 1 | 0 | 0 | 0 | i12 pass 1 1.42863× |
| I+J | source | solve | 4.45216 | 4.57134 | 24 | 24 | 24 | 24 | 0 | j4 pass 2 0.323414× |
| I+J | source | best | 3.54114 | 3.64561 | 24 | 24 | 24 | 24 | 0 | j6 pass 1 0.357261× |
| I+J | source | native | 1.06055 | 1.05715 | 18 | 13 | 10 | 0 | 0 | j8 pass 1 1.23268× |
| I+J | source | checked | 0.834681 | 0.857503 | 3 | 2 | 1 | 0 | 0 | i9 pass 1 1.51764× |
| I+J | source | fast | 0.855167 | 0.883827 | 3 | 4 | 1 | 0 | 0 | i10 pass 1 1.77451× |
| I+J | uniform | solve | 4.55578 | 4.52002 | 24 | 24 | 24 | 24 | 0 | j4 pass 2 0.286388× |
| I+J | uniform | best | 3.5598 | 3.52076 | 24 | 24 | 24 | 24 | 0 | i4 pass 1 0.381035× |
| I+J | uniform | native | 1.0959 | 1.10084 | 18 | 18 | 15 | 0 | 0 | j3 pass 1 1.0963× |
| I+J | uniform | checked | 0.906101 | 0.855143 | 4 | 3 | 1 | 0 | 0 | j3 pass 2 1.59311× |
| I+J | uniform | fast | 0.905018 | 0.932416 | 6 | 4 | 1 | 0 | 0 | j10 pass 1 1.49459× |
| I+J | tiny | solve | 3.22622 | 3.24352 | 24 | 24 | 24 | 24 | 0 | j6 pass 1 0.468231× |
| I+J | tiny | best | 3.11939 | 3.21361 | 24 | 24 | 24 | 23 | 0 | j6 pass 1 0.594112× |
| I+J | tiny | native | 1.01533 | 1.07974 | 17 | 19 | 13 | 0 | 0 | j6 pass 1 1.52397× |
| I+J | tiny | checked | 0.827078 | 0.959197 | 1 | 2 | 0 | 0 | 0 | j6 pass 1 2.0158× |
| I+J | tiny | fast | 0.838642 | 0.825057 | 0 | 1 | 0 | 0 | 0 | j4 pass 1 1.49453× |

## First calculation with bytes in memory

Arithmetic means of per-file medians.

| Panel | Input | Pass | solve | control | best | automatic | native |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| J | source | 1 | 26.282483 | 12.720587 | 10.977094 | 1.819087 | 2.119604 |
| J | source | 2 | 26.283865 | 12.555260 | 11.130191 | 1.775049 | 2.047156 |
| J | uniform | 1 | 31.697570 | 16.528726 | 14.336316 | 2.559538 | 3.070656 |
| J | uniform | 2 | 30.314316 | 15.902330 | 13.438246 | 2.468761 | 3.091785 |
| J | tiny | 1 | 0.007014 | 0.904295 | 0.006229 | 0.089326 | 0.644281 |
| J | tiny | 2 | 0.006295 | 0.918021 | 0.005820 | 0.072271 | 0.617368 |
| I | source | 1 | 28.396792 | 16.584667 | 15.506024 | 2.062403 | 2.484354 |
| I | source | 2 | 28.097639 | 16.343965 | 15.362802 | 2.053285 | 2.353163 |
| I | uniform | 1 | 28.848753 | 16.471448 | 15.211451 | 2.283260 | 2.734017 |
| I | uniform | 2 | 29.552469 | 17.054757 | 15.866722 | 2.321174 | 2.821858 |
| I | tiny | 1 | 0.006267 | 0.753663 | 0.005944 | 0.065385 | 0.577524 |
| I | tiny | 2 | 0.006455 | 0.755569 | 0.006059 | 0.070104 | 0.618260 |
| I+J | source | 1 | 27.339637 | 14.652627 | 13.241559 | 1.940745 | 2.301979 |
| I+J | source | 2 | 27.190752 | 14.449613 | 13.246497 | 1.914167 | 2.200160 |
| I+J | uniform | 1 | 30.273161 | 16.500087 | 14.773884 | 2.421399 | 2.902337 |
| I+J | uniform | 2 | 29.933392 | 16.478543 | 14.652484 | 2.394967 | 2.956821 |
| I+J | tiny | 1 | 0.006641 | 0.828979 | 0.006087 | 0.077356 | 0.610903 |
| I+J | tiny | 2 | 0.006375 | 0.836795 | 0.005939 | 0.071188 | 0.617814 |

Ratios divide control time by automatic time. Above one favors ByteStep. Wins use a strict inequality. Both counts files that won on both passes. Worst shows the largest automatic time divided by its control. A worst ratio below one means the entire group improved.

| Panel | Input | Control | Pass 1 | Pass 2 | Wins 1 | Wins 2 | Both | Both >2× | Both >10× | Worst |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| J | source | solve | 14.4482 | 14.8074 | 12 | 12 | 12 | 12 | 9 | j4 pass 1 0.16064× |
| J | source | best | 6.0344 | 6.27036 | 10 | 10 | 10 | 8 | 3 | j6 pass 2 5.11593× |
| J | source | native | 1.1652 | 1.1533 | 7 | 9 | 6 | 2 | 0 | j3 pass 2 1.25427× |
| J | uniform | solve | 12.3841 | 12.2792 | 12 | 12 | 12 | 12 | 7 | j4 pass 1 0.136994× |
| J | uniform | best | 5.60113 | 5.44332 | 11 | 11 | 11 | 10 | 3 | j12 pass 2 4.53188× |
| J | uniform | native | 1.19969 | 1.25236 | 6 | 7 | 4 | 3 | 1 | j3 pass 2 1.25171× |
| J | tiny | solve | 0.0785203 | 0.0871061 | 0 | 0 | 0 | 0 | 0 | j6 pass 1 25.6883× |
| J | tiny | best | 0.069736 | 0.0805232 | 0 | 0 | 0 | 0 | 0 | j6 pass 1 34.0891× |
| J | tiny | native | 7.21268 | 8.54239 | 12 | 12 | 12 | 12 | 0 | j6 pass 1 0.303874× |
| I | source | solve | 13.7688 | 13.6842 | 12 | 12 | 12 | 12 | 8 | i9 pass 1 0.15766× |
| I | source | best | 7.51843 | 7.48206 | 12 | 12 | 12 | 10 | 3 | i7 pass 2 0.90576× |
| I | source | native | 1.20459 | 1.14605 | 8 | 5 | 4 | 3 | 0 | i8 pass 2 1.06126× |
| I | uniform | solve | 12.6349 | 12.7317 | 12 | 12 | 12 | 12 | 9 | i9 pass 2 0.1402× |
| I | uniform | best | 6.66216 | 6.83565 | 12 | 12 | 12 | 10 | 3 | i4 pass 1 0.739187× |
| I | uniform | native | 1.19742 | 1.2157 | 8 | 8 | 6 | 4 | 0 | i8 pass 2 1.0742× |
| I | tiny | solve | 0.0958522 | 0.0920761 | 0 | 0 | 0 | 0 | 0 | i2 pass 1 17.9744× |
| I | tiny | best | 0.0909135 | 0.0864273 | 0 | 0 | 0 | 0 | 0 | i1 pass 2 23.2748× |
| I | tiny | native | 8.83262 | 8.81917 | 12 | 12 | 12 | 12 | 1 | i11 pass 1 0.134076× |
| I+J | source | solve | 14.0872 | 14.205 | 24 | 24 | 24 | 24 | 17 | j4 pass 1 0.16064× |
| I+J | source | best | 6.82293 | 6.92024 | 22 | 22 | 22 | 18 | 6 | j6 pass 2 5.11593× |
| I+J | source | native | 1.18613 | 1.14941 | 15 | 14 | 10 | 5 | 0 | j3 pass 2 1.25427× |
| I+J | uniform | solve | 12.5023 | 12.4985 | 24 | 24 | 24 | 24 | 16 | i9 pass 2 0.1402× |
| I+J | uniform | best | 6.10138 | 6.11803 | 23 | 23 | 23 | 20 | 6 | j12 pass 2 4.53188× |
| I+J | uniform | native | 1.19862 | 1.2346 | 14 | 15 | 10 | 7 | 1 | j3 pass 2 1.25171× |
| I+J | tiny | solve | 0.0858452 | 0.0895533 | 0 | 0 | 0 | 0 | 0 | j6 pass 1 25.6883× |
| I+J | tiny | best | 0.0786862 | 0.0834303 | 0 | 0 | 0 | 0 | 0 | j6 pass 1 34.0891× |
| I+J | tiny | native | 7.89731 | 8.67867 | 24 | 24 | 24 | 24 | 1 | j6 pass 1 0.303874× |

## Does the extra analysis pay for itself?

Group by the route actually used. Each row gives the number of files, then the mean forced native and automatic calculation times with bytes ready. A positive difference means automatic mode saved time. The native subset includes unsuccessful table searches. Differences also include timing variability.

| Panel | Input | Pass | Route | Files | Native ms | Automatic ms | Saved ms | Ratio |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| J | source | 1 | table | 4 | 1.719407 | 0.831916 | 0.887490 | 2.0668 |
| J | source | 1 | native | 8 | 2.319703 | 2.312672 | 0.007031 | 1.00304 |
| J | source | 2 | table | 4 | 1.587031 | 0.833156 | 0.753875 | 1.90484 |
| J | source | 2 | native | 8 | 2.277219 | 2.245995 | 0.031224 | 1.0139 |
| J | uniform | 1 | table | 4 | 2.308427 | 0.845896 | 1.462531 | 2.72897 |
| J | uniform | 1 | native | 8 | 3.451771 | 3.416359 | 0.035411 | 1.01037 |
| J | uniform | 2 | table | 4 | 2.569781 | 0.749938 | 1.819844 | 3.42666 |
| J | uniform | 2 | native | 8 | 3.352786 | 3.328172 | 0.024614 | 1.0074 |
| J | tiny | 1 | direct | 12 | 0.644281 | 0.089326 | 0.554955 | 7.21268 |
| J | tiny | 2 | direct | 12 | 0.617368 | 0.072271 | 0.545097 | 8.54239 |
| I | source | 1 | table | 5 | 1.817292 | 0.760792 | 1.056500 | 2.38868 |
| I | source | 1 | native | 7 | 2.960828 | 2.992125 | -0.031297 | 0.98954 |
| I | source | 2 | table | 5 | 1.574742 | 0.765608 | 0.809134 | 2.05685 |
| I | source | 2 | native | 7 | 2.909179 | 2.973054 | -0.063875 | 0.978515 |
| I | uniform | 1 | table | 5 | 1.760734 | 0.670608 | 1.090125 | 2.62558 |
| I | uniform | 1 | native | 7 | 3.429220 | 3.435155 | -0.005935 | 0.998272 |
| I | uniform | 2 | table | 5 | 1.935325 | 0.657600 | 1.277725 | 2.94301 |
| I | uniform | 2 | native | 7 | 3.455095 | 3.509441 | -0.054345 | 0.984515 |
| I | tiny | 1 | direct | 12 | 0.577524 | 0.065385 | 0.512139 | 8.83262 |
| I | tiny | 2 | direct | 12 | 0.618260 | 0.070104 | 0.548156 | 8.81917 |
| I+J | source | 1 | table | 9 | 1.773787 | 0.792403 | 0.981384 | 2.23849 |
| I+J | source | 1 | native | 15 | 2.618894 | 2.629750 | -0.010856 | 0.995872 |
| I+J | source | 2 | table | 9 | 1.580204 | 0.795630 | 0.784574 | 1.9861 |
| I+J | source | 2 | native | 15 | 2.572133 | 2.585289 | -0.013156 | 0.994911 |
| I+J | uniform | 1 | table | 9 | 2.004153 | 0.748514 | 1.255639 | 2.67751 |
| I+J | uniform | 1 | native | 15 | 3.441247 | 3.425131 | 0.016117 | 1.00471 |
| I+J | uniform | 2 | table | 9 | 2.217305 | 0.698639 | 1.518667 | 3.17375 |
| I+J | uniform | 2 | native | 15 | 3.400531 | 3.412764 | -0.012233 | 0.996415 |
| I+J | tiny | 1 | direct | 24 | 0.610903 | 0.077356 | 0.533547 | 7.89731 |
| I+J | tiny | 2 | direct | 24 | 0.617814 | 0.071188 | 0.546627 | 8.67867 |

## Individual files

Each ratio is the smaller of the two pass ratios. Input reading is included for the first two comparisons. The remaining comparisons start with the bytes in memory. A table or sparse suffix gives the number of control states.

| File | Input | Route 1 | Route 2 | Python | Fast C | Ready Python | Ready native |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| [j1](unseen/j1.py) | source | table-1 | table-1 | 3.38911 | 0.919143 | 2.90196 | 5.08707 |
| [j1](unseen/j1.py) | uniform | table-1 | table-1 | 3.09437 | 0.982801 | 3.25189 | 13.2988 |
| [j1](unseen/j1.py) | tiny | direct | direct | 3.25141 | 0.813161 | 0.0604569 | 9.14747 |
| [j2](unseen/j2.py) | source | table-3 | table-3 | 3.07612 | 0.978482 | 2.25329 | 1.84093 |
| [j2](unseen/j2.py) | uniform | table-3 | table-3 | 3.35581 | 0.971537 | 2.95959 | 2.50144 |
| [j2](unseen/j2.py) | tiny | direct | direct | 3.26203 | 0.863375 | 0.0584985 | 8.47781 |
| [j3](unseen/j3.py) | source | table-2 | table-2 | 2.8973 | 0.800374 | 1.49722 | 0.797274 |
| [j3](unseen/j3.py) | uniform | table-2 | table-2 | 3.00421 | 0.833773 | 2.24632 | 0.798908 |
| [j3](unseen/j3.py) | tiny | direct | direct | 2.73811 | 0.779557 | 0.0682974 | 8.66993 |
| [j4](unseen/j4.py) | source | native | native | 3.09202 | 0.834907 | 6.22512 | 0.850136 |
| [j4](unseen/j4.py) | uniform | native | native | 3.49177 | 0.712645 | 7.2996 | 0.928167 |
| [j4](unseen/j4.py) | tiny | direct | direct | 2.75117 | 0.669106 | 0.066473 | 8.2172 |
| [j5](unseen/j5.py) | source | table-1 | table-1 | 3.05737 | 0.769723 | 14.249 | 4.17688 |
| [j5](unseen/j5.py) | uniform | table-1 | table-1 | 2.9302 | 0.671067 | 11.2868 | 3.23512 |
| [j5](unseen/j5.py) | tiny | direct | direct | 2.99937 | 0.755144 | 0.124624 | 9.75141 |
| [j6](unseen/j6.py) | source | native | native | 2.79907 | 0.801017 | 0.195468 | 1.01181 |
| [j6](unseen/j6.py) | uniform | native | native | 3.01792 | 0.795934 | 2.33395 | 0.992386 |
| [j6](unseen/j6.py) | tiny | direct | direct | 1.68318 | 0.795338 | 0.0293349 | 3.29084 |
| [j7](unseen/j7.py) | source | native | native | 2.91021 | 0.881573 | 1.31259 | 1.0443 |
| [j7](unseen/j7.py) | uniform | native | native | 2.826 | 0.827349 | 1.29286 | 0.993964 |
| [j7](unseen/j7.py) | tiny | direct | direct | 3.12948 | 0.798231 | 0.0588154 | 7.687 |
| [j8](unseen/j8.py) | source | native | native | 3.81233 | 0.664181 | 10.3216 | 0.960029 |
| [j8](unseen/j8.py) | uniform | native | native | 3.89578 | 0.782567 | 10.4588 | 0.991166 |
| [j8](unseen/j8.py) | tiny | direct | direct | 3.12564 | 0.792321 | 0.10445 | 7.71761 |
| [j9](unseen/j9.py) | source | native | native | 3.49634 | 0.827624 | 5.92147 | 0.962088 |
| [j9](unseen/j9.py) | uniform | native | native | 3.58353 | 0.773599 | 6.88047 | 1.03864 |
| [j9](unseen/j9.py) | tiny | direct | direct | 3.13641 | 0.74998 | 0.0664486 | 8.09996 |
| [j10](unseen/j10.py) | source | native | native | 4.12226 | 0.816799 | 12.6733 | 0.956691 |
| [j10](unseen/j10.py) | uniform | native | native | 4.89448 | 0.669078 | 10.7831 | 0.97186 |
| [j10](unseen/j10.py) | tiny | direct | direct | 3.02091 | 0.75832 | 0.107262 | 7.82372 |
| [j11](unseen/j11.py) | source | native | native | 3.56201 | 0.80956 | 6.63429 | 1.00087 |
| [j11](unseen/j11.py) | uniform | native | native | 3.20199 | 0.748661 | 3.84044 | 0.972369 |
| [j11](unseen/j11.py) | tiny | direct | direct | 3.17827 | 0.807555 | 0.100922 | 8.02222 |
| [j12](unseen/j12.py) | source | native | native | 2.86469 | 0.834291 | 0.351598 | 0.982841 |
| [j12](unseen/j12.py) | uniform | native | native | 2.74383 | 0.845359 | 0.220659 | 0.947597 |
| [j12](unseen/j12.py) | tiny | direct | direct | 3.12915 | 0.737092 | 0.0406704 | 8.82164 |
| [i1](examples/i1.py) | source | sparse-1 | sparse-1 | 3.22384 | 0.815724 | 2.67243 | 8.17485 |
| [i1](examples/i1.py) | uniform | sparse-1 | sparse-1 | 3.08226 | 0.823807 | 2.70887 | 8.53743 |
| [i1](examples/i1.py) | tiny | direct | direct | 2.99818 | 0.801925 | 0.0429649 | 9.49944 |
| [i2](examples/i2.py) | source | table-2 | table-2 | 2.90399 | 0.799114 | 2.13612 | 1.63486 |
| [i2](examples/i2.py) | uniform | table-2 | table-2 | 3.09229 | 0.884421 | 3.09463 | 2.12119 |
| [i2](examples/i2.py) | tiny | direct | direct | 3.21122 | 0.863858 | 0.0449998 | 8.04996 |
| [i3](examples/i3.py) | source | table-1 | table-1 | 3.53486 | 0.776375 | 19.2696 | 4.31359 |
| [i3](examples/i3.py) | uniform | table-1 | table-1 | 3.29845 | 0.783834 | 17.1103 | 3.89015 |
| [i3](examples/i3.py) | tiny | direct | direct | 3.47074 | 0.892211 | 0.106305 | 8.55917 |
| [i4](examples/i4.py) | source | native | native | 2.82491 | 1.06677 | 1.23016 | 0.984551 |
| [i4](examples/i4.py) | uniform | native | native | 2.62443 | 1.01907 | 1.35284 | 0.984074 |
| [i4](examples/i4.py) | tiny | direct | direct | 3.1435 | 0.812106 | 0.0724947 | 10.1202 |
| [i5](examples/i5.py) | source | native | native | 3.22858 | 0.618849 | 9.17842 | 0.985722 |
| [i5](examples/i5.py) | uniform | native | native | 3.44377 | 0.769762 | 5.63153 | 0.94504 |
| [i5](examples/i5.py) | tiny | direct | direct | 3.18656 | 0.827355 | 0.108776 | 8.15664 |
| [i6](examples/i6.py) | source | sparse-2 | sparse-2 | 2.84673 | 0.86744 | 2.40883 | 2.7148 |
| [i6](examples/i6.py) | uniform | sparse-2 | sparse-2 | 3.00417 | 0.899601 | 3.30866 | 4.4454 |
| [i6](examples/i6.py) | tiny | direct | direct | 3.24932 | 0.797427 | 0.0557146 | 8.95003 |
| [i7](examples/i7.py) | source | table-2 | table-2 | 2.94842 | 0.771887 | 1.10405 | 0.959825 |
| [i7](examples/i7.py) | uniform | table-2 | table-2 | 2.89378 | 0.884965 | 1.85009 | 1.71949 |
| [i7](examples/i7.py) | tiny | direct | direct | 3.16118 | 0.825404 | 0.0869219 | 8.24533 |
| [i8](examples/i8.py) | source | native | native | 4.10055 | 0.986338 | 10.2817 | 0.94228 |
| [i8](examples/i8.py) | uniform | native | native | 4.08346 | 0.882106 | 7.92514 | 0.930922 |
| [i8](examples/i8.py) | tiny | direct | direct | 3.22306 | 0.840852 | 0.110044 | 8.01375 |
| [i9](examples/i9.py) | source | native | native | 3.56671 | 0.729392 | 5.84636 | 0.972598 |
| [i9](examples/i9.py) | uniform | native | native | 3.68177 | 0.857113 | 6.75375 | 1.00847 |
| [i9](examples/i9.py) | tiny | direct | direct | 2.89272 | 0.704936 | 0.0877144 | 9.25078 |
| [i10](examples/i10.py) | source | native | native | 4.30197 | 0.563536 | 9.72796 | 0.966155 |
| [i10](examples/i10.py) | uniform | native | native | 3.85371 | 0.872461 | 10.057 | 0.976428 |
| [i10](examples/i10.py) | tiny | direct | direct | 2.95176 | 0.781169 | 0.109196 | 8.4111 |
| [i11](examples/i11.py) | source | native | native | 3.89098 | 0.916824 | 6.93736 | 0.984232 |
| [i11](examples/i11.py) | uniform | native | native | 3.494 | 0.692928 | 5.80466 | 0.9813 |
| [i11](examples/i11.py) | tiny | direct | direct | 2.91647 | 0.769339 | 0.0891822 | 7.45845 |
| [i12](examples/i12.py) | source | native | native | 3.79366 | 0.78691 | 12.1021 | 0.942832 |
| [i12](examples/i12.py) | uniform | native | native | 3.90779 | 0.850445 | 10.7047 | 0.986056 |
| [i12](examples/i12.py) | tiny | direct | direct | 3.0514 | 0.699972 | 0.0721853 | 8.75511 |
