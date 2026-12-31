# Two methods selected before opening the second workload set

The [design](https://github.com/hugolikesC/speedups/blob/30b65b8d88135a8ce259396b726ddb073c6880d8/benchmarks/accelerator/range-sums/README.md) fixes the selection criterion. In 6,912 calls on 24 development applications, [AS](python/AS/README.md) finished first at 899,211 ns in total across 96 job medians. [BQ](python/BQ/README.md) came second at 902,915 ns. The lead was about 0.4%. The ranking determines the formulas to carry forward. It does not establish a reliable difference in performance.

Both finalists eliminate loops with exact polynomial sums. They pack exponents into short integers, use integer coefficients under a common denominator and substitute affine stops. These are closely related methods. The independent checks in [model.py](model.py) are more useful for assessing correctness than agreement between these two solvers alone.

## Recorded development order

All entries are sums of median times in nanoseconds. Rows include three calls per job, in separate shuffled blocks on one Apple Silicon Mac. The timed function starts with the prepared bounds and expression. See the [readings](measurements/screen.jsonl) and [verification program](screen.py).

| Candidate | n = 4 | n = 64 | n = 200 | n = 10¹² | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| AS | 219041 | 221045 | 223168 | 235957 | 899211 |
| BQ | 214666 | 223209 | 224083 | 240957 | 902915 |
| AY | 233169 | 242251 | 244167 | 267083 | 986670 |
| BU | 248875 | 259332 | 267501 | 289084 | 1064792 |
| BD | 260875 | 260085 | 267127 | 280042 | 1068129 |
| CI | 252166 | 264878 | 269000 | 293838 | 1079882 |
| BJ | 258168 | 265500 | 272753 | 285419 | 1081840 |
| AM | 265836 | 272667 | 276416 | 289166 | 1104085 |
| BO | 268958 | 275583 | 278915 | 297581 | 1121037 |
| BT | 278207 | 280916 | 284963 | 299211 | 1143297 |
| BY | 273207 | 283706 | 290415 | 299626 | 1146954 |
| BP | 279502 | 283750 | 287042 | 306249 | 1156543 |
| D | 282083 | 285628 | 291874 | 300957 | 1160542 |
| BH | 289833 | 297626 | 311334 | 327043 | 1225836 |
| CR | 292418 | 302624 | 305171 | 328335 | 1228548 |
| AA | 302749 | 311753 | 308749 | 323748 | 1246999 |
| AE | 300672 | 310003 | 314334 | 328042 | 1253051 |
| CO | 294541 | 310253 | 317332 | 338041 | 1260167 |
| BW | 319295 | 334959 | 331499 | 354211 | 1339964 |
| CJ | 333376 | 337378 | 347961 | 356460 | 1375175 |
| AN | 339167 | 352209 | 351335 | 375211 | 1417922 |
| G | 364959 | 381417 | 388336 | 414875 | 1549587 |
| R | 380293 | 389502 | 395043 | 408500 | 1573338 |
| V | 391291 | 403250 | 405418 | 434793 | 1634752 |
