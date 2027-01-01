# One call on 24 varied tasks

All questions are included. Every ratio divides sums of per-task medians over three shuffled samples. A value above one favours the current engine. A win requires a ratio above 1.10 on both passes of the same interpreter, size and boundary, before rounding.

| Python | Boundary | Size | Plain / new 1 | Plain / new 2 | Win | 0.39 / new 1 | 0.39 / new 2 | Win | 0.41 / new 1 | 0.41 / new 2 | Win |
| --- | --- | ---: | ---: | ---: | --- | ---: | ---: | --- | ---: | ---: | --- |
| 3.13.18 | In memory | 8 | 0.0698× | 0.0656× | No | 2.2489× | 2.3401× | Yes | 0.9982× | 0.9908× | No |
| 3.13.18 | In memory | 100,000 | 0.9903× | 0.9941× | No | 0.9998× | 1.0021× | No | 0.9980× | 0.9994× | No |
| 3.13.18 | Empty | 100,000 | 0.9300× | 0.9254× | No | 1.0016× | 1.0034× | No | 1.0077× | 1.0066× | No |
| 3.13.18 | Prepared | 100,000 | 0.9585× | 0.9740× | No | 1.0124× | 1.0161× | No | 0.9979× | 1.0125× | No |
| 3.15.3 | In memory | 8 | 0.0643× | 0.0606× | No | 2.2525× | 4.4729× | Yes | 1.0165× | 0.9820× | No |
| 3.15.3 | In memory | 100,000 | 0.9871× | 0.9766× | No | 1.0129× | 0.9893× | No | 0.9990× | 0.9851× | No |
| 3.15.3 | Empty | 100,000 | 0.9271× | 0.9323× | No | 0.9984× | 1.0038× | No | 1.0011× | 0.9959× | No |
| 3.15.3 | Prepared | 100,000 | 0.9811× | 0.9501× | No | 0.9982× | 1.0040× | No | 1.0002× | 0.9941× | No |

## Time, choices and worst individual comparisons

Time is the mean of job medians in microseconds. The counts are faster, tied and slower jobs for the new engine, compared with each control. The lowest ratio identifies its worst job. Both 0.41 and the new engine have to choose the same method on every call.

| Python | Pass | Boundary | Size | Plain | 0.39 | 0.41 | New | 0.39 shortcuts | New shortcuts | vs plain | Worst | vs 0.39 | Worst | vs 0.41 | Worst |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- | ---: | --- |
| 3.13.18 | 1 | In memory | 8 | 0.620 | 19.967 | 8.863 | 8.879 | 0 | 0 | 0/0/24 | 0.0051× (V) | 10/4/10 | 0.9280× (AS) | 5/6/13 | 0.8809× (BP) |
| 3.13.18 | 2 | In memory | 8 | 0.580 | 20.700 | 8.764 | 8.846 | 0 | 0 | 0/0/24 | 0.0023× (V) | 11/6/7 | 0.9203× (BU) | 5/4/15 | 0.8536× (CI) |
| 3.13.18 | 1 | In memory | 100,000 | 2144.465 | 2165.167 | 2161.271 | 2165.568 | 0 | 0 | 4/0/20 | 0.0063× (CI) | 10/0/14 | 0.9590× (AM) | 10/2/12 | 0.8937× (BY) |
| 3.13.18 | 2 | In memory | 100,000 | 2155.179 | 2172.450 | 2166.606 | 2167.877 | 0 | 0 | 6/0/18 | 0.0040× (V) | 10/1/13 | 0.9613× (CJ) | 9/4/11 | 0.9580× (R) |
| 3.13.18 | 1 | Empty | 100,000 | 101983.135 | 109831.790 | 110509.710 | 109660.078 | 0 | 0 | 1/0/23 | 0.8408× (V) | 13/0/11 | 0.9399× (D) | 14/0/10 | 0.9476× (V) |
| 3.13.18 | 2 | Empty | 100,000 | 101909.102 | 110500.785 | 110850.054 | 110122.964 | 0 | 0 | 0/0/24 | 0.8127× (V) | 17/0/7 | 0.9226× (AN) | 15/0/9 | 0.9433× (R) |
| 3.13.18 | 1 | Prepared | 100,000 | 53335.620 | 56332.187 | 55524.116 | 55643.351 | 0 | 0 | 4/0/20 | 0.8737× (BD) | 13/0/11 | 0.8923× (BD) | 11/0/13 | 0.8898× (CI) |
| 3.13.18 | 2 | Prepared | 100,000 | 53381.156 | 55686.507 | 55493.561 | 54806.762 | 0 | 0 | 4/0/20 | 0.8577× (G) | 19/0/5 | 0.8723× (CJ) | 15/0/9 | 0.8310× (CJ) |
| 3.15.3 | 1 | In memory | 8 | 0.589 | 20.609 | 9.300 | 9.149 | 0 | 0 | 0/0/24 | 0.0051× (V) | 8/9/7 | 0.9542× (BQ) | 5/3/16 | 0.8838× (CJ) |
| 3.15.3 | 2 | In memory | 8 | 0.571 | 42.189 | 9.262 | 9.432 | 0 | 0 | 0/0/24 | 0.0026× (V) | 9/5/10 | 0.9572× (CR) | 6/3/15 | 0.6606× (CI) |
| 3.15.3 | 1 | In memory | 100,000 | 2018.642 | 2071.401 | 2043.045 | 2045.092 | 0 | 0 | 4/0/20 | 0.0058× (CI) | 15/3/6 | 0.9636× (BQ) | 8/3/13 | 0.9262× (BQ) |
| 3.15.3 | 2 | In memory | 100,000 | 2022.637 | 2048.901 | 2040.130 | 2071.055 | 0 | 0 | 5/0/19 | 0.0037× (V) | 10/3/11 | 0.9000× (BQ) | 7/3/14 | 0.8360× (V) |
| 3.15.3 | 1 | Empty | 100,000 | 106376.913 | 114557.175 | 114859.729 | 114736.429 | 0 | 0 | 0/0/24 | 0.8669× (CI) | 14/0/10 | 0.9378× (AA) | 13/0/11 | 0.9556× (BU) |
| 3.15.3 | 2 | Empty | 100,000 | 107164.967 | 115381.121 | 114476.359 | 114944.679 | 0 | 0 | 0/0/24 | 0.8726× (D) | 14/0/10 | 0.8787× (CR) | 10/0/14 | 0.9130× (BD) |
| 3.15.3 | 1 | Prepared | 100,000 | 53278.818 | 54203.309 | 54315.102 | 54303.644 | 0 | 0 | 7/0/17 | 0.8457× (CR) | 12/0/12 | 0.8156× (CI) | 13/0/11 | 0.8445× (CI) |
| 3.15.3 | 2 | Prepared | 100,000 | 52323.832 | 55295.354 | 54746.231 | 55073.372 | 0 | 0 | 3/0/21 | 0.7525× (D) | 11/0/13 | 0.8917× (D) | 10/0/14 | 0.8365× (D) |

## Per-task results at size 100,000 after imports

An original decision means the function ran as supplied. Each column gives the ratio of the plain call median to the new engine median for that program.

| Program | 0.39 | New | 3.13 pass 1 | 3.13 pass 2 | 3.15 pass 1 | 3.15 pass 2 |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| [D](applications/D/workload.py) | original | original | 0.3213× | 0.3216× | 0.3791× | 0.3452× |
| [G](applications/G/workload.py) | original | original | 0.9974× | 0.9894× | 1.0056× | 0.9934× |
| [R](applications/R/workload.py) | original | original | 0.1733× | 0.2500× | 0.2090× | 0.1670× |
| [V](applications/V/workload.py) | original | original | 0.0064× | 0.0040× | 0.0064× | 0.0037× |
| [AA](applications/AA/workload.py) | original | original | 1.0014× | 1.0003× | 0.9968× | 0.9926× |
| [AE](applications/AE/workload.py) | original | original | 0.3213× | 0.3788× | 0.3672× | 0.3942× |
| [AM](applications/AM/workload.py) | original | original | 0.2500× | 0.2179× | 0.2308× | 0.2080× |
| [AN](applications/AN/workload.py) | original | original | 0.9992× | 1.0071× | 0.9929× | 0.9626× |
| [AS](applications/AS/workload.py) | original | original | 0.9888× | 0.9996× | 0.9978× | 0.9914× |
| [AY](applications/AY/workload.py) | original | original | 0.9503× | 0.9238× | 0.9428× | 0.9409× |
| [BD](applications/BD/workload.py) | original | original | 0.3942× | 0.4063× | 0.3128× | 0.3033× |
| [BH](applications/BH/workload.py) | original | original | 0.9894× | 1.0063× | 0.9926× | 1.0061× |
| [BJ](applications/BJ/workload.py) | original | original | 0.7667× | 0.7532× | 0.7473× | 0.7217× |
| [BO](applications/BO/workload.py) | original | original | 1.0024× | 0.9893× | 1.0057× | 0.9963× |
| [BP](applications/BP/workload.py) | original | original | 0.2399× | 0.2402× | 0.2504× | 0.2596× |
| [BQ](applications/BQ/workload.py) | original | original | 0.3449× | 0.3636× | 0.2969× | 0.2328× |
| [BT](applications/BT/workload.py) | original | original | 1.0058× | 1.0007× | 1.0037× | 1.0026× |
| [BU](applications/BU/workload.py) | original | original | 0.2500× | 0.3196× | 0.2399× | 0.1996× |
| [BW](applications/BW/workload.py) | original | original | 1.0078× | 1.0122× | 0.9907× | 1.0137× |
| [BY](applications/BY/workload.py) | original | original | 0.2504× | 0.2687× | 0.3075× | 0.2336× |
| [CI](applications/CI/workload.py) | original | original | 0.0063× | 0.0071× | 0.0058× | 0.0061× |
| [CJ](applications/CJ/workload.py) | original | original | 0.3072× | 0.3072× | 0.2596× | 0.2757× |
| [CO](applications/CO/workload.py) | original | original | 0.9999× | 1.0145× | 1.0008× | 1.0143× |
| [CR](applications/CR/workload.py) | original | original | 0.9875× | 0.9993× | 0.9921× | 1.0155× |

## How much did one small job matter?

This sensitivity check was added after seeing the size-eight difference against 0.39. In each pass we remove one program at a time and report the lowest remaining ratio. The three times are medians for the omitted program in microseconds. The primary comparison above always includes all 24 programs.

| Python | Pass | All jobs, 0.39 / new | Omitted | Remaining 23, 0.39 / new | Plain | 0.39 | New |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 3.13.18 | 1 | 2.2489× | CI | 1.0048× | 0.792 | 267.959 | 2.833 |
| 3.13.18 | 2 | 2.3401× | CI | 0.9934× | 0.916 | 289.584 | 3.709 |
| 3.15.3 | 1 | 2.2525× | CI | 1.0059× | 0.667 | 276.250 | 2.500 |
| 3.15.3 | 2 | 4.4729× | CI | 0.9840× | 0.834 | 794.250 | 4.541 |
