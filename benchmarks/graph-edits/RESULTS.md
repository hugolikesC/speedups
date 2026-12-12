# Computing after edits with one fixed choice

The [development recording](development.json) selected **F**. All test runs kept this [choice](choice.json). The [plan](PLAN.md) fixes the comparison and the split. Each number below uses the median of 8 measured whole streams, excluding one warm pass. Setup of a new instance, every response and release of the instance are included. All times are ms.

## Sums of stream medians

Direct takes the faster full computation separately for each stream. Fixed picks one of A to F with hindsight for this recording. Oracle picks the best of A to F separately per stream. A ratio below 1 is a loss for the selected method.

| Split and Python | Direct | A | F | Fixed | Oracle | Direct / F | A / F |
|---|---:|---:|---:|---:|---:|---:|---:|
| [development 3.13.18](development.json) | 75.201 | 48.433 | 30.107 | F 30.107 | 28.921 | 2.498× | 1.609× |
| [test 3.13.18](test-313.json) | 165.071 | 124.702 | 92.489 | F 92.489 | 79.621 | 1.785× | 1.348× |
| [test 3.15.3](test-315.json) | 139.031 | 90.849 | 85.000 | B 82.743 | 70.902 | 1.636× | 1.069× |

## Streams won by F

Faster means strictly lower median. The last column includes ties. The same application and seed occur on multiple interpreters.

| Split and Python | Streams | Faster than direct | Faster than A | Best of A–F |
|---|---:|---:|---:|---:|
| [development 3.13.18](development.json) | 10 | 9 | 9 | 7 |
| [test 3.13.18](test-313.json) | 24 | 18 | 20 | 14 |
| [test 3.15.3](test-315.json) | 24 | 14 | 19 | 9 |

## Per-stream medians

Each stream name links to its generator and description. The timing files above contain the complete order, raw clocks and fingerprints. These comparisons share a host and application families.

### Development 3.13.18

| Case and seed | Full | Reachable | A | B | C | D | E | F | Fastest candidate | Direct / F |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [order-entry](I/README.md) 408983 | 4.871 | 3.391 | 1.545 | 0.706 | 0.639 | 0.825 | 0.804 | 0.599 | F | 5.66× |
| [promotion-planner](I/README.md) 408983 | 8.105 | 6.507 | 8.266 | 9.291 | 8.472 | 8.150 | 9.592 | 6.054 | F | 1.07× |
| [j-budget-rollover](J/README.md) 408983 | 11.238 | 7.893 | 2.918 | 0.893 | 0.927 | 1.431 | 1.491 | 0.792 | F | 9.97× |
| [j-purchase-plan](J/README.md) 408983 | 4.626 | 2.981 | 5.670 | 4.895 | 3.339 | 3.318 | 7.597 | 3.305 | F | 0.90× |
| [package-links](K/README.md) 408983 | 13.727 | 12.242 | 1.113 | 0.793 | 0.778 | 0.884 | 0.887 | 0.851 | C | 14.38× |
| [report-resources](K/README.md) 408983 | 14.596 | 12.238 | 6.354 | 6.649 | 6.425 | 6.235 | 5.476 | 6.460 | E | 1.89× |
| [service-desk-hours](L/README.md) 408983 | 12.315 | 10.178 | 1.918 | 0.638 | 0.571 | 0.841 | 0.791 | 0.566 | F | 17.98× |
| [shelf-label-preflight](L/README.md) 408983 | 7.542 | 5.550 | 6.477 | 6.217 | 6.884 | 5.010 | 6.859 | 4.072 | F | 1.36× |
| [m-hub-traffic](M/README.md) 408983 | 9.714 | 7.348 | 12.679 | 10.909 | 8.045 | 8.490 | 16.035 | 6.771 | F | 1.09× |
| [m-transfer-forecasts](M/README.md) 408983 | 8.169 | 6.873 | 1.493 | 0.518 | 0.508 | 0.734 | 0.655 | 0.638 | C | 10.77× |

### Test 3.13.18

| Case and seed | Full | Reachable | A | B | C | D | E | F | Fastest candidate | Direct / F |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [n-departure-export](N/README.md) 512447 | 12.206 | 9.886 | 7.924 | 7.055 | 7.525 | 7.035 | 7.209 | 5.043 | F | 1.96× |
| [n-departure-export](N/README.md) 809197 | 12.140 | 9.709 | 7.656 | 6.924 | 7.314 | 7.272 | 7.147 | 4.893 | F | 1.98× |
| [n-help-preview](N/README.md) 512447 | 23.242 | 20.661 | 2.859 | 0.902 | 0.915 | 1.299 | 1.207 | 0.858 | F | 24.09× |
| [n-help-preview](N/README.md) 809197 | 22.347 | 19.446 | 2.731 | 0.850 | 0.853 | 1.254 | 1.181 | 0.780 | F | 24.92× |
| [o-room-comfort](O/README.md) 512447 | 5.366 | 3.554 | 0.870 | 0.391 | 0.360 | 0.543 | 0.536 | 0.366 | C | 9.70× |
| [o-room-comfort](O/README.md) 809197 | 5.344 | 3.606 | 0.960 | 0.410 | 0.379 | 0.570 | 0.524 | 0.358 | F | 10.07× |
| [o-solar-output](O/README.md) 512447 | 8.911 | 6.173 | 10.797 | 9.269 | 16.214 | 14.306 | 14.281 | 14.048 | B | 0.44× |
| [o-solar-output](O/README.md) 809197 | 9.086 | 6.233 | 11.144 | 9.494 | 16.108 | 14.490 | 13.943 | 14.355 | B | 0.43× |
| [assembly-dispatch](P/README.md) 512447 | 6.911 | 4.809 | 1.703 | 1.882 | 1.576 | 1.756 | 2.061 | 1.887 | C | 2.55× |
| [assembly-dispatch](P/README.md) 809197 | 6.849 | 4.718 | 2.127 | 2.113 | 1.865 | 1.774 | 2.353 | 2.172 | D | 2.17× |
| [tea-replenishment](P/README.md) 512447 | 6.261 | 5.382 | 9.984 | 8.595 | 6.405 | 7.178 | 13.599 | 7.239 | C | 0.74× |
| [tea-replenishment](P/README.md) 809197 | 6.322 | 5.403 | 9.938 | 8.607 | 6.380 | 8.083 | 13.620 | 7.229 | C | 0.75× |
| [depot-balances](Q/README.md) 512447 | 9.415 | 7.528 | 0.695 | 0.637 | 0.593 | 0.924 | 0.862 | 0.551 | F | 13.66× |
| [depot-balances](Q/README.md) 809197 | 9.531 | 7.655 | 0.648 | 0.633 | 0.610 | 0.942 | 0.874 | 0.564 | F | 13.58× |
| [workshop-bundles](Q/README.md) 512447 | 4.394 | 3.154 | 5.863 | 4.902 | 3.470 | 3.577 | 7.985 | 3.849 | C | 0.82× |
| [workshop-bundles](Q/README.md) 809197 | 4.457 | 3.304 | 5.924 | 5.232 | 3.639 | 3.799 | 8.110 | 3.923 | C | 0.84× |
| [r-gate-multiplier](R/README.md) 512447 | 9.244 | 6.047 | 9.881 | 8.422 | 12.180 | 9.304 | 11.735 | 5.035 | F | 1.20× |
| [r-gate-multiplier](R/README.md) 809197 | 9.350 | 6.338 | 10.025 | 8.544 | 12.140 | 10.897 | 12.005 | 5.045 | F | 1.26× |
| [r-worker-profiles](R/README.md) 512447 | 7.823 | 5.469 | 0.982 | 0.568 | 0.575 | 0.867 | 0.884 | 0.524 | F | 10.44× |
| [r-worker-profiles](R/README.md) 809197 | 7.732 | 5.290 | 1.133 | 0.593 | 0.598 | 0.875 | 0.888 | 0.759 | B | 6.97× |
| [render-queue-allocation](S/README.md) 512447 | 5.698 | 3.897 | 1.615 | 0.636 | 0.563 | 0.774 | 0.833 | 0.552 | F | 7.06× |
| [render-queue-allocation](S/README.md) 809197 | 5.689 | 3.890 | 1.576 | 0.684 | 0.610 | 0.807 | 0.889 | 0.590 | F | 6.60× |
| [rotisserie-standings](S/README.md) 512447 | 8.589 | 6.462 | 8.860 | 7.957 | 9.935 | 8.743 | 8.996 | 5.717 | F | 1.13× |
| [rotisserie-standings](S/README.md) 809197 | 8.576 | 6.457 | 8.807 | 7.918 | 9.968 | 8.148 | 8.999 | 6.153 | F | 1.05× |

### Test 3.15.3

| Case and seed | Full | Reachable | A | B | C | D | E | F | Fastest candidate | Direct / F |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [n-departure-export](N/README.md) 512447 | 10.919 | 8.931 | 5.825 | 5.609 | 6.529 | 6.015 | 5.888 | 4.647 | F | 1.92× |
| [n-departure-export](N/README.md) 809197 | 10.916 | 8.934 | 5.823 | 5.629 | 6.403 | 6.358 | 5.922 | 4.675 | F | 1.91× |
| [n-help-preview](N/README.md) 512447 | 21.327 | 18.555 | 1.968 | 0.742 | 0.753 | 1.140 | 0.982 | 0.729 | F | 25.45× |
| [n-help-preview](N/README.md) 809197 | 21.358 | 18.794 | 2.003 | 0.750 | 0.740 | 1.143 | 0.984 | 0.722 | F | 26.04× |
| [o-room-comfort](O/README.md) 512447 | 4.468 | 2.827 | 0.643 | 0.318 | 0.300 | 0.473 | 0.403 | 0.311 | C | 9.09× |
| [o-room-comfort](O/README.md) 809197 | 4.452 | 2.816 | 0.689 | 0.326 | 0.309 | 0.484 | 0.411 | 0.319 | C | 8.84× |
| [o-solar-output](O/README.md) 512447 | 7.479 | 4.839 | 7.526 | 7.015 | 13.100 | 11.887 | 10.868 | 12.099 | B | 0.40× |
| [o-solar-output](O/README.md) 809197 | 7.491 | 4.877 | 7.544 | 7.028 | 13.228 | 12.014 | 10.914 | 12.058 | B | 0.40× |
| [assembly-dispatch](P/README.md) 512447 | 6.209 | 3.813 | 1.274 | 1.480 | 1.391 | 1.622 | 1.742 | 1.773 | A | 2.15× |
| [assembly-dispatch](P/README.md) 809197 | 6.009 | 3.560 | 1.497 | 1.609 | 1.583 | 1.545 | 1.910 | 1.972 | A | 1.81× |
| [tea-replenishment](P/README.md) 512447 | 5.263 | 3.891 | 6.922 | 6.628 | 5.392 | 5.763 | 10.741 | 6.360 | C | 0.61× |
| [tea-replenishment](P/README.md) 809197 | 5.303 | 3.916 | 6.907 | 6.677 | 5.428 | 6.493 | 10.946 | 6.423 | C | 0.61× |
| [depot-balances](Q/README.md) 512447 | 8.503 | 6.383 | 0.521 | 0.524 | 0.506 | 0.874 | 0.722 | 0.501 | F | 12.75× |
| [depot-balances](Q/README.md) 809197 | 8.486 | 6.401 | 0.490 | 0.522 | 0.498 | 0.845 | 0.714 | 0.495 | A | 12.93× |
| [workshop-bundles](Q/README.md) 512447 | 4.273 | 2.947 | 4.728 | 4.388 | 3.402 | 3.497 | 6.850 | 3.813 | C | 0.77× |
| [workshop-bundles](Q/README.md) 809197 | 4.269 | 2.943 | 4.710 | 4.391 | 3.459 | 3.474 | 6.812 | 3.819 | C | 0.77× |
| [r-gate-multiplier](R/README.md) 512447 | 8.145 | 4.398 | 7.146 | 6.953 | 10.423 | 8.423 | 10.411 | 5.300 | F | 0.83× |
| [r-gate-multiplier](R/README.md) 809197 | 8.164 | 4.389 | 7.119 | 6.916 | 10.337 | 9.692 | 10.372 | 5.315 | F | 0.83× |
| [r-worker-profiles](R/README.md) 512447 | 6.546 | 4.420 | 0.710 | 0.479 | 0.487 | 0.772 | 0.752 | 0.482 | B | 9.17× |
| [r-worker-profiles](R/README.md) 809197 | 6.485 | 4.361 | 0.813 | 0.497 | 0.511 | 0.799 | 0.772 | 0.715 | B | 6.10× |
| [render-queue-allocation](S/README.md) 512447 | 5.303 | 3.137 | 1.198 | 0.525 | 0.494 | 0.701 | 0.714 | 0.510 | C | 6.14× |
| [render-queue-allocation](S/README.md) 809197 | 5.342 | 3.138 | 1.163 | 0.567 | 0.534 | 0.726 | 0.767 | 0.548 | C | 5.73× |
| [rotisserie-standings](S/README.md) 512447 | 7.706 | 5.400 | 6.839 | 6.598 | 8.758 | 7.793 | 7.913 | 5.532 | F | 0.98× |
| [rotisserie-standings](S/README.md) 809197 | 7.662 | 5.361 | 6.789 | 6.572 | 8.798 | 7.312 | 7.878 | 5.882 | F | 0.91× |

## Primary test cases

Callback counts come from separate instrumented replays. Writes include assignments that leave the value unchanged.

| Case | Inputs | Nodes | Targets | Frames | Writes | Full calls | Reachable calls | A calls | F calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| N/n-departure-export/512447 | 261 | 692 | 33 | 73 | 457 | 50,516 | 50,516 | 22,692 | 26,451 |
| N/n-departure-export/809197 | 261 | 692 | 33 | 73 | 455 | 50,516 | 50,516 | 22,725 | 26,534 |
| N/n-help-preview/512447 | 252 | 960 | 72 | 73 | 72 | 70,080 | 70,080 | 1,350 | 1,350 |
| N/n-help-preview/809197 | 252 | 960 | 72 | 73 | 72 | 70,080 | 70,080 | 1,350 | 1,350 |
| O/o-room-comfort/512447 | 200 | 356 | 100 | 96 | 107 | 34,176 | 34,176 | 778 | 778 |
| O/o-room-comfort/809197 | 200 | 356 | 100 | 96 | 107 | 34,176 | 34,176 | 795 | 795 |
| O/o-solar-output/512447 | 120 | 582 | 78 | 96 | 11,400 | 55,872 | 55,872 | 52,662 | 52,662 |
| O/o-solar-output/809197 | 120 | 582 | 78 | 96 | 11,400 | 55,872 | 55,872 | 52,645 | 52,645 |
| P/assembly-dispatch/512447 | 347 | 602 | 82 | 96 | 103 | 57,792 | 57,792 | 5,187 | 10,897 |
| P/assembly-dispatch/809197 | 347 | 602 | 82 | 96 | 105 | 57,792 | 57,792 | 6,263 | 11,586 |
| P/tea-replenishment/512447 | 324 | 408 | 140 | 80 | 16,603 | 32,640 | 32,640 | 31,774 | 32,632 |
| P/tea-replenishment/809197 | 324 | 408 | 140 | 80 | 16,577 | 32,640 | 32,640 | 31,732 | 32,631 |
| Q/depot-balances/512447 | 444 | 576 | 144 | 112 | 125 | 64,512 | 64,512 | 1,270 | 1,270 |
| Q/depot-balances/809197 | 444 | 576 | 144 | 112 | 126 | 64,512 | 64,512 | 1,274 | 1,274 |
| Q/workshop-bundles/512447 | 108 | 336 | 120 | 80 | 5,688 | 26,880 | 26,880 | 25,858 | 26,849 |
| Q/workshop-bundles/809197 | 108 | 336 | 120 | 80 | 5,688 | 26,880 | 26,880 | 25,759 | 26,861 |
| R/r-gate-multiplier/512447 | 32 | 1,408 | 32 | 64 | 1,062 | 90,112 | 90,112 | 56,371 | 89,911 |
| R/r-gate-multiplier/809197 | 32 | 1,408 | 32 | 64 | 1,019 | 90,112 | 90,112 | 55,779 | 89,911 |
| R/r-worker-profiles/512447 | 290 | 568 | 32 | 80 | 82 | 45,440 | 45,440 | 1,172 | 1,172 |
| R/r-worker-profiles/809197 | 290 | 568 | 32 | 80 | 82 | 45,440 | 45,440 | 1,219 | 1,269 |
| S/render-queue-allocation/512447 | 108 | 422 | 122 | 97 | 104 | 40,934 | 40,934 | 1,393 | 1,393 |
| S/render-queue-allocation/809197 | 108 | 422 | 122 | 97 | 104 | 40,934 | 40,934 | 1,568 | 1,568 |
| S/rotisserie-standings/512447 | 156 | 853 | 144 | 57 | 6,876 | 48,621 | 48,621 | 39,013 | 48,076 |
| S/rotisserie-standings/809197 | 156 | 853 | 144 | 57 | 6,876 | 48,621 | 48,621 | 39,027 | 47,320 |
