# Complete JSON after edits with one fixed choice

The [development recording](development.json) selected **F**. All test runs kept this [choice](choice.json). The [plan](PLAN.md) fixes the comparison and the split. Each number below uses the median of 16 measured whole streams, excluding one warm pass. Setup of a new instance, every response and release of the instance are included. All times are ms.

## Sums of stream medians

Direct takes the faster full computation separately for each stream. Fixed picks one of A to F with hindsight for this recording. Oracle picks the best of A to F separately per stream. A ratio below 1 is a loss for the selected method.

| Split and Python | Direct | A | F | Fixed | Oracle | Direct / F | A / F |
|---|---:|---:|---:|---:|---:|---:|---:|
| [development 3.13.18](development.json) | 18.856 | 14.019 | 6.052 | F 6.052 | 5.721 | 3.116× | 2.317× |
| [test 3.13.18](test-313.json) | 48.244 | 25.471 | 15.730 | F 15.730 | 14.840 | 3.067× | 1.619× |
| [test 3.15.3](test-315.json) | 37.606 | 22.619 | 12.611 | F 12.611 | 11.828 | 2.982× | 1.794× |
| [test 3.10.22](test-310.json) | 51.418 | 25.853 | 16.929 | F 16.929 | 16.199 | 3.037× | 1.527× |

## Streams won by F

Faster means strictly lower median. The last column includes ties. The same application and seed occur on multiple interpreters.

| Split and Python | Streams | Faster than direct | Faster than A | Best of A–F |
|---|---:|---:|---:|---:|
| [development 3.13.18](development.json) | 10 | 10 | 10 | 4 |
| [test 3.13.18](test-313.json) | 24 | 24 | 24 | 11 |
| [test 3.15.3](test-315.json) | 24 | 24 | 24 | 9 |
| [test 3.10.22](test-310.json) | 24 | 24 | 24 | 16 |

## Per-stream medians

Each stream name links to its generator and description. The timing files above contain the complete order, raw clocks and fingerprints. These comparisons share a host and application families.

### Development 3.13.18

| Case and seed | Direct | Bound | A | B | C | D | E | F | Fastest candidate | Direct / F |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [badminton-courts](I/README.md) 650287 | 0.615 | 0.635 | 0.156 | 0.152 | 0.141 | 0.144 | 0.157 | 0.110 | F | 5.58× |
| [race-standings](I/README.md) 650287 | 1.678 | 1.670 | 3.027 | 1.452 | 1.385 | 1.424 | 1.846 | 1.400 | C | 1.19× |
| [j-cash-transfers](J/README.md) 650287 | 1.983 | 2.016 | 0.422 | 0.367 | 0.379 | 0.396 | 0.359 | 0.273 | F | 7.26× |
| [j-daily-close](J/README.md) 650287 | 1.333 | 1.443 | 3.443 | 0.922 | 0.861 | 0.906 | 1.015 | 0.912 | C | 1.46× |
| [job-queue-turnover](K/README.md) 650287 | 0.988 | 1.040 | 1.863 | 0.395 | 0.605 | 0.606 | 0.402 | 0.473 | B | 2.09× |
| [worker-pool-rollout](K/README.md) 650287 | 3.681 | 3.707 | 0.667 | 0.513 | 0.597 | 0.663 | 0.464 | 0.548 | E | 6.72× |
| [guide-search-snippets](L/README.md) 650287 | 1.351 | 1.389 | 1.816 | 1.084 | 1.023 | 1.023 | 1.361 | 1.058 | C | 1.28× |
| [multilingual-cafe-titles](L/README.md) 650287 | 1.554 | 1.674 | 0.495 | 0.333 | 0.377 | 0.384 | 0.304 | 0.258 | F | 6.02× |
| [m-station-displays](M/README.md) 650287 | 1.000 | 1.057 | 1.588 | 0.548 | 0.715 | 0.724 | 0.552 | 0.615 | B | 1.62× |
| [m-timetable-edits](M/README.md) 650287 | 4.681 | 4.794 | 0.543 | 0.407 | 0.517 | 0.991 | 0.410 | 0.403 | F | 11.62× |

### Test 3.13.18

| Case and seed | Direct | Bound | A | B | C | D | E | F | Fastest candidate | Direct / F |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [n-paper-facets](N/README.md) 412937 | 0.841 | 0.875 | 1.360 | 0.650 | 0.642 | 0.669 | 0.674 | 0.626 | F | 1.34× |
| [n-paper-facets](N/README.md) 710239 | 0.863 | 0.918 | 1.391 | 0.685 | 0.657 | 0.692 | 0.687 | 0.677 | C | 1.27× |
| [n-swatch-matches](N/README.md) 412937 | 2.319 | 2.407 | 0.482 | 0.391 | 0.433 | 0.468 | 0.397 | 0.391 | B | 5.93× |
| [n-swatch-matches](N/README.md) 710239 | 2.248 | 2.297 | 0.475 | 0.377 | 0.406 | 0.443 | 0.388 | 0.379 | B | 5.93× |
| [o-bin-balances](O/README.md) 412937 | 1.115 | 1.162 | 1.322 | 0.957 | 0.893 | 0.869 | 0.897 | 0.799 | F | 1.40× |
| [o-bin-balances](O/README.md) 710239 | 1.156 | 1.181 | 1.310 | 0.940 | 0.885 | 0.865 | 0.873 | 0.735 | F | 1.57× |
| [o-shop-assortments](O/README.md) 412937 | 3.200 | 3.280 | 0.554 | 0.311 | 0.452 | 0.436 | 0.301 | 0.264 | F | 12.11× |
| [o-shop-assortments](O/README.md) 710239 | 3.152 | 3.234 | 0.566 | 0.329 | 0.471 | 0.447 | 0.305 | 0.254 | F | 12.41× |
| [build-graph-edits](P/README.md) 412937 | 0.791 | 0.807 | 0.173 | 0.160 | 0.152 | 0.155 | 0.160 | 0.121 | F | 6.56× |
| [build-graph-edits](P/README.md) 710239 | 0.808 | 0.792 | 0.188 | 0.163 | 0.154 | 0.150 | 0.158 | 0.121 | F | 6.54× |
| [build-matrix-results](P/README.md) 412937 | 1.646 | 1.645 | 1.174 | 0.826 | 0.850 | 0.902 | 0.711 | 0.920 | E | 1.79× |
| [build-matrix-results](P/README.md) 710239 | 1.629 | 1.603 | 1.172 | 0.830 | 0.845 | 0.890 | 0.681 | 0.892 | E | 1.80× |
| [handbook-moves](Q/README.md) 412937 | 1.309 | 1.327 | 0.631 | 0.424 | 0.462 | 0.665 | 0.397 | 0.531 | E | 2.46× |
| [handbook-moves](Q/README.md) 710239 | 1.261 | 1.331 | 0.653 | 0.418 | 0.456 | 0.653 | 0.391 | 0.513 | E | 2.46× |
| [manuscript-edits](Q/README.md) 412937 | 1.804 | 1.806 | 0.318 | 0.270 | 0.279 | 0.304 | 0.257 | 0.243 | F | 7.43× |
| [manuscript-edits](Q/README.md) 710239 | 1.806 | 1.813 | 0.367 | 0.267 | 0.310 | 0.348 | 0.262 | 0.276 | E | 6.55× |
| [r-fan-vibration](R/README.md) 412937 | 1.835 | 1.839 | 2.345 | 1.359 | 1.329 | 1.345 | 1.574 | 1.332 | C | 1.38× |
| [r-fan-vibration](R/README.md) 710239 | 1.771 | 1.797 | 2.421 | 1.372 | 1.364 | 1.381 | 1.557 | 1.363 | F | 1.30× |
| [r-sensor-status](R/README.md) 412937 | 3.154 | 3.346 | 0.490 | 0.467 | 0.405 | 0.395 | 0.491 | 0.351 | F | 8.98× |
| [r-sensor-status](R/README.md) 710239 | 3.207 | 3.229 | 0.484 | 0.451 | 0.394 | 0.404 | 0.463 | 0.359 | F | 8.93× |
| [catalog-validation-upgrade](S/README.md) 412937 | 2.900 | 2.724 | 2.946 | 2.093 | 2.038 | 2.012 | 2.309 | 2.105 | D | 1.29× |
| [catalog-validation-upgrade](S/README.md) 710239 | 2.672 | 2.801 | 2.959 | 2.105 | 2.126 | 2.072 | 2.257 | 2.074 | D | 1.29× |
| [pickup-policy-defaults](S/README.md) 412937 | 3.472 | 3.561 | 0.844 | 0.161 | 0.639 | 0.620 | 0.174 | 0.215 | B | 16.12× |
| [pickup-policy-defaults](S/README.md) 710239 | 3.504 | 3.782 | 0.847 | 0.162 | 0.645 | 0.623 | 0.171 | 0.190 | B | 18.49× |

### Test 3.15.3

| Case and seed | Direct | Bound | A | B | C | D | E | F | Fastest candidate | Direct / F |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [n-paper-facets](N/README.md) 412937 | 0.704 | 0.741 | 1.305 | 0.575 | 0.511 | 0.567 | 0.586 | 0.521 | C | 1.35× |
| [n-paper-facets](N/README.md) 710239 | 0.720 | 0.748 | 1.327 | 0.584 | 0.503 | 0.545 | 0.586 | 0.556 | C | 1.29× |
| [n-swatch-matches](N/README.md) 412937 | 1.784 | 1.826 | 0.412 | 0.320 | 0.329 | 0.382 | 0.329 | 0.328 | B | 5.44× |
| [n-swatch-matches](N/README.md) 710239 | 1.784 | 1.824 | 0.423 | 0.322 | 0.337 | 0.386 | 0.339 | 0.333 | B | 5.36× |
| [o-bin-balances](O/README.md) 412937 | 0.924 | 0.950 | 1.283 | 0.774 | 0.697 | 0.686 | 0.786 | 0.671 | F | 1.38× |
| [o-bin-balances](O/README.md) 710239 | 0.923 | 0.962 | 1.249 | 0.742 | 0.696 | 0.700 | 0.781 | 0.670 | F | 1.38× |
| [o-shop-assortments](O/README.md) 412937 | 2.531 | 2.610 | 0.516 | 0.304 | 0.412 | 0.418 | 0.305 | 0.258 | F | 9.82× |
| [o-shop-assortments](O/README.md) 710239 | 2.479 | 2.563 | 0.521 | 0.297 | 0.413 | 0.406 | 0.300 | 0.253 | F | 9.79× |
| [build-graph-edits](P/README.md) 412937 | 0.623 | 0.630 | 0.165 | 0.154 | 0.140 | 0.138 | 0.148 | 0.110 | F | 5.66× |
| [build-graph-edits](P/README.md) 710239 | 0.643 | 0.641 | 0.166 | 0.160 | 0.140 | 0.143 | 0.151 | 0.113 | F | 5.67× |
| [build-matrix-results](P/README.md) 412937 | 1.257 | 1.276 | 1.002 | 0.617 | 0.624 | 0.671 | 0.548 | 0.675 | E | 1.86× |
| [build-matrix-results](P/README.md) 710239 | 1.246 | 1.257 | 0.987 | 0.648 | 0.639 | 0.668 | 0.543 | 0.673 | E | 1.85× |
| [handbook-moves](Q/README.md) 412937 | 1.043 | 1.099 | 0.612 | 0.371 | 0.413 | 0.573 | 0.399 | 0.521 | B | 2.00× |
| [handbook-moves](Q/README.md) 710239 | 1.027 | 1.093 | 0.617 | 0.385 | 0.413 | 0.573 | 0.397 | 0.519 | B | 1.98× |
| [manuscript-edits](Q/README.md) 412937 | 1.520 | 1.506 | 0.291 | 0.252 | 0.251 | 0.280 | 0.256 | 0.232 | F | 6.49× |
| [manuscript-edits](Q/README.md) 710239 | 1.507 | 1.495 | 0.333 | 0.254 | 0.277 | 0.324 | 0.249 | 0.252 | E | 5.94× |
| [r-fan-vibration](R/README.md) 412937 | 1.377 | 1.367 | 2.026 | 0.952 | 0.921 | 0.967 | 1.186 | 0.931 | C | 1.47× |
| [r-fan-vibration](R/README.md) 710239 | 1.359 | 1.381 | 2.048 | 0.951 | 0.919 | 0.995 | 1.189 | 0.934 | C | 1.46× |
| [r-sensor-status](R/README.md) 412937 | 2.381 | 2.459 | 0.437 | 0.435 | 0.339 | 0.365 | 0.433 | 0.318 | F | 7.50× |
| [r-sensor-status](R/README.md) 710239 | 2.408 | 2.451 | 0.440 | 0.423 | 0.338 | 0.361 | 0.438 | 0.318 | F | 7.57× |
| [catalog-validation-upgrade](S/README.md) 412937 | 2.027 | 2.072 | 2.450 | 1.531 | 1.501 | 1.489 | 1.729 | 1.505 | D | 1.35× |
| [catalog-validation-upgrade](S/README.md) 710239 | 2.035 | 2.073 | 2.482 | 1.497 | 1.478 | 1.509 | 1.728 | 1.515 | C | 1.34× |
| [pickup-policy-defaults](S/README.md) 412937 | 2.672 | 2.787 | 0.764 | 0.165 | 0.506 | 0.532 | 0.180 | 0.217 | B | 12.33× |
| [pickup-policy-defaults](S/README.md) 710239 | 2.672 | 2.776 | 0.762 | 0.159 | 0.518 | 0.525 | 0.176 | 0.189 | B | 14.15× |

### Test 3.10.22

| Case and seed | Direct | Bound | A | B | C | D | E | F | Fastest candidate | Direct / F |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [n-paper-facets](N/README.md) 412937 | 0.911 | 0.959 | 1.402 | 0.732 | 0.783 | 0.782 | 0.723 | 0.685 | F | 1.33× |
| [n-paper-facets](N/README.md) 710239 | 0.933 | 0.943 | 1.416 | 0.720 | 0.798 | 0.764 | 0.730 | 0.703 | F | 1.33× |
| [n-swatch-matches](N/README.md) 412937 | 2.525 | 2.541 | 0.502 | 0.422 | 0.489 | 0.512 | 0.417 | 0.400 | F | 6.31× |
| [n-swatch-matches](N/README.md) 710239 | 2.431 | 2.472 | 0.513 | 0.444 | 0.478 | 0.544 | 0.447 | 0.410 | F | 5.93× |
| [o-bin-balances](O/README.md) 412937 | 1.193 | 1.220 | 1.336 | 1.063 | 1.031 | 0.968 | 0.946 | 0.878 | F | 1.36× |
| [o-bin-balances](O/README.md) 710239 | 1.194 | 1.232 | 1.309 | 1.016 | 1.008 | 0.980 | 0.935 | 0.766 | F | 1.56× |
| [o-shop-assortments](O/README.md) 412937 | 3.499 | 3.605 | 0.546 | 0.296 | 0.491 | 0.466 | 0.294 | 0.249 | F | 14.03× |
| [o-shop-assortments](O/README.md) 710239 | 3.491 | 3.598 | 0.556 | 0.296 | 0.499 | 0.477 | 0.295 | 0.251 | F | 13.88× |
| [build-graph-edits](P/README.md) 412937 | 0.829 | 0.835 | 0.175 | 0.170 | 0.166 | 0.167 | 0.168 | 0.126 | F | 6.58× |
| [build-graph-edits](P/README.md) 710239 | 0.851 | 0.841 | 0.178 | 0.176 | 0.167 | 0.173 | 0.170 | 0.134 | F | 6.30× |
| [build-matrix-results](P/README.md) 412937 | 1.779 | 1.772 | 1.234 | 0.937 | 1.020 | 1.081 | 0.778 | 1.008 | E | 1.76× |
| [build-matrix-results](P/README.md) 710239 | 1.774 | 1.772 | 1.219 | 0.939 | 1.016 | 1.070 | 0.812 | 1.031 | E | 1.72× |
| [handbook-moves](Q/README.md) 412937 | 1.295 | 1.339 | 0.635 | 0.413 | 0.484 | 0.694 | 0.403 | 0.494 | E | 2.62× |
| [handbook-moves](Q/README.md) 710239 | 1.286 | 1.346 | 0.626 | 0.415 | 0.494 | 0.689 | 0.391 | 0.496 | E | 2.59× |
| [manuscript-edits](Q/README.md) 412937 | 1.957 | 1.983 | 0.319 | 0.278 | 0.311 | 0.325 | 0.274 | 0.254 | F | 7.70× |
| [manuscript-edits](Q/README.md) 710239 | 1.956 | 1.965 | 0.373 | 0.280 | 0.362 | 0.379 | 0.275 | 0.288 | E | 6.80× |
| [r-fan-vibration](R/README.md) 412937 | 1.759 | 1.779 | 2.320 | 1.387 | 1.389 | 1.399 | 1.594 | 1.387 | B | 1.27× |
| [r-fan-vibration](R/README.md) 710239 | 1.771 | 1.824 | 2.331 | 1.445 | 1.463 | 1.460 | 1.660 | 1.420 | F | 1.25× |
| [r-sensor-status](R/README.md) 412937 | 3.242 | 3.292 | 0.492 | 0.476 | 0.433 | 0.448 | 0.494 | 0.356 | F | 9.10× |
| [r-sensor-status](R/README.md) 710239 | 3.230 | 3.298 | 0.503 | 0.480 | 0.442 | 0.452 | 0.517 | 0.377 | F | 8.56× |
| [catalog-validation-upgrade](S/README.md) 412937 | 2.918 | 3.064 | 3.032 | 2.476 | 2.452 | 2.444 | 2.493 | 2.422 | F | 1.20× |
| [catalog-validation-upgrade](S/README.md) 710239 | 2.890 | 2.900 | 3.062 | 2.407 | 2.498 | 2.456 | 2.434 | 2.375 | F | 1.22× |
| [pickup-policy-defaults](S/README.md) 412937 | 3.877 | 3.922 | 0.892 | 0.171 | 0.760 | 0.720 | 0.180 | 0.224 | B | 17.31× |
| [pickup-policy-defaults](S/README.md) 710239 | 3.844 | 3.859 | 0.882 | 0.175 | 0.738 | 0.714 | 0.180 | 0.193 | B | 19.93× |

## Primary test cases

Row reuse requires the same name and version as in the preceding frame. Duplicate IDs counts names beyond the first use of each version per frame. Equal frames ignore insertion order.

| Case | Frames | Rows | Row reuse | Duplicate IDs | Equal frames | Bytes |
|---|---:|---:|---:|---:|---:|---:|
| N/n-paper-facets/412937 | 24 | 1,440 | 207 | 273 | 0 | 90,149 |
| N/n-paper-facets/710239 | 24 | 1,440 | 196 | 265 | 0 | 90,110 |
| N/n-swatch-matches/412937 | 18 | 1,188 | 1,022 | 108 | 2 | 221,403 |
| N/n-swatch-matches/710239 | 18 | 1,188 | 1,009 | 108 | 4 | 221,348 |
| O/o-bin-balances/412937 | 24 | 1,920 | 763 | 0 | 0 | 110,940 |
| O/o-bin-balances/710239 | 24 | 1,920 | 799 | 0 | 0 | 110,812 |
| O/o-shop-assortments/412937 | 21 | 2,520 | 2,363 | 2,094 | 7 | 442,983 |
| O/o-shop-assortments/710239 | 21 | 2,520 | 2,363 | 2,094 | 7 | 442,783 |
| P/build-graph-edits/412937 | 18 | 714 | 657 | 18 | 2 | 106,517 |
| P/build-graph-edits/710239 | 18 | 714 | 657 | 18 | 2 | 106,517 |
| P/build-matrix-results/412937 | 24 | 918 | 319 | 207 | 3 | 224,437 |
| P/build-matrix-results/710239 | 24 | 918 | 321 | 208 | 3 | 224,371 |
| Q/handbook-moves/412937 | 19 | 1,824 | 1,486 | 401 | 3 | 180,307 |
| Q/handbook-moves/710239 | 19 | 1,824 | 1,486 | 401 | 3 | 180,498 |
| Q/manuscript-edits/412937 | 20 | 1,326 | 1,214 | 0 | 2 | 241,478 |
| Q/manuscript-edits/710239 | 20 | 1,326 | 1,182 | 0 | 2 | 241,190 |
| R/r-fan-vibration/412937 | 24 | 1,528 | 4 | 0 | 0 | 202,718 |
| R/r-fan-vibration/710239 | 24 | 1,528 | 4 | 0 | 0 | 203,408 |
| R/r-sensor-status/412937 | 32 | 3,072 | 2,857 | 44 | 14 | 431,248 |
| R/r-sensor-status/710239 | 32 | 3,072 | 2,857 | 44 | 14 | 431,248 |
| S/catalog-validation-upgrade/412937 | 21 | 1,760 | 284 | 5 | 0 | 340,846 |
| S/catalog-validation-upgrade/710239 | 21 | 1,760 | 284 | 13 | 0 | 340,015 |
| S/pickup-policy-defaults/412937 | 24 | 3,072 | 2,600 | 2,866 | 11 | 520,208 |
| S/pickup-policy-defaults/710239 | 24 | 3,072 | 2,600 | 2,866 | 11 | 520,208 |
