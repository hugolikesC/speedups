# Exact totals under changing rates

[Design](README.md) · [Selection](CHOICES.md) · [Audit](audit.py) · [Pass one](measurements/confirm-1.jsonl) · [Pass two](measurements/confirm-2.jsonl)

On the 24 reserved large jobs the direct loops took 1,642.06× and 2,172.80× the total time of the selected solver. For short jobs the ratios were 0.23× and 0.20×. The independent finite-difference implementation took 7.23× and 9.44× as long on the large jobs. The other finalist took 0.95× and 1.06× as long.

At 10¹⁵ positions the mean of the 24 reserved job medians for A was 9.36 and 8.82 microseconds. No one timed an exhaustive loop at this scale. The number of positions describes the problem. There is no literal timing at that length.

All 8,160 confirmation calls gave the exact answer. Each method ran five times per job in interleaved blocks. The two passes used CPython 3.13.18 and 3.15.3 on one Apple Silicon Mac. Pass two reversed the job and method orders. Each measurement starts with an immutable expression and length available in memory. It includes local setup but excludes imports, validation and answer checking.

## Results by scale

A is BD and B is CI. M splits the range into monotone pieces, locates sign changes by bisection and sums by finite differences. D runs each application’s original loop. X uses a shortcut for each familiar calculation. Divide each rival’s sum of medians by the sum for A. A ratio above one favors A. Each row compares 24 jobs.

| Pass | Set | Scale | Rival | A total ms | Rival total ms | Ratio | A wins | Ties | Losses | Min | Max |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Reserved | Short | D | 0.1258 | 0.0294 | 0.234× | 0 | 0 | 24 | 0.129× | 0.537× |
| 1 | Reserved | Short | M | 0.1258 | 0.4139 | 3.290× | 24 | 0 | 0 | 1.858× | 12.866× |
| 1 | Reserved | Short | B | 0.1258 | 0.1322 | 1.051× | 15 | 0 | 9 | 0.780× | 2.170× |
| 1 | Reserved | Middle | D | 0.2039 | 9.7841 | 47.981× | 24 | 0 | 0 | 30.543× | 133.798× |
| 1 | Reserved | Middle | M | 0.2039 | 1.9382 | 9.505× | 24 | 0 | 0 | 5.271× | 22.952× |
| 1 | Reserved | Middle | B | 0.2039 | 0.2258 | 1.107× | 12 | 0 | 12 | 0.801× | 2.045× |
| 1 | Reserved | Large | D | 0.3278 | 538.3275 | 1,642.058× | 24 | 0 | 0 | 824.625× | 5,759.743× |
| 1 | Reserved | Large | M | 0.3278 | 2.3700 | 7.229× | 24 | 0 | 0 | 3.496× | 21.462× |
| 1 | Reserved | Large | B | 0.3278 | 0.3127 | 0.954× | 12 | 0 | 12 | 0.581× | 2.492× |
| 1 | Reserved | Long | M | 0.2247 | 3.7471 | 16.678× | 24 | 0 | 0 | 8.433× | 41.677× |
| 1 | Reserved | Long | B | 0.2247 | 0.2306 | 1.026× | 13 | 0 | 11 | 0.647× | 2.023× |
| 1 | Familiar | Short | D | 0.1440 | 0.0304 | 0.211× | 0 | 0 | 24 | 0.108× | 0.515× |
| 1 | Familiar | Short | M | 0.1440 | 0.4141 | 2.876× | 24 | 0 | 0 | 1.948× | 9.481× |
| 1 | Familiar | Short | B | 0.1440 | 0.1536 | 1.067× | 11 | 0 | 13 | 0.769× | 2.024× |
| 1 | Familiar | Short | X | 0.1440 | 0.0294 | 0.204× | 0 | 0 | 24 | 0.121× | 0.452× |
| 1 | Familiar | Middle | D | 0.2101 | 8.8332 | 42.046× | 24 | 0 | 0 | 12.761× | 128.314× |
| 1 | Familiar | Middle | M | 0.2101 | 2.0240 | 9.634× | 24 | 0 | 0 | 4.215× | 34.725× |
| 1 | Familiar | Middle | B | 0.2101 | 0.2130 | 1.014× | 10 | 0 | 14 | 0.803× | 2.362× |
| 1 | Familiar | Middle | X | 0.2101 | 0.0414 | 0.197× | 0 | 0 | 24 | 0.078× | 0.436× |
| 1 | Familiar | Large | D | 0.2838 | 466.9144 | 1,645.038× | 24 | 0 | 0 | 616.592× | 3,767.070× |
| 1 | Familiar | Large | M | 0.2838 | 2.4568 | 8.656× | 24 | 0 | 0 | 4.495× | 30.417× |
| 1 | Familiar | Large | B | 0.2838 | 0.2813 | 0.991× | 12 | 0 | 12 | 0.601× | 2.534× |
| 1 | Familiar | Large | X | 0.2838 | 0.0629 | 0.222× | 0 | 0 | 24 | 0.087× | 0.767× |
| 1 | Familiar | Long | M | 0.2081 | 3.9426 | 18.947× | 24 | 0 | 0 | 9.062× | 57.143× |
| 1 | Familiar | Long | B | 0.2081 | 0.2064 | 0.992× | 10 | 0 | 14 | 0.678× | 1.647× |
| 1 | Familiar | Long | X | 0.2081 | 0.0534 | 0.257× | 0 | 0 | 24 | 0.127× | 0.594× |
| 2 | Reserved | Short | D | 0.1122 | 0.0222 | 0.198× | 0 | 0 | 24 | 0.102× | 0.522× |
| 2 | Reserved | Short | M | 0.1122 | 0.4200 | 3.743× | 24 | 0 | 0 | 2.227× | 16.250× |
| 2 | Reserved | Short | B | 0.1122 | 0.1120 | 0.998× | 9 | 0 | 15 | 0.701× | 2.174× |
| 2 | Reserved | Middle | D | 0.1779 | 7.1293 | 40.080× | 24 | 0 | 0 | 20.964× | 107.000× |
| 2 | Reserved | Middle | M | 0.1779 | 1.8013 | 10.126× | 24 | 0 | 0 | 5.503× | 28.731× |
| 2 | Reserved | Middle | B | 0.1779 | 0.1741 | 0.979× | 10 | 0 | 14 | 0.698× | 2.351× |
| 2 | Reserved | Large | D | 0.2371 | 515.2277 | 2,172.801× | 24 | 0 | 0 | 1,117.581× | 4,126.007× |
| 2 | Reserved | Large | M | 0.2371 | 2.2379 | 9.437× | 24 | 0 | 0 | 2.953× | 26.035× |
| 2 | Reserved | Large | B | 0.2371 | 0.2523 | 1.064× | 14 | 0 | 10 | 0.644× | 2.197× |
| 2 | Reserved | Long | M | 0.2118 | 4.0131 | 18.948× | 24 | 0 | 0 | 8.893× | 49.396× |
| 2 | Reserved | Long | B | 0.2118 | 0.2131 | 1.006× | 10 | 0 | 14 | 0.797× | 2.084× |
| 2 | Familiar | Short | D | 0.1268 | 0.0239 | 0.189× | 0 | 0 | 24 | 0.082× | 0.466× |
| 2 | Familiar | Short | M | 0.1268 | 0.4035 | 3.181× | 24 | 0 | 0 | 2.016× | 11.166× |
| 2 | Familiar | Short | B | 0.1268 | 0.1263 | 0.996× | 10 | 0 | 14 | 0.671× | 2.015× |
| 2 | Familiar | Short | X | 0.1268 | 0.0271 | 0.214× | 0 | 0 | 24 | 0.092× | 0.551× |
| 2 | Familiar | Middle | D | 0.1631 | 6.3562 | 38.965× | 24 | 0 | 0 | 20.000× | 106.680× |
| 2 | Familiar | Middle | M | 0.1631 | 1.9240 | 11.794× | 24 | 0 | 0 | 6.781× | 43.215× |
| 2 | Familiar | Middle | B | 0.1631 | 0.1700 | 1.042× | 12 | 0 | 12 | 0.751× | 2.843× |
| 2 | Familiar | Middle | X | 0.1631 | 0.0339 | 0.208× | 0 | 0 | 24 | 0.075× | 0.613× |
| 2 | Familiar | Large | D | 0.2488 | 467.4102 | 1,878.424× | 24 | 0 | 0 | 918.044× | 6,489.327× |
| 2 | Familiar | Large | M | 0.2488 | 2.4260 | 9.750× | 24 | 0 | 0 | 4.534× | 41.180× |
| 2 | Familiar | Large | B | 0.2488 | 0.2457 | 0.987× | 12 | 1 | 11 | 0.540× | 2.013× |
| 2 | Familiar | Large | X | 0.2488 | 0.0568 | 0.228× | 0 | 0 | 24 | 0.109× | 0.692× |
| 2 | Familiar | Long | M | 0.2090 | 4.4029 | 21.066× | 24 | 0 | 0 | 10.803× | 69.126× |
| 2 | Familiar | Long | B | 0.2090 | 0.2033 | 0.973× | 11 | 0 | 13 | 0.769× | 1.491× |
| 2 | Familiar | Long | X | 0.2090 | 0.0550 | 0.263× | 0 | 0 | 24 | 0.114× | 0.527× |

## The twofold rule

Require a ratio of at least two in each pass and no loss above 10% within the given group. The same rule applies to every rival. Each column reports whether A met that rule.

| Set | Scale | D | M | B | X |
| --- | --- | --- | --- | --- | --- |
| Reserved | Short | No | Yes | No | — |
| Reserved | Middle | Yes | Yes | No | — |
| Reserved | Large | Yes | Yes | No | — |
| Reserved | Long | — | Yes | No | — |
| Familiar | Short | No | Yes | No | No |
| Familiar | Middle | Yes | Yes | No | No |
| Familiar | Large | Yes | Yes | No | No |
| Familiar | Long | — | Yes | No | No |

## Development totals in milliseconds

The selection used three blocks of all 24 candidates on familiar applications with different seeds. Development calls are separate from the comparison above. Every method uses the same inputs at the four sizes.

| Rank | Method | Total | 4 | 256 | 100,000 | 10¹⁵ |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | [BD](python/BD/README.md) | 0.8330 | 0.1464 | 0.1973 | 0.2368 | 0.2525 |
| 2 | [CI](python/CI/README.md) | 0.8689 | 0.1574 | 0.2080 | 0.2417 | 0.2618 |
| 3 | [BH](python/BH/README.md) | 0.9230 | 0.1548 | 0.2224 | 0.2635 | 0.2823 |
| 4 | [AA](python/AA/README.md) | 0.9513 | 0.1768 | 0.2295 | 0.2677 | 0.2773 |
| 5 | [BQ](python/BQ/README.md) | 0.9786 | 0.1787 | 0.2363 | 0.2725 | 0.2912 |
| 6 | [AM](python/AM/README.md) | 0.9788 | 0.1802 | 0.2312 | 0.2737 | 0.2936 |
| 7 | [AE](python/AE/README.md) | 1.0301 | 0.1716 | 0.2464 | 0.2899 | 0.3222 |
| 8 | [D](python/D/README.md) | 1.0366 | 0.1797 | 0.2527 | 0.2961 | 0.3081 |
| 9 | [CR](python/CR/README.md) | 1.0890 | 0.1967 | 0.2681 | 0.3002 | 0.3240 |
| 10 | [AY](python/AY/README.md) | 1.1075 | 0.1953 | 0.2732 | 0.3118 | 0.3272 |
| 11 | [BU](python/BU/README.md) | 1.1254 | 0.1973 | 0.2746 | 0.3175 | 0.3360 |
| 12 | [G](python/G/README.md) | 1.2179 | 0.2138 | 0.2982 | 0.3430 | 0.3630 |
| 13 | [CJ](python/CJ/README.md) | 1.3020 | 0.1808 | 0.3091 | 0.3786 | 0.4335 |
| 14 | [BO](python/BO/README.md) | 1.3107 | 0.2299 | 0.3185 | 0.3695 | 0.3928 |
| 15 | [V](python/V/README.md) | 1.3315 | 0.2297 | 0.3186 | 0.3787 | 0.4045 |
| 16 | [R](python/R/README.md) | 1.3689 | 0.2369 | 0.3340 | 0.3878 | 0.4101 |
| 17 | [BW](python/BW/README.md) | 1.4633 | 0.1870 | 0.3441 | 0.4351 | 0.4971 |
| 18 | [AN](python/AN/README.md) | 1.4813 | 0.2673 | 0.3702 | 0.4079 | 0.4359 |
| 19 | [BY](python/BY/README.md) | 1.5269 | 0.2245 | 0.3592 | 0.4428 | 0.5003 |
| 20 | [CO](python/CO/README.md) | 1.5271 | 0.2749 | 0.3783 | 0.4275 | 0.4464 |
| 21 | [BJ](python/BJ/README.md) | 1.5403 | 0.2839 | 0.3785 | 0.4272 | 0.4507 |
| 22 | [BP](python/BP/README.md) | 1.7885 | 0.1617 | 0.2824 | 0.4223 | 0.9222 |
| 23 | [BT](python/BT/README.md) | 1.8660 | 0.3390 | 0.4607 | 0.5259 | 0.5403 |
| 24 | [AS](python/AS/README.md) | 2.4802 | 0.2379 | 0.4572 | 0.6329 | 1.1522 |

## Pass 1 medians in microseconds

Shape gives the node count and degree. Pieces counts intervals formed by the reference. The application links explain the calculation. Specialist times link to the specialized method.

| Set | Example | Scale | Shape | Pieces | A | B | D | M | X |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Familiar | [D](applications/D/README.md) | Short | 13 / 1 | 2 | 5.708 | 4.625 | 1.417 | 16.459 | [1.458](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Short | 11 / 0 | 6 | 4.292 | 4.208 | 1.042 | 15.208 | [1.083](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Short | 13 / 1 | 4 | 6.292 | 5.833 | 1.000 | 15.167 | [1.125](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Short | 15 / 1 | 7 | 9.708 | 7.791 | 1.833 | 20.583 | [1.625](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Short | 21 / 1 | 3 | 3.709 | 6.334 | 1.625 | 15.750 | [0.917](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Short | 11 / 0 | 7 | 6.709 | 5.667 | 1.208 | 15.459 | [1.625](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Short | 21 / 2 | 4 | 5.542 | 8.583 | 1.208 | 15.083 | [1.375](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Short | 17 / 2 | 4 | 7.458 | 7.042 | 1.125 | 17.250 | [1.000](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Short | 15 / 1 | 7 | 8.833 | 6.791 | 1.584 | 17.209 | [1.709](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Short | 21 / 2 | 2 | 1.292 | 1.625 | 0.666 | 12.250 | [0.459](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Short | 21 / 1 | 4 | 3.417 | 6.917 | 1.000 | 14.542 | [1.208](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Short | 9 / 0 | 7 | 2.125 | 2.542 | 1.041 | 12.416 | [0.834](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Short | 17 / 1 | 2 | 4.791 | 4.708 | 1.208 | 18.375 | [0.875](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Short | 27 / 2 | 4 | 5.834 | 10.000 | 1.292 | 18.375 | [0.708](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Short | 29 / 2 | 5 | 12.333 | 15.916 | 1.334 | 25.417 | [1.666](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Short | 27 / 1 | 6 | 13.250 | 12.583 | 1.833 | 31.875 | [2.333](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Short | 9 / 0 | 6 | 5.250 | 5.000 | 1.042 | 14.792 | [0.958](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Short | 15 / 1 | 4 | 2.584 | 2.417 | 1.167 | 15.000 | [0.833](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Short | 21 / 2 | 5 | 8.792 | 7.833 | 2.084 | 21.416 | [2.041](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Short | 17 / 1 | 3 | 2.583 | 4.000 | 1.000 | 15.375 | [1.167](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Short | 7 / 0 | 7 | 2.459 | 2.708 | 0.667 | 11.709 | [0.875](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Short | 11 / 0 | 7 | 5.625 | 5.792 | 1.375 | 15.708 | [0.833](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Short | 13 / 0 | 8 | 7.625 | 6.834 | 1.417 | 18.459 | [1.500](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Short | 19 / 2 | 4 | 7.792 | 7.875 | 1.250 | 20.250 | [1.208](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Middle | 13 / 1 | 5 | 7.125 | 6.584 | 327.792 | 63.584 | [1.667](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Middle | 11 / 0 | 7 | 4.958 | 5.417 | 322.542 | 76.708 | [1.333](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Middle | 13 / 1 | 4 | 7.292 | 6.875 | 248.333 | 52.542 | [1.250](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Middle | 15 / 1 | 13 | 10.417 | 9.000 | 446.500 | 115.791 | [1.625](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Middle | 21 / 1 | 3 | 3.750 | 6.292 | 447.458 | 34.292 | [0.958](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Middle | 11 / 0 | 9 | 8.666 | 6.958 | 431.041 | 115.459 | [2.292](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Middle | 21 / 2 | 5 | 6.459 | 9.667 | 257.750 | 41.000 | [1.500](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Middle | 17 / 2 | 4 | 8.542 | 8.000 | 438.833 | 53.333 | [1.375](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Middle | 15 / 1 | 10 | 8.084 | 7.500 | 289.500 | 64.833 | [1.167](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Middle | 21 / 2 | 8 | 7.541 | 10.250 | 201.917 | 61.083 | [1.250](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Middle | 21 / 1 | 4 | 3.917 | 9.250 | 268.542 | 43.041 | [1.375](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Middle | 9 / 0 | 9 | 2.791 | 3.542 | 358.125 | 96.917 | [1.208](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Middle | 17 / 1 | 5 | 6.125 | 5.667 | 369.292 | 58.292 | [1.125](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Middle | 27 / 2 | 5 | 10.667 | 12.834 | 489.834 | 61.000 | [0.834](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Middle | 33 / 2 | 5 | 23.208 | 18.750 | 296.166 | 97.833 | [2.458](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Middle | 27 / 1 | 9 | 17.625 | 15.459 | 457.583 | 167.542 | [2.500](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Middle | 9 / 0 | 8 | 6.375 | 6.292 | 322.292 | 83.167 | [1.334](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Middle | 15 / 1 | 6 | 3.708 | 4.792 | 326.750 | 83.166 | [1.334](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Middle | 21 / 2 | 7 | 17.083 | 14.667 | 596.291 | 127.458 | [4.250](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Middle | 17 / 1 | 6 | 6.000 | 9.792 | 438.584 | 94.208 | [2.375](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Middle | 7 / 0 | 9 | 3.250 | 3.542 | 189.208 | 80.291 | [1.416](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Middle | 11 / 0 | 8 | 17.209 | 15.042 | 369.750 | 141.583 | [2.708](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Middle | 13 / 0 | 10 | 10.667 | 9.375 | 492.625 | 149.041 | [2.292](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Middle | 19 / 2 | 5 | 8.625 | 7.458 | 446.500 | 61.875 | [1.750](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Large | 13 / 1 | 5 | 7.000 | 6.334 | 15791.042 | 67.750 | [1.875](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Large | 11 / 0 | 7 | 11.875 | 11.500 | 20995.709 | 87.625 | [1.875](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Large | 13 / 1 | 4 | 7.375 | 8.000 | 13453.833 | 59.416 | [1.542](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Large | 15 / 1 | 12 | 15.792 | 14.125 | 21499.084 | 131.375 | [2.250](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Large | 21 / 1 | 3 | 7.416 | 18.792 | 26846.834 | 54.333 | [1.542](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Large | 11 / 0 | 9 | 10.333 | 10.667 | 21840.625 | 140.875 | [2.792](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Large | 21 / 2 | 5 | 6.667 | 10.250 | 13377.208 | 51.625 | [1.833](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Large | 17 / 2 | 4 | 17.208 | 13.250 | 23848.583 | 82.459 | [2.916](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Large | 15 / 1 | 10 | 15.167 | 11.667 | 15325.750 | 83.125 | [1.958](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Large | 21 / 2 | 8 | 8.833 | 8.375 | 9935.542 | 65.500 | [1.792](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Large | 21 / 1 | 4 | 4.833 | 7.458 | 15172.125 | 56.542 | [1.541](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Large | 9 / 0 | 9 | 7.875 | 8.791 | 20768.917 | 145.625 | [6.042](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Large | 17 / 1 | 5 | 13.458 | 14.833 | 21112.083 | 86.375 | [2.875](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Large | 27 / 2 | 5 | 10.958 | 11.667 | 27521.500 | 66.209 | [0.958](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Large | 33 / 2 | 5 | 25.750 | 20.417 | 15877.250 | 115.750 | [4.375](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Large | 27 / 1 | 9 | 16.042 | 15.042 | 23117.292 | 182.458 | [2.500](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Large | 9 / 0 | 8 | 18.167 | 10.916 | 17801.792 | 129.166 | [2.583](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Large | 15 / 1 | 6 | 4.750 | 5.459 | 17893.583 | 94.333 | [1.458](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Large | 21 / 2 | 7 | 24.083 | 18.959 | 30670.625 | 164.666 | [5.584](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Large | 17 / 1 | 6 | 9.667 | 14.334 | 21668.542 | 124.250 | [3.208](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Large | 7 / 0 | 9 | 3.500 | 4.792 | 9307.083 | 106.458 | [1.792](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Large | 11 / 0 | 8 | 6.125 | 5.791 | 12083.000 | 90.917 | [1.000](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Large | 13 / 0 | 10 | 14.375 | 14.958 | 24194.125 | 182.334 | [3.042](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Large | 19 / 2 | 5 | 16.583 | 14.875 | 26812.250 | 87.667 | [5.583](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Long | 13 / 1 | 5 | 7.542 | 6.708 | — | 114.833 | [2.167](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Long | 11 / 0 | 7 | 6.208 | 5.458 | — | 166.583 | [3.334](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Long | 13 / 1 | 4 | 7.375 | 6.542 | — | 109.125 | [1.792](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Long | 15 / 1 | 12 | 10.083 | 9.000 | — | 210.125 | [2.291](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Long | 21 / 1 | 3 | 4.250 | 7.000 | — | 73.250 | [1.292](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Long | 11 / 0 | 9 | 7.875 | 7.458 | — | 251.583 | [2.750](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Long | 21 / 2 | 5 | 6.750 | 10.542 | — | 91.750 | [1.917](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Long | 25 / 2 | 4 | 10.250 | 9.750 | — | 115.542 | [1.958](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Long | 15 / 1 | 10 | 12.292 | 8.333 | — | 149.833 | [1.875](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Long | 21 / 2 | 8 | 6.708 | 7.708 | — | 91.000 | [1.208](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Long | 21 / 1 | 4 | 5.167 | 7.667 | — | 106.666 | [1.917](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Long | 9 / 0 | 9 | 4.208 | 4.750 | — | 240.458 | [2.500](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Long | 17 / 1 | 5 | 7.542 | 5.708 | — | 107.459 | [1.541](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Long | 27 / 2 | 5 | 9.542 | 11.458 | — | 116.959 | [1.208](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Long | 41 / 2 | 5 | 18.833 | 15.958 | — | 170.667 | [3.375](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Long | 27 / 1 | 9 | 18.083 | 17.083 | — | 305.833 | [3.208](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Long | 9 / 0 | 8 | 7.583 | 6.875 | — | 191.125 | [1.875](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Long | 15 / 1 | 6 | 3.459 | 4.041 | — | 143.875 | [1.541](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Long | 21 / 2 | 8 | 16.583 | 15.208 | — | 207.375 | [5.125](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Long | 17 / 1 | 6 | 5.584 | 8.041 | — | 174.209 | [2.292](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Long | 7 / 0 | 9 | 4.791 | 4.875 | — | 228.583 | [1.875](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Long | 11 / 0 | 8 | 6.291 | 6.833 | — | 176.416 | [1.500](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Long | 13 / 0 | 10 | 10.666 | 9.125 | — | 289.125 | [2.542](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Long | 19 / 2 | 5 | 10.416 | 10.292 | — | 110.208 | [2.333](specialists/CR/README.md) |
| Reserved | [D](new/D/README.md) | Short | 15 / 0 | 8 | 6.542 | 5.625 | 1.166 | 17.416 | — |
| Reserved | [G](new/G/README.md) | Short | 13 / 1 | 7 | 6.583 | 7.125 | 1.709 | 14.541 | — |
| Reserved | [R](new/R/README.md) | Short | 21 / 1 | 3 | 2.791 | 3.167 | 1.500 | 21.667 | — |
| Reserved | [V](new/V/README.md) | Short | 31 / 2 | 2 | 7.708 | 7.875 | 1.459 | 22.416 | — |
| Reserved | [AA](new/AA/README.md) | Short | 11 / 0 | 7 | 5.375 | 4.792 | 1.041 | 14.250 | — |
| Reserved | [AE](new/AE/README.md) | Short | 15 / 1 | 5 | 6.667 | 5.208 | 1.667 | 16.625 | — |
| Reserved | [AM](new/AM/README.md) | Short | 19 / 1 | 3 | 4.542 | 3.541 | 0.833 | 15.791 | — |
| Reserved | [AN](new/AN/README.md) | Short | 13 / 2 | 1 | 0.625 | 0.667 | 0.292 | 8.041 | — |
| Reserved | [AS](new/AS/README.md) | Short | 15 / 1 | 4 | 4.250 | 4.000 | 0.917 | 16.542 | — |
| Reserved | [AY](new/AY/README.md) | Short | 21 / 1 | 1 | 2.459 | 2.500 | 1.167 | 18.333 | — |
| Reserved | [BD](new/BD/README.md) | Short | 17 / 1 | 5 | 8.375 | 7.875 | 1.584 | 18.500 | — |
| Reserved | [BH](new/BH/README.md) | Short | 29 / 2 | 4 | 2.333 | 2.625 | 0.917 | 21.208 | — |
| Reserved | [BJ](new/BJ/README.md) | Short | 21 / 2 | 3 | 5.167 | 6.625 | 1.375 | 20.208 | — |
| Reserved | [BO](new/BO/README.md) | Short | 43 / 2 | 3 | 5.875 | 12.750 | 1.750 | 16.667 | — |
| Reserved | [BP](new/BP/README.md) | Short | 7 / 0 | 8 | 2.167 | 2.584 | 0.792 | 12.083 | — |
| Reserved | [BQ](new/BQ/README.md) | Short | 35 / 2 | 4 | 15.208 | 12.792 | 1.958 | 28.250 | — |
| Reserved | [BT](new/BT/README.md) | Short | 19 / 1 | 4 | 1.584 | 1.875 | 0.833 | 12.708 | — |
| Reserved | [BU](new/BU/README.md) | Short | 25 / 2 | 2 | 4.875 | 5.208 | 1.417 | 19.333 | — |
| Reserved | [BW](new/BW/README.md) | Short | 11 / 0 | 3 | 3.459 | 3.500 | 1.041 | 13.375 | — |
| Reserved | [BY](new/BY/README.md) | Short | 19 / 2 | 4 | 9.292 | 9.667 | 1.375 | 20.041 | — |
| Reserved | [CI](new/CI/README.md) | Short | 11 / 0 | 3 | 1.125 | 1.333 | 0.542 | 11.084 | — |
| Reserved | [CJ](new/CJ/README.md) | Short | 31 / 2 | 5 | 5.542 | 4.792 | 1.250 | 18.000 | — |
| Reserved | [CO](new/CO/README.md) | Short | 27 / 2 | 5 | 3.333 | 6.792 | 0.959 | 16.000 | — |
| Reserved | [CR](new/CR/README.md) | Short | 19 / 1 | 7 | 9.917 | 9.250 | 1.833 | 20.792 | — |
| Reserved | [D](new/D/README.md) | Middle | 15 / 0 | 8 | 7.958 | 7.458 | 353.875 | 108.417 | — |
| Reserved | [G](new/G/README.md) | Middle | 13 / 1 | 9 | 9.041 | 8.250 | 359.458 | 92.167 | — |
| Reserved | [R](new/R/README.md) | Middle | 21 / 1 | 5 | 3.959 | 4.583 | 529.708 | 87.708 | — |
| Reserved | [V](new/V/README.md) | Middle | 31 / 2 | 3 | 10.416 | 15.292 | 647.167 | 78.834 | — |
| Reserved | [AA](new/AA/README.md) | Middle | 11 / 0 | 8 | 8.667 | 8.333 | 325.667 | 101.166 | — |
| Reserved | [AE](new/AE/README.md) | Middle | 15 / 1 | 9 | 10.042 | 8.667 | 306.708 | 95.083 | — |
| Reserved | [AM](new/AM/README.md) | Middle | 19 / 1 | 8 | 9.625 | 11.750 | 489.833 | 104.625 | — |
| Reserved | [AN](new/AN/README.md) | Middle | 13 / 2 | 4 | 7.084 | 6.500 | 274.500 | 40.709 | — |
| Reserved | [AS](new/AS/README.md) | Middle | 15 / 1 | 5 | 6.292 | 6.000 | 330.458 | 56.833 | — |
| Reserved | [AY](new/AY/README.md) | Middle | 21 / 1 | 5 | 4.000 | 5.750 | 375.250 | 79.209 | — |
| Reserved | [BD](new/BD/README.md) | Middle | 17 / 1 | 8 | 13.292 | 10.958 | 541.042 | 96.000 | — |
| Reserved | [BH](new/BH/README.md) | Middle | 29 / 2 | 8 | 13.917 | 13.875 | 590.250 | 103.500 | — |
| Reserved | [BJ](new/BJ/README.md) | Middle | 21 / 2 | 4 | 5.459 | 6.834 | 200.000 | 50.541 | — |
| Reserved | [BO](new/BO/README.md) | Middle | 47 / 2 | 3 | 7.375 | 15.083 | 458.500 | 38.875 | — |
| Reserved | [BP](new/BP/README.md) | Middle | 7 / 0 | 9 | 3.583 | 4.041 | 195.583 | 58.292 | — |
| Reserved | [BQ](new/BQ/README.md) | Middle | 35 / 2 | 5 | 20.542 | 18.500 | 848.916 | 117.667 | — |
| Reserved | [BT](new/BT/README.md) | Middle | 19 / 1 | 8 | 4.041 | 7.792 | 420.375 | 92.750 | — |
| Reserved | [BU](new/BU/README.md) | Middle | 29 / 2 | 3 | 7.833 | 9.292 | 407.292 | 44.125 | — |
| Reserved | [BW](new/BW/README.md) | Middle | 11 / 0 | 11 | 8.375 | 6.708 | 401.167 | 93.875 | — |
| Reserved | [BY](new/BY/README.md) | Middle | 19 / 2 | 4 | 10.667 | 10.208 | 388.875 | 62.500 | — |
| Reserved | [CI](new/CI/README.md) | Middle | 11 / 0 | 6 | 3.500 | 5.250 | 134.750 | 53.417 | — |
| Reserved | [CJ](new/CJ/README.md) | Middle | 31 / 2 | 8 | 10.500 | 12.875 | 523.666 | 113.666 | — |
| Reserved | [CO](new/CO/README.md) | Middle | 27 / 2 | 7 | 6.083 | 10.917 | 219.084 | 48.417 | — |
| Reserved | [CR](new/CR/README.md) | Middle | 19 / 1 | 9 | 11.667 | 10.834 | 462.000 | 119.792 | — |
| Reserved | [D](new/D/README.md) | Large | 15 / 0 | 8 | 7.834 | 8.416 | 17894.834 | 124.416 | — |
| Reserved | [G](new/G/README.md) | Large | 13 / 1 | 11 | 23.750 | 13.792 | 19584.834 | 131.375 | — |
| Reserved | [R](new/R/README.md) | Large | 21 / 1 | 5 | 5.042 | 7.959 | 29040.625 | 99.667 | — |
| Reserved | [V](new/V/README.md) | Large | 31 / 2 | 3 | 18.958 | 15.958 | 35783.209 | 83.709 | — |
| Reserved | [AA](new/AA/README.md) | Large | 11 / 0 | 8 | 6.750 | 6.792 | 14992.917 | 105.792 | — |
| Reserved | [AE](new/AE/README.md) | Large | 15 / 1 | 9 | 9.875 | 8.750 | 14440.167 | 97.250 | — |
| Reserved | [AM](new/AM/README.md) | Large | 19 / 1 | 8 | 19.875 | 16.041 | 28756.584 | 137.375 | — |
| Reserved | [AN](new/AN/README.md) | Large | 13 / 2 | 4 | 14.709 | 14.208 | 16095.334 | 59.416 | — |
| Reserved | [AS](new/AS/README.md) | Large | 15 / 1 | 5 | 12.625 | 13.750 | 18783.541 | 71.666 | — |
| Reserved | [AY](new/AY/README.md) | Large | 21 / 1 | 5 | 9.375 | 16.666 | 23400.209 | 119.375 | — |
| Reserved | [BD](new/BD/README.md) | Large | 17 / 1 | 8 | 17.541 | 14.125 | 30679.875 | 126.958 | — |
| Reserved | [BH](new/BH/README.md) | Large | 29 / 2 | 8 | 18.417 | 18.125 | 34776.042 | 116.292 | — |
| Reserved | [BJ](new/BJ/README.md) | Large | 21 / 2 | 4 | 6.500 | 7.500 | 10031.000 | 56.291 | — |
| Reserved | [BO](new/BO/README.md) | Large | 47 / 2 | 3 | 7.417 | 15.417 | 25662.875 | 45.791 | — |
| Reserved | [BP](new/BP/README.md) | Large | 7 / 0 | 7 | 3.417 | 3.916 | 10256.958 | 73.334 | — |
| Reserved | [BQ](new/BQ/README.md) | Large | 35 / 2 | 5 | 33.916 | 20.125 | 45605.541 | 133.084 | — |
| Reserved | [BT](new/BT/README.md) | Large | 19 / 1 | 8 | 7.292 | 13.292 | 22698.041 | 117.125 | — |
| Reserved | [BU](new/BU/README.md) | Large | 29 / 2 | 3 | 15.459 | 20.625 | 25641.959 | 54.042 | — |
| Reserved | [BW](new/BW/README.md) | Large | 11 / 0 | 11 | 15.042 | 10.459 | 19266.125 | 111.792 | — |
| Reserved | [BY](new/BY/README.md) | Large | 19 / 2 | 4 | 14.792 | 13.500 | 22103.833 | 78.417 | — |
| Reserved | [CI](new/CI/README.md) | Large | 11 / 0 | 6 | 7.042 | 9.167 | 7944.000 | 90.708 | — |
| Reserved | [CJ](new/CJ/README.md) | Large | 31 / 2 | 8 | 30.084 | 19.625 | 28501.750 | 145.250 | — |
| Reserved | [CO](new/CO/README.md) | Large | 27 / 2 | 7 | 5.083 | 12.667 | 11225.625 | 54.542 | — |
| Reserved | [CR](new/CR/README.md) | Large | 19 / 1 | 9 | 17.042 | 11.792 | 25161.583 | 136.334 | — |
| Reserved | [D](new/D/README.md) | Long | 15 / 0 | 8 | 7.917 | 7.000 | — | 202.625 | — |
| Reserved | [G](new/G/README.md) | Long | 13 / 1 | 11 | 10.167 | 8.500 | — | 206.333 | — |
| Reserved | [R](new/R/README.md) | Long | 21 / 1 | 5 | 4.667 | 4.709 | — | 178.958 | — |
| Reserved | [V](new/V/README.md) | Long | 31 / 2 | 3 | 10.208 | 13.042 | — | 97.959 | — |
| Reserved | [AA](new/AA/README.md) | Long | 11 / 0 | 8 | 7.208 | 6.625 | — | 205.709 | — |
| Reserved | [AE](new/AE/README.md) | Long | 15 / 1 | 9 | 9.667 | 8.542 | — | 157.375 | — |
| Reserved | [AM](new/AM/README.md) | Long | 19 / 1 | 8 | 10.625 | 10.750 | — | 173.584 | — |
| Reserved | [AN](new/AN/README.md) | Long | 13 / 2 | 4 | 7.083 | 6.166 | — | 60.416 | — |
| Reserved | [AS](new/AS/README.md) | Long | 15 / 1 | 5 | 5.667 | 6.208 | — | 107.959 | — |
| Reserved | [AY](new/AY/README.md) | Long | 21 / 1 | 5 | 4.542 | 6.333 | — | 129.125 | — |
| Reserved | [BD](new/BD/README.md) | Long | 17 / 1 | 8 | 26.459 | 17.125 | — | 223.125 | — |
| Reserved | [BH](new/BH/README.md) | Long | 29 / 2 | 8 | 15.084 | 12.666 | — | 157.292 | — |
| Reserved | [BJ](new/BJ/README.md) | Long | 21 / 2 | 4 | 5.709 | 7.250 | — | 92.541 | — |
| Reserved | [BO](new/BO/README.md) | Long | 59 / 2 | 3 | 10.917 | 22.084 | — | 96.000 | — |
| Reserved | [BP](new/BP/README.md) | Long | 7 / 0 | 7 | 4.084 | 4.125 | — | 170.208 | — |
| Reserved | [BQ](new/BQ/README.md) | Long | 35 / 2 | 5 | 15.958 | 13.459 | — | 148.459 | — |
| Reserved | [BT](new/BT/README.md) | Long | 19 / 1 | 8 | 4.083 | 6.292 | — | 157.125 | — |
| Reserved | [BU](new/BU/README.md) | Long | 41 / 2 | 3 | 10.500 | 11.792 | — | 90.583 | — |
| Reserved | [BW](new/BW/README.md) | Long | 11 / 0 | 11 | 8.541 | 8.000 | — | 205.000 | — |
| Reserved | [BY](new/BY/README.md) | Long | 19 / 2 | 4 | 11.250 | 10.000 | — | 120.625 | — |
| Reserved | [CI](new/CI/README.md) | Long | 11 / 0 | 6 | 5.375 | 6.041 | — | 210.125 | — |
| Reserved | [CJ](new/CJ/README.md) | Long | 31 / 2 | 8 | 11.166 | 13.959 | — | 194.209 | — |
| Reserved | [CO](new/CO/README.md) | Long | 27 / 2 | 7 | 5.292 | 8.667 | — | 104.333 | — |
| Reserved | [CR](new/CR/README.md) | Long | 19 / 1 | 9 | 12.500 | 11.250 | — | 257.417 | — |

## Pass 2 medians in microseconds

Shape gives the node count and degree. Pieces counts intervals formed by the reference. The application links explain the calculation. Specialist times link to the specialized method.

| Set | Example | Scale | Shape | Pieces | A | B | D | M | X |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Familiar | [D](applications/D/README.md) | Short | 13 / 1 | 2 | 3.792 | 3.417 | 1.000 | 14.833 | [1.000](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Short | 11 / 0 | 6 | 4.167 | 3.750 | 1.000 | 14.458 | [0.959](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Short | 13 / 1 | 4 | 7.583 | 5.917 | 0.625 | 15.291 | [1.000](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Short | 15 / 1 | 7 | 10.125 | 6.792 | 1.792 | 20.667 | [2.166](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Short | 21 / 1 | 3 | 2.459 | 4.791 | 0.833 | 13.958 | [0.667](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Short | 11 / 0 | 7 | 5.334 | 4.375 | 0.875 | 15.375 | [1.542](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Short | 21 / 2 | 4 | 4.833 | 6.834 | 0.959 | 14.875 | [1.459](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Short | 17 / 2 | 4 | 6.833 | 6.625 | 1.167 | 16.583 | [0.875](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Short | 15 / 1 | 7 | 7.708 | 5.958 | 1.375 | 16.333 | [1.750](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Short | 21 / 2 | 2 | 1.250 | 1.333 | 0.583 | 13.958 | [0.459](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Short | 21 / 1 | 4 | 2.833 | 5.709 | 0.709 | 15.500 | [1.084](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Short | 9 / 0 | 7 | 1.708 | 2.417 | 0.792 | 14.166 | [0.833](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Short | 17 / 1 | 2 | 4.458 | 4.666 | 0.959 | 17.209 | [0.958](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Short | 27 / 2 | 4 | 6.333 | 8.916 | 1.000 | 19.458 | [0.583](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Short | 29 / 2 | 5 | 9.459 | 9.125 | 0.833 | 22.209 | [1.375](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Short | 27 / 1 | 6 | 9.167 | 8.042 | 1.208 | 25.709 | [1.541](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Short | 9 / 0 | 6 | 5.000 | 4.750 | 0.958 | 16.334 | [0.916](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Short | 15 / 1 | 4 | 2.250 | 2.083 | 0.875 | 15.792 | [0.917](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Short | 21 / 2 | 5 | 8.666 | 7.417 | 1.833 | 19.458 | [1.708](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Short | 17 / 1 | 3 | 2.041 | 3.917 | 0.833 | 15.958 | [1.125](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Short | 7 / 0 | 7 | 2.250 | 2.625 | 0.584 | 13.209 | [0.958](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Short | 11 / 0 | 7 | 4.084 | 4.667 | 1.000 | 15.167 | [0.667](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Short | 13 / 0 | 8 | 7.458 | 6.292 | 1.167 | 17.459 | [1.375](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Short | 19 / 2 | 4 | 7.041 | 5.875 | 0.958 | 19.542 | [1.167](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Middle | 13 / 1 | 5 | 6.167 | 5.500 | 236.709 | 61.250 | [1.542](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Middle | 11 / 0 | 7 | 4.958 | 4.625 | 252.291 | 78.125 | [1.167](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Middle | 13 / 1 | 4 | 6.791 | 6.000 | 168.875 | 56.375 | [1.000](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Middle | 15 / 1 | 13 | 9.292 | 8.292 | 254.541 | 122.459 | [1.500](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Middle | 21 / 1 | 3 | 3.042 | 4.916 | 323.625 | 35.042 | [0.792](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Middle | 11 / 0 | 9 | 7.500 | 6.542 | 295.417 | 103.083 | [2.708](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Middle | 21 / 2 | 5 | 6.250 | 8.208 | 171.916 | 43.250 | [1.458](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Middle | 17 / 2 | 4 | 7.834 | 7.333 | 330.334 | 53.125 | [1.250](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Middle | 15 / 1 | 10 | 6.750 | 6.042 | 181.917 | 63.292 | [0.959](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Middle | 21 / 2 | 8 | 5.625 | 5.750 | 112.500 | 54.875 | [1.000](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Middle | 21 / 1 | 4 | 3.875 | 5.583 | 193.375 | 48.625 | [1.208](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Middle | 9 / 0 | 9 | 2.583 | 2.791 | 259.459 | 111.625 | [1.584](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Middle | 17 / 1 | 5 | 5.667 | 4.875 | 244.417 | 62.500 | [1.083](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Middle | 27 / 2 | 5 | 8.333 | 9.875 | 343.959 | 56.875 | [0.625](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Middle | 33 / 2 | 5 | 11.375 | 12.083 | 237.250 | 80.875 | [1.875](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Middle | 27 / 1 | 9 | 15.917 | 14.500 | 327.250 | 169.000 | [2.083](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Middle | 9 / 0 | 8 | 5.250 | 6.041 | 214.541 | 93.542 | [1.125](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Middle | 15 / 1 | 6 | 2.375 | 2.667 | 201.459 | 69.500 | [0.917](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Middle | 21 / 2 | 7 | 14.209 | 10.667 | 568.292 | 105.292 | [2.792](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Middle | 17 / 1 | 6 | 4.792 | 13.625 | 511.209 | 99.750 | [1.583](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Middle | 7 / 0 | 9 | 2.708 | 3.583 | 119.375 | 83.709 | [1.292](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Middle | 11 / 0 | 8 | 5.125 | 5.542 | 170.208 | 85.625 | [0.833](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Middle | 13 / 0 | 10 | 8.167 | 7.083 | 277.667 | 122.458 | [1.791](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Middle | 19 / 2 | 5 | 8.542 | 7.833 | 359.583 | 63.708 | [1.708](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Large | 13 / 1 | 5 | 14.875 | 14.875 | 16848.833 | 101.875 | [3.292](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Large | 11 / 0 | 7 | 6.417 | 9.208 | 19288.958 | 88.250 | [2.167](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Large | 13 / 1 | 4 | 8.250 | 8.000 | 14560.291 | 67.959 | [1.416](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Large | 15 / 1 | 12 | 13.583 | 8.083 | 12469.791 | 133.750 | [1.792](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Large | 21 / 1 | 3 | 9.375 | 15.458 | 53677.209 | 77.667 | [1.666](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Large | 11 / 0 | 9 | 8.208 | 10.084 | 21647.958 | 142.917 | [2.458](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Large | 21 / 2 | 5 | 6.667 | 9.542 | 10102.625 | 51.875 | [1.666](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Large | 17 / 2 | 4 | 10.916 | 8.834 | 24604.750 | 71.000 | [1.875](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Large | 15 / 1 | 10 | 8.917 | 6.875 | 11357.667 | 79.334 | [1.333](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Large | 21 / 2 | 8 | 6.083 | 7.125 | 7401.250 | 63.875 | [1.208](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Large | 21 / 1 | 4 | 7.625 | 14.875 | 15198.125 | 68.625 | [3.625](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Large | 9 / 0 | 9 | 3.084 | 3.500 | 20013.084 | 127.000 | [1.291](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Large | 17 / 1 | 5 | 18.666 | 10.084 | 19358.875 | 84.625 | [2.042](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Large | 27 / 2 | 5 | 13.166 | 12.917 | 26246.125 | 65.042 | [1.459](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Large | 33 / 2 | 5 | 16.167 | 17.000 | 17090.916 | 104.500 | [3.459](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Large | 27 / 1 | 9 | 15.000 | 15.250 | 22632.375 | 172.292 | [3.208](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Large | 9 / 0 | 8 | 6.125 | 5.500 | 16993.417 | 115.625 | [1.583](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Large | 15 / 1 | 6 | 6.250 | 12.583 | 17896.792 | 110.000 | [1.959](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Large | 21 / 2 | 7 | 22.791 | 15.958 | 30873.958 | 129.833 | [6.166](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Large | 17 / 1 | 6 | 6.916 | 7.625 | 22587.250 | 104.583 | [2.250](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Large | 7 / 0 | 9 | 8.125 | 8.833 | 7534.792 | 136.167 | [5.625](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Large | 11 / 0 | 8 | 6.333 | 5.625 | 8401.542 | 88.292 | [1.000](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Large | 13 / 0 | 10 | 10.250 | 8.666 | 21017.209 | 168.375 | [2.083](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Large | 19 / 2 | 5 | 15.042 | 9.167 | 29606.417 | 72.542 | [2.209](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Long | 13 / 1 | 5 | 7.750 | 6.791 | — | 134.334 | [2.459](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Long | 11 / 0 | 7 | 5.834 | 5.959 | — | 173.250 | [2.000](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Long | 13 / 1 | 4 | 8.667 | 7.584 | — | 128.500 | [2.166](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Long | 15 / 1 | 12 | 11.709 | 9.625 | — | 250.667 | [2.250](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Long | 21 / 1 | 3 | 4.416 | 6.584 | — | 84.584 | [1.417](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Long | 11 / 0 | 9 | 8.917 | 7.834 | — | 306.417 | [3.541](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Long | 21 / 2 | 5 | 7.958 | 10.042 | — | 97.667 | [2.042](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Long | 25 / 2 | 4 | 11.417 | 9.875 | — | 129.542 | [2.000](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Long | 15 / 1 | 10 | 9.083 | 8.584 | — | 162.125 | [1.625](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Long | 21 / 2 | 8 | 5.959 | 6.041 | — | 93.583 | [1.542](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Long | 21 / 1 | 4 | 5.333 | 6.917 | — | 114.291 | [2.000](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Long | 9 / 0 | 9 | 3.792 | 4.959 | — | 262.125 | [2.000](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Long | 17 / 1 | 5 | 6.417 | 6.625 | — | 110.625 | [1.709](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Long | 27 / 2 | 5 | 10.209 | 10.916 | — | 137.917 | [1.167](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Long | 41 / 2 | 5 | 14.583 | 14.125 | — | 157.541 | [2.625](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Long | 27 / 1 | 9 | 16.458 | 15.125 | — | 329.750 | [3.500](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Long | 9 / 0 | 8 | 7.666 | 6.917 | — | 218.291 | [2.000](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Long | 15 / 1 | 6 | 4.167 | 3.792 | — | 156.041 | [1.209](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Long | 21 / 2 | 8 | 18.792 | 15.500 | — | 228.875 | [5.416](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Long | 17 / 1 | 6 | 5.917 | 6.792 | — | 196.250 | [2.750](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Long | 7 / 0 | 9 | 4.625 | 6.083 | — | 250.959 | [2.125](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Long | 11 / 0 | 8 | 6.584 | 6.959 | — | 207.834 | [1.792](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Long | 13 / 0 | 10 | 12.292 | 11.625 | — | 358.292 | [3.333](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Long | 19 / 2 | 5 | 10.459 | 8.042 | — | 113.417 | [2.292](specialists/CR/README.md) |
| Reserved | [D](new/D/README.md) | Short | 15 / 0 | 8 | 8.959 | 8.125 | 1.833 | 22.625 | — |
| Reserved | [G](new/G/README.md) | Short | 13 / 1 | 7 | 5.458 | 6.250 | 1.250 | 13.541 | — |
| Reserved | [R](new/R/README.md) | Short | 21 / 1 | 3 | 2.375 | 2.417 | 1.000 | 21.583 | — |
| Reserved | [V](new/V/README.md) | Short | 31 / 2 | 2 | 6.667 | 6.375 | 1.000 | 19.834 | — |
| Reserved | [AA](new/AA/README.md) | Short | 11 / 0 | 7 | 4.917 | 4.250 | 0.833 | 14.667 | — |
| Reserved | [AE](new/AE/README.md) | Short | 15 / 1 | 5 | 6.125 | 4.291 | 1.291 | 19.625 | — |
| Reserved | [AM](new/AM/README.md) | Short | 19 / 1 | 3 | 3.542 | 3.041 | 0.709 | 17.125 | — |
| Reserved | [AN](new/AN/README.md) | Short | 13 / 2 | 1 | 0.541 | 0.458 | 0.250 | 8.791 | — |
| Reserved | [AS](new/AS/README.md) | Short | 15 / 1 | 4 | 4.375 | 3.792 | 0.875 | 17.209 | — |
| Reserved | [AY](new/AY/README.md) | Short | 21 / 1 | 1 | 2.125 | 2.042 | 0.667 | 17.792 | — |
| Reserved | [BD](new/BD/README.md) | Short | 17 / 1 | 5 | 7.167 | 6.375 | 1.000 | 18.125 | — |
| Reserved | [BH](new/BH/README.md) | Short | 29 / 2 | 4 | 1.959 | 1.958 | 0.750 | 20.875 | — |
| Reserved | [BJ](new/BJ/README.md) | Short | 21 / 2 | 3 | 4.750 | 5.792 | 1.000 | 19.667 | — |
| Reserved | [BO](new/BO/README.md) | Short | 43 / 2 | 3 | 4.083 | 8.875 | 0.833 | 14.542 | — |
| Reserved | [BP](new/BP/README.md) | Short | 7 / 0 | 8 | 1.750 | 2.125 | 0.500 | 12.292 | — |
| Reserved | [BQ](new/BQ/README.md) | Short | 35 / 2 | 4 | 11.542 | 8.708 | 1.333 | 25.709 | — |
| Reserved | [BT](new/BT/README.md) | Short | 19 / 1 | 4 | 0.959 | 1.375 | 0.458 | 10.791 | — |
| Reserved | [BU](new/BU/README.md) | Short | 25 / 2 | 2 | 3.458 | 4.208 | 0.916 | 17.583 | — |
| Reserved | [BW](new/BW/README.md) | Short | 11 / 0 | 3 | 3.042 | 3.041 | 0.750 | 14.583 | — |
| Reserved | [BY](new/BY/README.md) | Short | 19 / 2 | 4 | 9.000 | 8.250 | 0.916 | 20.709 | — |
| Reserved | [CI](new/CI/README.md) | Short | 11 / 0 | 3 | 0.958 | 0.959 | 0.500 | 12.625 | — |
| Reserved | [CJ](new/CJ/README.md) | Short | 31 / 2 | 5 | 5.833 | 4.833 | 1.083 | 19.167 | — |
| Reserved | [CO](new/CO/README.md) | Short | 27 / 2 | 5 | 3.167 | 5.500 | 0.833 | 17.334 | — |
| Reserved | [CR](new/CR/README.md) | Short | 19 / 1 | 7 | 9.459 | 9.000 | 1.583 | 23.208 | — |
| Reserved | [D](new/D/README.md) | Middle | 15 / 0 | 8 | 6.417 | 5.584 | 220.584 | 97.500 | — |
| Reserved | [G](new/G/README.md) | Middle | 13 / 1 | 9 | 7.917 | 7.125 | 195.375 | 87.958 | — |
| Reserved | [R](new/R/README.md) | Middle | 21 / 1 | 5 | 3.875 | 4.792 | 414.625 | 85.375 | — |
| Reserved | [V](new/V/README.md) | Middle | 31 / 2 | 3 | 9.166 | 10.375 | 551.292 | 61.000 | — |
| Reserved | [AA](new/AA/README.md) | Middle | 11 / 0 | 8 | 6.000 | 4.750 | 180.541 | 90.500 | — |
| Reserved | [AE](new/AE/README.md) | Middle | 15 / 1 | 9 | 8.958 | 6.250 | 187.792 | 88.375 | — |
| Reserved | [AM](new/AM/README.md) | Middle | 19 / 1 | 8 | 7.250 | 6.833 | 329.917 | 87.250 | — |
| Reserved | [AN](new/AN/README.md) | Middle | 13 / 2 | 4 | 5.958 | 5.208 | 221.667 | 37.792 | — |
| Reserved | [AS](new/AS/README.md) | Middle | 15 / 1 | 5 | 4.667 | 4.542 | 252.125 | 59.916 | — |
| Reserved | [AY](new/AY/README.md) | Middle | 21 / 1 | 5 | 3.417 | 4.834 | 254.583 | 74.042 | — |
| Reserved | [BD](new/BD/README.md) | Middle | 17 / 1 | 8 | 12.042 | 10.791 | 388.000 | 96.334 | — |
| Reserved | [BH](new/BH/README.md) | Middle | 29 / 2 | 8 | 14.667 | 11.041 | 493.750 | 99.208 | — |
| Reserved | [BJ](new/BJ/README.md) | Middle | 21 / 2 | 4 | 5.583 | 5.958 | 131.250 | 52.834 | — |
| Reserved | [BO](new/BO/README.md) | Middle | 47 / 2 | 3 | 4.625 | 10.875 | 336.333 | 33.542 | — |
| Reserved | [BP](new/BP/README.md) | Middle | 7 / 0 | 9 | 2.084 | 2.875 | 121.000 | 59.875 | — |
| Reserved | [BQ](new/BQ/README.md) | Middle | 35 / 2 | 5 | 17.834 | 14.250 | 725.916 | 102.792 | — |
| Reserved | [BT](new/BT/README.md) | Middle | 19 / 1 | 8 | 3.500 | 5.292 | 297.250 | 85.042 | — |
| Reserved | [BU](new/BU/README.md) | Middle | 29 / 2 | 3 | 7.958 | 7.834 | 328.166 | 43.791 | — |
| Reserved | [BW](new/BW/README.md) | Middle | 11 / 0 | 11 | 8.083 | 6.792 | 264.917 | 81.667 | — |
| Reserved | [BY](new/BY/README.md) | Middle | 19 / 2 | 4 | 11.250 | 9.334 | 273.084 | 67.042 | — |
| Reserved | [CI](new/CI/README.md) | Middle | 11 / 0 | 6 | 2.542 | 3.625 | 107.291 | 53.708 | — |
| Reserved | [CJ](new/CJ/README.md) | Middle | 31 / 2 | 8 | 8.584 | 9.083 | 416.334 | 102.250 | — |
| Reserved | [CO](new/CO/README.md) | Middle | 27 / 2 | 7 | 3.417 | 6.750 | 138.000 | 43.708 | — |
| Reserved | [CR](new/CR/README.md) | Middle | 19 / 1 | 9 | 12.084 | 9.334 | 299.500 | 109.750 | — |
| Reserved | [D](new/D/README.md) | Large | 15 / 0 | 8 | 7.542 | 6.625 | 16951.542 | 116.333 | — |
| Reserved | [G](new/G/README.md) | Large | 13 / 1 | 11 | 8.875 | 7.458 | 12653.333 | 106.208 | — |
| Reserved | [R](new/R/README.md) | Large | 21 / 1 | 5 | 7.875 | 11.500 | 28271.084 | 123.500 | — |
| Reserved | [V](new/V/README.md) | Large | 31 / 2 | 3 | 10.000 | 15.416 | 36010.375 | 70.792 | — |
| Reserved | [AA](new/AA/README.md) | Large | 11 / 0 | 8 | 6.167 | 5.500 | 14376.042 | 106.750 | — |
| Reserved | [AE](new/AE/README.md) | Large | 15 / 1 | 9 | 9.750 | 9.042 | 11093.042 | 106.375 | — |
| Reserved | [AM](new/AM/README.md) | Large | 19 / 1 | 8 | 8.042 | 7.458 | 24829.208 | 96.209 | — |
| Reserved | [AN](new/AN/README.md) | Large | 13 / 2 | 4 | 14.916 | 10.125 | 20284.041 | 44.042 | — |
| Reserved | [AS](new/AS/README.md) | Large | 15 / 1 | 5 | 8.458 | 8.916 | 18390.083 | 65.417 | — |
| Reserved | [AY](new/AY/README.md) | Large | 21 / 1 | 5 | 4.625 | 6.792 | 17664.333 | 90.917 | — |
| Reserved | [BD](new/BD/README.md) | Large | 17 / 1 | 8 | 20.500 | 16.792 | 28693.292 | 139.416 | — |
| Reserved | [BH](new/BH/README.md) | Large | 29 / 2 | 8 | 15.167 | 15.458 | 36369.958 | 122.375 | — |
| Reserved | [BJ](new/BJ/README.md) | Large | 21 / 2 | 4 | 4.875 | 6.500 | 6909.375 | 60.750 | — |
| Reserved | [BO](new/BO/README.md) | Large | 47 / 2 | 3 | 10.833 | 22.542 | 28473.167 | 54.625 | — |
| Reserved | [BP](new/BP/README.md) | Large | 7 / 0 | 7 | 3.084 | 3.459 | 11084.917 | 80.292 | — |
| Reserved | [BQ](new/BQ/README.md) | Large | 35 / 2 | 5 | 26.541 | 17.084 | 44777.375 | 131.083 | — |
| Reserved | [BT](new/BT/README.md) | Large | 19 / 1 | 8 | 5.542 | 9.834 | 22866.333 | 106.834 | — |
| Reserved | [BU](new/BU/README.md) | Large | 29 / 2 | 3 | 8.542 | 9.125 | 28201.125 | 48.000 | — |
| Reserved | [BW](new/BW/README.md) | Large | 11 / 0 | 11 | 8.292 | 7.000 | 16750.916 | 97.375 | — |
| Reserved | [BY](new/BY/README.md) | Large | 19 / 2 | 4 | 10.917 | 11.584 | 23741.500 | 70.000 | — |
| Reserved | [CI](new/CI/README.md) | Large | 11 / 0 | 6 | 2.833 | 4.709 | 8574.209 | 62.791 | — |
| Reserved | [CJ](new/CJ/README.md) | Large | 31 / 2 | 8 | 9.375 | 9.792 | 26409.333 | 110.750 | — |
| Reserved | [CO](new/CO/README.md) | Large | 27 / 2 | 7 | 5.083 | 11.167 | 10292.750 | 58.417 | — |
| Reserved | [CR](new/CR/README.md) | Large | 19 / 1 | 9 | 19.292 | 18.375 | 21560.375 | 168.625 | — |
| Reserved | [D](new/D/README.md) | Long | 15 / 0 | 8 | 7.625 | 7.583 | — | 232.291 | — |
| Reserved | [G](new/G/README.md) | Long | 13 / 1 | 11 | 10.042 | 8.333 | — | 231.375 | — |
| Reserved | [R](new/R/README.md) | Long | 21 / 1 | 5 | 4.583 | 5.000 | — | 188.375 | — |
| Reserved | [V](new/V/README.md) | Long | 31 / 2 | 3 | 11.917 | 11.958 | — | 113.125 | — |
| Reserved | [AA](new/AA/README.md) | Long | 11 / 0 | 8 | 7.583 | 6.208 | — | 231.458 | — |
| Reserved | [AE](new/AE/README.md) | Long | 15 / 1 | 9 | 9.667 | 8.792 | — | 171.167 | — |
| Reserved | [AM](new/AM/README.md) | Long | 19 / 1 | 8 | 10.417 | 9.250 | — | 192.125 | — |
| Reserved | [AN](new/AN/README.md) | Long | 13 / 2 | 4 | 7.417 | 6.208 | — | 65.958 | — |
| Reserved | [AS](new/AS/README.md) | Long | 15 / 1 | 5 | 7.083 | 6.791 | — | 126.500 | — |
| Reserved | [AY](new/AY/README.md) | Long | 21 / 1 | 5 | 5.542 | 6.375 | — | 149.208 | — |
| Reserved | [BD](new/BD/README.md) | Long | 17 / 1 | 8 | 15.375 | 12.250 | — | 224.584 | — |
| Reserved | [BH](new/BH/README.md) | Long | 29 / 2 | 8 | 15.750 | 13.291 | — | 179.125 | — |
| Reserved | [BJ](new/BJ/README.md) | Long | 21 / 2 | 4 | 7.041 | 7.500 | — | 113.041 | — |
| Reserved | [BO](new/BO/README.md) | Long | 59 / 2 | 3 | 8.917 | 18.583 | — | 83.833 | — |
| Reserved | [BP](new/BP/README.md) | Long | 7 / 0 | 7 | 4.208 | 3.959 | — | 186.458 | — |
| Reserved | [BQ](new/BQ/README.md) | Long | 35 / 2 | 5 | 14.125 | 12.459 | — | 140.750 | — |
| Reserved | [BT](new/BT/README.md) | Long | 19 / 1 | 8 | 4.333 | 6.875 | — | 185.583 | — |
| Reserved | [BU](new/BU/README.md) | Long | 41 / 2 | 3 | 9.000 | 10.250 | — | 87.666 | — |
| Reserved | [BW](new/BW/README.md) | Long | 11 / 0 | 11 | 8.292 | 7.250 | — | 237.500 | — |
| Reserved | [BY](new/BY/README.md) | Long | 19 / 2 | 4 | 11.875 | 9.959 | — | 134.083 | — |
| Reserved | [CI](new/CI/README.md) | Long | 11 / 0 | 6 | 3.833 | 5.167 | — | 189.333 | — |
| Reserved | [CJ](new/CJ/README.md) | Long | 31 / 2 | 8 | 9.417 | 11.250 | — | 194.875 | — |
| Reserved | [CO](new/CO/README.md) | Long | 27 / 2 | 7 | 4.834 | 6.833 | — | 105.459 | — |
| Reserved | [CR](new/CR/README.md) | Long | 19 / 1 | 9 | 12.917 | 11.000 | — | 249.250 | — |
