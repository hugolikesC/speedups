# Fixed-label JSON against independently written specialists

The [design](PLAN.md) uses one excluded warmup and eight balanced rounds per stream. Each cell uses a median of those rounds. Clocks include fresh writer construction and every returned byte. Full includes the initial reply, all later replies and writer release. First includes setup through the first reply. The binary is already loaded. Timings describe one host.

## New applications with independent formatters

Special is the writer provided by each application. It can exploit the exact local schema and cache previous pieces. The other methods use the same implementation on all cases. Every input is a complete tuple.

Whole formats all fields together. Unchanged can reuse the last complete answer. Best takes the lowest median among Special, Whole and Unchanged per stream and window in hindsight. Checked and Trusted are the [package](../../../docs/fixed.md) with and without scalar validation. Template and Quick are the checked and trusted [experimental Python paths](template/README.md). Native is the [C extension](native/README.md) including scalar validation.

Each method returns 5,741 complete documents across 44 streams, totalling 23,332,022 bytes for one pass.

### Sums of per-stream medians in ms

| CPython | Clock | Special | Whole | Unchanged | Checked | Trusted | Template | Quick | Native | Best |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [3.13.18](test-313.json) | Full | 17.834 | 113.323 | 98.257 | 65.859 | 40.695 | 54.782 | 30.819 | 11.385 | 17.834 |
| [3.13.18](test-313.json) | First | 1.778 | 1.268 | 1.276 | 2.251 | 2.044 | 1.928 | 1.742 | 1.299 | 1.253 |
| [3.15.3](test-315.json) | Full | 18.160 | 95.075 | 82.476 | 61.673 | 41.833 | 51.767 | 31.956 | 11.812 | 18.160 |
| [3.15.3](test-315.json) | First | 1.838 | 1.124 | 1.139 | 2.157 | 1.992 | 1.827 | 1.666 | 1.281 | 1.110 |

### Relative to Best

Overall divides the sum for Best by the sum for each method, except when the comparison names both methods. Ratios over one favor the listed method or the denominator. Ties count as no win. Min, middle and max use individual ratios.

| CPython | Clock | Method | Overall | Wins | No win | Min | Middle | Max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 3.13.18 | Full | Checked | 0.271× | 0 | 44 | 0.070× | 0.272× | 0.606× |
| 3.13.18 | Full | Trusted | 0.438× | 0 | 44 | 0.107× | 0.416× | 0.834× |
| 3.13.18 | Full | Template | 0.326× | 0 | 44 | 0.075× | 0.309× | 0.838× |
| 3.13.18 | Full | Quick | 0.579× | 2 | 42 | 0.117× | 0.622× | 1.032× |
| 3.13.18 | Full | Native | 1.566× | 34 | 10 | 0.202× | 1.915× | 5.483× |
| 3.13.18 | First | Checked | 0.556× | 0 | 44 | 0.334× | 0.555× | 0.784× |
| 3.13.18 | First | Trusted | 0.613× | 0 | 44 | 0.342× | 0.607× | 0.819× |
| 3.13.18 | First | Template | 0.650× | 0 | 44 | 0.380× | 0.652× | 0.818× |
| 3.13.18 | First | Quick | 0.719× | 0 | 44 | 0.381× | 0.715× | 0.881× |
| 3.13.18 | First | Native | 0.964× | 20 | 24 | 0.295× | 0.983× | 1.288× |
| 3.15.3 | Full | Checked | 0.294× | 0 | 44 | 0.078× | 0.311× | 0.651× |
| 3.15.3 | Full | Trusted | 0.434× | 0 | 44 | 0.112× | 0.464× | 0.857× |
| 3.15.3 | Full | Template | 0.351× | 0 | 44 | 0.080× | 0.357× | 0.901× |
| 3.15.3 | Full | Quick | 0.568× | 1 | 43 | 0.117× | 0.648× | 1.003× |
| 3.15.3 | Full | Native | 1.537× | 34 | 10 | 0.197× | 1.894× | 5.904× |
| 3.15.3 | First | Checked | 0.515× | 0 | 44 | 0.326× | 0.491× | 0.707× |
| 3.15.3 | First | Trusted | 0.558× | 0 | 44 | 0.330× | 0.533× | 0.768× |
| 3.15.3 | First | Template | 0.608× | 0 | 44 | 0.379× | 0.596× | 0.813× |
| 3.15.3 | First | Quick | 0.667× | 0 | 44 | 0.396× | 0.646× | 0.849× |
| 3.15.3 | First | Native | 0.867× | 10 | 34 | 0.421× | 0.887× | 1.310× |

### Outside the timing window

Build and load are individual observations in ms, recorded once per process. Load covers opening that new binary and resolving the entry point. For a one-off run compare these absolute costs with the total savings.

| CPython | Build | Load |
|---|---:|---:|
| [3.13.18](test-313.json) | 151.244 | 26.882 |
| [3.15.3](test-315.json) | 184.459 | 25.629 |

### Full streams on CPython 3.13.18

| Stream | Special | Whole | Unchanged | Checked | Trusted | Template | Quick | Native | Best / Native |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [I/input-status/392699](I/README.md) | 0.263 | 2.620 | 2.002 | 1.000 | 0.492 | 0.927 | 0.414 | 0.075 | 3.483× |
| [I/input-status/665953](I/README.md) | 0.274 | 2.625 | 2.094 | 1.034 | 0.525 | 0.948 | 0.430 | 0.076 | 3.599× |
| [I/meter-levels/392699](I/README.md) | 0.608 | 2.140 | 2.146 | 2.205 | 1.578 | 1.186 | 0.606 | 0.314 | 1.936× |
| [I/meter-levels/665953](I/README.md) | 0.615 | 2.179 | 2.179 | 2.230 | 1.594 | 1.173 | 0.596 | 0.317 | 1.936× |
| [J/j-replenishment/392699](J/README.md) | 0.358 | 4.547 | 3.771 | 2.041 | 0.873 | 1.647 | 0.565 | 0.161 | 2.229× |
| [J/j-replenishment/665953](J/README.md) | 0.364 | 4.592 | 3.787 | 2.026 | 0.875 | 1.640 | 0.570 | 0.163 | 2.228× |
| [J/j-supplier-bids/392699](J/README.md) | 0.090 | 0.354 | 0.364 | 0.287 | 0.221 | 0.260 | 0.196 | 0.048 | 1.888× |
| [J/j-supplier-bids/665953](J/README.md) | 0.090 | 0.352 | 0.361 | 0.280 | 0.213 | 0.254 | 0.191 | 0.048 | 1.894× |
| [K/dock-wall/392699](K/README.md) | 0.342 | 3.764 | 2.759 | 1.508 | 0.685 | 1.388 | 0.588 | 0.105 | 3.257× |
| [K/dock-wall/665953](K/README.md) | 0.334 | 3.767 | 2.684 | 1.487 | 0.666 | 1.371 | 0.575 | 0.105 | 3.187× |
| [K/route-carousel/392699](K/README.md) | 0.090 | 0.355 | 0.363 | 0.292 | 0.235 | 0.293 | 0.240 | 0.106 | 0.857× |
| [K/route-carousel/665953](K/README.md) | 0.094 | 0.355 | 0.363 | 0.292 | 0.237 | 0.291 | 0.240 | 0.107 | 0.882× |
| [L/comment-controls/392699](L/README.md) | 0.466 | 2.842 | 2.620 | 1.061 | 0.668 | 1.021 | 0.623 | 0.275 | 1.699× |
| [L/comment-controls/665953](L/README.md) | 0.463 | 2.869 | 2.652 | 1.056 | 0.667 | 1.013 | 0.621 | 0.276 | 1.675× |
| [L/replacement-preview/392699](L/README.md) | 0.732 | 1.282 | 1.289 | 1.211 | 1.081 | 0.873 | 0.743 | 0.835 | 0.877× |
| [L/replacement-preview/665953](L/README.md) | 0.731 | 1.297 | 1.295 | 1.206 | 1.080 | 0.877 | 0.752 | 0.829 | 0.881× |
| [M/difference-spectrum/392699](M/README.md) | 0.876 | 3.143 | 3.161 | 3.598 | 2.606 | 1.863 | 0.931 | 0.477 | 1.838× |
| [M/difference-spectrum/665953](M/README.md) | 0.853 | 3.122 | 3.131 | 3.574 | 2.588 | 1.859 | 0.937 | 0.476 | 1.793× |
| [M/plate-temperature/392699](M/README.md) | 0.378 | 2.249 | 1.771 | 1.022 | 0.453 | 0.980 | 0.448 | 0.069 | 5.446× |
| [M/plate-temperature/665953](M/README.md) | 0.372 | 2.217 | 1.764 | 1.005 | 0.451 | 0.975 | 0.448 | 0.068 | 5.483× |
| [N/editor-findings/392699](N/README.md) | 0.444 | 3.612 | 3.048 | 1.047 | 0.657 | 1.004 | 0.642 | 0.307 | 1.447× |
| [N/editor-findings/665953](N/README.md) | 0.562 | 3.705 | 3.415 | 1.186 | 0.795 | 1.141 | 0.768 | 0.396 | 1.420× |
| [N/terminal-review/392699](N/README.md) | 0.046 | 0.471 | 0.476 | 0.386 | 0.340 | 0.354 | 0.311 | 0.228 | 0.202× |
| [N/terminal-review/665953](N/README.md) | 0.050 | 0.481 | 0.484 | 0.379 | 0.335 | 0.359 | 0.312 | 0.239 | 0.210× |
| [O/batch-status/392699](O/README.md) | 0.053 | 0.307 | 0.313 | 0.245 | 0.187 | 0.152 | 0.099 | 0.030 | 1.778× |
| [O/batch-status/665953](O/README.md) | 0.055 | 0.322 | 0.331 | 0.259 | 0.196 | 0.158 | 0.103 | 0.031 | 1.761× |
| [O/shard-queue/392699](O/README.md) | 0.544 | 3.504 | 3.514 | 1.659 | 0.898 | 1.404 | 0.673 | 0.193 | 2.821× |
| [O/shard-queue/665953](O/README.md) | 0.548 | 3.430 | 3.484 | 1.606 | 0.876 | 1.362 | 0.661 | 0.194 | 2.829× |
| [P/quiz-ranked-board/392699](P/README.md) | 1.030 | 3.854 | 3.876 | 3.932 | 2.882 | 3.456 | 2.446 | 1.185 | 0.869× |
| [P/quiz-ranked-board/665953](P/README.md) | 1.031 | 3.877 | 3.892 | 3.851 | 2.828 | 3.438 | 2.435 | 1.170 | 0.882× |
| [P/quiz-seat-updates/392699](P/README.md) | 0.361 | 3.641 | 2.664 | 1.610 | 0.651 | 1.565 | 0.644 | 0.081 | 4.482× |
| [P/quiz-seat-updates/665953](P/README.md) | 0.364 | 3.670 | 2.566 | 1.595 | 0.623 | 1.591 | 0.684 | 0.080 | 4.519× |
| [Q/branch-dashboard/392699](Q/README.md) | 0.224 | 2.271 | 1.134 | 0.867 | 0.320 | 0.804 | 0.309 | 0.061 | 3.661× |
| [Q/branch-dashboard/665953](Q/README.md) | 0.221 | 2.275 | 1.136 | 0.864 | 0.315 | 0.793 | 0.303 | 0.060 | 3.694× |
| [Q/edge-scrapes/392699](Q/README.md) | 1.032 | 4.316 | 4.340 | 3.616 | 2.521 | 3.315 | 2.271 | 0.444 | 2.325× |
| [Q/edge-scrapes/665953](Q/README.md) | 1.028 | 4.343 | 4.387 | 3.633 | 2.536 | 3.339 | 2.299 | 0.449 | 2.291× |
| [R/packing-bays/392699](R/README.md) | 0.371 | 4.187 | 3.511 | 1.989 | 0.911 | 1.665 | 0.623 | 0.131 | 2.839× |
| [R/packing-bays/665953](R/README.md) | 0.370 | 4.233 | 3.558 | 1.970 | 0.892 | 1.633 | 0.608 | 0.126 | 2.942× |
| [R/packing-scans/392699](R/README.md) | 0.111 | 0.415 | 0.426 | 0.359 | 0.274 | 0.366 | 0.284 | 0.099 | 1.125× |
| [R/packing-scans/665953](R/README.md) | 0.112 | 0.418 | 0.429 | 0.360 | 0.272 | 0.363 | 0.282 | 0.096 | 1.165× |
| [S/cluster-handover/392699](S/README.md) | 0.295 | 3.498 | 2.180 | 0.972 | 0.457 | 0.951 | 0.436 | 0.120 | 2.458× |
| [S/cluster-handover/665953](S/README.md) | 0.297 | 3.486 | 2.226 | 0.978 | 0.469 | 0.964 | 0.454 | 0.120 | 2.478× |
| [S/replica-rebalance/392699](S/README.md) | 0.141 | 3.106 | 3.091 | 2.010 | 1.311 | 1.875 | 1.202 | 0.298 | 0.473× |
| [S/replica-rebalance/665953](S/README.md) | 0.151 | 3.230 | 3.219 | 2.073 | 1.363 | 1.891 | 1.255 | 0.320 | 0.471× |

### Full streams on CPython 3.15.3

| Stream | Special | Whole | Unchanged | Checked | Trusted | Template | Quick | Native | Best / Native |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [I/input-status/392699](I/README.md) | 0.276 | 2.041 | 1.557 | 0.864 | 0.517 | 0.777 | 0.426 | 0.075 | 3.688× |
| [I/input-status/665953](I/README.md) | 0.293 | 2.081 | 1.644 | 0.908 | 0.553 | 0.814 | 0.439 | 0.076 | 3.839× |
| [I/meter-levels/392699](I/README.md) | 0.606 | 1.652 | 1.669 | 2.161 | 1.640 | 1.177 | 0.676 | 0.350 | 1.733× |
| [I/meter-levels/665953](I/README.md) | 0.605 | 1.644 | 1.661 | 2.173 | 1.652 | 1.179 | 0.663 | 0.349 | 1.731× |
| [J/j-replenishment/392699](J/README.md) | 0.387 | 3.569 | 2.964 | 1.915 | 0.928 | 1.567 | 0.581 | 0.166 | 2.340× |
| [J/j-replenishment/665953](J/README.md) | 0.383 | 3.510 | 2.919 | 1.901 | 0.923 | 1.547 | 0.586 | 0.171 | 2.243× |
| [J/j-supplier-bids/392699](J/README.md) | 0.100 | 0.327 | 0.335 | 0.273 | 0.218 | 0.240 | 0.185 | 0.050 | 1.987× |
| [J/j-supplier-bids/665953](J/README.md) | 0.101 | 0.329 | 0.333 | 0.274 | 0.218 | 0.238 | 0.186 | 0.050 | 2.042× |
| [K/dock-wall/392699](K/README.md) | 0.353 | 2.920 | 2.163 | 1.308 | 0.722 | 1.194 | 0.600 | 0.104 | 3.390× |
| [K/dock-wall/665953](K/README.md) | 0.350 | 2.970 | 2.080 | 1.303 | 0.700 | 1.181 | 0.598 | 0.104 | 3.356× |
| [K/route-carousel/392699](K/README.md) | 0.083 | 0.316 | 0.324 | 0.275 | 0.235 | 0.277 | 0.237 | 0.106 | 0.781× |
| [K/route-carousel/665953](K/README.md) | 0.086 | 0.316 | 0.325 | 0.278 | 0.238 | 0.276 | 0.236 | 0.107 | 0.810× |
| [L/comment-controls/392699](L/README.md) | 0.474 | 2.458 | 2.264 | 0.947 | 0.689 | 0.915 | 0.653 | 0.292 | 1.625× |
| [L/comment-controls/665953](L/README.md) | 0.468 | 2.433 | 2.265 | 0.936 | 0.684 | 0.902 | 0.649 | 0.292 | 1.602× |
| [L/replacement-preview/392699](L/README.md) | 0.730 | 1.172 | 1.176 | 1.149 | 1.060 | 0.832 | 0.745 | 0.831 | 0.879× |
| [L/replacement-preview/665953](L/README.md) | 0.748 | 1.172 | 1.176 | 1.150 | 1.064 | 0.830 | 0.746 | 0.837 | 0.894× |
| [M/difference-spectrum/392699](M/README.md) | 0.869 | 2.508 | 2.512 | 3.452 | 2.643 | 1.843 | 1.050 | 0.535 | 1.623× |
| [M/difference-spectrum/665953](M/README.md) | 0.868 | 2.488 | 2.497 | 3.496 | 2.691 | 1.871 | 1.068 | 0.532 | 1.630× |
| [M/plate-temperature/392699](M/README.md) | 0.408 | 2.190 | 1.748 | 0.937 | 0.477 | 0.920 | 0.471 | 0.070 | 5.812× |
| [M/plate-temperature/665953](M/README.md) | 0.403 | 2.172 | 1.734 | 0.933 | 0.472 | 0.919 | 0.470 | 0.068 | 5.904× |
| [N/editor-findings/392699](N/README.md) | 0.453 | 3.236 | 2.777 | 0.964 | 0.679 | 0.920 | 0.648 | 0.306 | 1.478× |
| [N/editor-findings/665953](N/README.md) | 0.537 | 3.242 | 2.983 | 1.058 | 0.765 | 1.021 | 0.733 | 0.370 | 1.450× |
| [N/terminal-review/392699](N/README.md) | 0.044 | 0.346 | 0.357 | 0.354 | 0.321 | 0.330 | 0.297 | 0.222 | 0.197× |
| [N/terminal-review/665953](N/README.md) | 0.043 | 0.340 | 0.346 | 0.346 | 0.316 | 0.318 | 0.290 | 0.214 | 0.200× |
| [O/batch-status/392699](O/README.md) | 0.060 | 0.282 | 0.289 | 0.244 | 0.194 | 0.148 | 0.102 | 0.033 | 1.802× |
| [O/batch-status/665953](O/README.md) | 0.064 | 0.296 | 0.309 | 0.258 | 0.205 | 0.161 | 0.109 | 0.036 | 1.782× |
| [O/shard-queue/392699](O/README.md) | 0.587 | 2.942 | 2.924 | 1.519 | 0.934 | 1.274 | 0.694 | 0.204 | 2.879× |
| [O/shard-queue/665953](O/README.md) | 0.567 | 2.816 | 2.855 | 1.489 | 0.914 | 1.235 | 0.679 | 0.201 | 2.821× |
| [P/quiz-ranked-board/392699](P/README.md) | 0.806 | 3.007 | 3.047 | 3.737 | 2.929 | 3.332 | 2.496 | 1.216 | 0.663× |
| [P/quiz-ranked-board/665953](P/README.md) | 0.824 | 3.069 | 3.070 | 3.718 | 2.917 | 3.316 | 2.497 | 1.186 | 0.694× |
| [P/quiz-seat-updates/392699](P/README.md) | 0.340 | 2.875 | 2.106 | 1.429 | 0.680 | 1.410 | 0.664 | 0.083 | 4.106× |
| [P/quiz-seat-updates/665953](P/README.md) | 0.337 | 2.869 | 2.042 | 1.402 | 0.653 | 1.436 | 0.678 | 0.082 | 4.139× |
| [Q/branch-dashboard/392699](Q/README.md) | 0.247 | 1.707 | 0.861 | 0.765 | 0.327 | 0.744 | 0.315 | 0.061 | 4.019× |
| [Q/branch-dashboard/665953](Q/README.md) | 0.238 | 1.713 | 0.859 | 0.766 | 0.326 | 0.742 | 0.314 | 0.061 | 3.891× |
| [Q/edge-scrapes/392699](Q/README.md) | 1.189 | 3.322 | 3.317 | 3.480 | 2.526 | 3.349 | 2.368 | 0.490 | 2.427× |
| [Q/edge-scrapes/665953](Q/README.md) | 1.240 | 3.396 | 3.454 | 3.599 | 2.664 | 3.466 | 2.512 | 0.528 | 2.348× |
| [R/packing-bays/392699](R/README.md) | 0.420 | 3.425 | 2.898 | 1.914 | 1.010 | 1.580 | 0.667 | 0.145 | 2.908× |
| [R/packing-bays/665953](R/README.md) | 0.421 | 3.398 | 2.882 | 1.892 | 0.992 | 1.554 | 0.650 | 0.142 | 2.967× |
| [R/packing-scans/392699](R/README.md) | 0.124 | 0.390 | 0.402 | 0.364 | 0.289 | 0.374 | 0.301 | 0.104 | 1.190× |
| [R/packing-scans/665953](R/README.md) | 0.120 | 0.379 | 0.387 | 0.351 | 0.283 | 0.361 | 0.293 | 0.098 | 1.214× |
| [S/cluster-handover/392699](S/README.md) | 0.304 | 3.781 | 2.350 | 0.805 | 0.477 | 0.775 | 0.453 | 0.120 | 2.545× |
| [S/cluster-handover/665953](S/README.md) | 0.309 | 3.816 | 2.433 | 0.814 | 0.486 | 0.804 | 0.470 | 0.120 | 2.568× |
| [S/replica-rebalance/392699](S/README.md) | 0.148 | 3.093 | 3.099 | 1.875 | 1.305 | 1.844 | 1.257 | 0.311 | 0.474× |
| [S/replica-rebalance/665953](S/README.md) | 0.148 | 3.065 | 3.080 | 1.898 | 1.317 | 1.777 | 1.203 | 0.314 | 0.471× |

### Input sizes and change frequency

Changed counts unequal input slots across consecutive frames. Equal counts fully identical consecutive tuples. Neither includes the initial frame.

| Stream | Fields | Frames | Changed | Equal | Total bytes |
|---|---:|---:|---:|---:|---:|
| I/input-status/392699 | 128 | 144 | 157 | 35 | 471,795 |
| I/input-status/665953 | 128 | 144 | 163 | 30 | 470,724 |
| I/meter-levels/392699 | 128 | 120 | 14,888 | 0 | 298,424 |
| I/meter-levels/665953 | 128 | 120 | 14,945 | 0 | 298,488 |
| J/j-replenishment/392699 | 256 | 112 | 574 | 20 | 818,883 |
| J/j-replenishment/665953 | 256 | 112 | 568 | 20 | 819,839 |
| J/j-supplier-bids/392699 | 8 | 180 | 1,259 | 0 | 30,140 |
| J/j-supplier-bids/665953 | 8 | 180 | 1,262 | 0 | 30,156 |
| K/dock-wall/392699 | 180 | 144 | 827 | 39 | 742,932 |
| K/dock-wall/665953 | 180 | 144 | 817 | 42 | 738,135 |
| K/route-carousel/392699 | 9 | 160 | 1,252 | 0 | 42,973 |
| K/route-carousel/665953 | 9 | 160 | 1,266 | 0 | 42,628 |
| L/comment-controls/392699 | 120 | 120 | 496 | 12 | 882,065 |
| L/comment-controls/665953 | 120 | 120 | 496 | 12 | 884,423 |
| L/replacement-preview/392699 | 64 | 72 | 4,160 | 0 | 427,742 |
| L/replacement-preview/665953 | 64 | 72 | 4,160 | 0 | 427,702 |
| M/difference-spectrum/392699 | 192 | 128 | 24,080 | 0 | 394,497 |
| M/difference-spectrum/665953 | 192 | 128 | 24,090 | 0 | 394,557 |
| M/plate-temperature/392699 | 96 | 150 | 464 | 32 | 484,429 |
| M/plate-temperature/665953 | 96 | 150 | 445 | 32 | 484,798 |
| N/editor-findings/392699 | 100 | 120 | 875 | 18 | 1,035,847 |
| N/editor-findings/665953 | 100 | 120 | 1,114 | 10 | 1,034,182 |
| N/terminal-review/392699 | 11 | 128 | 634 | 0 | 105,609 |
| N/terminal-review/665953 | 11 | 128 | 623 | 0 | 105,574 |
| O/batch-status/392699 | 8 | 156 | 1,214 | 0 | 28,623 |
| O/batch-status/665953 | 8 | 165 | 1,285 | 0 | 30,309 |
| O/shard-queue/392699 | 224 | 99 | 1,193 | 0 | 819,315 |
| O/shard-queue/665953 | 224 | 97 | 1,190 | 0 | 802,727 |
| P/quiz-ranked-board/392699 | 288 | 101 | 19,589 | 0 | 634,410 |
| P/quiz-ranked-board/665953 | 288 | 101 | 19,442 | 0 | 633,726 |
| P/quiz-seat-updates/392699 | 192 | 141 | 305 | 38 | 589,112 |
| P/quiz-seat-updates/665953 | 192 | 141 | 310 | 42 | 588,320 |
| Q/branch-dashboard/392699 | 108 | 120 | 691 | 61 | 448,238 |
| Q/branch-dashboard/665953 | 108 | 120 | 687 | 61 | 448,574 |
| Q/edge-scrapes/392699 | 216 | 120 | 19,738 | 0 | 852,698 |
| Q/edge-scrapes/665953 | 216 | 120 | 19,738 | 0 | 852,707 |
| R/packing-bays/392699 | 192 | 144 | 1,029 | 23 | 716,149 |
| R/packing-bays/665953 | 192 | 144 | 925 | 23 | 714,589 |
| R/packing-scans/392699 | 12 | 168 | 1,551 | 0 | 36,321 |
| R/packing-scans/665953 | 12 | 168 | 1,524 | 0 | 35,993 |
| S/cluster-handover/392699 | 144 | 128 | 354 | 49 | 1,010,191 |
| S/cluster-handover/665953 | 144 | 128 | 360 | 47 | 1,010,230 |
| S/replica-rebalance/392699 | 160 | 112 | 8,918 | 0 | 806,624 |
| S/replica-rebalance/665953 | 160 | 112 | 9,160 | 0 | 806,624 |

The [measurement code](compare.py) compares every byte to a full reference outside the clock. Regenerating this table verifies saved source digests, inputs, reference replies, trial orders and clocks. Use its --replay option with a compiler to run all methods again.
