# Full applications, then the same calculations with matched writers

Each time is in milliseconds. One excluded warm pass precedes eight measured rounds with balanced order. Each clock starts before constructing a new engine. Every complete reply stays alive until the full clock ends, after releasing the engine. The original and follow-up tables come from separate runs. The raw recordings are linked by interpreter in each section.

## Original application comparison

Hand uses the independent application. Reachable recomputes the graph, Sweep uses A and Ordered uses the selected F with a full, cycle-free scalar writer. Unchanged reuses identical answers. Versioned assigns versions and uses SnapshotEncoder. Fragments updates individual pieces, and Blocks updates eight-row groups. All four use F. The [primary comparison](PLAN.md) is Hand / Fragments. Some hand-written implementations include cycle checks.

| CPython | Window | Hand | Reachable | Sweep | Ordered | Unchanged | Versioned | Fragments | Blocks |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [3.13.18](py313.json) | Stream | 114.983 | 214.478 | 149.780 | 106.179 | 87.559 | 89.991 | 65.696 | 78.129 |
| [3.13.18](py313.json) | First | 1.643 | 5.454 | 5.265 | 5.497 | 5.542 | 6.149 | 5.756 | 5.920 |
| [3.15.3](py315.json) | Stream | 104.588 | 185.051 | 117.739 | 98.104 | 82.683 | 88.413 | 64.865 | 75.791 |
| [3.15.3](py315.json) | First | 1.510 | 4.569 | 4.050 | 5.146 | 5.158 | 5.824 | 5.476 | 5.567 |

A win means the method on the right took less time than the one on the left. The overall ratio divides sums of medians. Min, middle and max are across the 22 individual ratios. First is the first response, included in Stream.

| CPython | Window | Comparison | Overall | Wins | Losses | Ties | Min | Middle | Max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 3.13.18 | Stream | Hand / Fragments | 1.750× | 18 | 4 | 0 | 0.39× | 2.23× | 7.70× |
| 3.13.18 | Stream | Hand / Ordered | 1.083× | 16 | 6 | 0 | 0.36× | 1.21× | 1.73× |
| 3.13.18 | Stream | Ordered / Fragments | 1.616× | 22 | 0 | 0 | 1.06× | 1.72× | 4.65× |
| 3.13.18 | First | Hand / Fragments | 0.285× | 0 | 22 | 0 | 0.14× | 0.30× | 0.55× |
| 3.13.18 | First | Hand / Ordered | 0.299× | 0 | 22 | 0 | 0.14× | 0.31× | 0.61× |
| 3.13.18 | First | Ordered / Fragments | 0.955× | 0 | 22 | 0 | 0.91× | 0.95× | 0.99× |
| 3.15.3 | Stream | Hand / Fragments | 1.612× | 18 | 4 | 0 | 0.40× | 1.93× | 7.81× |
| 3.15.3 | Stream | Hand / Ordered | 1.066× | 16 | 6 | 0 | 0.38× | 1.23× | 1.77× |
| 3.15.3 | Stream | Ordered / Fragments | 1.512× | 22 | 0 | 0 | 1.03× | 1.54× | 4.44× |
| 3.15.3 | First | Hand / Fragments | 0.276× | 0 | 22 | 0 | 0.13× | 0.28× | 0.54× |
| 3.15.3 | First | Hand / Ordered | 0.294× | 0 | 22 | 0 | 0.13× | 0.30× | 0.63× |
| 3.15.3 | First | Ordered / Fragments | 0.940× | 0 | 22 | 0 | 0.85× | 0.93× | 0.98× |

### Whole streams on CPython 3.13.18

| App and seed | Hand | Reachable | Sweep | Ordered | Unchanged | Versioned | Fragments | Blocks | Fastest complete reply | Hand / Fragments |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [I/156749](I/README.md) | 3.639 | 7.455 | 3.156 | 2.922 | 2.112 | 1.872 | 1.259 | 1.361 | Fragments | 2.89× |
| [I/988007](I/README.md) | 3.571 | 7.316 | 2.995 | 2.594 | 1.878 | 1.644 | 1.046 | 1.136 | Fragments | 3.41× |
| [J/156749](J/README.md) | 4.822 | 5.421 | 4.629 | 3.782 | 3.388 | 4.573 | 2.300 | 3.664 | Fragments | 2.10× |
| [J/988007](J/README.md) | 4.737 | 5.243 | 4.551 | 3.676 | 3.376 | 4.611 | 2.226 | 3.561 | Fragments | 2.13× |
| [K/156749](K/README.md) | 4.571 | 7.778 | 4.459 | 3.909 | 3.150 | 3.265 | 2.473 | 2.861 | Fragments | 1.85× |
| [K/988007](K/README.md) | 4.523 | 7.626 | 3.893 | 3.273 | 2.531 | 2.336 | 1.824 | 2.035 | Fragments | 2.48× |
| [L/156749](L/README.md) | 5.873 | 16.887 | 7.668 | 6.204 | 5.851 | 6.302 | 4.905 | 5.662 | Fragments | 1.20× |
| [L/988007](L/README.md) | 5.809 | 16.703 | 7.626 | 6.180 | 5.863 | 6.242 | 4.853 | 5.619 | Fragments | 1.20× |
| [M/156749](M/README.md) | 5.625 | 8.564 | 5.450 | 4.367 | 4.266 | 4.816 | 3.097 | 3.743 | Fragments | 1.82× |
| [M/988007](M/README.md) | 5.657 | 8.573 | 5.488 | 4.398 | 4.330 | 4.881 | 3.134 | 3.691 | Fragments | 1.80× |
| [N/156749](N/README.md) | 5.686 | 9.085 | 8.986 | 4.902 | 2.714 | 2.879 | 2.449 | 2.588 | Fragments | 2.32× |
| [N/988007](N/README.md) | 5.777 | 9.045 | 8.985 | 4.903 | 2.698 | 2.838 | 2.420 | 2.524 | Fragments | 2.39× |
| [O/156749](O/README.md) | 5.146 | 7.687 | 4.160 | 3.398 | 1.784 | 1.312 | 0.850 | 1.181 | Fragments | 6.05× |
| [O/988007](O/README.md) | 5.085 | 7.693 | 3.888 | 3.348 | 1.365 | 1.101 | 0.720 | 0.918 | Fragments | 7.06× |
| [P/156749](P/README.md) | 5.909 | 16.499 | 15.227 | 9.194 | 9.055 | 9.658 | 8.261 | 9.079 | Hand | 0.72× |
| [P/988007](P/README.md) | 6.067 | 16.837 | 15.494 | 9.403 | 9.318 | 9.849 | 8.430 | 9.265 | Hand | 0.72× |
| [Q/156749](Q/README.md) | 10.346 | 13.008 | 5.945 | 5.976 | 4.770 | 1.909 | 1.343 | 1.757 | Fragments | 7.70× |
| [Q/988007](Q/README.md) | 10.295 | 12.967 | 5.922 | 6.030 | 4.691 | 1.915 | 1.359 | 1.757 | Fragments | 7.58× |
| [R/156749](R/README.md) | 2.004 | 6.242 | 11.637 | 5.508 | 5.492 | 7.269 | 5.205 | 6.446 | Hand | 0.39× |
| [R/988007](R/README.md) | 2.010 | 6.299 | 11.855 | 5.543 | 5.501 | 7.304 | 5.142 | 6.404 | Hand | 0.39× |
| [S/156749](S/README.md) | 3.905 | 8.807 | 3.866 | 3.346 | 1.708 | 1.704 | 1.206 | 1.438 | Fragments | 3.24× |
| [S/988007](S/README.md) | 3.924 | 8.745 | 3.900 | 3.325 | 1.719 | 1.709 | 1.196 | 1.439 | Fragments | 3.28× |

### Whole streams on CPython 3.15.3

| App and seed | Hand | Reachable | Sweep | Ordered | Unchanged | Versioned | Fragments | Blocks | Fastest complete reply | Hand / Fragments |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [I/156749](I/README.md) | 3.341 | 6.212 | 2.520 | 2.529 | 1.881 | 1.802 | 1.234 | 1.285 | Fragments | 2.71× |
| [I/988007](I/README.md) | 3.482 | 6.410 | 2.581 | 2.456 | 1.792 | 1.680 | 1.098 | 1.145 | Fragments | 3.17× |
| [J/156749](J/README.md) | 4.100 | 4.338 | 3.546 | 3.083 | 2.828 | 4.413 | 2.231 | 3.319 | Fragments | 1.84× |
| [J/988007](J/README.md) | 4.080 | 4.299 | 3.472 | 3.074 | 2.818 | 4.462 | 2.204 | 3.253 | Fragments | 1.85× |
| [K/156749](K/README.md) | 3.757 | 5.990 | 3.254 | 3.200 | 2.662 | 2.943 | 2.220 | 2.497 | Fragments | 1.69× |
| [K/988007](K/README.md) | 3.754 | 5.976 | 2.869 | 2.653 | 2.107 | 2.128 | 1.623 | 1.780 | Fragments | 2.31× |
| [L/156749](L/README.md) | 5.585 | 15.641 | 6.272 | 6.026 | 5.743 | 6.245 | 4.830 | 5.591 | Fragments | 1.16× |
| [L/988007](L/README.md) | 5.468 | 15.412 | 6.246 | 5.939 | 5.664 | 6.111 | 4.763 | 5.509 | Fragments | 1.15× |
| [M/156749](M/README.md) | 5.517 | 7.973 | 4.688 | 4.185 | 4.093 | 4.841 | 3.092 | 3.716 | Fragments | 1.78× |
| [M/988007](M/README.md) | 5.435 | 7.862 | 4.617 | 4.201 | 4.096 | 4.798 | 3.067 | 3.591 | Fragments | 1.77× |
| [N/156749](N/README.md) | 4.641 | 7.035 | 6.235 | 4.196 | 2.487 | 2.729 | 2.305 | 2.355 | Fragments | 2.01× |
| [N/988007](N/README.md) | 4.632 | 7.045 | 6.233 | 4.202 | 2.457 | 2.715 | 2.272 | 2.335 | Fragments | 2.04× |
| [O/156749](O/README.md) | 4.269 | 6.352 | 3.269 | 2.807 | 1.508 | 1.304 | 0.822 | 1.054 | Fragments | 5.19× |
| [O/988007](O/README.md) | 4.306 | 6.299 | 3.105 | 2.740 | 1.156 | 1.081 | 0.683 | 0.848 | Fragments | 6.30× |
| [P/156749](P/README.md) | 5.170 | 14.267 | 11.381 | 8.987 | 8.886 | 9.775 | 8.391 | 9.116 | Hand | 0.62× |
| [P/988007](P/README.md) | 5.164 | 14.170 | 11.460 | 8.988 | 8.971 | 9.822 | 8.366 | 9.059 | Hand | 0.62× |
| [Q/156749](Q/README.md) | 10.395 | 12.264 | 5.744 | 5.886 | 4.706 | 1.908 | 1.342 | 1.725 | Fragments | 7.74× |
| [Q/988007](Q/README.md) | 10.282 | 12.114 | 5.699 | 5.849 | 4.553 | 1.879 | 1.316 | 1.699 | Fragments | 7.81× |
| [R/156749](R/README.md) | 2.157 | 5.396 | 9.103 | 5.516 | 5.517 | 7.201 | 5.371 | 6.626 | Hand | 0.40× |
| [R/988007](R/README.md) | 2.089 | 5.295 | 9.036 | 5.528 | 5.547 | 7.143 | 5.223 | 6.475 | Hand | 0.40× |
| [S/156749](S/README.md) | 3.417 | 7.274 | 3.146 | 2.989 | 1.576 | 1.685 | 1.190 | 1.379 | Fragments | 2.87× |
| [S/988007](S/README.md) | 3.548 | 7.427 | 3.262 | 3.067 | 1.636 | 1.746 | 1.219 | 1.434 | Fragments | 2.91× |

## One flag in eight direct programs

The [separate cycle check](cycles/README.md) changes only the encoder flag in J to Q. The rows contain no cycles. I and S already disabled the check and R uses integer formatting. Each input has eight measured pairs.

| CPython | Original | Cycle checks off | Ratio | Wins out of 16 |
|---|---:|---:|---:|---:|
| 3.13.18 | 95.479 | 82.856 | 1.152× | 16 |
| 3.15.3 | 88.690 | 77.016 | 1.152× | 16 |

## Matched follow-up

Hand and Fast are the original and cycle-free direct applications. For the six [matched variants](matched/PLAN.md), Hand uses the hand-written calculations and Graph uses F. Raw returns complete tuples and omits JSON. Whole and Parts use identical output writers for both calculators. Each Parts writer reuses exact fragments when scalar outputs stay the same. The two Raw methods are excluded from the fastest complete reply column. All applications were known at this stage.

| CPython | Window | Hand | Fast | HandRaw | GraphRaw | HandWhole | GraphWhole | HandParts | GraphParts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [3.13.18](matched/py313.json) | Stream | 115.320 | 102.634 | 51.265 | 51.506 | 105.676 | 105.894 | 65.818 | 65.476 |
| [3.13.18](matched/py313.json) | First | 1.545 | 1.424 | 0.570 | 4.713 | 1.352 | 5.478 | 1.576 | 5.711 |
| [3.15.3](matched/py315.json) | Stream | 104.381 | 92.514 | 48.635 | 50.557 | 95.969 | 98.286 | 63.718 | 64.770 |
| [3.15.3](matched/py315.json) | First | 1.432 | 1.327 | 0.536 | 4.464 | 1.245 | 5.160 | 1.554 | 5.475 |

A win means the method on the right took less time than the one on the left. The overall ratio divides sums of medians. Min, middle and max are across the 22 individual ratios. First is the first response, included in Stream.

| CPython | Window | Comparison | Overall | Wins | Losses | Ties | Min | Middle | Max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 3.13.18 | Stream | HandRaw / GraphRaw | 0.995× | 14 | 8 | 0 | 0.39× | 1.20× | 6.41× |
| 3.13.18 | Stream | HandWhole / GraphWhole | 0.998× | 13 | 9 | 0 | 0.55× | 1.08× | 1.66× |
| 3.13.18 | Stream | HandParts / GraphParts | 1.005× | 14 | 8 | 0 | 0.51× | 1.15× | 4.09× |
| 3.13.18 | Stream | HandWhole / HandParts | 1.606× | 22 | 0 | 0 | 1.13× | 1.61× | 2.58× |
| 3.13.18 | Stream | GraphWhole / GraphParts | 1.617× | 22 | 0 | 0 | 1.06× | 1.74× | 4.60× |
| 3.13.18 | Stream | Fast / HandParts | 1.559× | 20 | 2 | 0 | 0.74× | 1.61× | 2.58× |
| 3.13.18 | Stream | Fast / GraphParts | 1.568× | 18 | 4 | 0 | 0.38× | 1.75× | 7.36× |
| 3.13.18 | First | HandRaw / GraphRaw | 0.121× | 0 | 22 | 0 | 0.07× | 0.11× | 0.31× |
| 3.13.18 | First | HandWhole / GraphWhole | 0.247× | 0 | 22 | 0 | 0.12× | 0.24× | 0.47× |
| 3.13.18 | First | HandParts / GraphParts | 0.276× | 0 | 22 | 0 | 0.12× | 0.27× | 0.49× |
| 3.13.18 | First | HandWhole / HandParts | 0.858× | 0 | 22 | 0 | 0.76× | 0.84× | 0.94× |
| 3.13.18 | First | GraphWhole / GraphParts | 0.959× | 0 | 22 | 0 | 0.90× | 0.95× | 0.99× |
| 3.13.18 | First | Fast / HandParts | 0.903× | 2 | 20 | 0 | 0.68× | 0.90× | 1.31× |
| 3.13.18 | First | Fast / GraphParts | 0.249× | 0 | 22 | 0 | 0.12× | 0.25× | 0.47× |
| 3.15.3 | Stream | HandRaw / GraphRaw | 0.962× | 13 | 9 | 0 | 0.42× | 1.21× | 7.20× |
| 3.15.3 | Stream | HandWhole / GraphWhole | 0.976× | 13 | 9 | 0 | 0.51× | 1.10× | 1.70× |
| 3.15.3 | Stream | HandParts / GraphParts | 0.984× | 13 | 9 | 0 | 0.49× | 1.17× | 4.26× |
| 3.15.3 | Stream | HandWhole / HandParts | 1.506× | 22 | 0 | 0 | 1.06× | 1.48× | 2.53× |
| 3.15.3 | Stream | GraphWhole / GraphParts | 1.517× | 22 | 0 | 0 | 1.05× | 1.54× | 4.41× |
| 3.15.3 | Stream | Fast / HandParts | 1.452× | 20 | 2 | 0 | 0.73× | 1.45× | 2.46× |
| 3.15.3 | Stream | Fast / GraphParts | 1.428× | 18 | 4 | 0 | 0.40× | 1.52× | 7.53× |
| 3.15.3 | First | HandRaw / GraphRaw | 0.120× | 0 | 22 | 0 | 0.06× | 0.11× | 0.34× |
| 3.15.3 | First | HandWhole / GraphWhole | 0.241× | 0 | 22 | 0 | 0.10× | 0.24× | 0.50× |
| 3.15.3 | First | HandParts / GraphParts | 0.284× | 0 | 22 | 0 | 0.12× | 0.28× | 0.51× |
| 3.15.3 | First | HandWhole / HandParts | 0.801× | 0 | 22 | 0 | 0.68× | 0.79× | 0.94× |
| 3.15.3 | First | GraphWhole / GraphParts | 0.943× | 0 | 22 | 0 | 0.86× | 0.93× | 0.99× |
| 3.15.3 | First | Fast / HandParts | 0.854× | 2 | 20 | 0 | 0.57× | 0.85× | 1.37× |
| 3.15.3 | First | Fast / GraphParts | 0.242× | 0 | 22 | 0 | 0.11× | 0.25× | 0.47× |

### Whole streams on CPython 3.13.18

| App and seed | Hand | Fast | HandRaw | GraphRaw | HandWhole | GraphWhole | HandParts | GraphParts | Fastest complete reply | HandParts / GraphParts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [I/156749](I/README.md) | 3.558 | 3.544 | 1.553 | 0.776 | 3.527 | 2.790 | 1.997 | 1.207 | GraphParts | 1.66× |
| [I/988007](I/README.md) | 3.752 | 3.763 | 1.649 | 0.641 | 3.767 | 2.776 | 2.114 | 1.100 | GraphParts | 1.92× |
| [J/156749](J/README.md) | 4.750 | 3.789 | 1.336 | 1.215 | 3.801 | 3.722 | 2.362 | 2.254 | GraphParts | 1.05× |
| [J/988007](J/README.md) | 4.764 | 3.793 | 1.356 | 1.218 | 3.797 | 3.649 | 2.362 | 2.244 | GraphParts | 1.05× |
| [K/156749](K/README.md) | 4.499 | 3.754 | 1.912 | 1.889 | 3.797 | 3.837 | 2.396 | 2.394 | GraphParts | 1.00× |
| [K/988007](K/README.md) | 4.492 | 3.752 | 1.897 | 1.318 | 3.766 | 3.161 | 2.328 | 1.734 | GraphParts | 1.34× |
| [L/156749](L/README.md) | 6.052 | 5.306 | 3.205 | 4.105 | 5.312 | 6.252 | 4.052 | 4.948 | HandParts | 0.82× |
| [L/988007](L/README.md) | 5.873 | 5.230 | 3.099 | 4.075 | 5.273 | 6.398 | 4.017 | 4.993 | HandParts | 0.80× |
| [M/156749](M/README.md) | 5.685 | 4.897 | 2.808 | 2.179 | 4.943 | 4.401 | 3.877 | 3.115 | GraphParts | 1.24× |
| [M/988007](M/README.md) | 5.726 | 4.985 | 2.807 | 2.169 | 5.121 | 4.365 | 3.823 | 3.070 | GraphParts | 1.25× |
| [N/156749](N/README.md) | 5.636 | 4.466 | 1.977 | 2.271 | 4.618 | 4.886 | 2.197 | 2.464 | HandParts | 0.89× |
| [N/988007](N/README.md) | 5.790 | 4.459 | 1.985 | 2.240 | 4.620 | 4.860 | 2.196 | 2.442 | HandParts | 0.90× |
| [O/156749](O/README.md) | 5.115 | 4.203 | 1.368 | 0.497 | 4.267 | 3.352 | 1.732 | 0.854 | GraphParts | 2.03× |
| [O/988007](O/README.md) | 5.162 | 4.257 | 1.372 | 0.438 | 4.262 | 3.300 | 1.650 | 0.718 | GraphParts | 2.30× |
| [P/156749](P/README.md) | 6.076 | 5.587 | 3.850 | 7.708 | 5.536 | 9.264 | 4.508 | 8.357 | HandParts | 0.54× |
| [P/988007](P/README.md) | 6.043 | 5.511 | 3.832 | 7.673 | 5.502 | 9.285 | 4.435 | 8.264 | HandParts | 0.54× |
| [Q/156749](Q/README.md) | 10.322 | 9.782 | 4.620 | 0.730 | 9.973 | 6.034 | 5.468 | 1.348 | GraphParts | 4.06× |
| [Q/988007](Q/README.md) | 10.367 | 9.823 | 4.658 | 0.726 | 9.952 | 5.983 | 5.460 | 1.334 | GraphParts | 4.09× |
| [R/156749](R/README.md) | 1.949 | 1.959 | 1.542 | 3.968 | 2.980 | 5.455 | 2.633 | 5.146 | Hand | 0.51× |
| [R/988007](R/README.md) | 1.940 | 1.952 | 1.536 | 3.948 | 2.999 | 5.432 | 2.646 | 5.090 | Hand | 0.52× |
| [S/156749](S/README.md) | 3.887 | 3.882 | 1.422 | 0.856 | 3.919 | 3.373 | 1.768 | 1.201 | GraphParts | 1.47× |
| [S/988007](S/README.md) | 3.884 | 3.939 | 1.479 | 0.865 | 3.943 | 3.321 | 1.796 | 1.202 | GraphParts | 1.49× |

### Whole streams on CPython 3.15.3

| App and seed | Hand | Fast | HandRaw | GraphRaw | HandWhole | GraphWhole | HandParts | GraphParts | Fastest complete reply | HandParts / GraphParts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [I/156749](I/README.md) | 3.328 | 3.329 | 1.618 | 0.754 | 3.376 | 2.507 | 2.123 | 1.236 | GraphParts | 1.72× |
| [I/988007](I/README.md) | 3.347 | 3.330 | 1.637 | 0.589 | 3.390 | 2.334 | 2.131 | 1.061 | GraphParts | 2.01× |
| [J/156749](J/README.md) | 4.051 | 3.164 | 1.281 | 1.153 | 3.202 | 3.062 | 2.362 | 2.201 | GraphParts | 1.07× |
| [J/988007](J/README.md) | 4.095 | 3.178 | 1.286 | 1.149 | 3.233 | 3.068 | 2.369 | 2.193 | GraphParts | 1.08× |
| [K/156749](K/README.md) | 3.791 | 3.119 | 1.710 | 1.740 | 3.141 | 3.208 | 2.157 | 2.225 | HandParts | 0.97× |
| [K/988007](K/README.md) | 3.797 | 3.099 | 1.723 | 1.219 | 3.181 | 2.671 | 2.125 | 1.631 | GraphParts | 1.30× |
| [L/156749](L/README.md) | 5.607 | 4.995 | 2.975 | 4.004 | 5.026 | 6.036 | 3.905 | 4.833 | HandParts | 0.81× |
| [L/988007](L/README.md) | 5.523 | 4.909 | 2.919 | 3.938 | 4.926 | 5.972 | 3.811 | 4.801 | HandParts | 0.79× |
| [M/156749](M/README.md) | 5.315 | 4.657 | 2.813 | 2.169 | 4.799 | 4.147 | 3.825 | 3.053 | GraphParts | 1.25× |
| [M/988007](M/README.md) | 5.466 | 4.837 | 2.808 | 2.155 | 4.929 | 4.206 | 3.971 | 3.082 | GraphParts | 1.29× |
| [N/156749](N/README.md) | 4.655 | 3.480 | 1.537 | 2.087 | 3.637 | 4.227 | 1.775 | 2.322 | HandParts | 0.76× |
| [N/988007](N/README.md) | 4.577 | 3.459 | 1.541 | 2.088 | 3.655 | 4.188 | 1.762 | 2.275 | HandParts | 0.77× |
| [O/156749](O/README.md) | 4.250 | 3.390 | 1.119 | 0.454 | 3.473 | 2.809 | 1.481 | 0.824 | GraphParts | 1.80× |
| [O/988007](O/README.md) | 4.326 | 3.446 | 1.130 | 0.407 | 3.544 | 2.767 | 1.398 | 0.696 | GraphParts | 2.01× |
| [P/156749](P/README.md) | 5.173 | 4.626 | 3.411 | 7.822 | 4.694 | 9.176 | 4.119 | 8.433 | HandParts | 0.49× |
| [P/988007](P/README.md) | 5.205 | 4.646 | 3.406 | 7.790 | 4.722 | 9.084 | 4.130 | 8.378 | HandParts | 0.49× |
| [Q/156749](Q/README.md) | 10.383 | 9.862 | 4.730 | 0.717 | 10.133 | 6.002 | 5.669 | 1.365 | GraphParts | 4.15× |
| [Q/988007](Q/README.md) | 10.452 | 9.997 | 5.096 | 0.708 | 9.940 | 5.849 | 5.658 | 1.328 | GraphParts | 4.26× |
| [R/156749](R/README.md) | 2.158 | 2.104 | 1.702 | 4.008 | 3.079 | 5.602 | 2.897 | 5.310 | Fast | 0.55× |
| [R/988007](R/README.md) | 2.089 | 2.105 | 1.640 | 3.937 | 3.024 | 5.437 | 2.799 | 5.176 | Hand | 0.54× |
| [S/156749](S/README.md) | 3.388 | 3.379 | 1.265 | 0.837 | 3.439 | 2.982 | 1.596 | 1.179 | GraphParts | 1.35× |
| [S/988007](S/README.md) | 3.406 | 3.404 | 1.289 | 0.832 | 3.426 | 2.951 | 1.654 | 1.170 | GraphParts | 1.41× |

## What each input contains

Same counts replies identical to the preceding one. Calls are instrumented separately. All F variants use the same calculator. The application defines the calculation graph and supplies complete input edits before timing. Transport, imports and preparing those edits are excluded.

| Application and seed | Nodes | Rows | Writes | Replies | Same | Bytes | Reachable calls | A calls | F calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [Live football standings](I/README.md) 156749 | 384 | 160 | 92 | 91 | 35 | 268,086 | 34,944 | 1,514 | 1,539 |
| [Live football standings](I/README.md) 988007 | 384 | 160 | 93 | 91 | 34 | 268,086 | 34,944 | 1,479 | 1,479 |
| [Cash available across 16 branches](J/README.md) 156749 | 216 | 152 | 355 | 101 | 15 | 415,541 | 21,816 | 5,176 | 5,184 |
| [Cash available across 16 branches](J/README.md) 988007 | 216 | 152 | 355 | 101 | 15 | 420,631 | 21,816 | 5,165 | 5,173 |
| [A shift board for a sign workshop](K/README.md) 156749 | 580 | 108 | 107 | 112 | 45 | 282,296 | 64,960 | 5,105 | 9,117 |
| [A shift board for a sign workshop](K/README.md) 988007 | 580 | 108 | 113 | 112 | 45 | 280,229 | 64,960 | 2,808 | 5,448 |
| [Multilingual help menu](L/README.md) 156749 | 585 | 88 | 280 | 113 | 21 | 561,517 | 66,105 | 11,278 | 13,504 |
| [Multilingual help menu](L/README.md) 988007 | 585 | 88 | 280 | 113 | 20 | 559,127 | 66,105 | 11,177 | 13,452 |
| [Morning bus bulletins](M/README.md) 156749 | 462 | 106 | 2,011 | 112 | 6 | 535,114 | 51,744 | 10,182 | 10,935 |
| [Morning bus bulletins](M/README.md) 988007 | 462 | 106 | 1,992 | 112 | 6 | 535,004 | 51,744 | 9,945 | 10,708 |
| [Environmental alarm board](N/README.md) 156749 | 401 | 161 | 6,914 | 123 | 102 | 540,897 | 49,323 | 6,586 | 6,586 |
| [Environmental alarm board](N/README.md) 988007 | 401 | 161 | 6,914 | 123 | 102 | 540,867 | 49,323 | 6,509 | 6,509 |
| [Reordering yarn by shade](O/README.md) 156749 | 442 | 138 | 168 | 112 | 64 | 579,873 | 49,504 | 1,293 | 1,293 |
| [Reordering yarn by shade](O/README.md) 988007 | 442 | 138 | 162 | 112 | 78 | 579,935 | 49,504 | 1,132 | 1,132 |
| [A day of charging across eight depots](P/README.md) 156749 | 1,624 | 96 | 6,944 | 96 | 7 | 275,841 | 155,904 | 32,426 | 38,593 |
| [A day of charging across eight depots](P/README.md) 988007 | 1,624 | 96 | 6,875 | 96 | 9 | 275,494 | 155,904 | 32,373 | 38,632 |
| [Community class notices](Q/README.md) 156749 | 400 | 96 | 94 | 95 | 22 | 1,659,526 | 38,000 | 1,188 | 1,223 |
| [Community class notices](Q/README.md) 988007 | 400 | 96 | 94 | 95 | 24 | 1,651,731 | 38,000 | 1,188 | 1,219 |
| [Flexible strip telemetry](R/README.md) 156749 | 404 | 68 | 17,136 | 120 | 0 | 291,054 | 48,480 | 48,421 | 48,480 |
| [Flexible strip telemetry](R/README.md) 988007 | 404 | 68 | 17,136 | 120 | 0 | 291,052 | 48,480 | 48,410 | 48,480 |
| [Workspace rollout report](S/README.md) 156749 | 511 | 131 | 117 | 112 | 76 | 506,366 | 57,232 | 2,004 | 2,411 |
| [Workspace rollout report](S/README.md) 988007 | 511 | 131 | 123 | 112 | 75 | 503,744 | 57,232 | 2,005 | 2,403 |

All rows come from two seeds per application on one host. The two Python versions repeat the same inputs. The paired implementations are intended to isolate work, and a full application may incur other costs.
