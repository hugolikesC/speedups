# Recomputing file catalogs over 16 revisions

These are the four familiar [catalog inputs](README.md). The [selection](../CHOICE.md) keeps F for every input. Timings use milliseconds. Each median uses eight balanced full runs after one excluded warmup. They include engine construction, the first and all later answers, and engine release. Preparing inputs and checking answers are outside the clock. Each direct time takes the faster of Full and Reachable for that specific history. A ratio above one favors the chosen engine.

## Sums of four medians

| CPython | Direct | A | F | Direct / F | A / F | Wins over direct | Wins over A | Best fixed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [3.13.18](py313.json) | 14.202 | 3.321 | 2.873 | 4.943× | 1.156× | 4 | 4 | F |
| [3.15.3](py315.json) | 11.928 | 2.631 | 2.504 | 4.764× | 1.051× | 4 | 2 | F |

## Per project

| CPython and history | Full | Reachable | A | B | C | D | E | F | Best of A–F | Direct / F | A / F |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 3.13.18 requests | 0.832 | 0.759 | 0.242 | 0.231 | 0.217 | 0.258 | 0.261 | 0.241 | C | 3.143× | 1.003× |
| 3.13.18 flask | 1.744 | 1.675 | 0.358 | 0.366 | 0.339 | 0.437 | 0.419 | 0.319 | F | 5.253× | 1.124× |
| 3.13.18 pytest | 3.422 | 3.305 | 0.819 | 0.825 | 0.766 | 0.920 | 0.902 | 0.748 | F | 4.420× | 1.095× |
| 3.13.18 speedups | 9.028 | 8.463 | 1.902 | 1.649 | 1.635 | 1.972 | 1.974 | 1.565 | F | 5.407× | 1.215× |
| 3.15.3 requests | 0.712 | 0.630 | 0.196 | 0.201 | 0.187 | 0.236 | 0.217 | 0.222 | C | 2.843× | 0.885× |
| 3.15.3 flask | 1.604 | 1.443 | 0.302 | 0.316 | 0.306 | 0.401 | 0.374 | 0.307 | A | 4.700× | 0.985× |
| 3.15.3 pytest | 2.931 | 2.752 | 0.677 | 0.693 | 0.660 | 0.789 | 0.742 | 0.659 | F | 4.179× | 1.029× |
| 3.15.3 speedups | 7.676 | 7.103 | 1.454 | 1.355 | 1.359 | 1.708 | 1.620 | 1.316 | F | 5.396× | 1.105× |

## Work and input preparation

Build is a single separate interval including Git, constructing inputs and an independent full check for every snapshot. It describes the fixture builder. It overstates some work a production pipeline can omit. Writes and edit bytes describe the supplied replacements. Call counts are independent of the timings.

| CPython and history | Inputs | Nodes | Targets | Writes | Edit bytes | Reachable calls | A calls | F calls | Build ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 3.13.18 requests | 24 | 96 | 24 | 22 | 29,276 | 1,536 | 230 | 240 | 263.968 |
| 3.13.18 flask | 54 | 216 | 54 | 35 | 32,770 | 3,456 | 384 | 384 | 251.473 |
| 3.13.18 pytest | 79 | 316 | 79 | 59 | 156,914 | 5,056 | 624 | 624 | 240.043 |
| 3.13.18 speedups | 194 | 776 | 194 | 38 | 402,566 | 12,416 | 991 | 991 | 536.249 |
| 3.15.3 requests | 24 | 96 | 24 | 22 | 29,276 | 1,536 | 230 | 240 | 187.265 |
| 3.15.3 flask | 54 | 216 | 54 | 35 | 32,770 | 3,456 | 384 | 384 | 174.968 |
| 3.15.3 pytest | 79 | 316 | 79 | 59 | 156,914 | 5,056 | 624 | 624 | 215.962 |
| 3.15.3 speedups | 194 | 776 | 194 | 38 | 402,566 | 12,416 | 991 | 991 | 442.841 |

See the [plan](PLAN.md) for the clock boundaries and offline replay. These comparisons apply to prepared inputs. Timings of complete Git sessions appear in the [live study](../../../labs/history/live/RESULTS.md).
