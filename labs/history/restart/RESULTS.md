# Git scans with a new Python process for every revision

CPython 3.13.18 on Darwin arm64, git version 2.56.0. See the [protocol](PLAN.md), [frozen code](sources.json), [inputs](revisions.txt) and [raw observations](results.json).

Each total sums the elapsed times of the calls in one round. The table reports the median of six totals in milliseconds, skipping the initial warmup. Ratios divide these medians. The first comparison keeps the number of launches fixed. The last assumes all revisions are available in advance.

| Job | Fresh | Resume | Together | Fresh / resume | Resume / together | Fresh / together |
|---|---:|---:|---:|---:|---:|---:|
| Python outlines | 13,584.796 | 2,686.712 | 958.615 | 5.056× | 2.803× | 14.171× |
| Byte, line and tab counts | 2,924.493 | 1,793.408 | 240.153 | 1.631× | 7.468× | 12.178× |

## Work for one complete round of either job

An entry is a selected tree record or change record. Input bytes count uncompressed blob bodies delivered by Git. They exclude metadata, cache I/O and output. Every method still emits every path.

| Method | Python launches | Git launches | Entries | Checks | Input bytes | Paths returned |
|---|---:|---:|---:|---:|---:|---:|
| fresh | 16 | 32 | 13,254 | 13,254 | 88,142,868 | 13,254 |
| resume | 16 | 32 | 13,254 | 876 | 5,746,505 | 13,254 |
| together | 1 | 3 | 876 | 876 | 5,746,505 | 13,254 |

## Python outlines

Each plan returned 3,587,141 bytes. The largest saved generation was 211,265 bytes. The 16 replacements wrote 3,257,041 bytes of file content in all. The previous file can coexist with its replacement during a save.

| Round | Order | Fresh ms | Resume ms | Together ms |
|---|---:|---:|---:|---:|
| 1 | fresh → together → resume | 13,604.715 | 2,684.029 | 964.883 |
| 2 | fresh → resume → together | 13,476.120 | 2,683.283 | 961.002 |
| 3 | resume → fresh → together | 13,564.877 | 2,753.666 | 982.854 |
| 4 | together → fresh → resume | 13,523.564 | 2,689.396 | 956.228 |
| 5 | together → resume → fresh | 13,686.334 | 2,682.596 | 953.229 |
| 6 | resume → together → fresh | 13,629.890 | 2,698.185 | 944.242 |

| Method | Minimum total ms | Maximum total ms | First call median ms | Remaining 15 total median ms |
|---|---:|---:|---:|---:|
| fresh | 13,476.120 | 13,686.334 | 811.216 | 12,768.568 |
| resume | 2,682.596 | 2,753.666 | 823.006 | 1,864.154 |
| together | 944.242 | 982.854 | — | — |

The following medians describe individual calls. They need not sum to the median of the totals. A single together call has no per-revision clock.

| Commit | Paths | Resume checks | Saved bytes | Fresh ms | Resume ms |
|---|---:|---:|---:|---:|---:|
| `effe1b37f` | 775 | 775 | 192,811 | 811.216 | 823.006 |
| `5f7f04ad2` | 782 | 7 | 194,051 | 816.471 | 131.949 |
| `3f5c05162` | 799 | 18 | 198,281 | 817.051 | 132.718 |
| `be61fcf2c` | 802 | 4 | 199,009 | 829.897 | 128.179 |
| `4fe821aeb` | 805 | 3 | 199,339 | 824.626 | 122.577 |
| `a82db9c77` | 812 | 7 | 200,582 | 838.762 | 128.359 |
| `c6eadfeaa` | 815 | 3 | 201,057 | 838.119 | 121.762 |
| `718652ee5` | 815 | 1 | 201,057 | 838.172 | 118.909 |
| `54e8c5d6a` | 821 | 7 | 201,712 | 845.741 | 115.955 |
| `ad939fe01` | 833 | 12 | 203,637 | 846.378 | 122.815 |
| `06df74f56` | 864 | 31 | 210,451 | 865.611 | 144.499 |
| `3e5715a65` | 865 | 1 | 210,619 | 874.446 | 127.396 |
| `8a332c5c3` | 866 | 1 | 210,982 | 880.234 | 127.321 |
| `5314f4e70` | 866 | 1 | 210,982 | 866.802 | 118.828 |
| `8727cabe3` | 867 | 1 | 211,206 | 868.074 | 113.149 |
| `d7d6519bd` | 867 | 4 | 211,265 | 873.269 | 116.090 |

## Byte, line and tab counts

Each plan returned 1,072,518 bytes. The largest saved generation was 48,547 bytes. The 16 replacements wrote 742,418 bytes of file content in all. The previous file can coexist with its replacement during a save.

| Round | Order | Fresh ms | Resume ms | Together ms |
|---|---:|---:|---:|---:|
| 1 | fresh → resume → together | 2,912.464 | 1,791.752 | 240.545 |
| 2 | resume → together → fresh | 2,893.494 | 1,861.278 | 231.474 |
| 3 | together → fresh → resume | 2,936.521 | 1,806.774 | 229.484 |
| 4 | together → resume → fresh | 2,895.229 | 1,792.830 | 252.411 |
| 5 | resume → fresh → together | 3,033.368 | 1,768.660 | 271.298 |
| 6 | fresh → together → resume | 2,963.589 | 1,793.987 | 239.760 |

| Method | Minimum total ms | Maximum total ms | First call median ms | Remaining 15 total median ms |
|---|---:|---:|---:|---:|
| fresh | 2,893.494 | 3,033.368 | 196.475 | 2,720.031 |
| resume | 1,768.660 | 1,861.278 | 182.146 | 1,608.377 |
| together | 229.484 | 271.298 | — | — |

The following medians describe individual calls. They need not sum to the median of the totals. A single together call has no per-revision clock.

| Commit | Paths | Resume checks | Saved bytes | Fresh ms | Resume ms |
|---|---:|---:|---:|---:|---:|
| `effe1b37f` | 775 | 775 | 43,434 | 196.475 | 182.146 |
| `5f7f04ad2` | 782 | 7 | 43,824 | 182.954 | 109.780 |
| `3f5c05162` | 799 | 18 | 44,771 | 180.714 | 113.847 |
| `be61fcf2c` | 802 | 4 | 44,938 | 177.194 | 105.088 |
| `4fe821aeb` | 805 | 3 | 45,103 | 176.081 | 102.602 |
| `a82db9c77` | 812 | 7 | 45,493 | 174.867 | 101.923 |
| `c6eadfeaa` | 815 | 3 | 45,659 | 183.036 | 100.939 |
| `718652ee5` | 815 | 1 | 45,660 | 179.785 | 111.607 |
| `54e8c5d6a` | 821 | 7 | 45,991 | 184.772 | 107.480 |
| `ad939fe01` | 833 | 12 | 46,655 | 185.318 | 114.592 |
| `06df74f56` | 864 | 31 | 48,379 | 188.640 | 103.338 |
| `3e5715a65` | 865 | 1 | 48,435 | 188.064 | 102.604 |
| `8a332c5c3` | 866 | 1 | 48,491 | 191.262 | 106.104 |
| `5314f4e70` | 866 | 1 | 48,491 | 186.176 | 114.092 |
| `8727cabe3` | 867 | 1 | 48,547 | 176.014 | 111.143 |
| `d7d6519bd` | 867 | 4 | 48,547 | 187.751 | 107.793 |

The worker output was checked byte for byte against a full evaluation during the run. Offline validation checks the stored digests, sources, counts and schedule. Reproducing the output requires the actual Git objects.
