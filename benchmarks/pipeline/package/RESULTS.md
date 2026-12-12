# Using the public writer and graph interfaces in 11 applications

The [plan](PLAN.md) defines all eight methods. Each clock includes setup and the actual first response. Full also includes subsequent replies and releasing the engine. Every reply stays available through the end. Inputs and the calculation plan already exist. Each stream contributes its median time from eight counterbalanced rounds after one excluded warm pass. All costs are milliseconds. The inputs are familiar from the [matched comparison](../RESULTS.md).

## Sum of 22 stream medians

Direct takes the minimum of Original, Fast and Whole for each stream and window in hindsight. Fragments is the earlier research writer. Checked and Trusted use the hand-written calculator with FixedRows. Graph and GraphTrust replace the calculator with EditGraph using already indexed inputs. Only Trusted and GraphTrust skip validation of output scalars in FixedRows.

| CPython | Window | Original | Fast | Whole | Fragments | Checked | Trusted | Graph | GraphTrust | Direct |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [3.13.18](py313.json) | Full | 115.789 | 102.908 | 106.251 | 65.861 | 74.453 | 64.340 | 73.854 | 67.502 | 102.822 |
| [3.13.18](py313.json) | First | 1.569 | 1.409 | 1.351 | 1.573 | 1.791 | 1.692 | 5.989 | 5.881 | 1.332 |
| [3.15.3](py315.json) | Full | 104.371 | 92.445 | 96.181 | 63.462 | 69.797 | 62.084 | 69.719 | 64.741 | 92.445 |
| [3.15.3](py315.json) | First | 1.451 | 1.310 | 1.232 | 1.533 | 1.716 | 1.647 | 5.663 | 5.586 | 1.214 |

## Relative to the fastest direct method per stream

Overall divides the summed direct cost by the method’s summed cost. A ratio above one favors the listed method. Wins require a strictly smaller median. Min, middle and max describe individual ratios across the 22 streams.

| CPython | Window | Method | Overall | Wins | Losses or ties | Min | Middle | Max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 3.13.18 | Full | Fragments | 1.561× | 20 | 2 | 0.74× | 1.61× | 2.60× |
| 3.13.18 | Full | Checked | 1.381× | 20 | 2 | 0.68× | 1.34× | 1.91× |
| 3.13.18 | Full | Trusted | 1.598× | 20 | 2 | 0.77× | 1.70× | 2.65× |
| 3.13.18 | Full | Graph | 1.392× | 18 | 4 | 0.32× | 1.53× | 6.40× |
| 3.13.18 | Full | GraphTrust | 1.523× | 18 | 4 | 0.33× | 1.69× | 7.51× |
| 3.13.18 | First | Fragments | 0.847× | 0 | 22 | 0.67× | 0.85× | 0.92× |
| 3.13.18 | First | Checked | 0.744× | 0 | 22 | 0.55× | 0.75× | 0.87× |
| 3.13.18 | First | Trusted | 0.787× | 0 | 22 | 0.59× | 0.80× | 0.90× |
| 3.13.18 | First | Graph | 0.222× | 0 | 22 | 0.11× | 0.21× | 0.43× |
| 3.13.18 | First | GraphTrust | 0.227× | 0 | 22 | 0.11× | 0.22× | 0.44× |
| 3.15.3 | Full | Fragments | 1.457× | 20 | 2 | 0.75× | 1.45× | 2.45× |
| 3.15.3 | Full | Checked | 1.324× | 20 | 2 | 0.71× | 1.24× | 1.80× |
| 3.15.3 | Full | Trusted | 1.489× | 20 | 2 | 0.78× | 1.48× | 2.47× |
| 3.15.3 | Full | Graph | 1.326× | 18 | 4 | 0.36× | 1.42× | 6.96× |
| 3.15.3 | Full | GraphTrust | 1.428× | 18 | 4 | 0.38× | 1.56× | 7.64× |
| 3.15.3 | First | Fragments | 0.792× | 0 | 22 | 0.58× | 0.78× | 0.91× |
| 3.15.3 | First | Checked | 0.708× | 0 | 22 | 0.49× | 0.68× | 0.88× |
| 3.15.3 | First | Trusted | 0.737× | 0 | 22 | 0.52× | 0.71× | 0.88× |
| 3.15.3 | First | Graph | 0.214× | 0 | 22 | 0.10× | 0.21× | 0.46× |
| 3.15.3 | First | GraphTrust | 0.217× | 0 | 22 | 0.10× | 0.21× | 0.46× |

## Complete streams on CPython 3.13.18

| Program and seed | Original | Fast | Whole | Fragments | Checked | Trusted | Graph | GraphTrust | Direct / Checked | Direct / Trusted |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [I/156749](../I/README.md) | 3.536 | 3.543 | 3.567 | 2.015 | 2.520 | 1.958 | 1.527 | 1.178 | 1.40× | 1.81× |
| [I/988007](../I/README.md) | 3.559 | 3.542 | 3.564 | 2.022 | 2.532 | 1.959 | 1.346 | 1.007 | 1.40× | 1.81× |
| [J/156749](../J/README.md) | 4.754 | 3.784 | 3.793 | 2.367 | 2.854 | 2.237 | 2.705 | 2.177 | 1.33× | 1.69× |
| [J/988007](../J/README.md) | 4.828 | 3.810 | 3.832 | 2.365 | 2.869 | 2.241 | 2.704 | 2.154 | 1.33× | 1.70× |
| [K/156749](../K/README.md) | 4.505 | 3.763 | 3.812 | 2.431 | 2.851 | 2.355 | 2.697 | 2.312 | 1.32× | 1.60× |
| [K/988007](../K/README.md) | 4.467 | 3.723 | 3.765 | 2.314 | 2.755 | 2.256 | 2.062 | 1.707 | 1.35× | 1.65× |
| [L/156749](../L/README.md) | 5.938 | 5.312 | 5.296 | 4.013 | 4.241 | 3.941 | 5.149 | 4.870 | 1.25× | 1.34× |
| [L/988007](../L/README.md) | 5.877 | 5.228 | 5.244 | 3.989 | 4.205 | 3.917 | 5.091 | 4.829 | 1.24× | 1.33× |
| [M/156749](../M/README.md) | 5.813 | 5.026 | 5.169 | 3.887 | 4.159 | 3.796 | 3.431 | 3.150 | 1.21× | 1.32× |
| [M/988007](../M/README.md) | 6.119 | 5.318 | 5.416 | 3.976 | 4.194 | 3.841 | 3.549 | 3.222 | 1.27× | 1.38× |
| [N/156749](../N/README.md) | 5.622 | 4.446 | 4.609 | 2.194 | 2.844 | 2.179 | 2.851 | 2.748 | 1.56× | 2.04× |
| [N/988007](../N/README.md) | 5.744 | 4.447 | 4.622 | 2.203 | 2.835 | 2.200 | 2.837 | 2.747 | 1.57× | 2.02× |
| [O/156749](../O/README.md) | 5.205 | 4.265 | 4.250 | 1.716 | 2.344 | 1.693 | 1.110 | 0.838 | 1.81× | 2.51× |
| [O/988007](../O/README.md) | 5.290 | 4.382 | 4.461 | 1.686 | 2.295 | 1.654 | 0.944 | 0.732 | 1.91× | 2.65× |
| [P/156749](../P/README.md) | 5.883 | 5.418 | 5.374 | 4.403 | 4.705 | 4.340 | 8.899 | 8.593 | 1.14× | 1.24× |
| [P/988007](../P/README.md) | 5.952 | 5.401 | 5.406 | 4.393 | 4.675 | 4.315 | 8.863 | 8.446 | 1.16× | 1.25× |
| [Q/156749](../Q/README.md) | 10.449 | 9.822 | 9.998 | 5.501 | 5.720 | 5.472 | 1.536 | 1.325 | 1.72× | 1.80× |
| [Q/988007](../Q/README.md) | 10.515 | 9.958 | 10.128 | 5.497 | 5.711 | 5.451 | 1.556 | 1.326 | 1.74× | 1.83× |
| [R/156749](../R/README.md) | 1.991 | 1.996 | 3.046 | 2.657 | 2.871 | 2.520 | 6.198 | 5.957 | 0.69× | 0.79× |
| [R/988007](../R/README.md) | 1.948 | 1.945 | 3.019 | 2.643 | 2.873 | 2.519 | 6.161 | 5.821 | 0.68× | 0.77× |
| [S/156749](../S/README.md) | 3.886 | 3.884 | 3.927 | 1.764 | 2.180 | 1.728 | 1.317 | 1.187 | 1.78× | 2.25× |
| [S/988007](../S/README.md) | 3.910 | 3.895 | 3.954 | 1.822 | 2.219 | 1.768 | 1.321 | 1.177 | 1.75× | 2.20× |

## Complete streams on CPython 3.15.3

| Program and seed | Original | Fast | Whole | Fragments | Checked | Trusted | Graph | GraphTrust | Direct / Checked | Direct / Trusted |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [I/156749](../I/README.md) | 3.328 | 3.319 | 3.380 | 2.097 | 2.486 | 2.030 | 1.443 | 1.172 | 1.34× | 1.63× |
| [I/988007](../I/README.md) | 3.317 | 3.316 | 3.380 | 2.110 | 2.488 | 2.036 | 1.275 | 1.000 | 1.33× | 1.63× |
| [J/156749](../J/README.md) | 4.132 | 3.266 | 3.287 | 2.351 | 2.762 | 2.243 | 2.518 | 2.071 | 1.18× | 1.46× |
| [J/988007](../J/README.md) | 4.090 | 3.235 | 3.271 | 2.327 | 2.784 | 2.241 | 2.514 | 2.068 | 1.16× | 1.44× |
| [K/156749](../K/README.md) | 3.760 | 3.091 | 3.140 | 2.146 | 2.508 | 2.099 | 2.473 | 2.171 | 1.23× | 1.47× |
| [K/988007](../K/README.md) | 3.784 | 3.089 | 3.166 | 2.104 | 2.484 | 2.066 | 1.872 | 1.590 | 1.24× | 1.50× |
| [L/156749](../L/README.md) | 5.584 | 4.976 | 5.030 | 3.856 | 4.001 | 3.786 | 4.969 | 4.755 | 1.24× | 1.31× |
| [L/988007](../L/README.md) | 5.496 | 4.893 | 4.918 | 3.791 | 3.940 | 3.736 | 4.881 | 4.698 | 1.24× | 1.31× |
| [M/156749](../M/README.md) | 5.436 | 4.757 | 4.904 | 3.861 | 4.006 | 3.782 | 3.244 | 3.044 | 1.19× | 1.26× |
| [M/988007](../M/README.md) | 5.541 | 4.791 | 4.973 | 3.838 | 3.978 | 3.754 | 3.247 | 3.083 | 1.20× | 1.28× |
| [N/156749](../N/README.md) | 4.621 | 3.487 | 3.678 | 1.763 | 2.223 | 1.751 | 2.540 | 2.476 | 1.57× | 1.99× |
| [N/988007](../N/README.md) | 4.595 | 3.445 | 3.635 | 1.768 | 2.241 | 1.753 | 2.515 | 2.444 | 1.54× | 1.97× |
| [O/156749](../O/README.md) | 4.249 | 3.410 | 3.472 | 1.472 | 1.954 | 1.452 | 1.019 | 0.801 | 1.75× | 2.35× |
| [O/988007](../O/README.md) | 4.271 | 3.406 | 3.471 | 1.389 | 1.894 | 1.377 | 0.829 | 0.687 | 1.80× | 2.47× |
| [P/156749](../P/README.md) | 5.174 | 4.643 | 4.662 | 4.126 | 4.357 | 4.022 | 8.698 | 8.367 | 1.07× | 1.15× |
| [P/988007](../P/README.md) | 5.182 | 4.658 | 4.745 | 4.255 | 4.423 | 4.108 | 8.736 | 8.357 | 1.05× | 1.13× |
| [Q/156749](../Q/README.md) | 10.327 | 9.781 | 9.950 | 5.611 | 5.749 | 5.569 | 1.440 | 1.303 | 1.70× | 1.76× |
| [Q/988007](../Q/README.md) | 10.488 | 9.936 | 10.134 | 5.804 | 5.856 | 5.779 | 1.427 | 1.301 | 1.70× | 1.72× |
| [R/156749](../R/README.md) | 2.074 | 2.074 | 3.044 | 2.763 | 2.910 | 2.662 | 5.782 | 5.503 | 0.71× | 0.78× |
| [R/988007](../R/README.md) | 2.115 | 2.103 | 3.048 | 2.763 | 2.930 | 2.667 | 5.771 | 5.527 | 0.72× | 0.79× |
| [S/156749](../S/README.md) | 3.391 | 3.375 | 3.451 | 1.610 | 1.897 | 1.565 | 1.269 | 1.167 | 1.78× | 2.16× |
| [S/988007](../S/README.md) | 3.418 | 3.395 | 3.441 | 1.655 | 1.925 | 1.608 | 1.259 | 1.156 | 1.76× | 2.11× |

The [individual trials](compare.py) retain ordering, clocks and answer hashes. Running this report replays every program for equality, without new timings. The [checked interface](../../../docs/fixed.md) accepts a tuple of strings, integers or null values in a fixed order. Choose a fresh writer when labels change.
