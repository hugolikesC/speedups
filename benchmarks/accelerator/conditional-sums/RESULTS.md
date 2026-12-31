# Conditional totals including input checks

[Design](README.md) · [Reconstruction](audit.py) · [First pass](measurements/commands-1.jsonl) · [Reverse pass](measurements/commands-2.jsonl)

Across 24 reserved formulas the ordinary Python loops took 511.576× and 657.774× as long as the full checked method at 200,000 positions and 0.045× and 0.040× as long at eight. At 200,000 the tailored solvers took 0.026× and 0.027× as long. A solver written for one formula can avoid reading a formula each time.

The mean of job medians for the public method at 200,000 positions was 109.65 and 92.90 microseconds. The prebuilt expression form took 18.66 and 15.66 microseconds. At 10¹⁵ positions the complete method took 93.05 and 79.63 microseconds. No literal timing was attempted there.

All 4,560 calculations and 7,488 separate reads matched. One Apple Silicon Mac ran CPython 3.13.18 and 3.15.3. The second pass reversed job order and each method order. The clock starts with a source string and dictionary in memory for A and M. It includes reading, checking, a fresh engine and exact arithmetic. Imports, generating examples and verifying results are separate.

## Calculations

A uses the public conditional sum. M uses its checked reader and an independent finite-difference method. T receives a tree and still validates it. D is the direct expression. X is the specialist. Each row compares 24 five-run medians. A ratio greater than one favors A. The final column checks a twofold total gain and no individual loss above 10% on both passes.

| Pass | Positions | Rival | A ms | Rival ms | Ratio | Wins | Ties | Losses | Low | High | Both pass |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 8 | M | 2.148 | 2.612 | 1.216× | 23 | 0 | 1 | 0.948× | 1.610× | No |
| 1 | 8 | T | 2.148 | 0.307 | 0.143× | 0 | 0 | 24 | 0.090× | 0.201× | No |
| 1 | 8 | X | 2.148 | 0.034 | 0.016× | 0 | 0 | 24 | 0.004× | 0.033× | No |
| 1 | 8 | D | 2.148 | 0.096 | 0.045× | 0 | 0 | 24 | 0.031× | 0.064× | No |
| 1 | 4,096 | M | 2.056 | 5.172 | 2.515× | 24 | 0 | 0 | 1.337× | 3.428× | Yes |
| 1 | 4,096 | T | 2.056 | 0.329 | 0.160× | 0 | 0 | 24 | 0.109× | 0.208× | No |
| 1 | 4,096 | X | 2.056 | 0.042 | 0.021× | 0 | 0 | 24 | 0.008× | 0.031× | No |
| 1 | 4,096 | D | 2.056 | 23.950 | 11.648× | 24 | 0 | 0 | 8.328× | 14.405× | Yes |
| 1 | 200,000 | M | 2.632 | 6.349 | 2.413× | 24 | 0 | 0 | 1.515× | 3.483× | Yes |
| 1 | 200,000 | T | 2.632 | 0.448 | 0.170× | 0 | 0 | 24 | 0.088× | 0.289× | No |
| 1 | 200,000 | X | 2.632 | 0.069 | 0.026× | 0 | 0 | 24 | 0.010× | 0.055× | No |
| 1 | 200,000 | D | 2.632 | 1346.254 | 511.576× | 24 | 0 | 0 | 316.598× | 761.567× | Yes |
| 1 | 1,000,000,000,000,000 | M | 2.233 | 9.348 | 4.186× | 24 | 0 | 0 | 1.733× | 9.322× | Yes |
| 1 | 1,000,000,000,000,000 | T | 2.233 | 0.382 | 0.171× | 0 | 0 | 24 | 0.122× | 0.242× | No |
| 1 | 1,000,000,000,000,000 | X | 2.233 | 0.061 | 0.027× | 0 | 0 | 24 | 0.013× | 0.037× | No |
| 2 | 8 | M | 1.781 | 2.114 | 1.187× | 24 | 0 | 0 | 1.078× | 1.290× | No |
| 2 | 8 | T | 1.781 | 0.235 | 0.132× | 0 | 0 | 24 | 0.084× | 0.190× | No |
| 2 | 8 | X | 1.781 | 0.025 | 0.014× | 0 | 0 | 24 | 0.005× | 0.023× | No |
| 2 | 8 | D | 1.781 | 0.071 | 0.040× | 0 | 0 | 24 | 0.033× | 0.047× | No |
| 2 | 4,096 | M | 1.843 | 4.767 | 2.586× | 24 | 0 | 0 | 1.391× | 3.389× | Yes |
| 2 | 4,096 | T | 1.843 | 0.274 | 0.149× | 0 | 0 | 24 | 0.093× | 0.204× | No |
| 2 | 4,096 | X | 1.843 | 0.032 | 0.018× | 0 | 0 | 24 | 0.009× | 0.029× | No |
| 2 | 4,096 | D | 1.843 | 15.428 | 8.371× | 24 | 0 | 0 | 6.332× | 9.628× | Yes |
| 2 | 200,000 | M | 2.230 | 5.746 | 2.577× | 24 | 0 | 0 | 1.298× | 3.623× | Yes |
| 2 | 200,000 | T | 2.230 | 0.376 | 0.169× | 0 | 0 | 24 | 0.072× | 0.262× | No |
| 2 | 200,000 | X | 2.230 | 0.059 | 0.027× | 0 | 0 | 24 | 0.014× | 0.046× | No |
| 2 | 200,000 | D | 2.230 | 1466.646 | 657.774× | 24 | 0 | 0 | 330.701× | 888.913× | Yes |
| 2 | 1,000,000,000,000,000 | M | 1.911 | 8.305 | 4.346× | 24 | 0 | 0 | 1.851× | 5.649× | Yes |
| 2 | 1,000,000,000,000,000 | T | 1.911 | 0.326 | 0.171× | 0 | 0 | 24 | 0.119× | 0.229× | No |
| 2 | 1,000,000,000,000,000 | X | 1.911 | 0.057 | 0.030× | 0 | 0 | 24 | 0.014× | 0.043× | No |

## Reading only

The twelve experimental readers assume valid expressions. They have no obligation to check malformed input. Their results measure a different contract. The ratio divides the sum of each reader’s three-run medians by that for the public reader. Each row covers 96 jobs.

| Pass | Reader | Public ms | Reader ms | Ratio | Public wins | Ties | Losses |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | [D](readers/D/README.md) | 8.0269 | 1.0744 | 0.134× | 0 | 0 | 96 |
| 1 | [G](readers/G/README.md) | 8.0269 | 0.9996 | 0.125× | 0 | 0 | 96 |
| 1 | [R](readers/R/README.md) | 8.0269 | 1.2949 | 0.161× | 0 | 0 | 96 |
| 1 | [V](readers/V/README.md) | 8.0269 | 1.3748 | 0.171× | 0 | 0 | 96 |
| 1 | [AA](readers/AA/README.md) | 8.0269 | 0.9035 | 0.113× | 0 | 0 | 96 |
| 1 | [AE](readers/AE/README.md) | 8.0269 | 0.9418 | 0.117× | 0 | 0 | 96 |
| 1 | [AM](readers/AM/README.md) | 8.0269 | 1.2198 | 0.152× | 0 | 0 | 96 |
| 1 | [AN](readers/AN/README.md) | 8.0269 | 1.1222 | 0.140× | 0 | 0 | 96 |
| 1 | [AS](readers/AS/README.md) | 8.0269 | 1.1465 | 0.143× | 0 | 0 | 96 |
| 1 | [AY](readers/AY/README.md) | 8.0269 | 4.4175 | 0.550× | 0 | 0 | 96 |
| 1 | [BD](readers/BD/README.md) | 8.0269 | 0.8613 | 0.107× | 0 | 0 | 96 |
| 1 | [BH](readers/BH/README.md) | 8.0269 | 0.8885 | 0.111× | 0 | 0 | 96 |
| 2 | [D](readers/D/README.md) | 6.8342 | 0.8526 | 0.125× | 0 | 0 | 96 |
| 2 | [G](readers/G/README.md) | 6.8342 | 0.8276 | 0.121× | 0 | 0 | 96 |
| 2 | [R](readers/R/README.md) | 6.8342 | 0.9628 | 0.141× | 0 | 0 | 96 |
| 2 | [V](readers/V/README.md) | 6.8342 | 1.1043 | 0.162× | 0 | 0 | 96 |
| 2 | [AA](readers/AA/README.md) | 6.8342 | 0.7297 | 0.107× | 0 | 0 | 96 |
| 2 | [AE](readers/AE/README.md) | 6.8342 | 0.7904 | 0.116× | 0 | 0 | 96 |
| 2 | [AM](readers/AM/README.md) | 6.8342 | 0.9306 | 0.136× | 0 | 0 | 96 |
| 2 | [AN](readers/AN/README.md) | 6.8342 | 0.8727 | 0.128× | 0 | 0 | 96 |
| 2 | [AS](readers/AS/README.md) | 6.8342 | 0.9075 | 0.133× | 0 | 0 | 96 |
| 2 | [AY](readers/AY/README.md) | 6.8342 | 4.1694 | 0.610× | 0 | 0 | 96 |
| 2 | [BD](readers/BD/README.md) | 6.8342 | 0.6941 | 0.102× | 0 | 0 | 96 |
| 2 | [BH](readers/BH/README.md) | 6.8342 | 0.7418 | 0.109× | 0 | 0 | 96 |

## Pass 1 job medians in microseconds

| Formula | Positions | Bytes | A | T | M | D | X |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [D](new/D/README.md) | 8 | 215 | 78.417 | 10.208 | 94.709 | 3.416 | [0.792](specialists/D/README.md) |
| [G](new/G/README.md) | 8 | 190 | 78.333 | 15.708 | 85.542 | 3.000 | [1.833](specialists/G/README.md) |
| [R](new/R/README.md) | 8 | 224 | 84.750 | 8.042 | 107.417 | 2.667 | [0.375](specialists/R/README.md) |
| [V](new/V/README.md) | 8 | 213 | 80.917 | 10.917 | 95.625 | 3.750 | [1.208](specialists/V/README.md) |
| [AA](new/AA/README.md) | 8 | 231 | 71.625 | 10.333 | 87.417 | 3.459 | [1.083](specialists/AA/README.md) |
| [AE](new/AE/README.md) | 8 | 189 | 70.500 | 6.666 | 82.500 | 3.166 | [1.209](specialists/AE/README.md) |
| [AM](new/AM/README.md) | 8 | 202 | 77.542 | 8.500 | 94.125 | 4.750 | [1.416](specialists/AM/README.md) |
| [AN](new/AN/README.md) | 8 | 200 | 65.250 | 5.875 | 77.791 | 2.958 | [1.084](specialists/AN/README.md) |
| [AS](new/AS/README.md) | 8 | 193 | 79.500 | 9.333 | 127.959 | 5.083 | [1.542](specialists/AS/README.md) |
| [AY](new/AY/README.md) | 8 | 263 | 95.084 | 15.042 | 106.625 | 4.125 | [1.250](specialists/AY/README.md) |
| [BD](new/BD/README.md) | 8 | 194 | 70.166 | 10.458 | 81.000 | 3.208 | [1.250](specialists/BD/README.md) |
| [BH](new/BH/README.md) | 8 | 260 | 132.583 | 19.334 | 125.625 | 5.792 | [4.333](specialists/BH/README.md) |
| [BJ](new/BJ/README.md) | 8 | 147 | 55.833 | 7.000 | 77.708 | 2.875 | [0.542](specialists/BJ/README.md) |
| [BO](new/BO/README.md) | 8 | 221 | 89.084 | 17.792 | 95.958 | 3.583 | [1.666](specialists/BO/README.md) |
| [BP](new/BP/README.md) | 8 | 263 | 225.500 | 29.750 | 328.333 | 9.250 | [1.458](specialists/BP/README.md) |
| [BQ](new/BQ/README.md) | 8 | 238 | 94.208 | 14.500 | 127.334 | 4.375 | [1.500](specialists/BQ/README.md) |
| [BT](new/BT/README.md) | 8 | 221 | 75.250 | 11.500 | 89.833 | 3.375 | [1.000](specialists/BT/README.md) |
| [BU](new/BU/README.md) | 8 | 266 | 117.042 | 20.792 | 135.000 | 4.833 | [2.042](specialists/BU/README.md) |
| [BW](new/BW/README.md) | 8 | 194 | 76.417 | 10.458 | 87.083 | 3.458 | [1.125](specialists/BW/README.md) |
| [BY](new/BY/README.md) | 8 | 238 | 84.083 | 13.000 | 101.666 | 3.250 | [1.750](specialists/BY/README.md) |
| [CI](new/CI/README.md) | 8 | 211 | 77.750 | 12.459 | 90.041 | 3.208 | [1.042](specialists/CI/README.md) |
| [CJ](new/CJ/README.md) | 8 | 238 | 110.208 | 17.459 | 127.666 | 5.000 | [2.250](specialists/CJ/README.md) |
| [CO](new/CO/README.md) | 8 | 207 | 70.292 | 9.500 | 81.791 | 3.167 | [1.208](specialists/CO/README.md) |
| [CR](new/CR/README.md) | 8 | 271 | 87.958 | 12.292 | 103.000 | 4.083 | [1.333](specialists/CR/README.md) |
| [D](new/D/README.md) | 4,096 | 215 | 81.541 | 11.708 | 193.958 | 947.333 | [1.083](specialists/D/README.md) |
| [G](new/G/README.md) | 4,096 | 190 | 91.042 | 17.958 | 201.708 | 963.625 | [2.292](specialists/G/README.md) |
| [R](new/R/README.md) | 4,096 | 224 | 95.791 | 12.541 | 232.166 | 1031.750 | [1.334](specialists/R/README.md) |
| [V](new/V/README.md) | 4,096 | 213 | 76.750 | 12.625 | 151.291 | 1001.417 | [1.667](specialists/V/README.md) |
| [AA](new/AA/README.md) | 4,096 | 231 | 81.916 | 12.875 | 209.875 | 944.375 | [1.875](specialists/AA/README.md) |
| [AE](new/AE/README.md) | 4,096 | 189 | 71.042 | 8.416 | 168.584 | 843.625 | [1.625](specialists/AE/README.md) |
| [AM](new/AM/README.md) | 4,096 | 202 | 63.333 | 8.125 | 212.333 | 912.292 | [1.083](specialists/AM/README.md) |
| [AN](new/AN/README.md) | 4,096 | 200 | 65.125 | 7.083 | 148.125 | 832.125 | [0.833](specialists/AN/README.md) |
| [AS](new/AS/README.md) | 4,096 | 193 | 70.375 | 11.583 | 191.500 | 888.042 | [1.916](specialists/AS/README.md) |
| [AY](new/AY/README.md) | 4,096 | 263 | 105.833 | 16.208 | 258.458 | 1286.375 | [2.083](specialists/AY/README.md) |
| [BD](new/BD/README.md) | 4,096 | 194 | 72.792 | 12.667 | 209.750 | 917.709 | [1.833](specialists/BD/README.md) |
| [BH](new/BH/README.md) | 4,096 | 260 | 102.833 | 21.083 | 137.500 | 1138.083 | [3.208](specialists/BH/README.md) |
| [BJ](new/BJ/README.md) | 4,096 | 147 | 63.709 | 9.875 | 152.209 | 593.875 | [1.333](specialists/BJ/README.md) |
| [BO](new/BO/README.md) | 4,096 | 221 | 92.333 | 19.167 | 261.542 | 1188.000 | [1.916](specialists/BO/README.md) |
| [BP](new/BP/README.md) | 4,096 | 263 | 100.292 | 15.750 | 274.458 | 1087.541 | [0.833](specialists/BP/README.md) |
| [BQ](new/BQ/README.md) | 4,096 | 238 | 82.583 | 11.833 | 206.125 | 729.208 | [1.625](specialists/BQ/README.md) |
| [BT](new/BT/README.md) | 4,096 | 221 | 85.334 | 14.125 | 140.583 | 1042.167 | [1.291](specialists/BT/README.md) |
| [BU](new/BU/README.md) | 4,096 | 266 | 123.584 | 21.625 | 416.125 | 1544.666 | [2.625](specialists/BU/README.md) |
| [BW](new/BW/README.md) | 4,096 | 194 | 70.125 | 11.458 | 212.917 | 969.708 | [1.667](specialists/BW/README.md) |
| [BY](new/BY/README.md) | 4,096 | 238 | 100.750 | 16.583 | 188.084 | 839.042 | [2.542](specialists/BY/README.md) |
| [CI](new/CI/README.md) | 4,096 | 211 | 75.459 | 11.292 | 246.583 | 1007.375 | [1.500](specialists/CI/README.md) |
| [CJ](new/CJ/README.md) | 4,096 | 238 | 106.167 | 19.750 | 363.958 | 1383.500 | [2.583](specialists/CJ/README.md) |
| [CO](new/CO/README.md) | 4,096 | 207 | 77.958 | 11.083 | 167.166 | 889.000 | [1.833](specialists/CO/README.md) |
| [CR](new/CR/README.md) | 4,096 | 271 | 99.417 | 13.625 | 226.584 | 969.042 | [1.875](specialists/CR/README.md) |
| [D](new/D/README.md) | 200,000 | 215 | 143.291 | 14.208 | 228.791 | 54770.209 | [1.750](specialists/D/README.md) |
| [G](new/G/README.md) | 200,000 | 190 | 101.333 | 23.583 | 226.625 | 49602.125 | [2.625](specialists/G/README.md) |
| [R](new/R/README.md) | 200,000 | 224 | 109.083 | 19.625 | 365.667 | 58169.542 | [6.000](specialists/R/README.md) |
| [V](new/V/README.md) | 200,000 | 213 | 100.208 | 17.542 | 199.833 | 52146.042 | [3.209](specialists/V/README.md) |
| [AA](new/AA/README.md) | 200,000 | 231 | 130.042 | 13.250 | 227.458 | 51011.792 | [3.125](specialists/AA/README.md) |
| [AE](new/AE/README.md) | 200,000 | 189 | 75.084 | 10.584 | 197.625 | 45886.917 | [1.750](specialists/AE/README.md) |
| [AM](new/AM/README.md) | 200,000 | 202 | 69.166 | 10.167 | 240.875 | 52674.541 | [1.875](specialists/AM/README.md) |
| [AN](new/AN/README.md) | 200,000 | 200 | 66.459 | 7.083 | 159.333 | 45733.625 | [1.500](specialists/AN/README.md) |
| [AS](new/AS/README.md) | 200,000 | 193 | 145.042 | 12.750 | 242.792 | 45920.000 | [3.792](specialists/AS/README.md) |
| [AY](new/AY/README.md) | 200,000 | 263 | 107.875 | 19.583 | 297.083 | 61972.708 | [3.166](specialists/AY/README.md) |
| [BD](new/BD/README.md) | 200,000 | 194 | 127.916 | 15.375 | 276.291 | 61433.791 | [3.417](specialists/BD/README.md) |
| [BH](new/BH/README.md) | 200,000 | 260 | 133.958 | 38.750 | 202.958 | 66616.000 | [5.333](specialists/BH/README.md) |
| [BJ](new/BJ/README.md) | 200,000 | 147 | 61.125 | 9.292 | 154.000 | 30562.833 | [1.292](specialists/BJ/README.md) |
| [BO](new/BO/README.md) | 200,000 | 221 | 101.084 | 23.041 | 273.792 | 59398.917 | [2.750](specialists/BO/README.md) |
| [BP](new/BP/README.md) | 200,000 | 263 | 97.708 | 14.166 | 276.000 | 55575.167 | [1.000](specialists/BP/README.md) |
| [BQ](new/BQ/README.md) | 200,000 | 238 | 79.750 | 15.625 | 219.208 | 38795.166 | [1.750](specialists/BQ/README.md) |
| [BT](new/BT/README.md) | 200,000 | 221 | 84.584 | 22.833 | 153.000 | 51702.458 | [1.375](specialists/BT/README.md) |
| [BU](new/BU/README.md) | 200,000 | 266 | 249.208 | 55.791 | 631.666 | 119099.000 | [4.083](specialists/BU/README.md) |
| [BW](new/BW/README.md) | 200,000 | 194 | 96.208 | 14.542 | 271.416 | 51722.083 | [2.833](specialists/BW/README.md) |
| [BY](new/BY/README.md) | 200,000 | 238 | 95.958 | 15.083 | 187.417 | 48059.584 | [2.208](specialists/BY/README.md) |
| [CI](new/CI/README.md) | 200,000 | 211 | 112.583 | 22.792 | 332.875 | 58504.917 | [3.458](specialists/CI/README.md) |
| [CJ](new/CJ/README.md) | 200,000 | 238 | 146.875 | 24.041 | 485.917 | 81873.792 | [5.541](specialists/CJ/README.md) |
| [CO](new/CO/README.md) | 200,000 | 207 | 84.416 | 13.417 | 219.583 | 44922.375 | [2.542](specialists/CO/README.md) |
| [CR](new/CR/README.md) | 200,000 | 271 | 112.625 | 14.709 | 278.542 | 60100.250 | [2.917](specialists/CR/README.md) |
| [D](new/D/README.md) | 1,000,000,000,000,000 | 215 | 86.083 | 14.417 | 332.708 | — | [2.083](specialists/D/README.md) |
| [G](new/G/README.md) | 1,000,000,000,000,000 | 190 | 76.417 | 17.584 | 280.500 | — | [1.917](specialists/G/README.md) |
| [R](new/R/README.md) | 1,000,000,000,000,000 | 224 | 97.666 | 11.916 | 342.375 | — | [1.958](specialists/R/README.md) |
| [V](new/V/README.md) | 1,000,000,000,000,000 | 213 | 81.708 | 13.208 | 198.208 | — | [2.000](specialists/V/README.md) |
| [AA](new/AA/README.md) | 1,000,000,000,000,000 | 231 | 193.416 | 27.125 | 716.292 | — | [4.500](specialists/AA/README.md) |
| [AE](new/AE/README.md) | 1,000,000,000,000,000 | 189 | 73.042 | 9.292 | 284.417 | — | [2.208](specialists/AE/README.md) |
| [AM](new/AM/README.md) | 1,000,000,000,000,000 | 202 | 94.292 | 21.500 | 878.958 | — | [2.917](specialists/AM/README.md) |
| [AN](new/AN/README.md) | 1,000,000,000,000,000 | 200 | 62.584 | 8.042 | 238.166 | — | [1.666](specialists/AN/README.md) |
| [AS](new/AS/README.md) | 1,000,000,000,000,000 | 193 | 66.625 | 11.667 | 322.583 | — | [2.375](specialists/AS/README.md) |
| [AY](new/AY/README.md) | 1,000,000,000,000,000 | 263 | 102.667 | 17.833 | 418.291 | — | [2.917](specialists/AY/README.md) |
| [BD](new/BD/README.md) | 1,000,000,000,000,000 | 194 | 78.084 | 12.958 | 360.458 | — | [2.541](specialists/BD/README.md) |
| [BH](new/BH/README.md) | 1,000,000,000,000,000 | 260 | 98.542 | 20.083 | 170.750 | — | [3.667](specialists/BH/README.md) |
| [BJ](new/BJ/README.md) | 1,000,000,000,000,000 | 147 | 60.375 | 9.042 | 249.917 | — | [1.417](specialists/BJ/README.md) |
| [BO](new/BO/README.md) | 1,000,000,000,000,000 | 221 | 133.000 | 32.209 | 713.834 | — | [4.667](specialists/BO/README.md) |
| [BP](new/BP/README.md) | 1,000,000,000,000,000 | 263 | 100.542 | 14.333 | 407.334 | — | [1.334](specialists/BP/README.md) |
| [BQ](new/BQ/README.md) | 1,000,000,000,000,000 | 238 | 78.083 | 13.125 | 327.583 | — | [2.208](specialists/BQ/README.md) |
| [BT](new/BT/README.md) | 1,000,000,000,000,000 | 221 | 93.458 | 18.709 | 269.375 | — | [1.875](specialists/BT/README.md) |
| [BU](new/BU/README.md) | 1,000,000,000,000,000 | 266 | 118.834 | 23.375 | 600.958 | — | [3.125](specialists/BU/README.md) |
| [BW](new/BW/README.md) | 1,000,000,000,000,000 | 194 | 73.375 | 11.208 | 362.125 | — | [2.000](specialists/BW/README.md) |
| [BY](new/BY/README.md) | 1,000,000,000,000,000 | 238 | 88.375 | 14.334 | 286.334 | — | [2.459](specialists/BY/README.md) |
| [CI](new/CI/README.md) | 1,000,000,000,000,000 | 211 | 81.416 | 14.458 | 421.125 | — | [2.333](specialists/CI/README.md) |
| [CJ](new/CJ/README.md) | 1,000,000,000,000,000 | 238 | 129.667 | 19.458 | 581.541 | — | [4.500](specialists/CJ/README.md) |
| [CO](new/CO/README.md) | 1,000,000,000,000,000 | 207 | 74.125 | 11.917 | 252.834 | — | [2.000](specialists/CO/README.md) |
| [CR](new/CR/README.md) | 1,000,000,000,000,000 | 271 | 90.917 | 13.709 | 331.125 | — | [1.959](specialists/CR/README.md) |

## Pass 2 job medians in microseconds

| Formula | Positions | Bytes | A | T | M | D | X |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [D](new/D/README.md) | 8 | 215 | 71.958 | 8.000 | 87.708 | 2.709 | [0.583](specialists/D/README.md) |
| [G](new/G/README.md) | 8 | 190 | 71.208 | 12.917 | 82.375 | 2.625 | [1.584](specialists/G/README.md) |
| [R](new/R/README.md) | 8 | 224 | 81.917 | 6.916 | 96.709 | 2.667 | [0.375](specialists/R/README.md) |
| [V](new/V/README.md) | 8 | 213 | 77.375 | 8.875 | 97.625 | 3.000 | [1.084](specialists/V/README.md) |
| [AA](new/AA/README.md) | 8 | 231 | 63.708 | 7.166 | 79.375 | 2.625 | [0.875](specialists/AA/README.md) |
| [AE](new/AE/README.md) | 8 | 189 | 58.958 | 5.750 | 74.375 | 2.416 | [0.958](specialists/AE/README.md) |
| [AM](new/AM/README.md) | 8 | 202 | 61.834 | 6.792 | 77.708 | 2.750 | [0.709](specialists/AM/README.md) |
| [AN](new/AN/README.md) | 8 | 200 | 63.792 | 5.416 | 76.958 | 2.625 | [0.750](specialists/AN/README.md) |
| [AS](new/AS/README.md) | 8 | 193 | 62.792 | 7.750 | 72.417 | 2.542 | [1.167](specialists/AS/README.md) |
| [AY](new/AY/README.md) | 8 | 263 | 86.500 | 12.833 | 98.375 | 3.250 | [1.084](specialists/AY/README.md) |
| [BD](new/BD/README.md) | 8 | 194 | 64.791 | 9.042 | 74.208 | 2.584 | [0.875](specialists/BD/README.md) |
| [BH](new/BH/README.md) | 8 | 260 | 87.417 | 15.709 | 99.958 | 3.292 | [2.042](specialists/BH/README.md) |
| [BJ](new/BJ/README.md) | 8 | 147 | 52.417 | 6.917 | 67.625 | 2.291 | [0.667](specialists/BJ/README.md) |
| [BO](new/BO/README.md) | 8 | 221 | 79.708 | 15.125 | 90.917 | 3.125 | [1.458](specialists/BO/README.md) |
| [BP](new/BP/README.md) | 8 | 263 | 81.750 | 9.708 | 98.625 | 2.792 | [0.500](specialists/BP/README.md) |
| [BQ](new/BQ/README.md) | 8 | 238 | 76.167 | 8.750 | 91.084 | 2.583 | [0.959](specialists/BQ/README.md) |
| [BT](new/BT/README.md) | 8 | 221 | 68.667 | 9.583 | 87.875 | 2.958 | [0.834](specialists/BT/README.md) |
| [BU](new/BU/README.md) | 8 | 266 | 108.000 | 18.333 | 127.000 | 4.875 | [1.875](specialists/BU/README.md) |
| [BW](new/BW/README.md) | 8 | 194 | 64.458 | 8.666 | 79.250 | 3.042 | [1.042](specialists/BW/README.md) |
| [BY](new/BY/README.md) | 8 | 238 | 75.000 | 11.208 | 90.250 | 3.334 | [1.209](specialists/BY/README.md) |
| [CI](new/CI/README.md) | 8 | 211 | 77.125 | 9.083 | 90.166 | 3.167 | [1.250](specialists/CI/README.md) |
| [CJ](new/CJ/README.md) | 8 | 238 | 103.875 | 14.208 | 112.000 | 3.583 | [1.584](specialists/CJ/README.md) |
| [CO](new/CO/README.md) | 8 | 207 | 65.125 | 7.792 | 71.750 | 2.500 | [0.959](specialists/CO/README.md) |
| [CR](new/CR/README.md) | 8 | 271 | 76.583 | 8.666 | 90.083 | 3.459 | [1.000](specialists/CR/README.md) |
| [D](new/D/README.md) | 4,096 | 215 | 73.958 | 10.166 | 166.917 | 630.542 | [0.875](specialists/D/README.md) |
| [G](new/G/README.md) | 4,096 | 190 | 76.125 | 15.500 | 186.416 | 553.209 | [1.250](specialists/G/README.md) |
| [R](new/R/README.md) | 4,096 | 224 | 88.209 | 10.584 | 210.875 | 719.708 | [1.125](specialists/R/README.md) |
| [V](new/V/README.md) | 4,096 | 213 | 78.459 | 11.292 | 145.334 | 633.584 | [1.417](specialists/V/README.md) |
| [AA](new/AA/README.md) | 4,096 | 231 | 68.500 | 9.708 | 182.333 | 570.625 | [1.292](specialists/AA/README.md) |
| [AE](new/AE/README.md) | 4,096 | 189 | 64.000 | 6.833 | 150.625 | 582.500 | [1.208](specialists/AE/README.md) |
| [AM](new/AM/README.md) | 4,096 | 202 | 62.417 | 5.833 | 196.875 | 579.916 | [0.959](specialists/AM/README.md) |
| [AN](new/AN/README.md) | 4,096 | 200 | 65.625 | 7.875 | 164.250 | 595.167 | [1.000](specialists/AN/README.md) |
| [AS](new/AS/README.md) | 4,096 | 193 | 62.875 | 9.292 | 187.792 | 585.333 | [1.584](specialists/AS/README.md) |
| [AY](new/AY/README.md) | 4,096 | 263 | 89.875 | 14.541 | 258.916 | 775.333 | [1.792](specialists/AY/README.md) |
| [BD](new/BD/README.md) | 4,096 | 194 | 67.875 | 10.917 | 193.792 | 602.916 | [1.333](specialists/BD/README.md) |
| [BH](new/BH/README.md) | 4,096 | 260 | 86.834 | 16.041 | 120.750 | 759.958 | [2.500](specialists/BH/README.md) |
| [BJ](new/BJ/README.md) | 4,096 | 147 | 58.250 | 7.500 | 148.583 | 407.500 | [1.083](specialists/BJ/README.md) |
| [BO](new/BO/README.md) | 4,096 | 221 | 84.209 | 16.875 | 217.833 | 738.583 | [1.750](specialists/BO/README.md) |
| [BP](new/BP/README.md) | 4,096 | 263 | 85.291 | 12.541 | 245.333 | 635.083 | [0.750](specialists/BP/README.md) |
| [BQ](new/BQ/README.md) | 4,096 | 238 | 78.750 | 8.875 | 215.167 | 498.625 | [1.208](specialists/BQ/README.md) |
| [BT](new/BT/README.md) | 4,096 | 221 | 73.250 | 11.750 | 123.416 | 624.792 | [0.916](specialists/BT/README.md) |
| [BU](new/BU/README.md) | 4,096 | 266 | 106.916 | 18.792 | 348.958 | 947.875 | [1.667](specialists/BU/README.md) |
| [BW](new/BW/README.md) | 4,096 | 194 | 68.667 | 9.125 | 188.959 | 626.292 | [1.375](specialists/BW/README.md) |
| [BY](new/BY/README.md) | 4,096 | 238 | 82.917 | 13.583 | 170.250 | 550.500 | [1.583](specialists/BY/README.md) |
| [CI](new/CI/README.md) | 4,096 | 211 | 73.333 | 10.042 | 248.500 | 702.583 | [1.375](specialists/CI/README.md) |
| [CJ](new/CJ/README.md) | 4,096 | 238 | 97.083 | 17.000 | 327.000 | 934.709 | [1.917](specialists/CJ/README.md) |
| [CO](new/CO/README.md) | 4,096 | 207 | 70.583 | 10.083 | 155.083 | 516.167 | [1.208](specialists/CO/README.md) |
| [CR](new/CR/README.md) | 4,096 | 271 | 78.959 | 9.667 | 212.791 | 656.416 | [1.167](specialists/CR/README.md) |
| [D](new/D/README.md) | 200,000 | 215 | 91.167 | 12.208 | 237.084 | 70498.625 | [2.542](specialists/D/README.md) |
| [G](new/G/README.md) | 200,000 | 190 | 79.084 | 16.291 | 201.792 | 51055.000 | [1.750](specialists/G/README.md) |
| [R](new/R/README.md) | 200,000 | 224 | 182.875 | 13.125 | 257.708 | 60476.958 | [2.625](specialists/R/README.md) |
| [V](new/V/README.md) | 200,000 | 213 | 78.666 | 15.083 | 163.208 | 49412.334 | [2.500](specialists/V/README.md) |
| [AA](new/AA/README.md) | 200,000 | 231 | 80.417 | 14.000 | 207.125 | 52154.875 | [1.791](specialists/AA/README.md) |
| [AE](new/AE/README.md) | 200,000 | 189 | 64.584 | 7.000 | 177.667 | 52411.333 | [1.666](specialists/AE/README.md) |
| [AM](new/AM/README.md) | 200,000 | 202 | 69.875 | 7.792 | 226.958 | 61557.917 | [1.541](specialists/AM/README.md) |
| [AN](new/AN/README.md) | 200,000 | 200 | 67.167 | 8.041 | 172.458 | 59705.625 | [1.542](specialists/AN/README.md) |
| [AS](new/AS/README.md) | 200,000 | 193 | 78.250 | 11.584 | 241.584 | 61507.000 | [2.375](specialists/AS/README.md) |
| [AY](new/AY/README.md) | 200,000 | 263 | 114.208 | 27.334 | 294.041 | 78674.042 | [3.625](specialists/AY/README.md) |
| [BD](new/BD/README.md) | 200,000 | 194 | 95.292 | 12.333 | 230.375 | 61999.542 | [2.125](specialists/BD/README.md) |
| [BH](new/BH/README.md) | 200,000 | 260 | 111.542 | 25.375 | 144.750 | 66811.167 | [5.125](specialists/BH/README.md) |
| [BJ](new/BJ/README.md) | 200,000 | 147 | 79.291 | 16.084 | 254.291 | 39365.083 | [2.375](specialists/BJ/README.md) |
| [BO](new/BO/README.md) | 200,000 | 221 | 97.667 | 18.833 | 265.750 | 72632.250 | [2.500](specialists/BO/README.md) |
| [BP](new/BP/README.md) | 200,000 | 263 | 91.458 | 16.083 | 270.250 | 51250.542 | [1.458](specialists/BP/README.md) |
| [BQ](new/BQ/README.md) | 200,000 | 238 | 91.417 | 11.667 | 226.042 | 47109.125 | [2.959](specialists/BQ/README.md) |
| [BT](new/BT/README.md) | 200,000 | 221 | 79.084 | 12.958 | 141.417 | 56642.000 | [1.209](specialists/BT/README.md) |
| [BU](new/BU/README.md) | 200,000 | 266 | 123.000 | 32.208 | 445.666 | 95888.875 | [4.208](specialists/BU/README.md) |
| [BW](new/BW/README.md) | 200,000 | 194 | 77.083 | 12.834 | 251.709 | 63274.666 | [2.417](specialists/BW/README.md) |
| [BY](new/BY/README.md) | 200,000 | 238 | 90.042 | 16.375 | 202.875 | 58580.167 | [3.083](specialists/BY/README.md) |
| [CI](new/CI/README.md) | 200,000 | 211 | 84.000 | 14.458 | 282.084 | 67390.041 | [2.042](specialists/CI/README.md) |
| [CJ](new/CJ/README.md) | 200,000 | 238 | 115.167 | 18.792 | 387.958 | 90968.625 | [3.750](specialists/CJ/README.md) |
| [CO](new/CO/README.md) | 200,000 | 207 | 70.542 | 8.625 | 149.583 | 37773.417 | [1.583](specialists/CO/README.md) |
| [CR](new/CR/README.md) | 200,000 | 271 | 117.833 | 26.833 | 313.959 | 59507.250 | [2.625](specialists/CR/README.md) |
| [D](new/D/README.md) | 1,000,000,000,000,000 | 215 | 77.834 | 12.459 | 352.709 | — | [1.375](specialists/D/README.md) |
| [G](new/G/README.md) | 1,000,000,000,000,000 | 190 | 80.875 | 18.500 | 340.458 | — | [2.583](specialists/G/README.md) |
| [R](new/R/README.md) | 1,000,000,000,000,000 | 224 | 90.209 | 10.750 | 343.750 | — | [1.709](specialists/R/README.md) |
| [V](new/V/README.md) | 1,000,000,000,000,000 | 213 | 76.125 | 12.667 | 184.167 | — | [2.000](specialists/V/README.md) |
| [AA](new/AA/README.md) | 1,000,000,000,000,000 | 231 | 69.084 | 10.291 | 305.167 | — | [2.375](specialists/AA/README.md) |
| [AE](new/AE/README.md) | 1,000,000,000,000,000 | 189 | 63.333 | 8.500 | 283.750 | — | [2.417](specialists/AE/README.md) |
| [AM](new/AM/README.md) | 1,000,000,000,000,000 | 202 | 66.083 | 8.625 | 372.375 | — | [2.041](specialists/AM/README.md) |
| [AN](new/AN/README.md) | 1,000,000,000,000,000 | 200 | 63.458 | 8.208 | 254.083 | — | [1.916](specialists/AN/README.md) |
| [AS](new/AS/README.md) | 1,000,000,000,000,000 | 193 | 67.833 | 10.000 | 358.125 | — | [2.208](specialists/AS/README.md) |
| [AY](new/AY/README.md) | 1,000,000,000,000,000 | 263 | 91.041 | 18.417 | 415.583 | — | [2.958](specialists/AY/README.md) |
| [BD](new/BD/README.md) | 1,000,000,000,000,000 | 194 | 69.167 | 13.375 | 359.042 | — | [2.709](specialists/BD/README.md) |
| [BH](new/BH/README.md) | 1,000,000,000,000,000 | 260 | 96.250 | 19.458 | 178.167 | — | [3.708](specialists/BH/README.md) |
| [BJ](new/BJ/README.md) | 1,000,000,000,000,000 | 147 | 53.875 | 8.750 | 239.875 | — | [1.334](specialists/BJ/README.md) |
| [BO](new/BO/README.md) | 1,000,000,000,000,000 | 221 | 90.917 | 20.458 | 418.666 | — | [3.166](specialists/BO/README.md) |
| [BP](new/BP/README.md) | 1,000,000,000,000,000 | 263 | 99.000 | 15.834 | 418.792 | — | [1.375](specialists/BP/README.md) |
| [BQ](new/BQ/README.md) | 1,000,000,000,000,000 | 238 | 78.334 | 12.625 | 355.042 | — | [2.625](specialists/BQ/README.md) |
| [BT](new/BT/README.md) | 1,000,000,000,000,000 | 221 | 75.875 | 12.500 | 220.959 | — | [1.125](specialists/BT/README.md) |
| [BU](new/BU/README.md) | 1,000,000,000,000,000 | 266 | 110.834 | 21.708 | 615.875 | — | [3.083](specialists/BU/README.md) |
| [BW](new/BW/README.md) | 1,000,000,000,000,000 | 194 | 77.375 | 10.917 | 377.959 | — | [2.250](specialists/BW/README.md) |
| [BY](new/BY/README.md) | 1,000,000,000,000,000 | 238 | 78.750 | 13.458 | 286.375 | — | [2.291](specialists/BY/README.md) |
| [CI](new/CI/README.md) | 1,000,000,000,000,000 | 211 | 74.917 | 11.792 | 409.084 | — | [2.500](specialists/CI/README.md) |
| [CJ](new/CJ/README.md) | 1,000,000,000,000,000 | 238 | 100.750 | 21.000 | 569.125 | — | [4.292](specialists/CJ/README.md) |
| [CO](new/CO/README.md) | 1,000,000,000,000,000 | 207 | 72.292 | 12.500 | 268.833 | — | [2.167](specialists/CO/README.md) |
| [CR](new/CR/README.md) | 1,000,000,000,000,000 | 271 | 86.833 | 13.625 | 377.459 | — | [2.375](specialists/CR/README.md) |
