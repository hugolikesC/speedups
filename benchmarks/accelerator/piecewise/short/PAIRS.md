# Two positions with and without validation

[Methods](README.md) · [Cases](edges) · [First pass](measurements/pairs-1.jsonl) · [Second pass](measurements/pairs-2.jsonl)

The earlier experiment selected [D](python/D/README.md) for length two and [CJ](python/CJ/README.md) across lengths. This follow-up adds 72 distinct trees written after those choices. All 24 candidates, the released solver, a loop and the direct sum of two evaluations agree with the supplied answers, direct interpretation and the independent interval calculation.

The checked rows include validation of the full tree on every call. Their baseline is the public 0.28.0 piecewise_sum function. The arithmetic rows start with a valid tree and use its internal solver as baseline. Direct evaluates the tree twice without a loop. Each comparison divides the sum of baseline medians by the sum of method medians. A ratio above one favors the method.

| Pass | Scope | Method | Total µs | Ratio | Wins | Ties | Losses | Lowest | Highest |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Arithmetic | Kernel | 249.753 | 1.000× | 0 | 72 | 0 | 1.000× | 1.000× |
| 1 | Arithmetic | Direct | 134.212 | 1.861× | 65 | 1 | 6 | 0.641× | 3.818× |
| 1 | Arithmetic | D | 110.798 | 2.254× | 71 | 0 | 1 | 0.942× | 5.043× |
| 1 | Arithmetic | CJ | 158.458 | 1.576× | 57 | 1 | 14 | 0.727× | 2.609× |
| 1 | Checked | Kernel | 435.462 | 1.000× | 0 | 72 | 0 | 1.000× | 1.000× |
| 1 | Checked | Direct | 321.709 | 1.354× | 66 | 0 | 6 | 0.833× | 2.033× |
| 1 | Checked | D | 297.916 | 1.462× | 71 | 0 | 1 | 0.979× | 2.155× |
| 1 | Checked | CJ | 349.507 | 1.246× | 58 | 1 | 13 | 0.684× | 1.767× |
| 2 | Arithmetic | Kernel | 237.788 | 1.000× | 0 | 72 | 0 | 1.000× | 1.000× |
| 2 | Arithmetic | Direct | 128.632 | 1.849× | 63 | 0 | 9 | 0.655× | 3.938× |
| 2 | Arithmetic | D | 103.456 | 2.298× | 70 | 0 | 2 | 0.939× | 4.346× |
| 2 | Arithmetic | CJ | 156.500 | 1.519× | 54 | 1 | 17 | 0.578× | 2.662× |
| 2 | Checked | Kernel | 396.207 | 1.000× | 0 | 72 | 0 | 1.000× | 1.000× |
| 2 | Checked | Direct | 287.919 | 1.376× | 63 | 0 | 9 | 0.804× | 2.092× |
| 2 | Checked | D | 261.333 | 1.516× | 70 | 0 | 2 | 0.932× | 2.371× |
| 2 | Checked | CJ | 315.212 | 1.257× | 54 | 0 | 18 | 0.802× | 1.940× |

The 8,064 timed calls used seven shuffled blocks per case. CPython 3.13 ran first, then 3.15 in reverse job and method order on one Apple Silicon Mac. The process had already loaded and exercised these functions. Input construction, imports, source reading and answer checks are outside the clock. Small times can be sensitive to measurement noise. These are synthetic boundary cases at exactly two positions.
