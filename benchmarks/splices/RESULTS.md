# Whole-document answers after variable-length edits

The [choice](choice.json) fixed **H** on the twelve development streams. Test contains eleven new synthetic applications with two seeds each. Project replays two [public file histories](project/README.md). Control is Mutable on development and a handwritten specialist elsewhere. Whole scans a complete byte string. Blocks maintains 4 KiB pieces and recombines their summaries.

Each run starts with a new editor, keeps the first and all later replies, and releases the editor before the clock stops. The first reply includes construction. Use one warmup and eight balanced passes on one arm64 Mac. The [driver](trial.py) checks every answer against a direct scan outside timing. These tables use medians within streams and report milliseconds.

## Primary comparison and additional controls

A ratio above one favors Method. GM gives equal weight to each stream by taking the geometric mean of its paired baseline-to-method ratios. Sum divides sums of medians. Strict wins and losses use unrounded integer comparisons. Min and max are stream ratios. The primary comparison in the [plan](PLAN.md) is the test GM against Whole.

| Group | Python | Method | Baseline | GM | Sum | Wins | Losses | Min | Max |
|---|---|---|---|---|---|---|---|---|---|
| test | [3.13.18](test-313.json) | H | Whole | 7.329× | 14.264× | 21 | 1 | 0.760× | 49.186× |
| test | [3.13.18](test-313.json) | H | Blocks | 1.579× | 1.700× | 18 | 4 | 0.608× | 5.291× |
| test | [3.13.18](test-313.json) | H | Control | 0.383× | 0.367× | 0 | 22 | 0.083× | 0.889× |
| test | [3.15.3](test-315.json) | H | Whole | 7.333× | 11.686× | 21 | 1 | 0.957× | 31.337× |
| test | [3.15.3](test-315.json) | H | Blocks | 1.750× | 2.325× | 20 | 2 | 0.924× | 6.706× |
| test | [3.15.3](test-315.json) | H | Control | 0.487× | 0.524× | 0 | 22 | 0.218× | 0.943× |
| project | [3.13.18](project-313.json) | H | Whole | 1.880× | 2.151× | 2 | 0 | 1.230× | 2.873× |
| project | [3.13.18](project-313.json) | H | Blocks | 1.176× | 1.336× | 1 | 1 | 0.780× | 1.771× |
| project | [3.13.18](project-313.json) | H | Control | 0.416× | 0.426× | 0 | 2 | 0.364× | 0.474× |
| project | [3.15.3](project-315.json) | H | Whole | 2.452× | 2.555× | 2 | 0 | 2.002× | 3.002× |
| project | [3.15.3](project-315.json) | H | Blocks | 1.623× | 1.652× | 2 | 0 | 1.452× | 1.814× |
| project | [3.15.3](project-315.json) | H | Control | 0.441× | 0.446× | 0 | 2 | 0.403× | 0.482× |
| development | [3.13.18](development-313.json) | H | Whole | 8.157× | 20.725× | 10 | 2 | 0.491× | 48.221× |
| development | [3.13.18](development-313.json) | H | Blocks | 2.098× | 3.013× | 11 | 1 | 0.948× | 5.017× |
| development | [3.13.18](development-313.json) | H | Control | 8.014× | 19.806× | 10 | 2 | 0.315× | 44.521× |
| development | [3.15.3](development-315.json) | H | Whole | 7.741× | 19.381× | 10 | 2 | 0.456× | 46.948× |
| development | [3.15.3](development-315.json) | H | Blocks | 2.099× | 2.981× | 11 | 1 | 0.970× | 4.537× |
| development | [3.15.3](development-315.json) | H | Control | 8.297× | 19.552× | 10 | 2 | 0.538× | 46.919× |

## Complete runs, sums of medians in ms

| Group | Python | Whole | Blocks | A | B | D | E | H | Control |
|---|---|---|---|---|---|---|---|---|---|
| test | [3.13.18](test-313.json) | 1202.011 | 143.278 | 68.785 | 76.691 | 83.225 | 68.961 | 84.267 | 30.912 |
| test | [3.15.3](test-315.json) | 307.794 | 61.227 | 30.172 | 25.632 | 27.688 | 27.591 | 26.339 | 13.801 |
| project | [3.13.18](project-313.json) | 3.713 | 2.306 | 1.582 | 1.480 | 1.581 | 1.658 | 1.726 | 0.735 |
| project | [3.15.3](project-315.json) | 4.590 | 2.968 | 1.644 | 1.653 | 1.669 | 2.246 | 1.796 | 0.802 |
| development | [3.13.18](development-313.json) | 371.569 | 54.025 | 31.937 | 31.926 | 28.544 | 30.090 | 17.928 | 355.096 |
| development | [3.15.3](development-315.json) | 251.207 | 38.642 | 19.694 | 21.343 | 17.216 | 18.736 | 12.961 | 253.419 |

## Setup through the first answer, sums of medians in ms

| Group | Python | Whole | Blocks | A | B | D | E | H | Control |
|---|---|---|---|---|---|---|---|---|---|
| test | [3.13.18](test-313.json) | 6.164 | 7.631 | 13.163 | 7.412 | 8.096 | 9.980 | 8.746 | 7.043 |
| test | [3.15.3](test-315.json) | 3.147 | 3.722 | 4.207 | 2.740 | 3.117 | 3.506 | 3.895 | 3.381 |
| project | [3.13.18](project-313.json) | 0.017 | 0.022 | 0.029 | 0.024 | 0.024 | 0.025 | 0.022 | 0.028 |
| project | [3.15.3](project-315.json) | 0.026 | 0.035 | 0.031 | 0.028 | 0.028 | 0.033 | 0.028 | 0.034 |
| development | [3.13.18](development-313.json) | 4.692 | 4.802 | 6.531 | 4.910 | 5.883 | 5.737 | 4.953 | 4.526 |
| development | [3.15.3](development-315.json) | 3.367 | 3.466 | 4.296 | 3.370 | 3.685 | 3.907 | 3.690 | 3.382 |

## Candidate comparisons with Whole

| Group | Python | Method | Baseline | GM | Sum | Wins | Losses | Min | Max |
|---|---|---|---|---|---|---|---|---|---|
| test | [3.13.18](test-313.json) | Blocks | Whole | 4.642× | 8.389× | 20 | 2 | 0.689× | 27.466× |
| test | [3.13.18](test-313.json) | A | Whole | 9.379× | 17.475× | 18 | 4 | 0.400× | 49.119× |
| test | [3.13.18](test-313.json) | B | Whole | 8.258× | 15.674× | 22 | 0 | 1.173× | 36.675× |
| test | [3.13.18](test-313.json) | D | Whole | 7.923× | 14.443× | 18 | 4 | 0.513× | 64.276× |
| test | [3.13.18](test-313.json) | E | Whole | 8.356× | 17.430× | 18 | 4 | 0.607× | 60.041× |
| test | [3.13.18](test-313.json) | H | Whole | 7.329× | 14.264× | 21 | 1 | 0.760× | 49.186× |
| test | [3.13.18](test-313.json) | Control | Whole | 19.156× | 38.885× | 22 | 0 | 1.382× | 286.804× |
| test | [3.15.3](test-315.json) | Blocks | Whole | 4.191× | 5.027× | 21 | 1 | 0.974× | 13.528× |
| test | [3.15.3](test-315.json) | A | Whole | 8.058× | 10.201× | 18 | 4 | 0.375× | 70.605× |
| test | [3.15.3](test-315.json) | B | Whole | 7.525× | 12.008× | 22 | 0 | 1.060× | 50.293× |
| test | [3.15.3](test-315.json) | D | Whole | 7.517× | 11.117× | 18 | 4 | 0.586× | 56.009× |
| test | [3.15.3](test-315.json) | E | Whole | 7.584× | 11.155× | 18 | 4 | 0.538× | 59.310× |
| test | [3.15.3](test-315.json) | H | Whole | 7.333× | 11.686× | 21 | 1 | 0.957× | 31.337× |
| test | [3.15.3](test-315.json) | Control | Whole | 15.054× | 22.303× | 22 | 0 | 1.376× | 62.012× |
| project | [3.13.18](project-313.json) | Blocks | Whole | 1.599× | 1.610× | 2 | 0 | 1.576× | 1.622× |
| project | [3.13.18](project-313.json) | A | Whole | 2.072× | 2.348× | 2 | 0 | 1.446× | 2.968× |
| project | [3.13.18](project-313.json) | B | Whole | 2.354× | 2.509× | 2 | 0 | 2.038× | 2.720× |
| project | [3.13.18](project-313.json) | D | Whole | 2.114× | 2.349× | 2 | 0 | 1.608× | 2.779× |
| project | [3.13.18](project-313.json) | E | Whole | 2.038× | 2.239× | 2 | 0 | 1.613× | 2.574× |
| project | [3.13.18](project-313.json) | H | Whole | 1.880× | 2.151× | 2 | 0 | 1.230× | 2.873× |
| project | [3.13.18](project-313.json) | Control | Whole | 4.523× | 5.050× | 2 | 0 | 3.377× | 6.058× |
| project | [3.15.3](project-315.json) | Blocks | Whole | 1.511× | 1.546× | 2 | 0 | 1.379× | 1.655× |
| project | [3.15.3](project-315.json) | A | Whole | 2.734× | 2.792× | 2 | 0 | 2.524× | 2.963× |
| project | [3.15.3](project-315.json) | B | Whole | 2.734× | 2.776× | 2 | 0 | 2.582× | 2.894× |
| project | [3.15.3](project-315.json) | D | Whole | 2.723× | 2.749× | 2 | 0 | 2.633× | 2.817× |
| project | [3.15.3](project-315.json) | E | Whole | 1.950× | 2.044× | 2 | 0 | 1.447× | 2.628× |
| project | [3.15.3](project-315.json) | H | Whole | 2.452× | 2.555× | 2 | 0 | 2.002× | 3.002× |
| project | [3.15.3](project-315.json) | Control | Whole | 5.566× | 5.723× | 2 | 0 | 4.972× | 6.231× |
| development | [3.13.18](development-313.json) | Blocks | Whole | 3.887× | 6.878× | 8 | 4 | 0.280× | 22.528× |
| development | [3.13.18](development-313.json) | A | Whole | 4.675× | 11.634× | 8 | 4 | 0.043× | 34.243× |
| development | [3.13.18](development-313.json) | B | Whole | 4.947× | 11.638× | 10 | 2 | 0.336× | 13.360× |
| development | [3.13.18](development-313.json) | D | Whole | 5.971× | 13.017× | 10 | 2 | 0.068× | 53.709× |
| development | [3.13.18](development-313.json) | E | Whole | 4.699× | 12.348× | 9 | 3 | 0.067× | 33.176× |
| development | [3.13.18](development-313.json) | H | Whole | 8.157× | 20.725× | 10 | 2 | 0.491× | 48.221× |
| development | [3.13.18](development-313.json) | Control | Whole | 1.018× | 1.046× | 8 | 4 | 0.240× | 3.622× |
| development | [3.15.3](development-315.json) | Blocks | Whole | 3.688× | 6.501× | 8 | 4 | 0.256× | 22.692× |
| development | [3.15.3](development-315.json) | A | Whole | 4.749× | 12.756× | 8 | 4 | 0.041× | 36.383× |
| development | [3.15.3](development-315.json) | B | Whole | 4.943× | 11.770× | 10 | 2 | 0.296× | 13.824× |
| development | [3.15.3](development-315.json) | D | Whole | 6.069× | 14.591× | 10 | 2 | 0.068× | 48.845× |
| development | [3.15.3](development-315.json) | E | Whole | 4.562× | 13.408× | 8 | 4 | 0.065× | 31.643× |
| development | [3.15.3](development-315.json) | H | Whole | 7.741× | 19.381× | 10 | 2 | 0.456× | 46.948× |
| development | [3.15.3](development-315.json) | Control | Whole | 0.933× | 0.991× | 6 | 6 | 0.239× | 2.918× |

## Work outside timing

Both interpreters agreed on the input and answer digests and on the counts. A byte counts each time it is passed to scan. Specialists can bypass both callbacks. The table excludes byte copying, comparison, allocation and all other algorithm work.

### Bytes passed to scan

| Group | Replies | Whole | Blocks | A | B | D | E | H | Control |
|---|---|---|---|---|---|---|---|---|---|
| test | 2,037 | 155,354,710 | 21,094,706 | 14,387,167 | 21,328,353 | 14,601,713 | 14,898,375 | 18,096,216 | 176,189 |
| project | 122 | 1,041,609 | 505,482 | 187,298 | 239,337 | 195,489 | 253,009 | 162,162 | 0 |
| development | 876 | 72,845,446 | 11,336,872 | 9,137,669 | 12,587,422 | 9,100,871 | 9,337,722 | 11,123,119 | 72,845,446 |

### Calls to merge

| Group | Replies | Whole | Blocks | A | B | D | E | H | Control |
|---|---|---|---|---|---|---|---|---|---|
| test | 2,037 | 0 | 40,704 | 28,578 | 10,494 | 23,858 | 24,101 | 12,680 | 0 |
| project | 122 | 0 | 208 | 571 | 353 | 568 | 390 | 731 | 0 |
| development | 876 | 0 | 18,819 | 15,947 | 6,565 | 12,158 | 12,943 | 4,520 | 0 |

## Every loss for the selected editor

The columns list all baselines that took less time on that stream and their ratios. A blank cell means no strict loss. The development control scans a mutable buffer after copying it to bytes.

| Group | Python | Stream | Whole | Blocks | Control |
|---|---|---|---|---|---|
| test | [3.13.18](test-313.json) | I/mixed-endings/397753 |  |  | 0.386× |
| test | [3.13.18](test-313.json) | I/mixed-endings/842261 |  |  | 0.483× |
| test | [3.13.18](test-313.json) | J/sensor-streak/397753 |  |  | 0.550× |
| test | [3.13.18](test-313.json) | J/sensor-streak/842261 |  |  | 0.716× |
| test | [3.13.18](test-313.json) | K/template-braces/397753 |  |  | 0.509× |
| test | [3.13.18](test-313.json) | K/template-braces/842261 |  |  | 0.207× |
| test | [3.13.18](test-313.json) | L/strip-scan-repair/397753 |  |  | 0.274× |
| test | [3.13.18](test-313.json) | L/strip-scan-repair/842261 | 0.760× |  | 0.201× |
| test | [3.13.18](test-313.json) | M/manuscript-counts/397753 |  |  | 0.480× |
| test | [3.13.18](test-313.json) | M/manuscript-counts/842261 |  |  | 0.285× |
| test | [3.13.18](test-313.json) | N/rack-inventory/397753 |  |  | 0.148× |
| test | [3.13.18](test-313.json) | N/rack-inventory/842261 |  |  | 0.217× |
| test | [3.13.18](test-313.json) | O/workshop-separators/397753 |  | 0.608× | 0.083× |
| test | [3.13.18](test-313.json) | O/workshop-separators/842261 |  |  | 0.282× |
| test | [3.13.18](test-313.json) | P/menu-layout/397753 |  |  | 0.889× |
| test | [3.13.18](test-313.json) | P/menu-layout/842261 |  | 0.847× | 0.587× |
| test | [3.13.18](test-313.json) | Q/tick-tape/397753 |  |  | 0.276× |
| test | [3.13.18](test-313.json) | Q/tick-tape/842261 |  |  | 0.557× |
| test | [3.13.18](test-313.json) | R/backup-exports/397753 |  | 0.929× | 0.778× |
| test | [3.13.18](test-313.json) | R/backup-exports/842261 |  | 0.922× | 0.769× |
| test | [3.13.18](test-313.json) | S/stocktake-editor/397753 |  |  | 0.552× |
| test | [3.13.18](test-313.json) | S/stocktake-editor/842261 |  |  | 0.564× |
| test | [3.15.3](test-315.json) | I/mixed-endings/397753 |  |  | 0.576× |
| test | [3.15.3](test-315.json) | I/mixed-endings/842261 |  |  | 0.640× |
| test | [3.15.3](test-315.json) | J/sensor-streak/397753 |  |  | 0.625× |
| test | [3.15.3](test-315.json) | J/sensor-streak/842261 |  |  | 0.632× |
| test | [3.15.3](test-315.json) | K/template-braces/397753 |  |  | 0.583× |
| test | [3.15.3](test-315.json) | K/template-braces/842261 |  |  | 0.607× |
| test | [3.15.3](test-315.json) | L/strip-scan-repair/397753 |  |  | 0.344× |
| test | [3.15.3](test-315.json) | L/strip-scan-repair/842261 |  |  | 0.345× |
| test | [3.15.3](test-315.json) | M/manuscript-counts/397753 |  |  | 0.406× |
| test | [3.15.3](test-315.json) | M/manuscript-counts/842261 |  |  | 0.423× |
| test | [3.15.3](test-315.json) | N/rack-inventory/397753 |  |  | 0.229× |
| test | [3.15.3](test-315.json) | N/rack-inventory/842261 |  |  | 0.218× |
| test | [3.15.3](test-315.json) | O/workshop-separators/397753 |  |  | 0.239× |
| test | [3.15.3](test-315.json) | O/workshop-separators/842261 |  |  | 0.256× |
| test | [3.15.3](test-315.json) | P/menu-layout/397753 |  |  | 0.930× |
| test | [3.15.3](test-315.json) | P/menu-layout/842261 |  |  | 0.943× |
| test | [3.15.3](test-315.json) | Q/tick-tape/397753 |  |  | 0.328× |
| test | [3.15.3](test-315.json) | Q/tick-tape/842261 |  |  | 0.661× |
| test | [3.15.3](test-315.json) | R/backup-exports/397753 |  | 0.987× | 0.747× |
| test | [3.15.3](test-315.json) | R/backup-exports/842261 | 0.957× | 0.924× | 0.696× |
| test | [3.15.3](test-315.json) | S/stocktake-editor/397753 |  |  | 0.655× |
| test | [3.15.3](test-315.json) | S/stocktake-editor/842261 |  |  | 0.646× |
| project | [3.13.18](project-313.json) | report-words |  |  | 0.474× |
| project | [3.13.18](project-313.json) | source-layout |  | 0.780× | 0.364× |
| project | [3.15.3](project-315.json) | report-words |  |  | 0.482× |
| project | [3.15.3](project-315.json) | source-layout |  |  | 0.403× |
| development | [3.13.18](development-313.json) | pasted-counters/526391 |  | 0.948× |  |
| development | [3.13.18](development-313.json) | replace-boundaries/526391 | 0.491× |  |  |
| development | [3.13.18](development-313.json) | replace-boundaries/917831 | 0.608× |  |  |
| development | [3.13.18](development-313.json) | tail-boundaries/526391 |  |  | 0.465× |
| development | [3.13.18](development-313.json) | tail-boundaries/917831 |  |  | 0.315× |
| development | [3.15.3](development-315.json) | pasted-counters/917831 |  | 0.970× |  |
| development | [3.15.3](development-315.json) | replace-boundaries/526391 | 0.456× |  |  |
| development | [3.15.3](development-315.json) | replace-boundaries/917831 | 0.462× |  |  |
| development | [3.15.3](development-315.json) | tail-boundaries/526391 |  |  | 0.538× |
| development | [3.15.3](development-315.json) | tail-boundaries/917831 |  |  | 0.681× |

## Test on CPython [3.13.18](test-313.json)

| Stream | Whole | Blocks | A | B | D | E | H | Control | H first | Whole / H |
|---|---|---|---|---|---|---|---|---|---|---|
| I/mixed-endings/397753 | 49.985 | 4.445 | 2.116 | 3.414 | 1.792 | 2.419 | 2.350 | 0.907 | 0.705 | 21.268× |
| I/mixed-endings/842261 | 95.546 | 4.282 | 2.220 | 3.457 | 1.487 | 2.764 | 2.155 | 1.041 | 0.652 | 44.346× |
| J/sensor-streak/397753 | 106.153 | 3.865 | 2.617 | 4.723 | 1.789 | 2.168 | 2.959 | 1.627 | 0.507 | 35.873× |
| J/sensor-streak/842261 | 53.409 | 3.809 | 2.017 | 2.918 | 2.531 | 2.912 | 2.615 | 1.871 | 0.539 | 20.426× |
| K/template-braces/397753 | 18.396 | 4.923 | 1.600 | 2.050 | 2.124 | 1.623 | 2.995 | 1.525 | 0.120 | 6.142× |
| K/template-braces/842261 | 55.441 | 26.243 | 1.590 | 3.674 | 14.589 | 4.693 | 12.576 | 2.606 | 0.154 | 4.408× |
| L/strip-scan-repair/397753 | 2.361 | 3.296 | 3.772 | 1.225 | 3.544 | 3.505 | 1.772 | 0.486 | 0.092 | 1.332× |
| L/strip-scan-repair/842261 | 2.549 | 3.699 | 6.368 | 0.764 | 4.968 | 4.197 | 3.351 | 0.675 | 0.141 | 0.760× |
| M/manuscript-counts/397753 | 32.927 | 5.184 | 1.812 | 2.346 | 1.846 | 1.917 | 1.625 | 0.780 | 0.217 | 20.263× |
| M/manuscript-counts/842261 | 125.832 | 7.225 | 2.828 | 4.731 | 2.247 | 2.963 | 2.558 | 0.729 | 0.421 | 49.186× |
| N/rack-inventory/397753 | 296.454 | 11.125 | 6.035 | 8.083 | 8.912 | 4.937 | 6.987 | 1.034 | 0.844 | 42.427× |
| N/rack-inventory/842261 | 106.880 | 6.365 | 3.536 | 11.367 | 5.352 | 3.656 | 6.138 | 1.331 | 1.133 | 17.413× |
| O/workshop-separators/397753 | 61.614 | 5.618 | 3.200 | 4.080 | 4.787 | 4.286 | 9.239 | 0.771 | 0.901 | 6.669× |
| O/workshop-separators/842261 | 41.579 | 4.796 | 3.201 | 3.138 | 3.322 | 2.961 | 4.348 | 1.227 | 0.434 | 9.564× |
| P/menu-layout/397753 | 4.781 | 2.040 | 0.775 | 0.999 | 1.223 | 0.799 | 1.361 | 1.210 | 0.080 | 3.513× |
| P/menu-layout/842261 | 2.250 | 1.265 | 0.422 | 0.502 | 0.514 | 0.896 | 1.494 | 0.876 | 0.038 | 1.507× |
| Q/tick-tape/397753 | 6.686 | 5.000 | 2.789 | 4.314 | 3.894 | 3.520 | 3.229 | 0.893 | 0.118 | 2.071× |
| Q/tick-tape/842261 | 119.116 | 27.675 | 2.946 | 4.320 | 3.689 | 3.502 | 5.231 | 2.914 | 1.382 | 22.772× |
| R/backup-exports/397753 | 5.198 | 4.432 | 8.629 | 4.298 | 6.166 | 6.543 | 4.769 | 3.712 | 0.075 | 1.090× |
| R/backup-exports/842261 | 5.362 | 4.655 | 9.144 | 4.573 | 6.858 | 7.133 | 5.049 | 3.880 | 0.075 | 1.062× |
| S/stocktake-editor/397753 | 5.081 | 1.790 | 0.601 | 0.914 | 0.798 | 0.799 | 0.758 | 0.419 | 0.065 | 6.699× |
| S/stocktake-editor/842261 | 4.412 | 1.548 | 0.567 | 0.801 | 0.794 | 0.769 | 0.708 | 0.399 | 0.056 | 6.230× |

## Test on CPython [3.15.3](test-315.json)

| Stream | Whole | Blocks | A | B | D | E | H | Control | H first | Whole / H |
|---|---|---|---|---|---|---|---|---|---|---|
| I/mixed-endings/397753 | 20.404 | 1.566 | 0.822 | 1.294 | 0.662 | 0.845 | 0.694 | 0.400 | 0.257 | 29.389× |
| I/mixed-endings/842261 | 21.318 | 1.576 | 0.824 | 1.299 | 0.681 | 0.908 | 0.680 | 0.435 | 0.261 | 31.337× |
| J/sensor-streak/397753 | 16.475 | 1.316 | 0.627 | 1.630 | 0.618 | 0.696 | 0.896 | 0.560 | 0.217 | 18.389× |
| J/sensor-streak/842261 | 18.408 | 1.422 | 0.698 | 1.483 | 0.624 | 0.746 | 0.955 | 0.603 | 0.239 | 19.272× |
| K/template-braces/397753 | 4.147 | 1.646 | 0.608 | 0.558 | 0.697 | 0.695 | 0.892 | 0.520 | 0.052 | 4.648× |
| K/template-braces/842261 | 4.149 | 1.607 | 0.508 | 0.529 | 0.675 | 0.624 | 0.914 | 0.554 | 0.052 | 4.540× |
| L/strip-scan-repair/397753 | 1.658 | 1.584 | 2.319 | 0.513 | 1.859 | 1.925 | 1.124 | 0.387 | 0.061 | 1.475× |
| L/strip-scan-repair/842261 | 1.602 | 1.645 | 2.376 | 0.522 | 1.826 | 2.073 | 1.129 | 0.390 | 0.065 | 1.419× |
| M/manuscript-counts/397753 | 15.002 | 1.665 | 0.641 | 0.725 | 0.559 | 0.717 | 0.596 | 0.242 | 0.114 | 25.183× |
| M/manuscript-counts/842261 | 14.711 | 1.431 | 0.619 | 0.694 | 0.577 | 0.721 | 0.574 | 0.243 | 0.109 | 25.646× |
| N/rack-inventory/397753 | 18.026 | 1.642 | 0.827 | 1.640 | 1.507 | 0.848 | 1.417 | 0.325 | 0.221 | 12.722× |
| N/rack-inventory/842261 | 18.125 | 1.587 | 0.839 | 1.669 | 1.542 | 0.841 | 1.440 | 0.314 | 0.217 | 12.589× |
| O/workshop-separators/397753 | 14.179 | 1.655 | 0.827 | 1.289 | 1.038 | 0.888 | 1.216 | 0.291 | 0.164 | 11.658× |
| O/workshop-separators/842261 | 14.258 | 1.718 | 0.890 | 1.379 | 1.086 | 0.926 | 1.242 | 0.318 | 0.169 | 11.479× |
| P/menu-layout/397753 | 1.978 | 0.799 | 0.303 | 0.313 | 0.335 | 0.375 | 0.422 | 0.392 | 0.030 | 4.685× |
| P/menu-layout/842261 | 2.050 | 0.758 | 0.300 | 0.359 | 0.354 | 0.378 | 0.433 | 0.409 | 0.030 | 4.731× |
| Q/tick-tape/397753 | 6.865 | 4.283 | 1.454 | 2.039 | 2.062 | 1.771 | 1.783 | 0.585 | 0.118 | 3.849× |
| Q/tick-tape/842261 | 103.750 | 26.499 | 1.469 | 2.063 | 1.852 | 1.749 | 3.951 | 2.614 | 1.348 | 26.256× |
| R/backup-exports/397753 | 2.323 | 2.196 | 5.820 | 2.125 | 3.676 | 4.198 | 2.225 | 1.661 | 0.043 | 1.044× |
| R/backup-exports/842261 | 2.444 | 2.360 | 6.521 | 2.307 | 4.172 | 4.541 | 2.555 | 1.777 | 0.044 | 0.957× |
| S/stocktake-editor/397753 | 3.031 | 1.192 | 0.439 | 0.605 | 0.637 | 0.555 | 0.605 | 0.396 | 0.042 | 5.012× |
| S/stocktake-editor/842261 | 2.891 | 1.078 | 0.443 | 0.598 | 0.648 | 0.571 | 0.595 | 0.384 | 0.040 | 4.861× |

## Project on CPython [3.13.18](project-313.json)

| Stream | Whole | Blocks | A | B | D | E | H | Control | H first | Whole / H |
|---|---|---|---|---|---|---|---|---|---|---|
| report-words | 2.780 | 1.714 | 0.937 | 1.022 | 1.000 | 1.080 | 0.968 | 0.459 | 0.012 | 2.873× |
| source-layout | 0.933 | 0.592 | 0.645 | 0.458 | 0.580 | 0.578 | 0.759 | 0.276 | 0.010 | 1.230× |

## Project on CPython [3.15.3](project-315.json)

| Stream | Whole | Blocks | A | B | D | E | H | Control | H first | Whole / H |
|---|---|---|---|---|---|---|---|---|---|---|
| report-words | 2.981 | 1.802 | 1.006 | 1.030 | 1.058 | 1.134 | 0.993 | 0.478 | 0.013 | 3.002× |
| source-layout | 1.609 | 1.166 | 0.637 | 0.623 | 0.611 | 1.111 | 0.803 | 0.324 | 0.015 | 2.002× |

## Development on CPython [3.13.18](development-313.json)

| Stream | Whole | Blocks | A | B | D | E | H | Control | H first | Whole / H |
|---|---|---|---|---|---|---|---|---|---|---|
| first-minimum/526391 | 44.139 | 2.001 | 1.304 | 3.649 | 0.986 | 1.523 | 1.044 | 44.435 | 0.631 | 42.265× |
| first-minimum/917831 | 58.367 | 2.591 | 1.704 | 4.369 | 1.087 | 1.759 | 1.210 | 53.889 | 0.695 | 48.221× |
| local-counters/526391 | 51.825 | 3.169 | 1.628 | 3.945 | 1.329 | 2.158 | 1.212 | 49.469 | 0.718 | 42.775× |
| local-counters/917831 | 32.761 | 1.937 | 1.062 | 2.620 | 0.752 | 1.096 | 0.742 | 32.813 | 0.493 | 44.163× |
| pasted-counters/526391 | 35.119 | 2.359 | 1.439 | 3.052 | 2.547 | 1.911 | 2.488 | 33.095 | 0.411 | 14.113× |
| pasted-counters/917831 | 35.278 | 2.972 | 2.103 | 3.359 | 3.120 | 2.943 | 2.163 | 29.973 | 0.413 | 16.310× |
| replace-boundaries/526391 | 0.230 | 0.823 | 5.360 | 0.684 | 3.097 | 3.425 | 0.468 | 0.960 | 0.024 | 0.491× |
| replace-boundaries/917831 | 0.468 | 1.036 | 10.018 | 1.242 | 6.861 | 6.826 | 0.769 | 1.321 | 0.032 | 0.608× |
| tail-boundaries/526391 | 0.162 | 0.238 | 0.225 | 0.089 | 0.089 | 0.235 | 0.131 | 0.061 | 0.011 | 1.239× |
| tail-boundaries/917831 | 0.319 | 0.540 | 0.594 | 0.184 | 0.161 | 0.269 | 0.280 | 0.088 | 0.018 | 1.142× |
| weighted-sum/526391 | 56.345 | 18.351 | 3.306 | 4.301 | 4.337 | 4.046 | 3.658 | 54.452 | 0.761 | 15.403× |
| weighted-sum/917831 | 56.555 | 18.009 | 3.193 | 4.432 | 4.178 | 3.898 | 3.763 | 54.540 | 0.745 | 15.031× |

## Development on CPython [3.15.3](development-315.json)

| Stream | Whole | Blocks | A | B | D | E | H | Control | H first | Whole / H |
|---|---|---|---|---|---|---|---|---|---|---|
| first-minimum/526391 | 47.522 | 2.094 | 1.306 | 3.811 | 0.973 | 1.513 | 1.012 | 47.492 | 0.651 | 46.948× |
| first-minimum/917831 | 49.175 | 2.174 | 1.384 | 3.973 | 1.030 | 1.554 | 1.150 | 47.360 | 0.723 | 42.758× |
| local-counters/526391 | 16.982 | 1.105 | 0.644 | 1.355 | 0.446 | 0.688 | 0.442 | 17.130 | 0.268 | 38.405× |
| local-counters/917831 | 17.870 | 1.143 | 0.680 | 1.386 | 0.472 | 0.732 | 0.488 | 19.037 | 0.283 | 36.644× |
| pasted-counters/526391 | 14.639 | 1.299 | 0.814 | 1.331 | 1.167 | 0.928 | 1.264 | 14.244 | 0.224 | 11.578× |
| pasted-counters/917831 | 14.712 | 1.245 | 0.820 | 1.451 | 1.174 | 1.017 | 1.283 | 14.640 | 0.222 | 11.464× |
| replace-boundaries/526391 | 0.185 | 0.724 | 4.471 | 0.625 | 2.635 | 2.841 | 0.406 | 0.773 | 0.019 | 0.456× |
| replace-boundaries/917831 | 0.191 | 0.735 | 4.475 | 0.621 | 2.817 | 2.922 | 0.413 | 0.789 | 0.019 | 0.462× |
| tail-boundaries/526391 | 0.168 | 0.225 | 0.202 | 0.082 | 0.079 | 0.210 | 0.115 | 0.062 | 0.010 | 1.459× |
| tail-boundaries/917831 | 0.170 | 0.230 | 0.200 | 0.076 | 0.073 | 0.209 | 0.085 | 0.058 | 0.010 | 1.987× |
| weighted-sum/526391 | 44.658 | 13.226 | 2.353 | 3.384 | 3.258 | 3.160 | 3.118 | 46.724 | 0.646 | 14.323× |
| weighted-sum/917831 | 44.933 | 14.442 | 2.345 | 3.250 | 3.093 | 2.962 | 3.183 | 45.109 | 0.615 | 14.115× |

See the [source identities](sources.json), [work accounting](C/README.md) and [replay steps](README.md). No table can establish behavior on another machine.
