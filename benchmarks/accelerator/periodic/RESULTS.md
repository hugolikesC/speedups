# Repeated updates on a first call

[Plan](README.md) · [Fixed choices](CHOICES.md) · [Audit](audit.py) · [Pass one](measurements/confirm-1.jsonl) · [Pass two](measurements/confirm-2.jsonl)

At 200,000 ticks, the literal loops across 24 reserved workloads took 827.08× and 812.15× the total time of the selected solver. At 12 ticks those ratios were 0.26× and 0.33×. The comparison with the dense matrix control across all four horizons met the predefined twofold test. A target requires at least twice the speed in total and no job more than 10% slower in either pass for the specified horizon.

At 10¹⁵ ticks the mean of 24 reserved job medians for A was 28.81 and 26.67 microseconds. The dense matrix comparison gave 48.57× and 60.49×. No step-by-step time was measured at this horizon. A comparison against the second finalist is also included.

All 11,424 calls agreed on the full integer tuple. Each job used seven interleaved calls per method with fresh local work. Inputs were in memory. This measures one calculation including its own setup after imports, outside public input validation. CPython 3.13.18 and 3.15.3 ran on one Apple Silicon Mac. The second pass reversed both orders and changed interpreter version.

## Results by horizon

A is the fixed BW solver. Rivals are the BO runner-up B, the general dense matrix reference M, each author’s direct update loop D and the code specialized for each familiar workload X. The checked public package adds growth and shape guards. These measurements apply to the research functions. Ratios divide the rival’s sum of job medians by the sum for A. A value above one favors A.

| Pass | Set | Ticks | Rival | A total ms | Rival total ms | Ratio | A wins | Ties | Losses | Min | Max |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Reserved | 12 | D | 0.1997 | 0.0529 | 0.265× | 0 | 0 | 24 | 0.106× | 0.430× |
| 1 | Reserved | 12 | M | 0.1997 | 4.3379 | 21.721× | 24 | 0 | 0 | 11.490× | 31.997× |
| 1 | Reserved | 12 | B | 0.1997 | 0.2751 | 1.378× | 19 | 2 | 3 | 0.971× | 2.410× |
| 1 | Reserved | 4,096 | D | 0.5105 | 9.5911 | 18.789× | 24 | 0 | 0 | 5.483× | 70.442× |
| 1 | Reserved | 4,096 | M | 0.5105 | 9.4095 | 18.433× | 24 | 0 | 0 | 4.142× | 48.992× |
| 1 | Reserved | 4,096 | B | 0.5105 | 0.7102 | 1.391× | 11 | 1 | 12 | 0.886× | 2.825× |
| 1 | Reserved | 200,000 | D | 0.5773 | 477.4994 | 827.082× | 24 | 0 | 0 | 200.027× | 3,286.461× |
| 1 | Reserved | 200,000 | M | 0.5773 | 12.9935 | 22.506× | 24 | 0 | 0 | 4.123× | 68.695× |
| 1 | Reserved | 200,000 | B | 0.5773 | 0.8232 | 1.426× | 16 | 0 | 8 | 0.893× | 3.263× |
| 1 | Reserved | 10¹⁵ | M | 0.6915 | 33.5865 | 48.573× | 24 | 0 | 0 | 5.233× | 190.493× |
| 1 | Reserved | 10¹⁵ | B | 0.6915 | 1.0347 | 1.496× | 12 | 0 | 12 | 0.933× | 4.314× |
| 1 | Familiar | 12 | D | 0.2365 | 0.0559 | 0.236× | 0 | 0 | 24 | 0.120× | 0.808× |
| 1 | Familiar | 12 | M | 0.2365 | 4.7888 | 20.245× | 24 | 0 | 0 | 10.844× | 36.744× |
| 1 | Familiar | 12 | B | 0.2365 | 0.3536 | 1.495× | 18 | 0 | 6 | 0.937× | 2.482× |
| 1 | Familiar | 12 | X | 0.2365 | 0.0397 | 0.168× | 0 | 0 | 24 | 0.051× | 0.539× |
| 1 | Familiar | 4,096 | D | 0.4562 | 9.2080 | 20.184× | 24 | 0 | 0 | 4.283× | 78.819× |
| 1 | Familiar | 4,096 | M | 0.4562 | 10.1993 | 22.357× | 24 | 0 | 0 | 14.096× | 50.411× |
| 1 | Familiar | 4,096 | B | 0.4562 | 0.7225 | 1.584× | 15 | 0 | 9 | 0.896× | 3.615× |
| 1 | Familiar | 4,096 | X | 0.4562 | 0.0438 | 0.096× | 0 | 0 | 24 | 0.027× | 0.250× |
| 1 | Familiar | 200,000 | D | 0.5183 | 461.9067 | 891.211× | 24 | 0 | 0 | 224.835× | 2,806.823× |
| 1 | Familiar | 200,000 | M | 0.5183 | 14.3283 | 27.645× | 24 | 0 | 0 | 18.860× | 67.317× |
| 1 | Familiar | 200,000 | B | 0.5183 | 0.8049 | 1.553× | 20 | 0 | 4 | 0.767× | 3.592× |
| 1 | Familiar | 200,000 | X | 0.5183 | 0.0711 | 0.137× | 0 | 0 | 24 | 0.036× | 0.335× |
| 1 | Familiar | 10¹⁵ | M | 0.4896 | 36.8054 | 75.177× | 24 | 0 | 0 | 43.951× | 210.833× |
| 1 | Familiar | 10¹⁵ | B | 0.4896 | 0.8097 | 1.654× | 16 | 0 | 8 | 0.846× | 4.637× |
| 1 | Familiar | 10¹⁵ | X | 0.4896 | 0.0585 | 0.120× | 0 | 0 | 24 | 0.031× | 0.290× |
| 2 | Reserved | 12 | D | 0.1608 | 0.0532 | 0.331× | 0 | 0 | 24 | 0.119× | 0.565× |
| 2 | Reserved | 12 | M | 0.1608 | 5.3891 | 33.507× | 24 | 0 | 0 | 18.252× | 47.747× |
| 2 | Reserved | 12 | B | 0.1608 | 0.2532 | 1.574× | 21 | 1 | 2 | 0.978× | 2.973× |
| 2 | Reserved | 4,096 | D | 0.4395 | 7.6842 | 17.482× | 24 | 0 | 0 | 4.330× | 73.454× |
| 2 | Reserved | 4,096 | M | 0.4395 | 10.9418 | 24.894× | 24 | 0 | 0 | 4.945× | 66.522× |
| 2 | Reserved | 4,096 | B | 0.4395 | 0.6998 | 1.592× | 14 | 0 | 10 | 0.724× | 3.717× |
| 2 | Reserved | 200,000 | D | 0.4887 | 396.9362 | 812.149× | 24 | 0 | 0 | 180.031× | 3,679.295× |
| 2 | Reserved | 200,000 | M | 0.4887 | 14.7708 | 30.222× | 24 | 0 | 0 | 5.386× | 83.741× |
| 2 | Reserved | 200,000 | B | 0.4887 | 0.7842 | 1.605× | 14 | 0 | 10 | 0.791× | 3.834× |
| 2 | Reserved | 10¹⁵ | M | 0.6402 | 38.7233 | 60.489× | 24 | 0 | 0 | 6.030× | 247.150× |
| 2 | Reserved | 10¹⁵ | B | 0.6402 | 1.0168 | 1.588× | 15 | 0 | 9 | 0.819× | 5.147× |
| 2 | Familiar | 12 | D | 0.1938 | 0.0563 | 0.291× | 1 | 0 | 23 | 0.121× | 1.053× |
| 2 | Familiar | 12 | M | 0.1938 | 6.0724 | 31.335× | 24 | 0 | 0 | 18.547× | 54.801× |
| 2 | Familiar | 12 | B | 0.1938 | 0.3545 | 1.830× | 22 | 0 | 2 | 0.993× | 3.071× |
| 2 | Familiar | 12 | X | 0.1938 | 0.0415 | 0.214× | 0 | 0 | 24 | 0.050× | 0.632× |
| 2 | Familiar | 4,096 | D | 0.3644 | 7.4165 | 20.354× | 24 | 0 | 0 | 4.438× | 74.632× |
| 2 | Familiar | 4,096 | M | 0.3644 | 11.8357 | 32.483× | 24 | 0 | 0 | 19.462× | 66.335× |
| 2 | Familiar | 4,096 | B | 0.3644 | 0.7004 | 1.922× | 17 | 0 | 7 | 0.893× | 4.099× |
| 2 | Familiar | 4,096 | X | 0.3644 | 0.0413 | 0.113× | 0 | 0 | 24 | 0.036× | 0.233× |
| 2 | Familiar | 200,000 | D | 0.4164 | 383.0456 | 919.867× | 24 | 0 | 0 | 291.714× | 2,849.198× |
| 2 | Familiar | 200,000 | M | 0.4164 | 16.3101 | 39.168× | 24 | 0 | 0 | 21.031× | 84.351× |
| 2 | Familiar | 200,000 | B | 0.4164 | 0.8023 | 1.927× | 16 | 1 | 7 | 0.858× | 4.470× |
| 2 | Familiar | 200,000 | X | 0.4164 | 0.0609 | 0.146× | 0 | 0 | 24 | 0.045× | 0.434× |
| 2 | Familiar | 10¹⁵ | M | 0.4478 | 43.8410 | 97.896× | 24 | 0 | 0 | 52.357× | 264.425× |
| 2 | Familiar | 10¹⁵ | B | 0.4478 | 0.8553 | 1.910× | 14 | 0 | 10 | 0.871× | 5.203× |
| 2 | Familiar | 10¹⁵ | X | 0.4478 | 0.0695 | 0.155× | 0 | 0 | 24 | 0.059× | 0.382× |

## The twofold rule on reserved programs

* At 12 ticks A met the target against M and missed it against D.
* At 4,096 ticks A met the target against M and met it against D.
* At 200,000 ticks A met the target against M and met it against D.
* At 10¹⁵ ticks A met the target against M.

## Development totals in milliseconds

The selection used three blocks of all 24 candidates on familiar applications with different seeds. Development calls are separate from the comparison above. Every method uses the same inputs at the four horizons.

| Rank | Method | Total | 12 | 4,096 | 200,000 | 10¹⁵ |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | [BW](python/BW/README.md) | 1.9223 | 0.2709 | 0.5479 | 0.5287 | 0.5748 |
| 2 | [BO](python/BO/README.md) | 2.7598 | 0.3832 | 0.7528 | 0.7552 | 0.8687 |
| 3 | [BJ](python/BJ/README.md) | 3.1824 | 0.6121 | 0.8206 | 0.8108 | 0.9389 |
| 4 | [AM](python/AM/README.md) | 3.3468 | 0.5233 | 0.9254 | 0.9114 | 0.9867 |
| 5 | [G](python/G/README.md) | 3.4875 | 0.3952 | 0.8756 | 0.9002 | 1.3165 |
| 6 | [AE](python/AE/README.md) | 3.5573 | 0.5638 | 0.9636 | 0.9550 | 1.0749 |
| 7 | [BY](python/BY/README.md) | 3.6458 | 0.5303 | 0.9723 | 0.9678 | 1.1753 |
| 8 | [D](python/D/README.md) | 3.8337 | 0.5023 | 0.9785 | 0.9920 | 1.3609 |
| 9 | [BQ](python/BQ/README.md) | 3.9362 | 0.5241 | 1.0196 | 1.0399 | 1.3526 |
| 10 | [AS](python/AS/README.md) | 3.9472 | 0.5547 | 0.9661 | 1.0018 | 1.4247 |
| 11 | [CO](python/CO/README.md) | 4.0479 | 0.5164 | 0.9887 | 1.0142 | 1.5286 |
| 12 | [BU](python/BU/README.md) | 4.2377 | 0.6248 | 1.1195 | 1.1240 | 1.3695 |
| 13 | [AN](python/AN/README.md) | 4.2406 | 0.5208 | 0.9988 | 1.0483 | 1.6727 |
| 14 | [CI](python/CI/README.md) | 4.2924 | 0.5151 | 1.0773 | 1.1017 | 1.5982 |
| 15 | [AY](python/AY/README.md) | 4.3287 | 0.5258 | 1.0792 | 1.1102 | 1.6135 |
| 16 | [AA](python/AA/README.md) | 4.4187 | 0.5244 | 1.0088 | 1.0799 | 1.8055 |
| 17 | [V](python/V/README.md) | 4.4366 | 0.5308 | 1.0527 | 1.1086 | 1.7445 |
| 18 | [BT](python/BT/README.md) | 4.4577 | 0.5528 | 1.1830 | 1.2037 | 1.5183 |
| 19 | [R](python/R/README.md) | 4.5526 | 0.5710 | 1.1008 | 1.1376 | 1.7432 |
| 20 | [BP](python/BP/README.md) | 4.7156 | 0.5878 | 1.2175 | 1.2306 | 1.6798 |
| 21 | [BD](python/BD/README.md) | 4.7886 | 0.6778 | 1.1591 | 1.2010 | 1.7507 |
| 22 | [CJ](python/CJ/README.md) | 5.3189 | 0.5493 | 1.4286 | 1.4656 | 1.8754 |
| 23 | [CR](python/CR/README.md) | 5.8683 | 0.7332 | 1.3874 | 1.4669 | 2.2808 |
| 24 | [BH](python/BH/README.md) | 6.5312 | 0.5073 | 1.7079 | 1.7590 | 2.5570 |

## Pass 1 medians in microseconds

The size column gives fields × steps per period. Bits is the largest bit length in the output. The application links explain the state and update. Specialist times link to the specialized method.

| Set | Example | Ticks | Size | Bits | A | B | D | M | X |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Familiar | [D](applications/D/README.md) | 12 | 6 × 5 | 13 | 7.167 | 7.042 | 1.875 | 154.000 | [1.292](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | 12 | 4 × 4 | 19 | 5.250 | 5.416 | 2.375 | 68.333 | [0.625](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | 12 | 6 × 6 | 15 | 7.375 | 7.333 | 1.625 | 176.416 | [1.167](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | 12 | 7 × 8 | 25 | 14.459 | 23.125 | 3.458 | 310.791 | [2.459](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | 12 | 7 × 7 | 21 | 12.458 | 23.291 | 2.834 | 262.083 | [1.916](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | 12 | 8 × 8 | 20 | 15.292 | 26.750 | 1.834 | 363.209 | [1.042](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | 12 | 6 × 3 | 19 | 9.209 | 12.375 | 1.125 | 133.000 | [0.708](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | 12 | 5 × 8 | 19 | 7.458 | 7.833 | 2.500 | 158.875 | [1.292](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | 12 | 7 × 6 | 12 | 9.000 | 20.791 | 2.791 | 229.166 | [2.125](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | 12 | 6 × 8 | 15 | 11.000 | 10.750 | 2.458 | 216.250 | [1.666](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | 12 | 8 × 7 | 18 | 16.083 | 27.458 | 4.791 | 330.500 | [4.834](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | 12 | 8 × 4 | 19 | 14.750 | 26.583 | 2.042 | 226.541 | [0.750](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | 12 | 6 × 7 | 14 | 9.500 | 9.584 | 2.500 | 198.083 | [1.750](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | 12 | 6 × 4 | 13 | 12.791 | 12.542 | 2.333 | 138.709 | [1.084](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | 12 | 7 × 5 | 9 | 7.958 | 19.750 | 1.625 | 206.333 | [1.166](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | 12 | 5 × 8 | 18 | 8.583 | 8.042 | 3.583 | 167.292 | [2.125](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | 12 | 5 × 10 | 19 | 6.375 | 6.291 | 1.875 | 189.708 | [1.708](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | 12 | 8 × 7 | 16 | 13.209 | 26.084 | 2.625 | 326.292 | [2.416](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | 12 | 7 × 8 | 20 | 13.792 | 25.167 | 2.916 | 307.750 | [3.834](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | 12 | 6 × 3 | 15 | 9.541 | 10.291 | 2.041 | 130.084 | [1.042](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | 12 | 6 × 5 | 8 | 6.500 | 6.708 | 1.583 | 155.209 | [1.375](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | 12 | 3 × 9 | 13 | 2.167 | 3.000 | 1.750 | 79.625 | [1.167](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | 12 | 4 × 5 | 19 | 4.792 | 5.000 | 1.834 | 84.917 | [1.042](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | 12 | 7 × 4 | 16 | 11.833 | 22.417 | 1.500 | 175.667 | [1.125](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | 4,096 | 6 × 5 | 20 | 12.167 | 12.000 | 237.667 | 358.458 | [1.333](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | 4,096 | 4 × 4 | 27 | 5.750 | 5.209 | 453.208 | 170.042 | [0.667](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | 4,096 | 6 × 6 | 17 | 16.416 | 16.208 | 159.834 | 400.875 | [1.667](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | 4,096 | 7 × 8 | 34 | 20.250 | 31.458 | 760.375 | 565.500 | [2.875](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | 4,096 | 7 × 7 | 37 | 38.291 | 60.458 | 427.542 | 539.750 | [2.333](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | 4,096 | 8 × 8 | 27 | 33.709 | 57.959 | 144.375 | 723.125 | [0.917](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | 4,096 | 6 × 3 | 25 | 14.042 | 14.792 | 175.542 | 337.375 | [0.667](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | 4,096 | 5 × 8 | 26 | 17.250 | 16.792 | 277.750 | 290.333 | [1.333](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | 4,096 | 7 × 6 | 20 | 19.042 | 39.708 | 369.917 | 513.125 | [2.333](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | 4,096 | 6 × 8 | 27 | 24.000 | 24.417 | 309.500 | 409.542 | [1.417](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | 4,096 | 8 × 7 | 25 | 33.166 | 51.833 | 1310.042 | 694.584 | [5.000](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | 4,096 | 8 × 4 | 24 | 39.167 | 141.584 | 392.458 | 585.916 | [1.458](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | 4,096 | 6 × 7 | 22 | 13.834 | 13.292 | 378.625 | 414.333 | [2.250](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | 4,096 | 6 × 4 | 21 | 13.958 | 13.500 | 285.583 | 326.625 | [0.459](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | 4,096 | 7 × 5 | 17 | 9.625 | 20.291 | 406.000 | 485.209 | [1.417](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | 4,096 | 5 × 8 | 26 | 18.084 | 17.834 | 540.625 | 288.667 | [2.125](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | 4,096 | 5 × 10 | 27 | 14.375 | 12.875 | 212.000 | 354.417 | [2.333](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | 4,096 | 8 × 7 | 24 | 28.042 | 49.834 | 425.625 | 692.083 | [2.333](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | 4,096 | 7 × 8 | 27 | 26.333 | 47.208 | 480.292 | 534.417 | [3.333](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | 4,096 | 6 × 3 | 23 | 10.708 | 11.083 | 297.667 | 338.250 | [1.208](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | 4,096 | 6 × 5 | 23 | 12.583 | 12.625 | 368.458 | 367.959 | [1.917](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | 4,096 | 3 × 9 | 18 | 6.167 | 8.584 | 150.250 | 144.250 | [1.250](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | 4,096 | 4 × 5 | 24 | 6.333 | 6.250 | 354.292 | 193.167 | [1.583](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | 4,096 | 7 × 4 | 25 | 22.916 | 36.750 | 290.334 | 471.334 | [1.583](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | 200,000 | 6 × 5 | 25 | 13.708 | 15.417 | 12314.167 | 502.042 | [1.917](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | 200,000 | 4 × 4 | 33 | 7.916 | 7.833 | 21549.125 | 260.083 | [1.291](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | 200,000 | 6 × 6 | 22 | 15.000 | 15.542 | 7721.459 | 523.583 | [1.833](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | 200,000 | 7 × 8 | 39 | 26.333 | 38.333 | 40551.792 | 795.208 | [4.750](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | 200,000 | 7 × 7 | 54 | 41.334 | 68.000 | 23944.125 | 786.917 | [2.792](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | 200,000 | 8 × 8 | 32 | 33.208 | 57.000 | 7466.333 | 948.250 | [1.208](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | 200,000 | 6 × 3 | 31 | 15.250 | 15.959 | 8956.917 | 497.292 | [0.959](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | 200,000 | 5 × 8 | 31 | 17.250 | 17.416 | 13256.333 | 398.666 | [1.333](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | 200,000 | 7 × 6 | 26 | 22.125 | 44.750 | 18727.916 | 735.875 | [5.375](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | 200,000 | 6 × 8 | 39 | 28.375 | 29.500 | 15683.833 | 580.959 | [3.208](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | 200,000 | 8 × 7 | 30 | 36.166 | 57.916 | 64429.667 | 952.334 | [5.958](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | 200,000 | 8 × 4 | 29 | 40.792 | 146.541 | 19352.250 | 837.125 | [2.208](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | 200,000 | 6 × 7 | 28 | 15.875 | 14.458 | 17766.334 | 568.000 | [2.709](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | 200,000 | 6 × 4 | 27 | 21.958 | 16.833 | 14164.708 | 481.583 | [1.625](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | 200,000 | 7 × 5 | 23 | 9.917 | 20.500 | 19503.959 | 667.583 | [2.541](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | 200,000 | 5 × 8 | 32 | 22.375 | 24.875 | 26093.209 | 422.000 | [5.292](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | 200,000 | 5 × 10 | 33 | 14.167 | 14.334 | 12499.083 | 461.833 | [3.875](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | 200,000 | 8 × 7 | 30 | 36.416 | 63.125 | 21887.250 | 1011.125 | [6.250](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | 200,000 | 7 × 8 | 33 | 28.917 | 48.000 | 24284.875 | 736.875 | [4.375](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | 200,000 | 6 × 3 | 29 | 14.042 | 13.375 | 15044.708 | 494.792 | [1.417](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | 200,000 | 6 × 5 | 34 | 13.875 | 14.875 | 18660.750 | 527.291 | [3.792](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | 200,000 | 3 × 9 | 24 | 6.625 | 8.500 | 7307.417 | 199.042 | [1.208](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | 200,000 | 4 × 5 | 30 | 6.334 | 6.625 | 17778.417 | 263.958 | [2.125](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | 200,000 | 7 × 4 | 30 | 30.333 | 45.208 | 12962.083 | 675.875 | [3.042](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | 10¹⁵ | 6 × 5 | 57 | 13.583 | 14.541 | — | 1341.292 | [2.125](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | 10¹⁵ | 4 × 4 | 65 | 4.916 | 4.791 | — | 677.292 | [0.750](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | 10¹⁵ | 6 × 6 | 54 | 16.750 | 16.042 | — | 1378.375 | [1.542](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | 10¹⁵ | 7 × 8 | 71 | 20.625 | 32.625 | — | 1979.167 | [3.875](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | 10¹⁵ | 7 × 7 | 150 | 44.916 | 73.875 | — | 1974.125 | [2.834](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | 10¹⁵ | 8 × 8 | 64 | 32.666 | 55.500 | — | 2387.500 | [1.000](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | 10¹⁵ | 6 × 3 | 63 | 13.833 | 14.292 | — | 1321.334 | [0.916](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | 10¹⁵ | 5 × 8 | 63 | 18.875 | 18.625 | — | 1073.458 | [1.708](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | 10¹⁵ | 7 × 6 | 58 | 21.042 | 42.750 | — | 1870.000 | [3.708](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | 10¹⁵ | 6 × 8 | 103 | 26.041 | 26.500 | — | 1439.250 | [2.666](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | 10¹⁵ | 8 × 7 | 63 | 41.459 | 65.542 | — | 2407.750 | [7.042](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | 10¹⁵ | 8 × 4 | 62 | 38.500 | 178.542 | — | 2295.417 | [2.083](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | 10¹⁵ | 6 × 7 | 60 | 19.000 | 17.458 | — | 1421.833 | [2.292](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | 10¹⁵ | 6 × 4 | 59 | 15.250 | 15.459 | — | 1289.000 | [0.625](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | 10¹⁵ | 7 × 5 | 55 | 8.334 | 17.750 | — | 1757.083 | [1.625](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | 10¹⁵ | 5 × 8 | 64 | 16.958 | 16.875 | — | 999.500 | [2.458](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | 10¹⁵ | 5 × 10 | 65 | 11.541 | 10.292 | — | 1063.417 | [2.375](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | 10¹⁵ | 8 × 7 | 62 | 34.958 | 62.292 | — | 2480.791 | [3.083](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | 10¹⁵ | 7 × 8 | 65 | 29.125 | 49.292 | — | 1874.917 | [5.375](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | 10¹⁵ | 6 × 3 | 61 | 11.542 | 11.875 | — | 1393.833 | [1.125](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | 10¹⁵ | 6 × 5 | 98 | 11.459 | 11.375 | — | 1342.083 | [2.666](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | 10¹⁵ | 3 × 9 | 56 | 7.708 | 9.709 | — | 503.792 | [1.791](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | 10¹⁵ | 4 × 5 | 62 | 7.041 | 5.958 | — | 709.500 | [2.042](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | 10¹⁵ | 7 × 4 | 63 | 23.458 | 37.709 | — | 1824.667 | [2.834](specialists/CR/README.md) |
| Reserved | [D](new/D/README.md) | 12 | 8 × 7 | 10 | 12.125 | 25.333 | 2.875 | 333.041 | — |
| Reserved | [G](new/G/README.md) | 12 | 6 × 9 | 20 | 8.375 | 8.417 | 2.250 | 244.958 | — |
| Reserved | [R](new/R/README.md) | 12 | 6 × 3 | 17 | 10.375 | 11.500 | 2.667 | 123.209 | — |
| Reserved | [V](new/V/README.md) | 12 | 5 × 9 | 12 | 7.375 | 7.292 | 1.708 | 166.042 | — |
| Reserved | [AA](new/AA/README.md) | 12 | 5 × 4 | 18 | 8.209 | 8.583 | 3.083 | 99.709 | — |
| Reserved | [AE](new/AE/README.md) | 12 | 7 × 10 | 19 | 12.708 | 22.000 | 2.625 | 330.042 | — |
| Reserved | [AM](new/AM/README.md) | 12 | 8 × 2 | 17 | 12.208 | 22.750 | 1.292 | 196.750 | — |
| Reserved | [AN](new/AN/README.md) | 12 | 5 × 7 | 20 | 7.083 | 7.083 | 2.708 | 145.083 | — |
| Reserved | [AS](new/AS/README.md) | 12 | 6 × 10 | 17 | 9.042 | 9.084 | 2.125 | 263.625 | — |
| Reserved | [AY](new/AY/README.md) | 12 | 8 × 6 | 10 | 10.375 | 25.000 | 1.833 | 310.542 | — |
| Reserved | [BD](new/BD/README.md) | 12 | 6 × 8 | 9 | 6.709 | 6.542 | 1.375 | 214.667 | — |
| Reserved | [BH](new/BH/README.md) | 12 | 5 × 7 | 19 | 6.791 | 6.834 | 2.125 | 144.583 | — |
| Reserved | [BJ](new/BJ/README.md) | 12 | 5 × 6 | 17 | 7.500 | 7.500 | 1.917 | 125.292 | — |
| Reserved | [BO](new/BO/README.md) | 12 | 6 × 4 | 9 | 7.167 | 7.334 | 3.084 | 131.708 | — |
| Reserved | [BP](new/BP/README.md) | 12 | 5 × 3 | 13 | 8.083 | 8.708 | 1.625 | 92.875 | — |
| Reserved | [BQ](new/BQ/README.md) | 12 | 7 × 8 | 13 | 9.750 | 21.375 | 2.541 | 292.000 | — |
| Reserved | [BT](new/BT/README.md) | 12 | 4 × 4 | 18 | 5.375 | 5.542 | 1.959 | 67.291 | — |
| Reserved | [BU](new/BU/README.md) | 12 | 8 × 5 | 14 | 11.791 | 25.125 | 2.167 | 272.625 | — |
| Reserved | [BW](new/BW/README.md) | 12 | 5 × 6 | 15 | 7.458 | 7.542 | 1.875 | 122.125 | — |
| Reserved | [BY](new/BY/README.md) | 12 | 6 × 5 | 6 | 6.917 | 7.000 | 2.292 | 155.250 | — |
| Reserved | [CI](new/CI/README.md) | 12 | 5 × 8 | 11 | 5.833 | 6.041 | 2.458 | 156.875 | — |
| Reserved | [CJ](new/CJ/README.md) | 12 | 4 × 6 | 16 | 5.250 | 5.417 | 2.167 | 87.375 | — |
| Reserved | [CO](new/CO/README.md) | 12 | 6 × 6 | 11 | 8.625 | 8.375 | 2.458 | 167.666 | — |
| Reserved | [CR](new/CR/README.md) | 12 | 5 × 4 | 8 | 4.584 | 4.750 | 1.709 | 94.584 | — |
| Reserved | [D](new/D/README.md) | 4,096 | 8 × 7 | 18 | 67.375 | 190.333 | 721.500 | 694.625 | — |
| Reserved | [G](new/G/README.md) | 4,096 | 6 × 9 | 28 | 15.042 | 14.166 | 302.584 | 445.417 | — |
| Reserved | [R](new/R/README.md) | 4,096 | 6 × 3 | 25 | 13.000 | 13.000 | 550.416 | 344.750 | — |
| Reserved | [V](new/V/README.md) | 4,096 | 5 × 9 | 15 | 31.125 | 32.208 | 471.542 | 323.208 | — |
| Reserved | [AA](new/AA/README.md) | 4,096 | 5 × 4 | 26 | 10.625 | 10.875 | 490.875 | 239.500 | — |
| Reserved | [AE](new/AE/README.md) | 4,096 | 7 × 10 | 22 | 30.584 | 49.541 | 519.625 | 648.125 | — |
| Reserved | [AM](new/AM/README.md) | 4,096 | 8 × 2 | 19 | 11.125 | 20.667 | 257.625 | 545.041 | — |
| Reserved | [AN](new/AN/README.md) | 4,096 | 5 × 7 | 25 | 21.875 | 22.292 | 508.750 | 305.750 | — |
| Reserved | [AS](new/AS/README.md) | 4,096 | 6 × 10 | 25 | 20.375 | 19.416 | 172.833 | 474.625 | — |
| Reserved | [AY](new/AY/README.md) | 4,096 | 8 × 6 | 18 | 22.167 | 46.500 | 327.333 | 667.375 | — |
| Reserved | [BD](new/BD/README.md) | 4,096 | 6 × 8 | 23 | 16.917 | 16.208 | 472.208 | 397.208 | — |
| Reserved | [BH](new/BH/README.md) | 4,096 | 5 × 7 | 26 | 10.208 | 9.416 | 306.708 | 299.584 | — |
| Reserved | [BJ](new/BJ/README.md) | 4,096 | 5 × 6 | 25 | 17.209 | 17.208 | 343.458 | 312.209 | — |
| Reserved | [BO](new/BO/README.md) | 4,096 | 6 × 4 | 18 | 13.125 | 13.333 | 345.917 | 329.459 | — |
| Reserved | [BP](new/BP/README.md) | 4,096 | 5 × 3 | 22 | 9.500 | 9.459 | 370.834 | 250.333 | — |
| Reserved | [BQ](new/BQ/README.md) | 4,096 | 7 × 8 | 21 | 21.334 | 42.709 | 648.417 | 529.458 | — |
| Reserved | [BT](new/BT/README.md) | 4,096 | 4 × 4 | 27 | 5.750 | 5.250 | 405.042 | 164.541 | — |
| Reserved | [BU](new/BU/README.md) | 4,096 | 8 × 5 | 23 | 20.459 | 36.500 | 402.917 | 632.583 | — |
| Reserved | [BW](new/BW/README.md) | 4,096 | 5 × 6 | 20 | 16.958 | 16.042 | 221.542 | 295.292 | — |
| Reserved | [BY](new/BY/README.md) | 4,096 | 6 × 5 | 18 | 88.792 | 78.708 | 486.875 | 367.792 | — |
| Reserved | [CI](new/CI/README.md) | 4,096 | 5 × 8 | 19 | 10.167 | 9.500 | 362.417 | 294.166 | — |
| Reserved | [CJ](new/CJ/README.md) | 4,096 | 4 × 6 | 24 | 8.500 | 8.375 | 339.834 | 212.209 | — |
| Reserved | [CO](new/CO/README.md) | 4,096 | 6 × 6 | 11 | 12.083 | 11.584 | 332.042 | 393.333 | — |
| Reserved | [CR](new/CR/README.md) | 4,096 | 5 × 4 | 13 | 16.166 | 16.875 | 229.792 | 242.916 | — |
| Reserved | [D](new/D/README.md) | 200,000 | 8 × 7 | 23 | 72.209 | 235.583 | 34439.833 | 970.541 | — |
| Reserved | [G](new/G/README.md) | 200,000 | 6 × 9 | 34 | 22.000 | 19.666 | 15203.375 | 632.084 | — |
| Reserved | [R](new/R/README.md) | 200,000 | 6 × 3 | 37 | 18.666 | 21.666 | 31325.167 | 523.416 | — |
| Reserved | [V](new/V/README.md) | 200,000 | 5 × 9 | 21 | 33.375 | 33.542 | 21979.083 | 439.042 | — |
| Reserved | [AA](new/AA/README.md) | 200,000 | 5 × 4 | 37 | 11.416 | 11.833 | 27704.334 | 351.791 | — |
| Reserved | [AE](new/AE/README.md) | 200,000 | 7 × 10 | 27 | 26.083 | 39.709 | 25459.458 | 797.541 | — |
| Reserved | [AM](new/AM/README.md) | 200,000 | 8 × 2 | 24 | 11.292 | 21.625 | 12400.250 | 775.708 | — |
| Reserved | [AN](new/AN/README.md) | 200,000 | 5 × 7 | 31 | 23.500 | 29.542 | 23512.250 | 422.625 | — |
| Reserved | [AS](new/AS/README.md) | 200,000 | 6 × 10 | 30 | 17.625 | 15.792 | 8468.500 | 593.417 | — |
| Reserved | [AY](new/AY/README.md) | 200,000 | 8 × 6 | 24 | 19.625 | 44.084 | 15905.792 | 916.667 | — |
| Reserved | [BD](new/BD/README.md) | 200,000 | 6 × 8 | 34 | 16.958 | 17.041 | 24659.667 | 545.042 | — |
| Reserved | [BH](new/BH/README.md) | 200,000 | 5 × 7 | 32 | 13.916 | 12.500 | 15102.708 | 423.125 | — |
| Reserved | [BJ](new/BJ/README.md) | 200,000 | 5 × 6 | 31 | 14.791 | 15.334 | 15565.833 | 386.167 | — |
| Reserved | [BO](new/BO/README.md) | 200,000 | 6 × 4 | 23 | 19.750 | 21.250 | 17563.500 | 511.166 | — |
| Reserved | [BP](new/BP/README.md) | 200,000 | 5 × 3 | 27 | 11.083 | 11.125 | 18361.375 | 359.667 | — |
| Reserved | [BQ](new/BQ/README.md) | 200,000 | 7 × 8 | 27 | 21.833 | 42.541 | 31334.916 | 710.625 | — |
| Reserved | [BT](new/BT/README.md) | 200,000 | 4 × 4 | 32 | 6.291 | 8.791 | 20675.125 | 243.750 | — |
| Reserved | [BU](new/BU/README.md) | 200,000 | 8 × 5 | 28 | 25.209 | 41.042 | 21368.375 | 876.916 | — |
| Reserved | [BW](new/BW/README.md) | 200,000 | 5 × 6 | 26 | 22.875 | 20.416 | 10989.125 | 423.625 | — |
| Reserved | [BY](new/BY/README.md) | 200,000 | 6 × 5 | 29 | 121.542 | 109.875 | 24311.666 | 501.083 | — |
| Reserved | [CI](new/CI/README.md) | 200,000 | 5 × 8 | 25 | 10.125 | 9.458 | 17346.125 | 428.000 | — |
| Reserved | [CJ](new/CJ/README.md) | 200,000 | 4 × 6 | 30 | 9.167 | 9.042 | 16546.542 | 280.708 | — |
| Reserved | [CO](new/CO/README.md) | 200,000 | 6 × 6 | 11 | 11.833 | 11.083 | 16587.958 | 529.208 | — |
| Reserved | [CR](new/CR/README.md) | 200,000 | 5 × 4 | 19 | 16.166 | 20.625 | 10688.459 | 351.583 | — |
| Reserved | [D](new/D/README.md) | 10¹⁵ | 8 × 7 | 56 | 75.083 | 323.917 | — | 2467.708 | — |
| Reserved | [G](new/G/README.md) | 10¹⁵ | 6 × 9 | 66 | 15.375 | 14.958 | — | 1416.375 | — |
| Reserved | [R](new/R/README.md) | 10¹⁵ | 6 × 3 | 101 | 15.375 | 14.583 | — | 1481.584 | — |
| Reserved | [V](new/V/README.md) | 10¹⁵ | 5 × 9 | 53 | 30.875 | 29.833 | — | 1014.417 | — |
| Reserved | [AA](new/AA/README.md) | 10¹⁵ | 5 × 4 | 102 | 11.125 | 11.917 | — | 996.625 | — |
| Reserved | [AE](new/AE/README.md) | 10¹⁵ | 7 × 10 | 59 | 24.208 | 38.708 | — | 1914.708 | — |
| Reserved | [AM](new/AM/README.md) | 10¹⁵ | 8 × 2 | 56 | 11.666 | 21.000 | — | 2222.292 | — |
| Reserved | [AN](new/AN/README.md) | 10¹⁵ | 5 × 7 | 63 | 28.334 | 30.000 | — | 1072.250 | — |
| Reserved | [AS](new/AS/README.md) | 10¹⁵ | 6 × 10 | 62 | 16.292 | 15.792 | — | 1418.583 | — |
| Reserved | [AY](new/AY/README.md) | 10¹⁵ | 8 × 6 | 56 | 22.042 | 46.792 | — | 2353.334 | — |
| Reserved | [BD](new/BD/README.md) | 10¹⁵ | 6 × 8 | 99 | 19.959 | 19.833 | — | 1522.333 | — |
| Reserved | [BH](new/BH/README.md) | 10¹⁵ | 5 × 7 | 64 | 13.750 | 12.875 | — | 1051.292 | — |
| Reserved | [BJ](new/BJ/README.md) | 10¹⁵ | 5 × 6 | 63 | 16.875 | 16.250 | — | 1032.459 | — |
| Reserved | [BO](new/BO/README.md) | 10¹⁵ | 6 × 4 | 55 | 13.042 | 14.125 | — | 1318.208 | — |
| Reserved | [BP](new/BP/README.md) | 10¹⁵ | 5 × 3 | 60 | 9.625 | 9.791 | — | 987.000 | — |
| Reserved | [BQ](new/BQ/README.md) | 10¹⁵ | 7 × 8 | 59 | 21.834 | 44.125 | — | 1845.500 | — |
| Reserved | [BT](new/BT/README.md) | 10¹⁵ | 4 × 4 | 65 | 5.416 | 5.125 | — | 656.875 | — |
| Reserved | [BU](new/BU/README.md) | 10¹⁵ | 8 × 5 | 61 | 19.583 | 35.875 | — | 2358.875 | — |
| Reserved | [BW](new/BW/README.md) | 10¹⁵ | 5 × 6 | 58 | 17.542 | 17.334 | — | 1021.042 | — |
| Reserved | [BY](new/BY/README.md) | 10¹⁵ | 6 × 5 | 94 | 257.000 | 265.542 | — | 1344.875 | — |
| Reserved | [CI](new/CI/README.md) | 10¹⁵ | 5 × 8 | 57 | 9.167 | 8.666 | — | 992.875 | — |
| Reserved | [CJ](new/CJ/README.md) | 10¹⁵ | 4 × 6 | 62 | 9.959 | 9.667 | — | 764.375 | — |
| Reserved | [CO](new/CO/README.md) | 10¹⁵ | 6 × 6 | 11 | 11.875 | 11.084 | — | 1365.500 | — |
| Reserved | [CR](new/CR/README.md) | 10¹⁵ | 5 × 4 | 51 | 15.458 | 16.875 | — | 967.417 | — |

## Pass 2 medians in microseconds

The size column gives fields × steps per period. Bits is the largest bit length in the output. The application links explain the state and update. Specialist times link to the specialized method.

| Set | Example | Ticks | Size | Bits | A | B | D | M | X |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Familiar | [D](applications/D/README.md) | 12 | 6 × 5 | 13 | 5.833 | 6.250 | 1.750 | 175.167 | [1.125](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | 12 | 4 × 4 | 19 | 3.917 | 4.250 | 1.875 | 75.459 | [0.417](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | 12 | 6 × 6 | 15 | 6.250 | 6.500 | 2.375 | 201.875 | [2.125](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | 12 | 7 × 8 | 25 | 9.292 | 23.542 | 2.709 | 346.375 | [2.167](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | 12 | 7 × 7 | 21 | 9.541 | 22.917 | 2.666 | 311.750 | [2.583](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | 12 | 8 × 8 | 20 | 10.542 | 26.875 | 2.708 | 505.417 | [1.583](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | 12 | 6 × 3 | 19 | 6.500 | 9.292 | 1.084 | 147.250 | [0.583](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | 12 | 5 × 8 | 19 | 6.709 | 6.708 | 3.417 | 201.333 | [1.750](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | 12 | 7 × 6 | 12 | 6.750 | 20.208 | 2.208 | 254.333 | [1.667](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | 12 | 6 × 8 | 15 | 8.917 | 11.542 | 2.958 | 280.500 | [3.167](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | 12 | 8 × 7 | 18 | 11.750 | 26.792 | 3.459 | 377.625 | [3.875](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | 12 | 8 × 4 | 19 | 10.833 | 27.750 | 1.750 | 260.541 | [0.541](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | 12 | 6 × 7 | 14 | 6.375 | 6.333 | 1.709 | 235.458 | [1.584](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | 12 | 6 × 4 | 13 | 6.875 | 7.125 | 1.125 | 153.250 | [0.583](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | 12 | 7 × 5 | 9 | 6.458 | 19.834 | 1.667 | 233.833 | [1.250](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | 12 | 5 × 8 | 18 | 5.167 | 5.292 | 2.625 | 180.833 | [1.625](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | 12 | 5 × 10 | 19 | 5.167 | 5.375 | 2.000 | 206.583 | [1.541](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | 12 | 8 × 7 | 16 | 9.166 | 25.208 | 2.042 | 371.458 | [1.583](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | 12 | 7 × 8 | 20 | 8.875 | 23.042 | 2.667 | 320.167 | [2.667](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | 12 | 6 × 3 | 15 | 20.583 | 25.542 | 4.167 | 381.750 | [2.750](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | 12 | 6 × 5 | 8 | 14.542 | 15.375 | 4.959 | 475.292 | [3.584](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | 12 | 3 × 9 | 13 | 1.583 | 2.500 | 1.667 | 86.750 | [1.000](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | 12 | 4 × 5 | 19 | 3.583 | 3.959 | 1.708 | 93.375 | [0.834](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | 12 | 7 × 4 | 16 | 8.583 | 22.333 | 1.042 | 196.041 | [0.875](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | 4,096 | 6 × 5 | 20 | 10.791 | 10.209 | 206.125 | 415.000 | [1.292](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | 4,096 | 4 × 4 | 27 | 4.458 | 4.125 | 332.708 | 200.333 | [0.667](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | 4,096 | 6 × 6 | 17 | 14.209 | 14.250 | 112.125 | 447.291 | [1.583](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | 4,096 | 7 × 8 | 34 | 18.625 | 34.875 | 777.541 | 695.541 | [4.333](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | 4,096 | 7 × 7 | 37 | 29.750 | 64.333 | 420.625 | 657.583 | [2.416](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | 4,096 | 8 × 8 | 27 | 21.125 | 52.041 | 93.750 | 826.333 | [0.750](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | 4,096 | 6 × 3 | 25 | 16.083 | 15.834 | 202.625 | 468.792 | [1.459](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | 4,096 | 5 × 8 | 26 | 12.959 | 13.250 | 235.750 | 330.541 | [1.125](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | 4,096 | 7 × 6 | 20 | 16.041 | 40.250 | 340.541 | 594.125 | [1.917](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | 4,096 | 6 × 8 | 27 | 17.416 | 18.709 | 236.375 | 470.041 | [1.459](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | 4,096 | 8 × 7 | 25 | 24.333 | 52.541 | 945.625 | 787.000 | [4.083](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | 4,096 | 8 × 4 | 24 | 35.500 | 145.500 | 359.625 | 690.916 | [1.708](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | 4,096 | 6 × 7 | 22 | 9.292 | 8.667 | 206.125 | 454.334 | [1.709](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | 4,096 | 6 × 4 | 21 | 10.666 | 10.750 | 229.458 | 407.917 | [0.541](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | 4,096 | 7 × 5 | 17 | 8.084 | 19.459 | 325.959 | 536.250 | [1.250](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | 4,096 | 5 × 8 | 26 | 12.833 | 12.708 | 363.042 | 337.750 | [1.750](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | 4,096 | 5 × 10 | 27 | 12.583 | 11.333 | 186.583 | 398.541 | [1.833](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | 4,096 | 8 × 7 | 24 | 20.541 | 50.167 | 318.583 | 790.750 | [1.792](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | 4,096 | 7 × 8 | 27 | 21.375 | 49.209 | 473.583 | 624.916 | [3.500](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | 4,096 | 6 × 3 | 23 | 9.375 | 13.584 | 233.333 | 386.250 | [0.958](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | 4,096 | 6 × 5 | 23 | 11.000 | 11.334 | 241.709 | 423.833 | [1.625](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | 4,096 | 3 × 9 | 18 | 5.375 | 7.667 | 132.292 | 161.916 | [1.125](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | 4,096 | 4 × 5 | 24 | 5.458 | 4.875 | 264.917 | 213.500 | [1.250](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | 4,096 | 7 × 4 | 25 | 16.500 | 34.708 | 177.500 | 516.292 | [1.167](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | 200,000 | 6 × 5 | 25 | 10.000 | 10.000 | 9899.833 | 552.208 | [1.333](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | 200,000 | 4 × 4 | 33 | 8.542 | 7.333 | 18796.750 | 304.625 | [1.375](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | 200,000 | 6 × 6 | 22 | 19.958 | 20.375 | 6360.292 | 644.250 | [3.209](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | 200,000 | 7 × 8 | 39 | 16.042 | 32.000 | 37266.084 | 859.333 | [4.083](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | 200,000 | 7 × 7 | 54 | 42.333 | 77.833 | 23007.792 | 890.291 | [4.375](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | 200,000 | 8 × 8 | 32 | 23.917 | 56.583 | 6976.916 | 1144.458 | [1.125](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | 200,000 | 6 × 3 | 31 | 19.333 | 17.167 | 9640.750 | 569.917 | [2.208](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | 200,000 | 5 × 8 | 31 | 13.666 | 13.333 | 11937.542 | 449.000 | [1.209](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | 200,000 | 7 × 6 | 26 | 16.667 | 41.084 | 16379.708 | 825.250 | [3.625](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | 200,000 | 6 × 8 | 39 | 19.041 | 17.916 | 13072.292 | 630.208 | [1.583](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | 200,000 | 8 × 7 | 30 | 27.000 | 58.958 | 45902.958 | 1097.333 | [4.459](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | 200,000 | 8 × 4 | 29 | 43.250 | 193.334 | 18559.292 | 1090.167 | [3.417](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | 200,000 | 6 × 7 | 28 | 13.666 | 13.792 | 10472.542 | 658.125 | [2.917](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | 200,000 | 6 × 4 | 27 | 11.042 | 10.792 | 10624.375 | 536.792 | [0.500](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | 200,000 | 7 × 5 | 23 | 9.291 | 20.292 | 16483.167 | 783.708 | [3.166](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | 200,000 | 5 × 8 | 32 | 16.167 | 16.959 | 19694.458 | 456.208 | [3.333](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | 200,000 | 5 × 10 | 33 | 11.042 | 10.125 | 11491.375 | 494.666 | [2.875](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | 200,000 | 8 × 7 | 30 | 22.791 | 55.292 | 15552.250 | 1122.583 | [2.167](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | 200,000 | 7 × 8 | 33 | 22.250 | 52.292 | 24229.083 | 828.125 | [3.875](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | 200,000 | 6 × 3 | 29 | 12.041 | 13.084 | 11796.667 | 568.375 | [1.167](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | 200,000 | 6 × 5 | 34 | 11.042 | 12.250 | 16345.333 | 572.166 | [4.792](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | 200,000 | 3 × 9 | 24 | 5.833 | 9.041 | 6595.334 | 229.000 | [1.333](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | 200,000 | 4 × 5 | 30 | 4.625 | 4.250 | 13177.542 | 284.250 | [1.209](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | 200,000 | 7 × 4 | 30 | 16.875 | 38.208 | 8783.250 | 719.083 | [1.583](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | 10¹⁵ | 6 × 5 | 57 | 10.791 | 10.708 | — | 1483.375 | [1.875](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | 10¹⁵ | 4 × 4 | 65 | 5.167 | 4.791 | — | 825.083 | [0.791](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | 10¹⁵ | 6 × 6 | 54 | 17.667 | 17.000 | — | 1591.958 | [1.917](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | 10¹⁵ | 7 × 8 | 71 | 15.625 | 31.084 | — | 2195.250 | [4.458](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | 10¹⁵ | 7 × 7 | 150 | 44.583 | 76.292 | — | 2334.250 | [3.333](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | 10¹⁵ | 8 × 8 | 64 | 22.083 | 53.500 | — | 2696.584 | [1.292](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | 10¹⁵ | 6 × 3 | 63 | 12.416 | 12.500 | — | 1547.458 | [0.959](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | 10¹⁵ | 5 × 8 | 63 | 13.958 | 13.250 | — | 1173.917 | [1.708](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | 10¹⁵ | 7 × 6 | 58 | 20.166 | 47.084 | — | 2224.792 | [4.750](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | 10¹⁵ | 6 × 8 | 103 | 20.792 | 21.291 | — | 1760.000 | [3.000](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | 10¹⁵ | 8 × 7 | 63 | 38.834 | 65.750 | — | 2814.791 | [8.584](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | 10¹⁵ | 8 × 4 | 62 | 43.791 | 227.834 | — | 3009.125 | [3.792](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | 10¹⁵ | 6 × 7 | 60 | 15.625 | 15.125 | — | 1644.458 | [2.000](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | 10¹⁵ | 6 × 4 | 59 | 10.208 | 10.000 | — | 1464.334 | [0.750](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | 10¹⁵ | 7 × 5 | 55 | 7.750 | 18.250 | — | 2049.292 | [1.958](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | 10¹⁵ | 5 × 8 | 64 | 13.375 | 12.875 | — | 1162.625 | [2.250](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | 10¹⁵ | 5 × 10 | 65 | 10.667 | 9.292 | — | 1240.208 | [3.000](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | 10¹⁵ | 8 × 7 | 62 | 42.500 | 79.125 | — | 3416.416 | [5.125](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | 10¹⁵ | 7 × 8 | 65 | 31.416 | 59.583 | — | 2522.417 | [7.083](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | 10¹⁵ | 6 × 3 | 61 | 10.250 | 10.709 | — | 1564.375 | [1.291](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | 10¹⁵ | 6 × 5 | 98 | 12.833 | 12.333 | — | 1821.875 | [4.542](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | 10¹⁵ | 3 × 9 | 56 | 5.792 | 7.458 | — | 536.250 | [1.500](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | 10¹⁵ | 4 × 5 | 62 | 5.125 | 5.000 | — | 790.667 | [1.958](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | 10¹⁵ | 7 × 4 | 63 | 16.417 | 34.417 | — | 1971.459 | [1.625](specialists/CR/README.md) |
| Reserved | [D](new/D/README.md) | 12 | 8 × 7 | 10 | 7.792 | 23.167 | 2.125 | 372.041 | — |
| Reserved | [G](new/G/README.md) | 12 | 6 × 9 | 20 | 16.334 | 16.542 | 7.375 | 692.250 | — |
| Reserved | [R](new/R/README.md) | 12 | 6 × 3 | 17 | 7.500 | 8.833 | 1.959 | 146.166 | — |
| Reserved | [V](new/V/README.md) | 12 | 5 × 9 | 12 | 4.750 | 4.875 | 1.667 | 194.625 | — |
| Reserved | [AA](new/AA/README.md) | 12 | 5 × 4 | 18 | 5.917 | 5.959 | 2.208 | 112.375 | — |
| Reserved | [AE](new/AE/README.md) | 12 | 7 × 10 | 19 | 10.042 | 23.375 | 2.625 | 405.833 | — |
| Reserved | [AM](new/AM/README.md) | 12 | 8 × 2 | 17 | 10.542 | 21.458 | 1.250 | 212.042 | — |
| Reserved | [AN](new/AN/README.md) | 12 | 5 × 7 | 20 | 5.375 | 5.416 | 2.792 | 166.500 | — |
| Reserved | [AS](new/AS/README.md) | 12 | 6 × 10 | 17 | 6.792 | 6.792 | 2.208 | 285.834 | — |
| Reserved | [AY](new/AY/README.md) | 12 | 8 × 6 | 10 | 8.709 | 25.125 | 2.166 | 370.459 | — |
| Reserved | [BD](new/BD/README.md) | 12 | 6 × 8 | 9 | 5.375 | 5.583 | 1.167 | 253.875 | — |
| Reserved | [BH](new/BH/README.md) | 12 | 5 × 7 | 19 | 4.667 | 4.917 | 1.958 | 161.625 | — |
| Reserved | [BJ](new/BJ/README.md) | 12 | 5 × 6 | 17 | 5.583 | 5.459 | 1.708 | 138.916 | — |
| Reserved | [BO](new/BO/README.md) | 12 | 6 × 4 | 9 | 5.375 | 5.792 | 2.833 | 150.917 | — |
| Reserved | [BP](new/BP/README.md) | 12 | 5 × 3 | 13 | 5.625 | 6.875 | 1.250 | 102.667 | — |
| Reserved | [BQ](new/BQ/README.md) | 12 | 7 × 8 | 13 | 7.334 | 21.750 | 1.791 | 336.416 | — |
| Reserved | [BT](new/BT/README.md) | 12 | 4 × 4 | 18 | 3.959 | 4.167 | 1.958 | 75.000 | — |
| Reserved | [BU](new/BU/README.md) | 12 | 8 × 5 | 14 | 8.708 | 25.208 | 1.875 | 311.916 | — |
| Reserved | [BW](new/BW/README.md) | 12 | 5 × 6 | 15 | 5.708 | 5.667 | 1.708 | 142.292 | — |
| Reserved | [BY](new/BY/README.md) | 12 | 6 × 5 | 6 | 5.750 | 6.334 | 2.084 | 180.833 | — |
| Reserved | [CI](new/CI/README.md) | 12 | 5 × 8 | 11 | 4.500 | 4.667 | 2.542 | 177.708 | — |
| Reserved | [CJ](new/CJ/README.md) | 12 | 4 × 6 | 16 | 4.166 | 4.208 | 1.958 | 100.083 | — |
| Reserved | [CO](new/CO/README.md) | 12 | 6 × 6 | 11 | 6.375 | 6.708 | 2.333 | 193.250 | — |
| Reserved | [CR](new/CR/README.md) | 12 | 5 × 4 | 8 | 3.959 | 4.333 | 1.625 | 105.500 | — |
| Reserved | [D](new/D/README.md) | 4,096 | 8 × 7 | 18 | 56.625 | 210.500 | 568.458 | 824.917 | — |
| Reserved | [G](new/G/README.md) | 4,096 | 6 × 9 | 28 | 12.250 | 11.541 | 287.458 | 520.125 | — |
| Reserved | [R](new/R/README.md) | 4,096 | 6 × 3 | 25 | 10.208 | 11.917 | 358.458 | 392.541 | — |
| Reserved | [V](new/V/README.md) | 4,096 | 5 × 9 | 15 | 21.667 | 22.416 | 365.625 | 352.042 | — |
| Reserved | [AA](new/AA/README.md) | 4,096 | 5 × 4 | 26 | 8.417 | 9.583 | 373.125 | 273.666 | — |
| Reserved | [AE](new/AE/README.md) | 4,096 | 7 × 10 | 22 | 24.084 | 50.375 | 403.084 | 780.625 | — |
| Reserved | [AM](new/AM/README.md) | 4,096 | 8 × 2 | 19 | 9.708 | 21.750 | 236.500 | 645.792 | — |
| Reserved | [AN](new/AN/README.md) | 4,096 | 5 × 7 | 25 | 15.792 | 16.250 | 393.667 | 329.375 | — |
| Reserved | [AS](new/AS/README.md) | 4,096 | 6 × 10 | 25 | 15.709 | 14.834 | 150.834 | 538.750 | — |
| Reserved | [AY](new/AY/README.md) | 4,096 | 8 × 6 | 18 | 18.708 | 49.375 | 239.000 | 816.917 | — |
| Reserved | [BD](new/BD/README.md) | 4,096 | 6 × 8 | 23 | 13.083 | 13.667 | 369.125 | 451.041 | — |
| Reserved | [BH](new/BH/README.md) | 4,096 | 5 × 7 | 26 | 8.917 | 8.417 | 247.125 | 345.166 | — |
| Reserved | [BJ](new/BJ/README.md) | 4,096 | 5 × 6 | 25 | 15.208 | 15.750 | 252.292 | 358.000 | — |
| Reserved | [BO](new/BO/README.md) | 4,096 | 6 × 4 | 18 | 10.875 | 11.334 | 285.041 | 387.334 | — |
| Reserved | [BP](new/BP/README.md) | 4,096 | 5 × 3 | 22 | 7.792 | 7.750 | 334.083 | 280.875 | — |
| Reserved | [BQ](new/BQ/README.md) | 4,096 | 7 × 8 | 21 | 16.041 | 43.209 | 448.291 | 601.750 | — |
| Reserved | [BT](new/BT/README.md) | 4,096 | 4 × 4 | 27 | 5.791 | 5.375 | 425.375 | 202.042 | — |
| Reserved | [BU](new/BU/README.md) | 4,096 | 8 × 5 | 23 | 15.083 | 35.333 | 345.834 | 703.958 | — |
| Reserved | [BW](new/BW/README.md) | 4,096 | 5 × 6 | 20 | 13.125 | 12.292 | 164.625 | 327.333 | — |
| Reserved | [BY](new/BY/README.md) | 4,096 | 6 × 5 | 18 | 98.041 | 88.750 | 424.500 | 484.792 | — |
| Reserved | [CI](new/CI/README.md) | 4,096 | 5 × 8 | 19 | 8.500 | 7.584 | 303.041 | 338.542 | — |
| Reserved | [CJ](new/CJ/README.md) | 4,096 | 4 × 6 | 24 | 10.250 | 7.416 | 272.458 | 262.250 | — |
| Reserved | [CO](new/CO/README.md) | 4,096 | 6 × 6 | 11 | 9.333 | 8.458 | 279.958 | 449.083 | — |
| Reserved | [CR](new/CR/README.md) | 4,096 | 5 × 4 | 13 | 14.333 | 15.916 | 156.250 | 274.916 | — |
| Reserved | [D](new/D/README.md) | 200,000 | 8 × 7 | 23 | 67.208 | 257.667 | 27968.458 | 1168.459 | — |
| Reserved | [G](new/G/README.md) | 200,000 | 6 × 9 | 34 | 12.917 | 12.041 | 14682.959 | 674.625 | — |
| Reserved | [R](new/R/README.md) | 200,000 | 6 × 3 | 37 | 21.708 | 21.666 | 25459.875 | 591.459 | — |
| Reserved | [V](new/V/README.md) | 200,000 | 5 × 9 | 21 | 26.625 | 26.667 | 18616.042 | 500.041 | — |
| Reserved | [AA](new/AA/README.md) | 200,000 | 5 × 4 | 37 | 10.416 | 10.584 | 23132.208 | 401.084 | — |
| Reserved | [AE](new/AE/README.md) | 200,000 | 7 × 10 | 27 | 17.458 | 38.000 | 19623.292 | 911.458 | — |
| Reserved | [AM](new/AM/README.md) | 200,000 | 8 × 2 | 24 | 10.625 | 21.708 | 11444.166 | 889.750 | — |
| Reserved | [AN](new/AN/README.md) | 200,000 | 5 × 7 | 31 | 17.917 | 17.500 | 19511.458 | 468.667 | — |
| Reserved | [AS](new/AS/README.md) | 200,000 | 6 × 10 | 30 | 14.750 | 13.083 | 7469.959 | 682.000 | — |
| Reserved | [AY](new/AY/README.md) | 200,000 | 8 × 6 | 24 | 16.583 | 41.917 | 10982.084 | 1033.958 | — |
| Reserved | [BD](new/BD/README.md) | 200,000 | 6 × 8 | 34 | 13.750 | 14.125 | 23922.833 | 624.709 | — |
| Reserved | [BH](new/BH/README.md) | 200,000 | 5 × 7 | 32 | 9.417 | 8.709 | 12220.500 | 462.083 | — |
| Reserved | [BJ](new/BJ/README.md) | 200,000 | 5 × 6 | 31 | 21.292 | 21.625 | 12941.542 | 491.208 | — |
| Reserved | [BO](new/BO/README.md) | 200,000 | 6 × 4 | 23 | 11.166 | 11.291 | 13540.333 | 541.208 | — |
| Reserved | [BP](new/BP/README.md) | 200,000 | 5 × 3 | 27 | 9.041 | 8.333 | 17090.792 | 402.500 | — |
| Reserved | [BQ](new/BQ/README.md) | 200,000 | 7 × 8 | 27 | 21.916 | 50.041 | 22689.375 | 838.583 | — |
| Reserved | [BT](new/BT/README.md) | 200,000 | 4 × 4 | 32 | 5.500 | 4.375 | 20236.125 | 269.750 | — |
| Reserved | [BU](new/BU/README.md) | 200,000 | 8 × 5 | 28 | 17.000 | 39.042 | 17771.458 | 1007.458 | — |
| Reserved | [BW](new/BW/README.md) | 200,000 | 5 × 6 | 26 | 12.125 | 12.500 | 8010.042 | 435.917 | — |
| Reserved | [BY](new/BY/README.md) | 200,000 | 6 × 5 | 29 | 107.709 | 113.292 | 19390.917 | 580.125 | — |
| Reserved | [CI](new/CI/README.md) | 200,000 | 5 × 8 | 25 | 12.583 | 9.959 | 14913.000 | 464.625 | — |
| Reserved | [CJ](new/CJ/README.md) | 200,000 | 4 × 6 | 30 | 7.584 | 6.708 | 12376.458 | 310.459 | — |
| Reserved | [CO](new/CO/README.md) | 200,000 | 6 × 6 | 11 | 9.125 | 8.167 | 14656.125 | 636.834 | — |
| Reserved | [CR](new/CR/README.md) | 200,000 | 5 × 4 | 19 | 14.333 | 15.208 | 8286.167 | 383.833 | — |
| Reserved | [D](new/D/README.md) | 10¹⁵ | 8 × 7 | 56 | 65.917 | 339.292 | — | 2868.666 | — |
| Reserved | [G](new/G/README.md) | 10¹⁵ | 6 × 9 | 66 | 12.666 | 11.667 | — | 1613.667 | — |
| Reserved | [R](new/R/README.md) | 10¹⁵ | 6 × 3 | 101 | 13.125 | 13.459 | — | 1656.416 | — |
| Reserved | [V](new/V/README.md) | 10¹⁵ | 5 × 9 | 53 | 22.166 | 22.958 | — | 1160.625 | — |
| Reserved | [AA](new/AA/README.md) | 10¹⁵ | 5 × 4 | 102 | 9.875 | 10.125 | — | 1195.000 | — |
| Reserved | [AE](new/AE/README.md) | 10¹⁵ | 7 × 10 | 59 | 18.084 | 37.667 | — | 2187.750 | — |
| Reserved | [AM](new/AM/README.md) | 10¹⁵ | 8 × 2 | 56 | 10.833 | 23.167 | — | 2677.375 | — |
| Reserved | [AN](new/AN/README.md) | 10¹⁵ | 5 × 7 | 63 | 25.042 | 25.167 | — | 1188.458 | — |
| Reserved | [AS](new/AS/README.md) | 10¹⁵ | 6 × 10 | 62 | 13.209 | 12.167 | — | 1602.333 | — |
| Reserved | [AY](new/AY/README.md) | 10¹⁵ | 8 × 6 | 56 | 21.458 | 47.667 | — | 2738.041 | — |
| Reserved | [BD](new/BD/README.md) | 10¹⁵ | 6 × 8 | 99 | 14.375 | 15.291 | — | 1697.500 | — |
| Reserved | [BH](new/BH/README.md) | 10¹⁵ | 5 × 7 | 64 | 11.709 | 11.125 | — | 1158.042 | — |
| Reserved | [BJ](new/BJ/README.md) | 10¹⁵ | 5 × 6 | 63 | 21.834 | 17.875 | — | 1264.375 | — |
| Reserved | [BO](new/BO/README.md) | 10¹⁵ | 6 × 4 | 55 | 10.833 | 11.458 | — | 1506.417 | — |
| Reserved | [BP](new/BP/README.md) | 10¹⁵ | 5 × 3 | 60 | 9.334 | 9.458 | — | 1130.500 | — |
| Reserved | [BQ](new/BQ/README.md) | 10¹⁵ | 7 × 8 | 59 | 16.375 | 42.500 | — | 2058.167 | — |
| Reserved | [BT](new/BT/README.md) | 10¹⁵ | 4 × 4 | 65 | 5.125 | 4.583 | — | 791.792 | — |
| Reserved | [BU](new/BU/README.md) | 10¹⁵ | 8 × 5 | 61 | 14.167 | 34.250 | — | 2653.000 | — |
| Reserved | [BW](new/BW/README.md) | 10¹⁵ | 5 × 6 | 58 | 18.625 | 17.292 | — | 1181.250 | — |
| Reserved | [BY](new/BY/README.md) | 10¹⁵ | 6 × 5 | 94 | 262.292 | 267.708 | — | 1581.709 | — |
| Reserved | [CI](new/CI/README.md) | 10¹⁵ | 5 × 8 | 57 | 8.458 | 8.000 | — | 1205.375 | — |
| Reserved | [CJ](new/CJ/README.md) | 10¹⁵ | 4 × 6 | 62 | 11.083 | 9.750 | — | 875.917 | — |
| Reserved | [CO](new/CO/README.md) | 10¹⁵ | 6 × 6 | 11 | 9.792 | 8.917 | — | 1656.042 | — |
| Reserved | [CR](new/CR/README.md) | 10¹⁵ | 5 × 4 | 51 | 13.792 | 15.292 | — | 1074.916 | — |
