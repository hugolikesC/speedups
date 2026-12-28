# Automatic incremental scans after changes in length

[Selection](choice.json) fixed **D** on development. Each of the eleven synthetic test applications has two seeds. Direct scans one native path after every change. Lift uses the earlier generic editor with automatically derived all-state summaries. Control is a handwritten application specialist on test and a mutable full-scan control on development. The same table compiler serves all general methods.

A run includes compiling the supplied table for each applicable engine, creating a new instance, answering every revision and releasing it. Returned answers stay live. Build and load the C module separately. Each clock is the median of eight balanced passes after one warmup on one arm64 Mac. Measurement and [replay](trial.py) must agree with independent complete Python walks on every state and score returned.

## Primary comparison and controls

The [plan](PLAN.md) specifies the geometric mean (GM) of paired Direct to selected ratios on the test streams. Sum is the ratio of summed stream medians. Numbers above one favor Method. Wins and losses are strict. Min and max are individual stream ratios.

| Group | Python | Method | Baseline | GM | Sum | Wins | Losses | Min | Max |
|---|---|---|---|---|---|---|---|---|---|
| test | [3.13.18](test-313.json) | D | Direct | 11.007× | 7.064× | 21 | 1 | 0.991× | 28.348× |
| test | [3.13.18](test-313.json) | D | Lift | 1.132× | 1.034× | 14 | 8 | 0.355× | 2.903× |
| test | [3.13.18](test-313.json) | D | Control | 0.547× | 0.467× | 7 | 15 | 0.160× | 2.157× |
| test | [3.15.3](test-315.json) | D | Direct | 12.174× | 6.900× | 21 | 1 | 0.896× | 24.771× |
| test | [3.15.3](test-315.json) | D | Lift | 1.183× | 0.987× | 14 | 8 | 0.332× | 2.127× |
| test | [3.15.3](test-315.json) | D | Control | 0.492× | 0.374× | 7 | 15 | 0.100× | 1.926× |
| development | [3.13.18](development-313.json) | D | Direct | 6.805× | 4.665× | 12 | 0 | 1.024× | 40.640× |
| development | [3.13.18](development-313.json) | D | Lift | 0.919× | 1.121× | 6 | 6 | 0.340× | 5.043× |
| development | [3.13.18](development-313.json) | D | Control | 6.927× | 4.807× | 12 | 0 | 1.138× | 40.282× |
| development | [3.15.3](development-315.json) | D | Direct | 7.224× | 4.557× | 12 | 0 | 1.138× | 43.608× |
| development | [3.15.3](development-315.json) | D | Lift | 0.820× | 0.995× | 6 | 6 | 0.372× | 1.659× |
| development | [3.15.3](development-315.json) | D | Control | 7.049× | 4.468× | 12 | 0 | 1.099× | 43.727× |

## Complete runs, sums of medians in ms

| Group | Python | Direct | Lift | A | B | D | E | H | Control |
|---|---|---|---|---|---|---|---|---|---|
| test | [3.13.18](test-313.json) | 400.080 | 58.559 | 56.453 | 58.214 | 56.634 | 56.604 | 54.327 | 26.448 |
| test | [3.15.3](test-315.json) | 364.117 | 52.082 | 52.598 | 53.599 | 52.771 | 52.123 | 49.655 | 19.718 |
| development | [3.13.18](development-313.json) | 224.668 | 54.006 | 55.314 | 51.438 | 48.157 | 54.013 | 47.528 | 231.470 |
| development | [3.15.3](development-315.json) | 203.782 | 44.489 | 48.052 | 45.509 | 44.720 | 53.776 | 45.825 | 199.811 |

## Setup through first answer, sums of medians in ms

| Group | Python | Direct | Lift | A | B | D | E | H | Control |
|---|---|---|---|---|---|---|---|---|---|
| test | [3.13.18](test-313.json) | 4.202 | 5.307 | 5.639 | 5.090 | 4.890 | 5.743 | 4.551 | 7.445 |
| test | [3.15.3](test-315.json) | 4.161 | 4.962 | 5.046 | 4.403 | 4.527 | 5.020 | 4.032 | 6.478 |
| development | [3.13.18](development-313.json) | 2.967 | 3.577 | 4.482 | 3.392 | 3.485 | 4.747 | 3.102 | 3.220 |
| development | [3.15.3](development-315.json) | 2.945 | 3.138 | 3.648 | 3.004 | 3.207 | 3.650 | 2.791 | 2.911 |

## All alternatives against the direct C scan

| Group | Python | Method | Baseline | GM | Sum | Wins | Losses | Min | Max |
|---|---|---|---|---|---|---|---|---|---|
| test | [3.13.18](test-313.json) | Lift | Direct | 9.724× | 6.832× | 22 | 0 | 1.157× | 27.166× |
| test | [3.13.18](test-313.json) | A | Direct | 12.800× | 7.087× | 20 | 2 | 0.907× | 34.268× |
| test | [3.13.18](test-313.json) | B | Direct | 9.854× | 6.873× | 22 | 0 | 1.107× | 23.845× |
| test | [3.13.18](test-313.json) | D | Direct | 11.007× | 7.064× | 21 | 1 | 0.991× | 28.348× |
| test | [3.13.18](test-313.json) | E | Direct | 10.558× | 7.068× | 22 | 0 | 1.075× | 22.012× |
| test | [3.13.18](test-313.json) | H | Direct | 10.630× | 7.364× | 22 | 0 | 1.165× | 21.526× |
| test | [3.13.18](test-313.json) | Control | Direct | 20.113× | 15.127× | 22 | 0 | 4.753× | 93.400× |
| test | [3.15.3](test-315.json) | Lift | Direct | 10.293× | 6.991× | 22 | 0 | 1.139× | 26.083× |
| test | [3.15.3](test-315.json) | A | Direct | 14.538× | 6.923× | 20 | 2 | 0.808× | 31.168× |
| test | [3.15.3](test-315.json) | B | Direct | 10.926× | 6.793× | 22 | 0 | 1.053× | 23.016× |
| test | [3.15.3](test-315.json) | D | Direct | 12.174× | 6.900× | 21 | 1 | 0.896× | 24.771× |
| test | [3.15.3](test-315.json) | E | Direct | 11.881× | 6.986× | 22 | 0 | 1.063× | 24.886× |
| test | [3.15.3](test-315.json) | H | Direct | 11.569× | 7.333× | 22 | 0 | 1.135× | 23.377× |
| test | [3.15.3](test-315.json) | Control | Direct | 24.741× | 18.466× | 22 | 0 | 8.975× | 136.349× |
| development | [3.13.18](development-313.json) | Lift | Direct | 7.404× | 4.160× | 11 | 1 | 0.929× | 34.261× |
| development | [3.13.18](development-313.json) | A | Direct | 6.462× | 4.062× | 10 | 2 | 0.854× | 29.386× |
| development | [3.13.18](development-313.json) | B | Direct | 5.865× | 4.368× | 11 | 1 | 0.995× | 20.257× |
| development | [3.13.18](development-313.json) | D | Direct | 6.805× | 4.665× | 12 | 0 | 1.024× | 40.640× |
| development | [3.13.18](development-313.json) | E | Direct | 5.693× | 4.160× | 11 | 1 | 0.961× | 24.799× |
| development | [3.13.18](development-313.json) | H | Direct | 6.068× | 4.727× | 12 | 0 | 1.194× | 25.822× |
| development | [3.13.18](development-313.json) | Control | Direct | 0.982× | 0.971× | 6 | 6 | 0.876× | 1.109× |
| development | [3.15.3](development-315.json) | Lift | Direct | 8.814× | 4.581× | 11 | 1 | 0.995× | 35.734× |
| development | [3.15.3](development-315.json) | A | Direct | 7.868× | 4.241× | 11 | 1 | 0.968× | 34.129× |
| development | [3.15.3](development-315.json) | B | Direct | 6.557× | 4.478× | 12 | 0 | 1.212× | 21.670× |
| development | [3.15.3](development-315.json) | D | Direct | 7.224× | 4.557× | 12 | 0 | 1.138× | 43.608× |
| development | [3.15.3](development-315.json) | E | Direct | 6.134× | 3.789× | 11 | 1 | 0.960× | 23.988× |
| development | [3.15.3](development-315.json) | H | Direct | 6.166× | 4.447× | 12 | 0 | 1.322× | 26.708× |
| development | [3.15.3](development-315.json) | Control | Direct | 1.025× | 1.020× | 7 | 5 | 0.953× | 1.198× |

## Work counted outside timing

Each all-state scan handles the same byte sequence from all possible starting states. The bound charges one logical step for every state and byte plus one per byte on single-path walks. Actual work can be lower when paths coalesce. The bound excludes merges and all editor costs. A specialist bypasses the native interface.

### Test

| Method | Single-path bytes | All-state bytes | Logical step bound | Merges |
|---|---|---|---|---|
| Direct | 112,362,984 | 0 | 112,362,984 | 0 |
| Lift | 0 | 11,332,299 | 38,001,838 | 10,694 |
| A | 11,749,973 | 0 | 11,749,973 | 0 |
| B | 14,249,526 | 0 | 14,249,526 | 0 |
| D | 12,967,210 | 0 | 12,967,210 | 0 |
| E | 13,090,489 | 8,384 | 13,176,457 | 0 |
| H | 14,409,377 | 0 | 14,409,377 | 0 |

### Development

| Method | Single-path bytes | All-state bytes | Logical step bound | Merges |
|---|---|---|---|---|
| Direct | 59,793,386 | 0 | 59,793,386 | 0 |
| Lift | 0 | 10,129,290 | 18,767,895 | 5,271 |
| A | 10,828,436 | 0 | 10,828,436 | 0 |
| B | 12,285,364 | 0 | 12,285,364 | 0 |
| D | 11,996,408 | 0 | 11,996,408 | 0 |
| E | 12,492,484 | 9,856 | 12,563,780 | 0 |
| H | 12,702,376 | 0 | 12,702,376 | 0 |
| Control | 59,793,386 | 0 | 59,793,386 | 0 |

## Every loss of the selected method

Each filled cell is the faster baseline's time divided by the selected time. An empty cell indicates no loss to that baseline.

| Group | Python | Stream | Direct | Lift | Control |
|---|---|---|---|---|---|
| test | [3.13.18](test-313.json) | I/source-lines/398479 |  |  | 0.418× |
| test | [3.13.18](test-313.json) | I/source-lines/652943 |  |  | 0.411× |
| test | [3.13.18](test-313.json) | J/manifest-commas/398479 |  | 0.513× |  |
| test | [3.13.18](test-313.json) | J/manifest-commas/652943 |  | 0.748× |  |
| test | [3.13.18](test-313.json) | K/sustained-alarm/398479 |  |  | 0.160× |
| test | [3.13.18](test-313.json) | K/sustained-alarm/652943 |  |  | 0.184× |
| test | [3.13.18](test-313.json) | L/trail-report-words/398479 |  |  | 0.415× |
| test | [3.13.18](test-313.json) | L/trail-report-words/652943 |  |  | 0.384× |
| test | [3.13.18](test-313.json) | M/load-strip/398479 |  | 0.853× | 0.598× |
| test | [3.13.18](test-313.json) | M/load-strip/652943 |  | 0.739× | 0.507× |
| test | [3.13.18](test-313.json) | N/template-slots/398479 |  |  | 0.962× |
| test | [3.13.18](test-313.json) | O/timetable-tabs/398479 |  |  | 0.533× |
| test | [3.13.18](test-313.json) | O/timetable-tabs/652943 |  |  | 0.499× |
| test | [3.13.18](test-313.json) | P/telemetry-imports/398479 |  | 0.907× | 0.220× |
| test | [3.13.18](test-313.json) | P/telemetry-imports/652943 | 0.991× | 0.857× | 0.209× |
| test | [3.13.18](test-313.json) | Q/feed-drive-log/398479 |  | 0.355× | 0.330× |
| test | [3.13.18](test-313.json) | Q/feed-drive-log/652943 |  | 0.377× | 0.339× |
| test | [3.15.3](test-315.json) | I/source-lines/398479 |  |  | 0.279× |
| test | [3.15.3](test-315.json) | I/source-lines/652943 |  |  | 0.255× |
| test | [3.15.3](test-315.json) | J/manifest-commas/398479 |  | 0.873× |  |
| test | [3.15.3](test-315.json) | J/manifest-commas/652943 |  | 0.737× |  |
| test | [3.15.3](test-315.json) | K/sustained-alarm/398479 |  |  | 0.110× |
| test | [3.15.3](test-315.json) | K/sustained-alarm/652943 |  |  | 0.124× |
| test | [3.15.3](test-315.json) | L/trail-report-words/398479 |  |  | 0.490× |
| test | [3.15.3](test-315.json) | L/trail-report-words/652943 |  |  | 0.502× |
| test | [3.15.3](test-315.json) | M/load-strip/398479 |  | 0.882× | 0.595× |
| test | [3.15.3](test-315.json) | M/load-strip/652943 |  | 0.794× | 0.490× |
| test | [3.15.3](test-315.json) | N/template-slots/652943 |  |  | 0.978× |
| test | [3.15.3](test-315.json) | O/timetable-tabs/398479 |  |  | 0.535× |
| test | [3.15.3](test-315.json) | O/timetable-tabs/652943 |  |  | 0.525× |
| test | [3.15.3](test-315.json) | P/telemetry-imports/398479 | 0.896× | 0.749× | 0.100× |
| test | [3.15.3](test-315.json) | P/telemetry-imports/652943 |  | 0.967× | 0.113× |
| test | [3.15.3](test-315.json) | Q/feed-drive-log/398479 |  | 0.348× | 0.287× |
| test | [3.15.3](test-315.json) | Q/feed-drive-log/652943 |  | 0.332× | 0.267× |
| development | [3.13.18](development-313.json) | lane-shift/214607 |  | 0.394× |  |
| development | [3.13.18](development-313.json) | lane-shift/532711 |  | 0.340× |  |
| development | [3.13.18](development-313.json) | permutations/214607 |  | 0.554× |  |
| development | [3.13.18](development-313.json) | permutations/532711 |  | 0.664× |  |
| development | [3.13.18](development-313.json) | rare-changes/214607 |  | 0.700× |  |
| development | [3.13.18](development-313.json) | rare-changes/532711 |  | 0.837× |  |
| development | [3.15.3](development-315.json) | lane-shift/214607 |  | 0.415× |  |
| development | [3.15.3](development-315.json) | lane-shift/532711 |  | 0.372× |  |
| development | [3.15.3](development-315.json) | permutations/214607 |  | 0.608× |  |
| development | [3.15.3](development-315.json) | permutations/532711 |  | 0.495× |  |
| development | [3.15.3](development-315.json) | rare-changes/214607 |  | 0.650× |  |
| development | [3.15.3](development-315.json) | rare-changes/532711 |  | 0.638× |  |

## Module preparation, one observation in ms per recording

| Group | Python | Build | Load |
|---|---|---|---|
| test | [3.13.18](test-313.json) | 3087.207 | 875.706 |
| test | [3.15.3](test-315.json) | 4212.048 | 1043.548 |
| development | [3.13.18](development-313.json) | 1432.274 | 1294.417 |
| development | [3.15.3](development-315.json) | 1379.666 | 356.149 |

## Test on CPython [3.13.18](test-313.json)

| Stream | Direct | Lift | A | B | D | E | H | Control | D first | Direct / D |
|---|---|---|---|---|---|---|---|---|---|---|
| I/source-lines/398479 | 19.324 | 1.078 | 0.868 | 0.810 | 0.682 | 1.037 | 0.982 | 0.285 | 0.164 | 28.348× |
| I/source-lines/652943 | 17.521 | 0.976 | 0.705 | 0.770 | 0.694 | 0.964 | 0.950 | 0.285 | 0.166 | 25.240× |
| J/manifest-commas/398479 | 18.426 | 0.792 | 0.935 | 1.588 | 1.545 | 1.480 | 1.340 | 2.367 | 0.303 | 11.924× |
| J/manifest-commas/652943 | 21.224 | 0.781 | 1.169 | 1.533 | 1.044 | 1.446 | 1.222 | 2.251 | 0.227 | 20.333× |
| K/sustained-alarm/398479 | 17.116 | 2.596 | 0.574 | 1.452 | 1.144 | 0.818 | 1.240 | 0.183 | 0.211 | 14.958× |
| K/sustained-alarm/652943 | 24.444 | 4.315 | 1.021 | 2.109 | 1.592 | 1.578 | 1.862 | 0.293 | 0.206 | 15.355× |
| L/trail-report-words/398479 | 15.183 | 1.328 | 0.677 | 0.962 | 0.855 | 0.820 | 0.938 | 0.355 | 0.165 | 17.757× |
| L/trail-report-words/652943 | 15.288 | 1.399 | 0.660 | 0.872 | 1.009 | 1.014 | 0.892 | 0.388 | 0.244 | 15.145× |
| M/load-strip/398479 | 16.223 | 2.146 | 1.972 | 2.653 | 2.514 | 2.716 | 2.097 | 1.503 | 0.247 | 6.452× |
| M/load-strip/652943 | 14.908 | 1.957 | 2.438 | 2.931 | 2.647 | 3.031 | 2.518 | 1.341 | 0.231 | 5.633× |
| N/template-slots/398479 | 19.213 | 1.673 | 1.273 | 1.520 | 1.359 | 1.329 | 1.467 | 1.308 | 0.283 | 14.133× |
| N/template-slots/652943 | 21.452 | 1.820 | 1.378 | 1.934 | 1.692 | 1.449 | 1.590 | 1.707 | 0.324 | 12.677× |
| O/timetable-tabs/398479 | 14.382 | 1.373 | 0.970 | 0.945 | 1.028 | 0.802 | 1.162 | 0.548 | 0.246 | 13.994× |
| O/timetable-tabs/652943 | 17.179 | 2.935 | 0.817 | 1.196 | 1.011 | 1.362 | 1.194 | 0.505 | 0.199 | 16.994× |
| P/telemetry-imports/398479 | 14.861 | 12.678 | 16.380 | 12.703 | 13.982 | 13.819 | 12.741 | 3.070 | 0.163 | 1.063× |
| P/telemetry-imports/652943 | 13.716 | 11.855 | 14.661 | 12.387 | 13.837 | 11.960 | 11.774 | 2.886 | 0.154 | 0.991× |
| Q/feed-drive-log/398479 | 17.754 | 0.854 | 2.465 | 2.951 | 2.407 | 2.818 | 2.764 | 0.793 | 0.232 | 7.375× |
| Q/feed-drive-log/652943 | 21.994 | 1.039 | 3.208 | 3.350 | 2.756 | 3.304 | 2.956 | 0.935 | 0.248 | 7.980× |
| R/decimal-readings/398479 | 21.974 | 1.243 | 0.641 | 1.615 | 1.154 | 1.159 | 1.074 | 1.158 | 0.228 | 19.039× |
| R/decimal-readings/652943 | 21.102 | 1.418 | 0.698 | 1.302 | 1.034 | 0.959 | 0.980 | 1.126 | 0.252 | 20.399× |
| S/parcel-hold-log/398479 | 16.624 | 1.694 | 0.808 | 1.018 | 0.969 | 1.008 | 0.981 | 1.304 | 0.195 | 17.152× |
| S/parcel-hold-log/652943 | 20.172 | 2.608 | 2.135 | 1.610 | 1.676 | 1.729 | 1.602 | 1.858 | 0.200 | 12.035× |

## Test on CPython [3.15.3](test-315.json)

| Stream | Direct | Lift | A | B | D | E | H | Control | D first | Direct / D |
|---|---|---|---|---|---|---|---|---|---|---|
| I/source-lines/398479 | 17.708 | 1.090 | 0.707 | 0.769 | 0.726 | 0.888 | 0.983 | 0.203 | 0.172 | 24.387× |
| I/source-lines/652943 | 23.630 | 1.714 | 0.830 | 1.400 | 0.954 | 1.182 | 1.011 | 0.243 | 0.279 | 24.771× |
| J/manifest-commas/398479 | 18.618 | 0.807 | 0.807 | 1.261 | 0.925 | 1.031 | 1.203 | 1.781 | 0.221 | 20.130× |
| J/manifest-commas/652943 | 15.923 | 0.610 | 0.805 | 1.087 | 0.828 | 0.987 | 1.059 | 1.489 | 0.208 | 19.235× |
| K/sustained-alarm/398479 | 15.467 | 2.157 | 0.521 | 0.949 | 1.031 | 0.721 | 1.056 | 0.113 | 0.182 | 14.997× |
| K/sustained-alarm/652943 | 14.555 | 1.843 | 0.494 | 0.951 | 0.930 | 0.655 | 0.949 | 0.115 | 0.173 | 15.656× |
| L/trail-report-words/398479 | 15.173 | 0.885 | 0.546 | 0.693 | 0.688 | 0.744 | 0.803 | 0.337 | 0.179 | 22.057× |
| L/trail-report-words/652943 | 13.893 | 0.848 | 0.551 | 0.710 | 0.681 | 0.669 | 0.735 | 0.342 | 0.164 | 20.403× |
| M/load-strip/398479 | 15.247 | 2.042 | 2.002 | 2.371 | 2.316 | 2.626 | 2.413 | 1.377 | 0.224 | 6.583× |
| M/load-strip/652943 | 16.429 | 2.226 | 2.678 | 3.021 | 2.803 | 3.491 | 2.456 | 1.373 | 0.237 | 5.861× |
| N/template-slots/398479 | 19.347 | 1.740 | 1.156 | 1.330 | 1.131 | 1.469 | 1.213 | 1.263 | 0.286 | 17.102× |
| N/template-slots/652943 | 18.329 | 1.554 | 1.031 | 1.318 | 1.243 | 1.189 | 1.243 | 1.216 | 0.293 | 14.749× |
| O/timetable-tabs/398479 | 10.758 | 1.061 | 0.437 | 0.655 | 0.520 | 0.605 | 0.644 | 0.278 | 0.131 | 20.698× |
| O/timetable-tabs/652943 | 12.352 | 1.232 | 0.438 | 0.785 | 0.579 | 0.661 | 0.623 | 0.304 | 0.138 | 21.327× |
| P/telemetry-imports/398479 | 14.881 | 12.444 | 18.425 | 14.129 | 16.610 | 13.993 | 13.106 | 1.658 | 0.162 | 0.896× |
| P/telemetry-imports/652943 | 13.424 | 11.786 | 13.766 | 12.393 | 12.190 | 12.541 | 11.094 | 1.372 | 0.159 | 1.101× |
| Q/feed-drive-log/398479 | 16.450 | 0.763 | 2.260 | 2.731 | 2.194 | 2.650 | 2.581 | 0.629 | 0.206 | 7.497× |
| Q/feed-drive-log/652943 | 18.783 | 0.851 | 2.237 | 2.889 | 2.561 | 2.553 | 2.874 | 0.684 | 0.231 | 7.335× |
| R/decimal-readings/398479 | 19.589 | 1.187 | 0.653 | 1.021 | 0.871 | 0.787 | 0.913 | 1.063 | 0.218 | 22.497× |
| R/decimal-readings/652943 | 19.946 | 1.334 | 0.640 | 1.161 | 0.901 | 0.833 | 0.918 | 1.026 | 0.225 | 22.136× |
| S/parcel-hold-log/398479 | 16.682 | 1.738 | 0.814 | 1.042 | 0.895 | 0.895 | 0.892 | 1.486 | 0.195 | 18.641× |
| S/parcel-hold-log/652943 | 16.932 | 2.169 | 0.798 | 0.933 | 1.195 | 0.954 | 0.885 | 1.366 | 0.246 | 14.172× |

## Development on CPython [3.13.18](development-313.json)

| Stream | Direct | Lift | A | B | D | E | H | Control | D first | Direct / D |
|---|---|---|---|---|---|---|---|---|---|---|
| fresh/214607 | 15.215 | 14.500 | 16.193 | 12.679 | 12.258 | 13.451 | 11.298 | 15.768 | 0.215 | 1.241× |
| fresh/532711 | 15.322 | 16.484 | 17.951 | 15.393 | 14.967 | 15.951 | 12.833 | 17.038 | 0.267 | 1.024× |
| jumps/214607 | 16.393 | 1.754 | 0.948 | 1.209 | 1.283 | 1.062 | 1.229 | 16.405 | 0.260 | 12.777× |
| jumps/532711 | 30.025 | 10.808 | 2.268 | 1.895 | 2.143 | 3.764 | 2.618 | 27.070 | 0.379 | 14.009× |
| lane-shift/214607 | 8.604 | 1.053 | 2.636 | 2.624 | 2.673 | 3.139 | 2.886 | 8.427 | 0.147 | 3.219× |
| lane-shift/532711 | 11.627 | 1.421 | 4.631 | 4.389 | 4.185 | 4.178 | 3.984 | 11.468 | 0.178 | 2.778× |
| permutations/214607 | 7.502 | 1.076 | 1.478 | 1.864 | 1.943 | 1.864 | 2.039 | 7.366 | 0.123 | 3.860× |
| permutations/532711 | 11.692 | 2.271 | 3.345 | 4.328 | 3.418 | 3.642 | 3.992 | 11.628 | 0.186 | 3.421× |
| rare-changes/214607 | 26.134 | 1.016 | 1.305 | 1.784 | 1.452 | 1.625 | 2.040 | 27.395 | 0.366 | 17.998× |
| rare-changes/532711 | 37.483 | 2.213 | 2.949 | 2.896 | 2.645 | 3.224 | 2.835 | 42.781 | 0.661 | 14.171× |
| typing/214607 | 19.607 | 0.572 | 0.667 | 0.968 | 0.482 | 0.791 | 0.759 | 19.434 | 0.303 | 40.640× |
| typing/532711 | 25.064 | 0.838 | 0.943 | 1.408 | 0.708 | 1.321 | 1.014 | 26.691 | 0.400 | 35.413× |

## Development on CPython [3.15.3](development-315.json)

| Stream | Direct | Lift | A | B | D | E | H | Control | D first | Direct / D |
|---|---|---|---|---|---|---|---|---|---|---|
| fresh/214607 | 18.836 | 18.935 | 19.458 | 15.302 | 14.428 | 19.625 | 13.825 | 17.040 | 0.219 | 1.306× |
| fresh/532711 | 14.549 | 12.994 | 13.663 | 12.004 | 12.789 | 13.884 | 11.006 | 14.056 | 0.213 | 1.138× |
| jumps/214607 | 18.189 | 2.186 | 1.166 | 1.197 | 1.433 | 1.193 | 1.515 | 17.655 | 0.357 | 12.692× |
| jumps/532711 | 21.055 | 2.265 | 0.905 | 1.242 | 1.365 | 1.158 | 1.342 | 17.579 | 0.285 | 15.428× |
| lane-shift/214607 | 11.391 | 1.348 | 3.059 | 3.067 | 3.248 | 4.889 | 4.525 | 11.210 | 0.159 | 3.507× |
| lane-shift/532711 | 9.137 | 1.074 | 2.865 | 2.902 | 2.884 | 3.478 | 3.193 | 9.013 | 0.159 | 3.168× |
| permutations/214607 | 8.644 | 1.341 | 1.620 | 2.151 | 2.203 | 2.028 | 2.179 | 8.664 | 0.130 | 3.923× |
| permutations/532711 | 7.669 | 1.061 | 1.544 | 2.039 | 2.145 | 2.080 | 2.322 | 7.395 | 0.126 | 3.576× |
| rare-changes/214607 | 26.828 | 1.084 | 1.223 | 1.883 | 1.668 | 1.827 | 2.277 | 28.161 | 0.470 | 16.086× |
| rare-changes/532711 | 24.283 | 0.964 | 1.265 | 1.699 | 1.513 | 1.649 | 1.913 | 24.887 | 0.396 | 16.053× |
| typing/214607 | 22.523 | 0.658 | 0.676 | 1.070 | 0.569 | 1.104 | 0.953 | 23.416 | 0.385 | 39.574× |
| typing/532711 | 20.678 | 0.579 | 0.606 | 0.954 | 0.474 | 0.862 | 0.774 | 20.734 | 0.309 | 43.608× |

See the [fixed sources](sources.json), [finite-state API](scanner/README.md) and [operation counters](C/README.md).
