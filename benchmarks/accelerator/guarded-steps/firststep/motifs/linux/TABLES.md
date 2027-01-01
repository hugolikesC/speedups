# Verified repetitions on Debian ARM64

The [audit](../audit.py) reconstructs each result from [two passes](measurements) using the [plan](../PLAN.md). CPython 3.13.5, cc (Debian 14.2.0-19) 14.2.0, rustc 1.100.1 (20ddd0171 2026-11-25), Linux 6.12.111+deb13-cloud-arm64 aarch64.

| Component | SHA-256 |
| --- | --- |
| previous | `056bfa5f3854cf3d739091d8ff7dde36de0351c1e4ad8d6847c0b8af28119df4` |
| command | `54f6be8df7498bccd1638d4e135bf2804f7f8dc49def8cb175da174e5978f474` |
| new | `0d6bef87d19ce651fa666879ebd0e3bfac5134073815ce292482bec879b308e5` |
| combined | `40b1fb75ea9bfbc850f981e4c92a1255cc6a076c6c31e1d44c243a6c2ea0e8e0` |

## Decisions for twelve new programs

The primary mode is repeat. Both counts problems strictly over the individual threshold in both passes. The 10× call diagnostic excludes import. The other module tests include it.

| Comparison | Total 1 | Total 2 | Both | Required | Decision |
| --- | ---: | ---: | ---: | ---: | --- |
| Previous module | 6.95902 | 5.04153 | 11 | 8 | pass |
| Call alone 10× | 22.895 | 14.1026 | 11 | 8 | pass |
| Ready Python 2× | 104.802 | 73.6915 | 12 | 9 | pass |
| Ready Python 10× | 104.802 | 73.6915 | 9 | 8 | pass |

## Bytes with skipped updates

New N programs only. Full state and polynomial count the files using routes 60 and 61. Every skipped byte was still checked. Fallback cost flags refer to total first-answer time against the earlier module. Flag a ratio strictly below 0.95 in damaged or uniform.

| Mode | Pass | Full state | Polynomial | Bytes | Updates skipped | Fallback cost |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| short | 1 | 0 | 0 | 768 | 0 | n/a |
| short | 2 | 0 | 0 | 768 | 0 | n/a |
| repeat | 1 | 3 | 9 | 12,000,000 | 11,998,855 | n/a |
| repeat | 2 | 2 | 10 | 12,000,000 | 11,996,871 | n/a |
| mixed | 1 | 3 | 9 | 12,000,000 | 11,899,473 | n/a |
| mixed | 2 | 2 | 10 | 12,000,000 | 11,826,548 | n/a |
| damaged | 1 | 0 | 0 | 12,000,000 | 0 | clear |
| damaged | 2 | 0 | 0 | 12,000,000 | 0 | clear |
| uniform | 1 | 0 | 0 | 12,000,000 | 0 | clear |
| uniform | 2 | 0 | 0 | 12,000,000 | 0 | clear |
| large | 1 | 3 | 9 | 48,000,000 | 47,998,939 | n/a |
| large | 2 | 2 | 10 | 48,000,000 | 47,997,159 | n/a |

## Cost per job

Each time is an arithmetic mean of per-program medians of three observations, in milliseconds. Best selects the quicker of solve and control separately per job and clock. Old is FirstStep 0.2.0. New adds proof of repeated blocks. The in-process clock includes import and the first call paired within each observation. Import and call columns are medians of separate intervals. Direct uses the 0.2.0 command. Combined uses the single new executable. Checked and fast are dedicated prebuilt C controls.

### First answer

| Panel | Mode | Pass | solve | control | best | old | new | old_import | new_import | old_call | new_call |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| N | short | 1 | 0.007430 | 0.352957 | 0.006847 | 0.248660 | 0.247836 | 0.203493 | 0.204224 | 0.044820 | 0.042451 |
| N | short | 2 | 0.006826 | 0.345264 | 0.006212 | 0.198061 | 0.204126 | 0.157926 | 0.162596 | 0.039957 | 0.040620 |
| N | repeat | 1 | 56.488416 | 28.208021 | 26.948368 | 1.789408 | 0.257135 | 0.171238 | 0.183999 | 1.616633 | 0.070611 |
| N | repeat | 2 | 63.211435 | 29.967121 | 28.095977 | 1.922159 | 0.381265 | 0.201958 | 0.248423 | 1.720801 | 0.122021 |
| N | mixed | 1 | 57.082805 | 28.252354 | 26.887761 | 1.823645 | 0.548226 | 0.170570 | 0.171265 | 1.647101 | 0.381216 |
| N | mixed | 2 | 60.540747 | 33.220443 | 31.747824 | 2.018469 | 0.776521 | 0.191722 | 0.229652 | 1.829273 | 0.514147 |
| N | damaged | 1 | 56.873385 | 28.344040 | 27.194159 | 1.773497 | 1.774112 | 0.167773 | 0.171998 | 1.604635 | 1.601798 |
| N | damaged | 2 | 57.047649 | 29.442370 | 27.746061 | 1.800988 | 1.799057 | 0.165691 | 0.164924 | 1.634418 | 1.633567 |
| N | uniform | 1 | 59.660940 | 31.126096 | 30.007500 | 2.694049 | 2.637735 | 0.183314 | 0.178010 | 2.508444 | 2.455310 |
| N | uniform | 2 | 58.560142 | 30.619231 | 29.295096 | 2.638404 | 2.626550 | 0.174823 | 0.178822 | 2.463297 | 2.450887 |
| N | large | 1 | 233.972204 | 126.547086 | 117.570432 | 5.795364 | 0.391324 | 0.233419 | 0.246921 | 5.564560 | 0.141936 |
| N | large | 2 | 234.961337 | 122.262281 | 115.928396 | 5.860382 | 0.389700 | 0.222767 | 0.226371 | 5.641819 | 0.159718 |
| K | repeat | 1 | 44.399829 | 7.107733 | 5.034323 | 0.635025 | 0.235599 | 0.162891 | 0.167738 | 0.470172 | 0.068292 |
| K | repeat | 2 | 45.732797 | 7.411563 | 5.443623 | 0.714987 | 0.270929 | 0.184820 | 0.184300 | 0.527382 | 0.087900 |
| L | repeat | 1 | 56.135356 | 18.309222 | 18.309222 | 0.957166 | 0.237613 | 0.167191 | 0.167400 | 0.787609 | 0.069276 |
| L | repeat | 2 | 56.824083 | 19.279773 | 19.279773 | 0.954008 | 0.256204 | 0.169492 | 0.174715 | 0.777982 | 0.081393 |
| M | repeat | 1 | 66.674459 | 13.364095 | 12.431859 | 1.436761 | 0.260174 | 0.189016 | 0.177165 | 1.246238 | 0.081338 |
| M | repeat | 2 | 68.957033 | 15.915316 | 13.475968 | 1.404077 | 0.301874 | 0.181211 | 0.192773 | 1.229442 | 0.108213 |
| Prior | repeat | 1 | 55.736548 | 12.927017 | 11.925135 | 1.009651 | 0.244462 | 0.173033 | 0.170767 | 0.834673 | 0.072968 |
| Prior | repeat | 2 | 57.171304 | 14.202217 | 12.733121 | 1.024358 | 0.276336 | 0.178508 | 0.183929 | 0.844936 | 0.092502 |

### Process launch to exit

| Panel | Mode | Pass | solve | control | best | old | new | direct | combined | checked | fast |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| N | short | 1 | 5.933241 | 6.486136 | 5.823004 | 5.617504 | 5.793736 | 0.518447 | 0.490883 | 0.318456 | 0.288491 |
| N | short | 2 | 5.066488 | 5.442050 | 5.051259 | 4.464047 | 4.491296 | 0.387065 | 0.394332 | 0.233820 | 0.240264 |
| N | repeat | 1 | 61.873080 | 33.753741 | 32.467705 | 6.316867 | 4.839010 | 2.227028 | 0.635711 | 1.715770 | 1.362696 |
| N | repeat | 2 | 69.712314 | 36.201838 | 34.295305 | 6.896107 | 6.554579 | 2.347989 | 0.733796 | 1.972300 | 1.467931 |
| N | mixed | 1 | 62.500066 | 33.598546 | 32.186796 | 6.385820 | 5.085229 | 2.205128 | 0.974738 | 1.740321 | 1.376968 |
| N | mixed | 2 | 66.274922 | 40.631999 | 38.831755 | 6.749902 | 6.301223 | 2.707050 | 1.457748 | 2.075629 | 1.748236 |
| N | damaged | 1 | 62.186447 | 33.778912 | 32.627164 | 6.350028 | 6.310805 | 2.172191 | 2.213704 | 1.709702 | 1.372898 |
| N | damaged | 2 | 62.346196 | 34.779051 | 33.071605 | 6.245345 | 6.279970 | 2.165680 | 2.186905 | 1.735665 | 1.378263 |
| N | uniform | 1 | 65.407251 | 36.721941 | 35.628360 | 7.313492 | 7.416324 | 3.171089 | 3.006672 | 2.547440 | 2.226398 |
| N | uniform | 2 | 64.383095 | 36.312672 | 34.956240 | 7.226041 | 7.256089 | 3.090226 | 3.060069 | 2.540996 | 2.190819 |
| N | large | 1 | 240.343962 | 133.958371 | 124.262001 | 11.214315 | 5.691665 | 7.409212 | 1.381557 | 6.544880 | 4.722026 |
| N | large | 2 | 241.797124 | 128.648620 | 122.401631 | 11.248033 | 5.786920 | 6.912521 | 1.392240 | 6.334337 | 4.908988 |
| K | repeat | 1 | 49.744481 | 12.375979 | 10.307671 | 5.039237 | 4.760424 | 0.975101 | 0.602738 | 1.055823 | 1.006547 |
| K | repeat | 2 | 51.227961 | 12.821661 | 10.860616 | 5.244954 | 4.975547 | 1.129559 | 0.622140 | 1.131698 | 1.073479 |
| L | repeat | 1 | 61.575925 | 23.737712 | 23.737712 | 5.467727 | 4.731819 | 1.372474 | 0.630474 | 1.198125 | 1.091148 |
| L | repeat | 2 | 62.317597 | 24.868900 | 24.868900 | 5.441460 | 4.812244 | 1.358053 | 0.635111 | 1.177229 | 1.069613 |
| M | repeat | 1 | 72.306596 | 19.492972 | 18.421585 | 6.155510 | 4.972963 | 1.894206 | 0.678005 | 1.567038 | 1.248479 |
| M | repeat | 2 | 74.896273 | 22.195660 | 19.594674 | 6.192473 | 5.028031 | 1.889328 | 0.711892 | 1.495810 | 1.240075 |
| Prior | repeat | 1 | 61.209001 | 18.535554 | 17.488989 | 5.554158 | 4.821735 | 1.413927 | 0.637072 | 1.273662 | 1.115392 |
| Prior | repeat | 2 | 62.813944 | 19.962074 | 18.441397 | 5.626296 | 4.938607 | 1.458980 | 0.656381 | 1.268246 | 1.127722 |

## Relative times

Divide total baseline time by total candidate time for each pass. Values above one favor the candidate. Both counts the same files winning on both passes, using strict thresholds. Worst gives the largest candidate time divided by its baseline. A worst ratio below one means every comparison improved.

### In process

| Panel | Mode | Baseline | Candidate | Pass 1 | Pass 2 | Wins 1 | Wins 2 | Both | Both >2× | Both >10× | Worst |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| N | short | old | new | 1.00332 | 0.970287 | 8 | 4 | 3 | 0 | 0 | n5 pass 1 1.79821× |
| N | short | solve | new | 0.0299782 | 0.0334414 | 0 | 0 | 0 | 0 | 0 | n5 pass 1 86.6263× |
| N | short | control | new | 1.42416 | 1.69143 | 4 | 4 | 4 | 1 | 1 | n4 pass 2 69.3338× |
| N | short | best | new | 0.0276255 | 0.030431 | 0 | 0 | 0 | 0 | 0 | n5 pass 1 86.6263× |
| N | short | best | new_call | 0.161283 | 0.152923 | 0 | 0 | 0 | 0 | 0 | n11 pass 2 14.3725× |
| N | short | old_call | new_call | 1.0558 | 0.98368 | 11 | 9 | 8 | 0 | 0 | n11 pass 2 1.51759× |
| N | short | old_import | new_import | 0.996419 | 0.97128 | 5 | 4 | 3 | 0 | 0 | n5 pass 1 1.93204× |
| N | repeat | old | new | 6.95902 | 5.04153 | 12 | 11 | 11 | 11 | 0 | n10 pass 2 1.71955× |
| N | repeat | solve | new | 219.684 | 165.794 | 12 | 12 | 12 | 12 | 12 | n10 pass 2 0.009466× |
| N | repeat | control | new | 109.701 | 78.5992 | 12 | 12 | 12 | 11 | 9 | n4 pass 2 0.731422× |
| N | repeat | best | new | 104.802 | 73.6915 | 12 | 12 | 12 | 11 | 9 | n4 pass 2 0.731422× |
| N | repeat | best | new_call | 381.646 | 230.256 | 12 | 12 | 12 | 12 | 10 | n4 pass 2 0.195309× |
| N | repeat | old_call | new_call | 22.895 | 14.1026 | 12 | 12 | 12 | 11 | 11 | n10 pass 2 0.856182× |
| N | repeat | old_import | new_import | 0.930648 | 0.812962 | 3 | 5 | 1 | 0 | 0 | n10 pass 2 2.5121× |
| N | mixed | old | new | 3.32645 | 2.59938 | 11 | 11 | 11 | 10 | 0 | n10 pass 2 1.36435× |
| N | mixed | solve | new | 104.123 | 77.9641 | 12 | 12 | 12 | 12 | 12 | n8 pass 2 0.0249219× |
| N | mixed | control | new | 51.5342 | 42.7811 | 12 | 12 | 12 | 11 | 9 | n4 pass 1 0.566546× |
| N | mixed | best | new | 49.0451 | 40.8847 | 12 | 12 | 12 | 11 | 9 | n4 pass 1 0.566546× |
| N | mixed | best | new_call | 70.5316 | 61.7486 | 12 | 12 | 12 | 12 | 9 | n4 pass 1 0.39872× |
| N | mixed | old_call | new_call | 4.32065 | 3.55788 | 11 | 11 | 11 | 11 | 0 | n10 pass 1 1.50076× |
| N | mixed | old_import | new_import | 0.995939 | 0.834839 | 6 | 7 | 2 | 0 | 0 | n8 pass 2 1.93869× |
| N | damaged | old | new | 0.999653 | 1.00107 | 7 | 6 | 4 | 0 | 0 | n10 pass 1 1.12009× |
| N | damaged | solve | new | 32.0574 | 31.7098 | 12 | 12 | 12 | 12 | 12 | n6 pass 2 0.0518363× |
| N | damaged | control | new | 15.9765 | 16.3654 | 11 | 11 | 11 | 10 | 8 | n4 pass 2 4.9684× |
| N | damaged | best | new | 15.3283 | 15.4226 | 11 | 11 | 11 | 10 | 8 | n4 pass 2 4.9684× |
| N | damaged | best | new_call | 16.9773 | 16.985 | 11 | 11 | 11 | 10 | 8 | n4 pass 2 4.47909× |
| N | damaged | old_call | new_call | 1.00177 | 1.00052 | 6 | 6 | 3 | 0 | 0 | n10 pass 1 1.10131× |
| N | damaged | old_import | new_import | 0.975431 | 1.00465 | 4 | 5 | 2 | 0 | 0 | n3 pass 2 1.21386× |
| N | uniform | old | new | 1.02135 | 1.00451 | 6 | 7 | 3 | 0 | 0 | n10 pass 1 1.07956× |
| N | uniform | solve | new | 22.6182 | 22.2955 | 12 | 12 | 12 | 12 | 11 | n6 pass 2 0.116054× |
| N | uniform | control | new | 11.8003 | 11.6576 | 12 | 12 | 12 | 10 | 7 | n4 pass 2 0.894383× |
| N | uniform | best | new | 11.3762 | 11.1535 | 12 | 12 | 12 | 10 | 7 | n4 pass 2 0.894383× |
| N | uniform | best | new_call | 12.2215 | 11.9529 | 12 | 12 | 12 | 10 | 8 | n4 pass 2 0.797486× |
| N | uniform | old_call | new_call | 1.02164 | 1.00506 | 7 | 5 | 2 | 0 | 0 | n10 pass 1 1.07269× |
| N | uniform | old_import | new_import | 1.02979 | 0.977633 | 7 | 6 | 3 | 0 | 0 | n7 pass 2 1.1841× |
| N | large | old | new | 14.8096 | 15.0382 | 12 | 12 | 12 | 12 | 11 | n10 pass 1 0.321973× |
| N | large | solve | new | 597.899 | 602.929 | 12 | 12 | 12 | 12 | 12 | n5 pass 2 0.00339858× |
| N | large | control | new | 323.382 | 313.734 | 12 | 12 | 12 | 12 | 11 | n4 pass 2 0.299653× |
| N | large | best | new | 300.443 | 297.481 | 12 | 12 | 12 | 12 | 11 | n4 pass 2 0.299653× |
| N | large | best | new_call | 828.335 | 725.831 | 12 | 12 | 12 | 12 | 11 | n4 pass 2 0.114834× |
| N | large | old_call | new_call | 39.2047 | 35.3236 | 12 | 12 | 12 | 12 | 11 | n10 pass 2 0.154425× |
| N | large | old_import | new_import | 0.945316 | 0.984079 | 4 | 6 | 1 | 0 | 0 | n7 pass 1 1.75532× |
| K | repeat | old | new | 2.69536 | 2.63902 | 6 | 6 | 6 | 2 | 0 | k7 pass 1 0.744458× |
| K | repeat | solve | new | 188.455 | 168.8 | 6 | 6 | 6 | 6 | 6 | k11 pass 1 0.0102416× |
| K | repeat | control | new | 30.1687 | 27.3561 | 5 | 5 | 5 | 5 | 2 | k7 pass 1 1.26802× |
| K | repeat | best | new | 21.3681 | 20.0924 | 5 | 5 | 5 | 5 | 2 | k7 pass 1 1.26802× |
| K | repeat | best | new_call | 73.718 | 61.9298 | 6 | 6 | 6 | 6 | 4 | k7 pass 1 0.303328× |
| K | repeat | old_call | new_call | 6.88477 | 5.99981 | 6 | 6 | 6 | 6 | 1 | k7 pass 2 0.356653× |
| K | repeat | old_import | new_import | 0.971107 | 1.00283 | 1 | 3 | 0 | 0 | 0 | k7 pass 1 1.1619× |
| L | repeat | old | new | 4.02826 | 3.72362 | 5 | 6 | 5 | 3 | 0 | l10 pass 1 1.11557× |
| L | repeat | solve | new | 236.247 | 221.792 | 6 | 6 | 6 | 6 | 6 | l10 pass 1 0.0303695× |
| L | repeat | control | new | 77.0549 | 75.2515 | 5 | 5 | 5 | 5 | 3 | l10 pass 1 35.4782× |
| L | repeat | best | new | 77.0549 | 75.2515 | 5 | 5 | 5 | 5 | 3 | l10 pass 1 35.4782× |
| L | repeat | best | new_call | 264.296 | 236.874 | 5 | 5 | 5 | 5 | 4 | l10 pass 1 10.1147× |
| L | repeat | old_call | new_call | 11.3692 | 9.5584 | 5 | 6 | 5 | 5 | 2 | l10 pass 1 1.2963× |
| L | repeat | old_import | new_import | 0.998756 | 0.970107 | 1 | 3 | 1 | 0 | 0 | l11 pass 2 1.22192× |
| M | repeat | old | new | 5.5223 | 4.65119 | 6 | 6 | 6 | 4 | 0 | m11 pass 2 0.593817× |
| M | repeat | solve | new | 256.268 | 228.429 | 6 | 6 | 6 | 6 | 6 | m12 pass 2 0.0136369× |
| M | repeat | control | new | 51.3659 | 52.7216 | 5 | 5 | 5 | 5 | 5 | m9 pass 2 5.16194× |
| M | repeat | best | new | 47.7828 | 44.641 | 5 | 5 | 5 | 5 | 5 | m9 pass 2 5.16194× |
| M | repeat | best | new_call | 152.842 | 124.532 | 5 | 5 | 5 | 5 | 5 | m9 pass 2 2.19878× |
| M | repeat | old_call | new_call | 15.3217 | 11.3613 | 6 | 6 | 6 | 6 | 4 | m11 pass 2 0.327277× |
| M | repeat | old_import | new_import | 1.06689 | 0.940022 | 3 | 2 | 1 | 0 | 0 | m10 pass 2 1.20094× |
| Prior | repeat | old | new | 4.13009 | 3.70693 | 17 | 18 | 17 | 9 | 0 | l10 pass 1 1.11557× |
| Prior | repeat | solve | new | 227.997 | 206.891 | 18 | 18 | 18 | 18 | 18 | l10 pass 1 0.0303695× |
| Prior | repeat | control | new | 52.8794 | 51.3948 | 15 | 15 | 15 | 15 | 10 | l10 pass 1 35.4782× |
| Prior | repeat | best | new | 48.7811 | 46.0784 | 15 | 15 | 15 | 15 | 10 | l10 pass 1 35.4782× |
| Prior | repeat | best | new_call | 163.429 | 137.653 | 16 | 16 | 16 | 16 | 13 | l10 pass 1 10.1147× |
| Prior | repeat | old_call | new_call | 11.4388 | 9.13426 | 17 | 18 | 17 | 17 | 7 | l10 pass 1 1.2963× |
| Prior | repeat | old_import | new_import | 1.01327 | 0.970525 | 5 | 8 | 2 | 0 | 0 | l11 pass 2 1.22192× |

### Whole process

| Panel | Mode | Baseline | Candidate | Pass 1 | Pass 2 | Wins 1 | Wins 2 | Both | Both >2× | Both >10× | Worst |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| N | short | direct | combined | 1.05615 | 0.981571 | 7 | 5 | 4 | 0 | 0 | n8 pass 1 1.50956× |
| N | short | best | combined | 11.8623 | 12.8097 | 12 | 12 | 12 | 12 | 10 | n9 pass 1 0.150923× |
| N | short | solve | combined | 12.0869 | 12.8483 | 12 | 12 | 12 | 12 | 10 | n9 pass 1 0.144008× |
| N | short | control | combined | 13.2132 | 13.8007 | 12 | 12 | 12 | 12 | 10 | n9 pass 1 0.150923× |
| N | short | checked | combined | 0.64874 | 0.592951 | 1 | 0 | 0 | 0 | 0 | n9 pass 1 2.98473× |
| N | short | fast | combined | 0.587699 | 0.609293 | 1 | 0 | 0 | 0 | 0 | n9 pass 1 2.82708× |
| N | short | old | new | 0.969582 | 0.993933 | 5 | 5 | 3 | 0 | 0 | n5 pass 1 1.31093× |
| N | short | best | new | 1.00505 | 1.12468 | 10 | 12 | 10 | 0 | 0 | n5 pass 1 1.48058× |
| N | short | fast | new | 0.0497936 | 0.0534954 | 0 | 0 | 0 | 0 | 0 | n5 pass 1 32.5724× |
| N | repeat | direct | combined | 3.50321 | 3.19978 | 12 | 12 | 12 | 11 | 0 | n10 pass 2 0.858471× |
| N | repeat | best | combined | 51.073 | 46.7368 | 12 | 12 | 12 | 12 | 11 | n4 pass 1 0.112482× |
| N | repeat | solve | combined | 97.3289 | 95.0023 | 12 | 12 | 12 | 12 | 12 | n6 pass 2 0.0198411× |
| N | repeat | control | combined | 53.096 | 49.335 | 12 | 12 | 12 | 12 | 11 | n4 pass 1 0.112482× |
| N | repeat | checked | combined | 2.69898 | 2.6878 | 12 | 12 | 12 | 5 | 0 | n12 pass 2 0.680338× |
| N | repeat | fast | combined | 2.14358 | 2.00046 | 12 | 12 | 12 | 3 | 0 | n2 pass 1 0.866556× |
| N | repeat | old | new | 1.3054 | 1.05211 | 12 | 11 | 11 | 0 | 0 | n10 pass 2 2.75586× |
| N | repeat | best | new | 6.70958 | 5.23227 | 12 | 11 | 11 | 9 | 3 | n10 pass 2 1.54518× |
| N | repeat | fast | new | 0.281606 | 0.223955 | 0 | 0 | 0 | 0 | 0 | n10 pass 2 16.5598× |
| N | mixed | direct | combined | 2.26228 | 1.85701 | 11 | 11 | 11 | 9 | 0 | n10 pass 2 1.25786× |
| N | mixed | best | combined | 33.021 | 26.6382 | 12 | 12 | 12 | 12 | 9 | n4 pass 1 0.149249× |
| N | mixed | solve | combined | 64.1199 | 45.4639 | 12 | 12 | 12 | 12 | 12 | n8 pass 2 0.0509809× |
| N | mixed | control | combined | 34.4693 | 27.8731 | 12 | 12 | 12 | 12 | 9 | n4 pass 1 0.149249× |
| N | mixed | checked | combined | 1.78542 | 1.42386 | 12 | 12 | 12 | 1 | 0 | n4 pass 1 0.937601× |
| N | mixed | fast | combined | 1.41265 | 1.19927 | 9 | 10 | 9 | 0 | 0 | n1 pass 2 1.26822× |
| N | mixed | old | new | 1.25576 | 1.07121 | 11 | 10 | 10 | 0 | 0 | n8 pass 2 1.74375× |
| N | mixed | best | new | 6.32947 | 6.16257 | 12 | 12 | 12 | 9 | 1 | n4 pass 1 0.820474× |
| N | mixed | fast | new | 0.270778 | 0.277444 | 0 | 0 | 0 | 0 | 0 | n2 pass 2 6.56522× |
| N | damaged | direct | combined | 0.981247 | 0.990295 | 5 | 4 | 1 | 0 | 0 | n10 pass 1 1.11812× |
| N | damaged | best | combined | 14.7387 | 15.1226 | 12 | 12 | 12 | 12 | 8 | n4 pass 2 0.362219× |
| N | damaged | solve | combined | 28.0916 | 28.5089 | 12 | 12 | 12 | 12 | 12 | n6 pass 2 0.0552082× |
| N | damaged | control | combined | 15.259 | 15.9033 | 12 | 12 | 12 | 12 | 8 | n4 pass 2 0.362219× |
| N | damaged | checked | combined | 0.772326 | 0.793663 | 3 | 3 | 3 | 0 | 0 | n12 pass 1 2.29509× |
| N | damaged | fast | combined | 0.620181 | 0.630235 | 2 | 2 | 2 | 0 | 0 | n1 pass 1 3.18026× |
| N | damaged | old | new | 1.00622 | 0.994486 | 5 | 6 | 2 | 0 | 0 | n3 pass 2 1.10348× |
| N | damaged | best | new | 5.17005 | 5.2662 | 11 | 11 | 11 | 9 | 0 | n4 pass 2 1.0958× |
| N | damaged | fast | new | 0.217547 | 0.21947 | 0 | 0 | 0 | 0 | 0 | n1 pass 1 8.57423× |
| N | uniform | direct | combined | 1.05468 | 1.00986 | 7 | 9 | 4 | 0 | 0 | n4 pass 2 1.05891× |
| N | uniform | best | combined | 11.8498 | 11.4233 | 12 | 12 | 12 | 12 | 7 | n11 pass 2 0.305906× |
| N | uniform | solve | combined | 21.754 | 21.0398 | 12 | 12 | 12 | 12 | 11 | n6 pass 2 0.110803× |
| N | uniform | control | combined | 12.2135 | 11.8666 | 12 | 12 | 12 | 12 | 7 | n11 pass 2 0.305906× |
| N | uniform | checked | combined | 0.847262 | 0.830372 | 3 | 3 | 3 | 1 | 0 | n1 pass 1 2.15413× |
| N | uniform | fast | combined | 0.740486 | 0.715938 | 2 | 2 | 2 | 0 | 0 | n1 pass 1 3.05802× |
| N | uniform | old | new | 0.986134 | 0.995859 | 7 | 6 | 3 | 0 | 0 | n9 pass 1 1.09303× |
| N | uniform | best | new | 4.80405 | 4.8175 | 12 | 12 | 12 | 9 | 0 | n4 pass 1 0.864599× |
| N | uniform | fast | new | 0.300202 | 0.301928 | 0 | 0 | 0 | 0 | 0 | n1 pass 1 8.03401× |
| N | large | direct | combined | 5.36294 | 4.96503 | 12 | 12 | 12 | 11 | 0 | n10 pass 1 0.648805× |
| N | large | best | combined | 89.9434 | 87.917 | 12 | 12 | 12 | 12 | 10 | n4 pass 1 0.194607× |
| N | large | solve | combined | 173.966 | 173.675 | 12 | 12 | 12 | 12 | 12 | n5 pass 2 0.0100901× |
| N | large | control | combined | 96.9619 | 92.404 | 12 | 12 | 12 | 12 | 10 | n4 pass 1 0.194607× |
| N | large | checked | combined | 4.73732 | 4.54974 | 12 | 12 | 12 | 12 | 1 | n11 pass 2 0.45119× |
| N | large | fast | combined | 3.4179 | 3.52596 | 12 | 12 | 12 | 9 | 0 | n1 pass 1 0.697418× |
| N | large | old | new | 1.9703 | 1.9437 | 12 | 12 | 12 | 5 | 0 | n10 pass 1 0.920936× |
| N | large | best | new | 21.8323 | 21.1514 | 12 | 12 | 12 | 11 | 8 | n4 pass 2 0.841779× |
| N | large | fast | new | 0.829639 | 0.84829 | 3 | 3 | 3 | 1 | 0 | n1 pass 1 2.47596× |
| K | repeat | direct | combined | 1.61779 | 1.8156 | 6 | 6 | 6 | 2 | 0 | k7 pass 1 0.976537× |
| K | repeat | best | combined | 17.1014 | 17.4569 | 6 | 6 | 6 | 6 | 4 | k7 pass 1 0.120829× |
| K | repeat | solve | combined | 82.5309 | 82.3415 | 6 | 6 | 6 | 6 | 6 | k11 pass 1 0.0228325× |
| K | repeat | control | combined | 20.5329 | 20.6089 | 6 | 6 | 6 | 6 | 4 | k7 pass 1 0.120829× |
| K | repeat | checked | combined | 1.75171 | 1.81904 | 6 | 6 | 6 | 1 | 0 | k10 pass 1 0.817768× |
| K | repeat | fast | combined | 1.66996 | 1.72546 | 6 | 6 | 6 | 0 | 0 | k8 pass 2 0.693355× |
| K | repeat | old | new | 1.05857 | 1.05415 | 5 | 5 | 4 | 0 | 0 | k12 pass 2 1.16046× |
| K | repeat | best | new | 2.16528 | 2.1828 | 6 | 6 | 6 | 1 | 0 | k7 pass 1 0.918911× |
| K | repeat | fast | new | 0.211441 | 0.215751 | 0 | 0 | 0 | 0 | 0 | k9 pass 1 5.65101× |
| L | repeat | direct | combined | 2.17689 | 2.13829 | 6 | 6 | 6 | 2 | 0 | l10 pass 2 0.994366× |
| L | repeat | best | combined | 37.6506 | 39.1568 | 6 | 6 | 6 | 6 | 4 | l10 pass 2 0.112598× |
| L | repeat | solve | combined | 97.6661 | 98.1207 | 6 | 6 | 6 | 6 | 6 | l10 pass 2 0.0447745× |
| L | repeat | control | combined | 37.6506 | 39.1568 | 6 | 6 | 6 | 6 | 4 | l10 pass 2 0.112598× |
| L | repeat | checked | combined | 1.90036 | 1.85358 | 5 | 5 | 5 | 2 | 0 | l10 pass 2 1.63541× |
| L | repeat | fast | combined | 1.73068 | 1.68413 | 5 | 5 | 5 | 2 | 0 | l10 pass 2 1.57101× |
| L | repeat | old | new | 1.15552 | 1.13075 | 5 | 5 | 4 | 0 | 0 | l11 pass 2 1.03133× |
| L | repeat | best | new | 5.01661 | 5.16784 | 6 | 6 | 6 | 2 | 1 | l10 pass 2 0.903308× |
| L | repeat | fast | new | 0.230598 | 0.222269 | 0 | 0 | 0 | 0 | 0 | l10 pass 2 12.6033× |
| M | repeat | direct | combined | 2.7938 | 2.65395 | 6 | 6 | 6 | 4 | 0 | m7 pass 2 0.745879× |
| M | repeat | best | combined | 27.1703 | 27.5248 | 6 | 6 | 6 | 6 | 5 | m9 pass 2 0.122565× |
| M | repeat | solve | combined | 106.646 | 105.207 | 6 | 6 | 6 | 6 | 6 | m12 pass 2 0.0244974× |
| M | repeat | control | combined | 28.7505 | 31.1784 | 6 | 6 | 6 | 6 | 5 | m9 pass 2 0.122565× |
| M | repeat | checked | combined | 2.31125 | 2.10117 | 6 | 6 | 6 | 3 | 0 | m12 pass 2 0.687086× |
| M | repeat | fast | combined | 1.8414 | 1.74194 | 6 | 6 | 6 | 0 | 0 | m12 pass 1 0.660839× |
| M | repeat | old | new | 1.2378 | 1.23159 | 6 | 5 | 5 | 0 | 0 | m11 pass 2 1.06526× |
| M | repeat | best | new | 3.70435 | 3.89709 | 6 | 6 | 6 | 4 | 0 | m9 pass 2 0.886397× |
| M | repeat | fast | new | 0.251053 | 0.246632 | 0 | 0 | 0 | 0 | 0 | m12 pass 1 4.78193× |
| Prior | repeat | direct | combined | 2.21941 | 2.22276 | 18 | 18 | 18 | 8 | 0 | l10 pass 2 0.994366× |
| Prior | repeat | best | combined | 27.4521 | 28.0956 | 18 | 18 | 18 | 18 | 13 | m9 pass 2 0.122565× |
| Prior | repeat | solve | combined | 96.0786 | 95.6973 | 18 | 18 | 18 | 18 | 18 | l10 pass 2 0.0447745× |
| Prior | repeat | control | combined | 29.0949 | 30.4123 | 18 | 18 | 18 | 18 | 13 | m9 pass 2 0.122565× |
| Prior | repeat | checked | combined | 1.99924 | 1.93218 | 17 | 17 | 17 | 6 | 0 | l10 pass 2 1.63541× |
| Prior | repeat | fast | combined | 1.75081 | 1.71809 | 17 | 17 | 17 | 2 | 0 | l10 pass 2 1.57101× |
| Prior | repeat | old | new | 1.1519 | 1.13925 | 16 | 15 | 13 | 0 | 0 | k12 pass 2 1.16046× |
| Prior | repeat | best | new | 3.62712 | 3.73413 | 18 | 18 | 18 | 7 | 1 | k7 pass 1 0.918911× |
| Prior | repeat | fast | new | 0.231326 | 0.228348 | 0 | 0 | 0 | 0 | 0 | l10 pass 2 12.6033× |

## Per-program checks

Each ratio is the lower of two pass ratios. The first three ratios include import. The fourth compares first calls after import. The last three use whole processes. Route codes are explained in the [interface guide](../README.md).

| Program | Mode | Route 1 | Route 2 | Old / new | Solve / new | Best / new | Old call / new call | Direct / combined | Best / combined | Fast C / combined |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [n1](../../../firststep/motifs/unseen/n1.py) | short | 2 | 2 | 0.915279 | 0.0253325 | 0.0253325 | 1.01526 | 1.05121 | 13.5321 | 0.654993 |
| [n1](../../../firststep/motifs/unseen/n1.py) | repeat | 61 | 61 | 8.3243 | 171.651 | 104.959 | 22.3579 | 3.86551 | 49.9449 | 1.25543 |
| [n1](../../../firststep/motifs/unseen/n1.py) | mixed | 61 | 61 | 3.99125 | 79.5543 | 48.9111 | 5.29453 | 2.42381 | 30.8743 | 0.788506 |
| [n1](../../../firststep/motifs/unseen/n1.py) | damaged | 3 | 3 | 1.00673 | 20.3464 | 12.4189 | 1.01273 | 0.990352 | 12.2954 | 0.31444 |
| [n1](../../../firststep/motifs/unseen/n1.py) | uniform | 3 | 3 | 0.986412 | 24.1716 | 12.3546 | 0.9859 | 0.96037 | 12.3976 | 0.327009 |
| [n1](../../../firststep/motifs/unseen/n1.py) | large | 61 | 61 | 14.9772 | 371.712 | 233.479 | 39.4632 | 5.11322 | 70.4289 | 1.43386 |
| [n2](../../../firststep/motifs/unseen/n2.py) | short | 2 | 2 | 0.93531 | 0.0214872 | 0.0214872 | 1.04181 | 0.984047 | 13.2305 | 0.597735 |
| [n2](../../../firststep/motifs/unseen/n2.py) | repeat | 61 | 61 | 5.92917 | 127.044 | 78.8162 | 19.4825 | 3.32225 | 38.1638 | 1.15399 |
| [n2](../../../firststep/motifs/unseen/n2.py) | mixed | 61 | 61 | 3.03308 | 65.8459 | 38.9232 | 4.31637 | 2.3104 | 29.9091 | 0.900304 |
| [n2](../../../firststep/motifs/unseen/n2.py) | damaged | 3 | 3 | 0.989653 | 21.2603 | 12.2824 | 0.992199 | 1.02031 | 12.9894 | 0.381426 |
| [n2](../../../firststep/motifs/unseen/n2.py) | uniform | 3 | 3 | 1.01608 | 20.2988 | 12.1544 | 1.0159 | 1.0045 | 12.7715 | 0.410964 |
| [n2](../../../firststep/motifs/unseen/n2.py) | large | 61 | 61 | 13.8182 | 344.287 | 206.311 | 32.6716 | 5.07174 | 72.2368 | 1.89571 |
| [n3](../../../firststep/motifs/unseen/n3.py) | short | 2 | 2 | 0.9806 | 0.0407695 | 0.0407695 | 1.04447 | 1.01046 | 13.7732 | 0.612782 |
| [n3](../../../firststep/motifs/unseen/n3.py) | repeat | 61 | 61 | 7.43888 | 254.663 | 163.149 | 17.7008 | 3.45463 | 70.0566 | 1.6176 |
| [n3](../../../firststep/motifs/unseen/n3.py) | mixed | 61 | 61 | 3.57347 | 121.639 | 77.7445 | 4.64584 | 2.56097 | 50.5719 | 1.11199 |
| [n3](../../../firststep/motifs/unseen/n3.py) | damaged | 3 | 3 | 0.958865 | 33.0411 | 21.3779 | 0.968218 | 0.90821 | 19.245 | 0.441428 |
| [n3](../../../firststep/motifs/unseen/n3.py) | uniform | 3 | 3 | 0.962048 | 33.9411 | 22.161 | 0.963938 | 0.969087 | 21.009 | 0.613634 |
| [n3](../../../firststep/motifs/unseen/n3.py) | large | 61 | 61 | 14.6146 | 588.757 | 381.294 | 37.2148 | 5.64259 | 128.412 | 2.52872 |
| [n4](../../../firststep/motifs/unseen/n4.py) | short | 2 | 2 | 1.01701 | 0.0296495 | 0.014423 | 1.02231 | 1.05905 | 13.693 | 0.628134 |
| [n4](../../../firststep/motifs/unseen/n4.py) | repeat | 60 | 60 | 7.03313 | 201.361 | 1.3672 | 23.5641 | 3.27632 | 8.89032 | 1.58848 |
| [n4](../../../firststep/motifs/unseen/n4.py) | mixed | 60 | 60 | 3.01837 | 89.0429 | 1.76508 | 3.86344 | 2.10466 | 6.7002 | 1.04854 |
| [n4](../../../firststep/motifs/unseen/n4.py) | damaged | 3 | 3 | 0.996779 | 29.3974 | 0.201272 | 0.999063 | 0.996924 | 2.76076 | 0.500509 |
| [n4](../../../firststep/motifs/unseen/n4.py) | uniform | 3 | 3 | 0.983265 | 29.699 | 1.11809 | 0.973792 | 0.944365 | 3.89589 | 0.49018 |
| [n4](../../../firststep/motifs/unseen/n4.py) | large | 60 | 60 | 10.9708 | 497.779 | 3.3372 | 27.2806 | 4.09707 | 5.13856 | 2.26625 |
| [n5](../../../firststep/motifs/unseen/n5.py) | short | 2 | 2 | 0.556108 | 0.0115438 | 0.0115438 | 0.992255 | 0.976798 | 11.8113 | 0.618917 |
| [n5](../../../firststep/motifs/unseen/n5.py) | repeat | 61 | 61 | 5.825 | 131.047 | 131.047 | 16.2603 | 2.99066 | 61.9593 | 1.75745 |
| [n5](../../../firststep/motifs/unseen/n5.py) | mixed | 61 | 61 | 2.96135 | 65.0045 | 65.0045 | 4.12923 | 1.98813 | 40.6312 | 1.15151 |
| [n5](../../../firststep/motifs/unseen/n5.py) | damaged | 3 | 3 | 1.02566 | 22.6364 | 22.6364 | 1.01568 | 0.901501 | 19.231 | 0.560117 |
| [n5](../../../firststep/motifs/unseen/n5.py) | uniform | 3 | 3 | 0.959523 | 22.2657 | 22.2657 | 0.965083 | 1.00853 | 21.2243 | 0.62923 |
| [n5](../../../firststep/motifs/unseen/n5.py) | large | 61 | 61 | 10.5715 | 294.24 | 294.24 | 28.1893 | 4.31807 | 99.1067 | 2.60847 |
| [n6](../../../firststep/motifs/unseen/n6.py) | short | 2 | 2 | 0.957375 | 0.0218474 | 0.0218474 | 0.948419 | 0.807669 | 10.9864 | 0.561552 |
| [n6](../../../firststep/motifs/unseen/n6.py) | repeat | 60 | 60 | 5.9142 | 119.389 | 48.4066 | 22.2172 | 2.95384 | 26.5349 | 1.33861 |
| [n6](../../../firststep/motifs/unseen/n6.py) | mixed | 60 | 60 | 3.22459 | 61.4168 | 24.7891 | 4.1549 | 2.09926 | 19.8107 | 0.925564 |
| [n6](../../../firststep/motifs/unseen/n6.py) | damaged | 3 | 3 | 1.00105 | 19.2915 | 7.73025 | 0.993525 | 0.993393 | 9.06666 | 0.431751 |
| [n6](../../../firststep/motifs/unseen/n6.py) | uniform | 3 | 3 | 1.00202 | 8.61668 | 4.04723 | 0.998661 | 0.995557 | 5.05448 | 0.786106 |
| [n6](../../../firststep/motifs/unseen/n6.py) | large | 60 | 60 | 13.8185 | 420.421 | 128.783 | 38.2521 | 4.41687 | 40.3257 | 2.16746 |
| [n7](../../../firststep/motifs/unseen/n7.py) | short | 2 | 2 | 0.974331 | 0.0309254 | 0.0309254 | 1.01784 | 0.91105 | 12.33 | 0.561036 |
| [n7](../../../firststep/motifs/unseen/n7.py) | repeat | 60 | 61 | 8.65371 | 204.955 | 204.955 | 21.5942 | 4.31784 | 92.4877 | 3.07736 |
| [n7](../../../firststep/motifs/unseen/n7.py) | mixed | 60 | 61 | 4.03553 | 88.7766 | 88.7766 | 5.11774 | 2.17807 | 45.866 | 1.88393 |
| [n7](../../../firststep/motifs/unseen/n7.py) | damaged | 3 | 3 | 0.994193 | 22.7667 | 22.7667 | 0.989537 | 0.992059 | 21.1177 | 0.737239 |
| [n7](../../../firststep/motifs/unseen/n7.py) | uniform | 3 | 3 | 0.99661 | 14.7325 | 14.7325 | 0.997063 | 0.976253 | 14.1743 | 0.716689 |
| [n7](../../../firststep/motifs/unseen/n7.py) | large | 60 | 61 | 10.4252 | 332.466 | 332.466 | 36.7239 | 6.48688 | 137.484 | 4.24058 |
| [n8](../../../firststep/motifs/unseen/n8.py) | short | 2 | 2 | 1.05553 | 0.0479312 | 0.0479312 | 1.00511 | 0.662444 | 7.99017 | 0.466001 |
| [n8](../../../firststep/motifs/unseen/n8.py) | repeat | 61 | 61 | 8.96554 | 312.398 | 239.361 | 21.2363 | 4.19565 | 105.701 | 4.78822 |
| [n8](../../../firststep/motifs/unseen/n8.py) | mixed | 61 | 61 | 1.59798 | 40.1253 | 35.1405 | 2.53261 | 1.272 | 19.6152 | 1.0435 |
| [n8](../../../firststep/motifs/unseen/n8.py) | damaged | 3 | 3 | 0.972167 | 31.8558 | 24.7813 | 0.978634 | 0.975499 | 22.896 | 1.10242 |
| [n8](../../../firststep/motifs/unseen/n8.py) | uniform | 3 | 3 | 0.996182 | 18.7811 | 15.3086 | 0.991842 | 0.988298 | 14.7387 | 1.07004 |
| [n8](../../../firststep/motifs/unseen/n8.py) | large | 61 | 61 | 21.9942 | 935.231 | 815.419 | 45.8988 | 6.67167 | 215.536 | 8.4902 |
| [n9](../../../firststep/motifs/unseen/n9.py) | short | 2 | 2 | 0.94158 | 0.0338881 | 0.0338881 | 0.991354 | 0.685941 | 6.6259 | 0.353722 |
| [n9](../../../firststep/motifs/unseen/n9.py) | repeat | 61 | 61 | 5.13823 | 191.965 | 71.1997 | 16.0557 | 3.32552 | 43.2146 | 2.84118 |
| [n9](../../../firststep/motifs/unseen/n9.py) | mixed | 61 | 61 | 3.01564 | 122.776 | 45.0801 | 3.70031 | 2.13241 | 31.1596 | 1.9231 |
| [n9](../../../firststep/motifs/unseen/n9.py) | damaged | 3 | 3 | 0.975296 | 40.5303 | 14.8469 | 0.975864 | 0.987015 | 14.737 | 0.860485 |
| [n9](../../../firststep/motifs/unseen/n9.py) | uniform | 3 | 3 | 0.953403 | 20.0665 | 7.45475 | 0.971513 | 1.02329 | 8.73916 | 0.837295 |
| [n9](../../../firststep/motifs/unseen/n9.py) | large | 61 | 61 | 14.6774 | 706.799 | 255.342 | 35.6963 | 4.92188 | 81.086 | 5.52678 |
| [n10](../../../firststep/motifs/unseen/n10.py) | short | 2 | 2 | 1.02553 | 0.0415603 | 0.0415603 | 1.05021 | 0.961565 | 12.963 | 0.606058 |
| [n10](../../../firststep/motifs/unseen/n10.py) | repeat | 61 | 61 | 0.581547 | 105.641 | 2.87715 | 1.16798 | 1.16486 | 13.6865 | 1.3627 |
| [n10](../../../firststep/motifs/unseen/n10.py) | mixed | 61 | 61 | 0.732947 | 123.251 | 4.69487 | 0.666329 | 0.795003 | 8.1625 | 1.09842 |
| [n10](../../../firststep/motifs/unseen/n10.py) | damaged | 11 | 11 | 0.892789 | 137.249 | 5.22528 | 0.908011 | 0.894362 | 9.04769 | 1.04191 |
| [n10](../../../firststep/motifs/unseen/n10.py) | uniform | 11 | 11 | 0.926301 | 162.259 | 6.79197 | 0.932234 | 0.984662 | 9.64114 | 1.48971 |
| [n10](../../../firststep/motifs/unseen/n10.py) | large | 61 | 61 | 3.10585 | 743.89 | 28.8288 | 6.47562 | 1.5413 | 13.2999 | 2.44679 |
| [n11](../../../firststep/motifs/unseen/n11.py) | short | 2 | 2 | 0.813966 | 0.0309465 | 0.0179357 | 0.658939 | 1.12273 | 13.2077 | 0.545573 |
| [n11](../../../firststep/motifs/unseen/n11.py) | repeat | 61 | 61 | 6.21319 | 189.874 | 5.76275 | 18.1464 | 3.494 | 10.3753 | 1.65181 |
| [n11](../../../firststep/motifs/unseen/n11.py) | mixed | 61 | 61 | 2.9827 | 106.31 | 3.74106 | 3.64858 | 2.24247 | 7.48477 | 1.14507 |
| [n11](../../../firststep/motifs/unseen/n11.py) | damaged | 3 | 3 | 1.01422 | 37.1843 | 1.10825 | 1.01219 | 0.935287 | 3.18405 | 0.485485 |
| [n11](../../../firststep/motifs/unseen/n11.py) | uniform | 3 | 3 | 0.987961 | 31.0335 | 1.35293 | 0.982195 | 1.00259 | 3.26898 | 0.464922 |
| [n11](../../../firststep/motifs/unseen/n11.py) | large | 61 | 61 | 15.0697 | 765.013 | 22.6814 | 32.6162 | 3.20922 | 7.00176 | 1.9875 |
| [n12](../../../firststep/motifs/unseen/n12.py) | short | 2 | 2 | 0.943683 | 0.0338709 | 0.0319886 | 1.01258 | 0.9848 | 13.2858 | 0.62805 |
| [n12](../../../firststep/motifs/unseen/n12.py) | repeat | 61 | 61 | 6.28737 | 157.931 | 100.836 | 15.4646 | 2.9698 | 48.9302 | 1.45736 |
| [n12](../../../firststep/motifs/unseen/n12.py) | mixed | 61 | 61 | 3.75276 | 107.02 | 68.529 | 4.67681 | 2.72794 | 48.1415 | 1.24619 |
| [n12](../../../firststep/motifs/unseen/n12.py) | damaged | 3 | 3 | 0.978127 | 27.6362 | 18.3645 | 0.987689 | 0.967802 | 17.5226 | 0.440889 |
| [n12](../../../firststep/motifs/unseen/n12.py) | uniform | 3 | 3 | 1.00411 | 14.5777 | 10.3465 | 1.00076 | 0.970239 | 10.5801 | 0.614298 |
| [n12](../../../firststep/motifs/unseen/n12.py) | large | 61 | 61 | 22.219 | 799.75 | 508.079 | 46.9516 | 6.92785 | 144.393 | 3.3965 |
| [k7](../../../firststep/unseen/k7.py) | repeat | 60 | 60 | 1.34326 | 120.721 | 0.788632 | 2.80385 | 1.02403 | 8.27613 | 1.90649 |
| [k8](../../../firststep/unseen/k8.py) | repeat | 61 | 61 | 1.76956 | 319.619 | 3.63588 | 2.99787 | 1.32706 | 9.78103 | 1.44226 |
| [k9](../../../firststep/unseen/k9.py) | repeat | 60 | 61 | 1.57344 | 129.931 | 2.76929 | 3.12626 | 1.24574 | 10.7143 | 1.47956 |
| [k10](../../../firststep/unseen/k10.py) | repeat | 61 | 61 | 4.00632 | 151.603 | 16.1953 | 8.68561 | 2.2303 | 14.9492 | 1.67662 |
| [k11](../../../firststep/unseen/k11.py) | repeat | 60 | 60 | 5.14668 | 97.6411 | 97.6411 | 16.9346 | 2.51447 | 43.7972 | 1.65162 |
| [k12](../../../firststep/unseen/k12.py) | repeat | 61 | 61 | 1.59525 | 169.039 | 8.31858 | 2.9534 | 1.34866 | 12.6543 | 1.66534 |
| [l7](../../../firststep/skips/unseen/l7.py) | repeat | 60 | 60 | 1.57988 | 251.184 | 2.46736 | 3.19974 | 1.22598 | 9.37525 | 1.8283 |
| [l8](../../../firststep/skips/unseen/l8.py) | repeat | 60 | 60 | 2.4082 | 254.805 | 37.9786 | 5.32058 | 1.61324 | 26.151 | 2.11871 |
| [l9](../../../firststep/skips/unseen/l9.py) | repeat | 60 | 60 | 6.74278 | 128.257 | 13.3471 | 24.4016 | 3.00577 | 11.9349 | 1.47275 |
| [l10](../../../firststep/skips/unseen/l10.py) | repeat | 60 | 60 | 0.896406 | 32.9278 | 0.0281863 | 0.771424 | 1.00567 | 8.88118 | 0.636534 |
| [l11](../../../firststep/skips/unseen/l11.py) | repeat | 61 | 61 | 1.69781 | 236.233 | 8.77549 | 3.79639 | 1.31942 | 12.3492 | 1.59303 |
| [l12](../../../firststep/skips/unseen/l12.py) | repeat | 61 | 61 | 7.51793 | 348.122 | 315.999 | 16.8983 | 3.99658 | 143.574 | 2.13281 |
| [m7](../../../firststep/segments/unseen/m7.py) | repeat | 61 | 61 | 1.82855 | 287.627 | 20.6186 | 3.28992 | 1.3407 | 18.1362 | 1.81441 |
| [m8](../../../firststep/segments/unseen/m8.py) | repeat | 60 | 61 | 5.53872 | 195.762 | 16.1552 | 15.9058 | 3.29287 | 16.4902 | 1.52293 |
| [m9](../../../firststep/segments/unseen/m9.py) | repeat | 61 | 61 | 7.49489 | 362.52 | 0.193726 | 17.2736 | 3.50891 | 8.15891 | 1.71776 |
| [m10](../../../firststep/segments/unseen/m10.py) | repeat | 61 | 61 | 6.05677 | 218.91 | 137.523 | 16.2218 | 3.0417 | 60.1778 | 1.60241 |
| [m11](../../../firststep/segments/unseen/m11.py) | repeat | 61 | 61 | 1.68402 | 223.353 | 12.6906 | 3.05552 | 1.35251 | 13.5975 | 1.97198 |
| [m12](../../../firststep/segments/unseen/m12.py) | repeat | 61 | 61 | 4.70814 | 73.3303 | 73.3303 | 11.8626 | 2.7532 | 40.8207 | 1.51323 |
