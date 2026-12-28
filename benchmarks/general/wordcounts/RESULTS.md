# Complete-document vocabulary ranking

The 58 known source revisions contain 555,097 bytes. The first revision defines 176 IDs. Each answer lists 8 IDs.

Incremental passed 43,304 bytes to counting. The 2 full counts including setup used 19,283 bytes. The other 56 changed snapshots contributed 4,751 removed and 19,252 added bytes across 65 interval pairs, plus 18 separator bytes. The comparison and search costs are included in elapsed time and excluded from this byte diagnostic.

Each table uses ten measured passes after one excluded warmup. Ratios above one favor Incremental. Comparisons use exact medians before rounding. The setup figure is the first part of each complete run.

## CPython 3.13.18 on Darwin arm64

### Complete stream

| Method | Median ms | Min–max ms | Sum ms | Median / Incremental |
| --- | ---: | ---: | ---: | ---: |
| Direct | 12.171041 | 11.479375–16.600333 | 126.944667 | 8.5003× |
| Builtin | 11.790208 | 11.541667–17.056292 | 125.778001 | 8.2343× |
| Package | 11.916375 | 11.502125–21.172542 | 127.841085 | 8.3225× |
| Split | 6.368084 | 5.969583–8.346458 | 64.881667 | 4.4475× |
| Incremental | 1.431833 | 1.326125–1.506167 | 14.223834 | 1.0000× |

The lowest control median in hindsight came from Split at 4.4475× the Incremental median. No control finished faster than Incremental.

### Setup through first reply

| Method | Median ms | Min–max ms | Sum ms | Median / Incremental |
| --- | ---: | ---: | ---: | ---: |
| Direct | 0.107854 | 0.099666–0.127750 | 1.101331 | 0.8054× |
| Builtin | 0.111312 | 0.100333–0.167125 | 1.171208 | 0.8312× |
| Package | 0.121500 | 0.104584–0.135625 | 1.209042 | 0.9073× |
| Split | 0.087958 | 0.079750–0.157625 | 0.940249 | 0.6568× |
| Incremental | 0.133916 | 0.112375–0.145583 | 1.313001 | 1.0000× |

The lowest control median in hindsight came from Split at 0.6568× the Incremental median. Incremental took longer than Direct, Builtin, Package, Split.

## CPython 3.15.3 on Darwin arm64

### Complete stream

| Method | Median ms | Min–max ms | Sum ms | Median / Incremental |
| --- | ---: | ---: | ---: | ---: |
| Direct | 12.185187 | 11.977625–12.421709 | 122.250002 | 9.1286× |
| Builtin | 12.339875 | 12.096625–12.838416 | 123.760581 | 9.2445× |
| Package | 12.148666 | 12.050250–12.757958 | 122.315000 | 9.1013× |
| Split | 6.110021 | 6.025667–6.785292 | 62.217500 | 4.5774× |
| Incremental | 1.334834 | 1.274542–1.370500 | 13.291709 | 1.0000× |

The lowest control median in hindsight came from Split at 4.5774× the Incremental median. No control finished faster than Incremental.

### Setup through first reply

| Method | Median ms | Min–max ms | Sum ms | Median / Incremental |
| --- | ---: | ---: | ---: | ---: |
| Direct | 0.107792 | 0.102709–0.118458 | 1.092792 | 0.8967× |
| Builtin | 0.109396 | 0.100417–0.122792 | 1.101458 | 0.9101× |
| Package | 0.113354 | 0.104375–0.122833 | 1.140791 | 0.9430× |
| Split | 0.081376 | 0.073292–0.101250 | 0.838418 | 0.6770× |
| Incremental | 0.120208 | 0.114292–0.137834 | 1.214626 | 1.0000× |

The lowest control median in hindsight came from Split at 0.6770× the Incremental median. Incremental took longer than Direct, Builtin, Package, Split.

These measurements revisit one known history. Repeated passes and Python releases do not supply independent applications. See the [plan](PLAN.md) for scope.

Source manifest `b0e68795e7359004759974c46ba5abd1f9762de28b0f1070f713a91b6fe1d660`.
