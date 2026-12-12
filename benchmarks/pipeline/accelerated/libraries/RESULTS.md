# Fixed labels, ASCII and a final newline

Start with one tuple of labels and a sequence of complete value tuples. Finish with one immutable sorted array of pairs per call. Include preparation of each library's input. The [plan](PLAN.md) gives each library its best of four wrappers per stream, separately for the two clocks. Combined is the [previously selected writer](../next/CHOICE.md). This comparison does not time direct encoding of an ordinary dictionary.

The [recording](py313.json) used CPython 3.13.18 on Darwin arm64. Imports and builds are excluded. First includes creation and one reply. Full includes all replies and writer release. Times are sums of medians in milliseconds after one excluded pass. Ratios above one favor Combined. Each row compares only the streams with identical bytes on every frame.

| Library | Set | Clock | Of 44 | Best wrapper | Combined | Overall | Wins | Min | Middle | Max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| orjson 3.13.0 | development | Full | 18 | 7.963 | 2.063 | 3.860× | 18 | 2.299× | 2.952× | 13.991× |
| orjson 3.13.0 | development | First | 18 | 0.223 | 0.176 | 1.268× | 17 | 0.878× | 1.240× | 1.475× |
| orjson 3.13.0 | test | Full | 34 | 13.103 | 3.331 | 3.934× | 34 | 1.477× | 4.427× | 14.524× |
| orjson 3.13.0 | test | First | 34 | 0.408 | 0.301 | 1.355× | 34 | 1.121× | 1.323× | 1.533× |
| ujson 5.13.0 | development | Full | 44 | 89.638 | 7.880 | 11.375× | 44 | 1.247× | 13.225× | 44.925× |
| ujson 5.13.0 | development | First | 44 | 1.295 | 0.753 | 1.719× | 42 | 0.937× | 1.938× | 2.736× |
| ujson 5.13.0 | test | Full | 44 | 67.027 | 5.456 | 12.285× | 44 | 1.971× | 14.272× | 47.262× |
| ujson 5.13.0 | test | First | 44 | 1.008 | 0.525 | 1.918× | 44 | 1.034× | 2.342× | 2.748× |

## Incompatible streams

Frame indices start at zero. These streams have no timing result for that library. Different output bytes can describe equivalent JSON values. This test requires the exact original bytes.

| Library | Stream | First frame | Issue |
|---|---:|---:|---:|
| orjson 3.13.0 | development/K/dock-wall/392699 | 0 | different-bytes |
| orjson 3.13.0 | development/K/dock-wall/665953 | 0 | different-bytes |
| orjson 3.13.0 | development/K/route-carousel/392699 | 0 | different-bytes |
| orjson 3.13.0 | development/K/route-carousel/665953 | 1 | different-bytes |
| orjson 3.13.0 | development/L/comment-controls/392699 | 0 | different-bytes |
| orjson 3.13.0 | development/L/comment-controls/665953 | 0 | different-bytes |
| orjson 3.13.0 | development/L/replacement-preview/392699 | 0 | different-bytes |
| orjson 3.13.0 | development/L/replacement-preview/665953 | 0 | different-bytes |
| orjson 3.13.0 | development/M/plate-temperature/392699 | 0 | different-bytes |
| orjson 3.13.0 | development/M/plate-temperature/665953 | 0 | different-bytes |
| orjson 3.13.0 | development/N/editor-findings/392699 | 0 | different-bytes |
| orjson 3.13.0 | development/N/editor-findings/665953 | 0 | different-bytes |
| orjson 3.13.0 | development/O/shard-queue/392699 | 0 | different-bytes |
| orjson 3.13.0 | development/O/shard-queue/665953 | 0 | different-bytes |
| orjson 3.13.0 | development/P/quiz-ranked-board/392699 | 0 | different-bytes |
| orjson 3.13.0 | development/P/quiz-ranked-board/665953 | 0 | different-bytes |
| orjson 3.13.0 | development/P/quiz-seat-updates/392699 | 0 | different-bytes |
| orjson 3.13.0 | development/P/quiz-seat-updates/665953 | 0 | different-bytes |
| orjson 3.13.0 | development/R/packing-bays/392699 | 0 | different-bytes |
| orjson 3.13.0 | development/R/packing-bays/665953 | 0 | different-bytes |
| orjson 3.13.0 | development/R/packing-scans/392699 | 3 | different-bytes |
| orjson 3.13.0 | development/R/packing-scans/665953 | 3 | different-bytes |
| orjson 3.13.0 | development/S/cluster-handover/392699 | 0 | different-bytes |
| orjson 3.13.0 | development/S/cluster-handover/665953 | 0 | different-bytes |
| orjson 3.13.0 | development/S/replica-rebalance/392699 | 0 | different-bytes |
| orjson 3.13.0 | development/S/replica-rebalance/665953 | 0 | different-bytes |
| orjson 3.13.0 | test/J/j-edition-previews/510677 | 0 | different-bytes |
| orjson 3.13.0 | test/J/j-edition-previews/849127 | 0 | different-bytes |
| orjson 3.13.0 | test/L/placeholder-review/510677 | 0 | different-bytes |
| orjson 3.13.0 | test/L/placeholder-review/849127 | 0 | different-bytes |
| orjson 3.13.0 | test/N/concourse-notices/510677 | 0 | different-bytes |
| orjson 3.13.0 | test/N/concourse-notices/849127 | 0 | different-bytes |
| orjson 3.13.0 | test/P/localized-tests/510677 | 0 | different-bytes |
| orjson 3.13.0 | test/P/localized-tests/849127 | 0 | different-bytes |
| orjson 3.13.0 | test/R/path-rotation/510677 | 0 | different-bytes |
| orjson 3.13.0 | test/R/path-rotation/849127 | 0 | different-bytes |

## Full times per stream

Zip builds sorted pairs each time. Same can reuse a complete reply. Rows rewrites reusable pairs. Changes updates individual cells. The order of the first two columns follows the input stream ID and the total number of output bytes.

### orjson on development streams

| Stream | Bytes | Zip | Same | Rows | Changes | Combined | Best / Combined |
|---|---:|---:|---:|---:|---:|---:|---:|
| I/input-status/392699 | 471,795 | 0.812 | 0.627 | 0.782 | 0.669 | 0.050 | 12.445× |
| I/input-status/665953 | 470,724 | 0.772 | 0.628 | 0.719 | 0.665 | 0.045 | 13.991× |
| I/meter-levels/392699 | 298,424 | 0.552 | 0.556 | 0.487 | 0.815 | 0.184 | 2.638× |
| I/meter-levels/665953 | 298,488 | 0.551 | 0.555 | 0.480 | 0.801 | 0.182 | 2.640× |
| J/j-replenishment/392699 | 818,883 | 0.993 | 0.855 | 0.914 | 1.027 | 0.104 | 8.230× |
| J/j-replenishment/665953 | 819,839 | 1.015 | 0.872 | 0.895 | 1.024 | 0.102 | 8.550× |
| J/j-supplier-bids/392699 | 30,140 | 0.095 | 0.101 | 0.087 | 0.125 | 0.030 | 2.880× |
| J/j-supplier-bids/665953 | 30,156 | 0.096 | 0.103 | 0.089 | 0.127 | 0.029 | 3.024× |
| M/difference-spectrum/392699 | 394,497 | 0.814 | 0.823 | 0.704 | 1.210 | 0.272 | 2.589× |
| M/difference-spectrum/665953 | 394,557 | 0.822 | 0.835 | 0.716 | 1.204 | 0.267 | 2.684× |
| N/terminal-review/392699 | 105,609 | 0.080 | 0.086 | 0.075 | 0.097 | 0.033 | 2.299× |
| N/terminal-review/665953 | 105,574 | 0.081 | 0.087 | 0.075 | 0.098 | 0.031 | 2.385× |
| O/batch-status/392699 | 28,623 | 0.078 | 0.083 | 0.072 | 0.101 | 0.015 | 4.865× |
| O/batch-status/665953 | 30,309 | 0.082 | 0.087 | 0.076 | 0.107 | 0.015 | 5.025× |
| Q/branch-dashboard/392699 | 448,238 | 0.457 | 0.242 | 0.422 | 0.300 | 0.042 | 5.703× |
| Q/branch-dashboard/665953 | 448,574 | 0.457 | 0.240 | 0.418 | 0.299 | 0.041 | 5.828× |
| Q/edge-scrapes/392699 | 852,698 | 0.888 | 0.902 | 0.820 | 1.401 | 0.309 | 2.651× |
| Q/edge-scrapes/665953 | 852,707 | 0.891 | 0.893 | 0.819 | 1.402 | 0.310 | 2.641× |

### orjson on test streams

| Stream | Bytes | Zip | Same | Rows | Changes | Combined | Best / Combined |
|---|---:|---:|---:|---:|---:|---:|---:|
| I/rolling-consumption/510677 | 442,560 | 0.915 | 0.933 | 0.802 | 1.419 | 0.181 | 4.436× |
| I/rolling-consumption/849127 | 442,560 | 0.956 | 0.968 | 0.834 | 1.472 | 0.194 | 4.306× |
| I/tariff-ledger/510677 | 454,087 | 0.634 | 0.648 | 0.552 | 0.747 | 0.074 | 7.456× |
| I/tariff-ledger/849127 | 454,941 | 0.638 | 0.638 | 0.550 | 0.753 | 0.076 | 7.224× |
| J/j-loan-counts/510677 | 403,440 | 0.947 | 0.836 | 0.805 | 1.004 | 0.093 | 8.616× |
| J/j-loan-counts/849127 | 403,440 | 0.953 | 0.845 | 0.810 | 1.033 | 0.094 | 8.578× |
| K/fan-pulses/510677 | 442,752 | 0.616 | 0.635 | 0.517 | 0.901 | 0.139 | 3.709× |
| K/fan-pulses/849127 | 442,752 | 0.621 | 0.626 | 0.515 | 0.915 | 0.138 | 3.738× |
| K/zone-modes/510677 | 622,440 | 0.970 | 0.522 | 0.896 | 0.550 | 0.048 | 10.848× |
| K/zone-modes/849127 | 622,440 | 0.968 | 0.492 | 0.900 | 0.518 | 0.047 | 10.477× |
| L/catalogue-build-phases/510677 | 394,200 | 0.733 | 0.729 | 0.648 | 1.059 | 0.350 | 1.850× |
| L/catalogue-build-phases/849127 | 394,200 | 0.709 | 0.720 | 0.642 | 1.057 | 0.353 | 1.821× |
| M/drum-triggers/510677 | 11,840 | 0.076 | 0.083 | 0.070 | 0.094 | 0.009 | 7.974× |
| M/drum-triggers/849127 | 11,840 | 0.077 | 0.084 | 0.070 | 0.095 | 0.009 | 7.836× |
| M/filter-motion/510677 | 15,917 | 0.092 | 0.098 | 0.084 | 0.119 | 0.021 | 4.105× |
| M/filter-motion/849127 | 15,960 | 0.091 | 0.097 | 0.083 | 0.118 | 0.018 | 4.476× |
| N/shuttle-sign/510677 | 37,023 | 0.084 | 0.090 | 0.078 | 0.113 | 0.033 | 2.326× |
| N/shuttle-sign/849127 | 37,020 | 0.085 | 0.092 | 0.078 | 0.113 | 0.033 | 2.350× |
| O/club-standings/510677 | 345,900 | 0.509 | 0.522 | 0.495 | 0.634 | 0.140 | 3.542× |
| O/club-standings/849127 | 345,910 | 0.510 | 0.524 | 0.486 | 0.639 | 0.141 | 3.454× |
| O/deal-board/510677 | 27,744 | 0.067 | 0.069 | 0.061 | 0.094 | 0.014 | 4.419× |
| O/deal-board/849127 | 27,744 | 0.067 | 0.068 | 0.061 | 0.094 | 0.014 | 4.447× |
| P/runner-phases/510677 | 399,600 | 0.495 | 0.499 | 0.420 | 0.732 | 0.285 | 1.477× |
| P/runner-phases/849127 | 399,600 | 0.498 | 0.502 | 0.424 | 0.736 | 0.286 | 1.481× |
| Q/weekday-digits/510677 | 326,720 | 0.688 | 0.195 | 0.593 | 0.239 | 0.034 | 5.652× |
| Q/weekday-digits/849127 | 326,720 | 0.718 | 0.195 | 0.612 | 0.239 | 0.036 | 5.364× |
| Q/world-clocks/510677 | 144,300 | 0.261 | 0.267 | 0.247 | 0.386 | 0.130 | 1.899× |
| Q/world-clocks/849127 | 144,300 | 0.261 | 0.277 | 0.246 | 0.389 | 0.131 | 1.885× |
| R/layer-switches/510677 | 547,440 | 1.055 | 0.827 | 0.919 | 0.909 | 0.057 | 14.524× |
| R/layer-switches/849127 | 547,440 | 1.058 | 0.770 | 0.919 | 0.847 | 0.056 | 13.796× |
| S/hex-grid-progress/510677 | 40,546 | 0.070 | 0.069 | 0.063 | 0.074 | 0.020 | 3.236× |
| S/hex-grid-progress/849127 | 40,546 | 0.070 | 0.069 | 0.064 | 0.074 | 0.020 | 3.200× |
| S/prefix-flip-stack/510677 | 73,482 | 0.233 | 0.235 | 0.199 | 0.291 | 0.028 | 7.184× |
| S/prefix-flip-stack/849127 | 72,820 | 0.231 | 0.233 | 0.197 | 0.293 | 0.030 | 6.643× |

### ujson on development streams

| Stream | Bytes | Zip | Same | Rows | Changes | Combined | Best / Combined |
|---|---:|---:|---:|---:|---:|---:|---:|
| I/input-status/392699 | 471,795 | 2.491 | 1.847 | 2.343 | 1.865 | 0.048 | 38.472× |
| I/input-status/665953 | 470,724 | 2.464 | 1.974 | 2.339 | 1.950 | 0.047 | 41.806× |
| I/meter-levels/392699 | 298,424 | 2.008 | 2.001 | 1.903 | 2.231 | 0.184 | 10.335× |
| I/meter-levels/665953 | 298,488 | 1.961 | 1.987 | 1.920 | 2.196 | 0.182 | 10.528× |
| J/j-replenishment/392699 | 818,883 | 3.947 | 3.307 | 3.821 | 3.443 | 0.101 | 32.637× |
| J/j-replenishment/665953 | 819,839 | 3.981 | 3.316 | 3.840 | 3.428 | 0.102 | 32.574× |
| J/j-supplier-bids/392699 | 30,140 | 0.284 | 0.288 | 0.272 | 0.313 | 0.030 | 9.111× |
| J/j-supplier-bids/665953 | 30,156 | 0.283 | 0.290 | 0.274 | 0.313 | 0.029 | 9.339× |
| K/dock-wall/392699 | 742,932 | 3.690 | 2.687 | 3.540 | 2.734 | 0.066 | 40.467× |
| K/dock-wall/665953 | 738,135 | 3.685 | 2.647 | 3.573 | 2.660 | 0.065 | 40.420× |
| K/route-carousel/392699 | 42,973 | 0.291 | 0.299 | 0.279 | 0.312 | 0.054 | 5.165× |
| K/route-carousel/665953 | 42,628 | 0.296 | 0.294 | 0.277 | 0.317 | 0.049 | 5.642× |
| L/comment-controls/392699 | 882,065 | 2.707 | 2.481 | 2.593 | 2.557 | 0.241 | 10.302× |
| L/comment-controls/665953 | 884,423 | 2.669 | 2.444 | 2.595 | 2.527 | 0.241 | 10.133× |
| L/replacement-preview/392699 | 427,742 | 1.068 | 1.073 | 1.048 | 1.134 | 0.836 | 1.253× |
| L/replacement-preview/665953 | 427,702 | 1.067 | 1.072 | 1.038 | 1.131 | 0.833 | 1.247× |
| M/difference-spectrum/392699 | 394,497 | 2.996 | 3.007 | 2.824 | 3.307 | 0.276 | 10.213× |
| M/difference-spectrum/665953 | 394,557 | 2.964 | 2.948 | 2.827 | 3.291 | 0.269 | 10.508× |
| M/plate-temperature/392699 | 484,429 | 2.603 | 2.071 | 2.579 | 2.024 | 0.053 | 37.906× |
| M/plate-temperature/665953 | 484,798 | 2.666 | 2.133 | 2.592 | 2.058 | 0.059 | 34.656× |
| N/editor-findings/392699 | 1,035,847 | 2.941 | 2.504 | 2.870 | 2.547 | 0.283 | 8.844× |
| N/editor-findings/665953 | 1,034,182 | 2.964 | 2.727 | 2.888 | 2.779 | 0.334 | 8.154× |
| N/terminal-review/392699 | 105,609 | 0.343 | 0.341 | 0.328 | 0.336 | 0.033 | 9.989× |
| N/terminal-review/665953 | 105,574 | 0.322 | 0.326 | 0.310 | 0.332 | 0.032 | 9.727× |
| O/batch-status/392699 | 28,623 | 0.255 | 0.252 | 0.239 | 0.280 | 0.016 | 14.951× |
| O/batch-status/665953 | 30,309 | 0.260 | 0.264 | 0.255 | 0.288 | 0.015 | 16.638× |
| O/shard-queue/392699 | 819,315 | 3.382 | 3.395 | 3.274 | 3.514 | 0.166 | 19.684× |
| O/shard-queue/665953 | 802,727 | 3.299 | 3.331 | 3.199 | 3.422 | 0.152 | 21.075× |
| P/quiz-ranked-board/392699 | 634,410 | 3.710 | 3.706 | 3.586 | 4.124 | 0.662 | 5.418× |
| P/quiz-ranked-board/665953 | 633,726 | 3.743 | 3.781 | 3.592 | 4.157 | 0.675 | 5.319× |
| P/quiz-seat-updates/392699 | 589,112 | 3.528 | 2.571 | 3.398 | 2.673 | 0.057 | 44.925× |
| P/quiz-seat-updates/665953 | 588,320 | 3.506 | 2.460 | 3.339 | 2.524 | 0.055 | 44.372× |
| Q/branch-dashboard/392699 | 448,238 | 1.859 | 0.929 | 1.826 | 0.983 | 0.041 | 22.400× |
| Q/branch-dashboard/665953 | 448,574 | 1.862 | 0.926 | 1.824 | 0.999 | 0.041 | 22.581× |
| Q/edge-scrapes/392699 | 852,698 | 3.666 | 3.645 | 3.545 | 4.134 | 0.311 | 11.407× |
| Q/edge-scrapes/665953 | 852,707 | 3.629 | 3.634 | 3.536 | 4.139 | 0.308 | 11.499× |
| R/packing-bays/392699 | 716,149 | 3.785 | 3.266 | 3.637 | 3.404 | 0.090 | 36.418× |
| R/packing-bays/665953 | 714,589 | 3.805 | 3.203 | 3.655 | 3.383 | 0.084 | 38.247× |
| R/packing-scans/392699 | 36,321 | 0.352 | 0.357 | 0.339 | 0.392 | 0.058 | 5.840× |
| R/packing-scans/665953 | 35,993 | 0.350 | 0.360 | 0.336 | 0.392 | 0.056 | 6.014× |
| S/cluster-handover/392699 | 1,010,191 | 3.991 | 2.465 | 3.909 | 2.451 | 0.118 | 20.743× |
| S/cluster-handover/665953 | 1,010,230 | 4.228 | 2.672 | 4.020 | 2.616 | 0.140 | 18.659× |
| S/replica-rebalance/392699 | 806,624 | 3.251 | 3.229 | 3.061 | 3.453 | 0.198 | 15.477× |
| S/replica-rebalance/665953 | 806,624 | 3.151 | 3.161 | 2.963 | 3.343 | 0.187 | 15.860× |

### ujson on test streams

| Stream | Bytes | Zip | Same | Rows | Changes | Combined | Best / Combined |
|---|---:|---:|---:|---:|---:|---:|---:|
| I/rolling-consumption/510677 | 442,560 | 3.209 | 3.197 | 3.032 | 3.669 | 0.185 | 16.345× |
| I/rolling-consumption/849127 | 442,560 | 3.185 | 3.206 | 3.023 | 3.643 | 0.181 | 16.694× |
| I/tariff-ledger/510677 | 454,087 | 2.391 | 2.432 | 2.290 | 2.474 | 0.073 | 31.339× |
| I/tariff-ledger/849127 | 454,941 | 2.400 | 2.389 | 2.295 | 2.477 | 0.074 | 30.937× |
| J/j-edition-previews/510677 | 59,742 | 0.309 | 0.316 | 0.298 | 0.337 | 0.105 | 2.831× |
| J/j-edition-previews/849127 | 62,498 | 0.318 | 0.326 | 0.308 | 0.342 | 0.108 | 2.845× |
| J/j-loan-counts/510677 | 403,440 | 3.332 | 2.949 | 3.190 | 3.051 | 0.093 | 31.777× |
| J/j-loan-counts/849127 | 403,440 | 3.319 | 2.921 | 3.182 | 3.084 | 0.096 | 30.476× |
| K/fan-pulses/510677 | 442,752 | 2.384 | 2.382 | 2.277 | 2.650 | 0.138 | 16.558× |
| K/fan-pulses/849127 | 442,752 | 2.421 | 2.406 | 2.269 | 2.678 | 0.139 | 16.350× |
| K/zone-modes/510677 | 622,440 | 3.249 | 1.704 | 3.082 | 1.693 | 0.048 | 35.620× |
| K/zone-modes/849127 | 622,440 | 3.257 | 1.596 | 3.083 | 1.583 | 0.048 | 33.171× |
| L/catalogue-build-phases/510677 | 394,200 | 2.575 | 2.589 | 2.468 | 2.899 | 0.368 | 6.697× |
| L/catalogue-build-phases/849127 | 394,200 | 2.467 | 2.476 | 2.328 | 2.753 | 0.351 | 6.627× |
| L/placeholder-review/510677 | 566,148 | 1.292 | 1.147 | 1.273 | 1.161 | 0.124 | 9.272× |
| L/placeholder-review/849127 | 624,263 | 1.405 | 1.241 | 1.434 | 1.293 | 0.134 | 9.264× |
| M/drum-triggers/510677 | 11,840 | 0.223 | 0.230 | 0.215 | 0.240 | 0.009 | 24.969× |
| M/drum-triggers/849127 | 11,840 | 0.224 | 0.230 | 0.216 | 0.239 | 0.009 | 24.298× |
| M/filter-motion/510677 | 15,917 | 0.273 | 0.280 | 0.264 | 0.298 | 0.020 | 13.093× |
| M/filter-motion/849127 | 15,960 | 0.274 | 0.280 | 0.264 | 0.301 | 0.018 | 14.384× |
| N/concourse-notices/510677 | 173,597 | 0.521 | 0.521 | 0.496 | 0.549 | 0.252 | 1.971× |
| N/concourse-notices/849127 | 173,955 | 0.517 | 0.521 | 0.501 | 0.555 | 0.251 | 1.995× |
| N/shuttle-sign/510677 | 37,023 | 0.271 | 0.276 | 0.262 | 0.297 | 0.033 | 7.832× |
| N/shuttle-sign/849127 | 37,020 | 0.271 | 0.278 | 0.263 | 0.296 | 0.033 | 7.941× |
| O/club-standings/510677 | 345,900 | 1.759 | 1.761 | 1.691 | 1.857 | 0.139 | 12.173× |
| O/club-standings/849127 | 345,910 | 1.769 | 1.764 | 1.697 | 1.854 | 0.139 | 12.219× |
| O/deal-board/510677 | 27,744 | 0.205 | 0.206 | 0.197 | 0.231 | 0.014 | 14.201× |
| O/deal-board/849127 | 27,744 | 0.205 | 0.207 | 0.197 | 0.231 | 0.014 | 14.343× |
| P/localized-tests/510677 | 1,562,338 | 4.605 | 3.875 | 4.494 | 3.869 | 0.108 | 35.964× |
| P/localized-tests/849127 | 1,645,294 | 4.914 | 3.936 | 4.791 | 3.927 | 0.108 | 36.249× |
| P/runner-phases/510677 | 399,600 | 1.927 | 1.935 | 1.826 | 2.158 | 0.287 | 6.360× |
| P/runner-phases/849127 | 399,600 | 1.940 | 1.944 | 1.855 | 2.165 | 0.287 | 6.457× |
| Q/weekday-digits/510677 | 326,720 | 2.315 | 0.600 | 2.178 | 0.638 | 0.035 | 17.212× |
| Q/weekday-digits/849127 | 326,720 | 2.320 | 0.602 | 2.183 | 0.638 | 0.035 | 17.372× |
| Q/world-clocks/510677 | 144,300 | 0.799 | 0.802 | 0.761 | 0.912 | 0.129 | 5.903× |
| Q/world-clocks/849127 | 144,300 | 0.797 | 0.801 | 0.761 | 0.907 | 0.129 | 5.924× |
| R/layer-switches/510677 | 547,440 | 3.432 | 2.635 | 3.246 | 2.703 | 0.056 | 47.262× |
| R/layer-switches/849127 | 547,440 | 3.498 | 2.442 | 3.270 | 2.501 | 0.057 | 42.741× |
| R/path-rotation/510677 | 828,223 | 3.867 | 3.888 | 3.714 | 4.148 | 0.470 | 7.907× |
| R/path-rotation/849127 | 828,226 | 3.839 | 3.851 | 3.723 | 4.155 | 0.463 | 8.037× |
| S/hex-grid-progress/510677 | 40,546 | 0.236 | 0.207 | 0.228 | 0.211 | 0.020 | 10.523× |
| S/hex-grid-progress/849127 | 40,546 | 0.238 | 0.207 | 0.227 | 0.212 | 0.020 | 10.368× |
| S/prefix-flip-stack/510677 | 73,482 | 0.794 | 0.797 | 0.764 | 0.854 | 0.028 | 27.594× |
| S/prefix-flip-stack/849127 | 72,820 | 0.785 | 0.796 | 0.753 | 0.849 | 0.030 | 25.269× |
