# Measuring first-use formulas against another shortcut

[Plan and contract](README.md) · [Pass one](measurements/formula-1.jsonl) · [Pass two](measurements/formula-2.jsonl) · [Audit](audit.py)

On 72 reserved jobs, the general reference took 11.897× and 11.741× as long as the selection. The selection won 71 and 72 of those jobs. The runner-up from development took 0.954× and 0.971× the time of the selection. The study missed the full twofold target. That test includes parity with the runner-up as well as improvements over the straightforward reduction.

## What the largest result represents

The [lighting example](applications/BU/README.md) contains 14,081 input rows across six tables. Its formula covers 1,027,322,092,342,738,944 possible transitions. The selected method returned one integer in 1.043 and 1.194 milliseconds. We never timed a loop over all those choices. The reference also avoids that loop. The size of the product cannot be treated as a speed ratio.

## Reading the tables

* B is [BH](python/BH/README.md), selected by the development screen.
* C is [CR](python/CR/README.md), second in that screen.
* R is the [reference](model.py), which expands the expression, sums local products and saves repeated local sums within the call.
* D is an independent exhaustive evaluator used only on size four. It interprets the expression tree at every choice. This is a correctness control. A programmer writing the arithmetic into a loop can avoid much of its overhead.
* X is the hand-specialized solver on a familiar formula. Each has its own linked note.

The two passes used CPython 3.13.18 and 3.15.3 on a single Apple Silicon Mac. All 7,728 calls returned the expected integer. Each job had seven complete calls per eligible method. The sequence was reversed on the second pass. Each call pays for its own plan and receives ordinary tuples. The timer excludes creating the inputs, loading code, starting Python and checking the result. This is a fresh computation in a running interpreter. Code and data may already be in memory.

Ratios are rival time divided by B time, summed across file medians. Ratios above one favor B. The extremes and counts compare B separately with each stated rival. Totals can be dominated by a few expensive jobs.

| Pass | Set | Size | Rival | Jobs | Ratio | B wins | Ties | Losses | Min | Max |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Reserved | All | C | 72 | 0.954× | 25 | 0 | 47 | 0.766× | 1.274× |
| 1 | Reserved | All | R | 72 | 11.897× | 71 | 0 | 1 | 0.990× | 25.732× |
| 1 | Reserved | 4 | C | 24 | 0.978× | 8 | 0 | 16 | 0.786× | 1.274× |
| 1 | Reserved | 4 | R | 24 | 2.203× | 23 | 0 | 1 | 0.990× | 8.412× |
| 1 | Reserved | 4 | D | 24 | 2.032× | 4 | 0 | 20 | 0.203× | 13.040× |
| 1 | Reserved | 96 | C | 24 | 0.983× | 8 | 0 | 16 | 0.766× | 1.231× |
| 1 | Reserved | 96 | R | 24 | 4.383× | 24 | 0 | 0 | 2.322× | 7.396× |
| 1 | Reserved | 8192 | C | 24 | 0.953× | 9 | 0 | 15 | 0.797× | 1.142× |
| 1 | Reserved | 8192 | R | 24 | 12.437× | 24 | 0 | 0 | 5.884× | 25.732× |
| 1 | Familiar | All | C | 72 | 0.990× | 27 | 0 | 45 | 0.744× | 1.192× |
| 1 | Familiar | All | R | 72 | 13.685× | 71 | 0 | 1 | 0.981× | 20.772× |
| 1 | Familiar | All | X | 72 | 1.124× | 19 | 0 | 53 | 0.032× | 1.812× |
| 1 | Familiar | 4 | C | 24 | 0.963× | 9 | 0 | 15 | 0.744× | 1.192× |
| 1 | Familiar | 4 | R | 24 | 1.629× | 23 | 0 | 1 | 0.981× | 6.372× |
| 1 | Familiar | 4 | X | 24 | 0.059× | 0 | 0 | 24 | 0.032× | 0.097× |
| 1 | Familiar | 4 | D | 24 | 3.073× | 9 | 0 | 15 | 0.288× | 14.654× |
| 1 | Familiar | 96 | C | 24 | 0.972× | 7 | 0 | 17 | 0.872× | 1.078× |
| 1 | Familiar | 96 | R | 24 | 3.672× | 24 | 0 | 0 | 2.222× | 6.294× |
| 1 | Familiar | 96 | X | 24 | 0.265× | 0 | 0 | 24 | 0.117× | 0.467× |
| 1 | Familiar | 8192 | C | 24 | 0.992× | 11 | 0 | 13 | 0.846× | 1.115× |
| 1 | Familiar | 8192 | R | 24 | 14.716× | 24 | 0 | 0 | 6.420× | 20.772× |
| 1 | Familiar | 8192 | X | 24 | 1.214× | 19 | 0 | 5 | 0.849× | 1.812× |
| 2 | Reserved | All | C | 72 | 0.971× | 26 | 0 | 46 | 0.745× | 1.257× |
| 2 | Reserved | All | R | 72 | 11.741× | 72 | 0 | 0 | 1.036× | 23.409× |
| 2 | Reserved | 4 | C | 24 | 0.943× | 8 | 0 | 16 | 0.757× | 1.229× |
| 2 | Reserved | 4 | R | 24 | 2.207× | 24 | 0 | 0 | 1.036× | 8.188× |
| 2 | Reserved | 4 | D | 24 | 1.637× | 4 | 0 | 20 | 0.172× | 9.971× |
| 2 | Reserved | 96 | C | 24 | 0.968× | 7 | 0 | 17 | 0.745× | 1.257× |
| 2 | Reserved | 96 | R | 24 | 4.341× | 24 | 0 | 0 | 2.133× | 6.917× |
| 2 | Reserved | 8192 | C | 24 | 0.972× | 11 | 0 | 13 | 0.813× | 1.189× |
| 2 | Reserved | 8192 | R | 24 | 12.259× | 24 | 0 | 0 | 5.599× | 23.409× |
| 2 | Familiar | All | C | 72 | 1.004× | 27 | 0 | 45 | 0.694× | 1.189× |
| 2 | Familiar | All | R | 72 | 13.589× | 69 | 0 | 3 | 0.794× | 19.044× |
| 2 | Familiar | All | X | 72 | 0.843× | 6 | 0 | 66 | 0.026× | 1.333× |
| 2 | Familiar | 4 | C | 24 | 0.943× | 8 | 0 | 16 | 0.694× | 1.189× |
| 2 | Familiar | 4 | R | 24 | 1.556× | 21 | 0 | 3 | 0.794× | 6.708× |
| 2 | Familiar | 4 | X | 24 | 0.050× | 0 | 0 | 24 | 0.026× | 0.086× |
| 2 | Familiar | 4 | D | 24 | 2.440× | 7 | 0 | 17 | 0.236× | 11.231× |
| 2 | Familiar | 96 | C | 24 | 0.962× | 8 | 0 | 16 | 0.815× | 1.053× |
| 2 | Familiar | 96 | R | 24 | 3.653× | 24 | 0 | 0 | 2.338× | 6.090× |
| 2 | Familiar | 96 | X | 24 | 0.202× | 0 | 0 | 24 | 0.096× | 0.374× |
| 2 | Familiar | 8192 | C | 24 | 1.008× | 11 | 0 | 13 | 0.922× | 1.162× |
| 2 | Familiar | 8192 | R | 24 | 14.599× | 24 | 0 | 0 | 7.408× | 19.044× |
| 2 | Familiar | 8192 | X | 24 | 0.909× | 6 | 0 | 18 | 0.616× | 1.333× |

## Original selection

These are development sums of medians in milliseconds over the first 24 generators. The confirmation uses different seeds and different sizes.

| Solver | Size 5 | Size 512 | Size 4096 | Total |
| --- | ---: | ---: | ---: | ---: |
| [BH](python/BH/README.md) | 1.428 | 3.670 | 16.204 | 21.303 |
| [CR](python/CR/README.md) | 1.442 | 3.742 | 16.356 | 21.541 |
| [CI](python/CI/README.md) | 1.252 | 3.808 | 20.863 | 25.923 |
| [AY](python/AY/README.md) | 0.961 | 4.246 | 26.127 | 31.335 |
| [V](python/V/README.md) | 1.337 | 4.709 | 25.367 | 31.414 |
| [AA](python/AA/README.md) | 1.134 | 4.483 | 25.980 | 31.597 |
| [BO](python/BO/README.md) | 1.030 | 4.560 | 26.483 | 32.074 |
| [R](python/R/README.md) | 1.177 | 5.157 | 25.866 | 32.200 |
| [G](python/G/README.md) | 1.837 | 5.032 | 26.289 | 33.157 |
| [BW](python/BW/README.md) | 1.300 | 4.770 | 27.777 | 33.847 |
| [D](python/D/README.md) | 1.182 | 4.773 | 28.019 | 33.975 |
| [CJ](python/CJ/README.md) | 1.054 | 4.767 | 28.944 | 34.765 |
| [AN](python/AN/README.md) | 1.841 | 5.751 | 28.176 | 35.769 |
| [AE](python/AE/README.md) | 1.265 | 4.922 | 29.854 | 36.042 |
| [BU](python/BU/README.md) | 1.057 | 4.980 | 30.432 | 36.470 |
| [BJ](python/BJ/README.md) | 1.326 | 5.169 | 30.065 | 36.560 |
| [BP](python/BP/README.md) | 1.085 | 5.063 | 30.541 | 36.690 |
| [BQ](python/BQ/README.md) | 1.087 | 5.037 | 30.838 | 36.962 |
| [AS](python/AS/README.md) | 1.557 | 5.484 | 30.028 | 37.069 |
| [BT](python/BT/README.md) | 1.557 | 5.695 | 30.962 | 38.214 |
| [AM](python/AM/README.md) | 1.625 | 5.859 | 32.047 | 39.532 |
| [CO](python/CO/README.md) | 0.968 | 5.415 | 36.139 | 42.522 |
| [BY](python/BY/README.md) | 1.285 | 9.015 | 61.352 | 71.652 |
| [BD](python/BD/README.md) | 1.262 | 9.340 | 64.181 | 74.783 |

## Pass 1 medians in microseconds

| Set | Job | Size | Rows | Choices | Terms | B | C | R | D | Specialist | X |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| Familiar | [D](applications/D/README.md) | 4 | 12 | 64 | 12 | 39.084 | 39.167 | 41.875 | 164.875 | [BY](specialists/BY/README.md) | 2.209 |
| Familiar | [G](applications/G/README.md) | 4 | 16 | 256 | 64 | 97.333 | 93.667 | 160.959 | 971.708 | [CI](specialists/CI/README.md) | 5.375 |
| Familiar | [R](applications/R/README.md) | 4 | 6 | 4 | 11 | 14.958 | 16.666 | 30.791 | 7.917 | [CJ](specialists/CJ/README.md) | 1.458 |
| Familiar | [V](applications/V/README.md) | 4 | 9 | 24 | 32 | 55.500 | 58.375 | 78.000 | 90.916 | [CO](specialists/CO/README.md) | 3.125 |
| Familiar | [AA](applications/AA/README.md) | 4 | 11 | 32 | 25 | 56.667 | 54.500 | 81.834 | 122.875 | [CR](specialists/CR/README.md) | 3.750 |
| Familiar | [AE](applications/AE/README.md) | 4 | 11 | 32 | 41 | 62.125 | 60.333 | 141.750 | 86.500 | [D](specialists/D/README.md) | 2.750 |
| Familiar | [AM](applications/AM/README.md) | 4 | 8 | 8 | 12 | 40.250 | 41.084 | 46.917 | 21.917 | [G](specialists/G/README.md) | 2.208 |
| Familiar | [AN](applications/AN/README.md) | 4 | 8 | 16 | 34 | 43.625 | 42.916 | 65.083 | 40.125 | [R](specialists/R/README.md) | 3.125 |
| Familiar | [AS](applications/AS/README.md) | 4 | 9 | 16 | 27 | 73.708 | 74.959 | 87.291 | 72.208 | [V](specialists/V/README.md) | 4.041 |
| Familiar | [AY](applications/AY/README.md) | 4 | 8 | 8 | 14 | 30.500 | 27.792 | 47.791 | 26.875 | [AA](specialists/AA/README.md) | 1.709 |
| Familiar | [BD](applications/BD/README.md) | 4 | 8 | 16 | 12 | 35.042 | 33.292 | 37.500 | 19.708 | [AE](specialists/AE/README.md) | 2.125 |
| Familiar | [BH](applications/BH/README.md) | 4 | 16 | 256 | 48 | 75.333 | 60.667 | 120.500 | 1103.958 | [AM](specialists/AM/README.md) | 2.375 |
| Familiar | [BJ](applications/BJ/README.md) | 4 | 6 | 4 | 15 | 13.416 | 11.541 | 39.375 | 8.959 | [AN](specialists/AN/README.md) | 1.250 |
| Familiar | [BO](applications/BO/README.md) | 4 | 6 | 4 | 40 | 16.584 | 12.334 | 105.667 | 9.416 | [AS](specialists/AS/README.md) | 0.958 |
| Familiar | [BP](applications/BP/README.md) | 4 | 12 | 64 | 8 | 29.959 | 32.500 | 29.375 | 170.209 | [AY](specialists/AY/README.md) | 1.958 |
| Familiar | [BQ](applications/BQ/README.md) | 4 | 7 | 4 | 20 | 22.042 | 24.333 | 53.834 | 13.208 | [BD](specialists/BD/README.md) | 2.084 |
| Familiar | [BT](applications/BT/README.md) | 4 | 9 | 16 | 28 | 47.417 | 45.625 | 74.833 | 35.500 | [BH](specialists/BH/README.md) | 3.250 |
| Familiar | [BU](applications/BU/README.md) | 4 | 10 | 8 | 24 | 72.250 | 63.250 | 95.833 | 62.417 | [BJ](specialists/BJ/README.md) | 4.375 |
| Familiar | [BW](applications/BW/README.md) | 4 | 9 | 16 | 15 | 46.291 | 42.792 | 48.583 | 52.084 | [BO](specialists/BO/README.md) | 2.917 |
| Familiar | [BY](applications/BY/README.md) | 4 | 8 | 8 | 14 | 33.500 | 29.000 | 44.708 | 27.375 | [BP](specialists/BP/README.md) | 2.500 |
| Familiar | [CI](applications/CI/README.md) | 4 | 5 | 4 | 16 | 32.125 | 34.584 | 52.750 | 9.250 | [BQ](specialists/BQ/README.md) | 1.875 |
| Familiar | [CJ](applications/CJ/README.md) | 4 | 9 | 16 | 52 | 68.750 | 66.458 | 129.833 | 72.792 | [BT](specialists/BT/README.md) | 3.167 |
| Familiar | [CO](applications/CO/README.md) | 4 | 6 | 4 | 20 | 16.041 | 19.125 | 56.208 | 8.875 | [BU](specialists/BU/README.md) | 1.084 |
| Familiar | [CR](applications/CR/README.md) | 4 | 8 | 8 | 11 | 26.458 | 25.583 | 37.042 | 24.209 | [BW](specialists/BW/README.md) | 1.959 |
| Familiar | [D](applications/D/README.md) | 96 | 288 | 884,736 | 12 | 53.541 | 51.292 | 235.875 | — | [BY](specialists/BY/README.md) | 20.000 |
| Familiar | [G](applications/G/README.md) | 96 | 384 | 84,934,656 | 64 | 128.459 | 122.292 | 728.792 | — | [CI](specialists/CI/README.md) | 60.042 |
| Familiar | [R](applications/R/README.md) | 96 | 126 | 13,824 | 11 | 38.584 | 35.542 | 134.125 | — | [CJ](specialists/CJ/README.md) | 8.875 |
| Familiar | [V](applications/V/README.md) | 96 | 216 | 331,776 | 32 | 86.666 | 87.250 | 258.250 | — | [CO](specialists/CO/README.md) | 24.542 |
| Familiar | [AA](applications/AA/README.md) | 96 | 264 | 10,616,832 | 25 | 91.750 | 96.958 | 394.000 | — | [CR](specialists/CR/README.md) | 31.042 |
| Familiar | [AE](applications/AE/README.md) | 96 | 252 | 5,308,416 | 41 | 94.167 | 90.459 | 335.875 | — | [D](specialists/D/README.md) | 19.125 |
| Familiar | [AM](applications/AM/README.md) | 96 | 152 | 393,216 | 12 | 67.875 | 71.208 | 180.917 | — | [G](specialists/G/README.md) | 12.000 |
| Familiar | [AN](applications/AN/README.md) | 96 | 192 | 9,216 | 34 | 61.792 | 61.208 | 388.917 | — | [R](specialists/R/README.md) | 18.458 |
| Familiar | [AS](applications/AS/README.md) | 96 | 188 | 1,769,472 | 27 | 108.500 | 111.042 | 321.791 | — | [V](specialists/V/README.md) | 26.750 |
| Familiar | [AY](applications/AY/README.md) | 96 | 192 | 2,654,208 | 14 | 60.125 | 52.458 | 166.458 | — | [AA](specialists/AA/README.md) | 10.500 |
| Familiar | [BD](applications/BD/README.md) | 96 | 192 | 9,216 | 12 | 57.125 | 56.458 | 311.250 | — | [AE](specialists/AE/README.md) | 21.166 |
| Familiar | [BH](applications/BH/README.md) | 96 | 384 | 84,934,656 | 48 | 80.500 | 71.708 | 247.250 | — | [AM](specialists/AM/README.md) | 11.583 |
| Familiar | [BJ](applications/BJ/README.md) | 96 | 126 | 13,824 | 15 | 45.584 | 43.750 | 127.584 | — | [AN](specialists/AN/README.md) | 7.250 |
| Familiar | [BO](applications/BO/README.md) | 96 | 120 | 12,288 | 40 | 81.834 | 76.125 | 225.875 | — | [AS](specialists/AS/README.md) | 9.583 |
| Familiar | [BP](applications/BP/README.md) | 96 | 288 | 884,736 | 8 | 44.042 | 47.459 | 195.209 | — | [AY](specialists/AY/README.md) | 19.375 |
| Familiar | [BQ](applications/BQ/README.md) | 96 | 138 | 165,888 | 20 | 63.583 | 57.292 | 165.958 | — | [BD](specialists/BD/README.md) | 11.125 |
| Familiar | [BT](applications/BT/README.md) | 96 | 198 | 55,296 | 28 | 76.084 | 75.917 | 324.250 | — | [BH](specialists/BH/README.md) | 26.459 |
| Familiar | [BU](applications/BU/README.md) | 96 | 165 | 2,654,208 | 24 | 140.750 | 127.750 | 312.709 | — | [BJ](specialists/BJ/README.md) | 27.041 |
| Familiar | [BW](applications/BW/README.md) | 96 | 200 | 3,538,944 | 15 | 71.667 | 64.792 | 212.375 | — | [BO](specialists/BO/README.md) | 16.916 |
| Familiar | [BY](applications/BY/README.md) | 96 | 182 | 884,736 | 14 | 57.792 | 57.292 | 167.416 | — | [BP](specialists/BP/README.md) | 13.334 |
| Familiar | [CI](applications/CI/README.md) | 96 | 108 | 1,152 | 16 | 58.500 | 61.833 | 259.292 | — | [BQ](specialists/BQ/README.md) | 25.000 |
| Familiar | [CJ](applications/CJ/README.md) | 96 | 216 | 221,184 | 52 | 104.417 | 103.958 | 499.834 | — | [BT](specialists/BT/README.md) | 27.417 |
| Familiar | [CO](applications/CO/README.md) | 96 | 132 | 27,648 | 20 | 49.375 | 51.416 | 167.334 | — | [BU](specialists/BU/README.md) | 8.417 |
| Familiar | [CR](applications/CR/README.md) | 96 | 180 | 1,327,104 | 11 | 54.125 | 51.542 | 163.125 | — | [BW](specialists/BW/README.md) | 14.542 |
| Familiar | [D](applications/D/README.md) | 8192 | 24576 | 549,755,813,888 | 12 | 1181.666 | 1180.958 | 17672.833 | — | [BY](specialists/BY/README.md) | 1572.625 |
| Familiar | [G](applications/G/README.md) | 8192 | 32768 | 4,503,599,627,370,496 | 64 | 2538.375 | 2503.000 | 51026.750 | — | [CI](specialists/CI/README.md) | 4600.041 |
| Familiar | [R](applications/R/README.md) | 8192 | 10752 | 8,589,934,592 | 11 | 591.917 | 578.709 | 9311.625 | — | [CJ](specialists/CJ/README.md) | 641.500 |
| Familiar | [V](applications/V/README.md) | 8192 | 18432 | 206,158,430,208 | 32 | 2525.125 | 2401.292 | 16211.208 | — | [CO](specialists/CO/README.md) | 2143.208 |
| Familiar | [AA](applications/AA/README.md) | 8192 | 22528 | 562,949,953,421,312 | 25 | 1855.458 | 1873.208 | 28499.708 | — | [CR](specialists/CR/README.md) | 2324.041 |
| Familiar | [AE](applications/AE/README.md) | 8192 | 21504 | 281,474,976,710,656 | 41 | 1165.042 | 1153.834 | 17979.125 | — | [D](specialists/D/README.md) | 1344.250 |
| Familiar | [AM](applications/AM/README.md) | 8192 | 12972 | 20,872,912,224,256 | 12 | 848.125 | 900.750 | 12186.375 | — | [G](specialists/G/README.md) | 887.417 |
| Familiar | [AN](applications/AN/README.md) | 8192 | 16384 | 67,108,864 | 34 | 1403.875 | 1407.375 | 29161.000 | — | [R](specialists/R/README.md) | 1195.125 |
| Familiar | [AS](applications/AS/README.md) | 8192 | 16043 | 93,836,445,483,008 | 27 | 1862.292 | 2054.584 | 21177.750 | — | [V](specialists/V/README.md) | 1872.916 |
| Familiar | [AY](applications/AY/README.md) | 8192 | 16384 | 140,737,488,355,328 | 14 | 841.917 | 789.958 | 10457.833 | — | [AA](specialists/AA/README.md) | 864.833 |
| Familiar | [BD](applications/BD/README.md) | 8192 | 16384 | 67,108,864 | 12 | 1861.208 | 1816.541 | 24309.250 | — | [AE](specialists/AE/README.md) | 1695.042 |
| Familiar | [BH](applications/BH/README.md) | 8192 | 32768 | 4,503,599,627,370,496 | 48 | 835.000 | 819.875 | 11539.417 | — | [AM](specialists/AM/README.md) | 813.750 |
| Familiar | [BJ](applications/BJ/README.md) | 8192 | 10752 | 8,589,934,592 | 15 | 453.917 | 455.834 | 7669.167 | — | [AN](specialists/AN/README.md) | 478.792 |
| Familiar | [BO](applications/BO/README.md) | 8192 | 10241 | 7,642,955,776 | 40 | 726.417 | 696.000 | 10400.708 | — | [AS](specialists/AS/README.md) | 628.917 |
| Familiar | [BP](applications/BP/README.md) | 8192 | 24576 | 549,755,813,888 | 8 | 967.209 | 969.083 | 15009.166 | — | [AY](specialists/AY/README.md) | 1558.792 |
| Familiar | [BQ](applications/BQ/README.md) | 8192 | 11776 | 8,796,093,022,208 | 20 | 659.750 | 678.250 | 10627.167 | — | [BD](specialists/BD/README.md) | 954.000 |
| Familiar | [BT](applications/BT/README.md) | 8192 | 16896 | 34,359,738,368 | 28 | 1468.166 | 1570.917 | 22778.958 | — | [BH](specialists/BH/README.md) | 2101.083 |
| Familiar | [BU](applications/BU/README.md) | 8192 | 14081 | 1,027,322,092,342,738,944 | 24 | 1043.375 | 1050.959 | 19242.791 | — | [BJ](specialists/BJ/README.md) | 1889.583 |
| Familiar | [BW](applications/BW/README.md) | 8192 | 17067 | 187,672,890,966,016 | 15 | 1129.042 | 1092.417 | 15761.833 | — | [BO](specialists/BO/README.md) | 1438.875 |
| Familiar | [BY](applications/BY/README.md) | 8192 | 15530 | 46,901,042,872,320 | 14 | 702.000 | 702.875 | 10599.000 | — | [BP](specialists/BP/README.md) | 943.750 |
| Familiar | [CI](applications/CI/README.md) | 8192 | 9216 | 8,388,608 | 16 | 1721.417 | 1456.250 | 19012.834 | — | [BQ](specialists/BQ/README.md) | 2025.875 |
| Familiar | [CJ](applications/CJ/README.md) | 8192 | 18432 | 137,438,953,472 | 52 | 1849.042 | 1786.167 | 33450.125 | — | [BT](specialists/BT/README.md) | 2173.917 |
| Familiar | [CO](applications/CO/README.md) | 8192 | 11264 | 17,179,869,184 | 20 | 616.000 | 686.625 | 9766.125 | — | [BU](specialists/BU/README.md) | 619.458 |
| Familiar | [CR](applications/CR/README.md) | 8192 | 15360 | 70,368,744,177,664 | 11 | 681.709 | 672.583 | 10688.083 | — | [BW](specialists/BW/README.md) | 1065.458 |
| Reserved | [D](new/D/README.md) | 4 | 6 | 4 | 8 | 13.375 | 11.542 | 24.000 | 10.708 | — | — |
| Reserved | [G](new/G/README.md) | 4 | 12 | 64 | 10 | 32.500 | 28.667 | 32.167 | 122.125 | — | — |
| Reserved | [R](new/R/README.md) | 4 | 7 | 8 | 50 | 67.083 | 72.125 | 135.625 | 29.083 | — | — |
| Reserved | [V](new/V/README.md) | 4 | 7 | 4 | 18 | 20.333 | 16.708 | 58.625 | 14.917 | — | — |
| Reserved | [AA](new/AA/README.md) | 4 | 5 | 4 | 49 | 53.250 | 52.000 | 130.083 | 10.833 | — | — |
| Reserved | [AE](new/AE/README.md) | 4 | 9 | 16 | 64 | 70.500 | 66.375 | 169.041 | 50.375 | — | — |
| Reserved | [AM](new/AM/README.md) | 4 | 8 | 16 | 64 | 64.208 | 63.334 | 121.000 | 35.416 | — | — |
| Reserved | [AN](new/AN/README.md) | 4 | 6 | 4 | 28 | 14.834 | 15.333 | 72.208 | 9.875 | — | — |
| Reserved | [AS](new/AS/README.md) | 4 | 8 | 16 | 49 | 66.875 | 69.666 | 117.083 | 48.375 | — | — |
| Reserved | [AY](new/AY/README.md) | 4 | 6 | 8 | 64 | 90.292 | 87.042 | 156.334 | 33.584 | — | — |
| Reserved | [BD](new/BD/README.md) | 4 | 8 | 16 | 32 | 48.500 | 48.292 | 68.416 | 40.917 | — | — |
| Reserved | [BH](new/BH/README.md) | 4 | 12 | 64 | 36 | 44.583 | 35.042 | 75.416 | 300.000 | — | — |
| Reserved | [BJ](new/BJ/README.md) | 4 | 5 | 4 | 58 | 42.959 | 38.250 | 125.334 | 16.584 | — | — |
| Reserved | [BO](new/BO/README.md) | 4 | 6 | 4 | 36 | 22.709 | 23.667 | 75.209 | 15.167 | — | — |
| Reserved | [BP](new/BP/README.md) | 4 | 16 | 256 | 31 | 80.625 | 82.750 | 123.417 | 1051.333 | — | — |
| Reserved | [BQ](new/BQ/README.md) | 4 | 6 | 4 | 54 | 16.000 | 17.459 | 134.584 | 13.083 | — | — |
| Reserved | [BT](new/BT/README.md) | 4 | 6 | 4 | 32 | 26.875 | 34.250 | 97.125 | 15.083 | — | — |
| Reserved | [BU](new/BU/README.md) | 4 | 9 | 16 | 64 | 100.500 | 98.000 | 202.125 | 72.958 | — | — |
| Reserved | [BW](new/BW/README.md) | 4 | 12 | 64 | 64 | 83.833 | 80.000 | 140.000 | 277.125 | — | — |
| Reserved | [BY](new/BY/README.md) | 4 | 5 | 4 | 52 | 36.708 | 42.333 | 116.625 | 13.000 | — | — |
| Reserved | [CI](new/CI/README.md) | 4 | 6 | 4 | 15 | 13.250 | 11.042 | 32.667 | 9.166 | — | — |
| Reserved | [CJ](new/CJ/README.md) | 4 | 6 | 4 | 19 | 30.208 | 28.584 | 50.666 | 18.000 | — | — |
| Reserved | [CO](new/CO/README.md) | 4 | 6 | 4 | 36 | 28.458 | 25.542 | 77.250 | 13.250 | — | — |
| Reserved | [CR](new/CR/README.md) | 4 | 5 | 4 | 48 | 32.750 | 28.459 | 90.792 | 17.125 | — | — |
| Reserved | [D](new/D/README.md) | 96 | 123 | 6,912 | 8 | 31.750 | 31.833 | 99.583 | — | — | — |
| Reserved | [G](new/G/README.md) | 96 | 288 | 884,736 | 10 | 44.292 | 40.417 | 227.000 | — | — | — |
| Reserved | [R](new/R/README.md) | 96 | 156 | 55,296 | 50 | 137.417 | 140.875 | 480.667 | — | — | — |
| Reserved | [V](new/V/README.md) | 96 | 140 | 221,184 | 18 | 63.583 | 58.000 | 147.625 | — | — | — |
| Reserved | [AA](new/AA/README.md) | 96 | 120 | 2,304 | 49 | 126.083 | 121.042 | 667.583 | — | — | — |
| Reserved | [AE](new/AE/README.md) | 96 | 216 | 221,184 | 64 | 111.042 | 112.750 | 700.666 | — | — | — |
| Reserved | [AM](new/AM/README.md) | 96 | 192 | 9,216 | 64 | 98.459 | 94.209 | 556.792 | — | — | — |
| Reserved | [AN](new/AN/README.md) | 96 | 132 | 27,648 | 28 | 63.083 | 58.625 | 157.375 | — | — | — |
| Reserved | [AS](new/AS/README.md) | 96 | 192 | 9,216 | 49 | 73.792 | 79.666 | 545.750 | — | — | — |
| Reserved | [AY](new/AY/README.md) | 96 | 144 | 4,608 | 64 | 146.458 | 157.000 | 748.750 | — | — | — |
| Reserved | [BD](new/BD/README.md) | 96 | 192 | 9,216 | 32 | 74.125 | 72.000 | 445.584 | — | — | — |
| Reserved | [BH](new/BH/README.md) | 96 | 288 | 884,736 | 36 | 56.333 | 43.833 | 259.125 | — | — | — |
| Reserved | [BJ](new/BJ/README.md) | 96 | 120 | 2,304 | 58 | 86.042 | 86.500 | 345.750 | — | — | — |
| Reserved | [BO](new/BO/README.md) | 96 | 105 | 1,728 | 36 | 60.833 | 52.958 | 187.917 | — | — | — |
| Reserved | [BP](new/BP/README.md) | 96 | 384 | 84,934,656 | 31 | 105.250 | 109.084 | 417.625 | — | — | — |
| Reserved | [BQ](new/BQ/README.md) | 96 | 110 | 3,840 | 54 | 71.042 | 69.917 | 299.334 | — | — | — |
| Reserved | [BT](new/BT/README.md) | 96 | 110 | 2,304 | 32 | 94.209 | 93.791 | 250.416 | — | — | — |
| Reserved | [BU](new/BU/README.md) | 96 | 208 | 147,456 | 64 | 167.541 | 151.500 | 784.625 | — | — | — |
| Reserved | [BW](new/BW/README.md) | 96 | 288 | 884,736 | 64 | 113.583 | 110.541 | 582.500 | — | — | — |
| Reserved | [BY](new/BY/README.md) | 96 | 134 | 3,648 | 52 | 116.375 | 143.250 | 410.333 | — | — | — |
| Reserved | [CI](new/CI/README.md) | 96 | 128 | 23,040 | 15 | 34.750 | 26.625 | 117.917 | — | — | — |
| Reserved | [CJ](new/CJ/README.md) | 96 | 132 | 27,648 | 19 | 63.166 | 54.583 | 176.208 | — | — | — |
| Reserved | [CO](new/CO/README.md) | 96 | 126 | 13,824 | 36 | 72.250 | 72.166 | 260.625 | — | — | — |
| Reserved | [CR](new/CR/README.md) | 96 | 108 | 1,152 | 48 | 73.833 | 69.375 | 270.250 | — | — | — |
| Reserved | [D](new/D/README.md) | 8192 | 10496 | 4,294,967,296 | 8 | 274.792 | 274.084 | 6151.500 | — | — | — |
| Reserved | [G](new/G/README.md) | 8192 | 24576 | 549,755,813,888 | 10 | 1029.500 | 1036.583 | 16955.167 | — | — | — |
| Reserved | [R](new/R/README.md) | 8192 | 13312 | 34,359,738,368 | 50 | 4281.500 | 3859.417 | 30820.250 | — | — | — |
| Reserved | [V](new/V/README.md) | 8192 | 11947 | 11,733,850,652,672 | 18 | 565.709 | 564.667 | 8283.792 | — | — | — |
| Reserved | [AA](new/AA/README.md) | 8192 | 10240 | 16,777,216 | 49 | 4340.541 | 3519.166 | 48018.291 | — | — | — |
| Reserved | [AE](new/AE/README.md) | 8192 | 18432 | 137,438,953,472 | 64 | 1940.291 | 1992.208 | 49928.417 | — | — | — |
| Reserved | [AM](new/AM/README.md) | 8192 | 16384 | 67,108,864 | 64 | 2424.125 | 2550.291 | 40645.209 | — | — | — |
| Reserved | [AN](new/AN/README.md) | 8192 | 11264 | 17,179,869,184 | 28 | 904.500 | 738.625 | 7166.625 | — | — | — |
| Reserved | [AS](new/AS/README.md) | 8192 | 16384 | 67,108,864 | 49 | 1714.875 | 1858.917 | 39087.375 | — | — | — |
| Reserved | [AY](new/AY/README.md) | 8192 | 12288 | 33,554,432 | 64 | 4855.250 | 4007.250 | 52069.125 | — | — | — |
| Reserved | [BD](new/BD/README.md) | 8192 | 16384 | 67,108,864 | 32 | 1493.917 | 1478.834 | 32171.208 | — | — | — |
| Reserved | [BH](new/BH/README.md) | 8192 | 24576 | 549,755,813,888 | 36 | 827.042 | 815.083 | 16447.542 | — | — | — |
| Reserved | [BJ](new/BJ/README.md) | 8192 | 10240 | 16,777,216 | 58 | 1439.750 | 1544.375 | 19708.750 | — | — | — |
| Reserved | [BO](new/BO/README.md) | 8192 | 8960 | 1,073,741,824 | 36 | 599.250 | 591.208 | 9609.458 | — | — | — |
| Reserved | [BP](new/BP/README.md) | 8192 | 32768 | 4,503,599,627,370,496 | 31 | 2282.625 | 2411.083 | 27899.333 | — | — | — |
| Reserved | [BQ](new/BQ/README.md) | 8192 | 9340 | 2,203,320,320 | 54 | 1202.125 | 957.541 | 14589.666 | — | — | — |
| Reserved | [BT](new/BT/README.md) | 8192 | 9344 | 1,073,741,824 | 32 | 2298.625 | 2173.125 | 13524.041 | — | — | — |
| Reserved | [BU](new/BU/README.md) | 8192 | 17750 | 91,670,708,224 | 64 | 5317.833 | 4398.125 | 53374.333 | — | — | — |
| Reserved | [BW](new/BW/README.md) | 8192 | 24576 | 549,755,813,888 | 64 | 3004.500 | 3046.166 | 39508.250 | — | — | — |
| Reserved | [BY](new/BY/README.md) | 8192 | 11468 | 26,836,992 | 52 | 4793.083 | 5475.833 | 29277.375 | — | — | — |
| Reserved | [CI](new/CI/README.md) | 8192 | 10855 | 13,748,928,512 | 15 | 435.083 | 432.625 | 7669.083 | — | — | — |
| Reserved | [CJ](new/CJ/README.md) | 8192 | 11264 | 17,179,869,184 | 19 | 635.833 | 636.792 | 11404.625 | — | — | — |
| Reserved | [CO](new/CO/README.md) | 8192 | 10752 | 8,589,934,592 | 36 | 908.208 | 907.084 | 16469.500 | — | — | — |
| Reserved | [CR](new/CR/README.md) | 8192 | 9216 | 8,388,608 | 48 | 1196.125 | 1189.792 | 15717.584 | — | — | — |

## Pass 2 medians in microseconds

| Set | Job | Size | Rows | Choices | Terms | B | C | R | D | Specialist | X |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| Familiar | [D](applications/D/README.md) | 4 | 12 | 64 | 12 | 57.500 | 51.084 | 45.667 | 158.916 | [BY](specialists/BY/README.md) | 2.167 |
| Familiar | [G](applications/G/README.md) | 4 | 16 | 256 | 64 | 101.541 | 95.834 | 158.125 | 811.542 | [CI](specialists/CI/README.md) | 4.875 |
| Familiar | [R](applications/R/README.md) | 4 | 6 | 4 | 11 | 15.000 | 16.500 | 31.542 | 7.292 | [CJ](specialists/CJ/README.md) | 1.292 |
| Familiar | [V](applications/V/README.md) | 4 | 9 | 24 | 32 | 56.709 | 58.042 | 76.333 | 78.417 | [CO](specialists/CO/README.md) | 2.416 |
| Familiar | [AA](applications/AA/README.md) | 4 | 11 | 32 | 25 | 58.125 | 69.125 | 84.792 | 106.917 | [CR](specialists/CR/README.md) | 3.625 |
| Familiar | [AE](applications/AE/README.md) | 4 | 11 | 32 | 41 | 67.125 | 59.083 | 141.416 | 73.291 | [D](specialists/D/README.md) | 2.417 |
| Familiar | [AM](applications/AM/README.md) | 4 | 8 | 8 | 12 | 53.625 | 47.333 | 53.500 | 22.667 | [G](specialists/G/README.md) | 2.375 |
| Familiar | [AN](applications/AN/README.md) | 4 | 8 | 16 | 34 | 43.833 | 45.125 | 67.583 | 35.834 | [R](specialists/R/README.md) | 3.500 |
| Familiar | [AS](applications/AS/README.md) | 4 | 9 | 16 | 27 | 73.375 | 73.542 | 86.334 | 61.542 | [V](specialists/V/README.md) | 3.584 |
| Familiar | [AY](applications/AY/README.md) | 4 | 8 | 8 | 14 | 32.209 | 27.875 | 47.875 | 23.041 | [AA](specialists/AA/README.md) | 1.542 |
| Familiar | [BD](applications/BD/README.md) | 4 | 8 | 16 | 12 | 34.833 | 34.542 | 36.333 | 16.291 | [AE](specialists/AE/README.md) | 1.666 |
| Familiar | [BH](applications/BH/README.md) | 4 | 16 | 256 | 48 | 78.958 | 62.792 | 116.667 | 886.792 | [AM](specialists/AM/README.md) | 2.041 |
| Familiar | [BJ](applications/BJ/README.md) | 4 | 6 | 4 | 15 | 13.875 | 10.875 | 39.500 | 7.833 | [AN](specialists/AN/README.md) | 0.708 |
| Familiar | [BO](applications/BO/README.md) | 4 | 6 | 4 | 40 | 15.125 | 10.500 | 101.458 | 7.541 | [AS](specialists/AS/README.md) | 0.750 |
| Familiar | [BP](applications/BP/README.md) | 4 | 12 | 64 | 8 | 33.167 | 34.250 | 29.417 | 144.125 | [AY](specialists/AY/README.md) | 1.875 |
| Familiar | [BQ](applications/BQ/README.md) | 4 | 7 | 4 | 20 | 21.166 | 21.958 | 53.250 | 11.042 | [BD](specialists/BD/README.md) | 1.625 |
| Familiar | [BT](applications/BT/README.md) | 4 | 9 | 16 | 28 | 47.292 | 43.667 | 79.792 | 32.125 | [BH](specialists/BH/README.md) | 3.292 |
| Familiar | [BU](applications/BU/README.md) | 4 | 10 | 8 | 24 | 75.292 | 64.291 | 95.584 | 52.333 | [BJ](specialists/BJ/README.md) | 3.792 |
| Familiar | [BW](applications/BW/README.md) | 4 | 9 | 16 | 15 | 44.625 | 40.875 | 47.500 | 41.833 | [BO](specialists/BO/README.md) | 2.292 |
| Familiar | [BY](applications/BY/README.md) | 4 | 8 | 8 | 14 | 32.417 | 29.083 | 42.125 | 22.125 | [BP](specialists/BP/README.md) | 1.833 |
| Familiar | [CI](applications/CI/README.md) | 4 | 5 | 4 | 16 | 34.958 | 34.000 | 54.958 | 8.250 | [BQ](specialists/BQ/README.md) | 2.375 |
| Familiar | [CJ](applications/CJ/README.md) | 4 | 9 | 16 | 52 | 69.916 | 66.500 | 130.708 | 61.375 | [BT](specialists/BT/README.md) | 2.500 |
| Familiar | [CO](applications/CO/README.md) | 4 | 6 | 4 | 20 | 18.083 | 19.208 | 62.042 | 8.292 | [BU](specialists/BU/README.md) | 0.958 |
| Familiar | [CR](applications/CR/README.md) | 4 | 8 | 8 | 11 | 27.250 | 26.708 | 38.333 | 19.750 | [BW](specialists/BW/README.md) | 1.542 |
| Familiar | [D](applications/D/README.md) | 96 | 288 | 884,736 | 12 | 54.667 | 53.250 | 238.625 | — | [BY](specialists/BY/README.md) | 15.750 |
| Familiar | [G](applications/G/README.md) | 96 | 384 | 84,934,656 | 64 | 138.709 | 135.209 | 754.250 | — | [CI](specialists/CI/README.md) | 46.167 |
| Familiar | [R](applications/R/README.md) | 96 | 126 | 13,824 | 11 | 43.541 | 38.708 | 147.292 | — | [CJ](specialists/CJ/README.md) | 7.125 |
| Familiar | [V](applications/V/README.md) | 96 | 216 | 331,776 | 32 | 86.208 | 89.833 | 279.083 | — | [CO](specialists/CO/README.md) | 17.167 |
| Familiar | [AA](applications/AA/README.md) | 96 | 264 | 10,616,832 | 25 | 104.875 | 104.167 | 434.000 | — | [CR](specialists/CR/README.md) | 23.292 |
| Familiar | [AE](applications/AE/README.md) | 96 | 252 | 5,308,416 | 41 | 97.583 | 90.583 | 345.000 | — | [D](specialists/D/README.md) | 13.958 |
| Familiar | [AM](applications/AM/README.md) | 96 | 152 | 393,216 | 12 | 66.375 | 69.875 | 193.667 | — | [G](specialists/G/README.md) | 9.625 |
| Familiar | [AN](applications/AN/README.md) | 96 | 192 | 9,216 | 34 | 70.458 | 73.167 | 429.083 | — | [R](specialists/R/README.md) | 20.625 |
| Familiar | [AS](applications/AS/README.md) | 96 | 188 | 1,769,472 | 27 | 114.875 | 115.292 | 349.125 | — | [V](specialists/V/README.md) | 22.583 |
| Familiar | [AY](applications/AY/README.md) | 96 | 192 | 2,654,208 | 14 | 65.708 | 53.542 | 170.250 | — | [AA](specialists/AA/README.md) | 8.417 |
| Familiar | [BD](applications/BD/README.md) | 96 | 192 | 9,216 | 12 | 61.000 | 61.792 | 323.417 | — | [AE](specialists/AE/README.md) | 15.792 |
| Familiar | [BH](applications/BH/README.md) | 96 | 384 | 84,934,656 | 48 | 103.166 | 86.375 | 284.875 | — | [AM](specialists/AM/README.md) | 11.292 |
| Familiar | [BJ](applications/BJ/README.md) | 96 | 126 | 13,824 | 15 | 46.125 | 47.083 | 135.000 | — | [AN](specialists/AN/README.md) | 5.875 |
| Familiar | [BO](applications/BO/README.md) | 96 | 120 | 12,288 | 40 | 83.417 | 73.750 | 227.542 | — | [AS](specialists/AS/README.md) | 8.041 |
| Familiar | [BP](applications/BP/README.md) | 96 | 288 | 884,736 | 8 | 47.459 | 46.208 | 206.542 | — | [AY](specialists/AY/README.md) | 12.625 |
| Familiar | [BQ](applications/BQ/README.md) | 96 | 138 | 165,888 | 20 | 62.750 | 60.542 | 171.209 | — | [BD](specialists/BD/README.md) | 8.250 |
| Familiar | [BT](applications/BT/README.md) | 96 | 198 | 55,296 | 28 | 85.250 | 77.542 | 342.458 | — | [BH](specialists/BH/README.md) | 25.875 |
| Familiar | [BU](applications/BU/README.md) | 96 | 165 | 2,654,208 | 24 | 140.708 | 129.417 | 328.917 | — | [BJ](specialists/BJ/README.md) | 23.041 |
| Familiar | [BW](applications/BW/README.md) | 96 | 200 | 3,538,944 | 15 | 69.541 | 67.208 | 223.709 | — | [BO](specialists/BO/README.md) | 13.916 |
| Familiar | [BY](applications/BY/README.md) | 96 | 182 | 884,736 | 14 | 57.375 | 54.667 | 160.250 | — | [BP](specialists/BP/README.md) | 9.917 |
| Familiar | [CI](applications/CI/README.md) | 96 | 108 | 1,152 | 16 | 63.042 | 65.500 | 272.375 | — | [BQ](specialists/BQ/README.md) | 23.584 |
| Familiar | [CJ](applications/CJ/README.md) | 96 | 216 | 221,184 | 52 | 112.875 | 113.292 | 525.125 | — | [BT](specialists/BT/README.md) | 19.667 |
| Familiar | [CO](applications/CO/README.md) | 96 | 132 | 27,648 | 20 | 51.959 | 50.709 | 170.417 | — | [BU](specialists/BU/README.md) | 6.542 |
| Familiar | [CR](applications/CR/README.md) | 96 | 180 | 1,327,104 | 11 | 54.542 | 53.500 | 163.542 | — | [BW](specialists/BW/README.md) | 10.833 |
| Familiar | [D](applications/D/README.md) | 8192 | 24576 | 549,755,813,888 | 12 | 1241.166 | 1239.917 | 17665.292 | — | [BY](specialists/BY/README.md) | 1221.458 |
| Familiar | [G](applications/G/README.md) | 8192 | 32768 | 4,503,599,627,370,496 | 64 | 3018.167 | 2927.333 | 54947.542 | — | [CI](specialists/CI/README.md) | 3681.458 |
| Familiar | [R](applications/R/README.md) | 8192 | 10752 | 8,589,934,592 | 11 | 612.667 | 592.208 | 10234.125 | — | [CJ](specialists/CJ/README.md) | 494.125 |
| Familiar | [V](applications/V/README.md) | 8192 | 18432 | 206,158,430,208 | 32 | 2337.709 | 2248.125 | 17318.917 | — | [CO](specialists/CO/README.md) | 1509.750 |
| Familiar | [AA](applications/AA/README.md) | 8192 | 22528 | 562,949,953,421,312 | 25 | 1977.375 | 1997.583 | 29410.000 | — | [CR](specialists/CR/README.md) | 1877.625 |
| Familiar | [AE](applications/AE/README.md) | 8192 | 21504 | 281,474,976,710,656 | 41 | 1227.625 | 1220.708 | 18637.375 | — | [D](specialists/D/README.md) | 1025.584 |
| Familiar | [AM](applications/AM/README.md) | 8192 | 12972 | 20,872,912,224,256 | 12 | 956.042 | 974.916 | 13473.292 | — | [G](specialists/G/README.md) | 703.959 |
| Familiar | [AN](applications/AN/README.md) | 8192 | 16384 | 67,108,864 | 34 | 1558.083 | 1560.208 | 29671.417 | — | [R](specialists/R/README.md) | 1237.958 |
| Familiar | [AS](applications/AS/README.md) | 8192 | 16043 | 93,836,445,483,008 | 27 | 2032.834 | 2234.334 | 22298.042 | — | [V](specialists/V/README.md) | 1603.709 |
| Familiar | [AY](applications/AY/README.md) | 8192 | 16384 | 140,737,488,355,328 | 14 | 893.667 | 823.875 | 11291.459 | — | [AA](specialists/AA/README.md) | 619.291 |
| Familiar | [BD](applications/BD/README.md) | 8192 | 16384 | 67,108,864 | 12 | 1934.875 | 1896.166 | 25365.250 | — | [AE](specialists/AE/README.md) | 1192.833 |
| Familiar | [BH](applications/BH/README.md) | 8192 | 32768 | 4,503,599,627,370,496 | 48 | 812.834 | 798.166 | 12264.791 | — | [AM](specialists/AM/README.md) | 683.250 |
| Familiar | [BJ](applications/BJ/README.md) | 8192 | 10752 | 8,589,934,592 | 15 | 465.958 | 469.917 | 8183.542 | — | [AN](specialists/AN/README.md) | 392.041 |
| Familiar | [BO](applications/BO/README.md) | 8192 | 10241 | 7,642,955,776 | 40 | 746.500 | 735.167 | 11114.208 | — | [AS](specialists/AS/README.md) | 581.209 |
| Familiar | [BP](applications/BP/README.md) | 8192 | 24576 | 549,755,813,888 | 8 | 1113.625 | 1175.250 | 16789.667 | — | [AY](specialists/AY/README.md) | 1165.000 |
| Familiar | [BQ](applications/BQ/README.md) | 8192 | 11776 | 8,796,093,022,208 | 20 | 685.750 | 659.459 | 11053.208 | — | [BD](specialists/BD/README.md) | 642.166 |
| Familiar | [BT](applications/BT/README.md) | 8192 | 16896 | 34,359,738,368 | 28 | 1613.416 | 1812.209 | 23727.500 | — | [BH](specialists/BH/README.md) | 2150.583 |
| Familiar | [BU](applications/BU/README.md) | 8192 | 14081 | 1,027,322,092,342,738,944 | 24 | 1194.041 | 1212.792 | 20598.458 | — | [BJ](specialists/BJ/README.md) | 1579.667 |
| Familiar | [BW](applications/BW/README.md) | 8192 | 17067 | 187,672,890,966,016 | 15 | 947.875 | 947.917 | 15368.917 | — | [BO](specialists/BO/README.md) | 1046.417 |
| Familiar | [BY](applications/BY/README.md) | 8192 | 15530 | 46,901,042,872,320 | 14 | 750.291 | 745.041 | 10972.042 | — | [BP](specialists/BP/README.md) | 731.417 |
| Familiar | [CI](applications/CI/README.md) | 8192 | 9216 | 8,388,608 | 16 | 2185.334 | 2190.500 | 25331.250 | — | [BQ](specialists/BQ/README.md) | 1878.750 |
| Familiar | [CJ](applications/CJ/README.md) | 8192 | 18432 | 137,438,953,472 | 52 | 1951.458 | 1945.375 | 34786.375 | — | [BT](specialists/BT/README.md) | 1463.625 |
| Familiar | [CO](applications/CO/README.md) | 8192 | 11264 | 17,179,869,184 | 20 | 687.875 | 799.458 | 10488.875 | — | [BU](specialists/BU/README.md) | 504.125 |
| Familiar | [CR](applications/CR/README.md) | 8192 | 15360 | 70,368,744,177,664 | 11 | 724.542 | 723.875 | 11369.250 | — | [BW](specialists/BW/README.md) | 804.375 |
| Reserved | [D](new/D/README.md) | 4 | 6 | 4 | 8 | 14.208 | 11.542 | 24.917 | 8.833 | — | — |
| Reserved | [G](new/G/README.md) | 4 | 12 | 64 | 10 | 30.291 | 27.541 | 31.375 | 94.417 | — | — |
| Reserved | [R](new/R/README.md) | 4 | 7 | 8 | 50 | 68.625 | 72.125 | 138.834 | 25.333 | — | — |
| Reserved | [V](new/V/README.md) | 4 | 7 | 4 | 18 | 20.375 | 15.667 | 56.583 | 12.542 | — | — |
| Reserved | [AA](new/AA/README.md) | 4 | 5 | 4 | 49 | 53.500 | 51.917 | 136.000 | 9.208 | — | — |
| Reserved | [AE](new/AE/README.md) | 4 | 9 | 16 | 64 | 91.375 | 71.250 | 202.959 | 44.667 | — | — |
| Reserved | [AM](new/AM/README.md) | 4 | 8 | 16 | 64 | 78.000 | 79.917 | 128.125 | 30.042 | — | — |
| Reserved | [AN](new/AN/README.md) | 4 | 6 | 4 | 28 | 15.250 | 15.417 | 70.833 | 8.459 | — | — |
| Reserved | [AS](new/AS/README.md) | 4 | 8 | 16 | 49 | 56.250 | 62.000 | 112.167 | 36.083 | — | — |
| Reserved | [AY](new/AY/README.md) | 4 | 6 | 8 | 64 | 91.209 | 87.458 | 164.875 | 28.792 | — | — |
| Reserved | [BD](new/BD/README.md) | 4 | 8 | 16 | 32 | 47.500 | 46.792 | 72.375 | 37.209 | — | — |
| Reserved | [BH](new/BH/README.md) | 4 | 12 | 64 | 36 | 45.875 | 34.750 | 75.292 | 247.292 | — | — |
| Reserved | [BJ](new/BJ/README.md) | 4 | 5 | 4 | 58 | 43.958 | 38.292 | 128.625 | 14.750 | — | — |
| Reserved | [BO](new/BO/README.md) | 4 | 6 | 4 | 36 | 21.458 | 22.333 | 76.000 | 13.542 | — | — |
| Reserved | [BP](new/BP/README.md) | 4 | 16 | 256 | 31 | 86.916 | 83.167 | 127.792 | 866.625 | — | — |
| Reserved | [BQ](new/BQ/README.md) | 4 | 6 | 4 | 54 | 16.792 | 18.417 | 137.500 | 11.041 | — | — |
| Reserved | [BT](new/BT/README.md) | 4 | 6 | 4 | 32 | 27.709 | 31.208 | 97.916 | 12.917 | — | — |
| Reserved | [BU](new/BU/README.md) | 4 | 9 | 16 | 64 | 90.458 | 77.542 | 192.416 | 55.375 | — | — |
| Reserved | [BW](new/BW/README.md) | 4 | 12 | 64 | 64 | 84.125 | 75.625 | 134.459 | 225.208 | — | — |
| Reserved | [BY](new/BY/README.md) | 4 | 5 | 4 | 52 | 40.916 | 50.292 | 124.209 | 12.167 | — | — |
| Reserved | [CI](new/CI/README.md) | 4 | 6 | 4 | 15 | 13.209 | 10.958 | 32.333 | 7.875 | — | — |
| Reserved | [CJ](new/CJ/README.md) | 4 | 6 | 4 | 19 | 27.584 | 26.541 | 50.167 | 15.500 | — | — |
| Reserved | [CO](new/CO/README.md) | 4 | 6 | 4 | 36 | 26.375 | 24.209 | 74.958 | 11.541 | — | — |
| Reserved | [CR](new/CR/README.md) | 4 | 5 | 4 | 48 | 33.834 | 27.042 | 94.083 | 14.041 | — | — |
| Reserved | [D](new/D/README.md) | 96 | 123 | 6,912 | 8 | 33.209 | 32.792 | 105.291 | — | — | — |
| Reserved | [G](new/G/README.md) | 96 | 288 | 884,736 | 10 | 45.083 | 42.833 | 239.250 | — | — | — |
| Reserved | [R](new/R/README.md) | 96 | 156 | 55,296 | 50 | 139.917 | 143.875 | 497.417 | — | — | — |
| Reserved | [V](new/V/README.md) | 96 | 140 | 221,184 | 18 | 64.500 | 58.625 | 159.500 | — | — | — |
| Reserved | [AA](new/AA/README.md) | 96 | 120 | 2,304 | 49 | 136.417 | 130.958 | 706.750 | — | — | — |
| Reserved | [AE](new/AE/README.md) | 96 | 216 | 221,184 | 64 | 131.708 | 129.791 | 783.792 | — | — | — |
| Reserved | [AM](new/AM/README.md) | 96 | 192 | 9,216 | 64 | 100.375 | 100.125 | 596.125 | — | — | — |
| Reserved | [AN](new/AN/README.md) | 96 | 132 | 27,648 | 28 | 78.084 | 82.000 | 166.583 | — | — | — |
| Reserved | [AS](new/AS/README.md) | 96 | 192 | 9,216 | 49 | 80.041 | 82.375 | 553.666 | — | — | — |
| Reserved | [AY](new/AY/README.md) | 96 | 144 | 4,608 | 64 | 152.208 | 137.625 | 773.667 | — | — | — |
| Reserved | [BD](new/BD/README.md) | 96 | 192 | 9,216 | 32 | 84.291 | 79.792 | 503.583 | — | — | — |
| Reserved | [BH](new/BH/README.md) | 96 | 288 | 884,736 | 36 | 61.834 | 46.584 | 280.583 | — | — | — |
| Reserved | [BJ](new/BJ/README.md) | 96 | 120 | 2,304 | 58 | 90.959 | 87.375 | 372.833 | — | — | — |
| Reserved | [BO](new/BO/README.md) | 96 | 105 | 1,728 | 36 | 60.166 | 52.708 | 186.625 | — | — | — |
| Reserved | [BP](new/BP/README.md) | 96 | 384 | 84,934,656 | 31 | 108.833 | 109.750 | 430.250 | — | — | — |
| Reserved | [BQ](new/BQ/README.md) | 96 | 110 | 3,840 | 54 | 75.583 | 74.875 | 317.250 | — | — | — |
| Reserved | [BT](new/BT/README.md) | 96 | 110 | 2,304 | 32 | 97.958 | 98.583 | 255.083 | — | — | — |
| Reserved | [BU](new/BU/README.md) | 96 | 208 | 147,456 | 64 | 182.792 | 158.542 | 786.042 | — | — | — |
| Reserved | [BW](new/BW/README.md) | 96 | 288 | 884,736 | 64 | 121.542 | 112.250 | 613.541 | — | — | — |
| Reserved | [BY](new/BY/README.md) | 96 | 134 | 3,648 | 52 | 122.208 | 153.667 | 443.041 | — | — | — |
| Reserved | [CI](new/CI/README.md) | 96 | 128 | 23,040 | 15 | 37.125 | 27.667 | 122.791 | — | — | — |
| Reserved | [CJ](new/CJ/README.md) | 96 | 132 | 27,648 | 19 | 64.125 | 57.083 | 185.542 | — | — | — |
| Reserved | [CO](new/CO/README.md) | 96 | 126 | 13,824 | 36 | 68.917 | 73.875 | 265.792 | — | — | — |
| Reserved | [CR](new/CR/README.md) | 96 | 108 | 1,152 | 48 | 77.167 | 71.208 | 271.417 | — | — | — |
| Reserved | [D](new/D/README.md) | 8192 | 10496 | 4,294,967,296 | 8 | 285.750 | 289.000 | 6689.125 | — | — | — |
| Reserved | [G](new/G/README.md) | 8192 | 24576 | 549,755,813,888 | 10 | 1180.458 | 1156.625 | 18809.166 | — | — | — |
| Reserved | [R](new/R/README.md) | 8192 | 13312 | 34,359,738,368 | 50 | 4594.333 | 4295.750 | 33027.750 | — | — | — |
| Reserved | [V](new/V/README.md) | 8192 | 11947 | 11,733,850,652,672 | 18 | 652.500 | 619.875 | 9319.166 | — | — | — |
| Reserved | [AA](new/AA/README.md) | 8192 | 10240 | 16,777,216 | 49 | 4569.292 | 3959.583 | 50364.500 | — | — | — |
| Reserved | [AE](new/AE/README.md) | 8192 | 18432 | 137,438,953,472 | 64 | 2313.084 | 2369.458 | 53980.167 | — | — | — |
| Reserved | [AM](new/AM/README.md) | 8192 | 16384 | 67,108,864 | 64 | 2575.750 | 2511.208 | 40699.625 | — | — | — |
| Reserved | [AN](new/AN/README.md) | 8192 | 11264 | 17,179,869,184 | 28 | 976.834 | 880.916 | 7741.125 | — | — | — |
| Reserved | [AS](new/AS/README.md) | 8192 | 16384 | 67,108,864 | 49 | 2081.709 | 2220.125 | 42549.917 | — | — | — |
| Reserved | [AY](new/AY/README.md) | 8192 | 12288 | 33,554,432 | 64 | 4783.375 | 4347.625 | 54252.125 | — | — | — |
| Reserved | [BD](new/BD/README.md) | 8192 | 16384 | 67,108,864 | 32 | 1898.250 | 1900.250 | 35971.625 | — | — | — |
| Reserved | [BH](new/BH/README.md) | 8192 | 24576 | 549,755,813,888 | 36 | 872.958 | 859.250 | 17738.750 | — | — | — |
| Reserved | [BJ](new/BJ/README.md) | 8192 | 10240 | 16,777,216 | 58 | 1554.458 | 1581.417 | 20914.208 | — | — | — |
| Reserved | [BO](new/BO/README.md) | 8192 | 8960 | 1,073,741,824 | 36 | 770.750 | 767.083 | 10211.209 | — | — | — |
| Reserved | [BP](new/BP/README.md) | 8192 | 32768 | 4,503,599,627,370,496 | 31 | 2208.834 | 2344.042 | 29791.208 | — | — | — |
| Reserved | [BQ](new/BQ/README.md) | 8192 | 9340 | 2,203,320,320 | 54 | 1412.125 | 1148.458 | 16714.542 | — | — | — |
| Reserved | [BT](new/BT/README.md) | 8192 | 9344 | 1,073,741,824 | 32 | 2262.417 | 2286.583 | 14675.209 | — | — | — |
| Reserved | [BU](new/BU/README.md) | 8192 | 17750 | 91,670,708,224 | 64 | 5955.167 | 5061.000 | 54253.625 | — | — | — |
| Reserved | [BW](new/BW/README.md) | 8192 | 24576 | 549,755,813,888 | 64 | 3292.458 | 3228.750 | 42365.375 | — | — | — |
| Reserved | [BY](new/BY/README.md) | 8192 | 11468 | 26,836,992 | 52 | 5058.833 | 6014.917 | 28321.959 | — | — | — |
| Reserved | [CI](new/CI/README.md) | 8192 | 10855 | 13,748,928,512 | 15 | 484.167 | 440.916 | 8442.917 | — | — | — |
| Reserved | [CJ](new/CJ/README.md) | 8192 | 11264 | 17,179,869,184 | 19 | 747.791 | 765.375 | 12487.291 | — | — | — |
| Reserved | [CO](new/CO/README.md) | 8192 | 10752 | 8,589,934,592 | 36 | 996.917 | 1001.834 | 17105.333 | — | — | — |
| Reserved | [CR](new/CR/README.md) | 8192 | 9216 | 8,388,608 | 48 | 773.083 | 777.708 | 14752.542 | — | — | — |
