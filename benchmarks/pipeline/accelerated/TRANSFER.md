# Familiar applications and recorded project dashboards

The [design](PLAN.md) uses one excluded warmup and eight balanced rounds per stream. Each cell uses a median of those rounds. Clocks include fresh writer construction and every returned byte. Full includes the initial reply, all later replies and writer release. First includes setup through the first reply. The binary is already loaded. Timings describe one host.

## Hand-written calculations and complete replies

Fast and Whole are the [matched direct controls](../matched/PLAN.md). Best takes their lower median in each cell. Checked, Trusted, Template and Native all use the hand-written calculation. Graph and GraphNative use EditGraph with checked FixedRows and the extension respectively. All timings cover construction, processing prepared input edits and returning every byte.

Each method returns 2,374 complete documents across 22 streams, totalling 11,822,011 bytes for one pass.

### Sums of per-stream medians in ms

| CPython | Clock | Fast | Whole | Checked | Trusted | Template | Native | Graph | GraphNative | Best |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [3.13.18](apps-313.json) | Full | 102.628 | 105.778 | 74.237 | 64.221 | 73.029 | 56.372 | 73.605 | 58.965 | 102.521 |
| [3.13.18](apps-313.json) | First | 1.456 | 1.364 | 1.791 | 1.682 | 1.705 | 1.347 | 5.980 | 5.523 | 1.344 |
| [3.15.3](apps-315.json) | Full | 93.781 | 97.405 | 70.519 | 62.746 | 69.479 | 54.035 | 70.477 | 56.705 | 93.715 |
| [3.15.3](apps-315.json) | First | 1.395 | 1.290 | 1.755 | 1.676 | 1.651 | 1.324 | 5.767 | 5.345 | 1.274 |

### Relative to Best

Overall divides the sum for Best by the sum for each method, except when the comparison names both methods. Ratios over one favor the listed method or the denominator. Ties count as no win. Min, middle and max use individual ratios.

| CPython | Clock | Method | Overall | Wins | No win | Min | Middle | Max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 3.13.18 | Full | Checked | 1.381× | 20 | 2 | 0.679× | 1.341× | 1.887× |
| 3.13.18 | Full | Trusted | 1.596× | 20 | 2 | 0.768× | 1.687× | 2.600× |
| 3.13.18 | Full | Template | 1.404× | 20 | 2 | 0.837× | 1.332× | 1.849× |
| 3.13.18 | Full | Native | 1.819× | 22 | 0 | 1.102× | 1.915× | 2.905× |
| 3.13.18 | Full | Graph | 1.393× | 18 | 4 | 0.320× | 1.510× | 6.460× |
| 3.13.18 | Full | GraphNative | 1.739× | 18 | 4 | 0.392× | 2.251× | 9.000× |
| 3.13.18 | Full | Graph / GraphNative | 1.248× | 22 | 0 | 1.097× | 1.330× | 1.892× |
| 3.13.18 | First | Checked | 0.751× | 0 | 22 | 0.562× | 0.741× | 0.904× |
| 3.13.18 | First | Trusted | 0.799× | 0 | 22 | 0.629× | 0.801× | 0.916× |
| 3.13.18 | First | Template | 0.788× | 0 | 22 | 0.613× | 0.782× | 0.946× |
| 3.13.18 | First | Native | 0.998× | 13 | 9 | 0.858× | 1.010× | 1.129× |
| 3.13.18 | First | Graph | 0.225× | 0 | 22 | 0.110× | 0.218× | 0.450× |
| 3.13.18 | First | GraphNative | 0.243× | 0 | 22 | 0.113× | 0.238× | 0.465× |
| 3.13.18 | First | Graph / GraphNative | 1.083× | 22 | 0 | 1.031× | 1.087× | 1.232× |
| 3.15.3 | Full | Checked | 1.329× | 20 | 2 | 0.715× | 1.259× | 1.816× |
| 3.15.3 | Full | Trusted | 1.494× | 20 | 2 | 0.761× | 1.478× | 2.518× |
| 3.15.3 | Full | Template | 1.349× | 19 | 3 | 0.884× | 1.288× | 1.759× |
| 3.15.3 | Full | Native | 1.734× | 22 | 0 | 1.168× | 1.867× | 2.889× |
| 3.15.3 | Full | Graph | 1.330× | 18 | 4 | 0.371× | 1.446× | 6.854× |
| 3.15.3 | Full | GraphNative | 1.653× | 18 | 4 | 0.448× | 2.099× | 9.293× |
| 3.15.3 | Full | Graph / GraphNative | 1.243× | 22 | 0 | 1.093× | 1.308× | 1.878× |
| 3.15.3 | First | Checked | 0.726× | 0 | 22 | 0.488× | 0.703× | 0.906× |
| 3.15.3 | First | Trusted | 0.760× | 0 | 22 | 0.521× | 0.749× | 0.950× |
| 3.15.3 | First | Template | 0.771× | 0 | 22 | 0.543× | 0.738× | 0.956× |
| 3.15.3 | First | Native | 0.962× | 5 | 17 | 0.776× | 0.970× | 1.136× |
| 3.15.3 | First | Graph | 0.221× | 0 | 22 | 0.097× | 0.228× | 0.456× |
| 3.15.3 | First | GraphNative | 0.238× | 0 | 22 | 0.101× | 0.246× | 0.499× |
| 3.15.3 | First | Graph / GraphNative | 1.079× | 22 | 0 | 1.035× | 1.087× | 1.265× |

### Outside the timing window

Build and load are individual observations in ms, recorded once per process. Load covers opening that new binary and resolving the entry point. For a one-off run compare these absolute costs with the total savings.

| CPython | Build | Load |
|---|---:|---:|
| [3.13.18](apps-313.json) | 161.973 | 27.680 |
| [3.15.3](apps-315.json) | 165.340 | 26.838 |

### Full streams on CPython 3.13.18

| Stream | Fast | Whole | Checked | Trusted | Template | Native | Graph | GraphNative | Best / Native |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [I/156749](../I/README.md) | 3.535 | 3.548 | 2.493 | 1.949 | 2.466 | 1.658 | 1.502 | 0.871 | 2.132× |
| [I/988007](../I/README.md) | 3.562 | 3.577 | 2.497 | 1.942 | 2.452 | 1.662 | 1.344 | 0.710 | 2.142× |
| [J/156749](../J/README.md) | 3.832 | 3.835 | 2.871 | 2.247 | 2.948 | 1.621 | 2.654 | 1.455 | 2.363× |
| [J/988007](../J/README.md) | 3.847 | 3.763 | 2.887 | 2.255 | 2.917 | 1.619 | 2.667 | 1.441 | 2.325× |
| [K/156749](../K/README.md) | 3.798 | 3.850 | 2.850 | 2.347 | 2.861 | 2.054 | 2.681 | 1.996 | 1.850× |
| [K/988007](../K/README.md) | 3.686 | 3.744 | 2.738 | 2.253 | 2.756 | 1.984 | 2.048 | 1.418 | 1.858× |
| [L/156749](../L/README.md) | 5.275 | 5.270 | 4.258 | 3.945 | 4.203 | 3.579 | 5.093 | 4.472 | 1.473× |
| [L/988007](../L/README.md) | 5.235 | 5.230 | 4.180 | 3.908 | 4.176 | 3.529 | 5.070 | 4.458 | 1.482× |
| [M/156749](../M/README.md) | 4.899 | 4.990 | 4.044 | 3.746 | 3.869 | 3.331 | 3.441 | 2.710 | 1.471× |
| [M/988007](../M/README.md) | 5.164 | 5.355 | 4.193 | 3.815 | 3.963 | 3.483 | 3.533 | 2.788 | 1.483× |
| [N/156749](../N/README.md) | 4.565 | 4.766 | 2.925 | 2.239 | 2.900 | 2.099 | 2.930 | 2.670 | 2.176× |
| [N/988007](../N/README.md) | 4.564 | 4.746 | 2.900 | 2.241 | 2.887 | 2.088 | 2.916 | 2.644 | 2.186× |
| [O/156749](../O/README.md) | 4.147 | 4.175 | 2.293 | 1.669 | 2.385 | 1.444 | 1.080 | 0.584 | 2.872× |
| [O/988007](../O/README.md) | 4.225 | 4.228 | 2.238 | 1.625 | 2.285 | 1.454 | 0.891 | 0.525 | 2.905× |
| [P/156749](../P/README.md) | 5.420 | 5.436 | 4.715 | 4.316 | 4.770 | 3.901 | 8.984 | 8.089 | 1.390× |
| [P/988007](../P/README.md) | 5.405 | 5.400 | 4.693 | 4.341 | 4.761 | 3.882 | 8.892 | 8.018 | 1.391× |
| [Q/156749](../Q/README.md) | 9.852 | 9.938 | 5.702 | 5.431 | 5.675 | 5.128 | 1.531 | 1.095 | 1.921× |
| [Q/988007](../Q/README.md) | 9.817 | 10.016 | 5.652 | 5.389 | 5.651 | 5.146 | 1.520 | 1.097 | 1.908× |
| [R/156749](../R/README.md) | 1.958 | 2.981 | 2.885 | 2.550 | 2.335 | 1.778 | 6.095 | 4.955 | 1.102× |
| [R/988007](../R/README.md) | 1.952 | 3.006 | 2.837 | 2.521 | 2.332 | 1.769 | 6.098 | 4.985 | 1.104× |
| [S/156749](../S/README.md) | 3.939 | 3.983 | 2.186 | 1.733 | 2.195 | 1.558 | 1.314 | 0.986 | 2.528× |
| [S/988007](../S/README.md) | 3.951 | 3.943 | 2.199 | 1.759 | 2.243 | 1.607 | 1.324 | 0.996 | 2.453× |

### Full streams on CPython 3.15.3

| Stream | Fast | Whole | Checked | Trusted | Template | Native | Graph | GraphNative | Best / Native |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [I/156749](../I/README.md) | 3.340 | 3.454 | 2.532 | 2.057 | 2.484 | 1.753 | 1.461 | 0.858 | 1.905× |
| [I/988007](../I/README.md) | 3.353 | 3.423 | 2.510 | 2.042 | 2.475 | 1.744 | 1.289 | 0.687 | 1.923× |
| [J/156749](../J/README.md) | 3.311 | 3.391 | 3.024 | 2.412 | 3.377 | 1.645 | 2.661 | 1.426 | 2.013× |
| [J/988007](../J/README.md) | 3.201 | 3.207 | 2.741 | 2.223 | 2.810 | 1.593 | 2.546 | 1.380 | 2.010× |
| [K/156749](../K/README.md) | 3.098 | 3.166 | 2.511 | 2.106 | 2.517 | 1.779 | 2.489 | 1.842 | 1.741× |
| [K/988007](../K/README.md) | 3.098 | 3.171 | 2.502 | 2.087 | 2.530 | 1.808 | 1.899 | 1.299 | 1.714× |
| [L/156749](../L/README.md) | 5.191 | 5.124 | 4.065 | 3.864 | 4.017 | 3.446 | 5.070 | 4.510 | 1.487× |
| [L/988007](../L/README.md) | 4.990 | 5.003 | 3.971 | 3.760 | 3.940 | 3.385 | 4.921 | 4.336 | 1.474× |
| [M/156749](../M/README.md) | 4.865 | 5.024 | 3.938 | 3.717 | 3.745 | 3.344 | 3.258 | 2.603 | 1.455× |
| [M/988007](../M/README.md) | 4.850 | 5.034 | 4.161 | 3.958 | 3.978 | 3.509 | 3.219 | 2.582 | 1.382× |
| [N/156749](../N/README.md) | 3.477 | 3.659 | 2.238 | 1.753 | 2.219 | 1.616 | 2.523 | 2.308 | 2.152× |
| [N/988007](../N/README.md) | 3.515 | 3.690 | 2.226 | 1.762 | 2.212 | 1.624 | 2.512 | 2.293 | 2.165× |
| [O/156749](../O/README.md) | 3.424 | 3.501 | 1.960 | 1.428 | 2.075 | 1.192 | 1.019 | 0.550 | 2.872× |
| [O/988007](../O/README.md) | 3.455 | 3.563 | 1.902 | 1.372 | 1.976 | 1.196 | 0.849 | 0.504 | 2.889× |
| [P/156749](../P/README.md) | 4.628 | 4.677 | 4.350 | 4.028 | 4.361 | 3.536 | 8.755 | 7.879 | 1.309× |
| [P/988007](../P/README.md) | 4.651 | 4.688 | 4.347 | 4.030 | 4.346 | 3.544 | 8.674 | 7.854 | 1.312× |
| [Q/156749](../Q/README.md) | 10.175 | 10.342 | 5.911 | 5.734 | 5.873 | 5.452 | 1.517 | 1.124 | 1.866× |
| [Q/988007](../Q/README.md) | 9.906 | 10.196 | 5.752 | 5.575 | 5.721 | 5.302 | 1.445 | 1.066 | 1.868× |
| [R/156749](../R/README.md) | 2.232 | 3.109 | 2.998 | 2.800 | 2.464 | 1.906 | 5.995 | 4.830 | 1.171× |
| [R/988007](../R/README.md) | 2.172 | 3.058 | 3.038 | 2.854 | 2.458 | 1.860 | 5.851 | 4.846 | 1.168× |
| [S/156749](../S/README.md) | 3.399 | 3.458 | 1.913 | 1.586 | 1.942 | 1.384 | 1.266 | 0.968 | 2.457× |
| [S/988007](../S/README.md) | 3.448 | 3.468 | 1.929 | 1.601 | 1.960 | 1.418 | 1.257 | 0.961 | 2.431× |

## Dashboard views of project histories

Each [dashboard](../package/real/README.md) is a projection of recorded public data. Inputs are already prepared. Special repeats Whole in this table. The current and history views have different widths and change rates.

Whole formats all fields together. Unchanged can reuse the last complete answer. Best takes the lowest median among Special, Whole and Unchanged per stream and window in hindsight. Checked and Trusted are the [package](../../../docs/fixed.md) with and without scalar validation. Template and Quick are the checked and trusted [experimental Python paths](template/README.md). Native is the [C extension](native/README.md) including scalar validation.

Each method returns 128 complete documents across 8 streams, totalling 248,317 bytes for one pass.

### Sums of per-stream medians in ms

| CPython | Clock | Special | Whole | Unchanged | Checked | Trusted | Template | Quick | Native | Best |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [3.13.18](views-313.json) | Full | 1.548 | 1.578 | 1.574 | 1.006 | 0.627 | 0.940 | 0.586 | 0.210 | 1.545 |
| [3.13.18](views-313.json) | First | 0.134 | 0.135 | 0.138 | 0.232 | 0.210 | 0.214 | 0.197 | 0.155 | 0.133 |
| [3.15.3](views-315.json) | Full | 1.221 | 1.215 | 1.234 | 0.899 | 0.621 | 0.830 | 0.559 | 0.196 | 1.215 |
| [3.15.3](views-315.json) | First | 0.111 | 0.111 | 0.112 | 0.212 | 0.198 | 0.188 | 0.175 | 0.143 | 0.110 |

### Relative to Best

Overall divides the sum for Best by the sum for each method, except when the comparison names both methods. Ratios over one favor the listed method or the denominator. Ties count as no win. Min, middle and max use individual ratios.

| CPython | Clock | Method | Overall | Wins | No win | Min | Middle | Max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 3.13.18 | Full | Checked | 1.537× | 8 | 0 | 1.137× | 1.422× | 1.611× |
| 3.13.18 | Full | Trusted | 2.466× | 8 | 0 | 1.415× | 2.146× | 2.696× |
| 3.13.18 | Full | Template | 1.645× | 7 | 1 | 0.986× | 1.432× | 1.784× |
| 3.13.18 | Full | Quick | 2.636× | 8 | 0 | 1.205× | 2.157× | 3.072× |
| 3.13.18 | Full | Native | 7.370× | 8 | 0 | 2.967× | 6.181× | 9.044× |
| 3.13.18 | First | Checked | 0.572× | 0 | 8 | 0.555× | 0.612× | 0.774× |
| 3.13.18 | First | Trusted | 0.632× | 0 | 8 | 0.613× | 0.662× | 0.845× |
| 3.13.18 | First | Template | 0.620× | 0 | 8 | 0.601× | 0.652× | 0.820× |
| 3.13.18 | First | Quick | 0.673× | 0 | 8 | 0.642× | 0.706× | 0.881× |
| 3.13.18 | First | Native | 0.859× | 1 | 7 | 0.492× | 0.897× | 1.327× |
| 3.15.3 | Full | Checked | 1.352× | 8 | 0 | 1.016× | 1.272× | 1.401× |
| 3.15.3 | Full | Trusted | 1.958× | 8 | 0 | 1.231× | 1.767× | 2.078× |
| 3.15.3 | Full | Template | 1.464× | 5 | 3 | 0.911× | 1.309× | 1.576× |
| 3.15.3 | Full | Quick | 2.174× | 8 | 0 | 1.068× | 1.848× | 2.482× |
| 3.15.3 | Full | Native | 6.193× | 8 | 0 | 2.062× | 5.153× | 7.722× |
| 3.15.3 | First | Checked | 0.520× | 0 | 8 | 0.507× | 0.560× | 0.628× |
| 3.15.3 | First | Trusted | 0.557× | 0 | 8 | 0.537× | 0.609× | 0.686× |
| 3.15.3 | First | Template | 0.586× | 0 | 8 | 0.573× | 0.622× | 0.679× |
| 3.15.3 | First | Quick | 0.631× | 0 | 8 | 0.616× | 0.671× | 0.735× |
| 3.15.3 | First | Native | 0.774× | 0 | 8 | 0.312× | 0.881× | 0.965× |

### Outside the timing window

Build and load are individual observations in ms, recorded once per process. Load covers opening that new binary and resolving the entry point. For a one-off run compare these absolute costs with the total savings.

| CPython | Build | Load |
|---|---:|---:|
| [3.13.18](views-313.json) | 214.315 | 85.353 |
| [3.15.3](views-315.json) | 191.680 | 28.515 |

### Full streams on CPython 3.13.18

| Stream | Special | Whole | Unchanged | Checked | Trusted | Template | Quick | Native | Best / Native |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| flask_current | 0.037 | 0.037 | 0.039 | 0.030 | 0.023 | 0.036 | 0.029 | 0.009 | 4.344× |
| flask_history | 0.335 | 0.333 | 0.335 | 0.208 | 0.123 | 0.188 | 0.111 | 0.040 | 8.406× |
| pytest_current | 0.038 | 0.038 | 0.039 | 0.032 | 0.025 | 0.038 | 0.031 | 0.013 | 2.967× |
| pytest_history | 0.335 | 0.335 | 0.337 | 0.211 | 0.127 | 0.188 | 0.110 | 0.043 | 7.728× |
| requests_current | 0.040 | 0.040 | 0.041 | 0.031 | 0.024 | 0.034 | 0.027 | 0.013 | 3.109× |
| requests_history | 0.384 | 0.408 | 0.401 | 0.247 | 0.147 | 0.226 | 0.135 | 0.046 | 8.272× |
| speedups_current | 0.042 | 0.047 | 0.043 | 0.037 | 0.029 | 0.038 | 0.033 | 0.009 | 4.634× |
| speedups_history | 0.337 | 0.340 | 0.340 | 0.209 | 0.127 | 0.192 | 0.110 | 0.037 | 9.044× |

### Full streams on CPython 3.15.3

| Stream | Special | Whole | Unchanged | Checked | Trusted | Template | Quick | Native | Best / Native |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| flask_current | 0.035 | 0.034 | 0.035 | 0.030 | 0.024 | 0.036 | 0.030 | 0.008 | 4.054× |
| flask_history | 0.270 | 0.270 | 0.270 | 0.194 | 0.131 | 0.172 | 0.110 | 0.036 | 7.566× |
| pytest_current | 0.034 | 0.034 | 0.035 | 0.031 | 0.025 | 0.037 | 0.032 | 0.016 | 2.062× |
| pytest_history | 0.271 | 0.270 | 0.275 | 0.193 | 0.130 | 0.173 | 0.109 | 0.035 | 7.722× |
| requests_current | 0.034 | 0.034 | 0.035 | 0.029 | 0.023 | 0.032 | 0.026 | 0.009 | 3.803× |
| requests_history | 0.274 | 0.271 | 0.280 | 0.198 | 0.131 | 0.173 | 0.112 | 0.036 | 7.546× |
| speedups_current | 0.034 | 0.034 | 0.035 | 0.033 | 0.027 | 0.037 | 0.031 | 0.013 | 2.601× |
| speedups_history | 0.270 | 0.268 | 0.270 | 0.192 | 0.129 | 0.170 | 0.109 | 0.043 | 6.251× |

### Input sizes and change frequency

Changed counts unequal input slots across consecutive frames. Equal counts fully identical consecutive tuples. Neither includes the initial frame.

| Stream | Fields | Frames | Changed | Equal | Total bytes |
|---|---:|---:|---:|---:|---:|
| flask_current | 10 | 16 | 90 | 0 | 3,612 |
| flask_history | 145 | 16 | 135 | 0 | 58,006 |
| pytest_current | 10 | 16 | 101 | 0 | 3,680 |
| pytest_history | 145 | 16 | 135 | 0 | 58,498 |
| requests_current | 10 | 16 | 77 | 0 | 3,678 |
| requests_history | 145 | 16 | 135 | 0 | 58,158 |
| speedups_current | 10 | 16 | 120 | 0 | 3,762 |
| speedups_history | 145 | 16 | 135 | 0 | 58,923 |

The [measurement code](compare.py) compares every byte to a full reference outside the clock. Regenerating this table verifies saved source digests, inputs, reference replies, trial orders and clocks. Use its --replay option with a compiler to run all methods again.
