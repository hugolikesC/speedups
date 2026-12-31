# Read and repeat arithmetic assignments

[Design](README.md) · [Selection](CHOICES.md) · [Audit](audit.py) · [Pass one](measurements/confirm-1.jsonl) · [Pass two](measurements/confirm-2.jsonl)

On the 24 reserved large jobs the direct loops took 302.46× and 307.67× the total time of the selected reader plus the existing periodic solver. For short jobs the ratios were 0.06× and 0.05×. The independent basis-vector reader with the same solver took 1.99× and 2.04× as long on the large jobs. The other finalist took 1.03× and 1.01× as long.

At 10¹⁵ steps the mean of the 24 reserved job medians for A was 101.23 and 99.50 microseconds. No one timed an exhaustive loop at this scale. The step count describes the request. It has no measured literal baseline at that size.

All 8,160 confirmation calls gave the exact answer. Each method ran five times per job in interleaved blocks. The two passes used CPython 3.13.18 and 3.15.3 on one Apple Silicon Mac. Pass two reversed the job and method orders. Each measurement starts with source text, names, initial state and count in memory. A, B and M include reading, constructing, checking and applying the matrix. Imports and answer checks are separate.

## Results by scale

A reads with BH and B with BU. M recovers each matrix by evaluating the statements on zero and on the unit vectors. These three use the same periodic engine. D runs each application’s literal loop. X uses a mathematical shortcut for each familiar calculation. Divide each rival’s sum of medians by the sum for A. A ratio above one favors A. Each row compares 24 jobs.

| Pass | Set | Scale | Rival | A total ms | Rival total ms | Ratio | A wins | Ties | Losses | Min | Max |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Reserved | Short | D | 0.6893 | 0.0391 | 0.057× | 0 | 0 | 24 | 0.026× | 0.107× |
| 1 | Reserved | Short | M | 0.6893 | 1.8135 | 2.631× | 24 | 0 | 0 | 1.881× | 3.277× |
| 1 | Reserved | Short | B | 0.6893 | 0.6833 | 0.991× | 8 | 1 | 15 | 0.923× | 1.077× |
| 1 | Reserved | Middle | D | 1.0880 | 8.3083 | 7.636× | 24 | 0 | 0 | 1.603× | 29.343× |
| 1 | Reserved | Middle | M | 1.0880 | 2.2082 | 2.030× | 24 | 0 | 0 | 1.233× | 3.528× |
| 1 | Reserved | Middle | B | 1.0880 | 1.0851 | 0.997× | 10 | 0 | 14 | 0.885× | 1.049× |
| 1 | Reserved | Large | D | 1.4582 | 441.0328 | 302.458× | 24 | 0 | 0 | 56.698× | 1,227.966× |
| 1 | Reserved | Large | M | 1.4582 | 2.8977 | 1.987× | 24 | 0 | 0 | 1.139× | 4.287× |
| 1 | Reserved | Large | B | 1.4582 | 1.5057 | 1.033× | 13 | 0 | 11 | 0.682× | 1.999× |
| 1 | Reserved | Long | M | 2.4296 | 3.5323 | 1.454× | 24 | 0 | 0 | 1.083× | 3.384× |
| 1 | Reserved | Long | B | 2.4296 | 2.4252 | 0.998× | 10 | 0 | 14 | 0.927× | 1.160× |
| 1 | Familiar | Short | D | 0.5808 | 0.0333 | 0.057× | 0 | 0 | 24 | 0.019× | 0.132× |
| 1 | Familiar | Short | M | 0.5808 | 1.6018 | 2.758× | 24 | 0 | 0 | 1.949× | 3.651× |
| 1 | Familiar | Short | B | 0.5808 | 0.5652 | 0.973× | 7 | 0 | 17 | 0.872× | 1.095× |
| 1 | Familiar | Short | X | 0.5808 | 0.0180 | 0.031× | 0 | 0 | 24 | 0.015× | 0.058× |
| 1 | Familiar | Middle | D | 0.9572 | 7.5913 | 7.931× | 24 | 0 | 0 | 1.949× | 30.521× |
| 1 | Familiar | Middle | M | 0.9572 | 1.9466 | 2.034× | 24 | 0 | 0 | 1.257× | 3.567× |
| 1 | Familiar | Middle | B | 0.9572 | 0.9563 | 0.999× | 13 | 0 | 11 | 0.881× | 1.281× |
| 1 | Familiar | Middle | X | 0.9572 | 0.0199 | 0.021× | 0 | 0 | 24 | 0.006× | 0.058× |
| 1 | Familiar | Large | D | 1.2505 | 401.3537 | 320.965× | 24 | 0 | 0 | 78.045× | 996.566× |
| 1 | Familiar | Large | M | 1.2505 | 2.4620 | 1.969× | 24 | 0 | 0 | 1.220× | 3.448× |
| 1 | Familiar | Large | B | 1.2505 | 1.2927 | 1.034× | 12 | 0 | 12 | 0.536× | 1.766× |
| 1 | Familiar | Large | X | 1.2505 | 0.0265 | 0.021× | 0 | 0 | 24 | 0.006× | 0.073× |
| 1 | Familiar | Long | M | 2.2680 | 3.3098 | 1.459× | 24 | 0 | 0 | 1.092× | 3.858× |
| 1 | Familiar | Long | B | 2.2680 | 2.2663 | 0.999× | 10 | 0 | 14 | 0.776× | 1.109× |
| 1 | Familiar | Long | X | 2.2680 | 0.0252 | 0.011× | 0 | 0 | 24 | 0.003× | 0.065× |
| 2 | Reserved | Short | D | 0.6051 | 0.0295 | 0.049× | 0 | 0 | 24 | 0.022× | 0.085× |
| 2 | Reserved | Short | M | 0.6051 | 1.7075 | 2.822× | 24 | 0 | 0 | 2.100× | 3.533× |
| 2 | Reserved | Short | B | 0.6051 | 0.5970 | 0.987× | 7 | 0 | 17 | 0.896× | 1.092× |
| 2 | Reserved | Middle | D | 0.9571 | 6.3236 | 6.607× | 24 | 0 | 0 | 1.083× | 25.371× |
| 2 | Reserved | Middle | M | 0.9571 | 2.0887 | 2.182× | 24 | 0 | 0 | 1.327× | 3.636× |
| 2 | Reserved | Middle | B | 0.9571 | 0.9590 | 1.002× | 11 | 0 | 13 | 0.896× | 1.129× |
| 2 | Reserved | Large | D | 1.2020 | 369.8335 | 307.671× | 24 | 0 | 0 | 48.624× | 1,898.863× |
| 2 | Reserved | Large | M | 1.2020 | 2.4549 | 2.042× | 24 | 0 | 0 | 1.209× | 3.932× |
| 2 | Reserved | Large | B | 1.2020 | 1.2118 | 1.008× | 11 | 0 | 13 | 0.911× | 1.580× |
| 2 | Reserved | Long | M | 2.3879 | 3.5137 | 1.471× | 24 | 0 | 0 | 1.065× | 3.672× |
| 2 | Reserved | Long | B | 2.3879 | 2.4016 | 1.006× | 12 | 0 | 12 | 0.893× | 1.057× |
| 2 | Familiar | Short | D | 0.5157 | 0.0251 | 0.049× | 0 | 0 | 24 | 0.020× | 0.079× |
| 2 | Familiar | Short | M | 0.5157 | 1.5167 | 2.941× | 24 | 0 | 0 | 2.084× | 3.917× |
| 2 | Familiar | Short | B | 0.5157 | 0.5131 | 0.995× | 11 | 0 | 13 | 0.902× | 1.104× |
| 2 | Familiar | Short | X | 0.5157 | 0.0147 | 0.029× | 0 | 0 | 24 | 0.017× | 0.040× |
| 2 | Familiar | Middle | D | 0.8590 | 5.8325 | 6.790× | 24 | 0 | 0 | 1.423× | 34.033× |
| 2 | Familiar | Middle | M | 0.8590 | 1.8686 | 2.175× | 24 | 0 | 0 | 1.310× | 3.858× |
| 2 | Familiar | Middle | B | 0.8590 | 0.8685 | 1.011× | 14 | 0 | 10 | 0.907× | 1.358× |
| 2 | Familiar | Middle | X | 0.8590 | 0.0176 | 0.021× | 0 | 0 | 24 | 0.006× | 0.057× |
| 2 | Familiar | Large | D | 1.0766 | 357.3119 | 331.894× | 24 | 0 | 0 | 79.906× | 1,762.477× |
| 2 | Familiar | Large | M | 1.0766 | 2.3487 | 2.182× | 24 | 0 | 0 | 1.245× | 4.753× |
| 2 | Familiar | Large | B | 1.0766 | 1.1220 | 1.042× | 14 | 1 | 9 | 0.767× | 1.951× |
| 2 | Familiar | Large | X | 1.0766 | 0.0261 | 0.024× | 0 | 0 | 24 | 0.006× | 0.069× |
| 2 | Familiar | Long | M | 2.2092 | 3.2162 | 1.456× | 24 | 0 | 0 | 1.062× | 3.746× |
| 2 | Familiar | Long | B | 2.2092 | 2.1960 | 0.994× | 11 | 0 | 13 | 0.912× | 1.159× |
| 2 | Familiar | Long | X | 2.2092 | 0.0243 | 0.011× | 0 | 0 | 24 | 0.002× | 0.074× |

## The twofold rule

Require a ratio of at least two in each pass and no loss above 10% within the given group. The same rule applies to every rival. Each column reports whether A met that rule.

| Set | Scale | D | M | B | X |
| --- | --- | --- | --- | --- | --- |
| Reserved | Short | No | Yes | No | — |
| Reserved | Middle | Yes | Yes | No | — |
| Reserved | Large | Yes | No | No | — |
| Reserved | Long | — | No | No | — |
| Familiar | Short | No | Yes | No | No |
| Familiar | Middle | Yes | Yes | No | No |
| Familiar | Large | Yes | No | No | No |
| Familiar | Long | — | No | No | No |

## Development totals in milliseconds

The selection used three blocks of all 24 candidates on familiar applications and generated statements. Development calls are separate from the comparison above. Each reader sees the same 24 application programs and 72 generated bodies.

| Rank | Method | Total | Applications | Generated |
| ---: | --- | ---: | ---: | ---: |
| 1 | [BH](readers/BH/README.md) | 0.9561 | 0.2122 | 0.7440 |
| 2 | [BU](readers/BU/README.md) | 0.9653 | 0.1951 | 0.7703 |
| 3 | [BP](readers/BP/README.md) | 0.9723 | 0.2003 | 0.7720 |
| 4 | [R](readers/R/README.md) | 0.9951 | 0.2184 | 0.7767 |
| 5 | [BQ](readers/BQ/README.md) | 1.0277 | 0.2261 | 0.8017 |
| 6 | [BY](readers/BY/README.md) | 1.0378 | 0.2218 | 0.8160 |
| 7 | [AN](readers/AN/README.md) | 1.0380 | 0.2086 | 0.8293 |
| 8 | [CR](readers/CR/README.md) | 1.0426 | 0.2180 | 0.8246 |
| 9 | [BD](readers/BD/README.md) | 1.0593 | 0.2257 | 0.8336 |
| 10 | [BO](readers/BO/README.md) | 1.0651 | 0.2247 | 0.8404 |
| 11 | [CI](readers/CI/README.md) | 1.1215 | 0.2568 | 0.8648 |
| 12 | [CO](readers/CO/README.md) | 1.1294 | 0.2673 | 0.8621 |
| 13 | [AY](readers/AY/README.md) | 1.1316 | 0.2463 | 0.8853 |
| 14 | [AE](readers/AE/README.md) | 1.1472 | 0.2390 | 0.9082 |
| 15 | [BW](readers/BW/README.md) | 1.1859 | 0.2710 | 0.9149 |
| 16 | [AA](readers/AA/README.md) | 1.2114 | 0.2949 | 0.9165 |
| 17 | [BJ](readers/BJ/README.md) | 1.2328 | 0.2579 | 0.9750 |
| 18 | [AS](readers/AS/README.md) | 1.2366 | 0.2810 | 0.9556 |
| 19 | [CJ](readers/CJ/README.md) | 1.2820 | 0.2558 | 1.0263 |
| 20 | [G](readers/G/README.md) | 1.3549 | 0.2807 | 1.0743 |
| 21 | [D](readers/D/README.md) | 1.4162 | 0.3103 | 1.1059 |
| 22 | [V](readers/V/README.md) | 1.4182 | 0.2971 | 1.1210 |
| 23 | [AM](readers/AM/README.md) | 1.6918 | 0.3800 | 1.3118 |
| 24 | [BT](readers/BT/README.md) | 3.1910 | 0.6763 | 2.5147 |

## Pass 1 medians in microseconds

Body gives the number of lines and bytes in the input program. The application links explain the calculation. Specialist times link to the specialized method.

| Set | Example | Scale | Body | Fields | A | B | D | M | X |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Familiar | [D](applications/D/README.md) | Short | 4 / 158 | 8 | 30.042 | 28.833 | 1.250 | 76.625 | [0.792](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Short | 2 / 73 | 8 | 27.500 | 29.542 | 1.584 | 72.958 | [0.917](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Short | 5 / 154 | 7 | 50.042 | 45.709 | 2.042 | 106.084 | [1.625](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Short | 5 / 174 | 7 | 20.125 | 18.834 | 1.250 | 64.750 | [0.958](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Short | 3 / 117 | 6 | 24.167 | 21.084 | 1.500 | 81.875 | [0.583](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Short | 4 / 179 | 8 | 22.792 | 22.042 | 1.125 | 70.167 | [0.708](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Short | 5 / 119 | 6 | 28.709 | 27.709 | 0.542 | 65.292 | [0.542](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Short | 3 / 96 | 4 | 13.500 | 11.958 | 0.916 | 42.375 | [0.500](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Short | 3 / 169 | 7 | 28.250 | 29.208 | 2.000 | 80.167 | [0.417](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Short | 3 / 85 | 5 | 14.875 | 15.750 | 0.958 | 44.625 | [0.500](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Short | 4 / 150 | 6 | 22.959 | 20.833 | 1.542 | 59.959 | [0.875](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Short | 4 / 93 | 6 | 30.042 | 29.459 | 0.792 | 62.958 | [0.625](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Short | 3 / 148 | 8 | 32.125 | 29.916 | 2.458 | 91.625 | [1.417](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Short | 4 / 210 | 8 | 26.375 | 25.166 | 1.584 | 82.459 | [0.667](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Short | 4 / 150 | 5 | 18.708 | 19.542 | 1.375 | 64.292 | [0.625](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Short | 2 / 77 | 4 | 10.584 | 10.541 | 0.583 | 31.083 | [0.417](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Short | 2 / 117 | 4 | 15.833 | 17.333 | 2.084 | 52.583 | [0.916](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Short | 3 / 140 | 6 | 14.834 | 15.167 | 0.792 | 54.166 | [0.417](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Short | 6 / 149 | 7 | 29.166 | 28.750 | 2.042 | 84.667 | [1.000](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Short | 4 / 125 | 5 | 22.500 | 21.417 | 1.750 | 62.458 | [0.833](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Short | 4 / 114 | 7 | 43.334 | 44.167 | 1.625 | 84.459 | [0.875](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Short | 3 / 81 | 4 | 11.417 | 11.125 | 0.709 | 33.167 | [0.417](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Short | 5 / 172 | 7 | 18.208 | 17.125 | 1.375 | 59.041 | [0.625](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Short | 4 / 145 | 8 | 24.709 | 24.000 | 1.417 | 74.000 | [0.791](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Middle | 4 / 158 | 8 | 28.750 | 29.167 | 255.083 | 75.291 | [1.042](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Middle | 2 / 73 | 8 | 25.458 | 28.042 | 367.083 | 69.625 | [1.083](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Middle | 5 / 154 | 7 | 174.167 | 169.667 | 339.458 | 218.958 | [1.500](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Middle | 5 / 174 | 7 | 19.916 | 19.917 | 305.208 | 65.458 | [0.708](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Middle | 3 / 117 | 6 | 17.750 | 19.500 | 330.750 | 52.583 | [0.708](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Middle | 4 / 179 | 8 | 24.000 | 23.208 | 238.417 | 74.291 | [0.875](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Middle | 5 / 119 | 6 | 110.750 | 108.958 | 243.959 | 145.916 | [0.959](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Middle | 3 / 96 | 4 | 12.916 | 11.375 | 184.791 | 41.667 | [0.542](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Middle | 3 / 169 | 7 | 28.792 | 30.042 | 530.834 | 80.250 | [0.500](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Middle | 3 / 85 | 5 | 15.250 | 15.750 | 173.375 | 46.750 | [0.583](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Middle | 4 / 150 | 6 | 23.292 | 23.916 | 202.834 | 62.084 | [0.792](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Middle | 4 / 93 | 6 | 104.458 | 102.541 | 242.500 | 139.125 | [0.833](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Middle | 3 / 148 | 8 | 29.083 | 29.166 | 451.084 | 75.167 | [1.458](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Middle | 4 / 210 | 8 | 25.375 | 25.292 | 394.916 | 84.167 | [0.833](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Middle | 4 / 150 | 5 | 16.375 | 16.708 | 301.417 | 55.541 | [0.542](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Middle | 2 / 77 | 4 | 12.583 | 16.125 | 109.083 | 38.459 | [0.625](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Middle | 2 / 117 | 4 | 18.000 | 19.292 | 549.375 | 56.375 | [1.042](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Middle | 3 / 140 | 6 | 16.833 | 16.875 | 322.792 | 60.042 | [0.625](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Middle | 6 / 149 | 7 | 27.250 | 27.542 | 473.666 | 79.125 | [0.958](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Middle | 4 / 125 | 5 | 21.875 | 21.833 | 415.583 | 60.250 | [0.875](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Middle | 4 / 114 | 7 | 147.083 | 146.167 | 402.875 | 189.875 | [0.917](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Middle | 3 / 81 | 4 | 12.625 | 11.875 | 143.667 | 39.375 | [0.416](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Middle | 5 / 172 | 7 | 18.417 | 17.167 | 266.167 | 58.000 | [0.625](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Middle | 4 / 145 | 8 | 26.167 | 26.125 | 346.375 | 78.250 | [0.833](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Large | 4 / 158 | 8 | 39.500 | 69.750 | 13608.417 | 125.792 | [1.750](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Large | 2 / 73 | 8 | 39.541 | 69.250 | 20290.125 | 95.042 | [1.583](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Large | 5 / 154 | 7 | 225.125 | 231.167 | 17569.792 | 293.333 | [2.542](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Large | 5 / 174 | 7 | 20.875 | 19.709 | 15091.333 | 64.708 | [0.708](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Large | 3 / 117 | 6 | 18.458 | 19.667 | 18091.084 | 54.292 | [0.625](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Large | 4 / 179 | 8 | 24.209 | 27.125 | 11351.208 | 78.709 | [0.917](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Large | 5 / 119 | 6 | 153.500 | 151.792 | 12456.125 | 187.333 | [1.208](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Large | 3 / 96 | 4 | 20.583 | 15.792 | 9234.125 | 50.958 | [0.791](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Large | 3 / 169 | 7 | 37.792 | 49.208 | 26621.833 | 111.958 | [0.917](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Large | 3 / 85 | 5 | 18.209 | 20.916 | 8898.750 | 56.750 | [1.041](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Large | 4 / 150 | 6 | 27.291 | 26.250 | 10279.333 | 86.458 | [0.917](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Large | 4 / 93 | 6 | 131.167 | 131.666 | 14049.792 | 168.208 | [1.000](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Large | 3 / 148 | 8 | 52.000 | 38.375 | 31992.333 | 127.583 | [1.916](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Large | 4 / 210 | 8 | 25.875 | 24.292 | 17065.375 | 80.292 | [0.833](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Large | 4 / 150 | 5 | 17.833 | 18.375 | 14348.125 | 56.625 | [0.625](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Large | 2 / 77 | 4 | 12.583 | 13.166 | 5803.834 | 34.375 | [0.917](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Large | 2 / 117 | 4 | 35.417 | 31.583 | 29485.875 | 111.459 | [1.250](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Large | 3 / 140 | 6 | 34.875 | 18.708 | 15188.000 | 67.125 | [1.042](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Large | 6 / 149 | 7 | 30.792 | 28.250 | 24878.208 | 103.541 | [1.083](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Large | 4 / 125 | 5 | 25.917 | 25.417 | 25828.000 | 62.875 | [1.083](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Large | 4 / 114 | 7 | 193.875 | 202.000 | 20715.875 | 262.375 | [1.125](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Large | 3 / 81 | 4 | 11.792 | 12.459 | 6803.167 | 35.958 | [0.375](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Large | 5 / 172 | 7 | 19.042 | 18.375 | 13773.083 | 65.666 | [0.916](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Large | 4 / 145 | 8 | 34.208 | 29.375 | 17929.958 | 80.625 | [1.292](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Long | 4 / 158 | 8 | 31.000 | 29.375 | — | 79.500 | [1.333](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Long | 2 / 73 | 8 | 27.750 | 28.875 | — | 76.042 | [1.500](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Long | 5 / 154 | 7 | 533.250 | 531.083 | — | 585.167 | [1.791](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Long | 5 / 174 | 7 | 19.458 | 19.375 | — | 63.791 | [0.875](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Long | 3 / 117 | 6 | 17.208 | 19.083 | — | 52.708 | [0.750](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Long | 4 / 179 | 8 | 25.500 | 22.875 | — | 74.750 | [1.333](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Long | 5 / 119 | 6 | 426.750 | 428.334 | — | 466.000 | [1.166](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Long | 3 / 96 | 4 | 14.542 | 13.084 | — | 42.125 | [0.667](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Long | 3 / 169 | 7 | 29.833 | 28.958 | — | 82.125 | [0.542](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Long | 3 / 85 | 5 | 15.333 | 16.167 | — | 47.917 | [0.667](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Long | 4 / 150 | 6 | 21.709 | 20.750 | — | 60.125 | [1.000](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Long | 4 / 93 | 6 | 354.792 | 360.250 | — | 391.834 | [0.958](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Long | 3 / 148 | 8 | 27.084 | 26.667 | — | 70.875 | [1.750](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Long | 4 / 210 | 8 | 27.791 | 28.333 | — | 107.208 | [1.209](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Long | 4 / 150 | 5 | 18.125 | 18.042 | — | 57.792 | [0.792](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Long | 2 / 77 | 4 | 20.625 | 16.000 | — | 63.375 | [0.791](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Long | 2 / 117 | 4 | 17.375 | 19.166 | — | 53.917 | [1.125](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Long | 3 / 140 | 6 | 15.750 | 16.458 | — | 54.708 | [0.708](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Long | 6 / 149 | 7 | 29.334 | 27.208 | — | 77.625 | [1.334](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Long | 4 / 125 | 5 | 21.291 | 22.334 | — | 60.875 | [1.208](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Long | 4 / 114 | 7 | 520.625 | 523.541 | — | 579.375 | [1.375](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Long | 3 / 81 | 4 | 11.208 | 10.667 | — | 32.875 | [0.500](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Long | 5 / 172 | 7 | 17.792 | 16.208 | — | 57.042 | [0.875](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Long | 4 / 145 | 8 | 23.916 | 23.458 | — | 72.042 | [0.959](specialists/CR/README.md) |
| Reserved | [D](new/D/README.md) | Short | 5 / 147 | 8 | 23.166 | 24.208 | 1.459 | 67.417 | — |
| Reserved | [G](new/G/README.md) | Short | 3 / 98 | 6 | 16.709 | 15.708 | 1.375 | 50.834 | — |
| Reserved | [R](new/R/README.md) | Short | 4 / 161 | 8 | 28.333 | 27.459 | 1.750 | 77.250 | — |
| Reserved | [V](new/V/README.md) | Short | 3 / 236 | 8 | 28.958 | 27.750 | 1.375 | 85.042 | — |
| Reserved | [AA](new/AA/README.md) | Short | 3 / 98 | 5 | 20.916 | 20.542 | 1.750 | 57.417 | — |
| Reserved | [AE](new/AE/README.md) | Short | 5 / 138 | 8 | 26.875 | 27.125 | 1.959 | 76.917 | — |
| Reserved | [AM](new/AM/README.md) | Short | 6 / 133 | 8 | 25.375 | 24.250 | 1.334 | 78.000 | — |
| Reserved | [AN](new/AN/README.md) | Short | 7 / 133 | 5 | 19.750 | 19.042 | 2.042 | 64.250 | — |
| Reserved | [AS](new/AS/README.md) | Short | 3 / 86 | 5 | 18.667 | 18.167 | 1.083 | 47.459 | — |
| Reserved | [AY](new/AY/README.md) | Short | 4 / 139 | 7 | 27.125 | 27.125 | 1.541 | 71.375 | — |
| Reserved | [BD](new/BD/README.md) | Short | 2 / 115 | 8 | 19.541 | 19.250 | 1.625 | 64.042 | — |
| Reserved | [BH](new/BH/README.md) | Short | 3 / 264 | 8 | 50.042 | 53.917 | 1.291 | 117.542 | — |
| Reserved | [BJ](new/BJ/README.md) | Short | 4 / 127 | 6 | 21.042 | 21.167 | 0.959 | 58.958 | — |
| Reserved | [BO](new/BO/README.md) | Short | 5 / 140 | 7 | 24.208 | 22.625 | 1.333 | 66.166 | — |
| Reserved | [BP](new/BP/README.md) | Short | 5 / 200 | 8 | 36.083 | 35.167 | 2.000 | 91.500 | — |
| Reserved | [BQ](new/BQ/README.md) | Short | 4 / 71 | 6 | 17.125 | 17.250 | 1.834 | 50.333 | — |
| Reserved | [BT](new/BT/README.md) | Short | 5 / 235 | 8 | 58.042 | 59.541 | 2.958 | 131.750 | — |
| Reserved | [BU](new/BU/README.md) | Short | 4 / 117 | 8 | 30.292 | 29.458 | 1.167 | 73.375 | — |
| Reserved | [BW](new/BW/README.md) | Short | 2 / 147 | 8 | 30.334 | 30.750 | 2.041 | 84.000 | — |
| Reserved | [BY](new/BY/README.md) | Short | 6 / 156 | 7 | 27.750 | 25.625 | 2.166 | 79.333 | — |
| Reserved | [CI](new/CI/README.md) | Short | 5 / 135 | 8 | 47.750 | 46.667 | 1.584 | 89.834 | — |
| Reserved | [CJ](new/CJ/README.md) | Short | 4 / 174 | 8 | 32.458 | 31.875 | 1.834 | 83.833 | — |
| Reserved | [CO](new/CO/README.md) | Short | 2 / 109 | 8 | 30.667 | 30.042 | 0.833 | 70.084 | — |
| Reserved | [CR](new/CR/README.md) | Short | 4 / 148 | 7 | 28.084 | 28.542 | 1.792 | 76.834 | — |
| Reserved | [D](new/D/README.md) | Middle | 5 / 147 | 8 | 22.375 | 21.041 | 334.833 | 63.375 | — |
| Reserved | [G](new/G/README.md) | Middle | 3 / 98 | 6 | 16.083 | 16.375 | 245.250 | 50.250 | — |
| Reserved | [R](new/R/README.md) | Middle | 4 / 161 | 8 | 28.083 | 26.541 | 366.834 | 78.916 | — |
| Reserved | [V](new/V/README.md) | Middle | 3 / 236 | 8 | 28.167 | 27.875 | 273.250 | 80.166 | — |
| Reserved | [AA](new/AA/README.md) | Middle | 3 / 98 | 5 | 20.250 | 21.250 | 276.333 | 58.833 | — |
| Reserved | [AE](new/AE/README.md) | Middle | 5 / 138 | 8 | 34.875 | 36.375 | 456.417 | 94.667 | — |
| Reserved | [AM](new/AM/README.md) | Middle | 6 / 133 | 8 | 23.333 | 23.041 | 286.791 | 69.250 | — |
| Reserved | [AN](new/AN/README.md) | Middle | 7 / 133 | 5 | 18.292 | 18.584 | 536.750 | 64.541 | — |
| Reserved | [AS](new/AS/README.md) | Middle | 3 / 86 | 5 | 19.167 | 18.375 | 205.750 | 46.083 | — |
| Reserved | [AY](new/AY/README.md) | Middle | 4 / 139 | 7 | 27.375 | 28.458 | 276.166 | 73.334 | — |
| Reserved | [BD](new/BD/README.md) | Middle | 2 / 115 | 8 | 20.000 | 18.792 | 358.167 | 58.166 | — |
| Reserved | [BH](new/BH/README.md) | Middle | 3 / 264 | 8 | 151.833 | 154.041 | 243.917 | 209.042 | — |
| Reserved | [BJ](new/BJ/README.md) | Middle | 4 / 127 | 6 | 21.917 | 22.583 | 200.166 | 60.583 | — |
| Reserved | [BO](new/BO/README.md) | Middle | 5 / 140 | 7 | 24.584 | 21.750 | 246.375 | 64.667 | — |
| Reserved | [BP](new/BP/README.md) | Middle | 5 / 200 | 8 | 37.875 | 34.917 | 494.250 | 93.375 | — |
| Reserved | [BQ](new/BQ/README.md) | Middle | 4 / 71 | 6 | 16.542 | 16.291 | 409.875 | 47.666 | — |
| Reserved | [BT](new/BT/README.md) | Middle | 5 / 235 | 8 | 211.792 | 212.042 | 615.708 | 274.875 | — |
| Reserved | [BU](new/BU/README.md) | Middle | 4 / 117 | 8 | 30.459 | 30.208 | 261.209 | 74.459 | — |
| Reserved | [BW](new/BW/README.md) | Middle | 2 / 147 | 8 | 34.333 | 33.208 | 523.000 | 89.417 | — |
| Reserved | [BY](new/BY/README.md) | Middle | 6 / 156 | 7 | 30.833 | 30.250 | 521.042 | 101.125 | — |
| Reserved | [CI](new/CI/README.md) | Middle | 5 / 135 | 8 | 175.250 | 179.750 | 280.959 | 216.167 | — |
| Reserved | [CJ](new/CJ/README.md) | Middle | 4 / 174 | 8 | 33.042 | 33.542 | 318.875 | 86.000 | — |
| Reserved | [CO](new/CO/README.md) | Middle | 2 / 109 | 8 | 33.167 | 31.833 | 208.250 | 76.250 | — |
| Reserved | [CR](new/CR/README.md) | Middle | 4 / 148 | 7 | 28.375 | 28.000 | 368.084 | 76.958 | — |
| Reserved | [D](new/D/README.md) | Large | 5 / 147 | 8 | 25.291 | 27.458 | 18913.458 | 83.625 | — |
| Reserved | [G](new/G/README.md) | Large | 3 / 98 | 6 | 19.708 | 20.750 | 11984.667 | 54.083 | — |
| Reserved | [R](new/R/README.md) | Large | 4 / 161 | 8 | 38.250 | 39.291 | 18685.000 | 130.625 | — |
| Reserved | [V](new/V/README.md) | Large | 3 / 236 | 8 | 39.500 | 44.416 | 14023.542 | 134.750 | — |
| Reserved | [AA](new/AA/README.md) | Large | 3 / 98 | 5 | 23.458 | 25.375 | 13182.291 | 75.792 | — |
| Reserved | [AE](new/AE/README.md) | Large | 5 / 138 | 8 | 29.959 | 33.375 | 23010.084 | 83.916 | — |
| Reserved | [AM](new/AM/README.md) | Large | 6 / 133 | 8 | 23.083 | 22.625 | 15270.625 | 71.625 | — |
| Reserved | [AN](new/AN/README.md) | Large | 7 / 133 | 5 | 25.375 | 42.250 | 31159.625 | 108.791 | — |
| Reserved | [AS](new/AS/README.md) | Large | 3 / 86 | 5 | 21.833 | 19.709 | 10238.375 | 50.791 | — |
| Reserved | [AY](new/AY/README.md) | Large | 4 / 139 | 7 | 33.833 | 30.667 | 15590.458 | 82.083 | — |
| Reserved | [BD](new/BD/README.md) | Large | 2 / 115 | 8 | 21.500 | 23.625 | 18599.792 | 77.125 | — |
| Reserved | [BH](new/BH/README.md) | Large | 3 / 264 | 8 | 196.875 | 195.208 | 11880.666 | 266.083 | — |
| Reserved | [BJ](new/BJ/README.md) | Large | 4 / 127 | 6 | 35.291 | 70.542 | 14586.709 | 120.583 | — |
| Reserved | [BO](new/BO/README.md) | Large | 5 / 140 | 7 | 29.667 | 25.834 | 11203.375 | 88.500 | — |
| Reserved | [BP](new/BP/README.md) | Large | 5 / 200 | 8 | 52.167 | 49.292 | 27115.625 | 131.750 | — |
| Reserved | [BQ](new/BQ/README.md) | Large | 4 / 71 | 6 | 18.416 | 18.125 | 21404.417 | 51.417 | — |
| Reserved | [BT](new/BT/README.md) | Large | 5 / 235 | 8 | 285.458 | 284.875 | 33898.416 | 348.833 | — |
| Reserved | [BU](new/BU/README.md) | Large | 4 / 117 | 8 | 29.333 | 28.750 | 14162.667 | 70.875 | — |
| Reserved | [BW](new/BW/README.md) | Large | 2 / 147 | 8 | 33.833 | 34.792 | 24754.583 | 88.042 | — |
| Reserved | [BY](new/BY/README.md) | Large | 6 / 156 | 7 | 41.625 | 33.083 | 29627.375 | 124.333 | — |
| Reserved | [CI](new/CI/README.md) | Large | 5 / 135 | 8 | 306.084 | 322.208 | 17354.500 | 348.750 | — |
| Reserved | [CJ](new/CJ/README.md) | Large | 4 / 174 | 8 | 34.083 | 36.125 | 16100.000 | 89.750 | — |
| Reserved | [CO](new/CO/README.md) | Large | 2 / 109 | 8 | 32.667 | 35.750 | 9947.583 | 85.750 | — |
| Reserved | [CR](new/CR/README.md) | Large | 4 / 148 | 7 | 60.875 | 41.542 | 18338.917 | 129.792 | — |
| Reserved | [D](new/D/README.md) | Long | 5 / 147 | 8 | 23.916 | 23.500 | — | 71.791 | — |
| Reserved | [G](new/G/README.md) | Long | 3 / 98 | 6 | 17.250 | 16.792 | — | 51.458 | — |
| Reserved | [R](new/R/README.md) | Long | 4 / 161 | 8 | 25.417 | 25.750 | — | 71.916 | — |
| Reserved | [V](new/V/README.md) | Long | 3 / 236 | 8 | 27.833 | 25.875 | — | 79.833 | — |
| Reserved | [AA](new/AA/README.md) | Long | 3 / 98 | 5 | 20.042 | 23.250 | — | 64.166 | — |
| Reserved | [AE](new/AE/README.md) | Long | 5 / 138 | 8 | 27.542 | 26.333 | — | 76.500 | — |
| Reserved | [AM](new/AM/README.md) | Long | 6 / 133 | 8 | 22.667 | 22.250 | — | 69.917 | — |
| Reserved | [AN](new/AN/README.md) | Long | 7 / 133 | 5 | 18.000 | 18.542 | — | 60.917 | — |
| Reserved | [AS](new/AS/README.md) | Long | 3 / 86 | 5 | 16.958 | 18.375 | — | 44.583 | — |
| Reserved | [AY](new/AY/README.md) | Long | 4 / 139 | 7 | 26.333 | 26.708 | — | 69.291 | — |
| Reserved | [BD](new/BD/README.md) | Long | 2 / 115 | 8 | 19.541 | 19.625 | — | 60.791 | — |
| Reserved | [BH](new/BH/README.md) | Long | 3 / 264 | 8 | 507.083 | 507.333 | — | 565.375 | — |
| Reserved | [BJ](new/BJ/README.md) | Long | 4 / 127 | 6 | 20.667 | 21.167 | — | 58.084 | — |
| Reserved | [BO](new/BO/README.md) | Long | 5 / 140 | 7 | 23.167 | 23.042 | — | 65.125 | — |
| Reserved | [BP](new/BP/README.md) | Long | 5 / 200 | 8 | 33.666 | 33.459 | — | 85.000 | — |
| Reserved | [BQ](new/BQ/README.md) | Long | 4 / 71 | 6 | 16.500 | 18.125 | — | 50.708 | — |
| Reserved | [BT](new/BT/README.md) | Long | 5 / 235 | 8 | 746.417 | 743.333 | — | 808.584 | — |
| Reserved | [BU](new/BU/README.md) | Long | 4 / 117 | 8 | 28.625 | 27.750 | — | 68.750 | — |
| Reserved | [BW](new/BW/README.md) | Long | 2 / 147 | 8 | 32.750 | 33.125 | — | 89.084 | — |
| Reserved | [BY](new/BY/README.md) | Long | 6 / 156 | 7 | 29.500 | 27.333 | — | 80.250 | — |
| Reserved | [CI](new/CI/README.md) | Long | 5 / 135 | 8 | 654.208 | 654.000 | — | 711.292 | — |
| Reserved | [CJ](new/CJ/README.md) | Long | 4 / 174 | 8 | 33.500 | 32.333 | — | 84.167 | — |
| Reserved | [CO](new/CO/README.md) | Long | 2 / 109 | 8 | 30.709 | 30.375 | — | 71.291 | — |
| Reserved | [CR](new/CR/README.md) | Long | 4 / 148 | 7 | 27.333 | 26.833 | — | 73.417 | — |

## Pass 2 medians in microseconds

Body gives the number of lines and bytes in the input program. The application links explain the calculation. Specialist times link to the specialized method.

| Set | Example | Scale | Body | Fields | A | B | D | M | X |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Familiar | [D](applications/D/README.md) | Short | 4 / 158 | 8 | 26.750 | 25.291 | 1.125 | 75.583 | [0.750](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Short | 2 / 73 | 8 | 26.959 | 29.750 | 1.250 | 80.375 | [0.792](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Short | 5 / 154 | 7 | 40.625 | 37.166 | 1.083 | 84.667 | [1.041](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Short | 5 / 174 | 7 | 18.333 | 17.792 | 1.042 | 67.125 | [0.500](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Short | 3 / 117 | 6 | 17.417 | 18.041 | 1.125 | 56.833 | [0.542](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Short | 4 / 179 | 8 | 25.333 | 23.417 | 0.959 | 79.209 | [0.625](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Short | 5 / 119 | 6 | 26.875 | 25.833 | 0.541 | 61.458 | [0.542](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Short | 3 / 96 | 4 | 11.375 | 10.750 | 0.708 | 38.791 | [0.333](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Short | 3 / 169 | 7 | 25.542 | 26.458 | 1.791 | 78.375 | [0.459](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Short | 3 / 85 | 5 | 14.542 | 15.625 | 0.750 | 47.416 | [0.459](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Short | 4 / 150 | 6 | 20.958 | 19.083 | 0.792 | 59.750 | [0.666](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Short | 4 / 93 | 6 | 28.583 | 27.958 | 0.791 | 63.041 | [0.500](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Short | 3 / 148 | 8 | 22.917 | 24.875 | 1.375 | 69.167 | [0.833](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Short | 4 / 210 | 8 | 21.500 | 21.084 | 1.208 | 75.041 | [0.625](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Short | 4 / 150 | 5 | 15.959 | 15.750 | 0.916 | 55.416 | [0.541](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Short | 2 / 77 | 4 | 10.250 | 9.958 | 0.500 | 30.666 | [0.333](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Short | 2 / 117 | 4 | 15.792 | 16.500 | 1.250 | 54.500 | [0.584](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Short | 3 / 140 | 6 | 13.541 | 14.333 | 0.667 | 53.042 | [0.417](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Short | 6 / 149 | 7 | 28.875 | 27.917 | 1.917 | 83.000 | [0.916](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Short | 4 / 125 | 5 | 19.917 | 20.250 | 1.208 | 58.958 | [0.792](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Short | 4 / 114 | 7 | 36.959 | 38.375 | 1.084 | 81.167 | [0.833](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Short | 3 / 81 | 4 | 10.667 | 9.625 | 0.708 | 35.417 | [0.333](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Short | 5 / 172 | 7 | 15.667 | 15.791 | 1.042 | 56.875 | [0.542](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Short | 4 / 145 | 8 | 20.375 | 21.458 | 1.250 | 70.875 | [0.791](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Middle | 4 / 158 | 8 | 26.792 | 27.959 | 173.041 | 77.792 | [0.833](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Middle | 2 / 73 | 8 | 22.709 | 24.000 | 324.791 | 64.333 | [1.125](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Middle | 5 / 154 | 7 | 138.750 | 139.166 | 248.792 | 181.709 | [1.208](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Middle | 5 / 174 | 7 | 18.625 | 17.375 | 228.542 | 64.458 | [0.667](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Middle | 3 / 117 | 6 | 18.875 | 25.625 | 240.333 | 59.333 | [0.625](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Middle | 4 / 179 | 8 | 22.208 | 20.709 | 149.791 | 73.583 | [0.792](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Middle | 5 / 119 | 6 | 99.542 | 98.958 | 141.666 | 136.167 | [0.791](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Middle | 3 / 96 | 4 | 11.167 | 11.917 | 123.125 | 40.166 | [0.459](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Middle | 3 / 169 | 7 | 27.958 | 27.125 | 390.292 | 82.292 | [0.458](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Middle | 3 / 85 | 5 | 14.375 | 14.625 | 124.084 | 45.209 | [0.541](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Middle | 4 / 150 | 6 | 20.459 | 19.750 | 149.750 | 59.083 | [0.625](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Middle | 4 / 93 | 6 | 96.667 | 95.667 | 167.125 | 133.166 | [0.584](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Middle | 3 / 148 | 8 | 24.834 | 26.125 | 411.500 | 72.666 | [1.208](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Middle | 4 / 210 | 8 | 21.375 | 21.708 | 213.542 | 76.208 | [0.709](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Middle | 4 / 150 | 5 | 16.167 | 15.875 | 199.416 | 54.583 | [0.625](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Middle | 2 / 77 | 4 | 9.666 | 11.500 | 75.833 | 30.250 | [0.375](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Middle | 2 / 117 | 4 | 15.458 | 17.500 | 526.083 | 54.542 | [0.875](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Middle | 3 / 140 | 6 | 14.083 | 15.167 | 209.792 | 54.334 | [0.541](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Middle | 6 / 149 | 7 | 24.750 | 25.750 | 424.792 | 78.750 | [0.833](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Middle | 4 / 125 | 5 | 21.459 | 21.541 | 428.416 | 59.792 | [1.000](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Middle | 4 / 114 | 7 | 143.833 | 142.917 | 312.125 | 198.125 | [0.917](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Middle | 3 / 81 | 4 | 10.792 | 9.792 | 100.541 | 33.625 | [0.417](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Middle | 5 / 172 | 7 | 16.083 | 15.208 | 216.500 | 60.084 | [0.666](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Middle | 4 / 145 | 8 | 22.375 | 22.584 | 252.625 | 78.375 | [0.750](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Large | 4 / 158 | 8 | 27.666 | 26.625 | 8726.000 | 77.250 | [0.917](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Large | 2 / 73 | 8 | 22.542 | 24.750 | 21946.458 | 65.166 | [1.334](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Large | 5 / 154 | 7 | 188.791 | 192.625 | 16850.041 | 234.958 | [1.584](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Large | 5 / 174 | 7 | 26.125 | 25.917 | 14832.250 | 124.167 | [1.792](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Large | 3 / 117 | 6 | 20.833 | 24.291 | 14559.500 | 71.250 | [0.875](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Large | 4 / 179 | 8 | 33.292 | 25.541 | 8022.917 | 101.125 | [1.333](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Large | 5 / 119 | 6 | 139.792 | 140.792 | 11170.208 | 203.458 | [1.333](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Large | 3 / 96 | 4 | 11.833 | 11.833 | 6200.375 | 41.667 | [0.417](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Large | 3 / 169 | 7 | 28.250 | 33.042 | 19477.000 | 92.458 | [0.792](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Large | 3 / 85 | 5 | 14.250 | 15.083 | 6247.625 | 46.125 | [0.500](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Large | 4 / 150 | 6 | 20.875 | 19.125 | 7685.083 | 58.500 | [0.958](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Large | 4 / 93 | 6 | 122.875 | 120.708 | 11196.625 | 161.459 | [0.750](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Large | 3 / 148 | 8 | 25.625 | 25.792 | 30894.833 | 71.750 | [1.542](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Large | 4 / 210 | 8 | 28.792 | 28.417 | 11268.000 | 96.042 | [1.541](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Large | 4 / 150 | 5 | 15.875 | 15.042 | 10197.500 | 56.125 | [0.500](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Large | 2 / 77 | 4 | 10.333 | 10.750 | 3923.208 | 33.334 | [0.417](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Large | 2 / 117 | 4 | 16.333 | 19.375 | 28786.542 | 56.458 | [0.833](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Large | 3 / 140 | 6 | 14.917 | 19.375 | 11031.334 | 59.417 | [0.583](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Large | 6 / 149 | 7 | 33.875 | 66.084 | 25384.125 | 130.833 | [2.000](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Large | 4 / 125 | 5 | 30.792 | 27.208 | 30377.666 | 106.500 | [1.666](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Large | 4 / 114 | 7 | 191.084 | 198.292 | 19883.792 | 277.667 | [1.792](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Large | 3 / 81 | 4 | 10.500 | 10.708 | 5189.416 | 35.083 | [0.416](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Large | 5 / 172 | 7 | 17.083 | 15.500 | 13476.417 | 60.541 | [0.667](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Large | 4 / 145 | 8 | 24.250 | 25.083 | 19985.000 | 87.375 | [1.583](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Long | 4 / 158 | 8 | 26.875 | 27.250 | — | 77.875 | [1.292](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Long | 2 / 73 | 8 | 22.084 | 24.792 | — | 72.333 | [1.584](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Long | 5 / 154 | 7 | 560.333 | 554.292 | — | 605.791 | [1.791](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Long | 5 / 174 | 7 | 17.333 | 17.958 | — | 63.500 | [0.875](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Long | 3 / 117 | 6 | 17.542 | 17.208 | — | 52.084 | [0.709](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Long | 4 / 179 | 8 | 21.584 | 20.750 | — | 76.667 | [0.959](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Long | 5 / 119 | 6 | 414.583 | 413.584 | — | 457.292 | [1.166](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Long | 3 / 96 | 4 | 11.750 | 11.208 | — | 38.375 | [0.625](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Long | 3 / 169 | 7 | 24.875 | 26.500 | — | 78.375 | [0.500](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Long | 3 / 85 | 5 | 14.917 | 14.959 | — | 47.334 | [0.833](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Long | 4 / 150 | 6 | 21.084 | 19.958 | — | 60.791 | [0.958](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Long | 4 / 93 | 6 | 360.542 | 340.458 | — | 382.959 | [1.083](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Long | 3 / 148 | 8 | 25.750 | 29.834 | — | 78.792 | [1.834](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Long | 4 / 210 | 8 | 22.334 | 21.333 | — | 76.583 | [1.208](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Long | 4 / 150 | 5 | 14.875 | 15.500 | — | 55.292 | [0.792](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Long | 2 / 77 | 4 | 10.042 | 9.792 | — | 31.167 | [0.458](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Long | 2 / 117 | 4 | 15.792 | 16.250 | — | 54.375 | [1.166](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Long | 3 / 140 | 6 | 14.459 | 14.458 | — | 54.167 | [0.583](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Long | 6 / 149 | 7 | 25.292 | 24.875 | — | 77.292 | [1.250](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Long | 4 / 125 | 5 | 20.959 | 21.042 | — | 62.000 | [1.250](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Long | 4 / 114 | 7 | 496.917 | 505.666 | — | 547.625 | [1.209](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Long | 3 / 81 | 4 | 11.084 | 10.542 | — | 33.375 | [0.458](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Long | 5 / 172 | 7 | 16.583 | 15.125 | — | 59.583 | [0.750](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Long | 4 / 145 | 8 | 21.584 | 22.667 | — | 72.542 | [0.917](specialists/CR/README.md) |
| Reserved | [D](new/D/README.md) | Short | 5 / 147 | 8 | 19.583 | 19.500 | 1.125 | 60.958 | — |
| Reserved | [G](new/G/README.md) | Short | 3 / 98 | 6 | 15.209 | 15.125 | 1.000 | 48.333 | — |
| Reserved | [R](new/R/README.md) | Short | 4 / 161 | 8 | 22.000 | 21.916 | 1.292 | 72.208 | — |
| Reserved | [V](new/V/README.md) | Short | 3 / 236 | 8 | 24.667 | 24.208 | 1.000 | 77.917 | — |
| Reserved | [AA](new/AA/README.md) | Short | 3 / 98 | 5 | 20.125 | 20.083 | 1.292 | 59.416 | — |
| Reserved | [AE](new/AE/README.md) | Short | 5 / 138 | 8 | 23.625 | 23.875 | 1.458 | 75.083 | — |
| Reserved | [AM](new/AM/README.md) | Short | 6 / 133 | 8 | 21.292 | 19.083 | 1.083 | 68.959 | — |
| Reserved | [AN](new/AN/README.md) | Short | 7 / 133 | 5 | 17.666 | 18.417 | 1.500 | 62.416 | — |
| Reserved | [AS](new/AS/README.md) | Short | 3 / 86 | 5 | 16.708 | 15.791 | 0.709 | 45.000 | — |
| Reserved | [AY](new/AY/README.md) | Short | 4 / 139 | 7 | 24.375 | 23.458 | 0.958 | 69.334 | — |
| Reserved | [BD](new/BD/README.md) | Short | 2 / 115 | 8 | 18.375 | 17.292 | 1.458 | 59.583 | — |
| Reserved | [BH](new/BH/README.md) | Short | 3 / 264 | 8 | 43.750 | 40.667 | 1.042 | 93.125 | — |
| Reserved | [BJ](new/BJ/README.md) | Short | 4 / 127 | 6 | 19.083 | 19.500 | 0.792 | 59.584 | — |
| Reserved | [BO](new/BO/README.md) | Short | 5 / 140 | 7 | 22.458 | 21.750 | 0.959 | 66.209 | — |
| Reserved | [BP](new/BP/README.md) | Short | 5 / 200 | 8 | 29.583 | 28.583 | 1.625 | 84.208 | — |
| Reserved | [BQ](new/BQ/README.md) | Short | 4 / 71 | 6 | 15.291 | 16.334 | 1.000 | 47.625 | — |
| Reserved | [BT](new/BT/README.md) | Short | 5 / 235 | 8 | 46.875 | 51.209 | 1.792 | 113.250 | — |
| Reserved | [BU](new/BU/README.md) | Short | 4 / 117 | 8 | 26.750 | 25.750 | 1.292 | 70.208 | — |
| Reserved | [BW](new/BW/README.md) | Short | 2 / 147 | 8 | 27.583 | 28.625 | 1.625 | 85.875 | — |
| Reserved | [BY](new/BY/README.md) | Short | 6 / 156 | 7 | 24.084 | 23.000 | 1.417 | 76.875 | — |
| Reserved | [CI](new/CI/README.md) | Short | 5 / 135 | 8 | 40.250 | 41.084 | 0.875 | 84.542 | — |
| Reserved | [CJ](new/CJ/README.md) | Short | 4 / 174 | 8 | 31.375 | 30.083 | 1.291 | 85.833 | — |
| Reserved | [CO](new/CO/README.md) | Short | 2 / 109 | 8 | 29.042 | 27.584 | 0.833 | 67.208 | — |
| Reserved | [CR](new/CR/README.md) | Short | 4 / 148 | 7 | 25.375 | 24.041 | 2.042 | 73.708 | — |
| Reserved | [D](new/D/README.md) | Middle | 5 / 147 | 8 | 19.458 | 19.625 | 242.458 | 67.041 | — |
| Reserved | [G](new/G/README.md) | Middle | 3 / 98 | 6 | 15.291 | 15.250 | 183.584 | 48.750 | — |
| Reserved | [R](new/R/README.md) | Middle | 4 / 161 | 8 | 22.291 | 21.542 | 251.250 | 71.458 | — |
| Reserved | [V](new/V/README.md) | Middle | 3 / 236 | 8 | 24.625 | 24.667 | 246.792 | 79.166 | — |
| Reserved | [AA](new/AA/README.md) | Middle | 3 / 98 | 5 | 18.833 | 19.875 | 193.417 | 59.792 | — |
| Reserved | [AE](new/AE/README.md) | Middle | 5 / 138 | 8 | 25.541 | 26.167 | 292.750 | 78.667 | — |
| Reserved | [AM](new/AM/README.md) | Middle | 6 / 133 | 8 | 20.833 | 20.417 | 172.375 | 67.917 | — |
| Reserved | [AN](new/AN/README.md) | Middle | 7 / 133 | 5 | 16.584 | 16.958 | 420.750 | 60.292 | — |
| Reserved | [AS](new/AS/README.md) | Middle | 3 / 86 | 5 | 16.208 | 16.833 | 102.750 | 45.709 | — |
| Reserved | [AY](new/AY/README.md) | Middle | 4 / 139 | 7 | 25.125 | 25.041 | 156.792 | 69.709 | — |
| Reserved | [BD](new/BD/README.md) | Middle | 2 / 115 | 8 | 18.750 | 18.667 | 297.166 | 60.167 | — |
| Reserved | [BH](new/BH/README.md) | Middle | 3 / 264 | 8 | 135.792 | 133.541 | 227.500 | 189.625 | — |
| Reserved | [BJ](new/BJ/README.md) | Middle | 4 / 127 | 6 | 19.792 | 19.750 | 151.083 | 61.125 | — |
| Reserved | [BO](new/BO/README.md) | Middle | 5 / 140 | 7 | 21.500 | 20.167 | 160.000 | 65.333 | — |
| Reserved | [BP](new/BP/README.md) | Middle | 5 / 200 | 8 | 30.583 | 30.542 | 411.833 | 86.208 | — |
| Reserved | [BQ](new/BQ/README.md) | Middle | 4 / 71 | 6 | 14.916 | 16.834 | 271.167 | 49.625 | — |
| Reserved | [BT](new/BT/README.md) | Middle | 5 / 235 | 8 | 188.417 | 189.916 | 607.750 | 256.709 | — |
| Reserved | [BU](new/BU/README.md) | Middle | 4 / 117 | 8 | 26.375 | 25.583 | 247.000 | 70.709 | — |
| Reserved | [BW](new/BW/README.md) | Middle | 2 / 147 | 8 | 27.917 | 28.000 | 337.625 | 82.708 | — |
| Reserved | [BY](new/BY/README.md) | Middle | 6 / 156 | 7 | 26.416 | 23.667 | 412.125 | 79.667 | — |
| Reserved | [CI](new/CI/README.md) | Middle | 5 / 135 | 8 | 155.875 | 160.583 | 168.875 | 206.833 | — |
| Reserved | [CJ](new/CJ/README.md) | Middle | 4 / 174 | 8 | 31.083 | 32.750 | 273.875 | 87.125 | — |
| Reserved | [CO](new/CO/README.md) | Middle | 2 / 109 | 8 | 28.750 | 27.584 | 200.250 | 69.334 | — |
| Reserved | [CR](new/CR/README.md) | Middle | 4 / 148 | 7 | 26.167 | 25.000 | 294.416 | 75.000 | — |
| Reserved | [D](new/D/README.md) | Large | 5 / 147 | 8 | 21.333 | 24.625 | 20303.333 | 68.833 | — |
| Reserved | [G](new/G/README.md) | Large | 3 / 98 | 6 | 15.667 | 15.875 | 9343.292 | 49.750 | — |
| Reserved | [R](new/R/README.md) | Large | 4 / 161 | 8 | 22.916 | 22.500 | 12425.958 | 73.125 | — |
| Reserved | [V](new/V/README.md) | Large | 3 / 236 | 8 | 25.542 | 24.083 | 12294.708 | 78.917 | — |
| Reserved | [AA](new/AA/README.md) | Large | 3 / 98 | 5 | 19.291 | 21.459 | 9563.125 | 56.542 | — |
| Reserved | [AE](new/AE/README.md) | Large | 5 / 138 | 8 | 25.709 | 25.792 | 15755.959 | 77.500 | — |
| Reserved | [AM](new/AM/README.md) | Large | 6 / 133 | 8 | 21.958 | 20.084 | 8617.542 | 70.042 | — |
| Reserved | [AN](new/AN/README.md) | Large | 7 / 133 | 5 | 17.833 | 16.917 | 33862.417 | 61.458 | — |
| Reserved | [AS](new/AS/README.md) | Large | 3 / 86 | 5 | 16.375 | 16.958 | 5214.459 | 49.625 | — |
| Reserved | [AY](new/AY/README.md) | Large | 4 / 139 | 7 | 34.167 | 37.542 | 8560.583 | 127.041 | — |
| Reserved | [BD](new/BD/README.md) | Large | 2 / 115 | 8 | 18.500 | 21.458 | 14884.167 | 72.750 | — |
| Reserved | [BH](new/BH/README.md) | Large | 3 / 264 | 8 | 174.708 | 174.334 | 11397.500 | 230.041 | — |
| Reserved | [BJ](new/BJ/README.md) | Large | 4 / 127 | 6 | 20.708 | 20.167 | 7750.417 | 61.000 | — |
| Reserved | [BO](new/BO/README.md) | Large | 5 / 140 | 7 | 21.375 | 21.000 | 7992.666 | 64.917 | — |
| Reserved | [BP](new/BP/README.md) | Large | 5 / 200 | 8 | 32.167 | 29.708 | 22933.625 | 87.292 | — |
| Reserved | [BQ](new/BQ/README.md) | Large | 4 / 71 | 6 | 21.125 | 19.250 | 21684.959 | 53.792 | — |
| Reserved | [BT](new/BT/README.md) | Large | 5 / 235 | 8 | 287.625 | 267.250 | 35646.375 | 364.500 | — |
| Reserved | [BU](new/BU/README.md) | Large | 4 / 117 | 8 | 38.125 | 60.250 | 15579.042 | 134.458 | — |
| Reserved | [BW](new/BW/README.md) | Large | 2 / 147 | 8 | 27.417 | 27.250 | 16850.958 | 82.375 | — |
| Reserved | [BY](new/BY/README.md) | Large | 6 / 156 | 7 | 27.041 | 26.083 | 29686.375 | 83.333 | — |
| Reserved | [CI](new/CI/README.md) | Large | 5 / 135 | 8 | 218.792 | 225.833 | 10638.458 | 264.500 | — |
| Reserved | [CJ](new/CJ/README.md) | Large | 4 / 174 | 8 | 35.500 | 34.041 | 13586.375 | 91.000 | — |
| Reserved | [CO](new/CO/README.md) | Large | 2 / 109 | 8 | 29.958 | 30.292 | 10190.875 | 72.208 | — |
| Reserved | [CR](new/CR/README.md) | Large | 4 / 148 | 7 | 28.209 | 29.000 | 15070.375 | 79.916 | — |
| Reserved | [D](new/D/README.md) | Long | 5 / 147 | 8 | 19.250 | 19.833 | — | 62.709 | — |
| Reserved | [G](new/G/README.md) | Long | 3 / 98 | 6 | 19.500 | 17.416 | — | 53.833 | — |
| Reserved | [R](new/R/README.md) | Long | 4 / 161 | 8 | 24.000 | 25.000 | — | 75.208 | — |
| Reserved | [V](new/V/README.md) | Long | 3 / 236 | 8 | 24.250 | 24.875 | — | 78.166 | — |
| Reserved | [AA](new/AA/README.md) | Long | 3 / 98 | 5 | 17.958 | 18.667 | — | 56.833 | — |
| Reserved | [AE](new/AE/README.md) | Long | 5 / 138 | 8 | 26.667 | 24.792 | — | 79.417 | — |
| Reserved | [AM](new/AM/README.md) | Long | 6 / 133 | 8 | 20.833 | 19.708 | — | 68.916 | — |
| Reserved | [AN](new/AN/README.md) | Long | 7 / 133 | 5 | 16.125 | 17.042 | — | 59.208 | — |
| Reserved | [AS](new/AS/README.md) | Long | 3 / 86 | 5 | 16.375 | 15.875 | — | 46.167 | — |
| Reserved | [AY](new/AY/README.md) | Long | 4 / 139 | 7 | 24.750 | 23.667 | — | 68.875 | — |
| Reserved | [BD](new/BD/README.md) | Long | 2 / 115 | 8 | 18.375 | 18.833 | — | 60.958 | — |
| Reserved | [BH](new/BH/README.md) | Long | 3 / 264 | 8 | 481.875 | 494.541 | — | 538.666 | — |
| Reserved | [BJ](new/BJ/README.md) | Long | 4 / 127 | 6 | 20.500 | 20.667 | — | 61.417 | — |
| Reserved | [BO](new/BO/README.md) | Long | 5 / 140 | 7 | 22.375 | 21.834 | — | 65.416 | — |
| Reserved | [BP](new/BP/README.md) | Long | 5 / 200 | 8 | 30.292 | 29.167 | — | 84.166 | — |
| Reserved | [BQ](new/BQ/README.md) | Long | 4 / 71 | 6 | 14.750 | 15.416 | — | 48.250 | — |
| Reserved | [BT](new/BT/README.md) | Long | 5 / 235 | 8 | 795.666 | 804.167 | — | 876.042 | — |
| Reserved | [BU](new/BU/README.md) | Long | 4 / 117 | 8 | 26.708 | 24.833 | — | 69.708 | — |
| Reserved | [BW](new/BW/README.md) | Long | 2 / 147 | 8 | 26.417 | 26.750 | — | 82.709 | — |
| Reserved | [BY](new/BY/README.md) | Long | 6 / 156 | 7 | 24.834 | 25.333 | — | 77.833 | — |
| Reserved | [CI](new/CI/README.md) | Long | 5 / 135 | 8 | 631.208 | 630.958 | — | 672.042 | — |
| Reserved | [CJ](new/CJ/README.md) | Long | 4 / 174 | 8 | 29.875 | 29.500 | — | 83.958 | — |
| Reserved | [CO](new/CO/README.md) | Long | 2 / 109 | 8 | 28.750 | 27.334 | — | 67.917 | — |
| Reserved | [CR](new/CR/README.md) | Long | 4 / 148 | 7 | 26.583 | 25.375 | — | 75.250 | — |
