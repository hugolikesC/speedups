# One formula with equality and threshold conditions

[Plan and example](README.md) · [First readings](measurements/expr-1.jsonl) · [Reverse readings](measurements/expr-2.jsonl) · [Verification](audit.py)

Over 72 reserved jobs, the per-term reduction took 6.860× and 7.248× the time of the selected solver. The other finalist took 1.024× and 1.039× the selected solver’s time. The study missed the full twofold target. It requires all three reserved sizes to clear 2× against the per-term reduction in both passes, no reserved job to slow down by more than 10% against it, and the selected algorithm to at least match the other finalist in total on each reserved pass.

The largest match count occurred on [R](new/R/README.md) at size 8,192. Its 29,355 input rows allow 6,297,257,258,162,598,182,912 possible selections. 111,006,376,396,045,517,926 satisfy every condition. The final answer contains 5 groups. The selected solver took 11.102 ms and 11.523 ms. No large exhaustive loops were timed or extrapolated.

## Methods

* A is [AS](python/AS/README.md), the development selection.
* B is [BT](python/BT/README.md), second in the initial ranking.
* R is the [reference](model.py). It separately evaluates the count and each distributed term, with child summaries, binary search and cumulative sums.
* D enumerates every possible row selection and interprets the tree. It was used only at size four. It checks correctness and is slower than a direct Python expression can be.

The two passes used CPython 3.13.18 and 3.15.3 on one Apple Silicon Mac. Each of the 6,720 calls returned the exact sorted groups, counts and totals. The clock includes planning, reading already prepared Python tuples, computing the result and ordering it. Interpreter startup, imports, generating data, validating inputs and checking outputs are outside it. The second pass reverses job order and all calls within each job. No indexes or plans survive from one call to another. The interpreter can be warm.

Ratios divide each rival’s sum of per-job medians by the corresponding sum for A. Values above one favor A. Each median uses seven observations. The win and loss columns refer to A. The smallest and largest ratios compare individual jobs.

| Pass | Set | Size | Rival | Jobs | Ratio | A wins | Ties | Losses | Min | Max |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Reserved | All | B | 72 | 1.024× | 26 | 0 | 46 | 0.764× | 1.759× |
| 1 | Reserved | All | R | 72 | 6.860× | 57 | 0 | 15 | 0.696× | 16.439× |
| 1 | Reserved | 4 | B | 24 | 0.988× | 12 | 0 | 12 | 0.764× | 1.759× |
| 1 | Reserved | 4 | R | 24 | 1.069× | 9 | 0 | 15 | 0.696× | 3.375× |
| 1 | Reserved | 4 | D | 24 | 0.811× | 6 | 0 | 18 | 0.130× | 3.729× |
| 1 | Reserved | 128 | B | 24 | 0.927× | 0 | 0 | 24 | 0.840× | 1.000× |
| 1 | Reserved | 128 | R | 24 | 4.360× | 24 | 0 | 0 | 2.487× | 6.758× |
| 1 | Reserved | 8192 | B | 24 | 1.027× | 14 | 0 | 10 | 0.899× | 1.205× |
| 1 | Reserved | 8192 | R | 24 | 6.972× | 24 | 0 | 0 | 3.817× | 16.439× |
| 1 | Familiar | All | B | 72 | 1.080× | 37 | 0 | 35 | 0.808× | 1.973× |
| 1 | Familiar | All | R | 72 | 7.757× | 67 | 0 | 5 | 0.661× | 16.902× |
| 1 | Familiar | 4 | B | 24 | 1.181× | 17 | 0 | 7 | 0.808× | 1.973× |
| 1 | Familiar | 4 | R | 24 | 1.237× | 19 | 0 | 5 | 0.661× | 4.090× |
| 1 | Familiar | 4 | D | 24 | 0.632× | 4 | 0 | 20 | 0.123× | 2.092× |
| 1 | Familiar | 128 | B | 24 | 0.936× | 3 | 0 | 21 | 0.830× | 1.188× |
| 1 | Familiar | 128 | R | 24 | 4.566× | 24 | 0 | 0 | 3.184× | 7.702× |
| 1 | Familiar | 8192 | B | 24 | 1.083× | 17 | 0 | 7 | 0.968× | 1.251× |
| 1 | Familiar | 8192 | R | 24 | 7.896× | 24 | 0 | 0 | 5.537× | 16.902× |
| 2 | Reserved | All | B | 72 | 1.039× | 31 | 0 | 41 | 0.759× | 1.761× |
| 2 | Reserved | All | R | 72 | 7.248× | 59 | 0 | 13 | 0.700× | 16.932× |
| 2 | Reserved | 4 | B | 24 | 1.009× | 12 | 0 | 12 | 0.759× | 1.761× |
| 2 | Reserved | 4 | R | 24 | 1.090× | 11 | 0 | 13 | 0.700× | 3.961× |
| 2 | Reserved | 4 | D | 24 | 0.866× | 7 | 0 | 17 | 0.139× | 4.282× |
| 2 | Reserved | 128 | B | 24 | 0.961× | 5 | 0 | 19 | 0.867× | 1.096× |
| 2 | Reserved | 128 | R | 24 | 4.430× | 24 | 0 | 0 | 2.633× | 6.988× |
| 2 | Reserved | 8192 | B | 24 | 1.041× | 14 | 0 | 10 | 0.923× | 1.223× |
| 2 | Reserved | 8192 | R | 24 | 7.374× | 24 | 0 | 0 | 3.837× | 16.932× |
| 2 | Familiar | All | B | 72 | 1.096× | 45 | 0 | 27 | 0.757× | 1.794× |
| 2 | Familiar | All | R | 72 | 8.332× | 67 | 0 | 5 | 0.698× | 16.980× |
| 2 | Familiar | 4 | B | 24 | 1.191× | 18 | 0 | 6 | 0.771× | 1.794× |
| 2 | Familiar | 4 | R | 24 | 1.272× | 19 | 0 | 5 | 0.698× | 3.958× |
| 2 | Familiar | 4 | D | 24 | 0.605× | 3 | 0 | 21 | 0.131× | 1.848× |
| 2 | Familiar | 128 | B | 24 | 0.970× | 8 | 0 | 16 | 0.757× | 1.333× |
| 2 | Familiar | 128 | R | 24 | 4.666× | 24 | 0 | 0 | 1.952× | 7.813× |
| 2 | Familiar | 8192 | B | 24 | 1.099× | 19 | 0 | 5 | 0.947× | 1.321× |
| 2 | Familiar | 8192 | R | 24 | 8.498× | 24 | 0 | 0 | 5.761× | 16.980× |

## Checking the thresholds

* Pass 1 had B/A of 1.02394×. The sizes below 2× were 4. There were 10 reserved jobs where A took over 10% longer than R.
  * [AE](new/AE/README.md) at size 4 took 35.458 µs compared with 27.084 µs.
  * [AM](new/AM/README.md) at size 4 took 59.208 µs compared with 49.542 µs.
  * [AN](new/AN/README.md) at size 4 took 55.000 µs compared with 49.250 µs.
  * [AY](new/AY/README.md) at size 4 took 41.750 µs compared with 29.042 µs.
  * [BJ](new/BJ/README.md) at size 4 took 42.959 µs compared with 38.500 µs.
  * [BP](new/BP/README.md) at size 4 took 47.250 µs compared with 41.292 µs.
  * [BT](new/BT/README.md) at size 4 took 41.791 µs compared with 33.417 µs.
  * [BY](new/BY/README.md) at size 4 took 75.250 µs compared with 63.917 µs.
  * [CJ](new/CJ/README.md) at size 4 took 43.333 µs compared with 37.042 µs.
  * [CO](new/CO/README.md) at size 4 took 51.583 µs compared with 37.667 µs.
* Pass 2 had B/A of 1.03869×. The sizes below 2× were 4. There were 9 reserved jobs where A took over 10% longer than R.
  * [AE](new/AE/README.md) at size 4 took 34.042 µs compared with 26.792 µs.
  * [AN](new/AN/README.md) at size 4 took 56.042 µs compared with 48.167 µs.
  * [AY](new/AY/README.md) at size 4 took 43.250 µs compared with 30.625 µs.
  * [BJ](new/BJ/README.md) at size 4 took 40.750 µs compared with 37.041 µs.
  * [BP](new/BP/README.md) at size 4 took 46.042 µs compared with 38.833 µs.
  * [BT](new/BT/README.md) at size 4 took 42.250 µs compared with 33.375 µs.
  * [BY](new/BY/README.md) at size 4 took 72.958 µs compared with 63.250 µs.
  * [CJ](new/CJ/README.md) at size 4 took 40.833 µs compared with 35.208 µs.
  * [CO](new/CO/README.md) at size 4 took 52.834 µs compared with 37.000 µs.

## Development selection

Sums of per-job medians are in milliseconds on the first 24 generators. The confirmation used separate sizes and seeds.

| Solver | Size 4 | Size 384 | Size 3072 | Total |
| --- | ---: | ---: | ---: | ---: |
| [AS](python/AS/README.md) | 1.452 | 10.757 | 58.953 | 71.162 |
| [BT](python/BT/README.md) | 1.646 | 10.111 | 60.670 | 72.427 |
| [BP](python/BP/README.md) | 1.170 | 10.757 | 63.513 | 75.441 |
| [BW](python/BW/README.md) | 1.336 | 11.352 | 67.250 | 79.938 |
| [CO](python/CO/README.md) | 2.163 | 14.023 | 65.930 | 82.116 |
| [CJ](python/CJ/README.md) | 1.925 | 12.772 | 73.129 | 87.825 |
| [AY](python/AY/README.md) | 1.646 | 12.089 | 76.186 | 89.922 |
| [BY](python/BY/README.md) | 1.221 | 12.369 | 77.733 | 91.324 |
| [V](python/V/README.md) | 1.142 | 11.816 | 79.110 | 92.067 |
| [AA](python/AA/README.md) | 1.649 | 12.916 | 78.732 | 93.297 |
| [CR](python/CR/README.md) | 0.897 | 12.192 | 81.009 | 94.098 |
| [G](python/G/README.md) | 1.327 | 11.905 | 81.714 | 94.945 |
| [R](python/R/README.md) | 0.912 | 12.856 | 84.931 | 98.699 |
| [BO](python/BO/README.md) | 1.646 | 13.363 | 84.106 | 99.115 |
| [BU](python/BU/README.md) | 1.072 | 13.730 | 84.377 | 99.179 |
| [AM](python/AM/README.md) | 0.987 | 12.714 | 88.241 | 101.943 |
| [CI](python/CI/README.md) | 1.385 | 13.412 | 88.242 | 103.039 |
| [BQ](python/BQ/README.md) | 0.969 | 13.255 | 90.822 | 105.046 |
| [AN](python/AN/README.md) | 1.211 | 14.429 | 90.326 | 105.966 |
| [AE](python/AE/README.md) | 1.526 | 14.709 | 91.072 | 107.307 |
| [BD](python/BD/README.md) | 1.227 | 14.835 | 92.921 | 108.983 |
| [BH](python/BH/README.md) | 0.975 | 15.487 | 92.580 | 109.042 |
| [D](python/D/README.md) | 1.248 | 14.228 | 95.691 | 111.168 |
| [BJ](python/BJ/README.md) | 0.978 | 13.985 | 96.786 | 111.748 |

## Pass 1 medians in microseconds

| Set | Job | Size | Rows | Choices | Matches | Groups | Terms | A | B | R | D |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Familiar | [D](applications/D/README.md) | 4 | 12 | 64 | 30 | 2 | 11 | 65.875 | 53.250 | 75.916 | 67.208 |
| Familiar | [G](applications/G/README.md) | 4 | 10 | 12 | 0 | 0 | 7 | 12.083 | 19.167 | 49.417 | 7.334 |
| Familiar | [R](applications/R/README.md) | 4 | 13 | 64 | 24 | 1 | 12 | 81.875 | 71.875 | 93.917 | 67.042 |
| Familiar | [V](applications/V/README.md) | 4 | 15 | 144 | 14 | 4 | 8 | 76.375 | 65.166 | 65.416 | 76.584 |
| Familiar | [AA](applications/AA/README.md) | 4 | 12 | 48 | 48 | 1 | 9 | 51.333 | 58.750 | 61.167 | 80.458 |
| Familiar | [AE](applications/AE/README.md) | 4 | 11 | 48 | 16 | 1 | 8 | 61.250 | 53.083 | 53.541 | 38.083 |
| Familiar | [AM](applications/AM/README.md) | 4 | 13 | 96 | 64 | 1 | 6 | 67.083 | 63.458 | 52.625 | 140.333 |
| Familiar | [AN](applications/AN/README.md) | 4 | 8 | 8 | 0 | 0 | 7 | 12.250 | 17.084 | 43.208 | 4.333 |
| Familiar | [AS](applications/AS/README.md) | 4 | 9 | 12 | 8 | 1 | 14 | 47.584 | 70.541 | 89.542 | 21.000 |
| Familiar | [AY](applications/AY/README.md) | 4 | 7 | 4 | 4 | 4 | 10 | 36.750 | 54.000 | 61.208 | 10.666 |
| Familiar | [BD](applications/BD/README.md) | 4 | 8 | 8 | 4 | 1 | 4 | 49.291 | 46.292 | 32.584 | 10.250 |
| Familiar | [BH](applications/BH/README.md) | 4 | 9 | 16 | 4 | 1 | 7 | 60.959 | 63.209 | 47.125 | 13.333 |
| Familiar | [BJ](applications/BJ/README.md) | 4 | 7 | 4 | 4 | 2 | 9 | 34.042 | 57.959 | 51.500 | 11.250 |
| Familiar | [BO](applications/BO/README.md) | 4 | 7 | 4 | 2 | 1 | 10 | 43.000 | 69.750 | 58.667 | 7.958 |
| Familiar | [BP](applications/BP/README.md) | 4 | 8 | 8 | 0 | 0 | 7 | 16.000 | 22.792 | 44.625 | 3.792 |
| Familiar | [BQ](applications/BQ/README.md) | 4 | 8 | 8 | 8 | 1 | 12 | 52.417 | 66.750 | 62.916 | 21.625 |
| Familiar | [BT](applications/BT/README.md) | 4 | 7 | 4 | 2 | 1 | 7 | 39.167 | 58.000 | 45.000 | 7.375 |
| Familiar | [BU](applications/BU/README.md) | 4 | 8 | 4 | 3 | 1 | 9 | 48.792 | 72.750 | 63.541 | 10.542 |
| Familiar | [BW](applications/BW/README.md) | 4 | 9 | 12 | 11 | 1 | 9 | 59.541 | 65.583 | 64.125 | 27.417 |
| Familiar | [BY](applications/BY/README.md) | 4 | 9 | 8 | 8 | 1 | 12 | 66.041 | 83.167 | 82.959 | 28.250 |
| Familiar | [CI](applications/CI/README.md) | 4 | 14 | 80 | 17 | 3 | 9 | 66.167 | 64.250 | 77.625 | 49.209 |
| Familiar | [CJ](applications/CJ/README.md) | 4 | 7 | 4 | 4 | 3 | 9 | 35.250 | 54.917 | 49.709 | 9.666 |
| Familiar | [CO](applications/CO/README.md) | 4 | 7 | 4 | 4 | 1 | 6 | 36.208 | 47.500 | 37.166 | 8.459 |
| Familiar | [CR](applications/CR/README.md) | 4 | 8 | 8 | 0 | 0 | 9 | 28.000 | 55.250 | 55.458 | 3.458 |
| Familiar | [D](applications/D/README.md) | 128 | 384 | 2,097,152 | 26,854 | 55 | 11 | 185.750 | 172.250 | 1430.667 | — |
| Familiar | [G](applications/G/README.md) | 128 | 157 | 172,032 | 669 | 128 | 7 | 123.916 | 122.583 | 454.958 | — |
| Familiar | [R](applications/R/README.md) | 128 | 392 | 16,777,216 | 756,911 | 8 | 12 | 271.542 | 257.542 | 1661.416 | — |
| Familiar | [V](applications/V/README.md) | 128 | 456 | 128,966,656 | 9,240 | 21 | 8 | 213.625 | 210.708 | 1132.250 | — |
| Familiar | [AA](applications/AA/README.md) | 128 | 384 | 50,331,648 | 115,400 | 11 | 9 | 211.125 | 194.708 | 1132.500 | — |
| Familiar | [AE](applications/AE/README.md) | 128 | 240 | 196,608 | 1,344 | 4 | 8 | 201.750 | 167.542 | 767.542 | — |
| Familiar | [AM](applications/AM/README.md) | 128 | 416 | 100,663,296 | 284,098 | 16 | 6 | 200.375 | 187.417 | 842.916 | — |
| Familiar | [AN](applications/AN/README.md) | 128 | 194 | 418,304 | 65,784 | 7 | 7 | 151.750 | 134.333 | 516.750 | — |
| Familiar | [AS](applications/AS/README.md) | 128 | 159 | 73,728 | 1,278 | 4 | 14 | 176.625 | 182.833 | 869.208 | — |
| Familiar | [AY](applications/AY/README.md) | 128 | 198 | 1,441,792 | 175,446 | 9 | 10 | 184.209 | 169.625 | 900.458 | — |
| Familiar | [BD](applications/BD/README.md) | 128 | 270 | 1,933,312 | 1,934 | 16 | 4 | 127.250 | 123.500 | 447.166 | — |
| Familiar | [BH](applications/BH/README.md) | 128 | 246 | 6,770,688 | 11,984 | 128 | 7 | 151.125 | 146.375 | 662.833 | — |
| Familiar | [BJ](applications/BJ/README.md) | 128 | 132 | 256 | 128 | 3 | 9 | 90.292 | 96.542 | 410.792 | — |
| Familiar | [BO](applications/BO/README.md) | 128 | 180 | 262,144 | 22,824 | 8 | 10 | 195.291 | 176.583 | 702.833 | — |
| Familiar | [BP](applications/BP/README.md) | 128 | 266 | 11,010,048 | 948,858 | 5 | 7 | 205.667 | 186.541 | 749.791 | — |
| Familiar | [BQ](applications/BQ/README.md) | 128 | 138 | 4,096 | 248 | 3 | 12 | 128.125 | 106.583 | 477.833 | — |
| Familiar | [BT](applications/BT/README.md) | 128 | 156 | 65,536 | 4,306 | 7 | 7 | 147.917 | 132.458 | 470.958 | — |
| Familiar | [BU](applications/BU/README.md) | 128 | 138 | 3,072 | 644 | 2 | 9 | 186.333 | 177.500 | 648.541 | — |
| Familiar | [BW](applications/BW/README.md) | 128 | 247 | 1,376,256 | 105,546 | 4 | 9 | 195.542 | 184.333 | 889.958 | — |
| Familiar | [BY](applications/BY/README.md) | 128 | 256 | 67,108,864 | 100,450 | 21 | 12 | 297.042 | 276.584 | 1306.917 | — |
| Familiar | [CI](applications/CI/README.md) | 128 | 452 | 85,983,232 | 12,198 | 4 | 9 | 252.334 | 244.958 | 1454.708 | — |
| Familiar | [CJ](applications/CJ/README.md) | 128 | 131 | 128 | 128 | 4 | 9 | 67.792 | 80.542 | 402.625 | — |
| Familiar | [CO](applications/CO/README.md) | 128 | 148 | 18,432 | 1,936 | 6 | 6 | 92.083 | 86.791 | 329.875 | — |
| Familiar | [CR](applications/CR/README.md) | 128 | 212 | 524,288 | 44,216 | 6 | 9 | 197.917 | 165.375 | 767.917 | — |
| Familiar | [D](applications/D/README.md) | 8192 | 24576 | 549,755,813,888 | 104,706,405 | 3568 | 11 | 7842.666 | 7589.083 | 90850.250 | — |
| Familiar | [G](applications/G/README.md) | 8192 | 9912 | 116,283,400,519,680 | 114,388,847 | 7894 | 7 | 3824.375 | 4279.792 | 27517.708 | — |
| Familiar | [R](applications/R/README.md) | 8192 | 25088 | 281,474,976,710,656 | 211,797,563,588 | 512 | 12 | 10521.917 | 11411.500 | 106104.333 | — |
| Familiar | [V](applications/V/README.md) | 8192 | 29390 | 2,260,535,139,631,104 | 39,393,062 | 21 | 8 | 8822.250 | 10518.083 | 72448.375 | — |
| Familiar | [AA](applications/AA/README.md) | 8192 | 24576 | 844,424,930,131,968 | 517,960,490 | 683 | 9 | 10262.167 | 10049.833 | 79115.000 | — |
| Familiar | [AE](applications/AE/README.md) | 8192 | 15360 | 51,539,607,552 | 4,723,676 | 256 | 8 | 4397.625 | 5205.834 | 38669.709 | — |
| Familiar | [AM](applications/AM/README.md) | 8192 | 26624 | 1,688,849,860,263,936 | 1,213,809,525 | 1024 | 6 | 10083.667 | 9918.000 | 55829.333 | — |
| Familiar | [AN](applications/AN/README.md) | 8192 | 12350 | 6,706,694,193,152 | 12,990,385,979 | 7 | 7 | 5200.459 | 5671.208 | 32995.000 | — |
| Familiar | [AS](applications/AS/README.md) | 8192 | 10155 | 1,101,659,111,424 | 3,050,764 | 256 | 14 | 5163.209 | 6277.417 | 50114.417 | — |
| Familiar | [AY](applications/AY/README.md) | 8192 | 12630 | 23,467,701,305,344 | 2,471,841,100,954 | 9 | 10 | 7118.042 | 7842.084 | 55906.417 | — |
| Familiar | [BD](applications/BD/README.md) | 8192 | 17908 | 35,132,832,481,280 | 8,356,781 | 1024 | 4 | 5321.250 | 5759.041 | 29658.958 | — |
| Familiar | [BH](applications/BH/README.md) | 8192 | 16398 | 142,174,020,698,112 | 52,266,035 | 8192 | 7 | 5867.000 | 6741.833 | 42399.791 | — |
| Familiar | [BJ](applications/BJ/README.md) | 8192 | 8358 | 721,420,288 | 13,112,863 | 3 | 9 | 3292.333 | 3243.875 | 26342.875 | — |
| Familiar | [BO](applications/BO/README.md) | 8192 | 11520 | 4,398,046,511,104 | 16,181,174,562 | 126 | 10 | 6599.542 | 7465.834 | 44250.000 | — |
| Familiar | [BP](applications/BP/README.md) | 8192 | 17066 | 187,604,171,489,280 | 15,530,958,093,950 | 5 | 7 | 7146.666 | 7494.541 | 43166.708 | — |
| Familiar | [BQ](applications/BQ/README.md) | 8192 | 8735 | 39,745,224,704 | 794,088 | 6 | 12 | 1457.792 | 1451.708 | 24640.166 | — |
| Familiar | [BT](applications/BT/README.md) | 8192 | 9984 | 1,099,511,627,776 | 98,885,978,871 | 410 | 7 | 5255.666 | 5367.750 | 30896.791 | — |
| Familiar | [BU](applications/BU/README.md) | 8192 | 8748 | 1,326,150,844,416 | 175,576,824 | 86 | 9 | 5666.042 | 6212.125 | 40209.500 | — |
| Familiar | [BW](applications/BW/README.md) | 8192 | 15770 | 21,131,239,096,320 | 21,627,560,902 | 4 | 9 | 6909.209 | 7651.458 | 51990.792 | — |
| Familiar | [BY](applications/BY/README.md) | 8192 | 16384 | 72,057,594,037,927,936 | 17,677,126,316,160 | 64 | 12 | 9685.333 | 12118.166 | 75077.542 | — |
| Familiar | [CI](applications/CI/README.md) | 8192 | 28741 | 1,416,858,171,342,848 | 51,583,039 | 4 | 9 | 8892.166 | 9631.417 | 83482.583 | — |
| Familiar | [CJ](applications/CJ/README.md) | 8192 | 8344 | 939,524,096 | 6,232,472 | 4 | 9 | 3139.458 | 3302.708 | 29480.125 | — |
| Familiar | [CO](applications/CO/README.md) | 8192 | 9627 | 197,954,371,584 | 451,578,112 | 8 | 6 | 2398.125 | 2365.208 | 18437.458 | — |
| Familiar | [CR](applications/CR/README.md) | 8192 | 13568 | 8,796,093,022,208 | 22,347,603,757 | 6 | 9 | 6722.833 | 6675.708 | 47305.583 | — |
| Reserved | [D](new/D/README.md) | 4 | 13 | 64 | 32 | 1 | 6 | 53.792 | 55.833 | 52.708 | 70.292 |
| Reserved | [G](new/G/README.md) | 4 | 7 | 4 | 0 | 0 | 8 | 14.125 | 19.917 | 42.125 | 2.750 |
| Reserved | [R](new/R/README.md) | 4 | 15 | 128 | 0 | 0 | 13 | 33.667 | 36.750 | 113.625 | 38.542 |
| Reserved | [V](new/V/README.md) | 4 | 18 | 200 | 16 | 1 | 5 | 55.625 | 44.458 | 54.917 | 74.750 |
| Reserved | [AA](new/AA/README.md) | 4 | 11 | 32 | 16 | 4 | 10 | 84.917 | 82.709 | 78.292 | 59.833 |
| Reserved | [AE](new/AE/README.md) | 4 | 11 | 48 | 27 | 3 | 3 | 35.458 | 30.458 | 27.084 | 35.292 |
| Reserved | [AM](new/AM/README.md) | 4 | 7 | 8 | 2 | 1 | 10 | 59.208 | 54.917 | 49.542 | 7.709 |
| Reserved | [AN](new/AN/README.md) | 4 | 8 | 8 | 8 | 1 | 8 | 55.000 | 60.583 | 49.250 | 22.334 |
| Reserved | [AS](new/AS/README.md) | 4 | 24 | 768 | 37 | 4 | 7 | 70.750 | 60.125 | 86.792 | 263.834 |
| Reserved | [AY](new/AY/README.md) | 4 | 9 | 16 | 8 | 2 | 4 | 41.750 | 45.042 | 29.042 | 18.000 |
| Reserved | [BD](new/BD/README.md) | 4 | 8 | 8 | 0 | 0 | 9 | 28.542 | 32.917 | 49.125 | 3.917 |
| Reserved | [BH](new/BH/README.md) | 4 | 7 | 8 | 8 | 1 | 6 | 33.416 | 38.459 | 34.208 | 12.333 |
| Reserved | [BJ](new/BJ/README.md) | 4 | 12 | 28 | 7 | 4 | 5 | 42.959 | 41.375 | 38.500 | 18.417 |
| Reserved | [BO](new/BO/README.md) | 4 | 6 | 4 | 3 | 2 | 7 | 39.958 | 51.709 | 39.833 | 8.833 |
| Reserved | [BP](new/BP/README.md) | 4 | 7 | 8 | 1 | 1 | 7 | 47.250 | 52.959 | 41.292 | 6.917 |
| Reserved | [BQ](new/BQ/README.md) | 4 | 13 | 96 | 36 | 3 | 10 | 88.000 | 67.208 | 81.625 | 100.875 |
| Reserved | [BT](new/BT/README.md) | 4 | 7 | 4 | 4 | 1 | 5 | 41.791 | 52.667 | 33.417 | 10.833 |
| Reserved | [BU](new/BU/README.md) | 4 | 7 | 4 | 4 | 1 | 8 | 30.708 | 46.041 | 43.459 | 7.000 |
| Reserved | [BW](new/BW/README.md) | 4 | 10 | 24 | 10 | 2 | 12 | 66.625 | 63.666 | 77.875 | 24.042 |
| Reserved | [BY](new/BY/README.md) | 4 | 9 | 16 | 6 | 1 | 9 | 75.250 | 60.791 | 63.917 | 26.084 |
| Reserved | [CI](new/CI/README.md) | 4 | 15 | 120 | 23 | 3 | 9 | 68.709 | 54.375 | 75.708 | 64.708 |
| Reserved | [CJ](new/CJ/README.md) | 4 | 14 | 96 | 24 | 5 | 4 | 43.333 | 35.042 | 37.042 | 46.000 |
| Reserved | [CO](new/CO/README.md) | 4 | 12 | 64 | 9 | 3 | 5 | 51.583 | 42.042 | 37.667 | 31.125 |
| Reserved | [CR](new/CR/README.md) | 4 | 6 | 4 | 4 | 1 | 6 | 24.041 | 42.292 | 31.125 | 8.208 |
| Reserved | [D](new/D/README.md) | 128 | 388 | 8,388,608 | 479,604 | 4 | 6 | 215.958 | 205.833 | 870.833 | — |
| Reserved | [G](new/G/README.md) | 128 | 151 | 20,480 | 2,196 | 3 | 8 | 148.084 | 142.750 | 420.166 | — |
| Reserved | [R](new/R/README.md) | 128 | 459 | 92,341,796,864 | 1,928,874,684 | 5 | 13 | 299.542 | 275.208 | 2024.333 | — |
| Reserved | [V](new/V/README.md) | 128 | 439 | 442,880 | 1,506 | 2 | 5 | 178.958 | 176.792 | 782.750 | — |
| Reserved | [AA](new/AA/README.md) | 128 | 331 | 22,544,384 | 238,150 | 27 | 10 | 250.292 | 245.375 | 1199.084 | — |
| Reserved | [AE](new/AE/README.md) | 128 | 304 | 786,432 | 30,411 | 128 | 3 | 130.292 | 130.042 | 456.125 | — |
| Reserved | [AM](new/AM/README.md) | 128 | 224 | 262,144 | 25,177 | 7 | 10 | 115.250 | 108.709 | 718.542 | — |
| Reserved | [AN](new/AN/README.md) | 128 | 232 | 2,097,152 | 5,664 | 11 | 8 | 180.709 | 154.334 | 638.583 | — |
| Reserved | [AS](new/AS/README.md) | 128 | 277 | 1,114,112 | 1,169 | 4 | 7 | 127.125 | 109.417 | 586.250 | — |
| Reserved | [AY](new/AY/README.md) | 128 | 261 | 9,158,656 | 61,573 | 10 | 4 | 154.333 | 132.917 | 383.792 | — |
| Reserved | [BD](new/BD/README.md) | 128 | 228 | 1,048,576 | 6,880 | 123 | 9 | 147.125 | 143.875 | 755.208 | — |
| Reserved | [BH](new/BH/README.md) | 128 | 198 | 49,152 | 4,426 | 4 | 6 | 133.417 | 120.583 | 507.209 | — |
| Reserved | [BJ](new/BJ/README.md) | 128 | 351 | 782,336 | 3,027 | 4 | 5 | 167.834 | 157.834 | 599.083 | — |
| Reserved | [BO](new/BO/README.md) | 128 | 176 | 65,536 | 11,520 | 8 | 7 | 165.542 | 154.208 | 519.584 | — |
| Reserved | [BP](new/BP/README.md) | 128 | 245 | 348,160 | 90,635 | 3 | 7 | 207.833 | 181.834 | 618.250 | — |
| Reserved | [BQ](new/BQ/README.md) | 128 | 354 | 35,143,680 | 4,881,238 | 8 | 10 | 239.458 | 201.167 | 1449.833 | — |
| Reserved | [BT](new/BT/README.md) | 128 | 180 | 262,144 | 12,208 | 4 | 5 | 131.250 | 129.834 | 358.916 | — |
| Reserved | [BU](new/BU/README.md) | 128 | 144 | 8,448 | 288 | 2 | 8 | 78.417 | 67.708 | 333.917 | — |
| Reserved | [BW](new/BW/README.md) | 128 | 270 | 6,153,472 | 26,507 | 8 | 12 | 196.042 | 184.541 | 1178.584 | — |
| Reserved | [BY](new/BY/README.md) | 128 | 267 | 11,272,192 | 810,952 | 4 | 9 | 245.959 | 218.000 | 961.458 | — |
| Reserved | [CI](new/CI/README.md) | 128 | 528 | 5,033,472 | 34,344 | 6 | 9 | 296.625 | 290.125 | 1508.583 | — |
| Reserved | [CJ](new/CJ/README.md) | 128 | 447 | 3,129,344 | 22,554 | 5 | 4 | 150.208 | 144.709 | 632.917 | — |
| Reserved | [CO](new/CO/README.md) | 128 | 384 | 2,097,152 | 10,291 | 13 | 5 | 169.208 | 145.958 | 621.791 | — |
| Reserved | [CR](new/CR/README.md) | 128 | 138 | 3,072 | 331 | 4 | 6 | 98.334 | 98.292 | 306.041 | — |
| Reserved | [D](new/D/README.md) | 8192 | 24832 | 140,737,488,355,328 | 140,859,178,548 | 256 | 6 | 9472.333 | 8850.500 | 54202.250 | — |
| Reserved | [G](new/G/README.md) | 8192 | 9602 | 216,426,086,400 | 377,792,484 | 171 | 8 | 2912.584 | 2792.625 | 22399.333 | — |
| Reserved | [R](new/R/README.md) | 8192 | 29355 | 6,297,257,258,162,598,182,912 | 111,006,376,396,045,517,926 | 5 | 13 | 11102.167 | 11117.958 | 125994.625 | — |
| Reserved | [V](new/V/README.md) | 8192 | 27916 | 106,788,552,704 | 6,138,326 | 128 | 5 | 7611.042 | 7652.917 | 46561.208 | — |
| Reserved | [AA](new/AA/README.md) | 8192 | 21163 | 375,345,781,932,032 | 61,333,567,902 | 29 | 10 | 8837.083 | 10646.167 | 73356.000 | — |
| Reserved | [AE](new/AE/README.md) | 8192 | 19456 | 206,158,430,208 | 133,056,804 | 8192 | 3 | 5447.792 | 5850.000 | 26313.875 | — |
| Reserved | [AM](new/AM/README.md) | 8192 | 14336 | 68,719,476,736 | 118,408,408 | 7 | 10 | 3920.291 | 3525.584 | 38289.542 | — |
| Reserved | [AN](new/AN/README.md) | 8192 | 14848 | 35,184,372,088,832 | 19,553,788 | 683 | 8 | 6261.250 | 6293.209 | 38525.958 | — |
| Reserved | [AS](new/AS/README.md) | 8192 | 17655 | 17,437,567,221,760 | 4,806,008 | 4 | 7 | 3564.584 | 3621.250 | 33629.708 | — |
| Reserved | [AY](new/AY/README.md) | 8192 | 16658 | 150,193,295,065,088 | 19,173,911,794 | 10 | 4 | 6104.375 | 5717.791 | 23303.250 | — |
| Reserved | [BD](new/BD/README.md) | 8192 | 14592 | 17,592,186,044,416 | 26,436,528 | 8116 | 9 | 4805.291 | 5416.458 | 45599.250 | — |
| Reserved | [BH](new/BH/README.md) | 8192 | 12630 | 11,475,615,744 | 10,674,779 | 4 | 6 | 4338.250 | 4795.792 | 29929.666 | — |
| Reserved | [BJ](new/BJ/README.md) | 8192 | 22504 | 205,755,777,024 | 11,758,756 | 4 | 5 | 7306.041 | 7573.667 | 36154.167 | — |
| Reserved | [BO](new/BO/README.md) | 8192 | 11264 | 17,179,869,184 | 2,668,313,344 | 8 | 7 | 5681.291 | 5999.166 | 31228.375 | — |
| Reserved | [BP](new/BP/README.md) | 8192 | 15701 | 91,620,376,576 | 23,757,398,180 | 3 | 7 | 8286.458 | 8231.958 | 38346.917 | — |
| Reserved | [BQ](new/BQ/README.md) | 8192 | 22530 | 563,362,337,390,592 | 59,836,728,229,908 | 8 | 10 | 8756.583 | 8165.375 | 73926.583 | — |
| Reserved | [BT](new/BT/README.md) | 8192 | 11520 | 4,398,046,511,104 | 79,277,235,982 | 8 | 5 | 3883.417 | 3776.625 | 17743.375 | — |
| Reserved | [BU](new/BU/README.md) | 8192 | 9174 | 122,466,336,768 | 94,683,460 | 114 | 8 | 1119.208 | 1087.542 | 18398.292 | — |
| Reserved | [BW](new/BW/README.md) | 8192 | 16966 | 70,996,914,028,544 | 82,805,544 | 8 | 12 | 6127.875 | 6888.958 | 66048.500 | — |
| Reserved | [BY](new/BY/README.md) | 8192 | 17067 | 187,672,890,966,016 | 12,214,614,597,120 | 4 | 9 | 9179.209 | 9246.375 | 57709.416 | — |
| Reserved | [CI](new/CI/README.md) | 8192 | 33500 | 1,288,446,935,040 | 140,123,875 | 6 | 9 | 13820.916 | 15724.209 | 93807.875 | — |
| Reserved | [CJ](new/CJ/README.md) | 8192 | 29012 | 847,450,734,592 | 97,750,429 | 5 | 4 | 6684.166 | 6945.334 | 39660.833 | — |
| Reserved | [CO](new/CO/README.md) | 8192 | 24576 | 549,755,813,888 | 42,100,478 | 13 | 5 | 8005.583 | 7609.291 | 42086.875 | — |
| Reserved | [CR](new/CR/README.md) | 8192 | 8790 | 717,225,984 | 1,204,060 | 256 | 6 | 3209.959 | 3105.042 | 17413.375 | — |

## Pass 2 medians in microseconds

| Set | Job | Size | Rows | Choices | Matches | Groups | Terms | A | B | R | D |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Familiar | [D](applications/D/README.md) | 4 | 12 | 64 | 30 | 2 | 11 | 67.042 | 54.750 | 74.250 | 65.125 |
| Familiar | [G](applications/G/README.md) | 4 | 10 | 12 | 0 | 0 | 7 | 11.917 | 18.792 | 47.167 | 8.375 |
| Familiar | [R](applications/R/README.md) | 4 | 13 | 64 | 24 | 1 | 12 | 79.000 | 71.500 | 91.875 | 65.042 |
| Familiar | [V](applications/V/README.md) | 4 | 15 | 144 | 14 | 4 | 8 | 73.083 | 61.500 | 64.041 | 81.375 |
| Familiar | [AA](applications/AA/README.md) | 4 | 12 | 48 | 48 | 1 | 9 | 51.208 | 56.541 | 60.125 | 74.292 |
| Familiar | [AE](applications/AE/README.md) | 4 | 11 | 48 | 16 | 1 | 8 | 68.167 | 63.041 | 51.375 | 39.333 |
| Familiar | [AM](applications/AM/README.md) | 4 | 13 | 96 | 64 | 1 | 6 | 66.125 | 50.958 | 47.625 | 122.167 |
| Familiar | [AN](applications/AN/README.md) | 4 | 8 | 8 | 0 | 0 | 7 | 12.459 | 17.709 | 42.625 | 4.958 |
| Familiar | [AS](applications/AS/README.md) | 4 | 9 | 12 | 8 | 1 | 14 | 47.708 | 71.208 | 87.584 | 19.542 |
| Familiar | [AY](applications/AY/README.md) | 4 | 7 | 4 | 4 | 4 | 10 | 36.541 | 56.292 | 62.625 | 10.416 |
| Familiar | [BD](applications/BD/README.md) | 4 | 8 | 8 | 4 | 1 | 4 | 46.458 | 48.500 | 32.416 | 9.917 |
| Familiar | [BH](applications/BH/README.md) | 4 | 9 | 16 | 4 | 1 | 7 | 56.375 | 50.500 | 43.084 | 12.417 |
| Familiar | [BJ](applications/BJ/README.md) | 4 | 7 | 4 | 4 | 2 | 9 | 37.333 | 62.167 | 53.833 | 10.917 |
| Familiar | [BO](applications/BO/README.md) | 4 | 7 | 4 | 2 | 1 | 10 | 38.667 | 69.375 | 56.500 | 7.500 |
| Familiar | [BP](applications/BP/README.md) | 4 | 8 | 8 | 0 | 0 | 7 | 41.958 | 62.416 | 124.750 | 11.458 |
| Familiar | [BQ](applications/BQ/README.md) | 4 | 8 | 8 | 8 | 1 | 12 | 51.750 | 63.125 | 60.416 | 19.042 |
| Familiar | [BT](applications/BT/README.md) | 4 | 7 | 4 | 2 | 1 | 7 | 39.250 | 55.958 | 45.584 | 7.208 |
| Familiar | [BU](applications/BU/README.md) | 4 | 8 | 4 | 3 | 1 | 9 | 47.792 | 80.167 | 62.625 | 9.916 |
| Familiar | [BW](applications/BW/README.md) | 4 | 9 | 12 | 11 | 1 | 9 | 53.750 | 60.542 | 59.625 | 24.375 |
| Familiar | [BY](applications/BY/README.md) | 4 | 9 | 8 | 8 | 1 | 12 | 70.375 | 90.042 | 88.250 | 26.500 |
| Familiar | [CI](applications/CI/README.md) | 4 | 14 | 80 | 17 | 3 | 9 | 60.959 | 62.584 | 73.875 | 48.958 |
| Familiar | [CJ](applications/CJ/README.md) | 4 | 7 | 4 | 4 | 3 | 9 | 35.417 | 54.542 | 49.583 | 9.083 |
| Familiar | [CO](applications/CO/README.md) | 4 | 7 | 4 | 4 | 1 | 6 | 34.208 | 44.917 | 35.000 | 7.833 |
| Familiar | [CR](applications/CR/README.md) | 4 | 8 | 8 | 0 | 0 | 9 | 29.250 | 50.625 | 56.250 | 3.834 |
| Familiar | [D](applications/D/README.md) | 128 | 384 | 2,097,152 | 26,854 | 55 | 11 | 186.792 | 177.667 | 1459.459 | — |
| Familiar | [G](applications/G/README.md) | 128 | 157 | 172,032 | 669 | 128 | 7 | 244.500 | 325.959 | 477.333 | — |
| Familiar | [R](applications/R/README.md) | 128 | 392 | 16,777,216 | 756,911 | 8 | 12 | 242.042 | 234.000 | 1637.500 | — |
| Familiar | [V](applications/V/README.md) | 128 | 456 | 128,966,656 | 9,240 | 21 | 8 | 200.666 | 206.708 | 1130.250 | — |
| Familiar | [AA](applications/AA/README.md) | 128 | 384 | 50,331,648 | 115,400 | 11 | 9 | 247.375 | 216.167 | 1239.500 | — |
| Familiar | [AE](applications/AE/README.md) | 128 | 240 | 196,608 | 1,344 | 4 | 8 | 125.667 | 130.542 | 628.541 | — |
| Familiar | [AM](applications/AM/README.md) | 128 | 416 | 100,663,296 | 284,098 | 16 | 6 | 190.167 | 177.291 | 836.792 | — |
| Familiar | [AN](applications/AN/README.md) | 128 | 194 | 418,304 | 65,784 | 7 | 7 | 149.375 | 137.625 | 524.333 | — |
| Familiar | [AS](applications/AS/README.md) | 128 | 159 | 73,728 | 1,278 | 4 | 14 | 167.750 | 180.459 | 879.125 | — |
| Familiar | [AY](applications/AY/README.md) | 128 | 198 | 1,441,792 | 175,446 | 9 | 10 | 176.833 | 170.166 | 903.750 | — |
| Familiar | [BD](applications/BD/README.md) | 128 | 270 | 1,933,312 | 1,934 | 16 | 4 | 135.250 | 136.792 | 473.375 | — |
| Familiar | [BH](applications/BH/README.md) | 128 | 246 | 6,770,688 | 11,984 | 128 | 7 | 148.250 | 149.709 | 646.417 | — |
| Familiar | [BJ](applications/BJ/README.md) | 128 | 132 | 256 | 128 | 3 | 9 | 85.084 | 93.875 | 409.000 | — |
| Familiar | [BO](applications/BO/README.md) | 128 | 180 | 262,144 | 22,824 | 8 | 10 | 185.875 | 171.667 | 691.167 | — |
| Familiar | [BP](applications/BP/README.md) | 128 | 266 | 11,010,048 | 948,858 | 5 | 7 | 190.083 | 173.708 | 732.750 | — |
| Familiar | [BQ](applications/BQ/README.md) | 128 | 138 | 4,096 | 248 | 3 | 12 | 114.416 | 96.708 | 438.667 | — |
| Familiar | [BT](applications/BT/README.md) | 128 | 156 | 65,536 | 4,306 | 7 | 7 | 157.792 | 142.292 | 516.042 | — |
| Familiar | [BU](applications/BU/README.md) | 128 | 138 | 3,072 | 644 | 2 | 9 | 179.584 | 172.583 | 649.917 | — |
| Familiar | [BW](applications/BW/README.md) | 128 | 247 | 1,376,256 | 105,546 | 4 | 9 | 327.833 | 248.083 | 1598.917 | — |
| Familiar | [BY](applications/BY/README.md) | 128 | 256 | 67,108,864 | 100,450 | 21 | 12 | 270.917 | 270.041 | 1295.417 | — |
| Familiar | [CI](applications/CI/README.md) | 128 | 452 | 85,983,232 | 12,198 | 4 | 9 | 229.625 | 228.708 | 1380.666 | — |
| Familiar | [CJ](applications/CJ/README.md) | 128 | 131 | 128 | 128 | 4 | 9 | 69.541 | 90.042 | 439.459 | — |
| Familiar | [CO](applications/CO/README.md) | 128 | 148 | 18,432 | 1,936 | 6 | 6 | 91.792 | 86.334 | 329.167 | — |
| Familiar | [CR](applications/CR/README.md) | 128 | 212 | 524,288 | 44,216 | 6 | 9 | 186.458 | 159.500 | 764.542 | — |
| Familiar | [D](applications/D/README.md) | 8192 | 24576 | 549,755,813,888 | 104,706,405 | 3568 | 11 | 8172.167 | 7737.000 | 92632.250 | — |
| Familiar | [G](applications/G/README.md) | 8192 | 9912 | 116,283,400,519,680 | 114,388,847 | 7894 | 7 | 3288.875 | 3946.792 | 26514.166 | — |
| Familiar | [R](applications/R/README.md) | 8192 | 25088 | 281,474,976,710,656 | 211,797,563,588 | 512 | 12 | 9471.333 | 10335.791 | 104539.958 | — |
| Familiar | [V](applications/V/README.md) | 8192 | 29390 | 2,260,535,139,631,104 | 39,393,062 | 21 | 8 | 7582.709 | 8989.209 | 70042.667 | — |
| Familiar | [AA](applications/AA/README.md) | 8192 | 24576 | 844,424,930,131,968 | 517,960,490 | 683 | 9 | 8828.625 | 8734.333 | 79754.625 | — |
| Familiar | [AE](applications/AE/README.md) | 8192 | 15360 | 51,539,607,552 | 4,723,676 | 256 | 8 | 4321.209 | 4903.000 | 38168.167 | — |
| Familiar | [AM](applications/AM/README.md) | 8192 | 26624 | 1,688,849,860,263,936 | 1,213,809,525 | 1024 | 6 | 8403.292 | 8557.208 | 55200.041 | — |
| Familiar | [AN](applications/AN/README.md) | 8192 | 12350 | 6,706,694,193,152 | 12,990,385,979 | 7 | 7 | 4899.458 | 5252.583 | 33677.333 | — |
| Familiar | [AS](applications/AS/README.md) | 8192 | 10155 | 1,101,659,111,424 | 3,050,764 | 256 | 14 | 4565.500 | 5874.125 | 50970.542 | — |
| Familiar | [AY](applications/AY/README.md) | 8192 | 12630 | 23,467,701,305,344 | 2,471,841,100,954 | 9 | 10 | 6894.250 | 7867.208 | 58672.583 | — |
| Familiar | [BD](applications/BD/README.md) | 8192 | 17908 | 35,132,832,481,280 | 8,356,781 | 1024 | 4 | 5464.250 | 5990.041 | 31477.542 | — |
| Familiar | [BH](applications/BH/README.md) | 8192 | 16398 | 142,174,020,698,112 | 52,266,035 | 8192 | 7 | 5171.209 | 6144.292 | 40620.708 | — |
| Familiar | [BJ](applications/BJ/README.md) | 8192 | 8358 | 721,420,288 | 13,112,863 | 3 | 9 | 3417.084 | 3365.708 | 28237.542 | — |
| Familiar | [BO](applications/BO/README.md) | 8192 | 11520 | 4,398,046,511,104 | 16,181,174,562 | 126 | 10 | 6276.542 | 7278.459 | 46081.000 | — |
| Familiar | [BP](applications/BP/README.md) | 8192 | 17066 | 187,604,171,489,280 | 15,530,958,093,950 | 5 | 7 | 7317.958 | 7798.667 | 47048.125 | — |
| Familiar | [BQ](applications/BQ/README.md) | 8192 | 8735 | 39,745,224,704 | 794,088 | 6 | 12 | 1480.333 | 1473.875 | 25135.666 | — |
| Familiar | [BT](applications/BT/README.md) | 8192 | 9984 | 1,099,511,627,776 | 98,885,978,871 | 410 | 7 | 5262.958 | 5558.584 | 33960.875 | — |
| Familiar | [BU](applications/BU/README.md) | 8192 | 8748 | 1,326,150,844,416 | 175,576,824 | 86 | 9 | 5853.709 | 6403.333 | 45231.583 | — |
| Familiar | [BW](applications/BW/README.md) | 8192 | 15770 | 21,131,239,096,320 | 21,627,560,902 | 4 | 9 | 7221.458 | 7956.084 | 56029.583 | — |
| Familiar | [BY](applications/BY/README.md) | 8192 | 16384 | 72,057,594,037,927,936 | 17,677,126,316,160 | 64 | 12 | 9751.959 | 12882.709 | 81309.458 | — |
| Familiar | [CI](applications/CI/README.md) | 8192 | 28741 | 1,416,858,171,342,848 | 51,583,039 | 4 | 9 | 8669.292 | 9554.333 | 84183.917 | — |
| Familiar | [CJ](applications/CJ/README.md) | 8192 | 8344 | 939,524,096 | 6,232,472 | 4 | 9 | 3238.542 | 3272.041 | 29661.167 | — |
| Familiar | [CO](applications/CO/README.md) | 8192 | 9627 | 197,954,371,584 | 451,578,112 | 8 | 6 | 2417.375 | 2494.959 | 19390.667 | — |
| Familiar | [CR](applications/CR/README.md) | 8192 | 13568 | 8,796,093,022,208 | 22,347,603,757 | 6 | 9 | 6656.834 | 6545.584 | 50454.584 | — |
| Reserved | [D](new/D/README.md) | 4 | 13 | 64 | 32 | 1 | 6 | 53.041 | 53.167 | 51.583 | 67.667 |
| Reserved | [G](new/G/README.md) | 4 | 7 | 4 | 0 | 0 | 8 | 14.041 | 19.375 | 41.708 | 3.083 |
| Reserved | [R](new/R/README.md) | 4 | 15 | 128 | 0 | 0 | 13 | 27.834 | 38.375 | 110.250 | 44.875 |
| Reserved | [V](new/V/README.md) | 4 | 18 | 200 | 16 | 1 | 5 | 52.167 | 43.042 | 52.792 | 82.791 |
| Reserved | [AA](new/AA/README.md) | 4 | 11 | 32 | 16 | 4 | 10 | 74.292 | 72.333 | 73.625 | 50.208 |
| Reserved | [AE](new/AE/README.md) | 4 | 11 | 48 | 27 | 3 | 3 | 34.042 | 30.708 | 26.792 | 35.875 |
| Reserved | [AM](new/AM/README.md) | 4 | 7 | 8 | 2 | 1 | 10 | 52.584 | 47.666 | 48.667 | 7.333 |
| Reserved | [AN](new/AN/README.md) | 4 | 8 | 8 | 8 | 1 | 8 | 56.042 | 65.209 | 48.167 | 20.666 |
| Reserved | [AS](new/AS/README.md) | 4 | 24 | 768 | 37 | 4 | 7 | 68.459 | 56.833 | 82.875 | 293.167 |
| Reserved | [AY](new/AY/README.md) | 4 | 9 | 16 | 8 | 2 | 4 | 43.250 | 47.334 | 30.625 | 17.500 |
| Reserved | [BD](new/BD/README.md) | 4 | 8 | 8 | 0 | 0 | 9 | 27.791 | 31.500 | 48.042 | 4.458 |
| Reserved | [BH](new/BH/README.md) | 4 | 7 | 8 | 8 | 1 | 6 | 35.584 | 39.709 | 34.375 | 12.375 |
| Reserved | [BJ](new/BJ/README.md) | 4 | 12 | 28 | 7 | 4 | 5 | 40.750 | 39.667 | 37.041 | 18.125 |
| Reserved | [BO](new/BO/README.md) | 4 | 6 | 4 | 3 | 2 | 7 | 39.167 | 52.583 | 39.916 | 8.583 |
| Reserved | [BP](new/BP/README.md) | 4 | 7 | 8 | 1 | 1 | 7 | 46.042 | 52.125 | 38.833 | 6.792 |
| Reserved | [BQ](new/BQ/README.md) | 4 | 13 | 96 | 36 | 3 | 10 | 77.167 | 65.667 | 78.083 | 95.917 |
| Reserved | [BT](new/BT/README.md) | 4 | 7 | 4 | 4 | 1 | 5 | 42.250 | 52.250 | 33.375 | 10.292 |
| Reserved | [BU](new/BU/README.md) | 4 | 7 | 4 | 4 | 1 | 8 | 32.833 | 48.250 | 45.000 | 7.083 |
| Reserved | [BW](new/BW/README.md) | 4 | 10 | 24 | 10 | 2 | 12 | 66.667 | 65.459 | 84.041 | 23.666 |
| Reserved | [BY](new/BY/README.md) | 4 | 9 | 16 | 6 | 1 | 9 | 72.958 | 61.250 | 63.250 | 24.083 |
| Reserved | [CI](new/CI/README.md) | 4 | 15 | 120 | 23 | 3 | 9 | 67.167 | 53.125 | 74.416 | 66.958 |
| Reserved | [CJ](new/CJ/README.md) | 4 | 14 | 96 | 24 | 5 | 4 | 40.833 | 32.959 | 35.208 | 47.375 |
| Reserved | [CO](new/CO/README.md) | 4 | 12 | 64 | 9 | 3 | 5 | 52.834 | 40.083 | 37.000 | 32.791 |
| Reserved | [CR](new/CR/README.md) | 4 | 6 | 4 | 4 | 1 | 6 | 25.792 | 45.416 | 30.500 | 8.125 |
| Reserved | [D](new/D/README.md) | 128 | 388 | 8,388,608 | 479,604 | 4 | 6 | 231.458 | 214.542 | 917.833 | — |
| Reserved | [G](new/G/README.md) | 128 | 151 | 20,480 | 2,196 | 3 | 8 | 115.458 | 100.125 | 366.125 | — |
| Reserved | [R](new/R/README.md) | 128 | 459 | 92,341,796,864 | 1,928,874,684 | 5 | 13 | 317.500 | 282.667 | 2218.750 | — |
| Reserved | [V](new/V/README.md) | 128 | 439 | 442,880 | 1,506 | 2 | 5 | 207.708 | 219.709 | 915.042 | — |
| Reserved | [AA](new/AA/README.md) | 128 | 331 | 22,544,384 | 238,150 | 27 | 10 | 242.625 | 239.792 | 1238.042 | — |
| Reserved | [AE](new/AE/README.md) | 128 | 304 | 786,432 | 30,411 | 128 | 3 | 328.500 | 360.041 | 1222.709 | — |
| Reserved | [AM](new/AM/README.md) | 128 | 224 | 262,144 | 25,177 | 7 | 10 | 124.000 | 125.834 | 798.084 | — |
| Reserved | [AN](new/AN/README.md) | 128 | 232 | 2,097,152 | 5,664 | 11 | 8 | 173.375 | 151.750 | 610.667 | — |
| Reserved | [AS](new/AS/README.md) | 128 | 277 | 1,114,112 | 1,169 | 4 | 7 | 121.625 | 111.083 | 576.042 | — |
| Reserved | [AY](new/AY/README.md) | 128 | 261 | 9,158,656 | 61,573 | 10 | 4 | 152.167 | 141.875 | 400.667 | — |
| Reserved | [BD](new/BD/README.md) | 128 | 228 | 1,048,576 | 6,880 | 123 | 9 | 130.792 | 130.417 | 686.416 | — |
| Reserved | [BH](new/BH/README.md) | 128 | 198 | 49,152 | 4,426 | 4 | 6 | 124.208 | 118.166 | 510.291 | — |
| Reserved | [BJ](new/BJ/README.md) | 128 | 351 | 782,336 | 3,027 | 4 | 5 | 153.541 | 150.833 | 586.500 | — |
| Reserved | [BO](new/BO/README.md) | 128 | 176 | 65,536 | 11,520 | 8 | 7 | 164.875 | 155.042 | 530.125 | — |
| Reserved | [BP](new/BP/README.md) | 128 | 245 | 348,160 | 90,635 | 3 | 7 | 218.625 | 198.917 | 666.541 | — |
| Reserved | [BQ](new/BQ/README.md) | 128 | 354 | 35,143,680 | 4,881,238 | 8 | 10 | 223.500 | 193.708 | 1220.875 | — |
| Reserved | [BT](new/BT/README.md) | 128 | 180 | 262,144 | 12,208 | 4 | 5 | 128.292 | 129.875 | 351.208 | — |
| Reserved | [BU](new/BU/README.md) | 128 | 144 | 8,448 | 288 | 2 | 8 | 91.416 | 83.917 | 348.291 | — |
| Reserved | [BW](new/BW/README.md) | 128 | 270 | 6,153,472 | 26,507 | 8 | 12 | 210.792 | 204.333 | 1231.166 | — |
| Reserved | [BY](new/BY/README.md) | 128 | 267 | 11,272,192 | 810,952 | 4 | 9 | 230.834 | 215.500 | 935.709 | — |
| Reserved | [CI](new/CI/README.md) | 128 | 528 | 5,033,472 | 34,344 | 6 | 9 | 286.875 | 296.458 | 1542.875 | — |
| Reserved | [CJ](new/CJ/README.md) | 128 | 447 | 3,129,344 | 22,554 | 5 | 4 | 158.875 | 155.542 | 667.667 | — |
| Reserved | [CO](new/CO/README.md) | 128 | 384 | 2,097,152 | 10,291 | 13 | 5 | 157.333 | 145.375 | 636.750 | — |
| Reserved | [CR](new/CR/README.md) | 128 | 138 | 3,072 | 331 | 4 | 6 | 107.292 | 105.292 | 319.167 | — |
| Reserved | [D](new/D/README.md) | 8192 | 24832 | 140,737,488,355,328 | 140,859,178,548 | 256 | 6 | 8309.791 | 8310.125 | 55251.209 | — |
| Reserved | [G](new/G/README.md) | 8192 | 9602 | 216,426,086,400 | 377,792,484 | 171 | 8 | 2609.625 | 2475.625 | 21490.625 | — |
| Reserved | [R](new/R/README.md) | 8192 | 29355 | 6,297,257,258,162,598,182,912 | 111,006,376,396,045,517,926 | 5 | 13 | 11523.417 | 11636.084 | 135837.042 | — |
| Reserved | [V](new/V/README.md) | 8192 | 27916 | 106,788,552,704 | 6,138,326 | 128 | 5 | 8926.667 | 8516.542 | 50762.000 | — |
| Reserved | [AA](new/AA/README.md) | 8192 | 21163 | 375,345,781,932,032 | 61,333,567,902 | 29 | 10 | 8961.542 | 10957.708 | 77729.333 | — |
| Reserved | [AE](new/AE/README.md) | 8192 | 19456 | 206,158,430,208 | 133,056,804 | 8192 | 3 | 5323.708 | 5942.042 | 27292.000 | — |
| Reserved | [AM](new/AM/README.md) | 8192 | 14336 | 68,719,476,736 | 118,408,408 | 7 | 10 | 3555.041 | 3282.208 | 39323.834 | — |
| Reserved | [AN](new/AN/README.md) | 8192 | 14848 | 35,184,372,088,832 | 19,553,788 | 683 | 8 | 5767.791 | 5745.500 | 38351.083 | — |
| Reserved | [AS](new/AS/README.md) | 8192 | 17655 | 17,437,567,221,760 | 4,806,008 | 4 | 7 | 3429.875 | 3598.083 | 34178.250 | — |
| Reserved | [AY](new/AY/README.md) | 8192 | 16658 | 150,193,295,065,088 | 19,173,911,794 | 10 | 4 | 6819.625 | 6572.750 | 26167.500 | — |
| Reserved | [BD](new/BD/README.md) | 8192 | 14592 | 17,592,186,044,416 | 26,436,528 | 8116 | 9 | 4651.250 | 5364.583 | 44826.417 | — |
| Reserved | [BH](new/BH/README.md) | 8192 | 12630 | 11,475,615,744 | 10,674,779 | 4 | 6 | 4327.834 | 4868.416 | 31242.666 | — |
| Reserved | [BJ](new/BJ/README.md) | 8192 | 22504 | 205,755,777,024 | 11,758,756 | 4 | 5 | 6720.292 | 7377.375 | 36797.000 | — |
| Reserved | [BO](new/BO/README.md) | 8192 | 11264 | 17,179,869,184 | 2,668,313,344 | 8 | 7 | 5763.208 | 6354.959 | 34815.125 | — |
| Reserved | [BP](new/BP/README.md) | 8192 | 15701 | 91,620,376,576 | 23,757,398,180 | 3 | 7 | 8132.959 | 8060.750 | 38606.458 | — |
| Reserved | [BQ](new/BQ/README.md) | 8192 | 22530 | 563,362,337,390,592 | 59,836,728,229,908 | 8 | 10 | 8808.666 | 8147.791 | 78035.250 | — |
| Reserved | [BT](new/BT/README.md) | 8192 | 11520 | 4,398,046,511,104 | 79,277,235,982 | 8 | 5 | 3840.708 | 3802.875 | 18338.083 | — |
| Reserved | [BU](new/BU/README.md) | 8192 | 9174 | 122,466,336,768 | 94,683,460 | 114 | 8 | 1168.625 | 1204.125 | 19787.125 | — |
| Reserved | [BW](new/BW/README.md) | 8192 | 16966 | 70,996,914,028,544 | 82,805,544 | 8 | 12 | 5830.834 | 6909.584 | 69602.167 | — |
| Reserved | [BY](new/BY/README.md) | 8192 | 17067 | 187,672,890,966,016 | 12,214,614,597,120 | 4 | 9 | 8905.792 | 8955.125 | 58761.834 | — |
| Reserved | [CI](new/CI/README.md) | 8192 | 33500 | 1,288,446,935,040 | 140,123,875 | 6 | 9 | 13306.625 | 14982.834 | 94593.083 | — |
| Reserved | [CJ](new/CJ/README.md) | 8192 | 29012 | 847,450,734,592 | 97,750,429 | 5 | 4 | 6629.792 | 6932.125 | 42754.125 | — |
| Reserved | [CO](new/CO/README.md) | 8192 | 24576 | 549,755,813,888 | 42,100,478 | 13 | 5 | 7124.750 | 6808.041 | 39759.875 | — |
| Reserved | [CR](new/CR/README.md) | 8192 | 8790 | 717,225,984 | 1,204,060 | 256 | 6 | 2902.459 | 2843.083 | 16481.875 | — |
