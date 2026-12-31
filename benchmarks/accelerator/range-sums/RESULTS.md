# Exact totals over nested integer ranges

[Design](README.md) · [Selection](CHOICES.md) · [Audit](audit.py) · [Pass one](measurements/confirm-1.jsonl) · [Pass two](measurements/confirm-2.jsonl)

On the 24 reserved large jobs the direct loops took 7,417.80× and 7,341.58× the total time of the selected solver. For short jobs the ratios were 0.18× and 0.18×. The independent rational implementation took 10.91× and 12.06× as long on the large jobs. The other finalist took 1.00× and 1.07× as long.

At an outer size of one trillion the mean of the 24 reserved job medians for A was 10.98 and 9.93 microseconds. No one timed an exhaustive loop at this scale. The number of positions counts terms in the problem and does not measure a speed ratio.

All 8,160 confirmation calls gave the exact answer. Each method ran five times per job in interleaved blocks. The two passes used CPython 3.13.18 and 3.15.3 on one Apple Silicon Mac. Pass two reversed the job and method orders. Each measurement starts with an immutable expression and bounds available in memory. It includes local setup but excludes imports, parsing the original source, validation and answer checking.

## Results by scale

A is AS, and B is BQ. Both implement integer power sums. M is an independent reference using rational coefficients. D runs each workload’s direct loops and X uses a shortcut for each familiar calculation. Divide each rival’s sum of medians by the sum for A. A ratio above one favors A. Each row compares 24 jobs.

| Pass | Set | Scale | Rival | A total ms | Rival total ms | Ratio | A wins | Ties | Losses | Min | Max |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Reserved | Short | D | 0.2590 | 0.0478 | 0.184× | 0 | 0 | 24 | 0.085× | 0.365× |
| 1 | Reserved | Short | M | 0.2590 | 4.4163 | 17.048× | 24 | 0 | 0 | 10.318× | 23.443× |
| 1 | Reserved | Short | B | 0.2590 | 0.2563 | 0.990× | 9 | 1 | 14 | 0.881× | 1.298× |
| 1 | Reserved | Middle | D | 0.2735 | 19.7568 | 72.237× | 24 | 0 | 0 | 28.176× | 209.230× |
| 1 | Reserved | Middle | M | 0.2735 | 4.0387 | 14.767× | 24 | 0 | 0 | 9.216× | 18.976× |
| 1 | Reserved | Middle | B | 0.2735 | 0.2742 | 1.003× | 11 | 0 | 13 | 0.810× | 1.412× |
| 1 | Reserved | Large | D | 0.4319 | 3203.5604 | 7,417.795× | 24 | 0 | 0 | 1,616.691× | 18,581.917× |
| 1 | Reserved | Large | M | 0.4319 | 4.7114 | 10.909× | 24 | 0 | 0 | 7.411× | 16.757× |
| 1 | Reserved | Large | B | 0.4319 | 0.4330 | 1.003× | 9 | 0 | 15 | 0.624× | 2.009× |
| 1 | Reserved | Trillion | M | 0.2636 | 4.1807 | 15.861× | 24 | 0 | 0 | 10.833× | 21.687× |
| 1 | Reserved | Trillion | B | 0.2636 | 0.2732 | 1.037× | 14 | 0 | 10 | 0.755× | 1.272× |
| 1 | Familiar | Short | D | 0.1994 | 0.0454 | 0.228× | 0 | 0 | 24 | 0.101× | 0.606× |
| 1 | Familiar | Short | M | 0.1994 | 2.9626 | 14.857× | 24 | 0 | 0 | 10.741× | 17.772× |
| 1 | Familiar | Short | B | 0.1994 | 0.1974 | 0.990× | 10 | 1 | 13 | 0.798× | 1.263× |
| 1 | Familiar | Short | X | 0.1994 | 0.0190 | 0.095× | 0 | 0 | 24 | 0.043× | 0.185× |
| 1 | Familiar | Middle | D | 0.2129 | 19.5366 | 91.776× | 24 | 0 | 0 | 26.028× | 191.667× |
| 1 | Familiar | Middle | M | 0.2129 | 2.9473 | 13.845× | 24 | 0 | 0 | 8.758× | 17.541× |
| 1 | Familiar | Middle | B | 0.2129 | 0.2088 | 0.981× | 8 | 1 | 15 | 0.799× | 1.297× |
| 1 | Familiar | Middle | X | 0.2129 | 0.0214 | 0.101× | 0 | 0 | 24 | 0.050× | 0.217× |
| 1 | Familiar | Large | D | 0.3317 | 3108.0890 | 9,369.955× | 24 | 0 | 0 | 1,708.538× | 23,032.350× |
| 1 | Familiar | Large | M | 0.3317 | 3.6313 | 10.947× | 24 | 0 | 0 | 7.131× | 15.769× |
| 1 | Familiar | Large | B | 0.3317 | 0.3473 | 1.047× | 14 | 0 | 10 | 0.589× | 2.798× |
| 1 | Familiar | Large | X | 0.3317 | 0.0338 | 0.102× | 0 | 0 | 24 | 0.050× | 0.256× |
| 1 | Familiar | Trillion | M | 0.2126 | 3.0157 | 14.186× | 24 | 0 | 0 | 10.436× | 17.627× |
| 1 | Familiar | Trillion | B | 0.2126 | 0.2161 | 1.016× | 13 | 0 | 11 | 0.856× | 1.348× |
| 1 | Familiar | Trillion | X | 0.2126 | 0.0278 | 0.131× | 0 | 0 | 24 | 0.067× | 0.274× |
| 2 | Reserved | Short | D | 0.2183 | 0.0392 | 0.180× | 0 | 0 | 24 | 0.097× | 0.375× |
| 2 | Reserved | Short | M | 0.2183 | 3.8554 | 17.658× | 24 | 0 | 0 | 12.245× | 21.227× |
| 2 | Reserved | Short | B | 0.2183 | 0.2291 | 1.049× | 14 | 0 | 10 | 0.808× | 1.239× |
| 2 | Reserved | Middle | D | 0.2287 | 16.9056 | 73.917× | 24 | 0 | 0 | 28.944× | 234.318× |
| 2 | Reserved | Middle | M | 0.2287 | 3.8651 | 16.900× | 24 | 0 | 0 | 8.249× | 21.428× |
| 2 | Reserved | Middle | B | 0.2287 | 0.2502 | 1.094× | 15 | 0 | 9 | 0.862× | 1.462× |
| 2 | Reserved | Large | D | 0.3946 | 2897.1341 | 7,341.580× | 24 | 0 | 0 | 1,862.298× | 23,604.383× |
| 2 | Reserved | Large | M | 0.3946 | 4.7573 | 12.055× | 24 | 0 | 0 | 6.991× | 19.236× |
| 2 | Reserved | Large | B | 0.3946 | 0.4238 | 1.074× | 13 | 0 | 11 | 0.605× | 1.839× |
| 2 | Reserved | Trillion | M | 0.2384 | 3.9559 | 16.592× | 24 | 0 | 0 | 8.554× | 21.445× |
| 2 | Reserved | Trillion | B | 0.2384 | 0.2599 | 1.090× | 19 | 0 | 5 | 0.700× | 1.383× |
| 2 | Familiar | Short | D | 0.1775 | 0.0378 | 0.213× | 0 | 0 | 24 | 0.103× | 0.602× |
| 2 | Familiar | Short | M | 0.1775 | 2.8130 | 15.851× | 24 | 0 | 0 | 11.061× | 19.703× |
| 2 | Familiar | Short | B | 0.1775 | 0.1783 | 1.005× | 11 | 2 | 11 | 0.832× | 1.255× |
| 2 | Familiar | Short | X | 0.1775 | 0.0167 | 0.094× | 0 | 0 | 24 | 0.044× | 0.208× |
| 2 | Familiar | Middle | D | 0.1901 | 15.8699 | 83.472× | 24 | 0 | 0 | 24.721× | 176.638× |
| 2 | Familiar | Middle | M | 0.1901 | 2.9064 | 15.287× | 24 | 0 | 0 | 11.086× | 19.351× |
| 2 | Familiar | Middle | B | 0.1901 | 0.2027 | 1.066× | 12 | 1 | 11 | 0.750× | 1.513× |
| 2 | Familiar | Middle | X | 0.1901 | 0.0194 | 0.102× | 0 | 0 | 24 | 0.056× | 0.191× |
| 2 | Familiar | Large | D | 0.3642 | 2763.7813 | 7,589.241× | 24 | 0 | 0 | 2,553.992× | 26,865.915× |
| 2 | Familiar | Large | M | 0.3642 | 3.6439 | 10.006× | 24 | 0 | 0 | 4.144× | 15.486× |
| 2 | Familiar | Large | B | 0.3642 | 0.3725 | 1.023× | 12 | 0 | 12 | 0.372× | 3.118× |
| 2 | Familiar | Large | X | 0.3642 | 0.0302 | 0.083× | 0 | 0 | 24 | 0.039× | 0.168× |
| 2 | Familiar | Trillion | M | 0.2003 | 2.9386 | 14.672× | 24 | 0 | 0 | 10.769× | 19.945× |
| 2 | Familiar | Trillion | B | 0.2003 | 0.2040 | 1.019× | 13 | 1 | 10 | 0.779× | 1.349× |
| 2 | Familiar | Trillion | X | 0.2003 | 0.0272 | 0.136× | 0 | 0 | 24 | 0.061× | 0.237× |

## The twofold rule

Require a ratio of at least two in each pass and no loss above 10% within the given group. The same rule applies to every rival. Each column reports whether A met that rule.

| Set | Scale | D | M | B | X |
| --- | --- | --- | --- | --- | --- |
| Reserved | Short | No | Yes | No | — |
| Reserved | Middle | Yes | Yes | No | — |
| Reserved | Large | Yes | Yes | No | — |
| Reserved | Trillion | — | Yes | No | — |
| Familiar | Short | No | Yes | No | No |
| Familiar | Middle | Yes | Yes | No | No |
| Familiar | Large | Yes | Yes | No | No |
| Familiar | Trillion | — | Yes | No | No |

## Development totals in milliseconds

The selection used three blocks of all 24 candidates on familiar applications with different seeds. Development calls are separate from the comparison above. Every method uses the same inputs at the four sizes.

| Rank | Method | Total | 4 | 64 | 200 | 10¹² |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | [AS](python/AS/README.md) | 0.8992 | 0.2190 | 0.2210 | 0.2232 | 0.2360 |
| 2 | [BQ](python/BQ/README.md) | 0.9029 | 0.2147 | 0.2232 | 0.2241 | 0.2410 |
| 3 | [AY](python/AY/README.md) | 0.9867 | 0.2332 | 0.2423 | 0.2442 | 0.2671 |
| 4 | [BU](python/BU/README.md) | 1.0648 | 0.2489 | 0.2593 | 0.2675 | 0.2891 |
| 5 | [BD](python/BD/README.md) | 1.0681 | 0.2609 | 0.2601 | 0.2671 | 0.2800 |
| 6 | [CI](python/CI/README.md) | 1.0799 | 0.2522 | 0.2649 | 0.2690 | 0.2938 |
| 7 | [BJ](python/BJ/README.md) | 1.0818 | 0.2582 | 0.2655 | 0.2728 | 0.2854 |
| 8 | [AM](python/AM/README.md) | 1.1041 | 0.2658 | 0.2727 | 0.2764 | 0.2892 |
| 9 | [BO](python/BO/README.md) | 1.1210 | 0.2690 | 0.2756 | 0.2789 | 0.2976 |
| 10 | [BT](python/BT/README.md) | 1.1433 | 0.2782 | 0.2809 | 0.2850 | 0.2992 |
| 11 | [BY](python/BY/README.md) | 1.1470 | 0.2732 | 0.2837 | 0.2904 | 0.2996 |
| 12 | [BP](python/BP/README.md) | 1.1565 | 0.2795 | 0.2838 | 0.2870 | 0.3062 |
| 13 | [D](python/D/README.md) | 1.1605 | 0.2821 | 0.2856 | 0.2919 | 0.3010 |
| 14 | [BH](python/BH/README.md) | 1.2258 | 0.2898 | 0.2976 | 0.3113 | 0.3270 |
| 15 | [CR](python/CR/README.md) | 1.2285 | 0.2924 | 0.3026 | 0.3052 | 0.3283 |
| 16 | [AA](python/AA/README.md) | 1.2470 | 0.3027 | 0.3118 | 0.3087 | 0.3237 |
| 17 | [AE](python/AE/README.md) | 1.2531 | 0.3007 | 0.3100 | 0.3143 | 0.3280 |
| 18 | [CO](python/CO/README.md) | 1.2602 | 0.2945 | 0.3103 | 0.3173 | 0.3380 |
| 19 | [BW](python/BW/README.md) | 1.3400 | 0.3193 | 0.3350 | 0.3315 | 0.3542 |
| 20 | [CJ](python/CJ/README.md) | 1.3752 | 0.3334 | 0.3374 | 0.3480 | 0.3565 |
| 21 | [AN](python/AN/README.md) | 1.4179 | 0.3392 | 0.3522 | 0.3513 | 0.3752 |
| 22 | [G](python/G/README.md) | 1.5496 | 0.3650 | 0.3814 | 0.3883 | 0.4149 |
| 23 | [R](python/R/README.md) | 1.5733 | 0.3803 | 0.3895 | 0.3950 | 0.4085 |
| 24 | [V](python/V/README.md) | 1.6348 | 0.3913 | 0.4032 | 0.4054 | 0.4348 |

## Pass 1 medians in microseconds

Size gives the number of loops and outer stop. Terms counts the positions in all loops. The application links explain the calculation. Specialist times link to the specialized method.

| Set | Example | Scale | Size | Terms | A | B | D | M | X |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Familiar | [D](applications/D/README.md) | Short | 2 × 4 | 10 | 6.459 | 6.792 | 1.417 | 91.709 | [1.083](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Short | 3 × 4 | 20 | 17.792 | 15.541 | 3.709 | 244.834 | [1.750](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Short | 2 × 4 | 10 | 4.958 | 4.792 | 1.417 | 77.584 | [0.917](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Short | 3 × 4 | 30 | 7.209 | 5.750 | 2.542 | 101.542 | [0.417](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Short | 2 × 4 | 10 | 6.000 | 6.083 | 1.542 | 79.000 | [0.959](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Short | 3 × 4 | 4 | 10.875 | 10.000 | 2.042 | 185.042 | [0.792](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Short | 2 × 4 | 6 | 4.208 | 4.375 | 0.834 | 57.875 | [0.750](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Short | 3 × 4 | 20 | 7.167 | 5.916 | 2.125 | 125.000 | [0.625](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Short | 2 × 4 | 10 | 5.708 | 5.667 | 1.125 | 101.209 | [0.750](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Short | 3 × 4 | 4 | 13.666 | 13.709 | 1.750 | 201.167 | [1.000](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Short | 2 × 4 | 6 | 4.084 | 4.166 | 0.750 | 67.083 | [0.292](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Short | 3 × 4 | 4 | 13.458 | 15.708 | 2.042 | 202.125 | [0.583](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Short | 2 × 4 | 6 | 11.125 | 11.500 | 1.125 | 197.708 | [0.667](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Short | 3 × 4 | 4 | 13.041 | 12.709 | 1.750 | 181.083 | [1.542](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Short | 2 × 4 | 10 | 7.125 | 9.000 | 1.542 | 102.542 | [0.708](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Short | 3 × 4 | 10 | 11.916 | 12.542 | 1.667 | 203.542 | [0.667](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Short | 2 × 4 | 10 | 13.041 | 12.875 | 3.209 | 168.459 | [0.916](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Short | 3 × 4 | 56 | 5.916 | 5.667 | 3.583 | 89.000 | [0.917](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Short | 2 × 4 | 10 | 3.583 | 3.583 | 1.250 | 56.375 | [0.500](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Short | 3 × 4 | 24 | 5.209 | 5.000 | 2.625 | 67.834 | [0.708](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Short | 2 × 4 | 10 | 7.625 | 7.458 | 1.417 | 100.000 | [0.583](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Short | 3 × 4 | 24 | 6.750 | 7.167 | 2.125 | 72.500 | [0.583](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Short | 2 × 4 | 6 | 5.667 | 5.458 | 1.459 | 71.833 | [0.500](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Short | 3 × 4 | 20 | 6.833 | 5.916 | 2.375 | 117.584 | [0.792](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Middle | 2 × 192 | 18,528 | 6.875 | 6.875 | 868.459 | 89.542 | [1.125](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Middle | 3 × 40 | 11,480 | 17.875 | 16.333 | 786.208 | 242.500 | [1.625](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Middle | 2 × 192 | 18,528 | 5.375 | 5.917 | 753.625 | 79.333 | [1.167](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Middle | 3 × 40 | 22,140 | 7.584 | 6.833 | 909.417 | 107.333 | [0.458](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Middle | 2 × 192 | 18,528 | 6.875 | 6.959 | 962.292 | 87.584 | [1.083](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Middle | 3 × 40 | 9,880 | 12.291 | 11.167 | 453.375 | 172.000 | [0.875](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Middle | 2 × 192 | 18,336 | 4.875 | 4.959 | 759.500 | 65.417 | [0.750](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Middle | 3 × 40 | 11,480 | 7.625 | 6.667 | 447.666 | 133.750 | [0.667](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Middle | 2 × 192 | 18,528 | 6.375 | 5.834 | 687.917 | 100.459 | [0.750](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Middle | 3 × 40 | 9,880 | 12.833 | 14.458 | 396.167 | 208.208 | [1.125](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Middle | 2 × 192 | 18,336 | 4.542 | 5.333 | 800.667 | 72.958 | [0.459](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Middle | 3 × 40 | 9,880 | 13.208 | 14.959 | 696.750 | 203.500 | [0.666](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Middle | 2 × 192 | 18,336 | 11.625 | 11.583 | 1229.042 | 185.708 | [0.791](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Middle | 3 × 40 | 9,880 | 13.500 | 12.041 | 351.375 | 183.833 | [1.625](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Middle | 2 × 192 | 18,528 | 9.667 | 12.542 | 1226.334 | 115.250 | [0.875](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Middle | 3 × 40 | 10,660 | 12.167 | 10.542 | 504.583 | 187.833 | [0.667](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Middle | 2 × 192 | 18,528 | 4.166 | 4.084 | 593.792 | 57.333 | [0.458](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Middle | 3 × 40 | 34,400 | 6.375 | 6.250 | 1221.875 | 89.541 | [1.042](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Middle | 2 × 192 | 18,528 | 3.708 | 3.667 | 597.583 | 55.375 | [0.542](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Middle | 3 × 40 | 31,200 | 5.958 | 5.083 | 1140.334 | 64.375 | [0.791](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Middle | 2 × 192 | 18,528 | 14.083 | 11.250 | 1512.459 | 123.333 | [1.000](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Middle | 3 × 40 | 31,200 | 11.125 | 12.625 | 1205.417 | 121.584 | [1.542](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Middle | 2 × 192 | 18,336 | 6.542 | 6.458 | 983.625 | 76.959 | [0.584](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Middle | 3 × 40 | 11,480 | 7.625 | 6.375 | 448.167 | 123.625 | [0.750](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Large | 2 × 2,400 | 2,881,200 | 10.083 | 10.917 | 156469.417 | 116.375 | [2.583](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Large | 3 × 192 | 1,198,144 | 25.750 | 30.208 | 82817.667 | 279.667 | [2.625](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Large | 2 × 2,400 | 2,881,200 | 7.417 | 20.750 | 151205.417 | 116.958 | [1.792](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Large | 3 × 192 | 2,377,760 | 10.375 | 15.209 | 93730.459 | 139.375 | [1.042](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Large | 2 × 2,400 | 2,881,200 | 14.666 | 12.625 | 190294.833 | 139.708 | [1.667](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Large | 3 × 192 | 1,161,280 | 19.958 | 17.250 | 48807.834 | 223.583 | [1.209](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Large | 2 × 2,400 | 2,878,800 | 9.792 | 9.417 | 145268.958 | 91.375 | [1.417](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Large | 3 × 192 | 1,198,144 | 16.417 | 9.666 | 44201.333 | 139.750 | [1.250](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Large | 2 × 2,400 | 2,881,200 | 8.000 | 8.333 | 151749.500 | 110.042 | [1.125](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Large | 3 × 192 | 1,161,280 | 13.750 | 13.834 | 44124.167 | 207.667 | [1.083](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Large | 2 × 2,400 | 2,878,800 | 14.875 | 12.292 | 152622.166 | 110.958 | [0.958](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Large | 3 × 192 | 1,161,280 | 16.708 | 19.250 | 84705.375 | 219.834 | [0.834](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Large | 2 × 2,400 | 2,878,800 | 19.625 | 21.958 | 255821.416 | 241.292 | [2.500](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Large | 3 × 192 | 1,161,280 | 23.167 | 21.125 | 39581.708 | 241.209 | [2.208](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Large | 2 × 2,400 | 2,881,200 | 19.042 | 22.916 | 224584.250 | 135.792 | [1.292](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Large | 3 × 192 | 1,179,616 | 15.375 | 17.208 | 69046.208 | 205.292 | [0.958](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Large | 2 × 2,400 | 2,881,200 | 8.333 | 7.250 | 116251.625 | 82.458 | [0.708](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Large | 3 × 192 | 3,594,240 | 12.500 | 8.791 | 136088.709 | 103.792 | [1.417](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Large | 2 × 2,400 | 2,881,200 | 8.042 | 9.166 | 127879.458 | 110.083 | [1.167](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Large | 3 × 192 | 3,520,512 | 10.416 | 9.583 | 137663.708 | 111.000 | [1.583](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Large | 2 × 2,400 | 2,881,200 | 12.750 | 14.791 | 293662.458 | 164.792 | [0.875](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Large | 3 × 192 | 3,520,512 | 13.417 | 14.875 | 129608.750 | 130.125 | [1.292](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Large | 2 × 2,400 | 2,878,800 | 10.709 | 12.083 | 181915.916 | 86.500 | [0.917](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Large | 3 × 192 | 1,198,144 | 10.541 | 7.791 | 49987.625 | 123.708 | [1.291](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 6.416 | 6.875 | — | 86.750 | [1.250](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,667,166,666,666,667,000,000,000,000 | 18.250 | 18.625 | — | 242.500 | [2.042](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 5.542 | 6.125 | — | 81.458 | [1.209](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Trillion | 3 × 1,000,000,000,000 | 333,333,333,333,833,333,333,333,500,000,000,000 | 7.167 | 6.333 | — | 109.167 | [0.709](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 6.916 | 7.084 | — | 89.709 | [1.542](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 13.584 | 11.625 | — | 180.791 | [1.250](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Trillion | 2 × 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 4.708 | 4.959 | — | 68.583 | [1.292](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,667,166,666,666,667,000,000,000,000 | 7.417 | 7.000 | — | 129.791 | [0.916](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 6.541 | 6.416 | — | 108.917 | [1.125](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 18.250 | 20.792 | — | 249.750 | [1.792](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Trillion | 2 × 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 4.416 | 4.875 | — | 68.500 | [0.584](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 14.291 | 15.834 | — | 219.750 | [0.958](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Trillion | 2 × 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 11.292 | 12.292 | — | 199.042 | [1.042](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 17.000 | 16.375 | — | 215.458 | [2.666](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 7.666 | 10.333 | — | 110.541 | [1.000](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,666,666,666,666,666,500,000,000,000 | 12.500 | 11.958 | — | 194.542 | [1.000](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 4.292 | 4.375 | — | 56.000 | [0.666](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Trillion | 3 × 1,000,000,000,000 | 500,000,000,001,500,000,000,000,000,000,000,000 | 7.584 | 7.041 | — | 99.125 | [1.459](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 3.292 | 3.875 | — | 57.250 | [0.709](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Trillion | 3 × 1,000,000,000,000 | 499,999,999,999,500,000,000,000,000,000,000,000 | 6.459 | 5.667 | — | 72.084 | [0.917](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 8.083 | 8.167 | — | 106.333 | [0.833](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Trillion | 3 × 1,000,000,000,000 | 499,999,999,999,500,000,000,000,000,000,000,000 | 7.167 | 6.666 | — | 74.792 | [1.000](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Trillion | 2 × 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 6.333 | 6.084 | — | 73.667 | [0.833](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,667,166,666,666,667,000,000,000,000 | 7.417 | 6.708 | — | 121.209 | [0.958](specialists/CR/README.md) |
| Reserved | [D](new/D/README.md) | Short | 3 × 4 | 4 | 12.167 | 12.667 | 2.167 | 186.416 | — |
| Reserved | [G](new/G/README.md) | Short | 2 × 4 | 10 | 17.875 | 17.042 | 2.708 | 321.209 | — |
| Reserved | [R](new/R/README.md) | Short | 3 × 4 | 4 | 14.000 | 13.792 | 1.708 | 215.334 | — |
| Reserved | [V](new/V/README.md) | Short | 2 × 4 | 10 | 5.292 | 5.500 | 1.875 | 69.417 | — |
| Reserved | [AA](new/AA/README.md) | Short | 3 × 4 | 20 | 7.875 | 7.250 | 2.291 | 141.000 | — |
| Reserved | [AE](new/AE/README.md) | Short | 2 × 4 | 10 | 5.667 | 5.584 | 1.541 | 78.250 | — |
| Reserved | [AM](new/AM/README.md) | Short | 3 × 4 | 20 | 26.667 | 23.833 | 4.459 | 625.167 | — |
| Reserved | [AN](new/AN/README.md) | Short | 2 × 4 | 10 | 6.500 | 6.500 | 1.375 | 100.667 | — |
| Reserved | [AS](new/AS/README.md) | Short | 3 × 4 | 10 | 13.375 | 13.333 | 2.125 | 225.833 | — |
| Reserved | [AY](new/AY/README.md) | Short | 2 × 4 | 10 | 13.500 | 14.500 | 1.459 | 251.959 | — |
| Reserved | [BD](new/BD/README.md) | Short | 3 × 4 | 30 | 6.917 | 6.375 | 2.208 | 134.959 | — |
| Reserved | [BH](new/BH/README.md) | Short | 2 × 4 | 6 | 9.583 | 9.917 | 1.250 | 159.084 | — |
| Reserved | [BJ](new/BJ/README.md) | Short | 3 × 4 | 10 | 8.375 | 7.375 | 2.250 | 131.084 | — |
| Reserved | [BO](new/BO/README.md) | Short | 2 × 4 | 10 | 7.292 | 8.208 | 1.291 | 121.792 | — |
| Reserved | [BP](new/BP/README.md) | Short | 3 × 4 | 4 | 5.958 | 6.083 | 1.334 | 100.667 | — |
| Reserved | [BQ](new/BQ/README.md) | Short | 2 × 4 | 6 | 6.375 | 6.250 | 0.875 | 84.500 | — |
| Reserved | [BT](new/BT/README.md) | Short | 3 × 4 | 40 | 10.625 | 9.583 | 3.875 | 109.625 | — |
| Reserved | [BU](new/BU/README.md) | Short | 2 × 4 | 10 | 6.792 | 6.708 | 1.417 | 95.625 | — |
| Reserved | [BW](new/BW/README.md) | Short | 3 × 4 | 20 | 14.542 | 12.875 | 2.709 | 255.042 | — |
| Reserved | [BY](new/BY/README.md) | Short | 2 × 4 | 10 | 6.667 | 8.000 | 1.792 | 107.958 | — |
| Reserved | [CI](new/CI/README.md) | Short | 3 × 4 | 10 | 26.500 | 25.542 | 2.250 | 462.333 | — |
| Reserved | [CJ](new/CJ/README.md) | Short | 2 × 4 | 6 | 5.166 | 5.542 | 1.042 | 71.209 | — |
| Reserved | [CO](new/CO/README.md) | Short | 3 × 4 | 20 | 10.292 | 9.542 | 2.625 | 165.875 | — |
| Reserved | [CR](new/CR/README.md) | Short | 2 × 4 | 6 | 11.042 | 14.333 | 1.125 | 201.250 | — |
| Reserved | [D](new/D/README.md) | Middle | 3 × 40 | 9,880 | 15.125 | 16.167 | 628.167 | 217.084 | — |
| Reserved | [G](new/G/README.md) | Middle | 2 × 192 | 18,528 | 6.333 | 7.833 | 684.625 | 111.250 | — |
| Reserved | [R](new/R/README.md) | Middle | 3 × 40 | 9,880 | 12.291 | 13.250 | 434.708 | 191.291 | — |
| Reserved | [V](new/V/README.md) | Middle | 2 × 192 | 18,528 | 5.959 | 8.417 | 869.084 | 61.708 | — |
| Reserved | [AA](new/AA/README.md) | Middle | 3 × 40 | 11,480 | 7.750 | 6.750 | 370.417 | 131.583 | — |
| Reserved | [AE](new/AE/README.md) | Middle | 2 × 192 | 18,528 | 5.625 | 5.083 | 616.583 | 75.500 | — |
| Reserved | [AM](new/AM/README.md) | Middle | 3 × 40 | 11,480 | 25.375 | 20.750 | 714.958 | 348.458 | — |
| Reserved | [AN](new/AN/README.md) | Middle | 2 × 192 | 18,528 | 7.041 | 6.917 | 973.167 | 98.250 | — |
| Reserved | [AS](new/AS/README.md) | Middle | 3 × 40 | 10,660 | 15.041 | 14.417 | 485.792 | 245.916 | — |
| Reserved | [AY](new/AY/README.md) | Middle | 2 × 192 | 18,528 | 19.542 | 21.916 | 913.959 | 278.417 | — |
| Reserved | [BD](new/BD/README.md) | Middle | 3 × 40 | 12,300 | 7.458 | 6.333 | 388.417 | 131.833 | — |
| Reserved | [BH](new/BH/README.md) | Middle | 2 × 192 | 18,336 | 9.875 | 13.083 | 1390.791 | 169.375 | — |
| Reserved | [BJ](new/BJ/README.md) | Middle | 3 × 40 | 10,660 | 8.833 | 7.500 | 626.250 | 122.500 | — |
| Reserved | [BO](new/BO/README.md) | Middle | 2 × 192 | 18,528 | 6.500 | 7.583 | 685.208 | 109.917 | — |
| Reserved | [BP](new/BP/README.md) | Middle | 3 × 40 | 9,880 | 6.542 | 6.166 | 432.166 | 97.250 | — |
| Reserved | [BQ](new/BQ/README.md) | Middle | 2 × 192 | 18,336 | 10.250 | 8.875 | 990.334 | 94.459 | — |
| Reserved | [BT](new/BT/README.md) | Middle | 3 × 40 | 32,800 | 10.708 | 9.875 | 1484.125 | 117.542 | — |
| Reserved | [BU](new/BU/README.md) | Middle | 2 × 192 | 18,528 | 8.084 | 7.209 | 1500.500 | 105.542 | — |
| Reserved | [BW](new/BW/README.md) | Middle | 3 × 40 | 11,480 | 24.125 | 19.541 | 697.166 | 314.542 | — |
| Reserved | [BY](new/BY/README.md) | Middle | 2 × 192 | 18,528 | 8.042 | 9.416 | 1682.625 | 110.583 | — |
| Reserved | [CI](new/CI/README.md) | Middle | 3 × 40 | 10,660 | 24.709 | 26.375 | 713.875 | 468.875 | — |
| Reserved | [CJ](new/CJ/README.md) | Middle | 2 × 192 | 18,336 | 5.834 | 6.292 | 1088.959 | 78.917 | — |
| Reserved | [CO](new/CO/README.md) | Middle | 3 × 40 | 11,480 | 10.584 | 9.458 | 613.875 | 164.125 | — |
| Reserved | [CR](new/CR/README.md) | Middle | 2 × 192 | 18,336 | 11.875 | 15.000 | 771.083 | 193.792 | — |
| Reserved | [D](new/D/README.md) | Large | 3 × 192 | 1,161,280 | 18.542 | 20.458 | 70138.791 | 192.958 | — |
| Reserved | [G](new/G/README.md) | Large | 2 × 2,400 | 2,881,200 | 15.542 | 14.000 | 129131.541 | 129.709 | — |
| Reserved | [R](new/R/README.md) | Large | 3 × 192 | 1,161,280 | 34.792 | 21.708 | 56247.917 | 257.834 | — |
| Reserved | [V](new/V/README.md) | Large | 2 × 2,400 | 2,881,200 | 10.541 | 12.125 | 159629.083 | 102.125 | — |
| Reserved | [AA](new/AA/README.md) | Large | 3 × 192 | 1,198,144 | 7.875 | 7.000 | 42009.584 | 131.959 | — |
| Reserved | [AE](new/AE/README.md) | Large | 2 × 2,400 | 2,881,200 | 6.500 | 8.375 | 120782.458 | 84.791 | — |
| Reserved | [AM](new/AM/README.md) | Large | 3 × 192 | 1,198,144 | 22.375 | 20.000 | 67071.542 | 300.708 | — |
| Reserved | [AN](new/AN/README.md) | Large | 2 × 2,400 | 2,881,200 | 13.625 | 27.375 | 204562.875 | 149.333 | — |
| Reserved | [AS](new/AS/README.md) | Large | 3 × 192 | 1,179,616 | 17.500 | 16.208 | 52214.041 | 252.500 | — |
| Reserved | [AY](new/AY/README.md) | Large | 2 × 2,400 | 2,881,200 | 24.666 | 27.875 | 147146.791 | 305.792 | — |
| Reserved | [BD](new/BD/README.md) | Large | 3 × 192 | 1,216,672 | 15.750 | 10.916 | 40448.417 | 155.583 | — |
| Reserved | [BH](new/BH/README.md) | Large | 2 × 2,400 | 2,878,800 | 17.917 | 17.708 | 279927.958 | 212.625 | — |
| Reserved | [BJ](new/BJ/README.md) | Large | 3 × 192 | 1,179,616 | 16.917 | 15.542 | 78349.959 | 174.583 | — |
| Reserved | [BO](new/BO/README.md) | Large | 2 × 2,400 | 2,881,200 | 20.083 | 15.041 | 155853.750 | 161.750 | — |
| Reserved | [BP](new/BP/README.md) | Large | 3 × 192 | 1,161,280 | 13.750 | 14.042 | 53448.625 | 154.125 | — |
| Reserved | [BQ](new/BQ/README.md) | Large | 2 × 2,400 | 2,878,800 | 16.000 | 15.125 | 211200.000 | 143.334 | — |
| Reserved | [BT](new/BT/README.md) | Large | 3 × 192 | 3,557,376 | 16.166 | 15.709 | 151254.834 | 146.250 | — |
| Reserved | [BU](new/BU/README.md) | Large | 2 × 2,400 | 2,881,200 | 15.500 | 14.625 | 284142.542 | 142.875 | — |
| Reserved | [BW](new/BW/README.md) | Large | 3 × 192 | 1,198,144 | 15.959 | 12.875 | 55473.167 | 256.292 | — |
| Reserved | [BY](new/BY/README.md) | Large | 2 × 2,400 | 2,881,200 | 16.833 | 15.125 | 308062.667 | 156.584 | — |
| Reserved | [CI](new/CI/README.md) | Large | 3 × 192 | 1,179,616 | 41.250 | 57.167 | 84180.000 | 526.250 | — |
| Reserved | [CJ](new/CJ/README.md) | Large | 2 × 2,400 | 2,878,800 | 13.000 | 13.625 | 223676.959 | 118.292 | — |
| Reserved | [CO](new/CO/README.md) | Large | 3 × 192 | 1,198,144 | 19.667 | 16.250 | 77398.000 | 212.084 | — |
| Reserved | [CR](new/CR/README.md) | Large | 2 × 2,400 | 2,878,800 | 21.125 | 24.167 | 151208.917 | 243.084 | — |
| Reserved | [D](new/D/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 13.833 | 15.375 | — | 199.875 | — |
| Reserved | [G](new/G/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 6.792 | 7.625 | — | 114.167 | — |
| Reserved | [R](new/R/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 12.333 | 12.542 | — | 193.750 | — |
| Reserved | [V](new/V/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 5.500 | 5.916 | — | 66.917 | — |
| Reserved | [AA](new/AA/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,667,166,666,666,667,000,000,000,000 | 9.041 | 8.083 | — | 135.542 | — |
| Reserved | [AE](new/AE/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 6.125 | 5.958 | — | 81.166 | — |
| Reserved | [AM](new/AM/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,667,166,666,666,667,000,000,000,000 | 17.292 | 16.417 | — | 317.916 | — |
| Reserved | [AN](new/AN/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 7.792 | 8.000 | — | 107.125 | — |
| Reserved | [AS](new/AS/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,666,666,666,666,666,500,000,000,000 | 17.000 | 18.208 | — | 254.542 | — |
| Reserved | [AY](new/AY/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 14.958 | 17.291 | — | 263.333 | — |
| Reserved | [BD](new/BD/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,667,666,666,666,667,500,000,000,000 | 13.958 | 10.542 | — | 302.709 | — |
| Reserved | [BH](new/BH/README.md) | Trillion | 2 × 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 9.334 | 11.333 | — | 170.958 | — |
| Reserved | [BJ](new/BJ/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,666,666,666,666,666,500,000,000,000 | 8.958 | 7.791 | — | 130.334 | — |
| Reserved | [BO](new/BO/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 7.000 | 7.459 | — | 109.083 | — |
| Reserved | [BP](new/BP/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 6.875 | 8.375 | — | 99.584 | — |
| Reserved | [BQ](new/BQ/README.md) | Trillion | 2 × 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 7.625 | 7.167 | — | 91.500 | — |
| Reserved | [BT](new/BT/README.md) | Trillion | 3 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000,000,000,000,000 | 10.166 | 9.209 | — | 110.125 | — |
| Reserved | [BU](new/BU/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 9.083 | 8.958 | — | 107.209 | — |
| Reserved | [BW](new/BW/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,667,166,666,666,667,000,000,000,000 | 14.333 | 13.959 | — | 265.750 | — |
| Reserved | [BY](new/BY/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 7.250 | 8.458 | — | 112.083 | — |
| Reserved | [CI](new/CI/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,666,666,666,666,666,500,000,000,000 | 27.041 | 30.250 | — | 492.917 | — |
| Reserved | [CJ](new/CJ/README.md) | Trillion | 2 × 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 5.250 | 6.042 | — | 72.959 | — |
| Reserved | [CO](new/CO/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,667,166,666,666,667,000,000,000,000 | 14.250 | 13.291 | — | 178.208 | — |
| Reserved | [CR](new/CR/README.md) | Trillion | 2 × 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 11.792 | 15.000 | — | 202.958 | — |

## Pass 2 medians in microseconds

Size gives the number of loops and outer stop. Terms counts the positions in all loops. The application links explain the calculation. Specialist times link to the specialized method.

| Set | Example | Scale | Size | Terms | A | B | D | M | X |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Familiar | [D](applications/D/README.md) | Short | 2 × 4 | 10 | 6.083 | 6.333 | 1.334 | 89.375 | [0.875](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Short | 3 × 4 | 20 | 14.959 | 14.000 | 3.000 | 238.041 | [1.541](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Short | 2 × 4 | 10 | 4.209 | 4.958 | 1.000 | 75.709 | [0.875](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Short | 3 × 4 | 30 | 6.542 | 5.458 | 2.250 | 97.875 | [0.333](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Short | 2 × 4 | 10 | 5.792 | 5.333 | 1.250 | 79.792 | [0.708](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Short | 3 × 4 | 4 | 10.417 | 9.208 | 1.667 | 161.416 | [0.750](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Short | 2 × 4 | 6 | 5.500 | 5.167 | 1.042 | 60.833 | [0.750](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Short | 3 × 4 | 20 | 7.917 | 6.583 | 2.333 | 136.250 | [0.583](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Short | 2 × 4 | 10 | 5.834 | 5.833 | 1.042 | 99.375 | [0.625](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Short | 3 × 4 | 4 | 12.375 | 13.958 | 1.375 | 212.292 | [0.875](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Short | 2 × 4 | 6 | 3.709 | 3.792 | 0.833 | 65.667 | [0.292](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Short | 3 × 4 | 4 | 13.250 | 14.833 | 1.667 | 219.625 | [0.584](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Short | 2 × 4 | 6 | 9.292 | 11.417 | 0.958 | 183.084 | [0.584](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Short | 3 × 4 | 4 | 12.750 | 12.750 | 1.500 | 180.625 | [1.500](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Short | 2 × 4 | 10 | 6.542 | 8.209 | 1.125 | 102.792 | [0.500](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Short | 3 × 4 | 10 | 11.416 | 10.042 | 1.417 | 189.667 | [0.667](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Short | 2 × 4 | 10 | 3.334 | 3.334 | 0.875 | 54.333 | [0.375](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Short | 3 × 4 | 56 | 5.333 | 5.500 | 3.208 | 85.625 | [0.917](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Short | 2 × 4 | 10 | 3.084 | 3.417 | 1.167 | 58.458 | [0.500](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Short | 3 × 4 | 24 | 4.959 | 4.542 | 2.083 | 64.750 | [0.584](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Short | 2 × 4 | 10 | 5.916 | 6.792 | 1.292 | 98.750 | [0.500](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Short | 3 × 4 | 24 | 6.583 | 5.708 | 2.000 | 73.209 | [0.584](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Short | 2 × 4 | 6 | 4.834 | 5.250 | 1.166 | 67.833 | [0.500](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Short | 3 × 4 | 20 | 6.833 | 5.917 | 2.250 | 117.625 | [0.709](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Middle | 2 × 192 | 18,528 | 9.667 | 7.250 | 749.625 | 107.166 | [1.333](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Middle | 3 × 40 | 11,480 | 15.875 | 15.750 | 634.875 | 239.583 | [1.500](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Middle | 2 × 192 | 18,528 | 5.333 | 5.333 | 636.708 | 77.458 | [0.916](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Middle | 3 × 40 | 22,140 | 7.333 | 6.791 | 737.916 | 101.875 | [0.542](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Middle | 2 × 192 | 18,528 | 6.250 | 6.000 | 648.791 | 82.459 | [0.875](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Middle | 3 × 40 | 9,880 | 10.333 | 10.084 | 348.958 | 165.250 | [0.916](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Middle | 2 × 192 | 18,336 | 4.250 | 4.500 | 705.625 | 63.667 | [0.708](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Middle | 3 × 40 | 11,480 | 6.792 | 7.167 | 316.291 | 125.750 | [0.667](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Middle | 2 × 192 | 18,528 | 5.625 | 6.125 | 515.416 | 102.458 | [0.625](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Middle | 3 × 40 | 9,880 | 12.417 | 18.792 | 306.959 | 202.250 | [0.875](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Middle | 2 × 192 | 18,336 | 4.375 | 4.875 | 772.792 | 73.041 | [0.458](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Middle | 3 × 40 | 9,880 | 12.625 | 15.167 | 548.125 | 213.208 | [0.708](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Middle | 2 × 192 | 18,336 | 10.333 | 13.708 | 1145.750 | 199.959 | [0.791](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Middle | 3 × 40 | 9,880 | 13.541 | 14.833 | 387.500 | 204.292 | [1.584](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Middle | 2 × 192 | 18,528 | 7.958 | 10.208 | 1009.792 | 114.875 | [0.834](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Middle | 3 × 40 | 10,660 | 10.541 | 10.417 | 436.125 | 181.833 | [0.750](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Middle | 2 × 192 | 18,528 | 3.875 | 3.584 | 422.084 | 55.167 | [0.333](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Middle | 3 × 40 | 34,400 | 6.333 | 5.834 | 936.542 | 89.334 | [0.917](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Middle | 2 × 192 | 18,528 | 3.708 | 3.917 | 559.458 | 62.792 | [0.708](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Middle | 3 × 40 | 31,200 | 6.333 | 5.542 | 917.375 | 70.583 | [0.750](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Middle | 2 × 192 | 18,528 | 7.292 | 7.209 | 927.458 | 100.208 | [0.583](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Middle | 3 × 40 | 31,200 | 6.250 | 7.000 | 1070.584 | 76.666 | [0.667](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Middle | 2 × 192 | 18,336 | 6.500 | 5.959 | 801.875 | 73.417 | [0.667](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Middle | 3 × 40 | 11,480 | 6.584 | 6.667 | 333.292 | 123.084 | [0.667](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Large | 2 × 2,400 | 2,881,200 | 11.584 | 8.875 | 126293.125 | 90.000 | [1.167](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Large | 3 × 192 | 1,198,144 | 26.041 | 36.458 | 71247.875 | 270.333 | [2.416](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Large | 2 × 2,400 | 2,881,200 | 26.792 | 12.417 | 141944.917 | 146.709 | [2.167](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Large | 3 × 192 | 2,377,760 | 25.417 | 9.458 | 89658.875 | 105.333 | [1.000](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Large | 2 × 2,400 | 2,881,200 | 9.292 | 11.208 | 153206.750 | 102.459 | [1.250](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Large | 3 × 192 | 1,161,280 | 15.625 | 14.458 | 45666.917 | 190.375 | [1.041](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Large | 2 × 2,400 | 2,878,800 | 9.792 | 13.708 | 126407.500 | 102.333 | [1.208](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Large | 3 × 192 | 1,198,144 | 10.250 | 8.917 | 42709.042 | 140.959 | [0.958](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Large | 2 × 2,400 | 2,881,200 | 13.208 | 14.750 | 128919.584 | 148.667 | [1.417](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Large | 3 × 192 | 1,161,280 | 17.167 | 19.500 | 44034.750 | 228.708 | [1.083](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Large | 2 × 2,400 | 2,878,800 | 10.459 | 12.083 | 145142.625 | 126.458 | [0.917](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Large | 3 × 192 | 1,161,280 | 23.042 | 21.916 | 75065.917 | 265.459 | [1.292](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Large | 2 × 2,400 | 2,878,800 | 21.667 | 19.542 | 232593.333 | 221.500 | [1.042](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Large | 3 × 192 | 1,161,280 | 19.209 | 16.375 | 49059.625 | 223.458 | [2.042](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Large | 2 × 2,400 | 2,881,200 | 13.125 | 13.292 | 190790.542 | 153.208 | [0.875](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Large | 3 × 192 | 1,179,616 | 16.958 | 16.625 | 62419.667 | 219.709 | [1.375](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Large | 2 × 2,400 | 2,881,200 | 7.042 | 21.958 | 109314.667 | 101.625 | [0.833](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Large | 3 × 192 | 3,594,240 | 10.917 | 22.041 | 132482.750 | 136.083 | [1.833](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Large | 2 × 2,400 | 2,881,200 | 3.958 | 4.667 | 106335.291 | 61.292 | [0.583](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Large | 3 × 192 | 3,520,512 | 11.875 | 25.416 | 139426.625 | 118.625 | [0.916](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Large | 2 × 2,400 | 2,881,200 | 24.458 | 18.625 | 229062.625 | 154.750 | [1.334](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Large | 3 × 192 | 3,520,512 | 16.417 | 9.333 | 117526.083 | 81.958 | [1.125](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Large | 2 × 2,400 | 2,878,800 | 10.792 | 12.917 | 159536.709 | 116.292 | [1.000](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Large | 3 × 192 | 1,198,144 | 9.084 | 7.917 | 44935.542 | 137.583 | [1.375](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 7.292 | 7.167 | — | 93.666 | [1.125](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,667,166,666,666,667,000,000,000,000 | 15.958 | 15.583 | — | 247.042 | [2.417](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 5.917 | 5.792 | — | 84.250 | [1.333](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Trillion | 3 × 1,000,000,000,000 | 333,333,333,333,833,333,333,333,500,000,000,000 | 7.917 | 6.167 | — | 102.792 | [0.791](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 6.625 | 6.166 | — | 83.000 | [1.167](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 11.500 | 11.792 | — | 173.167 | [1.250](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Trillion | 2 × 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 4.542 | 4.500 | — | 63.167 | [1.042](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,667,166,666,666,667,000,000,000,000 | 7.625 | 6.625 | — | 127.459 | [0.792](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 6.041 | 6.500 | — | 99.458 | [1.166](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 13.375 | 14.083 | — | 213.417 | [1.292](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Trillion | 2 × 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 3.958 | 5.334 | — | 77.625 | [0.542](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 14.958 | 16.167 | — | 210.541 | [0.916](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Trillion | 2 × 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 9.541 | 12.875 | — | 190.291 | [1.125](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 16.792 | 14.667 | — | 201.958 | [2.125](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 8.083 | 10.000 | — | 112.708 | [0.958](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,666,666,666,666,666,500,000,000,000 | 11.625 | 11.625 | — | 190.417 | [1.208](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 3.834 | 4.458 | — | 60.292 | [0.584](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Trillion | 3 × 1,000,000,000,000 | 500,000,000,001,500,000,000,000,000,000,000,000 | 7.042 | 5.750 | — | 95.583 | [1.666](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 3.875 | 4.167 | — | 59.625 | [0.750](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Trillion | 3 × 1,000,000,000,000 | 499,999,999,999,500,000,000,000,000,000,000,000 | 5.875 | 5.916 | — | 68.708 | [0.834](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 7.167 | 7.875 | — | 108.083 | [1.083](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Trillion | 3 × 1,000,000,000,000 | 499,999,999,999,500,000,000,000,000,000,000,000 | 7.541 | 7.000 | — | 81.208 | [1.125](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Trillion | 2 × 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 5.792 | 5.959 | — | 71.292 | [0.833](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,667,166,666,666,667,000,000,000,000 | 7.416 | 7.833 | — | 122.833 | [1.125](specialists/CR/README.md) |
| Reserved | [D](new/D/README.md) | Short | 3 × 4 | 4 | 12.542 | 13.958 | 1.875 | 198.417 | — |
| Reserved | [G](new/G/README.md) | Short | 2 × 4 | 10 | 5.750 | 6.417 | 0.917 | 102.500 | — |
| Reserved | [R](new/R/README.md) | Short | 3 × 4 | 4 | 11.166 | 12.417 | 1.542 | 195.666 | — |
| Reserved | [V](new/V/README.md) | Short | 2 × 4 | 10 | 4.083 | 4.375 | 1.208 | 61.083 | — |
| Reserved | [AA](new/AA/README.md) | Short | 3 × 4 | 20 | 7.375 | 5.958 | 1.875 | 133.875 | — |
| Reserved | [AE](new/AE/README.md) | Short | 2 × 4 | 10 | 4.459 | 4.625 | 1.083 | 77.292 | — |
| Reserved | [AM](new/AM/README.md) | Short | 3 × 4 | 20 | 15.125 | 13.167 | 1.875 | 299.750 | — |
| Reserved | [AN](new/AN/README.md) | Short | 2 × 4 | 10 | 5.875 | 6.167 | 1.166 | 101.500 | — |
| Reserved | [AS](new/AS/README.md) | Short | 3 × 4 | 10 | 14.958 | 14.666 | 2.167 | 249.625 | — |
| Reserved | [AY](new/AY/README.md) | Short | 2 × 4 | 10 | 12.500 | 15.292 | 1.334 | 245.125 | — |
| Reserved | [BD](new/BD/README.md) | Short | 3 × 4 | 30 | 6.125 | 5.917 | 1.958 | 126.292 | — |
| Reserved | [BH](new/BH/README.md) | Short | 2 × 4 | 6 | 7.958 | 9.583 | 1.042 | 166.667 | — |
| Reserved | [BJ](new/BJ/README.md) | Short | 3 × 4 | 10 | 8.250 | 7.084 | 2.041 | 127.750 | — |
| Reserved | [BO](new/BO/README.md) | Short | 2 × 4 | 10 | 5.583 | 6.917 | 1.041 | 109.292 | — |
| Reserved | [BP](new/BP/README.md) | Short | 3 × 4 | 4 | 6.791 | 6.084 | 1.083 | 99.583 | — |
| Reserved | [BQ](new/BQ/README.md) | Short | 2 × 4 | 6 | 6.625 | 6.541 | 0.917 | 92.709 | — |
| Reserved | [BT](new/BT/README.md) | Short | 3 × 4 | 40 | 9.334 | 9.000 | 3.500 | 114.291 | — |
| Reserved | [BU](new/BU/README.md) | Short | 2 × 4 | 10 | 6.625 | 7.250 | 1.291 | 106.667 | — |
| Reserved | [BW](new/BW/README.md) | Short | 3 × 4 | 20 | 13.208 | 12.625 | 2.583 | 254.167 | — |
| Reserved | [BY](new/BY/README.md) | Short | 2 × 4 | 10 | 6.750 | 8.084 | 1.916 | 105.833 | — |
| Reserved | [CI](new/CI/README.md) | Short | 3 × 4 | 10 | 21.084 | 24.791 | 2.042 | 447.542 | — |
| Reserved | [CJ](new/CJ/README.md) | Short | 2 × 4 | 6 | 5.458 | 5.459 | 1.083 | 79.125 | — |
| Reserved | [CO](new/CO/README.md) | Short | 3 × 4 | 20 | 9.834 | 9.709 | 2.458 | 161.084 | — |
| Reserved | [CR](new/CR/README.md) | Short | 2 × 4 | 6 | 10.875 | 13.000 | 1.208 | 199.583 | — |
| Reserved | [D](new/D/README.md) | Middle | 3 × 40 | 9,880 | 11.459 | 14.791 | 416.750 | 188.417 | — |
| Reserved | [G](new/G/README.md) | Middle | 2 × 192 | 18,528 | 5.750 | 6.709 | 675.042 | 111.625 | — |
| Reserved | [R](new/R/README.md) | Middle | 3 × 40 | 9,880 | 11.292 | 12.792 | 376.875 | 205.209 | — |
| Reserved | [V](new/V/README.md) | Middle | 2 × 192 | 18,528 | 8.708 | 8.125 | 867.042 | 71.834 | — |
| Reserved | [AA](new/AA/README.md) | Middle | 3 × 40 | 11,480 | 7.625 | 7.292 | 321.250 | 129.375 | — |
| Reserved | [AE](new/AE/README.md) | Middle | 2 × 192 | 18,528 | 5.000 | 5.292 | 540.083 | 77.542 | — |
| Reserved | [AM](new/AM/README.md) | Middle | 3 × 40 | 11,480 | 14.875 | 14.250 | 430.542 | 299.208 | — |
| Reserved | [AN](new/AN/README.md) | Middle | 2 × 192 | 18,528 | 7.000 | 7.125 | 835.625 | 103.292 | — |
| Reserved | [AS](new/AS/README.md) | Middle | 3 × 40 | 10,660 | 13.917 | 15.458 | 443.000 | 228.625 | — |
| Reserved | [AY](new/AY/README.md) | Middle | 2 × 192 | 18,528 | 13.292 | 16.708 | 899.834 | 248.292 | — |
| Reserved | [BD](new/BD/README.md) | Middle | 3 × 40 | 12,300 | 6.625 | 6.042 | 268.709 | 128.000 | — |
| Reserved | [BH](new/BH/README.md) | Middle | 2 × 192 | 18,336 | 8.750 | 12.792 | 1134.500 | 166.667 | — |
| Reserved | [BJ](new/BJ/README.md) | Middle | 3 × 40 | 10,660 | 7.708 | 7.334 | 476.291 | 120.209 | — |
| Reserved | [BO](new/BO/README.md) | Middle | 2 × 192 | 18,528 | 9.125 | 11.542 | 733.833 | 120.125 | — |
| Reserved | [BP](new/BP/README.md) | Middle | 3 × 40 | 9,880 | 6.709 | 5.959 | 335.458 | 98.375 | — |
| Reserved | [BQ](new/BQ/README.md) | Middle | 2 × 192 | 18,336 | 6.041 | 6.667 | 784.958 | 87.583 | — |
| Reserved | [BT](new/BT/README.md) | Middle | 3 × 40 | 32,800 | 9.667 | 8.375 | 1321.875 | 112.208 | — |
| Reserved | [BU](new/BU/README.md) | Middle | 2 × 192 | 18,528 | 6.583 | 7.084 | 985.709 | 103.792 | — |
| Reserved | [BW](new/BW/README.md) | Middle | 3 × 40 | 11,480 | 13.042 | 12.916 | 411.041 | 249.500 | — |
| Reserved | [BY](new/BY/README.md) | Middle | 2 × 192 | 18,528 | 6.916 | 8.500 | 1620.542 | 106.000 | — |
| Reserved | [CI](new/CI/README.md) | Middle | 3 × 40 | 10,660 | 21.292 | 23.375 | 686.875 | 456.250 | — |
| Reserved | [CJ](new/CJ/README.md) | Middle | 2 × 192 | 18,336 | 5.709 | 6.333 | 908.541 | 81.250 | — |
| Reserved | [CO](new/CO/README.md) | Middle | 3 × 40 | 11,480 | 10.875 | 9.375 | 586.250 | 171.334 | — |
| Reserved | [CR](new/CR/README.md) | Middle | 2 × 192 | 18,336 | 10.750 | 15.334 | 845.000 | 200.375 | — |
| Reserved | [D](new/D/README.md) | Large | 3 × 192 | 1,161,280 | 19.625 | 17.375 | 59502.584 | 206.958 | — |
| Reserved | [G](new/G/README.md) | Large | 2 × 2,400 | 2,881,200 | 8.958 | 9.291 | 114742.667 | 125.750 | — |
| Reserved | [R](new/R/README.md) | Large | 3 × 192 | 1,161,280 | 20.459 | 19.250 | 53557.958 | 296.042 | — |
| Reserved | [V](new/V/README.md) | Large | 2 × 2,400 | 2,881,200 | 11.666 | 15.042 | 154244.584 | 91.917 | — |
| Reserved | [AA](new/AA/README.md) | Large | 3 × 192 | 1,198,144 | 7.500 | 6.916 | 26372.750 | 129.459 | — |
| Reserved | [AE](new/AE/README.md) | Large | 2 × 2,400 | 2,881,200 | 10.333 | 10.875 | 109743.417 | 107.625 | — |
| Reserved | [AM](new/AM/README.md) | Large | 3 × 192 | 1,198,144 | 23.667 | 19.459 | 57338.792 | 313.666 | — |
| Reserved | [AN](new/AN/README.md) | Large | 2 × 2,400 | 2,881,200 | 19.208 | 11.625 | 156903.084 | 134.292 | — |
| Reserved | [AS](new/AS/README.md) | Large | 3 × 192 | 1,179,616 | 17.625 | 17.292 | 46657.833 | 261.417 | — |
| Reserved | [AY](new/AY/README.md) | Large | 2 × 2,400 | 2,881,200 | 16.625 | 28.167 | 162687.208 | 319.792 | — |
| Reserved | [BD](new/BD/README.md) | Large | 3 × 192 | 1,216,672 | 13.833 | 19.625 | 32815.209 | 157.958 | — |
| Reserved | [BH](new/BH/README.md) | Large | 2 × 2,400 | 2,878,800 | 17.667 | 20.333 | 275729.000 | 208.500 | — |
| Reserved | [BJ](new/BJ/README.md) | Large | 3 × 192 | 1,179,616 | 18.041 | 11.166 | 67133.625 | 163.542 | — |
| Reserved | [BO](new/BO/README.md) | Large | 2 × 2,400 | 2,881,200 | 7.709 | 10.959 | 118501.167 | 125.708 | — |
| Reserved | [BP](new/BP/README.md) | Large | 3 × 192 | 1,161,280 | 16.625 | 13.250 | 45110.083 | 136.000 | — |
| Reserved | [BQ](new/BQ/README.md) | Large | 2 × 2,400 | 2,878,800 | 14.666 | 26.292 | 157862.667 | 131.125 | — |
| Reserved | [BT](new/BT/README.md) | Large | 3 × 192 | 3,557,376 | 17.041 | 31.333 | 148619.167 | 157.042 | — |
| Reserved | [BU](new/BU/README.md) | Large | 2 × 2,400 | 2,881,200 | 10.208 | 14.958 | 240953.542 | 150.417 | — |
| Reserved | [BW](new/BW/README.md) | Large | 3 × 192 | 1,198,144 | 19.833 | 14.667 | 51804.916 | 281.334 | — |
| Reserved | [BY](new/BY/README.md) | Large | 2 × 2,400 | 2,881,200 | 14.833 | 13.542 | 322419.625 | 161.708 | — |
| Reserved | [CI](new/CI/README.md) | Large | 3 × 192 | 1,179,616 | 40.625 | 36.250 | 75655.875 | 532.958 | — |
| Reserved | [CJ](new/CJ/README.md) | Large | 2 × 2,400 | 2,878,800 | 9.791 | 12.417 | 184372.791 | 104.625 | — |
| Reserved | [CO](new/CO/README.md) | Large | 3 × 192 | 1,198,144 | 18.666 | 22.459 | 62755.125 | 186.084 | — |
| Reserved | [CR](new/CR/README.md) | Large | 2 × 2,400 | 2,878,800 | 19.416 | 21.250 | 171650.459 | 273.417 | — |
| Reserved | [D](new/D/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 12.917 | 14.333 | — | 199.125 | — |
| Reserved | [G](new/G/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 6.250 | 6.959 | — | 104.667 | — |
| Reserved | [R](new/R/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 11.250 | 13.208 | — | 196.500 | — |
| Reserved | [V](new/V/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 4.375 | 5.084 | — | 63.959 | — |
| Reserved | [AA](new/AA/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,667,166,666,666,667,000,000,000,000 | 7.416 | 7.083 | — | 126.916 | — |
| Reserved | [AE](new/AE/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 4.709 | 5.333 | — | 81.000 | — |
| Reserved | [AM](new/AM/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,667,166,666,666,667,000,000,000,000 | 16.458 | 17.250 | — | 332.667 | — |
| Reserved | [AN](new/AN/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 6.625 | 6.834 | — | 102.959 | — |
| Reserved | [AS](new/AS/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,666,666,666,666,666,500,000,000,000 | 14.417 | 14.958 | — | 228.791 | — |
| Reserved | [AY](new/AY/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 13.625 | 16.542 | — | 260.291 | — |
| Reserved | [BD](new/BD/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,667,666,666,666,667,500,000,000,000 | 6.709 | 6.541 | — | 130.792 | — |
| Reserved | [BH](new/BH/README.md) | Trillion | 2 × 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 10.292 | 11.458 | — | 166.334 | — |
| Reserved | [BJ](new/BJ/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,666,666,666,666,666,500,000,000,000 | 7.417 | 7.750 | — | 121.083 | — |
| Reserved | [BO](new/BO/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 7.458 | 9.000 | — | 117.708 | — |
| Reserved | [BP](new/BP/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,666,166,666,666,667,000,000,000,000 | 7.375 | 8.750 | — | 103.291 | — |
| Reserved | [BQ](new/BQ/README.md) | Trillion | 2 × 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 7.125 | 8.042 | — | 93.375 | — |
| Reserved | [BT](new/BT/README.md) | Trillion | 3 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000,000,000,000,000 | 14.292 | 10.000 | — | 122.250 | — |
| Reserved | [BU](new/BU/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 7.000 | 8.500 | — | 103.459 | — |
| Reserved | [BW](new/BW/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,667,166,666,666,667,000,000,000,000 | 12.166 | 12.917 | — | 255.792 | — |
| Reserved | [BY](new/BY/README.md) | Trillion | 2 × 1,000,000,000,000 | 500,000,000,000,500,000,000,000 | 7.166 | 8.125 | — | 108.250 | — |
| Reserved | [CI](new/CI/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,666,666,666,666,666,500,000,000,000 | 22.000 | 26.583 | — | 471.791 | — |
| Reserved | [CJ](new/CJ/README.md) | Trillion | 2 × 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 8.084 | 7.459 | — | 85.208 | — |
| Reserved | [CO](new/CO/README.md) | Trillion | 3 × 1,000,000,000,000 | 166,666,666,667,166,666,666,667,000,000,000,000 | 11.541 | 10.917 | — | 165.792 | — |
| Reserved | [CR](new/CR/README.md) | Trillion | 2 × 1,000,000,000,000 | 499,999,999,999,500,000,000,000 | 11.750 | 16.250 | — | 213.916 | — |
