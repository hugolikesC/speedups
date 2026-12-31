# Is there work left to remove after startup?

[Original packet experiment](RESULTS.md) · [Code](variants.py) · [First pass](measurements/variants-1.jsonl) · [Reverse pass](measurements/variants-2.jsonl)

These are in-process Python calls with immutable jobs already decoded. All 24 application families are familiar. The new seeds are fixed across sizes. A is a second hand-written batch solver, X the original specialist and D the ordinary application code. These are independent alternatives for each application. No choice was made after timing.

Both passes ran on the same Apple Silicon Mac using CPython 3.13 and 3.15. Within each batch, count all setup, result construction and calculation after entry. Exclude imports, interpreter startup, generating and parsing inputs, and checking the answers. Each method ran in seven interleaved blocks per batch, with both orders reversed on the second pass. All 4,032 calls returned the expected answers. The ratio divides each rival’s sum of job medians by the sum for A. A ratio above one favors A. Each row compares 24 jobs.

| Pass | Requests | Rival | A ms | Rival ms | Ratio | Wins | Ties | Losses | Low | High |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 | D | 0.0330 | 0.5332 | 16.157× | 24 | 0 | 0 | 2.067× | 103.516× |
| 1 | 1 | X | 0.0330 | 0.0334 | 1.013× | 13 | 2 | 9 | 0.645× | 1.548× |
| 1 | 8 | D | 0.2581 | 4.0129 | 15.546× | 24 | 0 | 0 | 4.861× | 36.622× |
| 1 | 8 | X | 0.2581 | 0.2621 | 1.016× | 17 | 0 | 7 | 0.839× | 1.230× |
| 1 | 32 | D | 1.0361 | 16.3916 | 15.820× | 24 | 0 | 0 | 5.853× | 31.013× |
| 1 | 32 | X | 1.0361 | 1.1033 | 1.065× | 12 | 0 | 12 | 0.874× | 2.198× |
| 1 | 128 | D | 4.3351 | 69.2853 | 15.982× | 24 | 0 | 0 | 4.664× | 29.288× |
| 1 | 128 | X | 4.3351 | 4.3034 | 0.993× | 13 | 0 | 11 | 0.857× | 1.092× |
| 2 | 1 | D | 0.0283 | 0.5432 | 19.172× | 24 | 0 | 0 | 2.334× | 138.975× |
| 2 | 1 | X | 0.0283 | 0.0289 | 1.021× | 15 | 3 | 6 | 0.524× | 1.593× |
| 2 | 8 | D | 0.2200 | 3.9020 | 17.740× | 24 | 0 | 0 | 5.129× | 44.700× |
| 2 | 8 | X | 0.2200 | 0.2212 | 1.006× | 11 | 0 | 13 | 0.910× | 1.196× |
| 2 | 32 | D | 0.8725 | 16.3976 | 18.795× | 24 | 0 | 0 | 5.691× | 39.810× |
| 2 | 32 | X | 0.8725 | 0.8832 | 1.012× | 11 | 0 | 13 | 0.913× | 1.147× |
| 2 | 128 | D | 3.5468 | 65.8502 | 18.566× | 24 | 0 | 0 | 5.591× | 37.078× |
| 2 | 128 | X | 3.5468 | 3.5722 | 1.007× | 12 | 0 | 12 | 0.856× | 1.123× |

## Individual job medians in microseconds

| Application | Size | A first | X first | D first | A second | X second | D second |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [D](variants/D/README.md) | 1 | 0.917 | 1.041 | 45.166 | 0.833 | 1.000 | 45.000 |
| [G](variants/G/README.md) | 1 | 0.792 | 0.834 | 3.125 | 0.625 | 0.667 | 2.958 |
| [R](variants/R/README.md) | 1 | 0.666 | 0.792 | 1.917 | 0.583 | 0.583 | 1.792 |
| [V](variants/V/README.md) | 1 | 1.292 | 2.000 | 23.792 | 1.125 | 1.792 | 27.125 |
| [AA](variants/AA/README.md) | 1 | 0.334 | 0.333 | 1.708 | 0.250 | 0.292 | 1.542 |
| [AE](variants/AE/README.md) | 1 | 0.625 | 0.625 | 1.292 | 0.500 | 0.541 | 1.167 |
| [AM](variants/AM/README.md) | 1 | 0.333 | 0.459 | 6.334 | 0.292 | 0.416 | 6.792 |
| [AN](variants/AN/README.md) | 1 | 3.375 | 3.541 | 41.083 | 2.958 | 3.000 | 29.125 |
| [AS](variants/AS/README.md) | 1 | 1.916 | 1.750 | 7.250 | 1.500 | 1.209 | 5.041 |
| [AY](variants/AY/README.md) | 1 | 1.416 | 1.417 | 4.000 | 1.291 | 1.250 | 3.500 |
| [BD](variants/BD/README.md) | 1 | 1.666 | 1.542 | 5.250 | 1.334 | 1.375 | 3.959 |
| [BH](variants/BH/README.md) | 1 | 0.875 | 0.917 | 3.167 | 0.791 | 0.792 | 2.833 |
| [BJ](variants/BJ/README.md) | 1 | 1.334 | 1.459 | 10.875 | 1.125 | 1.375 | 8.875 |
| [BO](variants/BO/README.md) | 1 | 0.375 | 0.375 | 3.834 | 0.292 | 0.333 | 3.042 |
| [BP](variants/BP/README.md) | 1 | 0.334 | 0.333 | 7.583 | 0.292 | 0.292 | 7.334 |
| [BQ](variants/BQ/README.md) | 1 | 1.167 | 1.209 | 2.584 | 0.875 | 0.875 | 2.084 |
| [BT](variants/BT/README.md) | 1 | 0.833 | 0.875 | 37.209 | 0.500 | 0.750 | 36.583 |
| [BU](variants/BU/README.md) | 1 | 1.791 | 1.667 | 44.167 | 1.708 | 1.250 | 49.083 |
| [BW](variants/BW/README.md) | 1 | 1.167 | 1.042 | 7.167 | 1.125 | 1.167 | 6.375 |
| [BY](variants/BY/README.md) | 1 | 1.875 | 1.209 | 52.125 | 1.750 | 0.917 | 56.208 |
| [CI](variants/CI/README.md) | 1 | 5.750 | 5.875 | 39.167 | 5.000 | 5.375 | 30.750 |
| [CJ](variants/CJ/README.md) | 1 | 1.750 | 2.083 | 9.875 | 1.584 | 1.834 | 7.792 |
| [CO](variants/CO/README.md) | 1 | 1.666 | 1.334 | 172.458 | 1.458 | 1.292 | 202.625 |
| [CR](variants/CR/README.md) | 1 | 0.750 | 0.709 | 2.041 | 0.542 | 0.541 | 1.625 |
| [D](variants/D/README.md) | 8 | 6.208 | 7.125 | 195.250 | 5.583 | 6.292 | 183.791 |
| [G](variants/G/README.md) | 8 | 7.166 | 7.375 | 55.667 | 5.875 | 5.958 | 49.041 |
| [R](variants/R/README.md) | 8 | 11.084 | 11.875 | 53.875 | 8.750 | 9.333 | 44.875 |
| [V](variants/V/README.md) | 8 | 16.583 | 14.750 | 293.625 | 13.208 | 12.542 | 306.084 |
| [AA](variants/AA/README.md) | 8 | 6.791 | 6.250 | 144.417 | 5.625 | 5.333 | 141.167 |
| [AE](variants/AE/README.md) | 8 | 8.375 | 8.459 | 166.625 | 7.000 | 6.792 | 154.708 |
| [AM](variants/AM/README.md) | 8 | 12.250 | 12.000 | 70.458 | 10.250 | 9.875 | 63.791 |
| [AN](variants/AN/README.md) | 8 | 15.292 | 15.500 | 186.167 | 13.208 | 14.042 | 174.250 |
| [AS](variants/AS/README.md) | 8 | 7.250 | 7.417 | 115.750 | 6.541 | 6.250 | 117.292 |
| [AY](variants/AY/README.md) | 8 | 10.333 | 10.667 | 104.792 | 9.333 | 9.792 | 97.833 |
| [BD](variants/BD/README.md) | 8 | 9.209 | 9.833 | 225.458 | 6.875 | 6.917 | 229.250 |
| [BH](variants/BH/README.md) | 8 | 7.375 | 6.917 | 103.125 | 6.084 | 6.000 | 108.500 |
| [BJ](variants/BJ/README.md) | 8 | 6.875 | 8.459 | 118.125 | 5.958 | 7.125 | 127.041 |
| [BO](variants/BO/README.md) | 8 | 12.458 | 10.458 | 166.625 | 10.208 | 9.292 | 154.417 |
| [BP](variants/BP/README.md) | 8 | 17.209 | 17.125 | 233.125 | 16.708 | 15.500 | 240.583 |
| [BQ](variants/BQ/README.md) | 8 | 8.209 | 8.291 | 136.334 | 7.125 | 6.791 | 132.709 |
| [BT](variants/BT/README.md) | 8 | 9.834 | 9.917 | 133.917 | 8.167 | 8.083 | 124.416 |
| [BU](variants/BU/README.md) | 8 | 11.625 | 11.209 | 143.167 | 10.125 | 9.875 | 124.667 |
| [BW](variants/BW/README.md) | 8 | 6.500 | 6.625 | 238.041 | 7.042 | 6.625 | 233.792 |
| [BY](variants/BY/README.md) | 8 | 17.667 | 18.750 | 145.875 | 14.500 | 13.583 | 135.375 |
| [CI](variants/CI/README.md) | 8 | 17.583 | 18.792 | 223.916 | 15.250 | 16.750 | 195.833 |
| [CJ](variants/CJ/README.md) | 8 | 10.167 | 10.458 | 94.875 | 9.000 | 9.416 | 84.167 |
| [CO](variants/CO/README.md) | 8 | 9.667 | 10.417 | 309.584 | 7.459 | 8.542 | 333.417 |
| [CR](variants/CR/README.md) | 8 | 12.417 | 13.459 | 354.125 | 10.083 | 10.500 | 345.042 |
| [D](variants/D/README.md) | 32 | 30.250 | 32.500 | 560.750 | 25.666 | 27.416 | 517.625 |
| [G](variants/G/README.md) | 32 | 27.042 | 28.750 | 234.958 | 23.750 | 24.250 | 205.625 |
| [R](variants/R/README.md) | 32 | 43.375 | 45.500 | 253.875 | 34.208 | 36.250 | 194.666 |
| [V](variants/V/README.md) | 32 | 46.000 | 43.125 | 1185.000 | 38.291 | 36.750 | 1256.084 |
| [AA](variants/AA/README.md) | 32 | 31.000 | 27.083 | 620.333 | 24.209 | 23.083 | 610.625 |
| [AE](variants/AE/README.md) | 32 | 41.041 | 40.083 | 652.292 | 38.042 | 37.167 | 632.542 |
| [AM](variants/AM/README.md) | 32 | 40.375 | 40.834 | 247.792 | 34.334 | 39.000 | 255.541 |
| [AN](variants/AN/README.md) | 32 | 54.583 | 56.250 | 512.584 | 50.458 | 53.375 | 493.666 |
| [AS](variants/AS/README.md) | 32 | 35.834 | 35.000 | 522.000 | 30.125 | 28.333 | 525.500 |
| [AY](variants/AY/README.md) | 32 | 37.500 | 38.125 | 1067.709 | 32.583 | 34.667 | 1140.958 |
| [BD](variants/BD/README.md) | 32 | 38.208 | 35.709 | 1184.958 | 33.334 | 32.416 | 1327.042 |
| [BH](variants/BH/README.md) | 32 | 28.667 | 27.250 | 557.958 | 22.583 | 22.541 | 558.750 |
| [BJ](variants/BJ/README.md) | 32 | 33.083 | 36.167 | 466.542 | 27.166 | 31.166 | 475.416 |
| [BO](variants/BO/README.md) | 32 | 41.042 | 38.167 | 605.541 | 35.250 | 32.166 | 561.208 |
| [BP](variants/BP/README.md) | 32 | 64.542 | 64.000 | 634.500 | 58.542 | 58.458 | 653.417 |
| [BQ](variants/BQ/README.md) | 32 | 28.583 | 30.000 | 613.959 | 25.000 | 24.708 | 569.708 |
| [BT](variants/BT/README.md) | 32 | 38.791 | 36.917 | 624.042 | 31.625 | 34.125 | 620.291 |
| [BU](variants/BU/README.md) | 32 | 38.459 | 37.209 | 420.833 | 36.459 | 34.375 | 420.959 |
| [BW](variants/BW/README.md) | 32 | 27.167 | 28.791 | 567.458 | 24.084 | 25.417 | 557.250 |
| [BY](variants/BY/README.md) | 32 | 71.042 | 70.625 | 536.083 | 61.916 | 60.833 | 536.000 |
| [CI](variants/CI/README.md) | 32 | 64.083 | 67.875 | 755.125 | 51.125 | 56.500 | 635.583 |
| [CJ](variants/CJ/README.md) | 32 | 58.166 | 58.875 | 682.417 | 45.333 | 47.875 | 568.625 |
| [CO](variants/CO/README.md) | 32 | 55.917 | 49.542 | 1518.125 | 46.084 | 43.542 | 1733.500 |
| [CR](variants/CR/README.md) | 32 | 61.375 | 134.875 | 1366.750 | 42.292 | 38.750 | 1347.042 |
| [D](variants/D/README.md) | 128 | 119.333 | 127.500 | 2292.792 | 106.375 | 114.583 | 2210.000 |
| [G](variants/G/README.md) | 128 | 124.084 | 126.917 | 1145.584 | 102.917 | 109.500 | 995.292 |
| [R](variants/R/README.md) | 128 | 147.209 | 156.417 | 878.250 | 120.500 | 133.083 | 716.666 |
| [V](variants/V/README.md) | 128 | 175.333 | 166.167 | 4903.208 | 143.042 | 140.417 | 5303.750 |
| [AA](variants/AA/README.md) | 128 | 131.208 | 121.750 | 2162.000 | 100.750 | 92.916 | 2083.333 |
| [AE](variants/AE/README.md) | 128 | 162.250 | 160.625 | 2850.708 | 151.708 | 146.917 | 2790.292 |
| [AM](variants/AM/README.md) | 128 | 201.333 | 175.334 | 939.084 | 156.083 | 152.000 | 872.667 |
| [AN](variants/AN/README.md) | 128 | 246.209 | 233.958 | 2282.334 | 224.250 | 216.750 | 2241.958 |
| [AS](variants/AS/README.md) | 128 | 141.208 | 144.584 | 1914.667 | 130.584 | 125.291 | 1940.708 |
| [AY](variants/AY/README.md) | 128 | 169.666 | 172.292 | 4605.708 | 149.125 | 158.167 | 5007.250 |
| [BD](variants/BD/README.md) | 128 | 160.875 | 152.542 | 3750.583 | 148.125 | 151.083 | 4154.416 |
| [BH](variants/BH/README.md) | 128 | 307.667 | 325.541 | 6035.583 | 103.125 | 99.750 | 2301.000 |
| [BJ](variants/BJ/README.md) | 128 | 142.208 | 154.875 | 1666.084 | 120.000 | 134.750 | 1680.750 |
| [BO](variants/BO/README.md) | 128 | 160.541 | 143.333 | 1920.000 | 140.917 | 120.625 | 1831.792 |
| [BP](variants/BP/README.md) | 128 | 272.709 | 259.709 | 4282.291 | 244.333 | 241.250 | 4452.458 |
| [BQ](variants/BQ/README.md) | 128 | 136.084 | 134.667 | 2810.042 | 114.958 | 114.625 | 2682.375 |
| [BT](variants/BT/README.md) | 128 | 145.792 | 141.000 | 2396.458 | 121.792 | 125.333 | 2215.083 |
| [BU](variants/BU/README.md) | 128 | 151.208 | 151.708 | 1806.458 | 142.083 | 134.958 | 1832.042 |
| [BW](variants/BW/README.md) | 128 | 123.917 | 128.417 | 2341.834 | 103.750 | 108.875 | 2200.208 |
| [BY](variants/BY/README.md) | 128 | 268.416 | 272.958 | 2601.500 | 213.792 | 216.500 | 2538.792 |
| [CI](variants/CI/README.md) | 128 | 241.542 | 263.750 | 2365.833 | 209.208 | 230.916 | 2113.459 |
| [CJ](variants/CJ/README.md) | 128 | 211.167 | 219.166 | 3035.916 | 183.417 | 190.458 | 2778.125 |
| [CO](variants/CO/README.md) | 128 | 247.167 | 211.750 | 5963.833 | 192.292 | 180.250 | 6449.250 |
| [CR](variants/CR/README.md) | 128 | 148.000 | 158.458 | 4334.583 | 123.667 | 133.166 | 4458.500 |
