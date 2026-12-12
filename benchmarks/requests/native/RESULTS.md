# Checked queries with native change tracking

All inputs here are known from the [Python trial](../transfer/RESULTS.md). The [plan](PLAN.md) fixes the comparisons. New refers to the most recent eleven application designs, each with two seeds. Project covers two report types over one source history with two seeds. Previous covers six older families. The runtimes repeat the same data on one machine.

## Complete streams

Each pass starts with fresh construction, applies every edit and returns all ordered answers. Release is timed and replies are retained. Imports, building, loading and input generation are separate. Times are sums of stream medians in milliseconds over eight balanced rounds after a warmup. A ratio above one favors the method in the Method column. Min and max are individual stream ratios. Wins count strictly lower medians.

Masked tracks dependencies in C. NativeDirect discards all answers on any effective input change. Both check the public input and callback rules. Checked and Trusted are the two Python package modes. PythonDirect takes the fastest of Simple and Retained plus Slots where available per stream. Special uses the program's own solution or the better of Fresh and Edited on Project. Only general methods share the same supplied callback.

| CPython | Group | Compare | Method | Compare ms | Method ms | Overall | Wins | Streams | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [3.13.18](py313.json) | previous | Checked | Masked | 458.811 | 126.444 | 3.629× | 24 | 24 | 2.839× | 12.797× |
| [3.13.18](py313.json) | previous | Trusted | Masked | 174.649 | 126.444 | 1.381× | 24 | 24 | 1.079× | 5.362× |
| [3.13.18](py313.json) | previous | NativeDirect | Masked | 194.187 | 126.444 | 1.536× | 16 | 24 | 0.914× | 15.514× |
| [3.13.18](py313.json) | previous | PythonDirect | Masked | 228.357 | 126.444 | 1.806× | 24 | 24 | 1.046× | 18.004× |
| [3.13.18](py313.json) | previous | Checked | NativeDirect | 458.811 | 194.187 | 2.363× | 20 | 24 | 0.371× | 4.195× |
| [3.13.18](py313.json) | previous | PythonDirect | NativeDirect | 228.357 | 194.187 | 1.176× | 24 | 24 | 1.126× | 1.271× |
| [3.13.18](py313.json) | project | Checked | Masked | 57.631 | 21.501 | 2.680× | 4 | 4 | 2.351× | 6.568× |
| [3.13.18](py313.json) | project | Trusted | Masked | 30.836 | 21.501 | 1.434× | 4 | 4 | 1.258× | 3.525× |
| [3.13.18](py313.json) | project | NativeDirect | Masked | 36.327 | 21.501 | 1.690× | 4 | 4 | 1.515× | 3.791× |
| [3.13.18](py313.json) | project | PythonDirect | Masked | 39.404 | 21.501 | 1.833× | 4 | 4 | 1.636× | 4.140× |
| [3.13.18](py313.json) | project | Special | Masked | 4.541 | 21.501 | 0.211× | 0 | 4 | 0.185× | 0.516× |
| [3.13.18](py313.json) | project | Checked | NativeDirect | 57.631 | 36.327 | 1.586× | 4 | 4 | 1.551× | 1.761× |
| [3.13.18](py313.json) | project | PythonDirect | NativeDirect | 39.404 | 36.327 | 1.085× | 4 | 4 | 1.080× | 1.113× |
| [3.13.18](py313.json) | new | Checked | Masked | 363.379 | 62.727 | 5.793× | 22 | 22 | 3.887× | 23.018× |
| [3.13.18](py313.json) | new | Trusted | Masked | 120.751 | 62.727 | 1.925× | 22 | 22 | 1.276× | 7.417× |
| [3.13.18](py313.json) | new | NativeDirect | Masked | 116.375 | 62.727 | 1.855× | 20 | 22 | 0.887× | 8.508× |
| [3.13.18](py313.json) | new | PythonDirect | Masked | 141.612 | 62.727 | 2.258× | 22 | 22 | 1.186× | 10.008× |
| [3.13.18](py313.json) | new | Special | Masked | 17.929 | 62.727 | 0.286× | 0 | 22 | 0.068× | 0.806× |
| [3.13.18](py313.json) | new | Checked | NativeDirect | 363.379 | 116.375 | 3.122× | 20 | 22 | 0.625× | 5.638× |
| [3.13.18](py313.json) | new | PythonDirect | NativeDirect | 141.612 | 116.375 | 1.217× | 22 | 22 | 1.137× | 1.351× |
| [3.15.3](py315.json) | previous | Checked | Masked | 389.791 | 109.570 | 3.557× | 24 | 24 | 2.654× | 12.494× |
| [3.15.3](py315.json) | previous | Trusted | Masked | 153.906 | 109.570 | 1.405× | 24 | 24 | 1.007× | 5.659× |
| [3.15.3](py315.json) | previous | NativeDirect | Masked | 164.751 | 109.570 | 1.504× | 15 | 24 | 0.912× | 15.110× |
| [3.15.3](py315.json) | previous | PythonDirect | Masked | 194.814 | 109.570 | 1.778× | 22 | 24 | 0.976× | 17.487× |
| [3.15.3](py315.json) | previous | Checked | NativeDirect | 389.791 | 164.751 | 2.366× | 20 | 24 | 0.376× | 4.315× |
| [3.15.3](py315.json) | previous | PythonDirect | NativeDirect | 194.814 | 164.751 | 1.182× | 24 | 24 | 1.049× | 1.283× |
| [3.15.3](py315.json) | project | Checked | Masked | 54.507 | 22.783 | 2.392× | 4 | 4 | 2.086× | 5.870× |
| [3.15.3](py315.json) | project | Trusted | Masked | 31.900 | 22.783 | 1.400× | 4 | 4 | 1.220× | 3.418× |
| [3.15.3](py315.json) | project | NativeDirect | Masked | 38.067 | 22.783 | 1.671× | 4 | 4 | 1.496× | 3.721× |
| [3.15.3](py315.json) | project | PythonDirect | Masked | 40.268 | 22.783 | 1.767× | 4 | 4 | 1.579× | 4.008× |
| [3.15.3](py315.json) | project | Special | Masked | 4.608 | 22.783 | 0.202× | 0 | 4 | 0.177× | 0.501× |
| [3.15.3](py315.json) | project | Checked | NativeDirect | 54.507 | 38.067 | 1.432× | 4 | 4 | 1.394× | 1.579× |
| [3.15.3](py315.json) | project | PythonDirect | NativeDirect | 40.268 | 38.067 | 1.058× | 4 | 4 | 1.052× | 1.077× |
| [3.15.3](py315.json) | new | Checked | Masked | 309.774 | 54.951 | 5.637× | 22 | 22 | 3.798× | 19.890× |
| [3.15.3](py315.json) | new | Trusted | Masked | 108.985 | 54.951 | 1.983× | 22 | 22 | 1.290× | 7.023× |
| [3.15.3](py315.json) | new | NativeDirect | Masked | 103.102 | 54.951 | 1.876× | 20 | 22 | 0.882× | 8.163× |
| [3.15.3](py315.json) | new | PythonDirect | Masked | 125.794 | 54.951 | 2.289× | 22 | 22 | 1.221× | 9.335× |
| [3.15.3](py315.json) | new | Special | Masked | 16.091 | 54.951 | 0.293× | 0 | 22 | 0.072× | 0.929× |
| [3.15.3](py315.json) | new | Checked | NativeDirect | 309.774 | 103.102 | 3.005× | 20 | 22 | 0.575× | 5.354× |
| [3.15.3](py315.json) | new | PythonDirect | NativeDirect | 125.794 | 103.102 | 1.220× | 22 | 22 | 1.072× | 1.417× |

## Calculation calls outside timing

Counts, ordered answers and input digests agreed across both interpreters. The checked Python engine uses the same calls as Trusted. NativeDirect and Retained also agree. The last column compares Masked to NativeDirect. The custom solutions can compute directly and bypass these callbacks.

| Group | Frames | Answers | Simple | Trusted | NativeDirect | Masked | Calls avoided |
|---|---:|---:|---:|---:|---:|---:|---:|
| previous | 2,448 | 197,855 | 595,081 | 342,138 | 565,914 | 302,449 | 46.6% |
| project | 320 | 24,000 | 86,988 | 39,214 | 62,272 | 30,904 | 50.4% |
| new | 2,562 | 184,006 | 523,867 | 321,821 | 484,959 | 219,582 | 54.7% |

## One-time costs in milliseconds

One fresh binary per method and runtime. These individual build and load observations include operating system costs. They can exceed all the steady state savings for a short job. A previously built binary can be reused.

| CPython | Method | Build | First load |
|---|---:|---:|---:|
| [3.13.18](py313.json) | NativeDirect | 213.305 | 24.623 |
| [3.13.18](py313.json) | Masked | 184.659 | 227.971 |
| [3.15.3](py315.json) | NativeDirect | 231.266 | 56.615 |
| [3.15.3](py315.json) | Masked | 184.988 | 21.907 |

## Previous on CPython 3.13.18

| Stream | Simple | Retained | Trusted | Checked | NativeDirect | Masked | Slots | F | NativeDirect / Masked |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| N/bottling-orders/613939 | 5.454 | 5.462 | 5.558 | 17.243 | 4.701 | 5.121 | 5.843 | 5.536 | 0.918× |
| N/bottling-orders/928817 | 5.611 | 5.621 | 5.777 | 17.877 | 4.801 | 5.255 | 6.014 | 5.728 | 0.914× |
| N/kitchen-quotes/613939 | 8.934 | 8.933 | 2.580 | 5.279 | 7.398 | 0.797 | 10.216 | 2.557 | 9.279× |
| N/kitchen-quotes/928817 | 8.928 | 8.876 | 2.607 | 5.418 | 7.413 | 0.810 | 10.163 | 2.584 | 9.153× |
| O/cafe-menu/613939 | 5.056 | 4.287 | 1.754 | 3.574 | 3.374 | 0.576 | 5.636 | 1.714 | 5.862× |
| O/cafe-menu/928817 | 4.762 | 4.048 | 1.621 | 3.401 | 3.212 | 0.551 | 5.349 | 1.604 | 5.830× |
| O/rail-preview/613939 | 7.565 | 7.573 | 8.105 | 19.943 | 6.275 | 6.439 | 8.404 | 8.064 | 0.975× |
| O/rail-preview/928817 | 7.471 | 7.461 | 8.057 | 19.900 | 6.241 | 6.427 | 8.370 | 8.025 | 0.971× |
| P/canvas-extent/613939 | 10.114 | 9.128 | 4.273 | 10.200 | 7.744 | 0.797 | 11.126 | 4.245 | 9.716× |
| P/canvas-extent/928817 | 10.339 | 9.336 | 4.355 | 10.297 | 7.963 | 0.813 | 11.394 | 4.337 | 9.796× |
| P/inspector-reflow/613939 | 9.029 | 9.085 | 8.609 | 26.372 | 7.526 | 6.469 | 9.783 | 8.590 | 1.163× |
| P/inspector-reflow/928817 | 9.203 | 9.152 | 8.789 | 27.208 | 7.591 | 6.664 | 9.941 | 8.789 | 1.139× |
| Q/airport-arrivals/613939 | 14.264 | 13.502 | 5.842 | 11.869 | 11.252 | 2.910 | 15.254 | 5.824 | 3.867× |
| Q/airport-arrivals/928817 | 14.118 | 13.094 | 5.475 | 11.088 | 10.927 | 2.715 | 15.169 | 5.466 | 4.025× |
| Q/evening-deadlines/613939 | 21.878 | 20.717 | 21.056 | 51.447 | 18.380 | 17.858 | 22.685 | 21.032 | 1.029× |
| Q/evening-deadlines/928817 | 21.790 | 20.762 | 20.957 | 51.063 | 18.319 | 17.932 | 22.584 | 20.952 | 1.022× |
| R/listing-import-checks/613939 | 14.360 | 14.369 | 14.812 | 38.991 | 12.758 | 13.732 | 15.740 | 14.721 | 0.929× |
| R/listing-import-checks/928817 | 14.278 | 14.357 | 14.780 | 39.087 | 12.567 | 13.445 | 15.562 | 14.719 | 0.935× |
| R/member-delivery-checks/613939 | 8.493 | 7.088 | 1.308 | 2.287 | 6.092 | 0.416 | 9.563 | 1.266 | 14.629× |
| R/member-delivery-checks/928817 | 8.822 | 7.566 | 1.387 | 2.417 | 6.520 | 0.420 | 9.827 | 1.351 | 15.514× |
| S/desk-assembly-quotes/613939 | 7.963 | 7.227 | 6.366 | 18.561 | 5.826 | 2.035 | 8.758 | 6.336 | 2.863× |
| S/desk-assembly-quotes/928817 | 8.008 | 7.300 | 5.995 | 17.269 | 5.845 | 2.066 | 8.817 | 5.990 | 2.829× |
| S/garment-shift-plans/613939 | 6.766 | 6.766 | 7.312 | 24.004 | 5.722 | 6.108 | 7.662 | 7.248 | 0.937× |
| S/garment-shift-plans/928817 | 6.817 | 6.815 | 7.271 | 24.016 | 5.742 | 6.088 | 7.636 | 7.207 | 0.943× |

## Project on CPython 3.13.18

| Stream | Simple | Retained | Trusted | Checked | NativeDirect | Masked | Fresh | Edited | NativeDirect / Masked |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| project/project-release/613939 | 10.820 | 3.464 | 2.916 | 5.478 | 3.111 | 0.837 | 4.648 | 0.428 | 3.718× |
| project/project-release/928817 | 10.793 | 3.464 | 2.949 | 5.495 | 3.172 | 0.837 | 4.641 | 0.432 | 3.791× |
| project/project-review/613939 | 16.279 | 16.255 | 12.470 | 23.353 | 15.021 | 9.914 | 5.367 | 1.844 | 1.515× |
| project/project-review/928817 | 16.233 | 16.221 | 12.501 | 23.305 | 15.023 | 9.913 | 5.374 | 1.838 | 1.515× |

## New on CPython 3.13.18

| Stream | Simple | Retained | Trusted | Checked | NativeDirect | Masked | Slots | Special | NativeDirect / Masked |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| I/content-rebuild/367183 | 7.309 | 5.867 | 3.890 | 11.866 | 4.988 | 0.586 | 8.140 | 0.286 | 8.508× |
| I/content-rebuild/706213 | 7.284 | 5.838 | 4.466 | 13.859 | 4.999 | 0.602 | 8.105 | 0.286 | 8.304× |
| J/morning-train-connections/367183 | 6.891 | 6.903 | 7.440 | 23.356 | 5.535 | 3.547 | 7.501 | 1.727 | 1.560× |
| J/morning-train-connections/706213 | 6.643 | 6.681 | 7.201 | 22.462 | 5.338 | 3.458 | 7.248 | 1.693 | 1.544× |
| K/tote-dispatch/367183 | 4.202 | 2.841 | 2.749 | 8.082 | 2.117 | 1.251 | 4.660 | 0.174 | 1.693× |
| K/tote-dispatch/706213 | 4.218 | 2.950 | 2.937 | 8.496 | 2.183 | 1.420 | 4.663 | 0.179 | 1.537× |
| L/catalogue-line-preview/367183 | 5.831 | 5.260 | 2.393 | 4.666 | 4.384 | 1.120 | 6.403 | 0.902 | 3.916× |
| L/catalogue-line-preview/706213 | 5.842 | 5.150 | 2.322 | 4.534 | 4.309 | 1.087 | 6.410 | 0.876 | 3.965× |
| M/factory-availability/367183 | 3.086 | 3.088 | 2.276 | 5.034 | 2.356 | 0.638 | 3.874 | 0.322 | 3.693× |
| M/factory-availability/706213 | 3.091 | 3.103 | 2.255 | 4.992 | 2.368 | 0.628 | 3.869 | 0.317 | 3.772× |
| N/corridor-comparison/367183 | 4.122 | 4.145 | 5.542 | 12.567 | 3.402 | 3.233 | 4.705 | 1.241 | 1.052× |
| N/corridor-comparison/706213 | 3.978 | 4.018 | 5.919 | 12.413 | 3.266 | 3.073 | 4.437 | 1.155 | 1.063× |
| O/automatic-playlist/367183 | 9.184 | 8.929 | 9.125 | 26.889 | 7.450 | 5.089 | 10.499 | 1.293 | 1.464× |
| O/automatic-playlist/706213 | 9.136 | 9.005 | 9.168 | 26.791 | 7.471 | 5.104 | 10.388 | 1.287 | 1.464× |
| P/checkout-visibility/367183 | 1.214 | 1.233 | 0.655 | 1.381 | 0.923 | 0.166 | 1.479 | 0.109 | 5.565× |
| P/checkout-visibility/706213 | 1.210 | 1.203 | 0.629 | 1.320 | 0.907 | 0.157 | 1.484 | 0.108 | 5.767× |
| Q/rack-temperatures/367183 | 6.418 | 6.443 | 6.864 | 26.920 | 4.775 | 5.380 | 7.791 | 1.633 | 0.887× |
| Q/rack-temperatures/706213 | 6.401 | 6.413 | 6.921 | 26.912 | 4.798 | 5.396 | 7.794 | 1.625 | 0.889× |
| R/gallery-translation-board/367183 | 11.496 | 10.567 | 3.044 | 5.815 | 9.292 | 1.412 | 12.509 | 0.747 | 6.579× |
| R/gallery-translation-board/706213 | 11.437 | 10.587 | 3.036 | 5.785 | 9.253 | 1.400 | 12.450 | 0.734 | 6.610× |
| S/icon-preview-edits/367183 | 16.737 | 15.611 | 15.762 | 53.987 | 13.013 | 8.889 | 19.062 | 0.602 | 1.464× |
| S/icon-preview-edits/706213 | 17.169 | 15.962 | 16.158 | 55.254 | 13.247 | 9.089 | 19.524 | 0.632 | 1.457× |

## Previous on CPython 3.15.3

| Stream | Simple | Retained | Trusted | Checked | NativeDirect | Masked | Slots | F | NativeDirect / Masked |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| N/bottling-orders/613939 | 5.237 | 5.221 | 5.313 | 15.798 | 4.978 | 5.278 | 5.665 | 5.300 | 0.943× |
| N/bottling-orders/928817 | 5.253 | 5.348 | 5.482 | 15.906 | 4.909 | 5.380 | 5.752 | 5.380 | 0.912× |
| N/kitchen-quotes/613939 | 7.805 | 7.838 | 2.519 | 4.743 | 6.641 | 0.692 | 8.601 | 2.460 | 9.603× |
| N/kitchen-quotes/928817 | 7.731 | 7.756 | 2.532 | 4.720 | 6.669 | 0.686 | 8.453 | 2.500 | 9.717× |
| O/cafe-menu/613939 | 4.579 | 3.999 | 1.749 | 3.210 | 3.118 | 0.539 | 5.382 | 1.823 | 5.780× |
| O/cafe-menu/928817 | 4.503 | 3.760 | 1.634 | 3.040 | 2.954 | 0.492 | 4.893 | 1.631 | 6.008× |
| O/rail-preview/613939 | 7.103 | 7.018 | 7.623 | 17.379 | 5.927 | 6.165 | 7.967 | 7.838 | 0.961× |
| O/rail-preview/928817 | 6.981 | 6.919 | 7.544 | 17.107 | 5.711 | 5.935 | 7.589 | 7.413 | 0.962× |
| P/canvas-extent/613939 | 9.401 | 8.224 | 4.144 | 9.148 | 6.789 | 0.732 | 9.958 | 4.053 | 9.271× |
| P/canvas-extent/928817 | 8.780 | 7.994 | 3.971 | 8.794 | 6.634 | 0.722 | 9.572 | 3.968 | 9.193× |
| P/inspector-reflow/613939 | 8.592 | 8.647 | 8.186 | 22.809 | 7.342 | 6.426 | 9.344 | 8.263 | 1.142× |
| P/inspector-reflow/928817 | 8.635 | 8.642 | 8.229 | 23.029 | 7.165 | 6.409 | 9.165 | 8.245 | 1.118× |
| Q/airport-arrivals/613939 | 10.520 | 10.013 | 5.324 | 9.912 | 7.914 | 2.120 | 10.909 | 5.293 | 3.732× |
| Q/airport-arrivals/928817 | 10.435 | 9.709 | 4.975 | 9.233 | 7.660 | 1.959 | 10.784 | 4.956 | 3.909× |
| Q/evening-deadlines/613939 | 16.582 | 15.620 | 16.059 | 41.202 | 13.203 | 13.358 | 17.213 | 16.229 | 0.988× |
| Q/evening-deadlines/928817 | 16.286 | 15.497 | 15.948 | 40.689 | 13.098 | 12.996 | 17.129 | 15.928 | 1.008× |
| R/listing-import-checks/613939 | 12.961 | 12.833 | 13.254 | 33.067 | 11.405 | 12.460 | 14.112 | 13.187 | 0.915× |
| R/listing-import-checks/928817 | 12.818 | 12.972 | 13.324 | 33.275 | 11.544 | 12.412 | 14.019 | 13.171 | 0.930× |
| R/member-delivery-checks/613939 | 7.280 | 6.073 | 1.239 | 1.983 | 5.268 | 0.372 | 8.118 | 1.209 | 14.153× |
| R/member-delivery-checks/928817 | 7.545 | 6.521 | 1.334 | 2.134 | 5.635 | 0.373 | 8.538 | 1.301 | 15.110× |
| S/desk-assembly-quotes/613939 | 7.223 | 6.575 | 5.738 | 16.182 | 5.308 | 1.870 | 7.959 | 5.690 | 2.838× |
| S/desk-assembly-quotes/928817 | 7.212 | 6.552 | 5.413 | 15.092 | 5.287 | 1.875 | 8.033 | 5.436 | 2.820× |
| S/garment-shift-plans/613939 | 5.763 | 5.748 | 6.208 | 20.762 | 4.812 | 5.177 | 6.406 | 6.185 | 0.929× |
| S/garment-shift-plans/928817 | 5.702 | 5.719 | 6.165 | 20.577 | 4.781 | 5.141 | 6.402 | 6.131 | 0.930× |

## Project on CPython 3.15.3

| Stream | Simple | Retained | Trusted | Checked | NativeDirect | Masked | Fresh | Edited | NativeDirect / Masked |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| project/project-release/613939 | 11.140 | 3.505 | 2.989 | 5.091 | 3.254 | 0.874 | 4.813 | 0.436 | 3.721× |
| project/project-release/928817 | 11.449 | 3.571 | 3.051 | 5.245 | 3.321 | 0.893 | 4.919 | 0.448 | 3.717× |
| project/project-review/613939 | 16.667 | 16.614 | 13.059 | 22.282 | 15.796 | 10.522 | 5.605 | 1.865 | 1.501× |
| project/project-review/928817 | 16.579 | 16.589 | 12.800 | 21.888 | 15.697 | 10.493 | 5.553 | 1.860 | 1.496× |

## New on CPython 3.15.3

| Stream | Simple | Retained | Trusted | Checked | NativeDirect | Masked | Slots | Special | NativeDirect / Masked |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| I/content-rebuild/367183 | 6.837 | 5.445 | 3.708 | 10.238 | 4.761 | 0.583 | 7.450 | 0.229 | 8.163× |
| I/content-rebuild/706213 | 6.775 | 5.429 | 4.195 | 11.881 | 4.753 | 0.597 | 7.465 | 0.223 | 7.957× |
| J/morning-train-connections/367183 | 6.424 | 6.377 | 6.975 | 19.594 | 4.985 | 3.226 | 6.757 | 1.516 | 1.545× |
| J/morning-train-connections/706213 | 6.142 | 6.268 | 6.752 | 18.866 | 4.826 | 3.138 | 6.585 | 1.509 | 1.538× |
| K/tote-dispatch/367183 | 4.175 | 2.835 | 2.666 | 7.095 | 2.136 | 1.246 | 4.488 | 0.166 | 1.715× |
| K/tote-dispatch/706213 | 4.194 | 2.918 | 2.870 | 7.498 | 2.210 | 1.409 | 4.484 | 0.173 | 1.569× |
| L/catalogue-line-preview/367183 | 4.888 | 4.454 | 2.270 | 4.082 | 3.759 | 0.965 | 5.425 | 0.897 | 3.893× |
| L/catalogue-line-preview/706213 | 4.887 | 4.324 | 2.223 | 3.961 | 3.662 | 0.930 | 5.427 | 0.861 | 3.937× |
| M/factory-availability/367183 | 2.758 | 2.754 | 2.293 | 4.586 | 2.054 | 0.578 | 3.358 | 0.271 | 3.554× |
| M/factory-availability/706213 | 2.756 | 2.749 | 2.250 | 4.471 | 2.034 | 0.562 | 3.378 | 0.262 | 3.621× |
| N/corridor-comparison/367183 | 3.469 | 3.459 | 4.550 | 10.268 | 2.837 | 2.704 | 3.877 | 1.062 | 1.050× |
| N/corridor-comparison/706213 | 3.394 | 3.398 | 5.239 | 10.485 | 2.792 | 2.681 | 3.778 | 1.025 | 1.041× |
| O/automatic-playlist/367183 | 7.859 | 7.746 | 8.097 | 22.494 | 6.271 | 4.278 | 8.901 | 1.130 | 1.466× |
| O/automatic-playlist/706213 | 7.812 | 7.658 | 8.005 | 22.327 | 6.236 | 4.292 | 8.757 | 1.111 | 1.453× |
| P/checkout-visibility/367183 | 0.985 | 0.995 | 0.634 | 1.274 | 0.705 | 0.138 | 1.176 | 0.109 | 5.112× |
| P/checkout-visibility/706213 | 0.978 | 0.975 | 0.605 | 1.197 | 0.688 | 0.130 | 1.168 | 0.108 | 5.289× |
| Q/rack-temperatures/367183 | 6.163 | 6.160 | 6.511 | 23.773 | 4.450 | 5.046 | 7.024 | 1.569 | 0.882× |
| Q/rack-temperatures/706213 | 6.143 | 6.160 | 6.479 | 23.785 | 4.442 | 5.022 | 7.054 | 1.536 | 0.885× |
| R/gallery-translation-board/367183 | 10.509 | 9.729 | 2.932 | 5.042 | 8.762 | 1.322 | 11.282 | 0.629 | 6.629× |
| R/gallery-translation-board/706213 | 10.550 | 9.713 | 2.966 | 5.257 | 9.058 | 1.367 | 11.418 | 0.639 | 6.624× |
| S/icon-preview-edits/367183 | 14.257 | 13.247 | 13.366 | 45.720 | 10.790 | 7.357 | 15.987 | 0.530 | 1.467× |
| S/icon-preview-edits/706213 | 14.168 | 13.158 | 13.397 | 45.882 | 10.892 | 7.380 | 16.052 | 0.537 | 1.476× |
