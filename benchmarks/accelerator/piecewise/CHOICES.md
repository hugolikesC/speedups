# Choose two methods before reading the reserved formulas

[BD](python/BD/README.md) had the smallest sum of development job medians at 833,049 ns. [CI](python/CI/README.md) followed at 868,924 ns. The [original comparison](https://github.com/hugolikesC/speedups/blob/6bccd9166b3d15fd5a3c7e6be927b37477bdd3e8/benchmarks/accelerator/piecewise/README.md) sets the decision and the lengths in advance.

The [measurements](measurements/screen.jsonl) hold 6,912 calls on CPython 3.13. Each method receives an immutable expression and length, builds any internal representation, and returns a signed total. The [scorer](screen.py) sums medians across 24 distinct examples for each length. These figures rank candidates for the next test. They do not establish how the same methods will perform on different formulas.

| Candidate | 4 | 256 | 100,000 | 10¹⁵ | Total ns |
| --- | ---: | ---: | ---: | ---: | ---: |
| BD | 146,418 | 197,295 | 236,837 | 252,499 | 833,049 |
| CI | 157,421 | 208,002 | 241,709 | 261,792 | 868,924 |
| BH | 154,790 | 222,374 | 263,502 | 282,294 | 922,960 |
| AA | 176,834 | 229,455 | 267,671 | 277,333 | 951,293 |
| BQ | 178,706 | 236,295 | 272,459 | 291,167 | 978,627 |
| AM | 180,170 | 231,248 | 273,750 | 293,629 | 978,797 |
| AE | 171,621 | 246,375 | 289,874 | 322,211 | 1,030,081 |
| D | 179,708 | 252,709 | 296,082 | 308,084 | 1,036,583 |
| CR | 196,710 | 268,129 | 300,248 | 323,959 | 1,089,046 |
| AY | 195,330 | 273,209 | 311,836 | 327,168 | 1,107,543 |
| BU | 197,335 | 274,585 | 317,543 | 335,957 | 1,125,420 |
| G | 213,751 | 298,209 | 342,960 | 362,962 | 1,217,882 |
| CJ | 180,791 | 309,083 | 378,624 | 433,461 | 1,301,959 |
| BO | 229,876 | 318,542 | 369,458 | 392,791 | 1,310,667 |
| V | 229,709 | 318,582 | 378,708 | 404,457 | 1,331,456 |
| R | 236,919 | 334,041 | 387,795 | 410,127 | 1,368,882 |
| BW | 187,038 | 344,084 | 435,085 | 497,124 | 1,463,331 |
| AN | 267,291 | 370,248 | 407,873 | 435,917 | 1,481,329 |
| BY | 224,541 | 359,211 | 442,791 | 500,333 | 1,526,876 |
| CO | 274,875 | 378,291 | 427,500 | 446,418 | 1,527,084 |
| BJ | 283,917 | 378,459 | 427,207 | 450,748 | 1,540,331 |
| BP | 161,706 | 282,375 | 422,250 | 922,172 | 1,788,503 |
| BT | 338,999 | 460,710 | 525,917 | 540,335 | 1,865,961 |
| AS | 237,913 | 457,209 | 632,875 | 1,152,212 | 2,480,209 |
