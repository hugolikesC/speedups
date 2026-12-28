# One public source history, two package APIs

58 successive versions of tools/verify.py, 555,097 input bytes, growing from 3,524 to 18,355 bytes. The [plan](PLAN.md) defines the fixed vocabulary, physical rows, score updates and reducer boundary law.

The six scored passes after warmup each start fresh. Compare medians. Ratios divide a control by the package. Above one favors the package. Best takes the faster control on each job with hindsight. The faster-control column uses strict comparisons before rounding. Short calls are noisy. These views of one file do not give independent evidence across projects.

## Work observed outside the clock

| Reducer | Scan calls | Merge calls | Bytes given to scan | Share of full bytes |
| --- | ---: | ---: | ---: | ---: |
| linefeeds | 93 | 237 | 114951 | 20.71% |
| keywords | 93 | 237 | 114951 | 20.71% |

These counts exclude discovery comparisons and tree maintenance. Both costs are included in the package timing.

| Ranking | Slots | k | Replacements | Max batch | Empty batches | At least ¼ touched | Different replies |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| vocabulary | 176 | 8 | 447 | 26 | 0 | 0 | 35 |
| rows | 128 | 8 | 1190 | 120 | 21 | 8 | 29 |

For linefeeds, Direct counts LF bytes and Builtin splits on LF. For keywords, Direct tallies regular-expression matches with Counter and Builtin counts each keyword in the match list. For rankings, Direct uses stable sorting and Builtin uses heapq.nlargest. Both controls trust the valid ranking inputs. TopK includes its checks.

## CPython 3.13.18 · Darwin arm64

Record SHA-256 aec48669de8a13e192c7972c3f497c4e4847db33330468c0d601186e21fd5692.

### Complete snapshots

Complete sequence in ms.

| Job | Direct | Builtin | Package | Direct ratio | Builtin ratio | Best ratio | Faster controls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| linefeeds | 0.43019 | 0.45450 | 0.54002 | 0.79661 | 0.84163 | 0.79661 | Direct, Builtin |
| keywords | 6.54906 | 6.58587 | 2.14840 | 3.04835 | 3.06549 | 3.04835 | none |
| vocabulary/complete | 12.06508 | 12.21635 | 11.98056 | 1.00705 | 1.01968 | 1.00705 | none |
| rows/complete | 0.66823 | 0.73985 | 1.01779 | 0.65655 | 0.72692 | 0.65655 | Direct, Builtin |

Through first reply in µs.

| Job | Direct | Builtin | Package | Direct ratio | Builtin ratio | Best ratio | Faster controls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| linefeeds | 3.29200 | 3.56250 | 3.95800 | 0.83173 | 0.90008 | 0.83173 | Direct, Builtin |
| keywords | 47.16700 | 47.93800 | 47.72900 | 0.98823 | 1.00438 | 0.98823 | Direct |
| vocabulary/complete | 107.31200 | 109.97900 | 113.75050 | 0.94340 | 0.96684 | 0.94340 | Direct, Builtin |
| rows/complete | 11.89550 | 15.93800 | 14.47900 | 0.82157 | 1.10077 | 0.82157 | Direct |

### Supplied score changes

The client already provides the initial scores and subsequent changes. This comparison omits score discovery.

Complete sequence in ms.

| Job | Direct | Builtin | Package | Direct ratio | Builtin ratio | Best ratio | Faster controls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| vocabulary/supplied | 0.47579 | 0.56779 | 0.27227 | 1.74749 | 2.08539 | 1.74749 | none |
| rows/supplied | 0.22217 | 0.32606 | 0.36431 | 0.60982 | 0.89501 | 0.60982 | Direct, Builtin |

Through first reply in µs.

| Job | Direct | Builtin | Package | Direct ratio | Builtin ratio | Best ratio | Faster controls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| vocabulary/supplied | 9.43800 | 10.58350 | 13.56300 | 0.69586 | 0.78032 | 0.69586 | Direct, Builtin |
| rows/supplied | 5.18700 | 9.20800 | 8.37500 | 0.61934 | 1.09946 | 0.61934 | Direct |

### Score discovery alone

Scores emits every full score vector. Changes emits the first vector and later changed pairs. Both start from complete bytes. The outputs differ. These times should not be added to or subtracted from the integrated medians.

| Ranking | Scores ms | Changes ms | Scores first µs | Changes first µs |
| --- | ---: | ---: | ---: | ---: |
| vocabulary | 11.26579 | 11.57781 | 92.47950 | 95.52050 |
| rows | 0.37748 | 0.61206 | 5.25000 | 5.39600 |

## CPython 3.15.3 · Darwin arm64

Record SHA-256 afa357bc48026ca6a584bf466dc2599abe90a58dd70e3761f8cd490c438e227a.

### Complete snapshots

Complete sequence in ms.

| Job | Direct | Builtin | Package | Direct ratio | Builtin ratio | Best ratio | Faster controls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| linefeeds | 0.19692 | 0.47294 | 0.46285 | 0.42544 | 1.02178 | 0.42544 | Direct |
| keywords | 6.78796 | 6.90569 | 2.24510 | 3.02345 | 3.07589 | 3.02345 | none |
| vocabulary/complete | 12.68525 | 12.84692 | 12.65021 | 1.00277 | 1.01555 | 1.00277 | none |
| rows/complete | 0.70073 | 0.78712 | 0.98117 | 0.71418 | 0.80223 | 0.71418 | Direct, Builtin |

Through first reply in µs.

| Job | Direct | Builtin | Package | Direct ratio | Builtin ratio | Best ratio | Faster controls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| linefeeds | 1.75000 | 3.89550 | 2.62500 | 0.66667 | 1.48400 | 0.66667 | Direct |
| keywords | 49.56300 | 50.56250 | 52.37500 | 0.94631 | 0.96539 | 0.94631 | Direct, Builtin |
| vocabulary/complete | 112.58350 | 112.02100 | 117.60400 | 0.95731 | 0.95253 | 0.95253 | Direct, Builtin |
| rows/complete | 12.25000 | 16.16600 | 14.62500 | 0.83761 | 1.10537 | 0.83761 | Direct |

### Supplied score changes

The client already provides the initial scores and subsequent changes. This comparison omits score discovery.

Complete sequence in ms.

| Job | Direct | Builtin | Package | Direct ratio | Builtin ratio | Best ratio | Faster controls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| vocabulary/supplied | 0.46860 | 0.54202 | 0.23069 | 2.03134 | 2.34959 | 2.03134 | none |
| rows/supplied | 0.23198 | 0.33494 | 0.30319 | 0.76513 | 1.10472 | 0.76513 | Direct |

Through first reply in µs.

| Job | Direct | Builtin | Package | Direct ratio | Builtin ratio | Best ratio | Faster controls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| vocabulary/supplied | 9.31250 | 9.33300 | 12.45800 | 0.74751 | 0.74916 | 0.74751 | Direct, Builtin |
| rows/supplied | 6.31300 | 9.93700 | 9.64600 | 0.65447 | 1.03017 | 0.65447 | Direct |

### Score discovery alone

Scores emits every full score vector. Changes emits the first vector and later changed pairs. Both start from complete bytes. The outputs differ. These times should not be added to or subtracted from the integrated medians.

| Ranking | Scores ms | Changes ms | Scores first µs | Changes first µs |
| --- | ---: | ---: | ---: | ---: |
| vocabulary | 11.85883 | 12.29096 | 93.16700 | 94.18750 |
| rows | 0.41710 | 0.68077 | 5.89550 | 6.00050 |

Frozen manifest SHA-256 862c2cd456e8ac38c4c749f795ffb268583a00d8427b51fd40b151cd42f72d6a.
