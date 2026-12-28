# Independent prefix promotion comparison

Each condition covers eight fresh ordered tables. Twelve measured passes follow one warm pass per method. A pass includes setup, all answers and index release. Each ratio uses two condition medians. Values above one favor CE. GM weights each paired condition equally. W/T/L counts strict CE wins, ties and losses. The two budgets reuse the same inputs. Results describe these synthetic conditions only.

Reuse repeats six keys including a miss. Cold uses distinct present keys. Spike mixes 31 early distinct hits with a miss. Pair contains two distinct misses. Full permits N entries and quarter permits N/4. See PLAN.md for controls and scope.

## cpython 3.13.18 on darwin arm64

| Method | Warm passes ms | Sum of medians ms | GM method / CE | CE W/T/L |
|---|---:|---:|---:|---:|
| direct | 412.040 | 323.668 | 1.087 | 24/0/24 |
| answers | 345.540 | 205.815 | 0.778 | 21/0/27 |
| eager | 189.169 | 145.296 | 0.601 | 11/0/37 |
| once | 205.435 | 151.957 | 0.894 | 16/0/32 |
| delay | 233.013 | 167.426 | 1.076 | 27/0/21 |
| ce | 250.116 | 172.526 | 1.000 | — |

Each cell under a control gives the paired GM of its time divided by CE time. Last column compares CE with the lowest control median per condition, a hindsight reference.

| Group | direct | answers | eager | once | delay | CE vs fastest W/T/L |
|---|---:|---:|---:|---:|---:|---:|
| reuse / full | 3.372 | 0.631 | 0.386 | 0.646 | 0.955 | 0/0/6 |
| reuse / quarter | 0.747 | 0.159 | 0.617 | 0.831 | 0.856 | 0/0/6 |
| cold / full | 3.176 | 3.765 | 0.580 | 0.790 | 1.105 | 0/0/6 |
| cold / quarter | 0.879 | 1.015 | 0.548 | 0.948 | 1.098 | 1/0/5 |
| spike / full | 1.256 | 1.479 | 1.186 | 1.536 | 1.678 | 3/0/3 |
| spike / quarter | 1.270 | 1.425 | 0.700 | 0.953 | 0.938 | 0/0/6 |
| pair / full | 0.330 | 0.350 | 0.489 | 0.697 | 1.032 | 0/0/6 |
| pair / quarter | 0.525 | 0.473 | 0.554 | 0.992 | 1.116 | 0/0/6 |
| route | 0.360 | 0.270 | 0.377 | 0.966 | 1.202 | 0/0/16 |
| stock | 1.517 | 1.145 | 0.762 | 0.859 | 1.040 | 2/0/14 |
| branch | 2.349 | 1.524 | 0.755 | 0.860 | 0.996 | 2/0/14 |
| All | 1.087 | 0.778 | 0.601 | 0.894 | 1.076 | 4/0/44 |

The extremes below compare CE with first-visit promotion.

- Lowest once / CE ratio was 0.507 for branch / pair / full, seed 67034911.
- Highest once / CE ratio was 2.115 for route / spike / full, seed 67034911.

## cpython 3.15.3 on darwin arm64

| Method | Warm passes ms | Sum of medians ms | GM method / CE | CE W/T/L |
|---|---:|---:|---:|---:|
| direct | 251.044 | 237.629 | 1.264 | 27/0/21 |
| answers | 155.326 | 135.276 | 0.896 | 20/0/28 |
| eager | 83.657 | 82.749 | 0.679 | 7/0/41 |
| once | 95.279 | 90.750 | 0.907 | 17/0/31 |
| delay | 117.558 | 98.262 | 1.059 | 22/0/26 |
| ce | 156.734 | 103.073 | 1.000 | — |

Each cell under a control gives the paired GM of its time divided by CE time. Last column compares CE with the lowest control median per condition, a hindsight reference.

| Group | direct | answers | eager | once | delay | CE vs fastest W/T/L |
|---|---:|---:|---:|---:|---:|---:|
| reuse / full | 3.664 | 0.693 | 0.517 | 0.658 | 0.839 | 0/0/6 |
| reuse / quarter | 1.096 | 0.230 | 0.692 | 1.010 | 0.983 | 0/0/6 |
| cold / full | 3.028 | 3.057 | 0.567 | 0.663 | 0.814 | 0/0/6 |
| cold / quarter | 1.045 | 1.109 | 0.626 | 0.942 | 0.923 | 1/0/5 |
| spike / full | 1.574 | 2.020 | 1.391 | 1.686 | 1.990 | 3/0/3 |
| spike / quarter | 1.443 | 1.742 | 0.768 | 1.011 | 1.196 | 0/0/6 |
| pair / full | 0.385 | 0.372 | 0.506 | 0.704 | 1.020 | 0/0/6 |
| pair / quarter | 0.587 | 0.587 | 0.658 | 0.920 | 1.055 | 0/0/6 |
| route | 0.466 | 0.381 | 0.510 | 1.031 | 1.186 | 0/0/16 |
| stock | 1.892 | 1.290 | 0.834 | 0.945 | 1.086 | 2/0/14 |
| branch | 2.293 | 1.465 | 0.735 | 0.765 | 0.924 | 2/0/14 |
| All | 1.264 | 0.896 | 0.679 | 0.907 | 1.059 | 4/0/44 |

The extremes below compare CE with first-visit promotion.

- Lowest once / CE ratio was 0.476 for branch / reuse / full, seed 9270049.
- Highest once / CE ratio was 2.397 for route / spike / full, seed 67034911.

## What the second visit changes

Each group sums six conditions, 48 tables. Counts compare CE with once. Peak entries are the largest single dictionary in each method. The price column asks how much one insertion attempt must cost relative to a scan visit for CE to win if one probe costs one visit. It excludes loop overhead and allocation effects.

| Group | Extra visits | Writes saved | Probes saved | Required write / visit | Peak CE / once / answers |
|---|---:|---:|---:|---:|---:|
| reuse / full | 28,672 | 0 | 48 | none | 896 / 896 / 6 |
| reuse / quarter | 7,168 | 0 | 48 | none | 256 / 256 / 6 |
| cold / full | 26,237 | 1,142 | 48 | > 22.933 | 872 / 888 / 32 |
| cold / quarter | 7,168 | 0 | 48 | none | 256 / 256 / 32 |
| spike / full | 3,521 | 25,151 | 48 | > 0.138 | 128 / 896 / 32 |
| spike / quarter | 3,521 | 3,647 | 48 | > 0.952 | 128 / 256 / 32 |
| pair / full | 28,672 | 0 | 48 | none | 896 / 896 / 2 |
| pair / quarter | 7,168 | 0 | 48 | none | 256 / 256 / 2 |
