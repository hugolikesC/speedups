# Verified repetitions on macOS ARM64

The [audit](audit.py) reconstructs each result from [two passes](measurements) using the [plan](PLAN.md). CPython 3.15.3, Apple clang version 21.0.0 (clang-2100.4.1.1), rustc 1.100.1 (20ddd0171 2026-11-25), Darwin 27.3 arm64.

| Component | SHA-256 |
| --- | --- |
| previous | `91cf6ab53cc45bba529707b5dd496a84ab3aad57c8a6dbb87bd4ef2a0d37f46c` |
| command | `f9952f85017f52a53d2b203c7a328f358dd3ca70ec1d1e15b44981a28a13e252` |
| new | `1cf9b2d98aeabd8b8aac613e1d33fb0540c224ebd6762c5537d7e08506fb9dd6` |
| combined | `f292b7e6d0a72296e5abe7c145df9da9668d159c1e921d4c584d607b652205b9` |

## Decisions for twelve new programs

The primary mode is repeat. Both counts problems strictly over the individual threshold in both passes. The 10× call diagnostic excludes import. The other module tests include it.

| Comparison | Total 1 | Total 2 | Both | Required | Decision |
| --- | ---: | ---: | ---: | ---: | --- |
| Previous module | 2.8028 | 2.80076 | 12 | 8 | pass |
| Call alone 10× | 15.1667 | 12.4991 | 11 | 8 | pass |
| Ready Python 2× | 24.2351 | 23.8878 | 11 | 9 | pass |
| Ready Python 10× | 24.2351 | 23.8878 | 9 | 8 | pass |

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
| damaged | 1 | 0 | 0 | 12,000,000 | 0 | flag |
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
| N | short | 1 | 0.006594 | 0.504417 | 0.006462 | 0.974184 | 0.949844 | 0.890628 | 0.863208 | 0.083139 | 0.087566 |
| N | short | 2 | 0.006580 | 0.503184 | 0.006434 | 0.982437 | 0.947469 | 0.901302 | 0.857288 | 0.081302 | 0.085698 |
| N | repeat | 1 | 45.194712 | 26.417198 | 24.513174 | 2.834958 | 1.011472 | 0.881656 | 0.884483 | 1.922326 | 0.126747 |
| N | repeat | 2 | 47.380649 | 27.841226 | 25.690955 | 3.012181 | 1.075486 | 0.964361 | 0.911989 | 2.011135 | 0.160903 |
| N | mixed | 1 | 45.675271 | 26.091444 | 24.366257 | 2.871243 | 1.513576 | 0.909646 | 0.853948 | 1.946417 | 0.651615 |
| N | mixed | 2 | 46.502302 | 27.381302 | 25.124337 | 2.972372 | 1.610858 | 0.951649 | 0.895340 | 1.998396 | 0.694090 |
| N | damaged | 1 | 46.130302 | 26.241646 | 24.453875 | 2.818778 | 2.999861 | 0.881941 | 0.985524 | 1.928417 | 1.975677 |
| N | damaged | 2 | 46.188948 | 27.413781 | 25.184549 | 2.913635 | 2.805580 | 0.895236 | 0.831309 | 1.998688 | 1.972309 |
| N | uniform | 1 | 47.313094 | 28.229129 | 26.976629 | 3.908232 | 3.704063 | 0.997219 | 0.904944 | 2.880097 | 2.804118 |
| N | uniform | 2 | 48.457535 | 29.137569 | 28.117007 | 3.707490 | 3.775285 | 0.888729 | 0.915819 | 2.792656 | 2.857576 |
| N | large | 1 | 191.012615 | 110.133944 | 103.549736 | 7.079674 | 1.444035 | 1.035556 | 1.180278 | 6.036083 | 0.283024 |
| N | large | 2 | 188.622944 | 111.375580 | 103.592559 | 6.973361 | 1.185215 | 0.910288 | 0.928642 | 6.061101 | 0.257955 |
| K | repeat | 1 | 38.971639 | 4.424715 | 3.935014 | 1.614903 | 1.018486 | 0.950334 | 0.891701 | 0.685035 | 0.126882 |
| K | repeat | 2 | 38.686639 | 4.728687 | 4.370028 | 1.812257 | 1.060812 | 0.985611 | 0.908549 | 0.767084 | 0.151826 |
| L | repeat | 1 | 33.902659 | 19.648555 | 16.965604 | 2.050785 | 1.132570 | 1.024091 | 1.004944 | 1.027896 | 0.127778 |
| L | repeat | 2 | 30.981056 | 19.685535 | 15.866195 | 1.987062 | 0.996194 | 0.949854 | 0.857743 | 1.014687 | 0.139236 |
| M | repeat | 1 | 39.124451 | 16.286514 | 12.768681 | 2.548694 | 1.069389 | 0.963833 | 0.936708 | 1.568909 | 0.133770 |
| M | repeat | 2 | 42.773938 | 16.676945 | 13.293736 | 2.380153 | 1.031764 | 0.902375 | 0.869819 | 1.470674 | 0.160833 |
| Prior | repeat | 1 | 37.332917 | 13.453262 | 11.223100 | 2.071461 | 1.073481 | 0.979419 | 0.944451 | 1.093947 | 0.129477 |
| Prior | repeat | 2 | 37.480544 | 13.697056 | 11.176653 | 2.059824 | 1.029590 | 0.945947 | 0.878704 | 1.084148 | 0.150632 |

### Process launch to exit

| Panel | Mode | Pass | solve | control | best | old | new | direct | combined | checked | fast |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| N | short | 1 | 34.617115 | 34.782233 | 33.499948 | 34.675875 | 33.999812 | 10.623424 | 9.576962 | 8.541486 | 9.875830 |
| N | short | 2 | 33.787538 | 33.972417 | 33.190608 | 33.234014 | 32.865684 | 9.839740 | 9.637420 | 8.556132 | 8.300108 |
| N | repeat | 1 | 82.693305 | 63.250729 | 61.911066 | 39.898882 | 39.173767 | 14.567875 | 11.543392 | 11.214392 | 11.327243 |
| N | repeat | 2 | 85.499702 | 67.640281 | 65.374208 | 42.250986 | 42.089663 | 15.244861 | 12.806031 | 12.629316 | 13.564049 |
| N | mixed | 1 | 83.027403 | 64.277788 | 63.013938 | 42.331858 | 38.461142 | 14.747073 | 12.836917 | 11.647583 | 12.582535 |
| N | mixed | 2 | 83.561257 | 65.789701 | 63.259562 | 39.061826 | 39.485906 | 14.375076 | 11.341722 | 11.159937 | 11.861486 |
| N | damaged | 1 | 84.884268 | 64.837934 | 63.263622 | 42.893518 | 41.279719 | 14.524458 | 14.385163 | 12.540073 | 12.450826 |
| N | damaged | 2 | 83.958038 | 65.364903 | 63.335149 | 41.938118 | 40.928156 | 14.352525 | 13.612319 | 12.038479 | 11.633976 |
| N | uniform | 1 | 86.033257 | 67.738448 | 66.422469 | 42.587319 | 42.873861 | 15.435000 | 15.717562 | 12.019910 | 12.647962 |
| N | uniform | 2 | 84.980524 | 67.053132 | 65.416521 | 40.771892 | 40.682271 | 15.448788 | 13.833212 | 11.827469 | 11.675573 |
| N | large | 1 | 238.537007 | 154.173691 | 152.290330 | 52.915945 | 43.580417 | 21.904570 | 15.223993 | 17.144510 | 18.603837 |
| N | large | 2 | 231.298608 | 155.869028 | 146.775132 | 51.570677 | 44.882878 | 21.090889 | 15.355056 | 17.902379 | 18.453976 |
| K | repeat | 1 | 82.400952 | 44.291493 | 44.025083 | 39.620486 | 42.140077 | 15.292535 | 12.121223 | 12.664951 | 12.579340 |
| K | repeat | 2 | 75.983021 | 43.223535 | 43.023812 | 40.631750 | 39.461361 | 12.950458 | 10.760479 | 11.395347 | 11.113549 |
| L | repeat | 1 | 73.238979 | 62.876472 | 56.558424 | 41.150979 | 38.000139 | 13.040257 | 11.944646 | 10.358160 | 13.281917 |
| L | repeat | 2 | 68.260250 | 58.272180 | 54.635097 | 39.421375 | 38.192028 | 12.754063 | 12.001264 | 11.962472 | 11.311208 |
| M | repeat | 1 | 76.956917 | 57.786465 | 54.766264 | 43.536278 | 40.669569 | 14.077562 | 11.573521 | 12.253180 | 11.845979 |
| M | repeat | 2 | 82.049056 | 56.467875 | 52.335125 | 42.135708 | 36.716514 | 14.924875 | 11.235187 | 11.301972 | 12.690576 |
| Prior | repeat | 1 | 77.532282 | 54.984810 | 51.783257 | 41.435914 | 40.269928 | 14.136785 | 11.879796 | 11.758764 | 12.569079 |
| Prior | repeat | 2 | 75.430776 | 52.654530 | 49.998012 | 40.729611 | 38.123301 | 13.543132 | 11.332310 | 11.553264 | 11.705111 |

## Relative times

Divide total baseline time by total candidate time for each pass. Values above one favor the candidate. Both counts the same files winning on both passes, using strict thresholds. Worst gives the largest candidate time divided by its baseline. A worst ratio below one means every comparison improved.

### In process

| Panel | Mode | Baseline | Candidate | Pass 1 | Pass 2 | Wins 1 | Wins 2 | Both | Both >2× | Both >10× | Worst |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| N | short | old | new | 1.02563 | 1.03691 | 8 | 5 | 4 | 0 | 0 | n10 pass 2 1.07636× |
| N | short | solve | new | 0.00694193 | 0.00694473 | 0 | 0 | 0 | 0 | 0 | n4 pass 2 246.977× |
| N | short | control | new | 0.531052 | 0.531082 | 1 | 1 | 1 | 1 | 0 | n4 pass 2 379.053× |
| N | short | best | new | 0.00680296 | 0.00679073 | 0 | 0 | 0 | 0 | 0 | n4 pass 2 379.053× |
| N | short | best | new_call | 0.073793 | 0.0750775 | 0 | 0 | 0 | 0 | 0 | n4 pass 1 34.8288× |
| N | short | old_call | new_call | 0.949443 | 0.948705 | 2 | 1 | 0 | 0 | 0 | n3 pass 1 1.22256× |
| N | short | old_import | new_import | 1.03177 | 1.05134 | 9 | 7 | 6 | 0 | 0 | n9 pass 1 1.06762× |
| N | repeat | old | new | 2.8028 | 2.80076 | 12 | 12 | 12 | 11 | 0 | n10 pass 2 0.908478× |
| N | repeat | solve | new | 44.6821 | 44.0551 | 12 | 12 | 12 | 12 | 12 | n6 pass 2 0.091583× |
| N | repeat | control | new | 26.1176 | 25.8871 | 11 | 11 | 11 | 10 | 9 | n4 pass 2 3.04497× |
| N | repeat | best | new | 24.2351 | 23.8878 | 11 | 11 | 11 | 10 | 9 | n4 pass 2 3.04497× |
| N | repeat | best | new_call | 193.403 | 159.667 | 12 | 12 | 12 | 12 | 11 | n4 pass 1 0.33594× |
| N | repeat | old_call | new_call | 15.1667 | 12.4991 | 12 | 12 | 12 | 12 | 11 | n10 pass 2 0.492338× |
| N | repeat | old_import | new_import | 0.996804 | 1.05743 | 6 | 9 | 4 | 0 | 0 | n6 pass 1 1.19883× |
| N | mixed | old | new | 1.89699 | 1.84521 | 11 | 11 | 11 | 4 | 0 | n10 pass 2 1.32133× |
| N | mixed | solve | new | 30.1771 | 28.868 | 12 | 12 | 12 | 12 | 11 | n6 pass 2 0.122273× |
| N | mixed | control | new | 17.2383 | 16.998 | 11 | 11 | 11 | 9 | 9 | n4 pass 2 1.42054× |
| N | mixed | best | new | 16.0985 | 15.5969 | 11 | 11 | 11 | 9 | 8 | n4 pass 2 1.42054× |
| N | mixed | best | new_call | 37.3937 | 36.1975 | 12 | 12 | 12 | 11 | 9 | n4 pass 2 0.594855× |
| N | mixed | old_call | new_call | 2.98707 | 2.87916 | 11 | 11 | 11 | 11 | 0 | n10 pass 2 2.08053× |
| N | mixed | old_import | new_import | 1.06522 | 1.06289 | 9 | 8 | 6 | 0 | 0 | n12 pass 2 1.08013× |
| N | damaged | old | new | 0.939636 | 1.03851 | 6 | 8 | 3 | 0 | 0 | n3 pass 1 1.45661× |
| N | damaged | solve | new | 15.3775 | 16.4632 | 12 | 12 | 12 | 12 | 10 | n6 pass 2 0.232162× |
| N | damaged | control | new | 8.74762 | 9.77116 | 10 | 10 | 10 | 10 | 4 | n4 pass 1 9.0989× |
| N | damaged | best | new | 8.15167 | 8.97659 | 10 | 10 | 10 | 10 | 4 | n4 pass 1 9.0989× |
| N | damaged | best | new_call | 12.3775 | 12.7691 | 10 | 10 | 10 | 10 | 7 | n4 pass 1 5.37482× |
| N | damaged | old_call | new_call | 0.976079 | 1.01337 | 3 | 6 | 1 | 0 | 0 | n4 pass 1 1.07295× |
| N | damaged | old_import | new_import | 0.894895 | 1.0769 | 7 | 8 | 5 | 0 | 0 | n3 pass 1 2.20666× |
| N | uniform | old | new | 1.05512 | 0.982042 | 3 | 4 | 0 | 0 | 0 | n10 pass 2 1.32949× |
| N | uniform | solve | new | 12.7733 | 12.8355 | 12 | 12 | 12 | 12 | 7 | n6 pass 2 0.218622× |
| N | uniform | control | new | 7.62113 | 7.71798 | 10 | 10 | 10 | 10 | 3 | n4 pass 1 1.55359× |
| N | uniform | best | new | 7.28298 | 7.44765 | 10 | 10 | 10 | 10 | 3 | n4 pass 1 1.55359× |
| N | uniform | best | new_call | 9.62036 | 9.83946 | 12 | 12 | 12 | 10 | 6 | n4 pass 1 0.999573× |
| N | uniform | old_call | new_call | 1.0271 | 0.977281 | 3 | 4 | 1 | 0 | 0 | n10 pass 2 1.19495× |
| N | uniform | old_import | new_import | 1.10197 | 0.97042 | 7 | 6 | 3 | 0 | 0 | n10 pass 2 1.37682× |
| N | large | old | new | 4.9027 | 5.88362 | 12 | 12 | 12 | 11 | 0 | n10 pass 1 0.669114× |
| N | large | solve | new | 132.277 | 159.147 | 12 | 12 | 12 | 12 | 12 | n6 pass 2 0.0233298× |
| N | large | control | new | 76.2682 | 93.9708 | 12 | 12 | 12 | 11 | 10 | n4 pass 1 0.68018× |
| N | large | best | new | 71.7086 | 87.404 | 12 | 12 | 12 | 11 | 10 | n4 pass 1 0.68018× |
| N | large | best | new_call | 365.869 | 401.592 | 12 | 12 | 12 | 12 | 11 | n4 pass 1 0.129321× |
| N | large | old_call | new_call | 21.3271 | 23.4967 | 12 | 12 | 12 | 12 | 11 | n10 pass 1 0.258474× |
| N | large | old_import | new_import | 0.877383 | 0.980235 | 6 | 6 | 3 | 0 | 0 | n9 pass 1 2.75339× |
| K | repeat | old | new | 1.58559 | 1.70837 | 6 | 6 | 6 | 2 | 0 | k8 pass 2 0.91733× |
| K | repeat | solve | new | 38.2643 | 36.4689 | 6 | 6 | 6 | 6 | 6 | k9 pass 2 0.0796× |
| K | repeat | control | new | 4.3444 | 4.45761 | 4 | 5 | 4 | 3 | 1 | k7 pass 1 2.3311× |
| K | repeat | best | new | 3.86359 | 4.11951 | 4 | 5 | 4 | 3 | 1 | k7 pass 1 2.3311× |
| K | repeat | best | new_call | 31.0132 | 28.7831 | 6 | 6 | 6 | 6 | 3 | k7 pass 1 0.259234× |
| K | repeat | old_call | new_call | 5.39899 | 5.05237 | 6 | 6 | 6 | 5 | 1 | k8 pass 2 0.501924× |
| K | repeat | old_import | new_import | 1.06575 | 1.08482 | 6 | 4 | 4 | 0 | 0 | k8 pass 2 1.10385× |
| L | repeat | old | new | 1.81074 | 1.99465 | 5 | 6 | 5 | 2 | 0 | l8 pass 1 1.07939× |
| L | repeat | solve | new | 29.9343 | 31.0994 | 6 | 6 | 6 | 6 | 5 | l10 pass 2 0.136577× |
| L | repeat | control | new | 17.3487 | 19.7607 | 4 | 4 | 4 | 4 | 2 | l10 pass 1 141.498× |
| L | repeat | best | new | 14.9797 | 15.9268 | 4 | 4 | 4 | 4 | 2 | l10 pass 1 141.498× |
| L | repeat | best | new_call | 132.774 | 113.952 | 5 | 5 | 5 | 5 | 4 | l10 pass 1 17.6176× |
| L | repeat | old_call | new_call | 8.0444 | 7.28753 | 5 | 6 | 5 | 5 | 2 | l10 pass 1 1.10726× |
| L | repeat | old_import | new_import | 1.01905 | 1.10739 | 4 | 6 | 4 | 0 | 0 | l8 pass 1 1.44245× |
| M | repeat | old | new | 2.38332 | 2.30688 | 6 | 6 | 6 | 4 | 0 | m7 pass 1 0.982896× |
| M | repeat | solve | new | 36.5858 | 41.4571 | 6 | 6 | 6 | 6 | 6 | m12 pass 2 0.054936× |
| M | repeat | control | new | 15.2297 | 16.1635 | 5 | 5 | 5 | 5 | 2 | m9 pass 2 13.6629× |
| M | repeat | best | new | 11.9402 | 12.8845 | 5 | 5 | 5 | 5 | 2 | m9 pass 2 13.6629× |
| M | repeat | best | new_call | 95.4521 | 82.6553 | 5 | 5 | 5 | 5 | 5 | m9 pass 2 2.49446× |
| M | repeat | old_call | new_call | 11.7284 | 9.14408 | 6 | 6 | 6 | 6 | 4 | m11 pass 2 0.425576× |
| M | repeat | old_import | new_import | 1.02896 | 1.03743 | 5 | 5 | 4 | 0 | 0 | m7 pass 1 1.27867× |
| Prior | repeat | old | new | 1.92967 | 2.00062 | 17 | 18 | 17 | 8 | 0 | l8 pass 1 1.07939× |
| Prior | repeat | solve | new | 34.7774 | 36.4034 | 18 | 18 | 18 | 18 | 17 | l10 pass 2 0.136577× |
| Prior | repeat | control | new | 12.5324 | 13.3034 | 13 | 14 | 13 | 12 | 5 | l10 pass 1 141.498× |
| Prior | repeat | best | new | 10.4549 | 10.8554 | 13 | 14 | 13 | 12 | 5 | l10 pass 1 141.498× |
| Prior | repeat | best | new_call | 86.6804 | 74.1984 | 16 | 16 | 16 | 16 | 12 | l10 pass 1 17.6176× |
| Prior | repeat | old_call | new_call | 8.44898 | 7.19733 | 17 | 18 | 17 | 16 | 7 | l10 pass 1 1.10726× |
| Prior | repeat | old_import | new_import | 1.03702 | 1.07653 | 15 | 15 | 12 | 0 | 0 | l8 pass 1 1.44245× |

### Whole process

| Panel | Mode | Baseline | Candidate | Pass 1 | Pass 2 | Wins 1 | Wins 2 | Both | Both >2× | Both >10× | Worst |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| N | short | direct | combined | 1.10927 | 1.02099 | 9 | 7 | 5 | 0 | 0 | n2 pass 2 1.14141× |
| N | short | best | combined | 3.49797 | 3.44393 | 12 | 12 | 12 | 12 | 0 | n2 pass 2 0.34478× |
| N | short | solve | combined | 3.61462 | 3.50587 | 12 | 12 | 12 | 12 | 0 | n2 pass 2 0.34478× |
| N | short | control | combined | 3.63186 | 3.52505 | 12 | 12 | 12 | 12 | 0 | n2 pass 2 0.327518× |
| N | short | checked | combined | 0.891878 | 0.887803 | 1 | 0 | 0 | 0 | 0 | n2 pass 2 1.44069× |
| N | short | fast | combined | 1.03121 | 0.861238 | 1 | 0 | 0 | 0 | 0 | n2 pass 2 1.34029× |
| N | short | old | new | 1.01988 | 1.01121 | 6 | 6 | 3 | 0 | 0 | n10 pass 1 1.06492× |
| N | short | best | new | 0.985298 | 1.00989 | 5 | 5 | 3 | 0 | 0 | n9 pass 1 1.07192× |
| N | short | fast | new | 0.290467 | 0.252546 | 0 | 0 | 0 | 0 | 0 | n1 pass 1 4.37386× |
| N | repeat | direct | combined | 1.26201 | 1.19044 | 12 | 10 | 10 | 0 | 0 | n12 pass 2 1.03492× |
| N | repeat | best | combined | 5.36333 | 5.10495 | 12 | 12 | 12 | 12 | 0 | n4 pass 2 0.368729× |
| N | repeat | solve | combined | 7.16369 | 6.67652 | 12 | 12 | 12 | 12 | 0 | n6 pass 2 0.296319× |
| N | repeat | control | combined | 5.47939 | 5.28191 | 12 | 12 | 12 | 12 | 0 | n4 pass 2 0.368729× |
| N | repeat | checked | combined | 0.971499 | 0.986201 | 4 | 5 | 3 | 0 | 0 | n6 pass 2 1.47122× |
| N | repeat | fast | combined | 0.981275 | 1.05919 | 6 | 8 | 5 | 0 | 0 | n4 pass 2 1.33721× |
| N | repeat | old | new | 1.01851 | 1.00383 | 10 | 9 | 8 | 0 | 0 | n10 pass 2 1.6248× |
| N | repeat | best | new | 1.58042 | 1.55321 | 11 | 10 | 10 | 1 | 0 | n10 pass 2 1.56622× |
| N | repeat | fast | new | 0.289154 | 0.322266 | 0 | 0 | 0 | 0 | 0 | n10 pass 2 5.11955× |
| N | mixed | direct | combined | 1.1488 | 1.26745 | 9 | 12 | 9 | 0 | 0 | n10 pass 1 1.09704× |
| N | mixed | best | combined | 4.90881 | 5.5776 | 12 | 12 | 12 | 12 | 0 | n10 pass 1 0.310684× |
| N | mixed | solve | combined | 6.46786 | 7.3676 | 12 | 12 | 12 | 12 | 0 | n6 pass 1 0.242217× |
| N | mixed | control | combined | 5.00726 | 5.80068 | 12 | 12 | 12 | 12 | 0 | n10 pass 1 0.310684× |
| N | mixed | checked | combined | 0.907351 | 0.983972 | 2 | 5 | 1 | 0 | 0 | n5 pass 1 1.3598× |
| N | mixed | fast | combined | 0.980184 | 1.04583 | 1 | 6 | 1 | 0 | 0 | n5 pass 1 1.44258× |
| N | mixed | old | new | 1.10064 | 0.98926 | 12 | 6 | 6 | 0 | 0 | n11 pass 2 1.31399× |
| N | mixed | best | new | 1.63838 | 1.60208 | 12 | 11 | 11 | 1 | 0 | n11 pass 2 1.15746× |
| N | mixed | fast | new | 0.327149 | 0.300398 | 0 | 0 | 0 | 0 | 0 | n1 pass 1 4.04453× |
| N | damaged | direct | combined | 1.00968 | 1.05438 | 8 | 9 | 6 | 0 | 0 | n3 pass 1 1.55531× |
| N | damaged | best | combined | 4.39784 | 4.65278 | 12 | 12 | 12 | 12 | 0 | n4 pass 1 0.384908× |
| N | damaged | solve | combined | 5.90082 | 6.1678 | 12 | 12 | 12 | 12 | 0 | n6 pass 2 0.273287× |
| N | damaged | control | combined | 4.50728 | 4.80189 | 12 | 12 | 12 | 12 | 0 | n4 pass 1 0.384908× |
| N | damaged | checked | combined | 0.871737 | 0.884381 | 1 | 2 | 0 | 0 | 0 | n4 pass 1 1.43886× |
| N | damaged | fast | combined | 0.865533 | 0.854665 | 2 | 1 | 0 | 0 | 0 | n1 pass 1 1.56252× |
| N | damaged | old | new | 1.03909 | 1.02468 | 6 | 8 | 4 | 0 | 0 | n10 pass 2 1.14809× |
| N | damaged | best | new | 1.53256 | 1.54747 | 10 | 9 | 9 | 1 | 0 | n11 pass 1 1.17238× |
| N | damaged | fast | new | 0.301621 | 0.284254 | 0 | 0 | 0 | 0 | 0 | n10 pass 1 4.2422× |
| N | uniform | direct | combined | 0.982022 | 1.11679 | 7 | 11 | 6 | 0 | 0 | n3 pass 1 1.16748× |
| N | uniform | best | combined | 4.226 | 4.72895 | 12 | 12 | 12 | 12 | 0 | n4 pass 1 0.373551× |
| N | uniform | solve | combined | 5.4737 | 6.14322 | 12 | 12 | 12 | 12 | 0 | n4 pass 1 0.259991× |
| N | uniform | control | combined | 4.30973 | 4.84726 | 12 | 12 | 12 | 12 | 0 | n4 pass 1 0.373551× |
| N | uniform | checked | combined | 0.764744 | 0.855005 | 0 | 2 | 0 | 0 | 0 | n3 pass 1 1.57115× |
| N | uniform | fast | combined | 0.804702 | 0.844025 | 2 | 2 | 1 | 0 | 0 | n8 pass 1 1.63771× |
| N | uniform | old | new | 0.993317 | 1.0022 | 5 | 4 | 1 | 0 | 0 | n4 pass 1 1.16432× |
| N | uniform | best | new | 1.54925 | 1.60799 | 10 | 11 | 10 | 2 | 0 | n4 pass 2 1.04771× |
| N | uniform | fast | new | 0.295004 | 0.286994 | 0 | 0 | 0 | 0 | 0 | n12 pass 2 4.04587× |
| N | large | direct | combined | 1.43882 | 1.37355 | 11 | 10 | 10 | 0 | 0 | n10 pass 1 1.38959× |
| N | large | best | combined | 10.0033 | 9.55875 | 12 | 12 | 12 | 12 | 4 | n11 pass 2 0.286177× |
| N | large | solve | combined | 15.6685 | 15.0634 | 12 | 12 | 12 | 12 | 9 | n6 pass 2 0.17056× |
| N | large | control | combined | 10.127 | 10.151 | 12 | 12 | 12 | 12 | 4 | n11 pass 2 0.286177× |
| N | large | checked | combined | 1.12615 | 1.16589 | 7 | 8 | 6 | 0 | 0 | n12 pass 2 1.47665× |
| N | large | fast | combined | 1.22201 | 1.20182 | 7 | 8 | 5 | 0 | 0 | n10 pass 1 1.60447× |
| N | large | old | new | 1.21421 | 1.14901 | 11 | 10 | 10 | 0 | 0 | n2 pass 1 1.08011× |
| N | large | best | new | 3.49447 | 3.27018 | 12 | 12 | 12 | 9 | 0 | n4 pass 1 0.952515× |
| N | large | fast | new | 0.426885 | 0.411158 | 0 | 0 | 0 | 0 | 0 | n3 pass 2 3.51822× |
| K | repeat | direct | combined | 1.26163 | 1.20352 | 6 | 6 | 6 | 0 | 0 | k8 pass 2 0.947921× |
| K | repeat | best | combined | 3.63207 | 3.99832 | 6 | 6 | 6 | 6 | 0 | k9 pass 1 0.322613× |
| K | repeat | solve | combined | 6.79807 | 7.0613 | 6 | 6 | 6 | 6 | 1 | k11 pass 1 0.227422× |
| K | repeat | control | combined | 3.65404 | 4.01688 | 6 | 6 | 6 | 6 | 0 | k9 pass 1 0.322613× |
| K | repeat | checked | combined | 1.04486 | 1.059 | 4 | 4 | 3 | 0 | 0 | k8 pass 1 1.19928× |
| K | repeat | fast | combined | 1.03779 | 1.03281 | 3 | 4 | 2 | 0 | 0 | k8 pass 1 1.27634× |
| K | repeat | old | new | 0.940209 | 1.02966 | 2 | 5 | 2 | 0 | 0 | k8 pass 1 1.30323× |
| K | repeat | best | new | 1.04473 | 1.09028 | 3 | 5 | 3 | 0 | 0 | k8 pass 2 1.20474× |
| K | repeat | fast | new | 0.298513 | 0.281631 | 0 | 0 | 0 | 0 | 0 | k8 pass 1 4.79756× |
| L | repeat | direct | combined | 1.09172 | 1.06273 | 5 | 3 | 3 | 0 | 0 | l8 pass 1 1.46817× |
| L | repeat | best | combined | 4.73504 | 4.55245 | 6 | 6 | 6 | 6 | 0 | l7 pass 2 0.32952× |
| L | repeat | solve | combined | 6.13153 | 5.68776 | 6 | 6 | 6 | 6 | 0 | l8 pass 1 0.25053× |
| L | repeat | control | combined | 5.26399 | 4.8555 | 6 | 6 | 6 | 6 | 0 | l7 pass 2 0.32952× |
| L | repeat | checked | combined | 0.86718 | 0.996768 | 2 | 2 | 1 | 0 | 0 | l8 pass 1 1.68574× |
| L | repeat | fast | combined | 1.11196 | 0.942501 | 4 | 2 | 1 | 0 | 0 | l7 pass 2 1.18687× |
| L | repeat | old | new | 1.08292 | 1.03219 | 6 | 5 | 5 | 0 | 0 | l7 pass 2 1.01744× |
| L | repeat | best | new | 1.48837 | 1.43054 | 5 | 5 | 5 | 1 | 0 | l7 pass 1 1.10631× |
| L | repeat | fast | new | 0.349523 | 0.296167 | 0 | 0 | 0 | 0 | 0 | l10 pass 1 3.99187× |
| M | repeat | direct | combined | 1.21636 | 1.3284 | 6 | 6 | 6 | 0 | 0 | m7 pass 2 0.910743× |
| M | repeat | best | combined | 4.73203 | 4.65814 | 6 | 6 | 6 | 6 | 0 | m9 pass 2 0.323804× |
| M | repeat | solve | combined | 6.6494 | 7.30287 | 6 | 6 | 6 | 6 | 0 | m12 pass 2 0.181196× |
| M | repeat | control | combined | 4.99299 | 5.02598 | 6 | 6 | 6 | 6 | 0 | m9 pass 2 0.323804× |
| M | repeat | checked | combined | 1.05873 | 1.00594 | 2 | 3 | 0 | 0 | 0 | m7 pass 1 1.31658× |
| M | repeat | fast | combined | 1.02354 | 1.12954 | 4 | 5 | 3 | 0 | 0 | m7 pass 1 1.18533× |
| M | repeat | old | new | 1.07049 | 1.1476 | 4 | 4 | 4 | 0 | 0 | m7 pass 1 1.34997× |
| M | repeat | best | new | 1.34662 | 1.42538 | 5 | 5 | 4 | 0 | 0 | m9 pass 2 1.03309× |
| M | repeat | fast | new | 0.291274 | 0.345637 | 0 | 0 | 0 | 0 | 0 | m7 pass 1 4.45997× |
| Prior | repeat | direct | combined | 1.18999 | 1.19509 | 17 | 15 | 15 | 0 | 0 | l8 pass 1 1.46817× |
| Prior | repeat | best | combined | 4.35893 | 4.41199 | 18 | 18 | 18 | 18 | 0 | l7 pass 2 0.32952× |
| Prior | repeat | solve | combined | 6.5264 | 6.65626 | 18 | 18 | 18 | 18 | 1 | l8 pass 1 0.25053× |
| Prior | repeat | control | combined | 4.62843 | 4.64641 | 18 | 18 | 18 | 18 | 0 | l7 pass 2 0.32952× |
| Prior | repeat | checked | combined | 0.989812 | 1.0195 | 8 | 9 | 4 | 0 | 0 | l8 pass 1 1.68574× |
| Prior | repeat | fast | combined | 1.05802 | 1.0329 | 11 | 11 | 6 | 0 | 0 | k8 pass 1 1.27634× |
| Prior | repeat | old | new | 1.02895 | 1.06837 | 12 | 14 | 11 | 0 | 0 | m7 pass 1 1.34997× |
| Prior | repeat | best | new | 1.2859 | 1.31148 | 13 | 15 | 12 | 1 | 0 | k8 pass 2 1.20474× |
| Prior | repeat | fast | new | 0.312121 | 0.307033 | 0 | 0 | 0 | 0 | 0 | k8 pass 1 4.79756× |

## Per-program checks

Each ratio is the lower of two pass ratios. The first three ratios include import. The fourth compares first calls after import. The last three use whole processes. Route codes are explained in the [interface guide](README.md).

| Program | Mode | Route 1 | Route 2 | Old / new | Solve / new | Best / new | Old call / new call | Direct / combined | Best / combined | Fast C / combined |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [n1](../../firststep/motifs/unseen/n1.py) | short | 2 | 2 | 0.948254 | 0.00616298 | 0.00616298 | 0.867882 | 1.06241 | 3.3531 | 0.835781 |
| [n1](../../firststep/motifs/unseen/n1.py) | repeat | 61 | 61 | 3.27986 | 49.5759 | 24.9709 | 17.1233 | 1.14031 | 5.02194 | 0.881362 |
| [n1](../../firststep/motifs/unseen/n1.py) | mixed | 61 | 61 | 2.2014 | 34.7076 | 17.8285 | 3.83329 | 1.05491 | 4.5776 | 0.739109 |
| [n1](../../firststep/motifs/unseen/n1.py) | damaged | 3 | 3 | 0.944638 | 15.2507 | 7.85436 | 0.934361 | 1.10086 | 4.46724 | 0.639991 |
| [n1](../../firststep/motifs/unseen/n1.py) | uniform | 3 | 3 | 0.942968 | 15.6584 | 7.86885 | 0.906782 | 1.07332 | 4.4086 | 0.772255 |
| [n1](../../firststep/motifs/unseen/n1.py) | large | 61 | 61 | 5.50928 | 137.466 | 70.1377 | 17.2619 | 1.11442 | 7.71306 | 0.912553 |
| [n2](../../firststep/motifs/unseen/n2.py) | short | 2 | 2 | 1.01745 | 0.0048432 | 0.0048432 | 0.950178 | 0.876111 | 2.9004 | 0.746108 |
| [n2](../../firststep/motifs/unseen/n2.py) | repeat | 61 | 61 | 2.63078 | 50.5671 | 22.7905 | 13.1648 | 1.13196 | 4.81342 | 0.822665 |
| [n2](../../firststep/motifs/unseen/n2.py) | mixed | 61 | 61 | 1.7353 | 32.6122 | 14.0113 | 3.0145 | 1.11118 | 4.94839 | 0.963718 |
| [n2](../../firststep/motifs/unseen/n2.py) | damaged | 3 | 3 | 0.989794 | 19.1678 | 8.78556 | 0.985252 | 1.06061 | 4.57481 | 0.806671 |
| [n2](../../firststep/motifs/unseen/n2.py) | uniform | 3 | 3 | 0.945623 | 19.703 | 8.73452 | 0.937679 | 1.01956 | 3.94858 | 0.694755 |
| [n2](../../firststep/motifs/unseen/n2.py) | large | 61 | 61 | 3.63884 | 111.462 | 50.6978 | 12.0185 | 1.91473 | 8.59651 | 0.968416 |
| [n3](../../firststep/motifs/unseen/n3.py) | short | 2 | 2 | 0.987418 | 0.00947942 | 0.00947942 | 0.817959 | 0.961127 | 3.2173 | 0.787009 |
| [n3](../../firststep/motifs/unseen/n3.py) | repeat | 61 | 61 | 2.66508 | 72.6555 | 44.6599 | 13.568 | 1.17688 | 5.90348 | 0.911241 |
| [n3](../../firststep/motifs/unseen/n3.py) | mixed | 61 | 61 | 2.05119 | 52.661 | 33.5646 | 3.47183 | 1.16208 | 6.46106 | 0.933525 |
| [n3](../../firststep/motifs/unseen/n3.py) | damaged | 3 | 3 | 0.686527 | 18.9435 | 11.32 | 0.96059 | 0.64296 | 4.60048 | 0.72839 |
| [n3](../../firststep/motifs/unseen/n3.py) | uniform | 3 | 3 | 0.989885 | 24.6534 | 14.887 | 0.973895 | 0.856544 | 5.23618 | 0.701779 |
| [n3](../../firststep/motifs/unseen/n3.py) | large | 61 | 61 | 5.77328 | 243.451 | 146.806 | 24.7377 | 1.35949 | 13.7325 | 0.942557 |
| [n4](../../firststep/motifs/unseen/n4.py) | short | 2 | 2 | 0.986441 | 0.00404895 | 0.00263815 | 0.972215 | 0.937581 | 3.24481 | 0.872335 |
| [n4](../../firststep/motifs/unseen/n4.py) | repeat | 60 | 60 | 2.58369 | 19.0309 | 0.32841 | 14.9312 | 1.00816 | 2.71202 | 0.747827 |
| [n4](../../firststep/motifs/unseen/n4.py) | mixed | 60 | 60 | 1.76244 | 14.6963 | 0.703959 | 2.83621 | 1.10185 | 3.22278 | 0.925644 |
| [n4](../../firststep/motifs/unseen/n4.py) | damaged | 3 | 3 | 0.810619 | 6.31188 | 0.109903 | 0.932006 | 0.954523 | 2.59802 | 0.738487 |
| [n4](../../firststep/motifs/unseen/n4.py) | uniform | 3 | 3 | 0.903271 | 7.48209 | 0.64367 | 0.922597 | 0.904017 | 2.67701 | 0.943747 |
| [n4](../../firststep/motifs/unseen/n4.py) | large | 60 | 60 | 5.40088 | 78.304 | 1.4702 | 25.3033 | 1.50364 | 3.59378 | 1.14622 |
| [n5](../../firststep/motifs/unseen/n5.py) | short | 2 | 2 | 1.0221 | 0.00413632 | 0.00413632 | 0.961339 | 0.975469 | 3.15377 | 0.864662 |
| [n5](../../firststep/motifs/unseen/n5.py) | repeat | 61 | 61 | 2.731 | 34.742 | 34.742 | 11.6709 | 1.09169 | 5.87524 | 0.888401 |
| [n5](../../firststep/motifs/unseen/n5.py) | mixed | 61 | 61 | 1.563 | 18.9885 | 18.9885 | 2.46019 | 0.977588 | 4.81592 | 0.693201 |
| [n5](../../firststep/motifs/unseen/n5.py) | damaged | 3 | 3 | 1.01453 | 14.1406 | 14.1406 | 0.966048 | 1.03137 | 5.16129 | 0.7605 |
| [n5](../../firststep/motifs/unseen/n5.py) | uniform | 3 | 3 | 0.969242 | 13.434 | 13.434 | 1.0031 | 0.860835 | 5.2107 | 0.802856 |
| [n5](../../firststep/motifs/unseen/n5.py) | large | 61 | 61 | 3.71576 | 87.7518 | 87.7518 | 13.7654 | 1.51301 | 13.7926 | 1.09827 |
| [n6](../../firststep/motifs/unseen/n6.py) | short | 2 | 2 | 0.933745 | 0.00439693 | 0.00439693 | 0.871607 | 0.995775 | 3.57191 | 0.891937 |
| [n6](../../firststep/motifs/unseen/n6.py) | repeat | 60 | 60 | 2.30963 | 10.9191 | 10.9191 | 15.1025 | 0.989429 | 3.37474 | 0.789167 |
| [n6](../../firststep/motifs/unseen/n6.py) | mixed | 60 | 60 | 1.765 | 8.1784 | 8.1784 | 2.83385 | 1.13905 | 4.12853 | 0.921932 |
| [n6](../../firststep/motifs/unseen/n6.py) | damaged | 3 | 3 | 0.867298 | 4.30734 | 4.30734 | 0.960011 | 1.01237 | 3.65916 | 0.774947 |
| [n6](../../firststep/motifs/unseen/n6.py) | uniform | 3 | 3 | 0.975731 | 4.57411 | 3.8835 | 0.968819 | 1.03843 | 3.66316 | 0.712985 |
| [n6](../../firststep/motifs/unseen/n6.py) | large | 60 | 60 | 5.51634 | 42.8636 | 42.8636 | 25.8179 | 1.19454 | 5.86304 | 0.981156 |
| [n7](../../firststep/motifs/unseen/n7.py) | short | 2 | 2 | 1.01857 | 0.00769383 | 0.00769383 | 0.89899 | 0.991827 | 3.41479 | 0.841768 |
| [n7](../../firststep/motifs/unseen/n7.py) | repeat | 60 | 61 | 3.36333 | 40.1362 | 40.1362 | 15.706 | 1.29477 | 7.12435 | 1.03967 |
| [n7](../../firststep/motifs/unseen/n7.py) | mixed | 60 | 61 | 2.19977 | 25.9939 | 25.9939 | 3.51216 | 1.22686 | 5.9979 | 0.9961 |
| [n7](../../firststep/motifs/unseen/n7.py) | damaged | 3 | 3 | 1.02257 | 12.7578 | 12.7578 | 1.01535 | 0.949288 | 5.31505 | 0.812134 |
| [n7](../../firststep/motifs/unseen/n7.py) | uniform | 3 | 3 | 0.952526 | 7.88988 | 7.88988 | 0.985472 | 0.893376 | 3.91396 | 0.703374 |
| [n7](../../firststep/motifs/unseen/n7.py) | large | 60 | 61 | 8.47686 | 143.577 | 143.577 | 34.8786 | 1.73819 | 15.0971 | 1.6234 |
| [n8](../../firststep/motifs/unseen/n8.py) | short | 2 | 2 | 1.00304 | 0.0118922 | 0.0118922 | 0.955388 | 1.00952 | 3.31711 | 0.838863 |
| [n8](../../firststep/motifs/unseen/n8.py) | repeat | 61 | 61 | 3.19636 | 67.9761 | 44.9377 | 16.3621 | 1.14824 | 6.3235 | 1.08468 |
| [n8](../../firststep/motifs/unseen/n8.py) | mixed | 61 | 61 | 2.11847 | 45.2251 | 28.6198 | 3.45011 | 0.973041 | 6.16608 | 1.11818 |
| [n8](../../firststep/motifs/unseen/n8.py) | damaged | 3 | 3 | 0.963285 | 20.7233 | 13.1609 | 0.958737 | 0.964902 | 5.50707 | 0.993097 |
| [n8](../../firststep/motifs/unseen/n8.py) | uniform | 3 | 3 | 0.958547 | 14.1863 | 10.712 | 0.954122 | 1.02176 | 4.82849 | 0.610607 |
| [n8](../../firststep/motifs/unseen/n8.py) | large | 61 | 61 | 6.33171 | 233.832 | 160.377 | 21.4467 | 1.26387 | 15.7157 | 1.51852 |
| [n9](../../firststep/motifs/unseen/n9.py) | short | 2 | 2 | 0.942402 | 0.00773513 | 0.00773513 | 0.938642 | 0.916671 | 3.2524 | 0.750458 |
| [n9](../../firststep/motifs/unseen/n9.py) | repeat | 61 | 61 | 2.67254 | 47.0039 | 18.2209 | 10.7952 | 1.33608 | 4.75992 | 1.08033 |
| [n9](../../firststep/motifs/unseen/n9.py) | mixed | 61 | 61 | 1.86537 | 33.236 | 12.3277 | 2.81531 | 1.19387 | 4.67751 | 0.928984 |
| [n9](../../firststep/motifs/unseen/n9.py) | damaged | 3 | 3 | 0.951636 | 17.4407 | 6.52033 | 0.932492 | 0.98351 | 3.93446 | 0.829991 |
| [n9](../../firststep/motifs/unseen/n9.py) | uniform | 3 | 3 | 0.951537 | 11.5601 | 4.87207 | 0.950601 | 1.02335 | 3.87656 | 0.795189 |
| [n9](../../firststep/motifs/unseen/n9.py) | large | 61 | 61 | 2.32786 | 82.5281 | 29.0429 | 12.8851 | 1.12484 | 8.40624 | 1.43158 |
| [n10](../../firststep/motifs/unseen/n10.py) | short | 2 | 2 | 0.929059 | 0.00788193 | 0.00788193 | 0.892977 | 1.0042 | 3.43003 | 0.810388 |
| [n10](../../firststep/motifs/unseen/n10.py) | repeat | 61 | 61 | 1.10074 | 52.1464 | 2.60765 | 2.03113 | 1.10779 | 3.37787 | 1.03339 |
| [n10](../../firststep/motifs/unseen/n10.py) | mixed | 61 | 61 | 0.756811 | 38.2182 | 1.90501 | 0.480646 | 0.911543 | 3.21871 | 0.906996 |
| [n10](../../firststep/motifs/unseen/n10.py) | damaged | 11 | 11 | 0.958741 | 49.5828 | 2.48557 | 0.947987 | 0.986336 | 3.3366 | 0.825658 |
| [n10](../../firststep/motifs/unseen/n10.py) | uniform | 11 | 11 | 0.752168 | 39.1207 | 2.06497 | 0.836852 | 0.960573 | 3.38608 | 1.00032 |
| [n10](../../firststep/motifs/unseen/n10.py) | large | 61 | 61 | 1.49451 | 157.6 | 8.76506 | 3.86886 | 0.719639 | 3.52289 | 0.623257 |
| [n11](../../firststep/motifs/unseen/n11.py) | short | 2 | 2 | 0.996777 | 0.00477556 | 0.00441545 | 0.912726 | 1.09405 | 3.43338 | 0.869983 |
| [n11](../../firststep/motifs/unseen/n11.py) | repeat | 61 | 61 | 2.86001 | 30.2871 | 1.58953 | 12.9185 | 1.24276 | 3.33684 | 1.0102 |
| [n11](../../firststep/motifs/unseen/n11.py) | mixed | 61 | 61 | 1.86983 | 16.817 | 1.02548 | 2.64823 | 1.32162 | 3.60017 | 0.937465 |
| [n11](../../firststep/motifs/unseen/n11.py) | damaged | 3 | 3 | 1.02182 | 10.966 | 0.548607 | 0.999372 | 1.03871 | 2.62291 | 0.88313 |
| [n11](../../firststep/motifs/unseen/n11.py) | uniform | 3 | 3 | 0.953714 | 8.22707 | 0.82327 | 0.952483 | 1.01017 | 2.87733 | 0.782447 |
| [n11](../../firststep/motifs/unseen/n11.py) | large | 61 | 61 | 5.88169 | 109.743 | 14.7916 | 25.6687 | 1.14373 | 3.49434 | 0.85143 |
| [n12](../../firststep/motifs/unseen/n12.py) | short | 2 | 2 | 0.996618 | 0.00631847 | 0.00631847 | 0.926822 | 1.09007 | 3.47233 | 0.93043 |
| [n12](../../firststep/motifs/unseen/n12.py) | repeat | 61 | 61 | 2.94387 | 38.9929 | 28.9792 | 10.4363 | 0.966254 | 5.74493 | 0.878457 |
| [n12](../../firststep/motifs/unseen/n12.py) | mixed | 61 | 61 | 1.92719 | 22.1182 | 19.4441 | 3.29935 | 1.2079 | 5.65621 | 0.934892 |
| [n12](../../firststep/motifs/unseen/n12.py) | damaged | 3 | 3 | 0.96332 | 12.0775 | 9.93314 | 0.973574 | 1.06453 | 5.18209 | 0.822616 |
| [n12](../../firststep/motifs/unseen/n12.py) | uniform | 3 | 3 | 0.94493 | 7.7597 | 7.16154 | 0.928553 | 0.982266 | 4.73635 | 0.625024 |
| [n12](../../firststep/motifs/unseen/n12.py) | large | 61 | 61 | 7.11743 | 121.742 | 106.138 | 33.4509 | 0.995808 | 7.91402 | 0.724544 |
| [k7](../../firststep/unseen/k7.py) | repeat | 60 | 60 | 1.12687 | 12.8576 | 0.428982 | 2.13686 | 1.06396 | 3.706 | 1.08611 |
| [k8](../../firststep/unseen/k8.py) | repeat | 61 | 61 | 1.09012 | 97.2555 | 1.35777 | 1.99233 | 1.05494 | 3.24667 | 0.783491 |
| [k9](../../firststep/unseen/k9.py) | repeat | 60 | 61 | 1.20635 | 12.5628 | 0.779369 | 2.37249 | 1.17876 | 3.09968 | 0.967636 |
| [k10](../../firststep/unseen/k10.py) | repeat | 61 | 61 | 2.3255 | 18.7811 | 3.85162 | 7.93098 | 1.12902 | 3.56389 | 0.816909 |
| [k11](../../firststep/unseen/k11.py) | repeat | 60 | 60 | 2.19814 | 14.0577 | 14.0577 | 12.2224 | 1.11558 | 4.39711 | 1.09357 |
| [k12](../../firststep/unseen/k12.py) | repeat | 61 | 61 | 1.26489 | 54.6646 | 2.93975 | 2.32579 | 1.14998 | 3.83537 | 0.989779 |
| [l7](../../firststep/skips/unseen/l7.py) | repeat | 60 | 60 | 1.21809 | 21.3568 | 0.720432 | 2.47582 | 1.02586 | 3.03472 | 0.842552 |
| [l8](../../firststep/skips/unseen/l8.py) | repeat | 60 | 60 | 0.926447 | 16.3613 | 10.7457 | 3.59575 | 0.68112 | 3.99154 | 0.851921 |
| [l9](../../firststep/skips/unseen/l9.py) | repeat | 60 | 60 | 2.69169 | 15.4542 | 5.85847 | 17.2862 | 1.14605 | 3.92005 | 1.06123 |
| [l10](../../firststep/skips/unseen/l10.py) | repeat | 60 | 60 | 1.21931 | 7.3219 | 0.00706725 | 0.903127 | 0.952192 | 3.33292 | 0.855279 |
| [l11](../../firststep/skips/unseen/l11.py) | repeat | 61 | 61 | 1.31057 | 43.4087 | 2.44183 | 2.42182 | 0.973377 | 3.39436 | 0.94956 |
| [l12](../../firststep/skips/unseen/l12.py) | repeat | 61 | 61 | 3.53808 | 69.8999 | 69.8999 | 13.9105 | 1.20013 | 7.57866 | 0.938314 |
| [m7](../../firststep/segments/unseen/m7.py) | repeat | 61 | 61 | 1.0174 | 30.1402 | 6.26347 | 2.54823 | 1.098 | 3.71776 | 0.843649 |
| [m8](../../firststep/segments/unseen/m8.py) | repeat | 60 | 61 | 3.18375 | 23.1634 | 8.24745 | 14.153 | 1.11617 | 3.84065 | 0.882365 |
| [m9](../../firststep/segments/unseen/m9.py) | repeat | 61 | 61 | 3.13979 | 53.2113 | 0.0731908 | 12.7936 | 1.24908 | 3.08829 | 0.996933 |
| [m10](../../firststep/segments/unseen/m10.py) | repeat | 61 | 61 | 2.45371 | 33.0564 | 32.7223 | 11.905 | 1.11456 | 5.75817 | 1.00083 |
| [m11](../../firststep/segments/unseen/m11.py) | repeat | 61 | 61 | 1.33388 | 56.6527 | 3.1554 | 2.34975 | 1.09874 | 3.84997 | 1.12736 |
| [m12](../../firststep/segments/unseen/m12.py) | repeat | 61 | 61 | 2.43679 | 18.203 | 18.203 | 10.714 | 1.40158 | 5.51889 | 1.09961 |
