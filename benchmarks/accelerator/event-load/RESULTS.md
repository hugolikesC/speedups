# Counting ticks at each signed load

[Design](README.md) · [Selection](CHOICES.md) · [Audit](audit.py) · [Pass one](measurements/confirm-1.jsonl) · [Pass two](measurements/confirm-2.jsonl)

On the 24 reserved large jobs the application controls took 20.87× and 22.61× the total time of the selected solver. For short jobs the ratios were 0.71× and 0.78×. The endpoint sort took 1.42× and 1.57× as long on the large jobs. The other finalist took 1.01× and 1.09× as long.

At a horizon of 10¹⁵ ticks the mean of the 24 reserved job medians for A was 1435.62 and 1452.97 microseconds. The dense methods were omitted at this scale. The 4,096 input events still have to be read.

All 11,520 confirmation calls gave the exact answer. Each method ran five times per job in interleaved blocks. The two passes used CPython 3.13.18 and 3.15.3 on one Apple Silicon Mac. Pass two reversed the job and method orders. Each measurement starts with a horizon and an immutable tuple of events available in memory. It includes local setup but excludes imports, validation and answer checking.

## Results by scale

A is AA and B is CR. M sorts every signed endpoint. H first consolidates all changes at the same time. F uses a dense difference array, an iterator for cumulative sums and a standard histogram. D is the application's ordinary time-indexed calculation. X uses a shortcut for each familiar calculation. Divide each rival’s sum of medians by the sum for A. A ratio above one favors A. Each row compares 24 jobs.

| Pass | Set | Scale | Rival | A total ms | Rival total ms | Ratio | A wins | Ties | Losses | Min | Max |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Reserved | Short | D | 0.0483 | 0.0343 | 0.709× | 3 | 0 | 21 | 0.453× | 1.392× |
| 1 | Reserved | Short | F | 0.0483 | 0.0335 | 0.693× | 3 | 0 | 21 | 0.467× | 1.305× |
| 1 | Reserved | Short | M | 0.0483 | 0.0436 | 0.903× | 5 | 0 | 19 | 0.627× | 1.740× |
| 1 | Reserved | Short | H | 0.0483 | 0.0566 | 1.172× | 21 | 2 | 1 | 0.827× | 1.871× |
| 1 | Reserved | Short | B | 0.0483 | 0.0422 | 0.873× | 4 | 0 | 20 | 0.333× | 1.146× |
| 1 | Reserved | Middle | D | 0.9439 | 3.2390 | 3.432× | 24 | 0 | 0 | 2.811× | 4.826× |
| 1 | Reserved | Middle | F | 0.9439 | 3.1887 | 3.378× | 24 | 0 | 0 | 2.806× | 4.824× |
| 1 | Reserved | Middle | M | 0.9439 | 1.1969 | 1.268× | 24 | 0 | 0 | 1.094× | 1.390× |
| 1 | Reserved | Middle | H | 0.9439 | 1.3645 | 1.446× | 24 | 0 | 0 | 1.209× | 1.828× |
| 1 | Reserved | Middle | B | 0.9439 | 0.9792 | 1.037× | 15 | 0 | 9 | 0.891× | 1.271× |
| 1 | Reserved | Large | D | 7.3257 | 152.8791 | 20.869× | 24 | 0 | 0 | 16.181× | 27.352× |
| 1 | Reserved | Large | F | 7.3257 | 152.1919 | 20.775× | 24 | 0 | 0 | 16.383× | 27.082× |
| 1 | Reserved | Large | M | 7.3257 | 10.4009 | 1.420× | 24 | 0 | 0 | 1.154× | 1.916× |
| 1 | Reserved | Large | H | 7.3257 | 10.4008 | 1.420× | 22 | 0 | 2 | 0.805× | 1.752× |
| 1 | Reserved | Large | B | 7.3257 | 7.3932 | 1.009× | 14 | 0 | 10 | 0.662× | 1.280× |
| 1 | Reserved | Long | M | 34.4549 | 54.3299 | 1.577× | 24 | 0 | 0 | 1.300× | 2.241× |
| 1 | Reserved | Long | H | 34.4549 | 47.0509 | 1.366× | 21 | 0 | 3 | 0.485× | 2.067× |
| 1 | Reserved | Long | B | 34.4549 | 45.4979 | 1.321× | 20 | 0 | 4 | 0.547× | 2.122× |
| 1 | Familiar | Short | D | 0.0442 | 0.0337 | 0.763× | 7 | 0 | 17 | 0.524× | 1.475× |
| 1 | Familiar | Short | F | 0.0442 | 0.0341 | 0.773× | 8 | 0 | 16 | 0.524× | 1.381× |
| 1 | Familiar | Short | M | 0.0442 | 0.0453 | 1.026× | 10 | 1 | 13 | 0.656× | 2.096× |
| 1 | Familiar | Short | H | 0.0442 | 0.0552 | 1.249× | 19 | 2 | 3 | 0.905× | 2.120× |
| 1 | Familiar | Short | B | 0.0442 | 0.0384 | 0.869× | 4 | 0 | 20 | 0.442× | 1.579× |
| 1 | Familiar | Short | X | 0.0442 | 0.0478 | 1.083× | 14 | 1 | 9 | 0.422× | 2.000× |
| 1 | Familiar | Middle | D | 0.9902 | 3.1870 | 3.218× | 24 | 0 | 0 | 2.443× | 4.195× |
| 1 | Familiar | Middle | F | 0.9902 | 3.1807 | 3.212× | 24 | 0 | 0 | 2.449× | 4.439× |
| 1 | Familiar | Middle | M | 0.9902 | 1.2585 | 1.271× | 24 | 0 | 0 | 1.024× | 1.574× |
| 1 | Familiar | Middle | H | 0.9902 | 1.4427 | 1.457× | 24 | 0 | 0 | 1.150× | 1.739× |
| 1 | Familiar | Middle | B | 0.9902 | 1.0126 | 1.023× | 15 | 0 | 9 | 0.804× | 1.216× |
| 1 | Familiar | Middle | X | 0.9902 | 0.9988 | 1.009× | 13 | 1 | 10 | 0.698× | 1.394× |
| 1 | Familiar | Large | D | 7.9192 | 159.5485 | 20.147× | 24 | 0 | 0 | 15.153× | 31.277× |
| 1 | Familiar | Large | F | 7.9192 | 157.0418 | 19.831× | 24 | 0 | 0 | 15.300× | 31.563× |
| 1 | Familiar | Large | M | 7.9192 | 11.8163 | 1.492× | 24 | 0 | 0 | 1.075× | 1.975× |
| 1 | Familiar | Large | H | 7.9192 | 11.4423 | 1.445× | 24 | 0 | 0 | 1.012× | 1.789× |
| 1 | Familiar | Large | B | 7.9192 | 8.2182 | 1.038× | 17 | 0 | 7 | 0.788× | 1.233× |
| 1 | Familiar | Large | X | 7.9192 | 7.9224 | 1.000× | 14 | 0 | 10 | 0.586× | 1.335× |
| 1 | Familiar | Long | M | 38.0538 | 59.9614 | 1.576× | 24 | 0 | 0 | 1.203× | 1.953× |
| 1 | Familiar | Long | H | 38.0538 | 51.1725 | 1.345× | 21 | 0 | 3 | 0.727× | 1.813× |
| 1 | Familiar | Long | B | 38.0538 | 49.4778 | 1.300× | 19 | 0 | 5 | 0.732× | 1.646× |
| 1 | Familiar | Long | X | 38.0538 | 31.5477 | 0.829× | 4 | 0 | 20 | 0.462× | 1.125× |
| 2 | Reserved | Short | D | 0.0455 | 0.0355 | 0.779× | 3 | 0 | 21 | 0.582× | 1.760× |
| 2 | Reserved | Short | F | 0.0455 | 0.0339 | 0.744× | 1 | 0 | 23 | 0.611× | 1.359× |
| 2 | Reserved | Short | M | 0.0455 | 0.0414 | 0.909× | 4 | 0 | 20 | 0.745× | 1.799× |
| 2 | Reserved | Short | H | 0.0455 | 0.0520 | 1.141× | 20 | 1 | 3 | 0.759× | 1.719× |
| 2 | Reserved | Short | B | 0.0455 | 0.0387 | 0.849× | 3 | 0 | 21 | 0.370× | 1.342× |
| 2 | Reserved | Middle | D | 0.9275 | 3.2550 | 3.509× | 24 | 0 | 0 | 2.795× | 4.976× |
| 2 | Reserved | Middle | F | 0.9275 | 3.2341 | 3.487× | 24 | 0 | 0 | 2.817× | 4.943× |
| 2 | Reserved | Middle | M | 0.9275 | 1.2357 | 1.332× | 24 | 0 | 0 | 1.144× | 1.503× |
| 2 | Reserved | Middle | H | 0.9275 | 1.3182 | 1.421× | 24 | 0 | 0 | 1.199× | 1.680× |
| 2 | Reserved | Middle | B | 0.9275 | 0.9736 | 1.050× | 15 | 0 | 9 | 0.900× | 1.224× |
| 2 | Reserved | Large | D | 6.6659 | 150.7177 | 22.610× | 24 | 0 | 0 | 16.498× | 30.554× |
| 2 | Reserved | Large | F | 6.6659 | 150.7481 | 22.615× | 24 | 0 | 0 | 16.540× | 30.509× |
| 2 | Reserved | Large | M | 6.6659 | 10.4818 | 1.572× | 24 | 0 | 0 | 1.256× | 2.125× |
| 2 | Reserved | Large | H | 6.6659 | 9.6238 | 1.444× | 22 | 0 | 2 | 0.770× | 1.830× |
| 2 | Reserved | Large | B | 6.6659 | 7.2364 | 1.086× | 19 | 0 | 5 | 0.695× | 1.514× |
| 2 | Reserved | Long | M | 34.8712 | 54.1109 | 1.552× | 24 | 0 | 0 | 1.197× | 2.075× |
| 2 | Reserved | Long | H | 34.8712 | 45.7257 | 1.311× | 21 | 0 | 3 | 0.491× | 1.980× |
| 2 | Reserved | Long | B | 34.8712 | 44.2597 | 1.269× | 21 | 0 | 3 | 0.594× | 2.061× |
| 2 | Familiar | Short | D | 0.0436 | 0.0350 | 0.803× | 8 | 0 | 16 | 0.586× | 1.455× |
| 2 | Familiar | Short | F | 0.0436 | 0.0348 | 0.797× | 7 | 1 | 16 | 0.569× | 1.478× |
| 2 | Familiar | Short | M | 0.0436 | 0.0441 | 1.011× | 9 | 0 | 15 | 0.698× | 1.825× |
| 2 | Familiar | Short | H | 0.0436 | 0.0524 | 1.203× | 19 | 0 | 5 | 0.854× | 1.866× |
| 2 | Familiar | Short | B | 0.0436 | 0.0369 | 0.846× | 3 | 0 | 21 | 0.255× | 1.600× |
| 2 | Familiar | Short | X | 0.0436 | 0.0488 | 1.120× | 15 | 0 | 9 | 0.377× | 2.301× |
| 2 | Familiar | Middle | D | 0.9595 | 3.1033 | 3.234× | 24 | 0 | 0 | 2.395× | 4.783× |
| 2 | Familiar | Middle | F | 0.9595 | 3.0983 | 3.229× | 24 | 0 | 0 | 2.419× | 4.814× |
| 2 | Familiar | Middle | M | 0.9595 | 1.2953 | 1.350× | 24 | 0 | 0 | 1.087× | 1.623× |
| 2 | Familiar | Middle | H | 0.9595 | 1.3847 | 1.443× | 24 | 0 | 0 | 1.205× | 1.682× |
| 2 | Familiar | Middle | B | 0.9595 | 1.0177 | 1.061× | 19 | 0 | 5 | 0.837× | 1.279× |
| 2 | Familiar | Middle | X | 0.9595 | 0.9568 | 0.997× | 13 | 0 | 11 | 0.619× | 1.264× |
| 2 | Familiar | Large | D | 7.0446 | 156.0181 | 22.147× | 24 | 0 | 0 | 15.047× | 38.459× |
| 2 | Familiar | Large | F | 7.0446 | 150.8786 | 21.418× | 24 | 0 | 0 | 14.603× | 32.031× |
| 2 | Familiar | Large | M | 7.0446 | 11.3987 | 1.618× | 24 | 0 | 0 | 1.300× | 2.081× |
| 2 | Familiar | Large | H | 7.0446 | 10.5454 | 1.497× | 24 | 0 | 0 | 1.056× | 2.036× |
| 2 | Familiar | Large | B | 7.0446 | 7.8623 | 1.116× | 21 | 0 | 3 | 0.901× | 1.313× |
| 2 | Familiar | Large | X | 7.0446 | 7.0977 | 1.008× | 13 | 0 | 11 | 0.507× | 1.351× |
| 2 | Familiar | Long | M | 36.8128 | 58.6706 | 1.594× | 24 | 0 | 0 | 1.117× | 1.990× |
| 2 | Familiar | Long | H | 36.8128 | 48.8408 | 1.327× | 20 | 0 | 4 | 0.673× | 1.731× |
| 2 | Familiar | Long | B | 36.8128 | 46.5481 | 1.264× | 19 | 0 | 5 | 0.734× | 1.608× |
| 2 | Familiar | Long | X | 36.8128 | 30.4762 | 0.828× | 4 | 0 | 20 | 0.462× | 1.120× |

## The twofold rule

Require a ratio of at least two in each pass and no loss above 10% within the given group. The same rule applies to every rival. Each column reports whether A met that rule.

| Set | Scale | D | F | M | H | B | X |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Reserved | Short | No | No | No | No | No | — |
| Reserved | Middle | Yes | Yes | No | No | No | — |
| Reserved | Large | Yes | Yes | No | No | No | — |
| Reserved | Long | — | — | No | No | No | — |
| Familiar | Short | No | No | No | No | No | No |
| Familiar | Middle | Yes | Yes | No | No | No | No |
| Familiar | Large | Yes | Yes | No | No | No | No |
| Familiar | Long | — | — | No | No | No | No |

## Development totals in milliseconds

The selection used three blocks of all 24 candidates on familiar applications with different seeds. Development calls are separate from the comparison above. Every method uses the same inputs at the four sizes.

| Rank | Method | Total | 4 events | 64 events | 512 events | 2,048 events |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | [AA](python/AA/README.md) | 23.6842 | 0.0646 | 0.5335 | 3.8921 | 19.1940 |
| 2 | [CR](python/CR/README.md) | 24.7106 | 0.0544 | 0.5510 | 4.2525 | 19.8527 |
| 3 | [BQ](python/BQ/README.md) | 25.9273 | 0.0963 | 0.6554 | 4.4925 | 20.6831 |
| 4 | [BD](python/BD/README.md) | 26.2084 | 0.0477 | 0.5811 | 4.5190 | 21.0607 |
| 5 | [CJ](python/CJ/README.md) | 26.4861 | 0.0626 | 0.6067 | 4.5191 | 21.2977 |
| 6 | [BP](python/BP/README.md) | 26.5215 | 0.0773 | 0.6067 | 4.3225 | 21.5150 |
| 7 | [BO](python/BO/README.md) | 27.2118 | 0.0577 | 0.6429 | 4.7658 | 21.7455 |
| 8 | [V](python/V/README.md) | 27.3760 | 0.0677 | 0.5952 | 4.3808 | 22.3322 |
| 9 | [D](python/D/README.md) | 27.8981 | 0.0565 | 0.5726 | 4.5488 | 22.7203 |
| 10 | [BH](python/BH/README.md) | 28.4025 | 0.0595 | 0.5699 | 4.5746 | 23.1985 |
| 11 | [G](python/G/README.md) | 29.0103 | 0.0888 | 0.6756 | 4.8957 | 23.3502 |
| 12 | [CO](python/CO/README.md) | 29.3718 | 0.0642 | 0.6250 | 4.8724 | 23.8102 |
| 13 | [AE](python/AE/README.md) | 30.2369 | 0.0595 | 0.5638 | 5.0702 | 24.5434 |
| 14 | [BY](python/BY/README.md) | 30.8917 | 0.0506 | 0.6438 | 5.1338 | 25.0636 |
| 15 | [AS](python/AS/README.md) | 31.7059 | 0.0736 | 0.6880 | 5.0818 | 25.8624 |
| 16 | [AY](python/AY/README.md) | 31.7999 | 0.0680 | 0.5917 | 4.6339 | 26.5063 |
| 17 | [BU](python/BU/README.md) | 31.9329 | 0.0755 | 0.7425 | 5.2705 | 25.8444 |
| 18 | [AN](python/AN/README.md) | 33.2607 | 0.0464 | 0.6838 | 5.5521 | 26.9785 |
| 19 | [BW](python/BW/README.md) | 34.5991 | 0.0466 | 0.6400 | 5.1755 | 28.7370 |
| 20 | [BJ](python/BJ/README.md) | 34.9477 | 0.0805 | 0.7054 | 5.4628 | 28.6991 |
| 21 | [CI](python/CI/README.md) | 35.2974 | 0.0648 | 0.7515 | 5.6982 | 28.7829 |
| 22 | [AM](python/AM/README.md) | 36.6024 | 0.0556 | 0.8959 | 6.9717 | 28.6791 |
| 23 | [R](python/R/README.md) | 36.7143 | 0.0770 | 0.9022 | 6.9505 | 28.7845 |
| 24 | [BT](python/BT/README.md) | 41.0091 | 0.1082 | 1.0657 | 7.9067 | 31.9285 |

## Pass 1 medians in microseconds

Levels counts the distinct loads that occupied at least one tick. The application links explain the calculation. Specialist times link to the specialized method.

| Set | Example | Scale | Events | Levels | A | B | D | F | M | H | X |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Familiar | [D](applications/D/README.md) | Short | 4 | 4 | 2.250 | 1.958 | 1.292 | 1.375 | 1.917 | 2.417 | [1.417](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Short | 4 | 3 | 2.792 | 2.334 | 1.541 | 1.750 | 2.000 | 2.667 | [3.125](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Short | 4 | 1 | 0.875 | 0.583 | 1.250 | 1.208 | 1.834 | 1.625 | [1.750](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Short | 4 | 3 | 2.125 | 1.833 | 1.583 | 1.500 | 1.875 | 2.250 | [1.750](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Short | 4 | 3 | 2.542 | 1.750 | 1.333 | 1.333 | 1.667 | 2.542 | [2.542](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Short | 4 | 3 | 1.209 | 1.041 | 1.250 | 1.250 | 1.667 | 2.167 | [1.625](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Short | 4 | 1 | 1.750 | 0.875 | 1.292 | 1.208 | 1.292 | 1.584 | [2.000](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Short | 4 | 1 | 0.917 | 1.000 | 1.167 | 1.209 | 1.625 | 1.667 | [1.375](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Short | 4 | 2 | 1.042 | 1.000 | 1.250 | 1.375 | 1.583 | 2.209 | [1.791](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Short | 4 | 5 | 2.250 | 2.209 | 1.583 | 1.625 | 2.125 | 2.667 | [2.209](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Short | 4 | 4 | 2.417 | 2.042 | 1.500 | 1.500 | 1.958 | 2.708 | [1.791](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Short | 4 | 2 | 2.167 | 1.708 | 1.417 | 1.500 | 1.792 | 2.542 | [3.542](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Short | 4 | 5 | 1.583 | 2.500 | 1.417 | 1.667 | 2.416 | 3.042 | [1.958](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Short | 4 | 2 | 1.667 | 2.041 | 1.542 | 1.500 | 2.000 | 2.584 | [1.459](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Short | 4 | 3 | 2.375 | 2.042 | 1.500 | 1.375 | 1.875 | 2.375 | [1.875](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Short | 4 | 3 | 1.958 | 1.750 | 1.292 | 1.334 | 1.917 | 2.125 | [1.542](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Short | 4 | 2 | 1.792 | 0.792 | 1.417 | 1.417 | 1.875 | 1.958 | [2.167](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Short | 4 | 5 | 2.625 | 2.042 | 1.666 | 1.542 | 2.166 | 2.750 | [1.834](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Short | 4 | 1 | 1.041 | 1.125 | 1.292 | 1.375 | 2.000 | 1.959 | [2.042](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Short | 4 | 2 | 1.125 | 0.959 | 1.417 | 1.375 | 2.000 | 2.083 | [1.667](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Short | 4 | 3 | 1.875 | 1.709 | 1.416 | 1.500 | 1.875 | 2.291 | [2.792](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Short | 4 | 4 | 2.666 | 2.500 | 1.500 | 1.541 | 2.125 | 3.125 | [1.125](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Short | 4 | 2 | 2.250 | 1.917 | 1.500 | 1.458 | 1.958 | 2.208 | [3.084](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Short | 4 | 1 | 0.875 | 0.667 | 1.291 | 1.208 | 1.792 | 1.625 | [1.375](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Middle | 128 | 63 | 41.208 | 40.125 | 110.125 | 110.667 | 49.333 | 56.916 | [50.084](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Middle | 128 | 57 | 46.125 | 45.584 | 166.750 | 166.666 | 57.459 | 58.750 | [34.583](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Middle | 128 | 24 | 32.709 | 34.000 | 102.833 | 100.833 | 40.416 | 51.959 | [39.375](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Middle | 128 | 118 | 55.708 | 59.709 | 159.125 | 159.916 | 69.417 | 83.500 | [52.584](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Middle | 128 | 8 | 33.167 | 40.334 | 111.000 | 110.334 | 33.959 | 50.375 | [27.584](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Middle | 128 | 50 | 39.958 | 42.208 | 97.625 | 97.875 | 47.333 | 61.833 | [45.542](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Middle | 128 | 26 | 35.083 | 33.541 | 109.250 | 107.541 | 46.167 | 45.958 | [39.209](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Middle | 128 | 52 | 31.625 | 29.458 | 122.042 | 121.667 | 49.791 | 42.625 | [32.042](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Middle | 128 | 85 | 35.625 | 36.375 | 111.541 | 111.000 | 45.708 | 61.959 | [24.875](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Middle | 128 | 81 | 46.834 | 50.292 | 122.916 | 122.667 | 57.375 | 74.542 | [50.375](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Middle | 128 | 29 | 34.792 | 33.625 | 108.834 | 109.000 | 45.792 | 47.417 | [39.584](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Middle | 128 | 33 | 44.208 | 46.625 | 185.458 | 196.250 | 53.542 | 69.250 | [33.375](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Middle | 128 | 125 | 58.417 | 60.000 | 169.708 | 170.250 | 75.750 | 83.292 | [54.750](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Middle | 128 | 56 | 43.833 | 44.792 | 143.917 | 143.583 | 55.458 | 60.292 | [48.709](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Middle | 128 | 132 | 44.083 | 38.292 | 184.666 | 177.542 | 61.166 | 58.750 | [38.375](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Middle | 128 | 53 | 43.791 | 42.833 | 116.125 | 116.459 | 54.208 | 68.500 | [43.791](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Middle | 128 | 24 | 38.042 | 42.667 | 140.334 | 138.541 | 44.959 | 60.166 | [53.041](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Middle | 128 | 37 | 29.625 | 30.875 | 115.709 | 114.541 | 44.958 | 38.250 | [32.917](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Middle | 128 | 32 | 33.667 | 27.084 | 107.959 | 108.500 | 44.750 | 38.708 | [32.542](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Middle | 128 | 104 | 45.209 | 49.541 | 126.917 | 128.375 | 57.375 | 70.791 | [53.041](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Middle | 128 | 74 | 40.042 | 37.417 | 116.875 | 116.416 | 56.792 | 51.041 | [29.958](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Middle | 128 | 108 | 50.209 | 53.667 | 165.000 | 163.375 | 61.417 | 77.459 | [52.250](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Middle | 128 | 39 | 41.709 | 43.625 | 143.625 | 143.500 | 49.917 | 63.417 | [39.458](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Middle | 128 | 61 | 44.542 | 49.958 | 148.625 | 145.250 | 55.459 | 66.958 | [50.750](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Large | 1024 | 191 | 286.917 | 237.625 | 5447.291 | 5451.584 | 429.792 | 290.375 | [292.958](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Large | 1024 | 298 | 304.292 | 320.291 | 7677.333 | 7682.959 | 444.417 | 430.292 | [255.542](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Large | 1024 | 25 | 284.334 | 287.625 | 8893.042 | 5786.875 | 473.875 | 419.667 | [315.250](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Large | 1024 | 292 | 407.958 | 446.625 | 6527.209 | 6513.834 | 554.500 | 641.375 | [420.042](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Large | 1024 | 8 | 247.541 | 301.583 | 5523.000 | 5519.125 | 266.041 | 398.708 | [208.583](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Large | 1024 | 270 | 379.500 | 367.000 | 6005.959 | 6091.250 | 566.208 | 522.084 | [398.000](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Large | 1024 | 24 | 315.833 | 344.875 | 5973.584 | 6010.792 | 520.417 | 485.333 | [377.709](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Large | 1024 | 137 | 255.000 | 252.958 | 6254.833 | 6286.042 | 419.875 | 340.250 | [271.291](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Large | 1024 | 184 | 277.416 | 292.625 | 5860.750 | 5789.542 | 448.542 | 496.166 | [226.375](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Large | 1024 | 107 | 328.041 | 404.625 | 5792.916 | 5761.709 | 568.750 | 586.125 | [437.792](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Large | 1024 | 22 | 276.375 | 297.250 | 5489.750 | 5531.792 | 425.084 | 407.625 | [308.583](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Large | 1024 | 55 | 300.667 | 326.000 | 9368.084 | 9490.000 | 357.208 | 471.167 | [176.250](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Large | 1024 | 1,038 | 540.709 | 534.959 | 8768.375 | 8966.166 | 727.625 | 771.792 | [502.083](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Large | 1024 | 94 | 358.875 | 399.041 | 7451.166 | 7310.459 | 462.375 | 546.334 | [271.625](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Large | 1024 | 1,045 | 422.083 | 456.875 | 6395.916 | 6458.041 | 635.250 | 626.125 | [500.833](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Large | 1024 | 86 | 358.625 | 363.541 | 6000.833 | 6049.750 | 426.209 | 519.125 | [414.291](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Large | 1024 | 656 | 338.792 | 346.791 | 6388.417 | 6458.250 | 516.416 | 465.208 | [366.500](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Large | 1024 | 65 | 256.250 | 266.250 | 5814.333 | 5912.084 | 463.459 | 326.875 | [272.583](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Large | 1024 | 122 | 298.209 | 235.083 | 5358.666 | 5381.500 | 443.333 | 320.542 | [242.208](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Large | 1024 | 676 | 363.541 | 341.708 | 7264.750 | 7276.917 | 585.583 | 451.458 | [358.417](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Large | 1024 | 104 | 289.583 | 333.042 | 5454.667 | 5453.625 | 477.875 | 458.958 | [354.375](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Large | 1024 | 305 | 371.667 | 392.917 | 8630.708 | 8552.042 | 534.084 | 527.667 | [403.083](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Large | 1024 | 103 | 329.541 | 380.584 | 5781.625 | 5823.000 | 422.625 | 574.834 | [256.500](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Large | 1024 | 390 | 327.416 | 288.333 | 7425.250 | 7484.459 | 646.708 | 364.167 | [291.541](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Long | 4096 | 265 | 1528.584 | 1208.208 | — | — | 2474.875 | 1352.125 | [1321.416](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Long | 4096 | 642 | 1294.416 | 1433.292 | — | — | 2039.416 | 1715.458 | [884.500](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Long | 4096 | 31 | 1325.708 | 1891.084 | — | — | 1855.125 | 1921.416 | [1274.166](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Long | 4096 | 334 | 1778.167 | 2646.542 | — | — | 2734.292 | 2673.208 | [1987.625](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Long | 4096 | 8 | 1300.458 | 2046.000 | — | — | 1565.000 | 2044.500 | [1128.084](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Long | 4096 | 841 | 1826.417 | 2239.375 | — | — | 2858.667 | 2028.750 | [1686.083](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Long | 4096 | 8 | 1455.709 | 2315.292 | — | — | 2539.708 | 2257.000 | [951.625](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Long | 4096 | 177 | 1125.459 | 1188.625 | — | — | 1861.333 | 1433.291 | [1184.375](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Long | 4096 | 207 | 1217.291 | 1966.666 | — | — | 1744.708 | 2206.667 | [911.250](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Long | 4096 | 87 | 1661.375 | 2690.375 | — | — | 2774.542 | 2742.083 | [935.000](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Long | 4096 | 20 | 1448.584 | 2116.084 | — | — | 2484.792 | 2039.958 | [1397.791](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Long | 4096 | 65 | 1646.791 | 2182.458 | — | — | 2100.375 | 2345.292 | [761.042](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Long | 4096 | 3,761 | 2675.334 | 3697.917 | — | — | 3940.625 | 3520.500 | [2534.125](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Long | 4096 | 112 | 1608.875 | 2309.333 | — | — | 2222.959 | 2434.708 | [1097.083](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Long | 4096 | 2,853 | 1952.708 | 2941.250 | — | — | 3214.916 | 2821.500 | [2059.083](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Long | 4096 | 94 | 1645.458 | 2299.208 | — | — | 2098.875 | 2454.916 | [1851.375](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Long | 4096 | 1,481 | 1538.583 | 1428.417 | — | — | 3005.209 | 1589.083 | [1315.583](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Long | 4096 | 67 | 1155.916 | 1282.917 | — | — | 2210.583 | 1435.708 | [1056.583](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Long | 4096 | 446 | 1771.375 | 1500.291 | — | — | 2728.459 | 1748.625 | [1406.875](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Long | 4096 | 2,164 | 1865.459 | 1750.625 | — | — | 3230.709 | 1921.791 | [1531.666](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Long | 4096 | 74 | 1491.333 | 2454.000 | — | — | 2742.291 | 2452.166 | [932.709](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Long | 4096 | 407 | 1709.167 | 2472.917 | — | — | 2630.458 | 2436.250 | [1673.458](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Long | 4096 | 173 | 1695.416 | 2439.459 | — | — | 2335.459 | 2626.916 | [925.125](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Long | 4096 | 626 | 1335.167 | 977.500 | — | — | 2568.000 | 970.541 | [741.125](specialists/CR/README.md) |
| Reserved | [D](new/D/README.md) | Short | 4 | 4 | 2.125 | 1.833 | 1.542 | 1.500 | 1.959 | 2.542 | — |
| Reserved | [G](new/G/README.md) | Short | 4 | 5 | 2.166 | 1.958 | 1.500 | 1.500 | 2.208 | 2.875 | — |
| Reserved | [R](new/R/README.md) | Short | 4 | 3 | 1.958 | 1.833 | 1.292 | 1.333 | 1.666 | 2.416 | — |
| Reserved | [V](new/V/README.md) | Short | 4 | 3 | 1.959 | 1.958 | 1.500 | 1.333 | 1.667 | 2.542 | — |
| Reserved | [AA](new/AA/README.md) | Short | 4 | 3 | 2.292 | 2.167 | 1.583 | 1.584 | 2.125 | 2.875 | — |
| Reserved | [AE](new/AE/README.md) | Short | 4 | 4 | 2.708 | 2.000 | 1.542 | 1.584 | 2.125 | 3.209 | — |
| Reserved | [AM](new/AM/README.md) | Short | 4 | 3 | 2.291 | 2.084 | 1.375 | 1.334 | 1.833 | 2.417 | — |
| Reserved | [AN](new/AN/README.md) | Short | 4 | 2 | 1.875 | 0.625 | 1.541 | 1.375 | 1.666 | 1.875 | — |
| Reserved | [AS](new/AS/README.md) | Short | 4 | 2 | 2.000 | 1.667 | 1.542 | 1.417 | 1.666 | 2.000 | — |
| Reserved | [AY](new/AY/README.md) | Short | 4 | 4 | 2.250 | 2.291 | 1.541 | 1.583 | 2.042 | 2.792 | — |
| Reserved | [BD](new/BD/README.md) | Short | 4 | 3 | 2.000 | 2.292 | 1.250 | 1.292 | 1.667 | 2.291 | — |
| Reserved | [BH](new/BH/README.md) | Short | 4 | 3 | 1.833 | 1.583 | 1.291 | 1.250 | 1.583 | 2.083 | — |
| Reserved | [BJ](new/BJ/README.md) | Short | 4 | 2 | 2.709 | 2.000 | 1.583 | 1.625 | 2.292 | 2.750 | — |
| Reserved | [BO](new/BO/README.md) | Short | 4 | 1 | 1.334 | 1.375 | 1.209 | 1.209 | 1.459 | 1.917 | — |
| Reserved | [BP](new/BP/README.md) | Short | 4 | 2 | 1.167 | 1.250 | 1.291 | 1.250 | 1.583 | 1.750 | — |
| Reserved | [BQ](new/BQ/README.md) | Short | 4 | 4 | 3.125 | 2.625 | 1.417 | 1.459 | 1.958 | 2.583 | — |
| Reserved | [BT](new/BT/README.md) | Short | 4 | 1 | 0.958 | 0.583 | 1.334 | 1.250 | 1.667 | 1.500 | — |
| Reserved | [BU](new/BU/README.md) | Short | 4 | 4 | 2.166 | 1.875 | 1.417 | 1.333 | 1.666 | 2.292 | — |
| Reserved | [BW](new/BW/README.md) | Short | 4 | 3 | 2.042 | 1.916 | 1.459 | 1.416 | 1.958 | 2.250 | — |
| Reserved | [BY](new/BY/README.md) | Short | 4 | 3 | 1.875 | 1.666 | 1.541 | 1.375 | 1.708 | 2.250 | — |
| Reserved | [CI](new/CI/README.md) | Short | 4 | 3 | 1.917 | 1.750 | 1.375 | 1.416 | 1.708 | 2.084 | — |
| Reserved | [CJ](new/CJ/README.md) | Short | 4 | 3 | 2.416 | 2.042 | 1.417 | 1.375 | 1.792 | 2.709 | — |
| Reserved | [CO](new/CO/README.md) | Short | 4 | 3 | 1.833 | 1.750 | 1.333 | 1.333 | 1.625 | 2.166 | — |
| Reserved | [CR](new/CR/README.md) | Short | 4 | 4 | 1.292 | 1.041 | 1.375 | 1.333 | 2.000 | 2.417 | — |
| Reserved | [D](new/D/README.md) | Middle | 128 | 107 | 53.333 | 56.500 | 166.209 | 163.416 | 65.917 | 79.625 | — |
| Reserved | [G](new/G/README.md) | Middle | 128 | 109 | 48.875 | 53.125 | 179.250 | 178.459 | 60.708 | 71.833 | — |
| Reserved | [R](new/R/README.md) | Middle | 128 | 77 | 34.958 | 32.334 | 127.333 | 126.667 | 47.750 | 43.083 | — |
| Reserved | [V](new/V/README.md) | Middle | 128 | 15 | 41.542 | 48.417 | 172.791 | 136.334 | 54.000 | 65.792 | — |
| Reserved | [AA](new/AA/README.md) | Middle | 128 | 17 | 35.500 | 37.458 | 125.958 | 125.875 | 39.958 | 47.459 | — |
| Reserved | [AE](new/AE/README.md) | Middle | 128 | 105 | 41.792 | 42.125 | 126.834 | 126.750 | 54.708 | 59.250 | — |
| Reserved | [AM](new/AM/README.md) | Middle | 128 | 14 | 35.750 | 34.750 | 108.000 | 107.667 | 40.167 | 47.875 | — |
| Reserved | [AN](new/AN/README.md) | Middle | 128 | 95 | 46.250 | 45.208 | 169.084 | 168.000 | 63.833 | 60.000 | — |
| Reserved | [AS](new/AS/README.md) | Middle | 128 | 69 | 37.292 | 41.292 | 133.708 | 130.709 | 51.625 | 54.042 | — |
| Reserved | [AY](new/AY/README.md) | Middle | 128 | 140 | 46.334 | 51.375 | 135.750 | 135.792 | 58.125 | 71.542 | — |
| Reserved | [BD](new/BD/README.md) | Middle | 128 | 55 | 35.208 | 33.292 | 98.958 | 98.791 | 48.000 | 46.458 | — |
| Reserved | [BH](new/BH/README.md) | Middle | 128 | 17 | 35.166 | 31.333 | 122.000 | 120.250 | 41.958 | 42.500 | — |
| Reserved | [BJ](new/BJ/README.md) | Middle | 128 | 149 | 50.666 | 51.792 | 190.542 | 188.917 | 67.500 | 68.709 | — |
| Reserved | [BO](new/BO/README.md) | Middle | 128 | 64 | 43.666 | 46.833 | 160.083 | 160.083 | 47.792 | 71.583 | — |
| Reserved | [BP](new/BP/README.md) | Middle | 128 | 28 | 38.958 | 43.333 | 112.000 | 111.416 | 44.292 | 65.958 | — |
| Reserved | [BQ](new/BQ/README.md) | Middle | 128 | 15 | 34.833 | 35.667 | 112.958 | 112.875 | 44.417 | 50.959 | — |
| Reserved | [BT](new/BT/README.md) | Middle | 128 | 93 | 44.458 | 46.042 | 125.958 | 125.292 | 54.750 | 69.958 | — |
| Reserved | [BU](new/BU/README.md) | Middle | 128 | 13 | 33.084 | 32.250 | 122.000 | 122.334 | 41.208 | 44.167 | — |
| Reserved | [BW](new/BW/README.md) | Middle | 128 | 63 | 31.542 | 40.084 | 103.666 | 104.250 | 38.917 | 49.583 | — |
| Reserved | [BY](new/BY/README.md) | Middle | 128 | 57 | 37.625 | 34.000 | 124.083 | 123.834 | 52.292 | 48.583 | — |
| Reserved | [CI](new/CI/README.md) | Middle | 128 | 61 | 34.750 | 31.333 | 122.916 | 123.041 | 48.208 | 43.459 | — |
| Reserved | [CJ](new/CJ/README.md) | Middle | 128 | 29 | 36.125 | 38.417 | 119.916 | 119.625 | 41.667 | 58.500 | — |
| Reserved | [CO](new/CO/README.md) | Middle | 128 | 36 | 32.792 | 31.792 | 117.916 | 117.333 | 44.500 | 42.625 | — |
| Reserved | [CR](new/CR/README.md) | Middle | 128 | 35 | 33.375 | 40.416 | 161.083 | 161.000 | 44.583 | 61.000 | — |
| Reserved | [D](new/D/README.md) | Large | 1024 | 145 | 382.500 | 466.708 | 6413.209 | 6643.625 | 560.958 | 647.291 | — |
| Reserved | [G](new/G/README.md) | Large | 1024 | 169 | 346.084 | 362.167 | 8264.542 | 8189.542 | 431.417 | 510.958 | — |
| Reserved | [R](new/R/README.md) | Large | 1024 | 280 | 286.458 | 215.541 | 6821.917 | 6796.875 | 449.709 | 267.583 | — |
| Reserved | [V](new/V/README.md) | Large | 1024 | 16 | 279.292 | 314.542 | 5903.750 | 5480.750 | 425.875 | 452.625 | — |
| Reserved | [AA](new/AA/README.md) | Large | 1024 | 24 | 286.125 | 259.917 | 6153.334 | 6131.916 | 361.708 | 367.750 | — |
| Reserved | [AE](new/AE/README.md) | Large | 1024 | 344 | 317.334 | 351.791 | 6434.417 | 6438.042 | 444.000 | 481.667 | — |
| Reserved | [AM](new/AM/README.md) | Large | 1024 | 21 | 277.958 | 279.042 | 5625.750 | 5596.792 | 372.417 | 407.875 | — |
| Reserved | [AN](new/AN/README.md) | Large | 1024 | 638 | 378.500 | 365.125 | 7392.750 | 7416.125 | 553.166 | 476.542 | — |
| Reserved | [AS](new/AS/README.md) | Large | 1024 | 53 | 265.125 | 296.333 | 6396.458 | 6226.958 | 406.500 | 464.416 | — |
| Reserved | [AY](new/AY/README.md) | Large | 1024 | 541 | 341.417 | 356.625 | 6258.875 | 6239.792 | 433.125 | 513.750 | — |
| Reserved | [BD](new/BD/README.md) | Large | 1024 | 175 | 306.000 | 245.375 | 5675.791 | 5577.625 | 486.583 | 308.833 | — |
| Reserved | [BH](new/BH/README.md) | Large | 1024 | 82 | 255.542 | 169.125 | 6084.417 | 5910.208 | 489.667 | 205.708 | — |
| Reserved | [BJ](new/BJ/README.md) | Large | 1024 | 1,176 | 517.083 | 437.167 | 9014.750 | 8991.875 | 687.750 | 635.833 | — |
| Reserved | [BO](new/BO/README.md) | Large | 1024 | 100 | 323.125 | 369.792 | 8409.542 | 8461.500 | 372.916 | 558.500 | — |
| Reserved | [BP](new/BP/README.md) | Large | 1024 | 32 | 285.958 | 304.541 | 5724.625 | 5727.667 | 345.083 | 477.166 | — |
| Reserved | [BQ](new/BQ/README.md) | Large | 1024 | 11 | 301.583 | 322.167 | 5528.167 | 5580.750 | 433.958 | 470.750 | — |
| Reserved | [BT](new/BT/README.md) | Large | 1024 | 387 | 362.083 | 358.458 | 5858.750 | 5931.833 | 536.708 | 477.750 | — |
| Reserved | [BU](new/BU/README.md) | Large | 1024 | 13 | 268.125 | 248.125 | 5639.542 | 5637.834 | 406.250 | 350.000 | — |
| Reserved | [BW](new/BW/README.md) | Large | 1024 | 121 | 227.125 | 290.625 | 5453.583 | 5479.916 | 287.375 | 355.083 | — |
| Reserved | [BY](new/BY/README.md) | Large | 1024 | 81 | 247.916 | 246.542 | 5484.083 | 5504.292 | 383.584 | 339.292 | — |
| Reserved | [CI](new/CI/README.md) | Large | 1024 | 159 | 244.584 | 248.167 | 5516.292 | 5501.167 | 404.083 | 337.625 | — |
| Reserved | [CJ](new/CJ/README.md) | Large | 1024 | 61 | 290.500 | 318.375 | 5622.375 | 5656.250 | 361.208 | 484.084 | — |
| Reserved | [CO](new/CO/README.md) | Large | 1024 | 58 | 254.125 | 242.750 | 5512.750 | 5457.208 | 387.292 | 319.334 | — |
| Reserved | [CR](new/CR/README.md) | Large | 1024 | 245 | 281.125 | 324.208 | 7689.417 | 7613.375 | 379.542 | 490.375 | — |
| Reserved | [D](new/D/README.md) | Long | 4096 | 101 | 1706.375 | 2701.375 | — | — | 2811.875 | 2857.334 | — |
| Reserved | [G](new/G/README.md) | Long | 4096 | 171 | 1468.458 | 2059.667 | — | — | 2009.875 | 2093.500 | — |
| Reserved | [R](new/R/README.md) | Long | 4096 | 515 | 1340.959 | 1072.833 | — | — | 2017.083 | 1112.833 | — |
| Reserved | [V](new/V/README.md) | Long | 4096 | 16 | 1576.125 | 2351.583 | — | — | 2567.208 | 2355.875 | — |
| Reserved | [AA](new/AA/README.md) | Long | 4096 | 27 | 1294.833 | 1773.834 | — | — | 1816.625 | 1748.917 | — |
| Reserved | [AE](new/AE/README.md) | Long | 4096 | 479 | 1411.458 | 2078.834 | — | — | 2009.291 | 2035.542 | — |
| Reserved | [AM](new/AM/README.md) | Long | 4096 | 24 | 1347.583 | 1927.000 | — | — | 1913.708 | 1996.167 | — |
| Reserved | [AN](new/AN/README.md) | Long | 4096 | 1,671 | 1694.875 | 1760.209 | — | — | 2728.958 | 2051.167 | — |
| Reserved | [AS](new/AS/README.md) | Long | 4096 | 20 | 848.708 | 1800.917 | — | — | 1738.791 | 1753.958 | — |
| Reserved | [AY](new/AY/README.md) | Long | 4096 | 764 | 1371.709 | 2021.500 | — | — | 1905.917 | 2036.167 | — |
| Reserved | [BD](new/BD/README.md) | Long | 4096 | 239 | 1482.250 | 1365.334 | — | — | 2546.000 | 1536.416 | — |
| Reserved | [BH](new/BH/README.md) | Long | 4096 | 232 | 1267.583 | 693.708 | — | — | 1990.250 | 614.417 | — |
| Reserved | [BJ](new/BJ/README.md) | Long | 4096 | 4,737 | 2680.208 | 2938.541 | — | — | 3485.542 | 3049.625 | — |
| Reserved | [BO](new/BO/README.md) | Long | 4096 | 107 | 1442.042 | 2191.209 | — | — | 1917.333 | 2582.000 | — |
| Reserved | [BP](new/BP/README.md) | Long | 4096 | 33 | 1372.917 | 2094.291 | — | — | 1838.459 | 2368.167 | — |
| Reserved | [BQ](new/BQ/README.md) | Long | 4096 | 6 | 1718.959 | 3052.292 | — | — | 3851.417 | 2936.375 | — |
| Reserved | [BT](new/BT/README.md) | Long | 4096 | 724 | 1581.208 | 1350.333 | — | — | 2789.625 | 1438.291 | — |
| Reserved | [BU](new/BU/README.md) | Long | 4096 | 16 | 1410.042 | 1869.000 | — | — | 2347.666 | 1790.083 | — |
| Reserved | [BW](new/BW/README.md) | Long | 4096 | 133 | 1016.542 | 1882.500 | — | — | 1405.875 | 1642.666 | — |
| Reserved | [BY](new/BY/README.md) | Long | 4096 | 81 | 1264.125 | 1816.542 | — | — | 2194.500 | 1685.333 | — |
| Reserved | [CI](new/CI/README.md) | Long | 4096 | 167 | 1254.458 | 1377.250 | — | — | 2310.041 | 1631.917 | — |
| Reserved | [CJ](new/CJ/README.md) | Long | 4096 | 49 | 1416.125 | 2132.709 | — | — | 2089.416 | 2261.333 | — |
| Reserved | [CO](new/CO/README.md) | Long | 4096 | 59 | 1247.625 | 1265.709 | — | — | 2101.375 | 1470.167 | — |
| Reserved | [CR](new/CR/README.md) | Long | 4096 | 645 | 1239.709 | 1920.708 | — | — | 1943.042 | 2002.667 | — |

## Pass 2 medians in microseconds

Levels counts the distinct loads that occupied at least one tick. The application links explain the calculation. Specialist times link to the specialized method.

| Set | Example | Scale | Events | Levels | A | B | D | F | M | H | X |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Familiar | [D](applications/D/README.md) | Short | 4 | 4 | 1.958 | 1.875 | 1.334 | 1.334 | 1.834 | 2.292 | [1.417](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Short | 4 | 3 | 2.584 | 2.041 | 1.542 | 1.583 | 2.375 | 2.208 | [3.000](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Short | 4 | 1 | 1.375 | 0.917 | 1.458 | 1.375 | 1.833 | 1.750 | [1.834](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Short | 4 | 3 | 2.125 | 1.792 | 1.584 | 1.708 | 1.708 | 2.375 | [1.792](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Short | 4 | 3 | 2.417 | 1.958 | 1.417 | 1.375 | 1.833 | 2.334 | [2.334](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Short | 4 | 3 | 1.250 | 1.125 | 1.334 | 1.292 | 1.708 | 2.208 | [1.459](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Short | 4 | 1 | 1.791 | 0.666 | 1.333 | 1.250 | 1.250 | 1.541 | [2.042](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Short | 4 | 1 | 0.958 | 0.875 | 1.209 | 1.292 | 1.500 | 1.625 | [1.209](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Short | 4 | 2 | 1.250 | 0.958 | 1.667 | 1.583 | 1.667 | 2.125 | [2.083](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Short | 4 | 5 | 2.333 | 2.042 | 1.417 | 1.541 | 2.041 | 2.667 | [2.000](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Short | 4 | 4 | 2.208 | 1.792 | 1.458 | 1.458 | 1.709 | 2.292 | [1.500](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Short | 4 | 2 | 2.209 | 1.917 | 1.583 | 1.583 | 2.042 | 2.125 | [5.084](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Short | 4 | 5 | 1.667 | 2.667 | 1.458 | 1.500 | 2.000 | 2.750 | [1.750](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Short | 4 | 2 | 1.334 | 1.792 | 1.416 | 1.417 | 1.791 | 2.167 | [1.542](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Short | 4 | 3 | 2.291 | 1.916 | 1.500 | 1.459 | 1.875 | 2.500 | [1.666](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Short | 4 | 3 | 1.667 | 1.625 | 1.292 | 1.334 | 1.583 | 2.167 | [1.625](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Short | 4 | 2 | 2.125 | 0.542 | 1.625 | 1.500 | 2.042 | 2.041 | [2.334](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Short | 4 | 5 | 2.875 | 2.666 | 1.958 | 1.833 | 2.542 | 3.208 | [2.041](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Short | 4 | 1 | 0.916 | 0.708 | 1.333 | 1.250 | 1.583 | 1.709 | [1.792](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Short | 4 | 2 | 1.084 | 0.875 | 1.375 | 1.458 | 1.791 | 1.917 | [1.625](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Short | 4 | 3 | 2.167 | 1.750 | 1.417 | 1.416 | 1.875 | 2.417 | [3.292](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Short | 4 | 4 | 2.208 | 2.000 | 1.667 | 1.458 | 2.125 | 2.500 | [0.833](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Short | 4 | 2 | 1.834 | 1.916 | 1.334 | 1.334 | 1.625 | 1.958 | [3.125](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Short | 4 | 1 | 0.959 | 0.459 | 1.291 | 1.417 | 1.750 | 1.541 | [1.417](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Middle | 128 | 63 | 46.041 | 46.750 | 119.125 | 117.125 | 55.500 | 62.542 | [54.250](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Middle | 128 | 57 | 34.458 | 37.583 | 137.042 | 137.333 | 53.041 | 46.250 | [30.125](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Middle | 128 | 24 | 32.375 | 34.417 | 101.833 | 101.959 | 40.750 | 48.250 | [35.584](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Middle | 128 | 118 | 49.625 | 55.167 | 136.292 | 135.208 | 67.291 | 73.958 | [49.958](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Middle | 128 | 8 | 32.250 | 37.416 | 104.875 | 105.000 | 35.042 | 49.584 | [19.959](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Middle | 128 | 50 | 47.791 | 51.333 | 114.459 | 115.583 | 56.875 | 71.208 | [52.375](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Middle | 128 | 26 | 33.958 | 35.500 | 109.459 | 109.208 | 46.333 | 44.666 | [40.750](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Middle | 128 | 52 | 30.417 | 29.333 | 122.542 | 120.750 | 49.375 | 38.125 | [29.125](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Middle | 128 | 85 | 35.083 | 34.084 | 112.208 | 112.625 | 45.500 | 59.000 | [23.083](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Middle | 128 | 81 | 44.000 | 49.166 | 123.333 | 123.250 | 57.542 | 70.500 | [50.333](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Middle | 128 | 29 | 32.375 | 36.000 | 113.667 | 113.209 | 47.583 | 44.833 | [40.916](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Middle | 128 | 33 | 40.791 | 46.417 | 195.083 | 196.375 | 54.583 | 66.291 | [30.417](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Middle | 128 | 125 | 57.167 | 60.375 | 160.500 | 162.417 | 73.917 | 76.917 | [49.084](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Middle | 128 | 56 | 43.125 | 44.958 | 142.125 | 143.458 | 58.875 | 60.083 | [47.667](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Middle | 128 | 132 | 46.792 | 43.042 | 176.208 | 176.125 | 69.625 | 60.500 | [44.750](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Middle | 128 | 53 | 45.667 | 38.500 | 118.167 | 117.166 | 55.125 | 63.333 | [41.708](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Middle | 128 | 24 | 34.875 | 41.000 | 127.625 | 125.125 | 44.584 | 55.958 | [43.292](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Middle | 128 | 37 | 30.167 | 31.750 | 113.375 | 114.375 | 47.458 | 38.000 | [32.250](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Middle | 128 | 32 | 32.791 | 27.459 | 115.000 | 113.750 | 47.250 | 39.500 | [28.167](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Middle | 128 | 104 | 41.666 | 48.958 | 123.375 | 123.500 | 58.500 | 66.000 | [49.125](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Middle | 128 | 74 | 36.542 | 36.917 | 114.333 | 114.500 | 58.417 | 48.833 | [29.250](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Middle | 128 | 108 | 48.209 | 61.667 | 162.625 | 162.875 | 65.125 | 74.750 | [50.167](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Middle | 128 | 39 | 40.541 | 43.500 | 120.875 | 119.875 | 49.833 | 60.083 | [34.042](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Middle | 128 | 61 | 42.750 | 46.458 | 139.208 | 137.500 | 57.208 | 65.583 | [50.459](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Large | 1024 | 191 | 284.625 | 256.333 | 5880.375 | 5680.833 | 517.333 | 300.458 | [282.209](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Large | 1024 | 298 | 282.959 | 334.459 | 7099.084 | 7166.459 | 494.209 | 417.500 | [248.166](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Large | 1024 | 25 | 268.792 | 269.625 | 10337.459 | 5533.042 | 390.042 | 395.084 | [290.375](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Large | 1024 | 292 | 341.667 | 391.333 | 5689.750 | 5686.958 | 508.375 | 534.459 | [351.542](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Large | 1024 | 8 | 221.708 | 291.042 | 5620.458 | 5667.542 | 288.291 | 376.250 | [171.250](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Large | 1024 | 270 | 300.375 | 324.250 | 5168.792 | 5222.167 | 488.334 | 438.542 | [343.666](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Large | 1024 | 24 | 277.708 | 312.708 | 5626.792 | 5551.000 | 432.083 | 413.458 | [336.042](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Large | 1024 | 137 | 235.708 | 245.459 | 6027.625 | 6005.375 | 404.209 | 321.125 | [248.208](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Large | 1024 | 184 | 225.250 | 272.458 | 5402.500 | 5403.750 | 397.125 | 458.625 | [180.625](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Large | 1024 | 107 | 301.667 | 366.083 | 5575.041 | 5559.292 | 465.000 | 531.834 | [398.958](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Large | 1024 | 22 | 253.458 | 289.834 | 5470.000 | 5500.250 | 426.750 | 394.375 | [297.375](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Large | 1024 | 55 | 287.792 | 325.291 | 9584.958 | 9218.292 | 374.583 | 473.250 | [146.042](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Large | 1024 | 1,038 | 453.791 | 496.000 | 8369.291 | 8345.000 | 665.917 | 660.583 | [426.583](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Large | 1024 | 94 | 303.000 | 356.666 | 7295.750 | 7621.125 | 447.917 | 498.583 | [206.667](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Large | 1024 | 1,045 | 429.667 | 462.750 | 6465.000 | 6274.375 | 661.125 | 608.792 | [496.250](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Large | 1024 | 86 | 299.958 | 338.167 | 5961.083 | 5893.583 | 422.625 | 488.791 | [339.458](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Large | 1024 | 656 | 316.041 | 358.083 | 6498.750 | 6541.750 | 555.667 | 438.958 | [348.042](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Large | 1024 | 65 | 192.625 | 231.583 | 5477.167 | 5471.834 | 400.791 | 286.500 | [231.125](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Large | 1024 | 122 | 256.084 | 238.334 | 5161.458 | 5172.500 | 429.042 | 296.291 | [221.125](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Large | 1024 | 676 | 357.000 | 357.709 | 6827.667 | 6838.542 | 597.625 | 436.167 | [333.541](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Large | 1024 | 104 | 267.042 | 336.792 | 5621.416 | 5661.167 | 541.708 | 444.834 | [360.792](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Large | 1024 | 305 | 314.209 | 367.375 | 7770.416 | 7936.375 | 515.208 | 477.417 | [352.541](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Large | 1024 | 103 | 260.833 | 339.750 | 5549.083 | 5539.750 | 378.667 | 505.042 | [182.042](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Large | 1024 | 390 | 312.666 | 300.209 | 7538.167 | 7387.667 | 596.042 | 348.459 | [305.083](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Long | 4096 | 265 | 1527.791 | 1320.625 | — | — | 2678.625 | 1361.667 | [1426.750](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Long | 4096 | 642 | 1327.041 | 1477.709 | — | — | 2014.250 | 1652.458 | [960.792](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Long | 4096 | 31 | 1439.750 | 1953.917 | — | — | 2059.375 | 2044.625 | [1388.292](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Long | 4096 | 334 | 1612.291 | 2399.375 | — | — | 2681.208 | 2477.708 | [1805.375](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Long | 4096 | 8 | 1344.291 | 2035.917 | — | — | 1502.041 | 2009.958 | [1045.500](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Long | 4096 | 841 | 1836.250 | 2124.625 | — | — | 3005.542 | 2027.209 | [1810.125](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Long | 4096 | 8 | 1412.292 | 2133.959 | — | — | 2508.667 | 2191.333 | [830.500](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Long | 4096 | 177 | 1164.792 | 1238.416 | — | — | 1865.125 | 1392.250 | [1210.000](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Long | 4096 | 207 | 1209.833 | 1792.584 | — | — | 1588.375 | 2094.500 | [950.625](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Long | 4096 | 87 | 1558.708 | 2505.709 | — | — | 2792.333 | 2662.542 | [920.041](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Long | 4096 | 20 | 1415.125 | 1963.417 | — | — | 2507.666 | 1965.875 | [1369.583](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Long | 4096 | 65 | 1452.000 | 1918.417 | — | — | 1838.083 | 2069.917 | [670.959](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Long | 4096 | 3,761 | 2637.250 | 3270.250 | — | — | 3843.833 | 3376.209 | [2456.541](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Long | 4096 | 112 | 1513.500 | 2106.542 | — | — | 2129.084 | 2238.667 | [1045.166](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Long | 4096 | 2,853 | 1911.250 | 2622.625 | — | — | 2990.666 | 2645.709 | [1966.375](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Long | 4096 | 94 | 1725.417 | 2290.334 | — | — | 2264.291 | 2681.625 | [1752.333](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Long | 4096 | 1,481 | 1427.125 | 1345.208 | — | — | 2634.833 | 1359.459 | [1117.166](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Long | 4096 | 67 | 1131.416 | 1292.083 | — | — | 2171.750 | 1368.334 | [1057.625](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Long | 4096 | 446 | 1570.417 | 1433.000 | — | — | 2511.500 | 1574.709 | [1294.917](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Long | 4096 | 2,164 | 1809.792 | 1684.833 | — | — | 3239.083 | 1808.583 | [1541.375](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Long | 4096 | 74 | 1378.917 | 2202.625 | — | — | 2661.750 | 2241.416 | [852.000](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Long | 4096 | 407 | 1591.542 | 2231.167 | — | — | 2346.292 | 2238.625 | [1542.542](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Long | 4096 | 173 | 1487.042 | 2229.209 | — | — | 2190.958 | 2462.625 | [800.083](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Long | 4096 | 626 | 1329.000 | 975.584 | — | — | 2645.250 | 894.792 | [661.542](specialists/CR/README.md) |
| Reserved | [D](new/D/README.md) | Short | 4 | 4 | 2.125 | 1.833 | 1.542 | 1.500 | 1.834 | 2.209 | — |
| Reserved | [G](new/G/README.md) | Short | 4 | 5 | 2.000 | 2.041 | 1.458 | 1.458 | 1.875 | 2.625 | — |
| Reserved | [R](new/R/README.md) | Short | 4 | 3 | 1.958 | 1.625 | 1.250 | 1.291 | 1.625 | 2.042 | — |
| Reserved | [V](new/V/README.md) | Short | 4 | 3 | 1.792 | 1.791 | 1.542 | 1.375 | 1.709 | 2.583 | — |
| Reserved | [AA](new/AA/README.md) | Short | 4 | 3 | 3.000 | 2.208 | 1.917 | 1.833 | 2.500 | 3.000 | — |
| Reserved | [AE](new/AE/README.md) | Short | 4 | 4 | 2.125 | 2.042 | 1.583 | 1.500 | 1.833 | 2.750 | — |
| Reserved | [AM](new/AM/README.md) | Short | 4 | 3 | 1.834 | 1.583 | 1.375 | 1.333 | 1.584 | 2.125 | — |
| Reserved | [AN](new/AN/README.md) | Short | 4 | 2 | 2.250 | 0.833 | 1.959 | 1.625 | 1.708 | 1.708 | — |
| Reserved | [AS](new/AS/README.md) | Short | 4 | 2 | 1.708 | 1.541 | 1.375 | 1.333 | 1.542 | 1.792 | — |
| Reserved | [AY](new/AY/README.md) | Short | 4 | 4 | 2.084 | 2.000 | 1.458 | 1.541 | 1.875 | 2.458 | — |
| Reserved | [BD](new/BD/README.md) | Short | 4 | 3 | 1.833 | 2.459 | 1.333 | 1.334 | 1.583 | 2.292 | — |
| Reserved | [BH](new/BH/README.md) | Short | 4 | 3 | 1.875 | 1.500 | 1.250 | 1.334 | 1.458 | 2.083 | — |
| Reserved | [BJ](new/BJ/README.md) | Short | 4 | 2 | 2.083 | 1.416 | 1.416 | 1.375 | 1.625 | 2.000 | — |
| Reserved | [BO](new/BO/README.md) | Short | 4 | 1 | 1.208 | 1.458 | 1.209 | 1.167 | 1.417 | 1.709 | — |
| Reserved | [BP](new/BP/README.md) | Short | 4 | 2 | 1.333 | 1.000 | 1.416 | 1.292 | 1.584 | 1.792 | — |
| Reserved | [BQ](new/BQ/README.md) | Short | 4 | 4 | 1.916 | 1.625 | 1.500 | 1.417 | 1.750 | 2.125 | — |
| Reserved | [BT](new/BT/README.md) | Short | 4 | 1 | 1.042 | 0.667 | 1.834 | 1.416 | 1.875 | 1.791 | — |
| Reserved | [BU](new/BU/README.md) | Short | 4 | 4 | 1.916 | 1.666 | 1.417 | 1.416 | 1.792 | 2.167 | — |
| Reserved | [BW](new/BW/README.md) | Short | 4 | 3 | 1.792 | 1.625 | 1.500 | 1.375 | 1.625 | 1.916 | — |
| Reserved | [BY](new/BY/README.md) | Short | 4 | 3 | 1.959 | 1.708 | 1.458 | 1.375 | 1.667 | 2.042 | — |
| Reserved | [CI](new/CI/README.md) | Short | 4 | 3 | 1.792 | 1.542 | 1.416 | 1.333 | 1.708 | 1.917 | — |
| Reserved | [CJ](new/CJ/README.md) | Short | 4 | 3 | 2.292 | 1.750 | 1.333 | 1.416 | 1.708 | 2.458 | — |
| Reserved | [CO](new/CO/README.md) | Short | 4 | 3 | 2.083 | 1.583 | 1.500 | 1.375 | 1.708 | 2.041 | — |
| Reserved | [CR](new/CR/README.md) | Short | 4 | 4 | 1.541 | 1.166 | 1.458 | 1.458 | 1.792 | 2.334 | — |
| Reserved | [D](new/D/README.md) | Middle | 128 | 107 | 54.625 | 62.125 | 172.750 | 172.208 | 70.250 | 81.458 | — |
| Reserved | [G](new/G/README.md) | Middle | 128 | 109 | 48.875 | 48.583 | 157.125 | 158.000 | 61.208 | 70.667 | — |
| Reserved | [R](new/R/README.md) | Middle | 128 | 77 | 37.541 | 33.791 | 119.500 | 121.208 | 53.375 | 45.000 | — |
| Reserved | [V](new/V/README.md) | Middle | 128 | 15 | 35.000 | 37.875 | 126.375 | 117.417 | 45.875 | 54.541 | — |
| Reserved | [AA](new/AA/README.md) | Middle | 128 | 17 | 30.500 | 35.250 | 136.458 | 136.666 | 40.333 | 47.750 | — |
| Reserved | [AE](new/AE/README.md) | Middle | 128 | 105 | 42.625 | 42.500 | 137.917 | 136.709 | 54.625 | 55.958 | — |
| Reserved | [AM](new/AM/README.md) | Middle | 128 | 14 | 30.333 | 34.000 | 110.709 | 115.708 | 44.084 | 44.291 | — |
| Reserved | [AN](new/AN/README.md) | Middle | 128 | 95 | 47.709 | 47.333 | 171.542 | 167.041 | 69.084 | 57.875 | — |
| Reserved | [AS](new/AS/README.md) | Middle | 128 | 69 | 32.792 | 36.792 | 121.125 | 119.167 | 49.250 | 47.125 | — |
| Reserved | [AY](new/AY/README.md) | Middle | 128 | 140 | 51.667 | 53.833 | 152.916 | 150.583 | 65.583 | 73.917 | — |
| Reserved | [BD](new/BD/README.md) | Middle | 128 | 55 | 34.458 | 35.125 | 110.416 | 109.250 | 51.500 | 46.084 | — |
| Reserved | [BH](new/BH/README.md) | Middle | 128 | 17 | 32.125 | 29.750 | 120.583 | 120.167 | 42.083 | 39.834 | — |
| Reserved | [BJ](new/BJ/README.md) | Middle | 128 | 149 | 54.125 | 52.417 | 207.084 | 207.792 | 70.958 | 69.666 | — |
| Reserved | [BO](new/BO/README.md) | Middle | 128 | 64 | 44.791 | 46.334 | 184.334 | 177.416 | 51.250 | 70.458 | — |
| Reserved | [BP](new/BP/README.md) | Middle | 128 | 28 | 34.875 | 40.125 | 108.792 | 108.959 | 40.334 | 58.584 | — |
| Reserved | [BQ](new/BQ/README.md) | Middle | 128 | 15 | 31.959 | 37.583 | 116.167 | 115.167 | 44.542 | 49.750 | — |
| Reserved | [BT](new/BT/README.md) | Middle | 128 | 93 | 45.416 | 47.875 | 126.916 | 127.958 | 59.291 | 68.875 | — |
| Reserved | [BU](new/BU/README.md) | Middle | 128 | 13 | 33.208 | 31.417 | 117.917 | 120.334 | 47.750 | 46.916 | — |
| Reserved | [BW](new/BW/README.md) | Middle | 128 | 63 | 32.542 | 39.834 | 112.583 | 110.083 | 39.792 | 50.083 | — |
| Reserved | [BY](new/BY/README.md) | Middle | 128 | 57 | 34.042 | 32.417 | 116.541 | 117.167 | 48.333 | 43.125 | — |
| Reserved | [CI](new/CI/README.md) | Middle | 128 | 61 | 33.000 | 31.125 | 119.791 | 119.875 | 49.583 | 40.125 | — |
| Reserved | [CJ](new/CJ/README.md) | Middle | 128 | 29 | 34.833 | 36.250 | 116.292 | 115.375 | 40.750 | 52.791 | — |
| Reserved | [CO](new/CO/README.md) | Middle | 128 | 36 | 37.334 | 43.000 | 126.292 | 126.125 | 52.083 | 49.208 | — |
| Reserved | [CR](new/CR/README.md) | Middle | 128 | 35 | 33.125 | 38.292 | 164.833 | 163.750 | 43.750 | 54.084 | — |
| Reserved | [D](new/D/README.md) | Large | 1024 | 145 | 326.875 | 410.875 | 6276.875 | 6208.125 | 478.208 | 547.042 | — |
| Reserved | [G](new/G/README.md) | Large | 1024 | 169 | 319.791 | 354.000 | 7003.500 | 6967.042 | 429.166 | 468.416 | — |
| Reserved | [R](new/R/README.md) | Large | 1024 | 280 | 284.500 | 243.708 | 6244.916 | 6632.333 | 604.541 | 274.375 | — |
| Reserved | [V](new/V/README.md) | Large | 1024 | 16 | 245.292 | 306.542 | 5930.708 | 5555.417 | 424.209 | 422.042 | — |
| Reserved | [AA](new/AA/README.md) | Large | 1024 | 24 | 245.542 | 252.917 | 6270.666 | 6228.333 | 339.333 | 345.375 | — |
| Reserved | [AE](new/AE/README.md) | Large | 1024 | 344 | 311.708 | 357.708 | 6491.166 | 6492.667 | 422.709 | 446.750 | — |
| Reserved | [AM](new/AM/README.md) | Large | 1024 | 21 | 243.125 | 264.958 | 5485.625 | 5513.167 | 355.583 | 373.125 | — |
| Reserved | [AN](new/AN/README.md) | Large | 1024 | 638 | 359.125 | 366.916 | 7736.333 | 7715.834 | 598.000 | 460.041 | — |
| Reserved | [AS](new/AS/README.md) | Large | 1024 | 53 | 234.459 | 268.584 | 5836.917 | 5851.833 | 392.333 | 379.291 | — |
| Reserved | [AY](new/AY/README.md) | Large | 1024 | 541 | 318.875 | 354.083 | 6018.000 | 6016.958 | 407.209 | 465.959 | — |
| Reserved | [BD](new/BD/README.md) | Large | 1024 | 175 | 271.000 | 232.875 | 5242.709 | 5215.542 | 507.416 | 290.750 | — |
| Reserved | [BH](new/BH/README.md) | Large | 1024 | 82 | 220.708 | 153.334 | 5541.334 | 5524.250 | 370.834 | 169.917 | — |
| Reserved | [BJ](new/BJ/README.md) | Large | 1024 | 1,176 | 456.000 | 445.167 | 9154.375 | 9128.750 | 655.250 | 563.458 | — |
| Reserved | [BO](new/BO/README.md) | Large | 1024 | 100 | 341.041 | 365.708 | 9050.500 | 9044.666 | 458.583 | 539.500 | — |
| Reserved | [BP](new/BP/README.md) | Large | 1024 | 32 | 254.375 | 302.417 | 5657.291 | 5674.375 | 319.375 | 443.667 | — |
| Reserved | [BQ](new/BQ/README.md) | Large | 1024 | 11 | 288.167 | 314.917 | 5513.834 | 5538.375 | 444.791 | 459.958 | — |
| Reserved | [BT](new/BT/README.md) | Large | 1024 | 387 | 368.000 | 363.083 | 6071.208 | 6086.834 | 639.875 | 475.334 | — |
| Reserved | [BU](new/BU/README.md) | Large | 1024 | 13 | 225.666 | 239.333 | 5486.375 | 5522.417 | 365.541 | 326.291 | — |
| Reserved | [BW](new/BW/README.md) | Large | 1024 | 121 | 172.625 | 261.375 | 5274.333 | 5266.625 | 264.500 | 315.625 | — |
| Reserved | [BY](new/BY/README.md) | Large | 1024 | 81 | 217.167 | 246.250 | 5483.833 | 5561.250 | 386.959 | 320.708 | — |
| Reserved | [CI](new/CI/README.md) | Large | 1024 | 159 | 219.083 | 254.917 | 5582.084 | 5573.000 | 430.250 | 327.500 | — |
| Reserved | [CJ](new/CJ/README.md) | Large | 1024 | 61 | 228.625 | 290.792 | 5530.458 | 5538.375 | 332.541 | 418.333 | — |
| Reserved | [CO](new/CO/README.md) | Large | 1024 | 58 | 248.250 | 255.750 | 5748.000 | 5834.625 | 427.209 | 326.416 | — |
| Reserved | [CR](new/CR/README.md) | Large | 1024 | 245 | 265.917 | 330.167 | 8086.667 | 8057.291 | 427.416 | 463.958 | — |
| Reserved | [D](new/D/README.md) | Long | 4096 | 101 | 1658.250 | 2473.167 | — | — | 2726.958 | 2681.750 | — |
| Reserved | [G](new/G/README.md) | Long | 4096 | 171 | 1541.042 | 2032.125 | — | — | 1991.917 | 2069.416 | — |
| Reserved | [R](new/R/README.md) | Long | 4096 | 515 | 1262.167 | 1075.042 | — | — | 1947.833 | 1054.334 | — |
| Reserved | [V](new/V/README.md) | Long | 4096 | 16 | 1922.667 | 2672.250 | — | — | 3268.916 | 2753.417 | — |
| Reserved | [AA](new/AA/README.md) | Long | 4096 | 27 | 1327.542 | 1728.292 | — | — | 1775.958 | 1690.833 | — |
| Reserved | [AE](new/AE/README.md) | Long | 4096 | 479 | 1394.042 | 1951.666 | — | — | 1963.667 | 1949.333 | — |
| Reserved | [AM](new/AM/README.md) | Long | 4096 | 24 | 1439.667 | 1969.625 | — | — | 2044.167 | 2035.417 | — |
| Reserved | [AN](new/AN/README.md) | Long | 4096 | 1,671 | 1830.333 | 1889.334 | — | — | 2925.458 | 2078.292 | — |
| Reserved | [AS](new/AS/README.md) | Long | 4096 | 20 | 833.042 | 1717.084 | — | — | 1728.709 | 1649.333 | — |
| Reserved | [AY](new/AY/README.md) | Long | 4096 | 764 | 1429.208 | 1964.292 | — | — | 1962.750 | 2010.916 | — |
| Reserved | [BD](new/BD/README.md) | Long | 4096 | 239 | 1459.875 | 1575.375 | — | — | 2726.459 | 1662.000 | — |
| Reserved | [BH](new/BH/README.md) | Long | 4096 | 232 | 1281.417 | 761.167 | — | — | 2151.375 | 629.583 | — |
| Reserved | [BJ](new/BJ/README.md) | Long | 4096 | 4,737 | 2613.791 | 2803.792 | — | — | 3678.958 | 3035.375 | — |
| Reserved | [BO](new/BO/README.md) | Long | 4096 | 107 | 1561.917 | 2130.250 | — | — | 1869.750 | 2507.125 | — |
| Reserved | [BP](new/BP/README.md) | Long | 4096 | 33 | 1466.167 | 2015.042 | — | — | 1786.666 | 2291.333 | — |
| Reserved | [BQ](new/BQ/README.md) | Long | 4096 | 6 | 1591.667 | 2338.500 | — | — | 2770.916 | 2507.375 | — |
| Reserved | [BT](new/BT/README.md) | Long | 4096 | 724 | 1535.709 | 1423.208 | — | — | 2757.875 | 1441.708 | — |
| Reserved | [BU](new/BU/README.md) | Long | 4096 | 16 | 1296.375 | 1621.417 | — | — | 2110.500 | 1577.292 | — |
| Reserved | [BW](new/BW/README.md) | Long | 4096 | 133 | 1031.834 | 1802.334 | — | — | 1326.541 | 1550.417 | — |
| Reserved | [BY](new/BY/README.md) | Long | 4096 | 81 | 1307.375 | 1804.459 | — | — | 2249.750 | 1646.167 | — |
| Reserved | [CI](new/CI/README.md) | Long | 4096 | 167 | 1331.500 | 1489.916 | — | — | 2545.042 | 1649.625 | — |
| Reserved | [CJ](new/CJ/README.md) | Long | 4096 | 49 | 1279.458 | 1921.459 | — | — | 1924.500 | 2010.166 | — |
| Reserved | [CO](new/CO/README.md) | Long | 4096 | 59 | 1214.875 | 1265.250 | — | — | 2017.083 | 1369.208 | — |
| Reserved | [CR](new/CR/README.md) | Long | 4096 | 645 | 1261.250 | 1834.625 | — | — | 1859.166 | 1875.333 | — |
