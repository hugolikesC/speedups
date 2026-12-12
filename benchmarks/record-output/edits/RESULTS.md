# Returning every byte after an edit notification

The [development rule](PLAN.md) selected [C](CHOICE.md). These cases were already used in the versioned comparison. The caller supplies all changes and removals, including a full first update. Values need no version identifiers. Direct sorts and rebuilds, Layout attempts to reuse the name order, and Assign issues fresh IDs on changed names and uses SnapshotEncoder. Assign copies changed containers, while Direct and Layout borrow already stable inputs. The candidates also have to handle [caller mutation](G/README.md).

## Sums of per-stream medians in milliseconds

Base uses the quicker of Direct and Layout separately per stream. Diff is a separate measurement of deriving edits from full version tables. It is excluded from all other clocks and does not apply to raw values without IDs. Each method includes fresh setup, applying all edits, all full replies and releasing the encoder. Each median uses eight balanced rounds after one excluded warm pass.

| Split and CPython | Direct | Layout | Assign | B | C | D | E | F | Base | Diff |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [development 3.13.18](development.json) | 14.084 | 13.090 | 13.521 | 6.438 | 6.207 | 7.927 | 8.688 | 6.837 | 13.088 | 1.765 |
| [test 3.13.18](test-313.json) | 35.235 | 33.332 | 37.625 | 15.269 | 14.905 | 17.573 | 17.552 | 16.321 | 33.321 | 3.557 |
| [test 3.15.3](test-315.json) | 25.849 | 24.106 | 33.537 | 11.851 | 11.556 | 13.972 | 14.013 | 12.856 | 24.080 | 3.655 |

A ratio above 1 favors C. Best fixed picks one method in hindsight from B to F. Best count includes ties for the lowest candidate median.

| Split and CPython | Base / C | Wins | Losses or ties | Assign / C | Best fixed | Best count for C |
|---|---:|---:|---:|---:|---:|---:|
| [development 3.13.18](development.json) | 2.109× | 6 | 4 | 2.178× | C | 2 |
| [test 3.13.18](test-313.json) | 2.235× | 18 | 6 | 2.524× | C | 10 |
| [test 3.15.3](test-315.json) | 2.084× | 18 | 6 | 2.902× | C | 9 |

## Development 3.13.18

| Stream | Writes | Removals | Diff | Direct | Layout | Assign | B | C | D | E | F | Base / C |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| I/badminton-courts/650287 | 80 | 0 | 0.052 | 0.412 | 0.377 | 0.225 | 0.101 | 0.112 | 0.143 | 0.109 | 0.093 | 3.357× |
| I/race-standings/650287 | 2400 | 0 | 0.220 | 1.314 | 1.317 | 2.944 | 1.511 | 1.381 | 1.406 | 2.106 | 1.349 | 0.952× |
| J/j-cash-transfers/650287 | 156 | 1 | 0.133 | 1.480 | 1.408 | 0.581 | 0.271 | 0.303 | 0.340 | 0.275 | 0.254 | 4.655× |
| J/j-daily-close/650287 | 4182 | 0 | 0.404 | 0.998 | 0.803 | 1.707 | 0.730 | 1.012 | 1.771 | 1.582 | 1.320 | 0.794× |
| K/job-queue-turnover/650287 | 2111 | 0 | 0.218 | 0.680 | 0.534 | 1.633 | 0.757 | 0.641 | 1.048 | 1.110 | 1.018 | 0.833× |
| K/worker-pool-rollout/650287 | 216 | 72 | 0.149 | 2.504 | 2.427 | 1.193 | 0.393 | 0.414 | 0.558 | 0.386 | 0.424 | 5.860× |
| L/guide-search-snippets/650287 | 1145 | 224 | 0.127 | 1.020 | 0.994 | 2.387 | 1.282 | 1.034 | 1.212 | 1.423 | 1.070 | 0.962× |
| L/multilingual-cafe-titles/650287 | 251 | 0 | 0.245 | 1.242 | 0.960 | 0.296 | 0.198 | 0.210 | 0.290 | 0.159 | 0.210 | 4.577× |
| M/m-station-displays/650287 | 1396 | 4 | 0.143 | 0.805 | 0.707 | 1.525 | 0.778 | 0.672 | 0.729 | 1.133 | 0.660 | 1.052× |
| M/m-timetable-edits/650287 | 97 | 32 | 0.073 | 3.629 | 3.563 | 1.031 | 0.416 | 0.430 | 0.430 | 0.407 | 0.438 | 8.294× |

## Test 3.13.18

| Stream | Writes | Removals | Diff | Direct | Layout | Assign | B | C | D | E | F | Base / C |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| N/n-paper-facets/412937 | 1233 | 0 | 0.170 | 0.626 | 0.549 | 1.326 | 0.652 | 0.630 | 0.876 | 0.870 | 0.813 | 0.871× |
| N/n-paper-facets/710239 | 1244 | 0 | 0.178 | 0.658 | 0.571 | 1.388 | 0.698 | 0.681 | 0.929 | 0.946 | 0.862 | 0.838× |
| N/n-swatch-matches/412937 | 166 | 12 | 0.087 | 1.592 | 1.542 | 0.862 | 0.317 | 0.338 | 0.368 | 0.327 | 0.331 | 4.566× |
| N/n-swatch-matches/710239 | 179 | 12 | 0.094 | 1.651 | 1.566 | 0.929 | 0.345 | 0.363 | 0.416 | 0.350 | 0.360 | 4.312× |
| O/o-bin-balances/412937 | 1157 | 0 | 0.187 | 0.847 | 0.728 | 1.654 | 0.703 | 0.607 | 0.851 | 0.844 | 0.803 | 1.201× |
| O/o-bin-balances/710239 | 1121 | 0 | 0.188 | 0.853 | 0.737 | 1.715 | 0.683 | 0.587 | 0.846 | 0.822 | 0.794 | 1.255× |
| O/o-shop-assortments/412937 | 157 | 5 | 0.216 | 2.463 | 2.254 | 0.606 | 0.249 | 0.294 | 0.281 | 0.241 | 0.244 | 7.655× |
| O/o-shop-assortments/710239 | 157 | 5 | 0.212 | 2.422 | 2.234 | 0.595 | 0.241 | 0.290 | 0.277 | 0.237 | 0.241 | 7.711× |
| P/build-graph-edits/412937 | 57 | 2 | 0.062 | 0.501 | 0.488 | 0.204 | 0.090 | 0.102 | 0.104 | 0.084 | 0.087 | 4.782× |
| P/build-graph-edits/710239 | 57 | 2 | 0.070 | 0.557 | 0.533 | 0.226 | 0.102 | 0.117 | 0.118 | 0.097 | 0.101 | 4.539× |
| P/build-matrix-results/412937 | 599 | 0 | 0.087 | 1.104 | 1.086 | 2.323 | 0.783 | 0.812 | 0.973 | 0.919 | 0.874 | 1.338× |
| P/build-matrix-results/710239 | 597 | 0 | 0.095 | 1.221 | 1.172 | 2.515 | 0.880 | 0.908 | 1.065 | 1.007 | 0.975 | 1.291× |
| Q/handbook-moves/412937 | 338 | 224 | 0.133 | 1.005 | 0.955 | 0.998 | 0.477 | 0.345 | 0.446 | 0.361 | 0.340 | 2.768× |
| Q/handbook-moves/710239 | 338 | 224 | 0.139 | 1.028 | 0.986 | 1.036 | 0.497 | 0.357 | 0.464 | 0.373 | 0.351 | 2.766× |
| Q/manuscript-edits/412937 | 112 | 3 | 0.092 | 1.098 | 1.101 | 0.473 | 0.173 | 0.210 | 0.209 | 0.173 | 0.168 | 5.221× |
| Q/manuscript-edits/710239 | 144 | 3 | 0.097 | 1.105 | 1.113 | 0.576 | 0.212 | 0.249 | 0.262 | 0.214 | 0.215 | 4.439× |
| R/r-fan-vibration/412937 | 1524 | 4 | 0.156 | 1.311 | 1.264 | 3.264 | 1.346 | 1.285 | 1.410 | 1.738 | 1.301 | 0.984× |
| R/r-fan-vibration/710239 | 1524 | 4 | 0.155 | 1.338 | 1.261 | 3.230 | 1.362 | 1.298 | 1.416 | 1.782 | 1.311 | 0.972× |
| R/r-sensor-status/412937 | 215 | 0 | 0.199 | 2.310 | 2.179 | 0.597 | 0.270 | 0.259 | 0.362 | 0.272 | 0.281 | 8.404× |
| R/r-sensor-status/710239 | 215 | 0 | 0.201 | 2.298 | 2.173 | 0.594 | 0.272 | 0.261 | 0.363 | 0.272 | 0.284 | 8.324× |
| S/catalog-validation-upgrade/412937 | 1476 | 10 | 0.194 | 1.949 | 1.896 | 4.500 | 1.905 | 1.927 | 2.116 | 2.209 | 2.202 | 0.984× |
| S/catalog-validation-upgrade/710239 | 1476 | 10 | 0.193 | 1.972 | 1.904 | 4.502 | 1.942 | 1.915 | 2.154 | 2.231 | 2.187 | 0.994× |
| S/pickup-policy-defaults/412937 | 472 | 0 | 0.178 | 2.634 | 2.513 | 1.752 | 0.536 | 0.531 | 0.625 | 0.588 | 0.592 | 4.728× |
| S/pickup-policy-defaults/710239 | 472 | 0 | 0.174 | 2.693 | 2.524 | 1.759 | 0.534 | 0.537 | 0.640 | 0.595 | 0.604 | 4.699× |

## Test 3.15.3

| Stream | Writes | Removals | Diff | Direct | Layout | Assign | B | C | D | E | F | Base / C |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| N/n-paper-facets/412937 | 1233 | 0 | 0.173 | 0.509 | 0.429 | 1.183 | 0.543 | 0.527 | 0.749 | 0.752 | 0.710 | 0.814× |
| N/n-paper-facets/710239 | 1244 | 0 | 0.178 | 0.518 | 0.447 | 1.208 | 0.562 | 0.562 | 0.772 | 0.777 | 0.724 | 0.795× |
| N/n-swatch-matches/412937 | 166 | 12 | 0.089 | 1.192 | 1.130 | 0.815 | 0.260 | 0.283 | 0.309 | 0.270 | 0.273 | 3.997× |
| N/n-swatch-matches/710239 | 179 | 12 | 0.090 | 1.207 | 1.134 | 0.875 | 0.275 | 0.287 | 0.335 | 0.280 | 0.289 | 3.944× |
| O/o-bin-balances/412937 | 1157 | 0 | 0.199 | 0.644 | 0.531 | 1.511 | 0.585 | 0.483 | 0.716 | 0.709 | 0.681 | 1.100× |
| O/o-bin-balances/710239 | 1121 | 0 | 0.202 | 0.644 | 0.538 | 1.659 | 0.569 | 0.478 | 0.704 | 0.682 | 0.665 | 1.126× |
| O/o-shop-assortments/412937 | 157 | 5 | 0.225 | 1.848 | 1.715 | 0.590 | 0.203 | 0.261 | 0.246 | 0.208 | 0.211 | 6.566× |
| O/o-shop-assortments/710239 | 157 | 5 | 0.213 | 1.809 | 1.625 | 0.577 | 0.200 | 0.253 | 0.235 | 0.201 | 0.206 | 6.411× |
| P/build-graph-edits/412937 | 57 | 2 | 0.064 | 0.371 | 0.352 | 0.198 | 0.078 | 0.090 | 0.092 | 0.072 | 0.073 | 3.902× |
| P/build-graph-edits/710239 | 57 | 2 | 0.067 | 0.388 | 0.376 | 0.212 | 0.080 | 0.097 | 0.099 | 0.075 | 0.079 | 3.894× |
| P/build-matrix-results/412937 | 599 | 0 | 0.091 | 0.798 | 0.774 | 2.021 | 0.602 | 0.621 | 0.768 | 0.720 | 0.690 | 1.247× |
| P/build-matrix-results/710239 | 597 | 0 | 0.093 | 0.795 | 0.780 | 2.049 | 0.609 | 0.631 | 0.797 | 0.722 | 0.717 | 1.236× |
| Q/handbook-moves/412937 | 338 | 224 | 0.138 | 0.799 | 0.744 | 0.975 | 0.422 | 0.312 | 0.400 | 0.320 | 0.300 | 2.382× |
| Q/handbook-moves/710239 | 338 | 224 | 0.140 | 0.803 | 0.749 | 0.976 | 0.421 | 0.313 | 0.407 | 0.323 | 0.300 | 2.393× |
| Q/manuscript-edits/412937 | 112 | 3 | 0.092 | 0.844 | 0.853 | 0.451 | 0.147 | 0.187 | 0.179 | 0.150 | 0.144 | 4.512× |
| Q/manuscript-edits/710239 | 144 | 3 | 0.094 | 0.843 | 0.861 | 0.561 | 0.181 | 0.219 | 0.226 | 0.181 | 0.180 | 3.859× |
| R/r-fan-vibration/412937 | 1524 | 4 | 0.170 | 0.938 | 0.869 | 2.848 | 0.973 | 0.901 | 1.016 | 1.331 | 0.907 | 0.965× |
| R/r-fan-vibration/710239 | 1524 | 4 | 0.168 | 0.948 | 0.869 | 2.822 | 0.986 | 0.917 | 1.020 | 1.348 | 0.911 | 0.948× |
| R/r-sensor-status/412937 | 215 | 0 | 0.197 | 1.644 | 1.526 | 0.570 | 0.219 | 0.214 | 0.308 | 0.226 | 0.236 | 7.139× |
| R/r-sensor-status/710239 | 215 | 0 | 0.196 | 1.656 | 1.522 | 0.565 | 0.216 | 0.210 | 0.302 | 0.221 | 0.231 | 7.234× |
| S/catalog-validation-upgrade/412937 | 1476 | 10 | 0.214 | 1.425 | 1.369 | 3.858 | 1.455 | 1.442 | 1.639 | 1.744 | 1.694 | 0.949× |
| S/catalog-validation-upgrade/710239 | 1476 | 10 | 0.217 | 1.422 | 1.375 | 3.859 | 1.454 | 1.447 | 1.654 | 1.755 | 1.691 | 0.950× |
| S/pickup-policy-defaults/412937 | 472 | 0 | 0.177 | 1.900 | 1.763 | 1.572 | 0.404 | 0.409 | 0.497 | 0.472 | 0.476 | 4.309× |
| S/pickup-policy-defaults/710239 | 472 | 0 | 0.172 | 1.901 | 1.777 | 1.581 | 0.406 | 0.412 | 0.501 | 0.474 | 0.469 | 4.316× |

The [recording script](trial.py) uses the same input and output digests as the [original streams](../RESULTS.md) before deriving the feed. To verify every reply, run this report on Python 3.10 or newer. No fresh measurements are required.
