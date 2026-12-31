# What did automatic selection save from a fresh launch?

[Decision record](DECISION.md) · [Proof of freeze](https://github.com/hugolikesC/speedups/commit/20fad94a91421657b8eddb94b0d89c175a25bc92) · [Familiar applications](applications/) · [New applications](new/) · [Audit](audit.py)

The same executable answered each batch with automatic selection or one of six explicit algorithms. Two Python commands answered the same files. Each pass used 144 distinct inputs, five runs of every method per input and 6,480 fresh processes. The two passes used the same files in reverse order, giving 12,960 launches. Every answer was checked byte for byte.

## Decisions

| Original criterion | Outcome |
| --- | --- |
| At least 2× against the best fixed rival for every family in both passes | Missed |
| Same criterion on new applications alone | Missed |
| No losses against the best per-job rival in either pass | Missed |

## How to read the tables

* **A** chooses an algorithm from the incoming data. **0** scans directly. **1** groups or indexes. **2–5** are further alternatives in the [method table](native/README.md). **P** is direct Python and **F** is the fixed Python choice for the family from development.
* Each cell in a job table is a median of five complete launches in milliseconds. Ratios divide rival time by A time, so larger is better for A. The aggregate tables divide sums of job medians. A win means A took strictly less time. Comparisons use unrounded times.
* The best fixed alternative minimizes total time in that row. The best per-job alternative can change on every file. Both are chosen after observation. Wins, ties and losses in the first table count comparisons to the per-job best. Small differences can be measurement noise. Repeated comparisons share a host, runtime and files.
* Input generation, compilation, installation, parent executable startup and checking results are outside the clock. The child process, input, planning, index construction, output and exit are inside. The operating system may have cached executables and input. Other work on the Mac may affect these times.

## Pass 1 using CPython 3.13.18

[Recorded timings and input fingerprints](measurements/one.jsonl)

| Jobs | N | P/A | F/A | 0/A | 1/A | Best fixed/A | Best per job/A | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 144 | 15.103× | 5.517× | 1.361× | 1.013× | 5 0.977× | 0.893× | 20 | 0 | 124 |
| single | 48 | 5.234× | 5.403× | 1.010× | 0.994× | 5 0.987× | 0.929× | 8 | 0 | 40 |
| medium | 48 | 5.933× | 5.592× | 1.032× | 1.001× | 1 1.001× | 0.927× | 9 | 0 | 39 |
| large | 48 | 29.396× | 5.545× | 1.872× | 1.037× | 5 0.935× | 0.841× | 3 | 0 | 45 |
| familiar | 72 | 19.617× | 5.521× | 1.437× | 1.017× | 5 0.972× | 0.902× | 11 | 0 | 61 |
| new | 72 | 10.599× | 5.513× | 1.285× | 1.010× | 2 0.975× | 0.885× | 9 | 0 | 63 |
| rect | 36 | 30.301× | 5.593× | 1.462× | 1.029× | 2 0.998× | 0.906× | 7 | 0 | 29 |
| rect new | 18 | 16.815× | 5.488× | 1.252× | 0.999× | 2 0.987× | 0.893× | 2 | 0 | 16 |
| text | 36 | 8.102× | 5.499× | 1.624× | 1.006× | 5 0.963× | 0.898× | 6 | 0 | 30 |
| text new | 18 | 6.560× | 5.432× | 1.456× | 1.002× | 2 0.960× | 0.885× | 2 | 0 | 16 |
| reach | 36 | 10.858× | 5.551× | 1.267× | 1.043× | 5 0.945× | 0.869× | 1 | 0 | 35 |
| reach new | 18 | 12.204× | 5.507× | 1.343× | 1.033× | 2 0.926× | 0.835× | 0 | 0 | 18 |
| span | 36 | 10.722× | 5.417× | 1.075× | 0.970× | 1 0.970× | 0.900× | 6 | 0 | 30 |
| span new | 18 | 6.083× | 5.638× | 1.069× | 1.002× | 3 0.999× | 0.932× | 5 | 0 | 13 |

Each row below compares A with a single alternative across all 144 jobs. The last row instead compares A with the fastest rival median on each job.

| Rival | Total ms | Wins | Ties | Losses | ≥10× | Minimum | Median | Maximum |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 1504.72 | 95 | 0 | 49 | 0 | 0.642× | 1.043× | 6.005× |
| 1 | 1119.99 | 71 | 0 | 73 | 0 | 0.499× | 0.999× | 2.682× |
| 2 | 1086.95 | 74 | 0 | 70 | 0 | 0.655× | 1.003× | 1.384× |
| 3 | 1105.48 | 72 | 0 | 72 | 0 | 0.551× | 1.001× | 1.560× |
| 4 | 1121.60 | 80 | 0 | 64 | 0 | 0.656× | 1.010× | 1.567× |
| 5 | 1080.30 | 61 | 0 | 83 | 0 | 0.573× | 0.985× | 1.447× |
| P | 16695.31 | 144 | 0 | 0 | 20 | 3.916× | 5.751× | 267.685× |
| F | 6098.60 | 144 | 0 | 0 | 0 | 3.126× | 5.542× | 7.325× |
| Per job | 987.53 | 20 | 0 | 124 | 0 | 0.499× | 0.926× | 1.134× |

Automatic selection totaled 1105.43 ms.

### Largest gains and losses against the fastest rival

| Family | Job | Set | Size | Best rival | Ratio |
| --- | --- | --- | --- | --- | ---: |
| rect | BY | familiar | single | 1 | 1.134× |
| text | BJ | familiar | single | 4 | 1.089× |
| span | CR | new | medium | 3 | 1.075× |
| span | BD | familiar | large | 1 | 0.499× |
| rect | CR | familiar | large | 2 | 0.705× |
| reach | CO | new | medium | 1 | 0.707× |

## Pass 2 using CPython 3.15.3

[Recorded timings and input fingerprints](measurements/two.jsonl)

| Jobs | N | P/A | F/A | 0/A | 1/A | Best fixed/A | Best per job/A | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 144 | 13.104× | 4.986× | 1.325× | 1.027× | 5 0.967× | 0.876× | 20 | 0 | 124 |
| single | 48 | 4.708× | 4.811× | 0.977× | 0.980× | 3 0.971× | 0.893× | 6 | 0 | 42 |
| medium | 48 | 5.083× | 4.935× | 0.998× | 0.993× | 5 0.958× | 0.865× | 6 | 0 | 42 |
| large | 48 | 25.887× | 5.160× | 1.851× | 1.090× | 5 0.972× | 0.872× | 8 | 0 | 40 |
| familiar | 72 | 16.967× | 4.921× | 1.380× | 0.983× | 5 0.958× | 0.863× | 9 | 0 | 63 |
| new | 72 | 9.087× | 5.054× | 1.268× | 1.073× | 5 0.977× | 0.890× | 11 | 0 | 61 |
| rect | 36 | 24.574× | 4.911× | 1.429× | 1.025× | 5 0.977× | 0.881× | 4 | 0 | 32 |
| rect new | 18 | 12.488× | 4.958× | 1.280× | 1.084× | 5 0.952× | 0.883× | 2 | 0 | 16 |
| text | 36 | 7.386× | 5.258× | 1.589× | 1.015× | 5 0.994× | 0.908× | 10 | 0 | 26 |
| text new | 18 | 6.170× | 5.286× | 1.408× | 1.047× | 5 0.997× | 0.930× | 5 | 0 | 13 |
| reach | 36 | 9.765× | 5.077× | 1.253× | 1.070× | 5 0.933× | 0.855× | 3 | 0 | 33 |
| reach new | 18 | 12.026× | 5.202× | 1.407× | 1.138× | 2 0.950× | 0.865× | 2 | 0 | 16 |
| span | 36 | 9.850× | 4.711× | 1.035× | 0.995× | 3 0.929× | 0.861× | 3 | 0 | 33 |
| span new | 18 | 5.239× | 4.784× | 0.981× | 1.018× | 3 0.954× | 0.884× | 2 | 0 | 16 |

Each row below compares A with a single alternative across all 144 jobs. The last row instead compares A with the fastest rival median on each job.

| Rival | Total ms | Wins | Ties | Losses | ≥10× | Minimum | Median | Maximum |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 1521.76 | 84 | 0 | 60 | 0 | 0.618× | 1.029× | 8.753× |
| 1 | 1179.32 | 79 | 0 | 65 | 0 | 0.578× | 1.005× | 3.339× |
| 2 | 1144.21 | 66 | 0 | 78 | 0 | 0.616× | 0.983× | 1.821× |
| 3 | 1125.31 | 61 | 0 | 83 | 0 | 0.611× | 0.978× | 1.583× |
| 4 | 1146.04 | 71 | 0 | 73 | 0 | 0.719× | 0.996× | 1.656× |
| 5 | 1110.72 | 61 | 0 | 83 | 0 | 0.611× | 0.974× | 1.477× |
| P | 15048.93 | 144 | 0 | 0 | 19 | 3.050× | 5.097× | 344.623× |
| F | 5726.67 | 144 | 0 | 0 | 0 | 3.381× | 4.854× | 8.447× |
| Per job | 1005.96 | 20 | 0 | 124 | 0 | 0.578× | 0.890× | 1.234× |

Automatic selection totaled 1148.44 ms.

### Largest gains and losses against the fastest rival

| Family | Job | Set | Size | Best rival | Ratio |
| --- | --- | --- | --- | --- | ---: |
| text | BU | new | large | 1 | 1.234× |
| rect | CR | familiar | large | 4 | 1.140× |
| reach | BP | new | large | 5 | 1.128× |
| span | BD | familiar | single | 1 | 0.578× |
| reach | AE | familiar | large | 2 | 0.616× |
| reach | AE | familiar | medium | 1 | 0.624× |

## All jobs in pass 1

Complete process medians in milliseconds. The last two columns identify the fastest alternative and its ratio to automatic selection.

| # | Set | Family | Job | Size | A | 0 | 1 | 2 | 3 | 4 | 5 | P | F | Best | Ratio |
| ---: | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | familiar | rect | [CR](applications/rect/CR/README.md) | single | 7.516 | 6.216 | 8.159 | 8.861 | 6.786 | 7.447 | 6.542 | 36.318 | 38.598 | 0 | 0.827× |
| 1 | familiar | rect | [CR](applications/rect/CR/README.md) | medium | 6.169 | 6.502 | 6.027 | 6.421 | 6.141 | 7.046 | 5.951 | 78.534 | 37.581 | 5 | 0.965× |
| 2 | familiar | rect | [CR](applications/rect/CR/README.md) | large | 15.597 | 78.294 | 15.462 | 10.991 | 13.364 | 13.138 | 14.152 | 4175.112 | 87.667 | 2 | 0.705× |
| 3 | familiar | rect | [V](applications/rect/V/README.md) | single | 6.326 | 6.666 | 5.933 | 6.646 | 6.773 | 6.701 | 6.324 | 33.411 | 33.765 | 1 | 0.938× |
| 4 | familiar | rect | [V](applications/rect/V/README.md) | medium | 5.806 | 6.438 | 6.226 | 6.012 | 6.461 | 6.265 | 5.984 | 33.979 | 35.488 | 5 | 1.031× |
| 5 | familiar | rect | [V](applications/rect/V/README.md) | large | 8.075 | 7.793 | 8.107 | 8.326 | 8.674 | 6.319 | 6.168 | 46.720 | 39.012 | 5 | 0.764× |
| 6 | familiar | rect | [AN](applications/rect/AN/README.md) | single | 6.120 | 6.913 | 6.359 | 5.752 | 6.241 | 6.462 | 5.618 | 32.618 | 33.913 | 5 | 0.918× |
| 7 | familiar | rect | [AN](applications/rect/AN/README.md) | medium | 5.850 | 6.531 | 6.192 | 5.768 | 6.272 | 5.795 | 6.107 | 33.266 | 35.953 | 2 | 0.986× |
| 8 | familiar | rect | [AN](applications/rect/AN/README.md) | large | 7.939 | 8.428 | 9.218 | 8.394 | 9.346 | 9.910 | 9.890 | 52.195 | 50.508 | 2 | 1.057× |
| 9 | familiar | rect | [BH](applications/rect/BH/README.md) | single | 6.974 | 6.940 | 7.085 | 7.103 | 7.379 | 7.561 | 7.085 | 36.024 | 36.682 | 0 | 0.995× |
| 10 | familiar | rect | [BH](applications/rect/BH/README.md) | medium | 6.356 | 6.412 | 6.515 | 6.755 | 6.422 | 6.807 | 6.808 | 36.602 | 35.288 | 0 | 1.009× |
| 11 | familiar | rect | [BH](applications/rect/BH/README.md) | large | 8.650 | 11.500 | 8.186 | 8.824 | 10.245 | 9.645 | 11.356 | 170.338 | 52.334 | 1 | 0.946× |
| 12 | familiar | rect | [BQ](applications/rect/BQ/README.md) | single | 7.219 | 7.998 | 7.408 | 6.906 | 8.036 | 7.746 | 7.279 | 38.938 | 38.280 | 2 | 0.957× |
| 13 | familiar | rect | [BQ](applications/rect/BQ/README.md) | medium | 6.985 | 7.796 | 7.334 | 7.626 | 7.942 | 8.174 | 7.860 | 47.175 | 43.647 | 1 | 1.050× |
| 14 | familiar | rect | [BQ](applications/rect/BQ/README.md) | large | 10.249 | 20.483 | 12.834 | 10.131 | 10.005 | 7.566 | 7.513 | 511.819 | 56.920 | 5 | 0.733× |
| 15 | familiar | rect | [BY](applications/rect/BY/README.md) | single | 6.035 | 6.867 | 6.841 | 7.312 | 7.389 | 7.152 | 7.325 | 36.133 | 40.107 | 1 | 1.134× |
| 16 | familiar | rect | [BY](applications/rect/BY/README.md) | medium | 6.316 | 7.435 | 8.411 | 6.129 | 8.279 | 6.290 | 9.026 | 50.301 | 36.777 | 2 | 0.970× |
| 17 | familiar | rect | [BY](applications/rect/BY/README.md) | large | 10.664 | 23.950 | 10.932 | 12.245 | 12.060 | 11.406 | 10.488 | 695.700 | 59.148 | 5 | 0.983× |
| 18 | familiar | text | [CI](applications/text/CI/README.md) | single | 5.468 | 5.440 | 5.616 | 5.404 | 5.400 | 5.316 | 5.868 | 32.663 | 30.940 | 4 | 0.972× |
| 19 | familiar | text | [CI](applications/text/CI/README.md) | medium | 7.437 | 8.454 | 7.214 | 6.999 | 7.130 | 7.305 | 7.544 | 38.481 | 37.508 | 2 | 0.941× |
| 20 | familiar | text | [CI](applications/text/CI/README.md) | large | 11.646 | 42.805 | 13.430 | 10.703 | 11.349 | 12.985 | 10.496 | 163.317 | 54.637 | 5 | 0.901× |
| 21 | familiar | text | [D](applications/text/D/README.md) | single | 7.291 | 7.472 | 7.336 | 6.360 | 7.409 | 7.148 | 6.750 | 37.784 | 37.287 | 2 | 0.872× |
| 22 | familiar | text | [D](applications/text/D/README.md) | medium | 6.433 | 7.775 | 6.414 | 6.004 | 6.420 | 6.748 | 6.297 | 32.751 | 35.650 | 2 | 0.933× |
| 23 | familiar | text | [D](applications/text/D/README.md) | large | 8.272 | 20.765 | 7.995 | 8.316 | 7.540 | 7.959 | 9.556 | 65.895 | 60.590 | 3 | 0.912× |
| 24 | familiar | text | [AA](applications/text/AA/README.md) | single | 7.426 | 7.657 | 6.915 | 7.528 | 7.299 | 6.887 | 7.363 | 37.402 | 36.351 | 4 | 0.927× |
| 25 | familiar | text | [AA](applications/text/AA/README.md) | medium | 6.662 | 5.967 | 6.816 | 6.941 | 6.408 | 6.077 | 7.288 | 32.970 | 34.531 | 0 | 0.896× |
| 26 | familiar | text | [AA](applications/text/AA/README.md) | large | 6.107 | 5.799 | 6.100 | 6.367 | 6.484 | 6.067 | 6.271 | 36.084 | 36.671 | 0 | 0.949× |
| 27 | familiar | text | [AS](applications/text/AS/README.md) | single | 6.621 | 7.191 | 6.788 | 6.815 | 6.795 | 7.008 | 7.226 | 35.076 | 36.498 | 1 | 1.025× |
| 28 | familiar | text | [AS](applications/text/AS/README.md) | medium | 6.303 | 6.247 | 6.292 | 6.200 | 6.739 | 6.349 | 6.252 | 39.439 | 35.097 | 2 | 0.984× |
| 29 | familiar | text | [AS](applications/text/AS/README.md) | large | 11.487 | 30.575 | 13.057 | 15.371 | 12.836 | 12.689 | 9.646 | 458.901 | 71.221 | 5 | 0.840× |
| 30 | familiar | text | [BJ](applications/text/BJ/README.md) | single | 7.136 | 9.194 | 8.492 | 8.042 | 7.825 | 7.769 | 7.800 | 37.543 | 38.286 | 4 | 1.089× |
| 31 | familiar | text | [BJ](applications/text/BJ/README.md) | medium | 5.774 | 6.134 | 6.293 | 6.013 | 6.782 | 6.468 | 6.145 | 35.984 | 36.013 | 2 | 1.041× |
| 32 | familiar | text | [BJ](applications/text/BJ/README.md) | large | 9.911 | 31.776 | 7.190 | 8.294 | 8.483 | 11.397 | 7.514 | 69.488 | 66.148 | 1 | 0.725× |
| 33 | familiar | text | [BT](applications/text/BT/README.md) | single | 7.146 | 7.065 | 7.079 | 7.382 | 6.852 | 7.218 | 6.862 | 39.320 | 38.679 | 3 | 0.959× |
| 34 | familiar | text | [BT](applications/text/BT/README.md) | medium | 7.000 | 7.061 | 7.274 | 7.465 | 7.051 | 7.165 | 7.384 | 38.594 | 36.868 | 3 | 1.007× |
| 35 | familiar | text | [BT](applications/text/BT/README.md) | large | 11.240 | 32.313 | 10.485 | 9.206 | 9.571 | 8.441 | 8.055 | 111.056 | 52.537 | 5 | 0.717× |
| 36 | familiar | reach | [CJ](applications/reach/CJ/README.md) | single | 6.677 | 6.665 | 7.556 | 6.904 | 7.507 | 7.046 | 7.204 | 34.611 | 36.569 | 0 | 0.998× |
| 37 | familiar | reach | [CJ](applications/reach/CJ/README.md) | medium | 8.526 | 8.853 | 8.061 | 7.902 | 7.612 | 7.980 | 8.286 | 46.359 | 46.267 | 3 | 0.893× |
| 38 | familiar | reach | [CJ](applications/reach/CJ/README.md) | large | 9.538 | 7.979 | 7.945 | 8.027 | 7.777 | 8.877 | 8.070 | 56.135 | 44.891 | 3 | 0.815× |
| 39 | familiar | reach | [G](applications/reach/G/README.md) | single | 5.827 | 5.831 | 5.891 | 5.796 | 5.731 | 5.780 | 5.535 | 31.939 | 33.532 | 5 | 0.950× |
| 40 | familiar | reach | [G](applications/reach/G/README.md) | medium | 8.287 | 9.228 | 8.678 | 8.444 | 8.943 | 7.437 | 7.930 | 45.800 | 45.925 | 4 | 0.897× |
| 41 | familiar | reach | [G](applications/reach/G/README.md) | large | 7.336 | 10.517 | 9.550 | 7.091 | 7.428 | 8.629 | 6.827 | 62.726 | 50.005 | 5 | 0.931× |
| 42 | familiar | reach | [AE](applications/reach/AE/README.md) | single | 7.416 | 7.501 | 7.228 | 6.468 | 6.337 | 8.415 | 6.292 | 33.919 | 36.163 | 5 | 0.848× |
| 43 | familiar | reach | [AE](applications/reach/AE/README.md) | medium | 6.451 | 6.680 | 6.169 | 6.200 | 6.232 | 6.202 | 5.953 | 46.663 | 37.458 | 5 | 0.923× |
| 44 | familiar | reach | [AE](applications/reach/AE/README.md) | large | 9.148 | 29.477 | 8.987 | 11.069 | 9.415 | 9.038 | 7.368 | 523.959 | 51.616 | 5 | 0.805× |
| 45 | familiar | reach | [AY](applications/reach/AY/README.md) | single | 6.427 | 7.244 | 6.463 | 7.480 | 6.915 | 6.228 | 7.547 | 34.759 | 36.593 | 4 | 0.969× |
| 46 | familiar | reach | [AY](applications/reach/AY/README.md) | medium | 6.419 | 6.997 | 6.783 | 7.047 | 7.450 | 6.703 | 6.774 | 41.202 | 39.018 | 4 | 1.044× |
| 47 | familiar | reach | [AY](applications/reach/AY/README.md) | large | 8.318 | 7.918 | 8.507 | 6.287 | 8.294 | 9.842 | 8.622 | 50.091 | 49.600 | 2 | 0.756× |
| 48 | familiar | reach | [BO](applications/reach/BO/README.md) | single | 7.705 | 7.587 | 7.285 | 8.237 | 7.255 | 7.353 | 7.611 | 39.371 | 40.175 | 3 | 0.942× |
| 49 | familiar | reach | [BO](applications/reach/BO/README.md) | medium | 8.571 | 8.969 | 8.519 | 8.645 | 8.186 | 8.923 | 8.148 | 44.666 | 45.628 | 5 | 0.951× |
| 50 | familiar | reach | [BO](applications/reach/BO/README.md) | large | 7.541 | 7.527 | 8.530 | 7.883 | 8.103 | 7.868 | 7.723 | 45.003 | 47.585 | 0 | 0.998× |
| 51 | familiar | reach | [BU](applications/reach/BU/README.md) | single | 7.227 | 7.198 | 7.460 | 7.231 | 6.976 | 7.126 | 7.051 | 38.146 | 39.074 | 3 | 0.965× |
| 52 | familiar | reach | [BU](applications/reach/BU/README.md) | medium | 7.288 | 7.489 | 7.667 | 7.615 | 7.977 | 7.154 | 6.914 | 42.928 | 41.892 | 5 | 0.949× |
| 53 | familiar | reach | [BU](applications/reach/BU/README.md) | large | 9.190 | 10.088 | 14.142 | 7.902 | 7.728 | 8.561 | 7.315 | 83.114 | 49.811 | 5 | 0.796× |
| 54 | familiar | span | [CO](applications/span/CO/README.md) | single | 8.029 | 6.509 | 7.415 | 5.926 | 6.781 | 7.162 | 8.413 | 31.442 | 35.265 | 2 | 0.738× |
| 55 | familiar | span | [CO](applications/span/CO/README.md) | medium | 5.766 | 5.457 | 6.077 | 5.380 | 6.040 | 5.705 | 5.765 | 41.774 | 34.445 | 2 | 0.933× |
| 56 | familiar | span | [CO](applications/span/CO/README.md) | large | 9.145 | 22.186 | 8.168 | 7.722 | 10.628 | 10.531 | 7.086 | 935.653 | 52.108 | 5 | 0.775× |
| 57 | familiar | span | [R](applications/span/R/README.md) | single | 7.743 | 7.202 | 7.134 | 7.828 | 6.941 | 7.954 | 7.461 | 37.635 | 38.567 | 3 | 0.896× |
| 58 | familiar | span | [R](applications/span/R/README.md) | medium | 6.996 | 7.521 | 7.794 | 7.604 | 6.786 | 7.963 | 6.202 | 34.906 | 34.393 | 5 | 0.886× |
| 59 | familiar | span | [R](applications/span/R/README.md) | large | 7.843 | 7.280 | 7.620 | 8.196 | 8.238 | 7.522 | 7.530 | 43.514 | 43.506 | 0 | 0.928× |
| 60 | familiar | span | [AM](applications/span/AM/README.md) | single | 6.380 | 6.315 | 6.189 | 6.932 | 6.318 | 6.346 | 6.412 | 33.836 | 34.286 | 1 | 0.970× |
| 61 | familiar | span | [AM](applications/span/AM/README.md) | medium | 7.843 | 7.609 | 7.493 | 7.627 | 7.367 | 8.237 | 7.945 | 39.776 | 40.854 | 3 | 0.939× |
| 62 | familiar | span | [AM](applications/span/AM/README.md) | large | 6.411 | 6.228 | 7.258 | 6.203 | 6.158 | 6.647 | 5.934 | 47.204 | 41.805 | 5 | 0.926× |
| 63 | familiar | span | [BD](applications/span/BD/README.md) | single | 7.204 | 7.849 | 6.559 | 7.901 | 7.708 | 7.219 | 7.004 | 39.515 | 40.209 | 1 | 0.910× |
| 64 | familiar | span | [BD](applications/span/BD/README.md) | medium | 5.773 | 5.982 | 5.704 | 7.990 | 6.308 | 8.463 | 6.668 | 35.336 | 36.126 | 1 | 0.988× |
| 65 | familiar | span | [BD](applications/span/BD/README.md) | large | 15.489 | 9.939 | 7.727 | 10.145 | 8.527 | 10.167 | 8.875 | 162.529 | 48.420 | 1 | 0.499× |
| 66 | familiar | span | [BP](applications/span/BP/README.md) | single | 6.367 | 7.015 | 6.378 | 6.457 | 7.012 | 6.452 | 6.405 | 35.737 | 35.875 | 1 | 1.002× |
| 67 | familiar | span | [BP](applications/span/BP/README.md) | medium | 7.467 | 8.283 | 7.314 | 7.915 | 8.649 | 8.794 | 8.658 | 42.887 | 41.932 | 1 | 0.979× |
| 68 | familiar | span | [BP](applications/span/BP/README.md) | large | 10.123 | 13.669 | 11.389 | 10.049 | 9.496 | 10.263 | 9.993 | 370.946 | 49.709 | 3 | 0.938× |
| 69 | familiar | span | [BW](applications/span/BW/README.md) | single | 5.622 | 5.578 | 5.677 | 5.795 | 5.640 | 5.767 | 5.844 | 30.424 | 32.994 | 0 | 0.992× |
| 70 | familiar | span | [BW](applications/span/BW/README.md) | medium | 5.797 | 6.102 | 5.687 | 6.347 | 5.650 | 5.715 | 7.460 | 33.036 | 32.125 | 3 | 0.975× |
| 71 | familiar | span | [BW](applications/span/BW/README.md) | large | 6.006 | 6.224 | 6.311 | 5.822 | 5.809 | 6.054 | 6.210 | 45.003 | 36.391 | 3 | 0.967× |
| 72 | new | rect | [AS](new/AS/README.md) | single | 6.003 | 6.768 | 6.576 | 6.384 | 6.403 | 6.439 | 6.634 | 34.403 | 34.306 | 2 | 1.063× |
| 73 | new | rect | [AS](new/AS/README.md) | medium | 6.904 | 7.265 | 7.099 | 7.297 | 6.358 | 7.295 | 6.715 | 38.383 | 35.716 | 3 | 0.921× |
| 74 | new | rect | [AS](new/AS/README.md) | large | 11.390 | 15.844 | 12.799 | 9.868 | 11.463 | 12.378 | 8.505 | 344.877 | 61.002 | 5 | 0.747× |
| 75 | new | rect | [BJ](new/BJ/README.md) | single | 5.839 | 6.071 | 5.592 | 6.604 | 6.250 | 6.498 | 5.639 | 35.693 | 34.809 | 1 | 0.958× |
| 76 | new | rect | [BJ](new/BJ/README.md) | medium | 8.041 | 7.097 | 7.957 | 8.179 | 8.179 | 7.749 | 8.166 | 45.282 | 39.048 | 0 | 0.883× |
| 77 | new | rect | [BJ](new/BJ/README.md) | large | 11.701 | 13.263 | 10.166 | 9.076 | 9.955 | 11.812 | 10.946 | 123.647 | 55.557 | 2 | 0.776× |
| 78 | new | rect | [BT](new/BT/README.md) | single | 6.201 | 6.919 | 6.888 | 6.679 | 7.094 | 6.828 | 6.370 | 34.866 | 36.730 | 5 | 1.027× |
| 79 | new | rect | [BT](new/BT/README.md) | medium | 7.746 | 6.090 | 6.417 | 6.387 | 6.488 | 6.396 | 5.926 | 44.904 | 34.234 | 5 | 0.765× |
| 80 | new | rect | [BT](new/BT/README.md) | large | 9.688 | 22.260 | 9.109 | 9.192 | 11.976 | 11.673 | 14.020 | 571.285 | 54.698 | 1 | 0.940× |
| 81 | new | rect | [CI](new/CI/README.md) | single | 7.267 | 7.155 | 7.229 | 7.057 | 7.095 | 7.221 | 6.821 | 36.268 | 37.817 | 5 | 0.939× |
| 82 | new | rect | [CI](new/CI/README.md) | medium | 7.557 | 7.606 | 6.638 | 7.873 | 6.283 | 8.750 | 6.676 | 49.779 | 38.031 | 3 | 0.831× |
| 83 | new | rect | [CI](new/CI/README.md) | large | 8.097 | 11.626 | 8.453 | 6.750 | 6.944 | 9.180 | 7.194 | 294.190 | 45.139 | 2 | 0.834× |
| 84 | new | rect | [D](new/D/README.md) | single | 6.221 | 6.218 | 6.135 | 6.621 | 5.986 | 6.006 | 6.035 | 32.770 | 33.668 | 3 | 0.962× |
| 85 | new | rect | [D](new/D/README.md) | medium | 6.400 | 6.209 | 6.340 | 7.733 | 6.942 | 6.396 | 6.365 | 40.644 | 39.614 | 0 | 0.970× |
| 86 | new | rect | [D](new/D/README.md) | large | 9.948 | 12.575 | 9.742 | 11.873 | 11.078 | 8.422 | 8.136 | 119.240 | 62.443 | 5 | 0.818× |
| 87 | new | rect | [AA](new/AA/README.md) | single | 5.450 | 5.427 | 5.545 | 5.776 | 5.439 | 5.433 | 5.643 | 32.370 | 33.045 | 0 | 0.996× |
| 88 | new | rect | [AA](new/AA/README.md) | medium | 7.727 | 7.166 | 9.063 | 7.391 | 8.144 | 9.899 | 8.496 | 68.728 | 54.335 | 0 | 0.927× |
| 89 | new | rect | [AA](new/AA/README.md) | large | 11.525 | 24.327 | 11.884 | 11.142 | 11.171 | 11.927 | 14.963 | 469.137 | 58.520 | 2 | 0.967× |
| 90 | new | text | [AY](new/AY/README.md) | single | 7.709 | 8.044 | 7.959 | 7.300 | 6.768 | 7.692 | 7.136 | 35.615 | 38.909 | 3 | 0.878× |
| 91 | new | text | [AY](new/AY/README.md) | medium | 5.965 | 6.547 | 6.886 | 5.907 | 6.887 | 6.800 | 6.816 | 35.527 | 35.760 | 2 | 0.990× |
| 92 | new | text | [AY](new/AY/README.md) | large | 8.969 | 18.270 | 9.165 | 7.277 | 7.626 | 9.283 | 7.611 | 54.737 | 43.893 | 2 | 0.811× |
| 93 | new | text | [BO](new/BO/README.md) | single | 8.363 | 8.702 | 7.521 | 7.316 | 6.967 | 6.875 | 7.390 | 38.011 | 40.849 | 4 | 0.822× |
| 94 | new | text | [BO](new/BO/README.md) | medium | 7.356 | 7.934 | 7.680 | 7.774 | 8.285 | 7.902 | 7.454 | 39.743 | 39.316 | 5 | 1.013× |
| 95 | new | text | [BO](new/BO/README.md) | large | 11.758 | 37.031 | 15.139 | 14.642 | 10.752 | 11.920 | 11.657 | 184.575 | 75.910 | 3 | 0.914× |
| 96 | new | text | [BU](new/BU/README.md) | single | 7.794 | 7.176 | 7.359 | 8.011 | 7.248 | 7.986 | 7.413 | 39.841 | 39.573 | 0 | 0.921× |
| 97 | new | text | [BU](new/BU/README.md) | medium | 7.412 | 6.436 | 5.857 | 6.126 | 6.248 | 5.976 | 6.298 | 37.587 | 35.839 | 1 | 0.790× |
| 98 | new | text | [BU](new/BU/README.md) | large | 9.760 | 17.187 | 8.921 | 7.321 | 10.035 | 9.623 | 8.389 | 78.628 | 50.235 | 2 | 0.750× |
| 99 | new | text | [CJ](new/CJ/README.md) | single | 5.958 | 6.818 | 6.702 | 7.736 | 6.896 | 5.808 | 6.501 | 36.198 | 39.081 | 4 | 0.975× |
| 100 | new | text | [CJ](new/CJ/README.md) | medium | 6.918 | 7.583 | 7.351 | 6.283 | 7.297 | 7.402 | 6.956 | 35.833 | 35.855 | 2 | 0.908× |
| 101 | new | text | [CJ](new/CJ/README.md) | large | 6.514 | 19.452 | 6.928 | 6.996 | 8.533 | 7.116 | 7.855 | 51.669 | 40.610 | 1 | 1.063× |
| 102 | new | text | [G](new/G/README.md) | single | 7.577 | 5.871 | 6.166 | 5.983 | 6.431 | 5.822 | 5.748 | 33.548 | 38.029 | 5 | 0.759× |
| 103 | new | text | [G](new/G/README.md) | medium | 6.533 | 6.576 | 5.547 | 6.020 | 5.962 | 5.937 | 6.489 | 33.877 | 35.173 | 1 | 0.849× |
| 104 | new | text | [G](new/G/README.md) | large | 8.332 | 9.482 | 8.493 | 7.022 | 13.000 | 8.415 | 7.163 | 45.120 | 50.348 | 2 | 0.843× |
| 105 | new | text | [AE](new/AE/README.md) | single | 6.606 | 6.656 | 6.430 | 6.076 | 6.235 | 6.216 | 6.446 | 33.556 | 33.820 | 2 | 0.920× |
| 106 | new | text | [AE](new/AE/README.md) | medium | 6.670 | 6.499 | 7.163 | 6.786 | 6.884 | 6.263 | 6.363 | 37.014 | 36.790 | 4 | 0.939× |
| 107 | new | text | [AE](new/AE/README.md) | large | 8.307 | 15.334 | 7.561 | 8.339 | 10.885 | 9.037 | 9.652 | 57.540 | 42.383 | 1 | 0.910× |
| 108 | new | reach | [BD](new/BD/README.md) | single | 7.312 | 6.881 | 7.190 | 7.165 | 6.766 | 7.593 | 7.841 | 37.735 | 37.664 | 3 | 0.925× |
| 109 | new | reach | [BD](new/BD/README.md) | medium | 8.742 | 7.473 | 7.513 | 7.673 | 6.997 | 8.506 | 8.029 | 43.279 | 41.279 | 3 | 0.800× |
| 110 | new | reach | [BD](new/BD/README.md) | large | 8.870 | 7.354 | 7.902 | 8.211 | 9.274 | 8.759 | 8.324 | 47.350 | 48.903 | 0 | 0.829× |
| 111 | new | reach | [BP](new/BP/README.md) | single | 7.407 | 6.493 | 7.113 | 6.911 | 6.897 | 7.321 | 6.792 | 38.383 | 37.804 | 0 | 0.877× |
| 112 | new | reach | [BP](new/BP/README.md) | medium | 7.571 | 8.996 | 9.717 | 8.839 | 9.254 | 8.153 | 6.802 | 47.766 | 42.536 | 5 | 0.898× |
| 113 | new | reach | [BP](new/BP/README.md) | large | 11.280 | 67.734 | 30.254 | 11.811 | 10.949 | 11.221 | 12.102 | 997.944 | 63.419 | 3 | 0.971× |
| 114 | new | reach | [BW](new/BW/README.md) | single | 5.977 | 5.822 | 5.609 | 5.993 | 5.904 | 7.283 | 6.424 | 31.797 | 31.977 | 1 | 0.939× |
| 115 | new | reach | [BW](new/BW/README.md) | medium | 7.875 | 8.400 | 7.632 | 8.566 | 7.614 | 8.334 | 8.708 | 46.296 | 47.158 | 3 | 0.967× |
| 116 | new | reach | [BW](new/BW/README.md) | large | 9.057 | 9.218 | 6.980 | 6.816 | 8.960 | 14.194 | 8.985 | 102.063 | 49.564 | 2 | 0.753× |
| 117 | new | reach | [CO](new/CO/README.md) | single | 7.166 | 6.654 | 5.939 | 6.103 | 7.403 | 6.637 | 5.898 | 36.599 | 39.228 | 5 | 0.823× |
| 118 | new | reach | [CO](new/CO/README.md) | medium | 8.486 | 6.334 | 5.995 | 6.295 | 7.845 | 6.318 | 6.990 | 34.791 | 40.526 | 1 | 0.707× |
| 119 | new | reach | [CO](new/CO/README.md) | large | 6.832 | 6.861 | 6.122 | 7.776 | 6.919 | 8.330 | 6.785 | 44.733 | 42.728 | 1 | 0.896× |
| 120 | new | reach | [R](new/R/README.md) | single | 9.153 | 8.049 | 8.227 | 7.674 | 9.649 | 8.913 | 6.959 | 50.000 | 52.860 | 5 | 0.760× |
| 121 | new | reach | [R](new/R/README.md) | medium | 8.391 | 8.385 | 6.148 | 6.007 | 7.539 | 8.421 | 9.672 | 39.525 | 45.553 | 2 | 0.716× |
| 122 | new | reach | [R](new/R/README.md) | large | 9.278 | 9.810 | 8.916 | 8.822 | 8.714 | 9.146 | 6.854 | 47.600 | 47.057 | 5 | 0.739× |
| 123 | new | reach | [AM](new/AM/README.md) | single | 7.240 | 6.205 | 6.463 | 6.702 | 6.444 | 5.789 | 6.285 | 36.123 | 37.585 | 4 | 0.799× |
| 124 | new | reach | [AM](new/AM/README.md) | medium | 6.994 | 6.862 | 6.120 | 6.668 | 6.518 | 7.093 | 6.816 | 41.237 | 51.141 | 1 | 0.875× |
| 125 | new | reach | [AM](new/AM/README.md) | large | 7.861 | 7.811 | 6.437 | 6.631 | 7.976 | 6.315 | 6.482 | 52.328 | 44.257 | 4 | 0.803× |
| 126 | new | span | [BH](new/BH/README.md) | single | 6.452 | 6.698 | 6.894 | 6.486 | 6.473 | 6.671 | 6.786 | 35.272 | 36.439 | 3 | 1.003× |
| 127 | new | span | [BH](new/BH/README.md) | medium | 6.837 | 6.952 | 6.269 | 6.298 | 7.587 | 6.390 | 6.695 | 38.564 | 37.773 | 1 | 0.917× |
| 128 | new | span | [BH](new/BH/README.md) | large | 8.186 | 8.538 | 8.919 | 9.178 | 7.663 | 6.725 | 8.455 | 63.069 | 43.032 | 4 | 0.822× |
| 129 | new | span | [BQ](new/BQ/README.md) | single | 6.430 | 7.761 | 7.331 | 6.406 | 7.418 | 8.335 | 7.671 | 34.767 | 38.450 | 2 | 0.996× |
| 130 | new | span | [BQ](new/BQ/README.md) | medium | 6.379 | 6.583 | 6.519 | 6.872 | 6.912 | 6.130 | 6.808 | 36.137 | 38.153 | 4 | 0.961× |
| 131 | new | span | [BQ](new/BQ/README.md) | large | 8.773 | 8.908 | 7.732 | 8.684 | 8.186 | 8.787 | 8.498 | 55.286 | 46.660 | 1 | 0.881× |
| 132 | new | span | [BY](new/BY/README.md) | single | 6.719 | 6.011 | 5.747 | 6.067 | 6.106 | 5.799 | 6.162 | 32.649 | 33.389 | 1 | 0.855× |
| 133 | new | span | [BY](new/BY/README.md) | medium | 6.695 | 8.230 | 6.564 | 7.698 | 6.722 | 6.156 | 6.466 | 39.613 | 39.013 | 4 | 0.919× |
| 134 | new | span | [BY](new/BY/README.md) | large | 8.126 | 10.745 | 7.533 | 8.615 | 7.130 | 8.499 | 7.767 | 70.078 | 46.459 | 3 | 0.878× |
| 135 | new | span | [CR](new/CR/README.md) | single | 6.318 | 6.910 | 6.568 | 6.224 | 6.179 | 6.856 | 7.169 | 37.197 | 36.933 | 3 | 0.978× |
| 136 | new | span | [CR](new/CR/README.md) | medium | 5.756 | 6.987 | 7.814 | 7.928 | 6.191 | 7.092 | 7.629 | 40.793 | 36.586 | 3 | 1.075× |
| 137 | new | span | [CR](new/CR/README.md) | large | 6.528 | 6.483 | 5.847 | 5.974 | 6.325 | 6.220 | 6.027 | 41.858 | 38.057 | 1 | 0.896× |
| 138 | new | span | [V](new/V/README.md) | single | 7.572 | 7.929 | 7.622 | 6.784 | 7.162 | 7.590 | 7.364 | 38.184 | 38.328 | 2 | 0.896× |
| 139 | new | span | [V](new/V/README.md) | medium | 6.391 | 7.104 | 6.313 | 6.913 | 6.432 | 7.801 | 8.231 | 37.922 | 35.450 | 1 | 0.988× |
| 140 | new | span | [V](new/V/README.md) | large | 6.127 | 6.495 | 6.169 | 7.134 | 6.403 | 6.604 | 6.229 | 38.406 | 40.922 | 1 | 1.007× |
| 141 | new | span | [AN](new/AN/README.md) | single | 6.379 | 6.867 | 6.933 | 6.765 | 6.765 | 7.041 | 6.690 | 35.808 | 37.547 | 5 | 1.049× |
| 142 | new | span | [AN](new/AN/README.md) | medium | 6.967 | 8.061 | 7.372 | 7.416 | 7.872 | 7.058 | 7.457 | 38.427 | 39.669 | 4 | 1.013× |
| 143 | new | span | [AN](new/AN/README.md) | large | 8.999 | 7.082 | 7.770 | 8.369 | 8.045 | 8.598 | 8.031 | 50.178 | 45.422 | 0 | 0.787× |

## All jobs in pass 2

Complete process medians in milliseconds. The last two columns identify the fastest alternative and its ratio to automatic selection.

| # | Set | Family | Job | Size | A | 0 | 1 | 2 | 3 | 4 | 5 | P | F | Best | Ratio |
| ---: | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | familiar | rect | [CR](applications/rect/CR/README.md) | single | 7.958 | 8.417 | 8.056 | 8.447 | 7.604 | 8.569 | 7.745 | 36.492 | 37.030 | 3 | 0.956× |
| 1 | familiar | rect | [CR](applications/rect/CR/README.md) | medium | 10.732 | 10.011 | 8.798 | 8.587 | 9.979 | 11.623 | 9.023 | 74.388 | 41.849 | 2 | 0.800× |
| 2 | familiar | rect | [CR](applications/rect/CR/README.md) | large | 11.560 | 77.788 | 18.379 | 18.759 | 13.836 | 13.183 | 14.826 | 3983.985 | 78.017 | 4 | 1.140× |
| 3 | familiar | rect | [V](applications/rect/V/README.md) | single | 6.321 | 6.021 | 6.466 | 6.351 | 5.689 | 6.071 | 8.742 | 32.965 | 37.010 | 3 | 0.900× |
| 4 | familiar | rect | [V](applications/rect/V/README.md) | medium | 7.908 | 7.297 | 7.622 | 6.710 | 7.552 | 6.714 | 7.848 | 33.556 | 35.489 | 2 | 0.848× |
| 5 | familiar | rect | [V](applications/rect/V/README.md) | large | 8.835 | 6.145 | 6.077 | 6.165 | 6.141 | 6.400 | 5.750 | 37.971 | 37.377 | 5 | 0.651× |
| 6 | familiar | rect | [AN](applications/rect/AN/README.md) | single | 9.798 | 9.556 | 8.909 | 8.485 | 10.833 | 8.966 | 10.652 | 43.947 | 40.014 | 2 | 0.866× |
| 7 | familiar | rect | [AN](applications/rect/AN/README.md) | medium | 5.854 | 6.049 | 5.854 | 5.978 | 6.009 | 6.072 | 6.151 | 31.924 | 31.872 | 1 | 1.000× |
| 8 | familiar | rect | [AN](applications/rect/AN/README.md) | large | 7.565 | 9.049 | 7.924 | 6.918 | 8.267 | 9.428 | 7.133 | 45.610 | 45.717 | 2 | 0.914× |
| 9 | familiar | rect | [BH](applications/rect/BH/README.md) | single | 6.448 | 6.730 | 6.678 | 6.367 | 6.488 | 6.122 | 6.517 | 30.038 | 32.807 | 4 | 0.949× |
| 10 | familiar | rect | [BH](applications/rect/BH/README.md) | medium | 7.524 | 7.001 | 6.707 | 7.466 | 7.190 | 6.364 | 7.219 | 34.495 | 37.479 | 4 | 0.846× |
| 11 | familiar | rect | [BH](applications/rect/BH/README.md) | large | 9.252 | 11.078 | 8.124 | 8.575 | 9.453 | 6.780 | 7.567 | 133.540 | 42.350 | 4 | 0.733× |
| 12 | familiar | rect | [BQ](applications/rect/BQ/README.md) | single | 8.278 | 8.471 | 8.013 | 8.414 | 8.568 | 7.731 | 8.009 | 34.986 | 39.450 | 4 | 0.934× |
| 13 | familiar | rect | [BQ](applications/rect/BQ/README.md) | medium | 8.604 | 7.002 | 7.467 | 6.750 | 9.764 | 6.478 | 8.618 | 36.710 | 38.217 | 4 | 0.753× |
| 14 | familiar | rect | [BQ](applications/rect/BQ/README.md) | large | 10.181 | 21.409 | 9.677 | 11.948 | 12.312 | 11.174 | 12.105 | 305.382 | 52.026 | 1 | 0.950× |
| 15 | familiar | rect | [BY](applications/rect/BY/README.md) | single | 6.960 | 6.731 | 6.518 | 7.218 | 5.933 | 7.196 | 5.607 | 35.200 | 33.209 | 5 | 0.806× |
| 16 | familiar | rect | [BY](applications/rect/BY/README.md) | medium | 7.259 | 7.110 | 7.101 | 8.204 | 7.780 | 8.119 | 7.286 | 41.537 | 34.688 | 1 | 0.978× |
| 17 | familiar | rect | [BY](applications/rect/BY/README.md) | large | 11.569 | 24.153 | 9.330 | 9.410 | 11.270 | 9.604 | 12.163 | 572.565 | 47.962 | 1 | 0.806× |
| 18 | familiar | text | [CI](applications/text/CI/README.md) | single | 7.097 | 6.506 | 6.081 | 5.630 | 6.044 | 5.640 | 6.342 | 32.662 | 38.712 | 2 | 0.793× |
| 19 | familiar | text | [CI](applications/text/CI/README.md) | medium | 7.592 | 8.305 | 7.810 | 7.853 | 8.608 | 7.626 | 7.736 | 36.976 | 36.745 | 4 | 1.004× |
| 20 | familiar | text | [CI](applications/text/CI/README.md) | large | 9.777 | 42.966 | 6.465 | 8.124 | 11.108 | 11.189 | 9.843 | 142.643 | 48.467 | 1 | 0.661× |
| 21 | familiar | text | [D](applications/text/D/README.md) | single | 5.694 | 6.110 | 5.458 | 5.992 | 5.822 | 7.139 | 6.228 | 31.062 | 31.777 | 1 | 0.959× |
| 22 | familiar | text | [D](applications/text/D/README.md) | medium | 7.624 | 7.880 | 7.696 | 7.302 | 8.761 | 8.182 | 8.737 | 35.500 | 38.680 | 2 | 0.958× |
| 23 | familiar | text | [D](applications/text/D/README.md) | large | 10.096 | 18.624 | 8.283 | 13.281 | 7.540 | 10.991 | 9.188 | 62.710 | 73.918 | 3 | 0.747× |
| 24 | familiar | text | [AA](applications/text/AA/README.md) | single | 6.910 | 5.778 | 6.930 | 6.312 | 5.805 | 6.751 | 6.088 | 31.677 | 31.245 | 0 | 0.836× |
| 25 | familiar | text | [AA](applications/text/AA/README.md) | medium | 5.831 | 6.416 | 6.413 | 5.695 | 7.889 | 6.294 | 6.948 | 32.281 | 34.185 | 2 | 0.977× |
| 26 | familiar | text | [AA](applications/text/AA/README.md) | large | 8.240 | 8.062 | 8.007 | 9.094 | 8.575 | 8.270 | 8.794 | 38.322 | 39.958 | 1 | 0.972× |
| 27 | familiar | text | [AS](applications/text/AS/README.md) | single | 6.220 | 6.324 | 5.586 | 5.738 | 5.622 | 5.613 | 5.439 | 28.316 | 28.376 | 5 | 0.874× |
| 28 | familiar | text | [AS](applications/text/AS/README.md) | medium | 5.742 | 5.848 | 6.107 | 8.308 | 5.823 | 7.211 | 8.243 | 44.267 | 36.355 | 3 | 1.014× |
| 29 | familiar | text | [AS](applications/text/AS/README.md) | large | 12.251 | 32.146 | 13.734 | 10.838 | 14.018 | 13.206 | 11.439 | 383.026 | 63.020 | 2 | 0.885× |
| 30 | familiar | text | [BJ](applications/text/BJ/README.md) | single | 7.021 | 7.101 | 7.040 | 7.421 | 7.364 | 7.913 | 7.393 | 35.221 | 34.366 | 1 | 1.003× |
| 31 | familiar | text | [BJ](applications/text/BJ/README.md) | medium | 7.485 | 7.283 | 7.652 | 6.986 | 6.200 | 6.049 | 6.437 | 32.944 | 34.447 | 4 | 0.808× |
| 32 | familiar | text | [BJ](applications/text/BJ/README.md) | large | 7.426 | 32.131 | 10.879 | 7.658 | 8.083 | 8.242 | 7.578 | 61.134 | 52.401 | 5 | 1.021× |
| 33 | familiar | text | [BT](applications/text/BT/README.md) | single | 5.464 | 6.231 | 5.954 | 6.106 | 6.185 | 5.948 | 6.332 | 30.620 | 29.942 | 4 | 1.089× |
| 34 | familiar | text | [BT](applications/text/BT/README.md) | medium | 7.304 | 7.603 | 7.307 | 7.657 | 7.022 | 7.223 | 6.652 | 34.836 | 34.857 | 5 | 0.911× |
| 35 | familiar | text | [BT](applications/text/BT/README.md) | large | 12.250 | 31.215 | 10.588 | 10.549 | 10.026 | 9.666 | 9.339 | 101.548 | 45.106 | 5 | 0.762× |
| 36 | familiar | reach | [CJ](applications/reach/CJ/README.md) | single | 7.602 | 6.678 | 7.169 | 7.372 | 7.258 | 6.902 | 7.204 | 36.084 | 34.731 | 0 | 0.878× |
| 37 | familiar | reach | [CJ](applications/reach/CJ/README.md) | medium | 8.148 | 8.585 | 7.442 | 9.747 | 7.948 | 8.378 | 7.963 | 40.798 | 45.005 | 1 | 0.913× |
| 38 | familiar | reach | [CJ](applications/reach/CJ/README.md) | large | 8.996 | 9.264 | 9.398 | 8.856 | 11.217 | 8.978 | 9.632 | 56.466 | 47.362 | 2 | 0.984× |
| 39 | familiar | reach | [G](applications/reach/G/README.md) | single | 7.907 | 7.110 | 7.606 | 7.620 | 7.327 | 7.974 | 7.833 | 34.907 | 35.398 | 0 | 0.899× |
| 40 | familiar | reach | [G](applications/reach/G/README.md) | medium | 9.261 | 7.574 | 8.248 | 8.316 | 7.813 | 9.008 | 7.035 | 41.546 | 38.766 | 5 | 0.760× |
| 41 | familiar | reach | [G](applications/reach/G/README.md) | large | 9.188 | 10.243 | 9.747 | 8.799 | 9.036 | 9.263 | 8.314 | 58.784 | 49.591 | 5 | 0.905× |
| 42 | familiar | reach | [AE](applications/reach/AE/README.md) | single | 6.163 | 5.450 | 5.906 | 5.681 | 5.710 | 5.553 | 5.639 | 31.393 | 30.026 | 0 | 0.884× |
| 43 | familiar | reach | [AE](applications/reach/AE/README.md) | medium | 10.549 | 9.512 | 6.579 | 8.339 | 7.339 | 8.542 | 6.612 | 51.391 | 42.910 | 1 | 0.624× |
| 44 | familiar | reach | [AE](applications/reach/AE/README.md) | large | 13.178 | 29.299 | 8.847 | 8.118 | 9.529 | 12.867 | 8.961 | 391.020 | 47.020 | 2 | 0.616× |
| 45 | familiar | reach | [AY](applications/reach/AY/README.md) | single | 7.218 | 7.686 | 6.710 | 6.880 | 8.544 | 7.394 | 7.230 | 33.514 | 32.488 | 1 | 0.930× |
| 46 | familiar | reach | [AY](applications/reach/AY/README.md) | medium | 6.407 | 6.199 | 10.876 | 5.789 | 6.029 | 6.957 | 6.214 | 36.655 | 42.450 | 2 | 0.904× |
| 47 | familiar | reach | [AY](applications/reach/AY/README.md) | large | 8.297 | 8.422 | 9.859 | 8.854 | 7.995 | 8.510 | 8.309 | 46.715 | 45.878 | 3 | 0.964× |
| 48 | familiar | reach | [BO](applications/reach/BO/README.md) | single | 5.865 | 5.492 | 5.621 | 6.016 | 5.464 | 5.887 | 5.567 | 28.949 | 29.135 | 3 | 0.932× |
| 49 | familiar | reach | [BO](applications/reach/BO/README.md) | medium | 7.959 | 8.197 | 7.994 | 6.941 | 7.509 | 8.000 | 6.702 | 38.899 | 36.745 | 5 | 0.842× |
| 50 | familiar | reach | [BO](applications/reach/BO/README.md) | large | 8.212 | 7.293 | 8.926 | 9.272 | 8.343 | 9.205 | 9.122 | 43.747 | 46.190 | 0 | 0.888× |
| 51 | familiar | reach | [BU](applications/reach/BU/README.md) | single | 7.045 | 6.763 | 6.432 | 6.722 | 6.598 | 6.492 | 6.515 | 33.164 | 33.332 | 1 | 0.913× |
| 52 | familiar | reach | [BU](applications/reach/BU/README.md) | medium | 9.949 | 9.901 | 9.328 | 8.473 | 6.879 | 7.376 | 9.303 | 44.294 | 42.334 | 3 | 0.691× |
| 53 | familiar | reach | [BU](applications/reach/BU/README.md) | large | 6.988 | 10.950 | 12.972 | 8.735 | 7.096 | 7.540 | 7.385 | 84.428 | 59.031 | 3 | 1.015× |
| 54 | familiar | span | [CO](applications/span/CO/README.md) | single | 6.418 | 6.004 | 6.308 | 6.990 | 5.741 | 5.971 | 5.668 | 31.886 | 30.388 | 5 | 0.883× |
| 55 | familiar | span | [CO](applications/span/CO/README.md) | medium | 8.823 | 9.103 | 8.395 | 6.890 | 7.570 | 8.088 | 8.136 | 46.383 | 37.924 | 2 | 0.781× |
| 56 | familiar | span | [CO](applications/span/CO/README.md) | large | 10.750 | 24.470 | 11.693 | 11.025 | 8.493 | 9.748 | 10.439 | 964.616 | 46.147 | 3 | 0.790× |
| 57 | familiar | span | [R](applications/span/R/README.md) | single | 7.866 | 7.121 | 7.556 | 7.380 | 7.240 | 7.338 | 7.752 | 35.563 | 35.686 | 0 | 0.905× |
| 58 | familiar | span | [R](applications/span/R/README.md) | medium | 8.125 | 7.792 | 8.037 | 9.210 | 7.451 | 6.744 | 8.379 | 35.509 | 37.481 | 4 | 0.830× |
| 59 | familiar | span | [R](applications/span/R/README.md) | large | 7.943 | 7.297 | 7.856 | 7.653 | 8.699 | 7.838 | 7.664 | 38.655 | 39.633 | 0 | 0.919× |
| 60 | familiar | span | [AM](applications/span/AM/README.md) | single | 7.503 | 6.304 | 6.419 | 6.561 | 6.798 | 5.899 | 6.345 | 32.797 | 31.486 | 4 | 0.786× |
| 61 | familiar | span | [AM](applications/span/AM/README.md) | medium | 5.538 | 5.460 | 7.617 | 8.234 | 5.651 | 6.649 | 6.396 | 30.508 | 32.446 | 0 | 0.986× |
| 62 | familiar | span | [AM](applications/span/AM/README.md) | large | 6.207 | 6.285 | 7.019 | 6.534 | 6.050 | 6.168 | 5.862 | 42.806 | 37.802 | 5 | 0.944× |
| 63 | familiar | span | [BD](applications/span/BD/README.md) | single | 9.653 | 5.968 | 5.576 | 6.039 | 5.894 | 8.916 | 5.899 | 29.448 | 32.641 | 1 | 0.578× |
| 64 | familiar | span | [BD](applications/span/BD/README.md) | medium | 8.299 | 6.996 | 7.209 | 6.973 | 7.546 | 6.982 | 6.672 | 42.037 | 40.020 | 5 | 0.804× |
| 65 | familiar | span | [BD](applications/span/BD/README.md) | large | 10.082 | 12.225 | 11.036 | 10.271 | 7.404 | 11.074 | 8.769 | 166.636 | 44.083 | 3 | 0.734× |
| 66 | familiar | span | [BP](applications/span/BP/README.md) | single | 5.711 | 7.292 | 6.405 | 10.397 | 7.679 | 8.089 | 7.306 | 35.039 | 33.081 | 1 | 1.122× |
| 67 | familiar | span | [BP](applications/span/BP/README.md) | medium | 6.210 | 6.479 | 6.023 | 5.970 | 6.142 | 6.042 | 6.678 | 33.414 | 31.621 | 2 | 0.961× |
| 68 | familiar | span | [BP](applications/span/BP/README.md) | large | 10.652 | 15.173 | 10.354 | 11.969 | 9.153 | 17.247 | 9.049 | 377.460 | 46.531 | 5 | 0.850× |
| 69 | familiar | span | [BW](applications/span/BW/README.md) | single | 7.582 | 7.380 | 7.606 | 8.551 | 8.239 | 8.829 | 7.654 | 34.458 | 35.783 | 0 | 0.973× |
| 70 | familiar | span | [BW](applications/span/BW/README.md) | medium | 7.988 | 8.552 | 8.073 | 9.563 | 7.201 | 6.828 | 7.431 | 36.451 | 37.592 | 4 | 0.855× |
| 71 | familiar | span | [BW](applications/span/BW/README.md) | large | 8.519 | 6.621 | 6.816 | 6.114 | 7.116 | 7.719 | 7.315 | 45.647 | 37.297 | 2 | 0.718× |
| 72 | new | rect | [AS](new/AS/README.md) | single | 6.658 | 6.184 | 6.835 | 6.688 | 6.946 | 6.999 | 6.165 | 34.783 | 33.869 | 5 | 0.926× |
| 73 | new | rect | [AS](new/AS/README.md) | medium | 6.471 | 7.081 | 6.449 | 6.324 | 5.974 | 6.628 | 6.751 | 33.125 | 31.153 | 3 | 0.923× |
| 74 | new | rect | [AS](new/AS/README.md) | large | 11.140 | 17.792 | 12.323 | 19.429 | 11.846 | 12.096 | 13.089 | 231.370 | 53.400 | 3 | 1.063× |
| 75 | new | rect | [BJ](new/BJ/README.md) | single | 7.014 | 8.448 | 7.100 | 7.692 | 6.172 | 6.616 | 7.215 | 31.717 | 32.039 | 3 | 0.880× |
| 76 | new | rect | [BJ](new/BJ/README.md) | medium | 7.716 | 8.230 | 8.049 | 6.053 | 7.981 | 7.814 | 7.402 | 38.160 | 40.574 | 2 | 0.785× |
| 77 | new | rect | [BJ](new/BJ/README.md) | large | 10.655 | 14.095 | 13.725 | 12.191 | 14.220 | 9.003 | 8.751 | 102.287 | 50.059 | 5 | 0.821× |
| 78 | new | rect | [BT](new/BT/README.md) | single | 7.147 | 7.397 | 7.777 | 7.990 | 7.923 | 7.228 | 7.178 | 33.737 | 37.560 | 5 | 1.004× |
| 79 | new | rect | [BT](new/BT/README.md) | medium | 7.542 | 9.605 | 8.102 | 8.091 | 8.176 | 6.351 | 6.220 | 40.933 | 37.500 | 5 | 0.825× |
| 80 | new | rect | [BT](new/BT/README.md) | large | 11.624 | 18.337 | 10.440 | 7.507 | 10.044 | 8.556 | 8.361 | 422.868 | 51.508 | 2 | 0.646× |
| 81 | new | rect | [CI](new/CI/README.md) | single | 6.823 | 7.433 | 6.858 | 6.993 | 6.970 | 6.731 | 7.012 | 32.771 | 35.347 | 4 | 0.986× |
| 82 | new | rect | [CI](new/CI/README.md) | medium | 6.683 | 8.776 | 7.412 | 7.566 | 8.954 | 6.604 | 5.883 | 44.131 | 38.406 | 5 | 0.880× |
| 83 | new | rect | [CI](new/CI/README.md) | large | 11.103 | 17.264 | 16.307 | 10.542 | 10.842 | 10.138 | 11.597 | 196.227 | 50.860 | 4 | 0.913× |
| 84 | new | rect | [D](new/D/README.md) | single | 7.037 | 6.962 | 7.608 | 6.371 | 6.887 | 7.819 | 6.203 | 34.707 | 36.902 | 5 | 0.882× |
| 85 | new | rect | [D](new/D/README.md) | medium | 7.372 | 7.642 | 6.855 | 8.240 | 8.195 | 8.082 | 8.153 | 37.522 | 37.109 | 1 | 0.930× |
| 86 | new | rect | [D](new/D/README.md) | large | 8.519 | 9.077 | 9.418 | 8.037 | 8.406 | 14.105 | 6.529 | 94.619 | 45.340 | 5 | 0.766× |
| 87 | new | rect | [AA](new/AA/README.md) | single | 7.195 | 7.940 | 7.842 | 7.999 | 6.838 | 9.041 | 8.622 | 35.959 | 36.179 | 3 | 0.950× |
| 88 | new | rect | [AA](new/AA/README.md) | medium | 6.954 | 6.158 | 6.431 | 6.795 | 7.005 | 8.381 | 5.934 | 39.939 | 31.557 | 5 | 0.853× |
| 89 | new | rect | [AA](new/AA/README.md) | large | 10.886 | 21.746 | 11.504 | 10.502 | 10.239 | 10.812 | 10.315 | 370.138 | 57.090 | 3 | 0.941× |
| 90 | new | text | [AY](new/AY/README.md) | single | 8.716 | 7.213 | 5.696 | 6.287 | 6.108 | 6.392 | 5.450 | 34.905 | 35.989 | 5 | 0.625× |
| 91 | new | text | [AY](new/AY/README.md) | medium | 6.825 | 7.070 | 7.725 | 6.968 | 7.318 | 7.080 | 6.963 | 33.317 | 32.784 | 5 | 1.020× |
| 92 | new | text | [AY](new/AY/README.md) | large | 8.567 | 15.876 | 10.427 | 7.687 | 9.224 | 9.555 | 9.066 | 49.938 | 40.950 | 2 | 0.897× |
| 93 | new | text | [BO](new/BO/README.md) | single | 7.272 | 6.966 | 7.307 | 6.302 | 7.421 | 7.572 | 6.499 | 33.564 | 34.301 | 2 | 0.867× |
| 94 | new | text | [BO](new/BO/README.md) | medium | 6.322 | 9.243 | 8.897 | 6.915 | 8.307 | 6.752 | 8.350 | 36.087 | 37.264 | 4 | 1.068× |
| 95 | new | text | [BO](new/BO/README.md) | large | 13.258 | 29.828 | 10.310 | 10.638 | 13.094 | 12.253 | 13.238 | 157.320 | 74.582 | 1 | 0.778× |
| 96 | new | text | [BU](new/BU/README.md) | single | 6.201 | 6.091 | 7.014 | 6.663 | 5.949 | 5.876 | 6.499 | 31.625 | 29.520 | 4 | 0.948× |
| 97 | new | text | [BU](new/BU/README.md) | medium | 6.161 | 7.172 | 6.011 | 5.957 | 6.135 | 6.090 | 5.984 | 33.620 | 33.473 | 2 | 0.967× |
| 98 | new | text | [BU](new/BU/README.md) | large | 6.946 | 14.826 | 8.569 | 9.264 | 10.999 | 9.705 | 8.828 | 70.638 | 48.020 | 1 | 1.234× |
| 99 | new | text | [CJ](new/CJ/README.md) | single | 5.894 | 6.087 | 6.600 | 6.096 | 6.149 | 6.260 | 5.772 | 29.911 | 32.176 | 5 | 0.979× |
| 100 | new | text | [CJ](new/CJ/README.md) | medium | 6.685 | 6.873 | 7.992 | 9.003 | 7.121 | 7.765 | 6.569 | 43.306 | 51.211 | 5 | 0.983× |
| 101 | new | text | [CJ](new/CJ/README.md) | large | 8.912 | 20.220 | 11.425 | 9.958 | 8.895 | 9.472 | 8.247 | 52.309 | 43.242 | 5 | 0.925× |
| 102 | new | text | [G](new/G/README.md) | single | 6.129 | 7.723 | 6.658 | 6.853 | 7.102 | 6.733 | 6.325 | 29.565 | 31.725 | 5 | 1.032× |
| 103 | new | text | [G](new/G/README.md) | medium | 6.753 | 6.242 | 6.465 | 6.521 | 6.560 | 6.426 | 6.286 | 31.240 | 33.355 | 0 | 0.924× |
| 104 | new | text | [G](new/G/README.md) | large | 9.326 | 9.588 | 8.130 | 8.540 | 7.942 | 8.864 | 9.373 | 42.626 | 41.231 | 3 | 0.852× |
| 105 | new | text | [AE](new/AE/README.md) | single | 5.787 | 6.258 | 5.954 | 8.435 | 7.604 | 5.745 | 6.195 | 31.168 | 35.572 | 4 | 0.993× |
| 106 | new | text | [AE](new/AE/README.md) | medium | 6.261 | 6.052 | 6.694 | 7.040 | 5.862 | 6.891 | 5.854 | 30.452 | 29.871 | 5 | 0.935× |
| 107 | new | text | [AE](new/AE/README.md) | large | 6.870 | 13.713 | 7.252 | 7.157 | 7.399 | 7.834 | 7.023 | 48.262 | 37.090 | 5 | 1.022× |
| 108 | new | reach | [BD](new/BD/README.md) | single | 6.787 | 5.817 | 6.053 | 5.642 | 6.212 | 6.717 | 7.048 | 30.738 | 34.521 | 2 | 0.831× |
| 109 | new | reach | [BD](new/BD/README.md) | medium | 8.768 | 5.883 | 5.861 | 6.304 | 6.626 | 6.600 | 6.329 | 36.869 | 37.768 | 1 | 0.668× |
| 110 | new | reach | [BD](new/BD/README.md) | large | 8.017 | 8.586 | 8.818 | 8.021 | 7.104 | 7.271 | 7.107 | 42.454 | 42.106 | 3 | 0.886× |
| 111 | new | reach | [BP](new/BP/README.md) | single | 7.401 | 7.588 | 6.693 | 7.636 | 6.514 | 7.231 | 6.984 | 34.437 | 33.679 | 3 | 0.880× |
| 112 | new | reach | [BP](new/BP/README.md) | medium | 6.400 | 8.865 | 6.818 | 7.800 | 6.711 | 6.868 | 7.657 | 44.995 | 40.402 | 3 | 1.049× |
| 113 | new | reach | [BP](new/BP/README.md) | large | 7.920 | 69.321 | 26.448 | 11.604 | 10.426 | 10.083 | 8.931 | 998.953 | 58.602 | 5 | 1.128× |
| 114 | new | reach | [BW](new/BW/README.md) | single | 6.550 | 6.217 | 7.179 | 5.828 | 6.232 | 7.560 | 6.397 | 31.753 | 31.808 | 2 | 0.890× |
| 115 | new | reach | [BW](new/BW/README.md) | medium | 8.637 | 6.039 | 8.534 | 6.008 | 8.777 | 6.579 | 6.446 | 40.100 | 38.704 | 2 | 0.696× |
| 116 | new | reach | [BW](new/BW/README.md) | large | 10.486 | 12.284 | 11.377 | 9.742 | 10.963 | 9.291 | 9.311 | 88.846 | 47.949 | 4 | 0.886× |
| 117 | new | reach | [CO](new/CO/README.md) | single | 6.406 | 6.093 | 5.621 | 5.589 | 5.779 | 5.729 | 5.671 | 29.708 | 32.731 | 2 | 0.873× |
| 118 | new | reach | [CO](new/CO/README.md) | medium | 7.847 | 8.692 | 8.777 | 6.511 | 8.516 | 8.058 | 7.044 | 38.014 | 38.868 | 2 | 0.830× |
| 119 | new | reach | [CO](new/CO/README.md) | large | 8.586 | 8.563 | 9.045 | 8.432 | 8.178 | 7.701 | 7.636 | 44.319 | 44.349 | 5 | 0.889× |
| 120 | new | reach | [R](new/R/README.md) | single | 5.809 | 6.389 | 7.205 | 6.124 | 5.717 | 5.671 | 6.776 | 29.686 | 30.090 | 4 | 0.976× |
| 121 | new | reach | [R](new/R/README.md) | medium | 8.552 | 7.882 | 8.230 | 7.168 | 8.015 | 8.222 | 8.025 | 40.506 | 40.900 | 2 | 0.838× |
| 122 | new | reach | [R](new/R/README.md) | large | 9.643 | 8.184 | 9.039 | 7.567 | 7.759 | 7.332 | 9.335 | 55.165 | 62.588 | 4 | 0.760× |
| 123 | new | reach | [AM](new/AM/README.md) | single | 9.001 | 8.812 | 9.337 | 7.295 | 8.369 | 8.790 | 8.377 | 35.257 | 38.065 | 2 | 0.810× |
| 124 | new | reach | [AM](new/AM/README.md) | medium | 6.798 | 5.733 | 6.649 | 7.695 | 6.488 | 6.942 | 6.837 | 36.391 | 38.897 | 0 | 0.843× |
| 125 | new | reach | [AM](new/AM/README.md) | large | 8.681 | 9.271 | 10.280 | 10.256 | 8.293 | 9.464 | 10.273 | 52.936 | 48.213 | 3 | 0.955× |
| 126 | new | span | [BH](new/BH/README.md) | single | 5.612 | 6.353 | 6.862 | 6.147 | 6.837 | 6.697 | 6.636 | 33.620 | 34.273 | 2 | 1.095× |
| 127 | new | span | [BH](new/BH/README.md) | medium | 7.423 | 7.572 | 7.472 | 7.349 | 7.798 | 8.238 | 7.258 | 37.290 | 37.352 | 5 | 0.978× |
| 128 | new | span | [BH](new/BH/README.md) | large | 6.797 | 7.902 | 9.665 | 9.844 | 6.786 | 6.856 | 7.050 | 58.128 | 42.043 | 3 | 0.998× |
| 129 | new | span | [BQ](new/BQ/README.md) | single | 7.894 | 7.960 | 8.390 | 7.748 | 7.909 | 7.666 | 7.237 | 36.029 | 35.613 | 5 | 0.917× |
| 130 | new | span | [BQ](new/BQ/README.md) | medium | 5.894 | 6.532 | 5.721 | 5.827 | 5.857 | 5.835 | 8.703 | 31.991 | 37.167 | 1 | 0.971× |
| 131 | new | span | [BQ](new/BQ/README.md) | large | 10.070 | 8.861 | 8.455 | 9.705 | 7.979 | 9.139 | 9.813 | 52.414 | 42.841 | 3 | 0.792× |
| 132 | new | span | [BY](new/BY/README.md) | single | 7.225 | 6.943 | 6.524 | 7.039 | 6.437 | 6.921 | 6.961 | 33.550 | 33.263 | 3 | 0.891× |
| 133 | new | span | [BY](new/BY/README.md) | medium | 8.457 | 8.739 | 8.094 | 9.192 | 7.251 | 8.579 | 6.695 | 38.115 | 37.859 | 5 | 0.792× |
| 134 | new | span | [BY](new/BY/README.md) | large | 10.101 | 9.709 | 11.510 | 8.903 | 10.566 | 11.035 | 10.182 | 72.550 | 41.239 | 2 | 0.881× |
| 135 | new | span | [CR](new/CR/README.md) | single | 8.234 | 6.026 | 8.523 | 9.418 | 8.114 | 8.495 | 6.684 | 33.866 | 33.148 | 0 | 0.732× |
| 136 | new | span | [CR](new/CR/README.md) | medium | 8.883 | 7.841 | 6.942 | 6.072 | 6.720 | 6.385 | 6.139 | 35.768 | 32.961 | 2 | 0.683× |
| 137 | new | span | [CR](new/CR/README.md) | large | 8.168 | 8.856 | 8.286 | 9.699 | 7.174 | 7.517 | 9.596 | 48.312 | 38.806 | 3 | 0.878× |
| 138 | new | span | [V](new/V/README.md) | single | 7.486 | 7.426 | 7.577 | 6.290 | 6.951 | 7.538 | 7.746 | 34.314 | 35.151 | 2 | 0.840× |
| 139 | new | span | [V](new/V/README.md) | medium | 7.830 | 7.856 | 8.058 | 7.736 | 8.161 | 8.373 | 7.916 | 34.746 | 36.753 | 2 | 0.988× |
| 140 | new | span | [V](new/V/README.md) | large | 6.247 | 6.711 | 6.964 | 7.792 | 6.392 | 7.185 | 8.238 | 36.730 | 37.999 | 3 | 1.023× |
| 141 | new | span | [AN](new/AN/README.md) | single | 6.847 | 6.374 | 6.805 | 5.798 | 6.380 | 6.810 | 6.743 | 32.823 | 33.551 | 2 | 0.847× |
| 142 | new | span | [AN](new/AN/README.md) | medium | 7.808 | 6.937 | 8.490 | 6.967 | 7.168 | 7.418 | 8.679 | 34.943 | 33.108 | 0 | 0.888× |
| 143 | new | span | [AN](new/AN/README.md) | large | 8.326 | 8.052 | 7.508 | 8.022 | 8.473 | 8.231 | 7.675 | 44.661 | 43.332 | 1 | 0.902× |
