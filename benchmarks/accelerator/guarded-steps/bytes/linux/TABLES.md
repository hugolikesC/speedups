# ByteStep on Debian ARM64

Generated from [two passes](measurements) with the [audit](../audit.py) and the original [plan](../PLAN.md). Each cell uses a separate median of three measurements per file, method and input. The better Python score is selected per job and per clock. All times are in milliseconds.

CPython 3.13.5, cc (Debian 14.2.0-19) 14.2.0, rustc 1.100.1 (20ddd0171 2026-11-25), Linux 6.12.111+deb13-cloud-arm64 aarch64. Executable SHA-256 `7a44a2fc492720d88630adf2f49aeaa60e7735a11494570898877de2597ef364`.

## Process launch to exit

Arithmetic means of per-file medians.

| Panel | Input | Pass | solve | control | best | automatic | native | checked | fast |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| J | source | 1 | 48.950201 | 20.400278 | 20.061629 | 2.135097 | 2.263750 | 1.203486 | 1.120621 |
| J | source | 2 | 51.046118 | 19.369604 | 19.330167 | 2.172663 | 2.530149 | 1.296754 | 1.064969 |
| J | uniform | 1 | 54.364618 | 24.449590 | 23.897264 | 2.835983 | 3.273531 | 2.089149 | 1.760767 |
| J | uniform | 2 | 55.649375 | 23.739927 | 23.586368 | 2.889774 | 3.342570 | 2.175080 | 1.799049 |
| J | tiny | 1 | 5.186236 | 5.882826 | 5.143920 | 0.394434 | 0.725972 | 0.243882 | 0.250618 |
| J | tiny | 2 | 5.478361 | 6.379858 | 5.379108 | 0.442639 | 0.798924 | 0.264833 | 0.269365 |
| I | source | 1 | 52.624417 | 24.727254 | 24.727254 | 2.371417 | 2.652531 | 1.633285 | 1.559271 |
| I | source | 2 | 55.004215 | 28.871969 | 28.496611 | 2.605150 | 3.142611 | 1.859687 | 1.741469 |
| I | uniform | 1 | 53.277726 | 25.226264 | 25.074104 | 2.595806 | 2.947104 | 1.785601 | 1.541052 |
| I | uniform | 2 | 54.182455 | 25.401007 | 25.352864 | 2.727691 | 3.135278 | 1.947090 | 1.647222 |
| I | tiny | 1 | 5.099240 | 5.695361 | 5.043326 | 0.381587 | 0.674719 | 0.237982 | 0.239122 |
| I | tiny | 2 | 5.689368 | 6.105434 | 5.578438 | 0.461715 | 0.743719 | 0.301239 | 0.266868 |
| I+J | source | 1 | 50.787309 | 22.563766 | 22.394441 | 2.253257 | 2.458141 | 1.418385 | 1.339946 |
| I+J | source | 2 | 53.025167 | 24.120786 | 23.913389 | 2.388906 | 2.836380 | 1.578221 | 1.403219 |
| I+J | uniform | 1 | 53.821172 | 24.837927 | 24.485684 | 2.715894 | 3.110318 | 1.937375 | 1.650910 |
| I+J | uniform | 2 | 54.915915 | 24.570467 | 24.469616 | 2.808733 | 3.238924 | 2.061085 | 1.723135 |
| I+J | tiny | 1 | 5.142738 | 5.789094 | 5.093623 | 0.388010 | 0.700345 | 0.240932 | 0.244870 |
| I+J | tiny | 2 | 5.583864 | 6.242646 | 5.478773 | 0.452177 | 0.771321 | 0.283036 | 0.268116 |

Ratios divide control time by automatic time. Above one favors ByteStep. Wins use a strict inequality. Both counts files that won on both passes. Worst shows the largest automatic time divided by its control. A worst ratio below one means the entire group improved.

| Panel | Input | Control | Pass 1 | Pass 2 | Wins 1 | Wins 2 | Both | Both >2× | Both >10× | Worst |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| J | source | solve | 22.9265 | 23.4947 | 12 | 12 | 12 | 12 | 12 | j4 pass 1 0.0659249× |
| J | source | best | 9.39612 | 8.89699 | 12 | 12 | 12 | 12 | 4 | j6 pass 2 0.350313× |
| J | source | native | 1.06026 | 1.16454 | 5 | 6 | 3 | 2 | 0 | j3 pass 1 1.23171× |
| J | source | checked | 0.563668 | 0.59685 | 2 | 1 | 1 | 0 | 0 | j9 pass 2 3.40302× |
| J | source | fast | 0.524857 | 0.490167 | 1 | 0 | 0 | 0 | 0 | j7 pass 1 3.81974× |
| J | uniform | solve | 19.1696 | 19.2573 | 12 | 12 | 12 | 12 | 12 | j6 pass 1 0.0783593× |
| J | uniform | best | 8.42645 | 8.16201 | 12 | 12 | 12 | 12 | 5 | j12 pass 2 0.354418× |
| J | uniform | native | 1.15428 | 1.15669 | 7 | 6 | 5 | 1 | 0 | j3 pass 1 1.25248× |
| J | uniform | checked | 0.736658 | 0.752682 | 2 | 1 | 1 | 1 | 0 | j9 pass 2 3.3535× |
| J | uniform | fast | 0.620867 | 0.622557 | 1 | 1 | 1 | 0 | 0 | j7 pass 1 3.72579× |
| J | tiny | solve | 13.1486 | 12.3766 | 12 | 12 | 12 | 12 | 12 | j6 pass 2 0.0941304× |
| J | tiny | best | 13.0413 | 12.1524 | 12 | 12 | 12 | 12 | 12 | j6 pass 2 0.0941304× |
| J | tiny | native | 1.84054 | 1.80491 | 12 | 12 | 12 | 1 | 0 | j5 pass 2 0.673215× |
| J | tiny | checked | 0.618308 | 0.598306 | 0 | 0 | 0 | 0 | 0 | j10 pass 2 2.01422× |
| J | tiny | fast | 0.635387 | 0.608542 | 0 | 0 | 0 | 0 | 0 | j9 pass 1 2.03064× |
| I | source | solve | 22.1911 | 21.1137 | 12 | 12 | 12 | 12 | 12 | i9 pass 1 0.0838287× |
| I | source | best | 10.4272 | 10.9386 | 12 | 12 | 12 | 12 | 5 | i4 pass 1 0.327245× |
| I | source | native | 1.11854 | 1.20631 | 7 | 9 | 5 | 2 | 0 | i4 pass 1 1.14956× |
| I | source | checked | 0.688738 | 0.713851 | 3 | 3 | 3 | 0 | 0 | i9 pass 1 3.20694× |
| I | source | fast | 0.657527 | 0.668472 | 2 | 2 | 2 | 0 | 0 | i9 pass 1 3.23097× |
| I | uniform | solve | 20.5245 | 19.8639 | 12 | 12 | 12 | 12 | 12 | i11 pass 2 0.0890209× |
| I | uniform | best | 9.65947 | 9.29462 | 12 | 12 | 12 | 12 | 3 | i4 pass 1 0.264485× |
| I | uniform | native | 1.13533 | 1.14943 | 8 | 7 | 5 | 2 | 0 | i12 pass 2 1.17416× |
| I | uniform | checked | 0.687879 | 0.713824 | 4 | 4 | 4 | 0 | 0 | i9 pass 2 3.2523× |
| I | uniform | fast | 0.59367 | 0.603889 | 3 | 2 | 2 | 0 | 0 | i5 pass 2 4.345× |
| I | tiny | solve | 13.3632 | 12.3222 | 12 | 12 | 12 | 12 | 11 | i12 pass 2 0.116275× |
| I | tiny | best | 13.2167 | 12.082 | 12 | 12 | 12 | 12 | 11 | i12 pass 2 0.116275× |
| I | tiny | native | 1.76819 | 1.61077 | 12 | 12 | 12 | 0 | 0 | i12 pass 2 0.792929× |
| I | tiny | checked | 0.623665 | 0.652436 | 0 | 0 | 0 | 0 | 0 | i12 pass 2 2.97157× |
| I | tiny | fast | 0.626651 | 0.577993 | 0 | 0 | 0 | 0 | 0 | i12 pass 2 3.64344× |
| I+J | source | solve | 22.5395 | 22.1964 | 24 | 24 | 24 | 24 | 24 | i9 pass 1 0.0838287× |
| I+J | source | best | 9.9387 | 10.0102 | 24 | 24 | 24 | 24 | 9 | j6 pass 2 0.350313× |
| I+J | source | native | 1.09093 | 1.18731 | 12 | 15 | 8 | 4 | 0 | j3 pass 1 1.23171× |
| I+J | source | checked | 0.629482 | 0.660646 | 5 | 4 | 4 | 0 | 0 | j9 pass 2 3.40302× |
| I+J | source | fast | 0.594671 | 0.58739 | 3 | 2 | 2 | 0 | 0 | j7 pass 1 3.81974× |
| I+J | uniform | solve | 19.8171 | 19.5518 | 24 | 24 | 24 | 24 | 24 | i11 pass 2 0.0890209× |
| I+J | uniform | best | 9.0157 | 8.71198 | 24 | 24 | 24 | 24 | 8 | j12 pass 2 0.354418× |
| I+J | uniform | native | 1.14523 | 1.15316 | 15 | 13 | 10 | 3 | 0 | j3 pass 1 1.25248× |
| I+J | uniform | checked | 0.713347 | 0.733813 | 6 | 5 | 5 | 1 | 0 | j9 pass 2 3.3535× |
| I+J | uniform | fast | 0.60787 | 0.613492 | 4 | 3 | 3 | 0 | 0 | i5 pass 2 4.345× |
| I+J | tiny | solve | 13.2541 | 12.3488 | 24 | 24 | 24 | 24 | 23 | i12 pass 2 0.116275× |
| I+J | tiny | best | 13.1275 | 12.1164 | 24 | 24 | 24 | 24 | 23 | i12 pass 2 0.116275× |
| I+J | tiny | native | 1.80497 | 1.70579 | 24 | 24 | 24 | 1 | 0 | i12 pass 2 0.792929× |
| I+J | tiny | checked | 0.620942 | 0.625942 | 0 | 0 | 0 | 0 | 0 | i12 pass 2 2.97157× |
| I+J | tiny | fast | 0.631091 | 0.592945 | 0 | 0 | 0 | 0 | 0 | i12 pass 2 3.64344× |

## First calculation with bytes in memory

Arithmetic means of per-file medians.

| Panel | Input | Pass | solve | control | best | automatic | native |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| J | source | 1 | 43.611896 | 15.001483 | 14.652209 | 1.595906 | 1.768590 |
| J | source | 2 | 45.295003 | 13.552430 | 13.483708 | 1.569264 | 1.814104 |
| J | uniform | 1 | 48.896573 | 18.992635 | 18.440667 | 2.297042 | 2.711958 |
| J | uniform | 2 | 49.921764 | 17.984358 | 17.954326 | 2.286503 | 2.730125 |
| J | tiny | 1 | 0.006368 | 0.610128 | 0.005517 | 0.036722 | 0.349392 |
| J | tiny | 2 | 0.006569 | 0.715261 | 0.005941 | 0.038677 | 0.370733 |
| I | source | 1 | 47.240417 | 19.350740 | 19.350740 | 1.813243 | 2.117076 |
| I | source | 2 | 48.918254 | 21.950413 | 21.701448 | 1.934396 | 2.276917 |
| I | uniform | 1 | 47.892313 | 19.709920 | 19.561736 | 2.070663 | 2.415830 |
| I | uniform | 2 | 48.211493 | 19.613351 | 19.546226 | 2.144653 | 2.563962 |
| I | tiny | 1 | 0.006097 | 0.508386 | 0.005792 | 0.030493 | 0.310771 |
| I | tiny | 2 | 0.006524 | 0.550274 | 0.006118 | 0.034833 | 0.328805 |
| I+J | source | 1 | 45.426156 | 17.176111 | 17.001474 | 1.704575 | 1.942833 |
| I+J | source | 2 | 47.106629 | 17.751422 | 17.592578 | 1.751830 | 2.045510 |
| I+J | uniform | 1 | 48.394443 | 19.351278 | 19.001201 | 2.183852 | 2.563894 |
| I+J | uniform | 2 | 49.066628 | 18.798854 | 18.750276 | 2.215578 | 2.647043 |
| I+J | tiny | 1 | 0.006233 | 0.559257 | 0.005655 | 0.033608 | 0.330082 |
| I+J | tiny | 2 | 0.006547 | 0.632767 | 0.006029 | 0.036755 | 0.349769 |

Ratios divide control time by automatic time. Above one favors ByteStep. Wins use a strict inequality. Both counts files that won on both passes. Worst shows the largest automatic time divided by its control. A worst ratio below one means the entire group improved.

| Panel | Input | Control | Pass 1 | Pass 2 | Wins 1 | Wins 2 | Both | Both >2× | Both >10× | Worst |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| J | source | solve | 27.3274 | 28.8639 | 12 | 12 | 12 | 12 | 12 | j9 pass 1 0.0611615× |
| J | source | best | 9.18112 | 8.59238 | 9 | 10 | 9 | 7 | 4 | j6 pass 2 2.93078× |
| J | source | native | 1.1082 | 1.15602 | 5 | 7 | 3 | 2 | 0 | j3 pass 1 1.36906× |
| J | uniform | solve | 21.2868 | 21.8332 | 12 | 12 | 12 | 12 | 12 | j6 pass 1 0.0755339× |
| J | uniform | best | 8.02801 | 7.85231 | 11 | 11 | 11 | 8 | 5 | j12 pass 2 2.92026× |
| J | uniform | native | 1.18063 | 1.19402 | 7 | 6 | 5 | 3 | 1 | j3 pass 1 1.44079× |
| J | tiny | solve | 0.173414 | 0.169848 | 0 | 0 | 0 | 0 | 0 | j2 pass 1 7.76938× |
| J | tiny | best | 0.150245 | 0.153602 | 0 | 0 | 0 | 0 | 0 | j12 pass 2 16.104× |
| J | tiny | native | 9.51446 | 9.58529 | 12 | 12 | 12 | 12 | 1 | j8 pass 1 0.122004× |
| I | source | solve | 26.053 | 25.2886 | 12 | 12 | 12 | 12 | 12 | i9 pass 1 0.0798948× |
| I | source | best | 10.6719 | 11.2187 | 12 | 11 | 11 | 9 | 6 | i7 pass 2 1.09883× |
| I | source | native | 1.16756 | 1.17707 | 5 | 8 | 4 | 3 | 0 | i12 pass 2 1.07076× |
| I | uniform | solve | 23.129 | 22.4799 | 12 | 12 | 12 | 12 | 12 | i11 pass 2 0.0863803× |
| I | uniform | best | 9.44709 | 9.11394 | 12 | 12 | 12 | 9 | 3 | i4 pass 1 0.606626× |
| I | uniform | native | 1.16669 | 1.19551 | 7 | 8 | 5 | 3 | 0 | i4 pass 1 1.16191× |
| I | tiny | solve | 0.199955 | 0.187302 | 0 | 0 | 0 | 0 | 0 | i12 pass 2 11.2748× |
| I | tiny | best | 0.189942 | 0.175634 | 0 | 0 | 0 | 0 | 0 | i12 pass 2 11.2748× |
| I | tiny | native | 10.1915 | 9.43941 | 12 | 12 | 12 | 12 | 5 | i12 pass 2 0.169352× |
| I+J | source | solve | 26.6496 | 26.89 | 24 | 24 | 24 | 24 | 24 | i9 pass 1 0.0798948× |
| I+J | source | best | 9.97403 | 10.0424 | 21 | 21 | 20 | 16 | 10 | j6 pass 2 2.93078× |
| I+J | source | native | 1.13978 | 1.16764 | 10 | 15 | 7 | 5 | 0 | j3 pass 1 1.36906× |
| I+J | uniform | solve | 22.1601 | 22.1462 | 24 | 24 | 24 | 24 | 24 | i11 pass 2 0.0863803× |
| I+J | uniform | best | 8.70077 | 8.46293 | 23 | 23 | 23 | 17 | 8 | j12 pass 2 2.92026× |
| I+J | uniform | native | 1.17402 | 1.19474 | 14 | 14 | 10 | 6 | 1 | j3 pass 1 1.44079× |
| I+J | tiny | solve | 0.185455 | 0.178119 | 0 | 0 | 0 | 0 | 0 | i12 pass 2 11.2748× |
| I+J | tiny | best | 0.168254 | 0.164042 | 0 | 0 | 0 | 0 | 0 | j12 pass 2 16.104× |
| I+J | tiny | native | 9.82162 | 9.51617 | 24 | 24 | 24 | 24 | 6 | i12 pass 2 0.169352× |

## Does the extra analysis pay for itself?

Group by the route actually used. Each row gives the number of files, then the mean forced native and automatic calculation times with bytes ready. A positive difference means automatic mode saved time. The native subset includes unsuccessful table searches. Differences also include timing variability.

| Panel | Input | Pass | Route | Files | Native ms | Automatic ms | Saved ms | Ratio |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| J | source | 1 | table | 4 | 1.350750 | 0.763385 | 0.587365 | 1.76942 |
| J | source | 1 | native | 8 | 1.977510 | 2.012167 | -0.034656 | 0.982777 |
| J | source | 2 | table | 4 | 1.579688 | 0.810698 | 0.768990 | 1.94855 |
| J | source | 2 | native | 8 | 1.931312 | 1.948547 | -0.017234 | 0.991155 |
| J | uniform | 1 | table | 4 | 1.957114 | 0.716448 | 1.240666 | 2.73169 |
| J | uniform | 1 | native | 8 | 3.089380 | 3.087339 | 0.002041 | 1.00066 |
| J | uniform | 2 | table | 4 | 2.043021 | 0.707354 | 1.335667 | 2.88826 |
| J | uniform | 2 | native | 8 | 3.073677 | 3.076078 | -0.002401 | 0.999219 |
| J | tiny | 1 | direct | 12 | 0.349392 | 0.036722 | 0.312670 | 9.51446 |
| J | tiny | 2 | direct | 12 | 0.370733 | 0.038677 | 0.332055 | 9.58529 |
| I | source | 1 | table | 5 | 1.474391 | 0.702975 | 0.771417 | 2.09736 |
| I | source | 1 | native | 7 | 2.576137 | 2.606292 | -0.030155 | 0.98843 |
| I | source | 2 | table | 5 | 1.317642 | 0.714783 | 0.602858 | 1.84341 |
| I | source | 2 | native | 7 | 2.962113 | 2.805548 | 0.156565 | 1.05581 |
| I | uniform | 1 | table | 5 | 1.415642 | 0.570516 | 0.845125 | 2.48133 |
| I | uniform | 1 | native | 7 | 3.130250 | 3.142196 | -0.011946 | 0.996198 |
| I | uniform | 2 | table | 5 | 1.700292 | 0.602142 | 1.098150 | 2.82374 |
| I | uniform | 2 | native | 7 | 3.180869 | 3.246446 | -0.065577 | 0.9798 |
| I | tiny | 1 | direct | 12 | 0.310771 | 0.030493 | 0.280278 | 10.1915 |
| I | tiny | 2 | direct | 12 | 0.328805 | 0.034833 | 0.293972 | 9.43941 |
| I+J | source | 1 | table | 9 | 1.419440 | 0.729824 | 0.689616 | 1.94491 |
| I+J | source | 1 | native | 15 | 2.256869 | 2.289425 | -0.032556 | 0.98578 |
| I+J | source | 2 | table | 9 | 1.434107 | 0.757412 | 0.676695 | 1.89343 |
| I+J | source | 2 | native | 15 | 2.412353 | 2.348480 | 0.063872 | 1.0272 |
| I+J | uniform | 1 | table | 9 | 1.656296 | 0.635375 | 1.020921 | 2.6068 |
| I+J | uniform | 1 | native | 15 | 3.108453 | 3.112939 | -0.004486 | 0.998559 |
| I+J | uniform | 2 | table | 9 | 1.852616 | 0.648903 | 1.203713 | 2.855 |
| I+J | uniform | 2 | native | 15 | 3.123700 | 3.155583 | -0.031883 | 0.989896 |
| I+J | tiny | 1 | direct | 24 | 0.330082 | 0.033608 | 0.296474 | 9.82162 |
| I+J | tiny | 2 | direct | 24 | 0.349769 | 0.036755 | 0.313014 | 9.51617 |

## Individual files

Each ratio is the smaller of the two pass ratios. Input reading is included for the first two comparisons. The remaining comparisons start with the bytes in memory. A table or sparse suffix gives the number of control states.

| File | Input | Route 1 | Route 2 | Python | Fast C | Ready Python | Ready native |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| [j1](../unseen/j1.py) | source | table-1 | table-1 | 8.46957 | 0.986566 | 5.12375 | 4.94765 |
| [j1](../unseen/j1.py) | uniform | table-1 | table-1 | 10.9897 | 1.05234 | 14.5702 | 14.6545 |
| [j1](../unseen/j1.py) | tiny | direct | direct | 12.5066 | 0.63393 | 0.161349 | 9.90279 |
| [j2](../unseen/j2.py) | source | table-3 | table-3 | 4.96221 | 0.78587 | 1.58971 | 1.60825 |
| [j2](../unseen/j2.py) | uniform | table-3 | table-3 | 5.85583 | 0.896129 | 1.91227 | 2.18018 |
| [j2](../unseen/j2.py) | tiny | direct | direct | 11.9889 | 0.563121 | 0.123552 | 8.94395 |
| [j3](../unseen/j3.py) | source | table-2 | table-2 | 3.18187 | 0.400346 | 0.989151 | 0.730428 |
| [j3](../unseen/j3.py) | uniform | table-2 | table-2 | 3.23148 | 0.412453 | 1.06951 | 0.694064 |
| [j3](../unseen/j3.py) | tiny | direct | direct | 11.8015 | 0.714411 | 0.152897 | 9.9934 |
| [j4](../unseen/j4.py) | source | native | native | 10.7225 | 0.647293 | 10.8456 | 0.901611 |
| [j4](../unseen/j4.py) | uniform | native | native | 13.1862 | 0.724202 | 13.9056 | 0.950039 |
| [j4](../unseen/j4.py) | tiny | direct | direct | 13.2386 | 0.625307 | 0.142082 | 8.84022 |
| [j5](../unseen/j5.py) | source | table-1 | table-1 | 12.5852 | 0.865359 | 16.0576 | 4.12752 |
| [j5](../unseen/j5.py) | uniform | table-1 | table-1 | 10.3138 | 0.788748 | 18.7515 | 4.48383 |
| [j5](../unseen/j5.py) | tiny | direct | direct | 13.0682 | 0.626901 | 0.291667 | 11.6537 |
| [j6](../unseen/j6.py) | source | native | native | 2.85459 | 0.343803 | 0.341207 | 0.994796 |
| [j6](../unseen/j6.py) | uniform | native | native | 2.84428 | 0.706322 | 2.31248 | 1.00052 |
| [j6](../unseen/j6.py) | tiny | direct | direct | 10.6236 | 0.530135 | 0.0846253 | 9.48855 |
| [j7](../unseen/j7.py) | source | native | native | 3.37807 | 0.261798 | 1.42702 | 0.991177 |
| [j7](../unseen/j7.py) | uniform | native | native | 3.48962 | 0.2684 | 1.46245 | 1.0156 |
| [j7](../unseen/j7.py) | tiny | direct | direct | 12.976 | 0.645322 | 0.106623 | 9.12551 |
| [j8](../unseen/j8.py) | source | native | native | 15.2274 | 0.704532 | 17.0671 | 0.996458 |
| [j8](../unseen/j8.py) | uniform | native | native | 14.2724 | 0.719065 | 15.0931 | 0.933604 |
| [j8](../unseen/j8.py) | tiny | direct | direct | 11.7611 | 0.583389 | 0.165401 | 8.19647 |
| [j9](../unseen/j9.py) | source | native | native | 6.79713 | 0.288483 | 5.941 | 0.972388 |
| [j9](../unseen/j9.py) | uniform | native | native | 7.26705 | 0.312154 | 7.0412 | 0.993028 |
| [j9](../unseen/j9.py) | tiny | direct | direct | 11.1261 | 0.492455 | 0.14759 | 8.84497 |
| [j10](../unseen/j10.py) | source | native | native | 19.3564 | 0.345516 | 22.6905 | 0.960368 |
| [j10](../unseen/j10.py) | uniform | native | native | 17.556 | 0.622972 | 18.2089 | 0.980261 |
| [j10](../unseen/j10.py) | tiny | direct | direct | 10.8132 | 0.513162 | 0.219036 | 8.32938 |
| [j11](../unseen/j11.py) | source | native | native | 7.82498 | 0.432801 | 6.89894 | 0.951244 |
| [j11](../unseen/j11.py) | uniform | native | native | 5.43245 | 0.660772 | 4.6652 | 0.979088 |
| [j11](../unseen/j11.py) | tiny | direct | direct | 11.8046 | 0.54633 | 0.180505 | 9.21846 |
| [j12](../unseen/j12.py) | source | native | native | 2.95549 | 0.391103 | 0.585028 | 0.982711 |
| [j12](../unseen/j12.py) | uniform | native | native | 2.82153 | 0.385549 | 0.342435 | 0.96609 |
| [j12](../unseen/j12.py) | tiny | direct | direct | 13.5721 | 0.662098 | 0.0620964 | 9.87072 |
| [i1](../examples/i1.py) | source | sparse-1 | sparse-1 | 8.84074 | 1.1038 | 2.80362 | 6.98486 |
| [i1](../examples/i1.py) | uniform | sparse-1 | sparse-1 | 6.71805 | 0.980676 | 3.84056 | 8.52437 |
| [i1](../examples/i1.py) | tiny | direct | direct | 13.2447 | 0.64316 | 0.13422 | 11.2965 |
| [i2](../examples/i2.py) | source | table-2 | table-2 | 4.96703 | 0.76858 | 1.5444 | 1.45635 |
| [i2](../examples/i2.py) | uniform | table-2 | table-2 | 5.62596 | 0.880239 | 1.93655 | 1.79099 |
| [i2](../examples/i2.py) | tiny | direct | direct | 13.4692 | 0.619691 | 0.105023 | 10.0212 |
| [i3](../examples/i3.py) | source | table-1 | table-1 | 14.4848 | 0.878232 | 22.2548 | 4.1611 |
| [i3](../examples/i3.py) | uniform | table-1 | table-1 | 15.1931 | 0.850597 | 24.7284 | 4.91517 |
| [i3](../examples/i3.py) | tiny | direct | direct | 10.6558 | 0.594847 | 0.174107 | 9.34365 |
| [i4](../examples/i4.py) | source | native | native | 3.05582 | 0.534566 | 1.14618 | 0.990118 |
| [i4](../examples/i4.py) | uniform | native | native | 3.78093 | 0.472577 | 1.64846 | 0.860654 |
| [i4](../examples/i4.py) | tiny | direct | direct | 12.9559 | 0.557819 | 0.200898 | 12.8668 |
| [i5](../examples/i5.py) | source | native | native | 9.76343 | 0.375198 | 10.173 | 0.984641 |
| [i5](../examples/i5.py) | uniform | native | native | 7.77005 | 0.230149 | 7.48214 | 0.989156 |
| [i5](../examples/i5.py) | tiny | direct | direct | 12.0866 | 0.57398 | 0.19633 | 9.21485 |
| [i6](../examples/i6.py) | source | sparse-2 | sparse-2 | 6.15858 | 1.03473 | 3.084 | 2.34512 |
| [i6](../examples/i6.py) | uniform | sparse-2 | sparse-2 | 7.84715 | 1.3162 | 3.7398 | 4.45905 |
| [i6](../examples/i6.py) | tiny | direct | direct | 12.0185 | 0.517951 | 0.16364 | 11.6072 |
| [i7](../examples/i7.py) | source | table-2 | table-2 | 3.05626 | 0.70343 | 0.910057 | 0.981586 |
| [i7](../examples/i7.py) | uniform | table-2 | table-2 | 3.78626 | 1.03203 | 1.91575 | 1.65121 |
| [i7](../examples/i7.py) | tiny | direct | direct | 10.6336 | 0.546277 | 0.189439 | 8.39384 |
| [i8](../examples/i8.py) | source | native | native | 13.0871 | 0.639771 | 14.2034 | 0.988277 |
| [i8](../examples/i8.py) | uniform | native | native | 11.9606 | 0.283888 | 12.1456 | 0.995422 |
| [i8](../examples/i8.py) | tiny | direct | direct | 13.3871 | 0.615873 | 0.238046 | 9.54976 |
| [i9](../examples/i9.py) | source | native | native | 6.50032 | 0.309505 | 5.85582 | 0.99909 |
| [i9](../examples/i9.py) | uniform | native | native | 7.00221 | 0.316572 | 6.21072 | 0.974537 |
| [i9](../examples/i9.py) | tiny | direct | direct | 13.1672 | 0.584574 | 0.158418 | 9.54845 |
| [i10](../examples/i10.py) | source | native | native | 14.8022 | 0.755111 | 16.9123 | 0.958005 |
| [i10](../examples/i10.py) | uniform | native | native | 15.3573 | 0.747162 | 16.0019 | 0.977891 |
| [i10](../examples/i10.py) | tiny | direct | direct | 12.2565 | 0.657283 | 0.216718 | 10.083 |
| [i11](../examples/i11.py) | source | native | native | 12.925 | 0.675013 | 13.3274 | 0.993212 |
| [i11](../examples/i11.py) | uniform | native | native | 9.31031 | 0.670067 | 9.24194 | 0.94788 |
| [i11](../examples/i11.py) | tiny | direct | direct | 13.0117 | 0.655559 | 0.204441 | 8.21385 |
| [i12](../examples/i12.py) | source | native | native | 11.2708 | 0.610766 | 11.4605 | 0.933915 |
| [i12](../examples/i12.py) | uniform | native | native | 9.28065 | 0.628386 | 9.37478 | 0.900911 |
| [i12](../examples/i12.py) | tiny | direct | direct | 8.60032 | 0.274466 | 0.088693 | 5.90487 |
