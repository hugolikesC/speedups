# Selected readers for repeated assignment bodies

The [design](https://github.com/hugolikesC/speedups/blob/0b99754ee4df064fdb7eda3f16fcfae08e8e8dab/benchmarks/accelerator/assignments/README.md) calls for three shuffled blocks on 96 valid programs. [BH](readers/BH/README.md) earned first position with a sum of 956,126 nanoseconds. [BU](readers/BU/README.md) followed with 965,334 nanoseconds. The margin is below one percent. Selection uses a fixed ranking and does not establish a lasting speed difference. The trial favors a quick read of valid input. None of the methods earned credit for handling syntax outside the assignment grammar.

Here are totals in nanoseconds for 24 familiar applications and 72 generated programs. The [6,912 recorded calls](measurements/screen.jsonl) include reading one body and constructing its matrix. The [next comparison](confirm.py) also includes repeating the resulting transformation.

| Reader | Applications | Generated | Total |
| --- | ---: | ---: | ---: |
| BH | 212,168 | 743,958 | 956,126 |
| BU | 195,082 | 770,252 | 965,334 |
| BP | 200,290 | 772,000 | 972,290 |
| R | 218,416 | 776,662 | 995,078 |
| BQ | 226,083 | 801,662 | 1,027,745 |
| BY | 221,835 | 815,998 | 1,037,833 |
| AN | 208,625 | 829,330 | 1,037,955 |
| CR | 217,998 | 824,587 | 1,042,585 |
| BD | 225,708 | 833,621 | 1,059,329 |
| BO | 224,706 | 840,380 | 1,065,086 |
| CI | 256,790 | 864,751 | 1,121,541 |
| CO | 267,331 | 862,084 | 1,129,415 |
| AY | 246,292 | 885,291 | 1,131,583 |
| AE | 238,998 | 908,248 | 1,147,246 |
| BW | 271,043 | 914,874 | 1,185,917 |
| AA | 294,872 | 916,542 | 1,211,414 |
| BJ | 257,877 | 974,961 | 1,232,838 |
| AS | 280,958 | 955,624 | 1,236,582 |
| CJ | 255,751 | 1,026,291 | 1,282,042 |
| G | 280,666 | 1,074,251 | 1,354,917 |
| D | 310,332 | 1,105,916 | 1,416,248 |
| V | 297,124 | 1,121,046 | 1,418,170 |
| AM | 380,043 | 1,311,791 | 1,691,834 |
| BT | 676,250 | 2,514,705 | 3,190,955 |
