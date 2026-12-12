# Confirmation on 44 new streams

The [development recording](development.json) [selected](CHOICE.md) [Combined](combined/README.md) before the new programs were opened. Original is the [previous checked writer](../native/README.md). Direct takes the lower median among the specialist, Whole and Unchanged per stream, separately for the full and first-response clocks. Both native writers check input types and integer limits. See the [plan](PLAN.md).

Each pass includes 5,726 complete replies totalling 15,984,508 bytes. Eleven application families each contribute two scenarios and two seeds. Each row uses the same streams on a single host. Full covers setup, every reply and releasing the writer. First stops after the initial reply. Both start with the extension loaded.

## Sums of medians in milliseconds

One warm pass precedes eight balanced rounds. Overall divides the time for the comparison method by Combined. Wins count strictly lower medians for Combined. Min, middle and max summarize individual ratios.

| CPython | Clock | Compared with | Control | Combined | Overall | Wins | Streams | Min | Middle | Max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [3.13.18](test-313.json) | Full | Original | 15.132 | 5.449 | 2.777× | 44 | 44 | 1.034× | 1.706× | 4.634× |
| [3.13.18](test-313.json) | Full | Direct | 6.163 | 5.449 | 1.131× | 30 | 44 | 0.367× | 1.590× | 3.513× |
| [3.13.18](test-313.json) | First | Original | 0.993 | 0.535 | 1.855× | 44 | 44 | 1.181× | 1.881× | 2.952× |
| [3.13.18](test-313.json) | First | Direct | 0.856 | 0.535 | 1.599× | 42 | 44 | 0.852× | 1.763× | 2.811× |
| [3.15.3](test-315.json) | Full | Original | 15.799 | 5.658 | 2.792× | 44 | 44 | 1.036× | 1.810× | 4.517× |
| [3.15.3](test-315.json) | Full | Direct | 6.484 | 5.658 | 1.146× | 30 | 44 | 0.378× | 1.590× | 3.777× |
| [3.15.3](test-315.json) | First | Original | 1.006 | 0.547 | 1.839× | 44 | 44 | 1.189× | 1.916× | 3.000× |
| [3.15.3](test-315.json) | First | Direct | 0.827 | 0.547 | 1.511× | 42 | 44 | 0.875× | 1.706× | 2.306× |

## Build and first load

Single observations in ms from compiling and loading a new binary. The native paths used separate builds in the same interpreter. Always include startup when deciding whether to use an optional build.

| CPython | Writer | Build | Load |
|---|---:|---:|---:|
| [3.13.18](test-313.json) | Combined | 183.109 | 29.578 |
| [3.13.18](test-313.json) | Original | 216.403 | 32.437 |
| [3.15.3](test-315.json) | Combined | 182.911 | 27.257 |
| [3.15.3](test-315.json) | Original | 188.584 | 29.539 |

## Whole streams in ms on CPython [3.13.18](test-313.json)

| Stream | Fields | Frames | Special | Whole | Unchanged | Checked | Trusted | Template | Original | Combined | Original / Combined | Direct / Combined |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [I/rolling-consumption/510677](I/README.md) | 288 | 96 | 0.160 | 3.384 | 3.405 | 3.619 | 2.496 | 2.372 | 0.477 | 0.181 | 2.632× | 0.881× |
| [I/rolling-consumption/849127](I/README.md) | 288 | 96 | 0.168 | 3.515 | 3.615 | 3.718 | 2.576 | 2.299 | 0.501 | 0.197 | 2.541× | 0.852× |
| [I/tariff-ledger/510677](I/README.md) | 192 | 96 | 0.261 | 2.709 | 2.719 | 1.504 | 0.765 | 1.271 | 0.111 | 0.074 | 1.497× | 3.513× |
| [I/tariff-ledger/849127](I/README.md) | 192 | 96 | 0.260 | 2.706 | 2.725 | 1.500 | 0.769 | 1.280 | 0.112 | 0.075 | 1.490× | 3.448× |
| [J/j-edition-previews/510677](J/README.md) | 10 | 138 | 0.118 | 0.346 | 0.352 | 0.313 | 0.260 | 0.266 | 0.140 | 0.103 | 1.355× | 1.147× |
| [J/j-edition-previews/849127](J/README.md) | 10 | 143 | 0.119 | 0.357 | 0.366 | 0.323 | 0.270 | 0.273 | 0.145 | 0.107 | 1.355× | 1.110× |
| [J/j-loan-counts/510677](J/README.md) | 240 | 120 | 0.139 | 3.567 | 3.226 | 2.227 | 0.994 | 2.197 | 0.167 | 0.099 | 1.690× | 1.402× |
| [J/j-loan-counts/849127](J/README.md) | 240 | 120 | 0.134 | 3.423 | 3.004 | 2.109 | 0.983 | 2.040 | 0.165 | 0.096 | 1.723× | 1.403× |
| [K/fan-pulses/510677](K/README.md) | 96 | 192 | 0.122 | 2.792 | 2.807 | 1.993 | 1.246 | 1.768 | 0.277 | 0.138 | 2.003× | 0.883× |
| [K/fan-pulses/849127](K/README.md) | 96 | 192 | 0.124 | 2.844 | 2.827 | 2.023 | 1.271 | 1.809 | 0.284 | 0.140 | 2.033× | 0.887× |
| [K/zone-modes/510677](K/README.md) | 144 | 180 | 0.119 | 3.457 | 1.792 | 1.176 | 0.465 | 1.122 | 0.078 | 0.049 | 1.609× | 2.449× |
| [K/zone-modes/849127](K/README.md) | 144 | 180 | 0.115 | 3.442 | 1.679 | 1.150 | 0.434 | 1.119 | 0.078 | 0.049 | 1.581× | 2.335× |
| [L/catalogue-build-phases/510677](L/README.md) | 192 | 108 | 0.142 | 2.475 | 2.469 | 2.783 | 2.184 | 1.738 | 1.284 | 0.348 | 3.688× | 0.409× |
| [L/catalogue-build-phases/849127](L/README.md) | 192 | 108 | 0.142 | 2.424 | 2.436 | 2.769 | 2.187 | 1.728 | 1.305 | 0.351 | 3.716× | 0.403× |
| [L/placeholder-review/510677](L/README.md) | 48 | 85 | 0.234 | 1.534 | 1.357 | 0.396 | 0.267 | 0.394 | 0.128 | 0.122 | 1.048× | 1.908× |
| [L/placeholder-review/849127](L/README.md) | 48 | 85 | 0.244 | 1.712 | 1.511 | 0.406 | 0.276 | 0.426 | 0.136 | 0.132 | 1.034× | 1.851× |
| [M/drum-triggers/510677](M/README.md) | 8 | 160 | 0.016 | 0.277 | 0.287 | 0.175 | 0.117 | 0.176 | 0.013 | 0.009 | 1.528× | 1.774× |
| [M/drum-triggers/849127](M/README.md) | 8 | 160 | 0.016 | 0.275 | 0.285 | 0.174 | 0.116 | 0.176 | 0.013 | 0.009 | 1.574× | 1.902× |
| [M/filter-motion/510677](M/README.md) | 8 | 192 | 0.064 | 0.345 | 0.354 | 0.284 | 0.213 | 0.180 | 0.033 | 0.020 | 1.622× | 3.137× |
| [M/filter-motion/849127](M/README.md) | 8 | 192 | 0.062 | 0.350 | 0.359 | 0.283 | 0.211 | 0.180 | 0.032 | 0.018 | 1.740× | 3.407× |
| [N/concourse-notices/510677](N/README.md) | 17 | 144 | 0.092 | 0.648 | 0.657 | 0.587 | 0.501 | 0.507 | 0.334 | 0.250 | 1.333× | 0.367× |
| [N/concourse-notices/849127](N/README.md) | 17 | 144 | 0.094 | 0.650 | 0.658 | 0.592 | 0.507 | 0.513 | 0.330 | 0.250 | 1.319× | 0.378× |
| [N/shuttle-sign/510677](N/README.md) | 7 | 180 | 0.047 | 0.329 | 0.342 | 0.300 | 0.253 | 0.245 | 0.134 | 0.033 | 4.045× | 1.430× |
| [N/shuttle-sign/849127](N/README.md) | 7 | 180 | 0.048 | 0.337 | 0.347 | 0.303 | 0.256 | 0.247 | 0.135 | 0.033 | 4.087× | 1.440× |
| [O/club-standings/510677](O/README.md) | 128 | 97 | 0.236 | 1.790 | 1.808 | 1.097 | 0.745 | 1.007 | 0.341 | 0.140 | 2.434× | 1.686× |
| [O/club-standings/849127](O/README.md) | 128 | 97 | 0.237 | 1.810 | 1.817 | 1.097 | 0.762 | 1.012 | 0.357 | 0.141 | 2.530× | 1.678× |
| [O/deal-board/510677](O/README.md) | 32 | 48 | 0.021 | 0.244 | 0.247 | 0.224 | 0.159 | 0.155 | 0.029 | 0.014 | 2.092× | 1.502× |
| [O/deal-board/849127](O/README.md) | 32 | 48 | 0.021 | 0.246 | 0.248 | 0.215 | 0.150 | 0.152 | 0.029 | 0.014 | 2.051× | 1.501× |
| [P/localized-tests/510677](P/README.md) | 192 | 113 | 0.355 | 5.205 | 4.405 | 1.222 | 0.618 | 1.245 | 0.147 | 0.108 | 1.364× | 3.296× |
| [P/localized-tests/849127](P/README.md) | 192 | 119 | 0.357 | 5.490 | 4.351 | 1.245 | 0.617 | 1.286 | 0.147 | 0.108 | 1.354× | 3.300× |
| [P/runner-phases/510677](P/README.md) | 128 | 120 | 0.135 | 2.157 | 2.138 | 1.941 | 1.509 | 1.437 | 0.903 | 0.282 | 3.196× | 0.478× |
| [P/runner-phases/849127](P/README.md) | 128 | 120 | 0.135 | 2.108 | 2.119 | 1.965 | 1.537 | 1.462 | 0.920 | 0.284 | 3.239× | 0.475× |
| [Q/weekday-digits/510677](Q/README.md) | 120 | 160 | 0.068 | 2.547 | 0.662 | 1.036 | 0.259 | 0.948 | 0.052 | 0.034 | 1.534× | 1.985× |
| [Q/weekday-digits/849127](Q/README.md) | 120 | 160 | 0.069 | 2.553 | 0.659 | 1.023 | 0.260 | 0.944 | 0.053 | 0.035 | 1.534× | 1.983× |
| [Q/world-clocks/510677](Q/README.md) | 40 | 150 | 0.105 | 0.894 | 0.893 | 1.034 | 0.851 | 0.534 | 0.546 | 0.124 | 4.387× | 0.846× |
| [Q/world-clocks/849127](Q/README.md) | 40 | 150 | 0.106 | 0.900 | 0.904 | 1.030 | 0.865 | 0.534 | 0.542 | 0.124 | 4.387× | 0.856× |
| [R/layer-switches/510677](R/README.md) | 240 | 120 | 0.165 | 3.856 | 3.077 | 1.833 | 0.706 | 1.675 | 0.096 | 0.064 | 1.504× | 2.578× |
| [R/layer-switches/849127](R/README.md) | 240 | 120 | 0.141 | 3.849 | 2.696 | 1.770 | 0.630 | 1.582 | 0.083 | 0.059 | 1.400× | 2.381× |
| [R/path-rotation/510677](R/README.md) | 144 | 151 | 0.361 | 3.455 | 3.441 | 3.889 | 3.262 | 1.882 | 2.151 | 0.469 | 4.582× | 0.769× |
| [R/path-rotation/849127](R/README.md) | 144 | 151 | 0.361 | 3.459 | 3.445 | 3.897 | 3.268 | 1.885 | 2.158 | 0.466 | 4.634× | 0.776× |
| [S/hex-grid-progress/510677](S/README.md) | 16 | 97 | 0.039 | 0.294 | 0.258 | 0.134 | 0.088 | 0.134 | 0.030 | 0.020 | 1.492× | 1.959× |
| [S/hex-grid-progress/849127](S/README.md) | 16 | 97 | 0.039 | 0.294 | 0.257 | 0.134 | 0.087 | 0.133 | 0.030 | 0.020 | 1.477× | 1.933× |
| [S/prefix-flip-stack/510677](S/README.md) | 60 | 111 | 0.086 | 0.870 | 0.877 | 0.627 | 0.358 | 0.585 | 0.051 | 0.028 | 1.826× | 3.094× |
| [S/prefix-flip-stack/849127](S/README.md) | 60 | 110 | 0.086 | 0.861 | 0.866 | 0.645 | 0.379 | 0.599 | 0.055 | 0.030 | 1.852× | 2.889× |

## Whole streams in ms on CPython [3.15.3](test-315.json)

| Stream | Fields | Frames | Special | Whole | Unchanged | Checked | Trusted | Template | Original | Combined | Original / Combined | Direct / Combined |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [I/rolling-consumption/510677](I/README.md) | 288 | 96 | 0.171 | 2.653 | 2.654 | 3.526 | 2.606 | 2.419 | 0.522 | 0.185 | 2.815× | 0.924× |
| [I/rolling-consumption/849127](I/README.md) | 288 | 96 | 0.173 | 2.690 | 2.679 | 3.542 | 2.668 | 2.257 | 0.534 | 0.191 | 2.805× | 0.907× |
| [I/tariff-ledger/510677](I/README.md) | 192 | 96 | 0.280 | 2.049 | 2.067 | 1.436 | 0.826 | 1.234 | 0.115 | 0.074 | 1.558× | 3.777× |
| [I/tariff-ledger/849127](I/README.md) | 192 | 96 | 0.279 | 2.035 | 2.053 | 1.432 | 0.823 | 1.227 | 0.117 | 0.076 | 1.535× | 3.672× |
| [J/j-edition-previews/510677](J/README.md) | 10 | 138 | 0.131 | 0.355 | 0.355 | 0.325 | 0.278 | 0.270 | 0.152 | 0.115 | 1.322× | 1.133× |
| [J/j-edition-previews/849127](J/README.md) | 10 | 143 | 0.122 | 0.344 | 0.349 | 0.313 | 0.275 | 0.259 | 0.149 | 0.111 | 1.343× | 1.097× |
| [J/j-loan-counts/510677](J/README.md) | 240 | 120 | 0.148 | 2.810 | 2.490 | 1.947 | 1.026 | 1.976 | 0.171 | 0.095 | 1.803× | 1.566× |
| [J/j-loan-counts/849127](J/README.md) | 240 | 120 | 0.147 | 2.811 | 2.489 | 1.980 | 1.034 | 1.978 | 0.174 | 0.096 | 1.817× | 1.542× |
| [K/fan-pulses/510677](K/README.md) | 96 | 192 | 0.155 | 2.263 | 2.273 | 2.093 | 1.436 | 1.915 | 0.324 | 0.159 | 2.032× | 0.973× |
| [K/fan-pulses/849127](K/README.md) | 96 | 192 | 0.136 | 2.112 | 2.113 | 1.966 | 1.365 | 1.758 | 0.298 | 0.142 | 2.098× | 0.956× |
| [K/zone-modes/510677](K/README.md) | 144 | 180 | 0.136 | 2.649 | 1.410 | 0.963 | 0.501 | 0.912 | 0.089 | 0.058 | 1.517× | 2.323× |
| [K/zone-modes/849127](K/README.md) | 144 | 180 | 0.129 | 2.664 | 1.319 | 0.952 | 0.474 | 0.874 | 0.086 | 0.057 | 1.510× | 2.261× |
| [L/catalogue-build-phases/510677](L/README.md) | 192 | 108 | 0.147 | 1.875 | 1.870 | 2.479 | 2.118 | 1.533 | 1.342 | 0.362 | 3.710× | 0.406× |
| [L/catalogue-build-phases/849127](L/README.md) | 192 | 108 | 0.161 | 1.915 | 1.926 | 2.619 | 2.223 | 1.592 | 1.401 | 0.378 | 3.710× | 0.427× |
| [L/placeholder-review/510677](L/README.md) | 48 | 85 | 0.252 | 1.466 | 1.318 | 0.375 | 0.279 | 0.369 | 0.131 | 0.125 | 1.052× | 2.019× |
| [L/placeholder-review/849127](L/README.md) | 48 | 85 | 0.259 | 1.653 | 1.458 | 0.375 | 0.285 | 0.377 | 0.138 | 0.133 | 1.036× | 1.946× |
| [M/drum-triggers/510677](M/README.md) | 8 | 160 | 0.013 | 0.262 | 0.271 | 0.170 | 0.123 | 0.169 | 0.015 | 0.009 | 1.633× | 1.422× |
| [M/drum-triggers/849127](M/README.md) | 8 | 160 | 0.013 | 0.261 | 0.269 | 0.170 | 0.123 | 0.168 | 0.015 | 0.009 | 1.627× | 1.468× |
| [M/filter-motion/510677](M/README.md) | 8 | 192 | 0.068 | 0.330 | 0.342 | 0.298 | 0.232 | 0.174 | 0.038 | 0.021 | 1.789× | 3.253× |
| [M/filter-motion/849127](M/README.md) | 8 | 192 | 0.066 | 0.329 | 0.336 | 0.284 | 0.229 | 0.175 | 0.036 | 0.019 | 1.916× | 3.495× |
| [N/concourse-notices/510677](N/README.md) | 17 | 144 | 0.096 | 0.600 | 0.615 | 0.569 | 0.510 | 0.491 | 0.340 | 0.254 | 1.337× | 0.379× |
| [N/concourse-notices/849127](N/README.md) | 17 | 144 | 0.096 | 0.599 | 0.609 | 0.563 | 0.512 | 0.476 | 0.339 | 0.255 | 1.331× | 0.378× |
| [N/shuttle-sign/510677](N/README.md) | 7 | 180 | 0.054 | 0.308 | 0.317 | 0.284 | 0.254 | 0.211 | 0.137 | 0.034 | 3.986× | 1.567× |
| [N/shuttle-sign/849127](N/README.md) | 7 | 180 | 0.053 | 0.311 | 0.317 | 0.285 | 0.254 | 0.212 | 0.137 | 0.034 | 4.005× | 1.560× |
| [O/club-standings/510677](O/README.md) | 128 | 97 | 0.238 | 1.378 | 1.400 | 0.960 | 0.742 | 0.874 | 0.360 | 0.147 | 2.447× | 1.618× |
| [O/club-standings/849127](O/README.md) | 128 | 97 | 0.238 | 1.385 | 1.399 | 0.993 | 0.759 | 0.892 | 0.366 | 0.148 | 2.479× | 1.613× |
| [O/deal-board/510677](O/README.md) | 32 | 48 | 0.024 | 0.207 | 0.209 | 0.214 | 0.160 | 0.154 | 0.032 | 0.014 | 2.239× | 1.679× |
| [O/deal-board/849127](O/README.md) | 32 | 48 | 0.024 | 0.207 | 0.210 | 0.213 | 0.160 | 0.150 | 0.032 | 0.014 | 2.231× | 1.687× |
| [P/localized-tests/510677](P/README.md) | 192 | 113 | 0.362 | 5.162 | 4.373 | 1.040 | 0.648 | 1.057 | 0.151 | 0.112 | 1.352× | 3.248× |
| [P/localized-tests/849127](P/README.md) | 192 | 119 | 0.362 | 5.370 | 4.310 | 1.039 | 0.648 | 1.053 | 0.150 | 0.110 | 1.363× | 3.292× |
| [P/runner-phases/510677](P/README.md) | 128 | 120 | 0.139 | 1.557 | 1.558 | 1.823 | 1.507 | 1.312 | 0.958 | 0.291 | 3.297× | 0.476× |
| [P/runner-phases/849127](P/README.md) | 128 | 120 | 0.144 | 1.575 | 1.557 | 1.817 | 1.545 | 1.361 | 0.979 | 0.303 | 3.238× | 0.475× |
| [Q/weekday-digits/510677](Q/README.md) | 120 | 160 | 0.072 | 1.971 | 0.520 | 0.898 | 0.275 | 0.877 | 0.055 | 0.035 | 1.579× | 2.055× |
| [Q/weekday-digits/849127](Q/README.md) | 120 | 160 | 0.074 | 1.992 | 0.520 | 0.906 | 0.277 | 0.879 | 0.057 | 0.037 | 1.564× | 2.004× |
| [Q/world-clocks/510677](Q/README.md) | 40 | 150 | 0.107 | 0.724 | 0.722 | 0.954 | 0.853 | 0.481 | 0.553 | 0.127 | 4.346× | 0.844× |
| [Q/world-clocks/849127](Q/README.md) | 40 | 150 | 0.109 | 0.716 | 0.722 | 0.961 | 0.855 | 0.481 | 0.553 | 0.128 | 4.328× | 0.852× |
| [R/layer-switches/510677](R/README.md) | 240 | 120 | 0.156 | 2.863 | 2.220 | 1.621 | 0.708 | 1.467 | 0.083 | 0.058 | 1.423× | 2.671× |
| [R/layer-switches/849127](R/README.md) | 240 | 120 | 0.148 | 2.911 | 2.058 | 1.579 | 0.662 | 1.461 | 0.083 | 0.057 | 1.444× | 2.578× |
| [R/path-rotation/510677](R/README.md) | 144 | 151 | 0.363 | 3.283 | 3.256 | 3.592 | 3.211 | 1.714 | 2.199 | 0.487 | 4.513× | 0.746× |
| [R/path-rotation/849127](R/README.md) | 144 | 151 | 0.366 | 3.265 | 3.266 | 3.572 | 3.212 | 1.699 | 2.195 | 0.486 | 4.517× | 0.752× |
| [S/hex-grid-progress/510677](S/README.md) | 16 | 97 | 0.041 | 0.264 | 0.232 | 0.128 | 0.099 | 0.128 | 0.034 | 0.024 | 1.430× | 1.736× |
| [S/hex-grid-progress/849127](S/README.md) | 16 | 97 | 0.039 | 0.247 | 0.218 | 0.120 | 0.091 | 0.117 | 0.032 | 0.022 | 1.445× | 1.775× |
| [S/prefix-flip-stack/510677](S/README.md) | 60 | 111 | 0.099 | 0.779 | 0.790 | 0.647 | 0.413 | 0.627 | 0.065 | 0.034 | 1.886× | 2.869× |
| [S/prefix-flip-stack/849127](S/README.md) | 60 | 110 | 0.095 | 0.731 | 0.748 | 0.673 | 0.442 | 0.607 | 0.062 | 0.033 | 1.907× | 2.900× |

## Traced memory on independent fixtures

The [probe](H/README.md) uses separate processes and generated data. Sizes are bytes traced by Python, including Python-managed extension scratch. One shot, sparse and dense are peaks. Stream 1 and last are retained amounts for the reused writer including generated inputs. Clear drops references and keeps the layout. These are single observations. No process RSS was measured.

| Writer | Fields | Last frame | One shot | Sparse | Dense | Stream 1 | Stream last | Clear |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [Original 3.13.18](H/original-313.json) | 16 | 512 | 3,793 | 3,068 | 3,492 | 3,305 | 3,305 | 2,078 |
| [Original 3.13.18](H/original-313.json) | 256 | 128 | 49,505 | 41,828 | 48,612 | 45,545 | 45,545 | 27,038 |
| [Original 3.13.18](H/original-313.json) | 4096 | 32 | 887,877 | 661,988 | 770,532 | 721,385 | 721,385 | 426,398 |
| [Combined 3.13.18](H/combined-313.json) | 16 | 512 | 3,156 | 3,068 | 3,312 | 3,305 | 3,305 | 2,078 |
| [Combined 3.13.18](H/combined-313.json) | 256 | 128 | 38,676 | 41,828 | 45,732 | 45,545 | 45,545 | 27,038 |
| [Combined 3.13.18](H/combined-313.json) | 4096 | 32 | 670,789 | 661,988 | 724,452 | 721,385 | 721,385 | 426,398 |
| [Original 3.15.3](H/original-315.json) | 16 | 512 | 3,825 | 3,100 | 3,524 | 3,345 | 3,345 | 2,110 |
| [Original 3.15.3](H/original-315.json) | 256 | 128 | 49,537 | 41,860 | 48,644 | 45,585 | 45,585 | 27,070 |
| [Original 3.15.3](H/original-315.json) | 4096 | 32 | 878,689 | 662,020 | 770,564 | 721,425 | 721,425 | 426,430 |
| [Combined 3.15.3](H/combined-315.json) | 16 | 512 | 3,188 | 3,100 | 3,344 | 3,345 | 3,345 | 2,110 |
| [Combined 3.15.3](H/combined-315.json) | 256 | 128 | 38,708 | 41,860 | 45,764 | 45,585 | 45,585 | 27,070 |
| [Combined 3.15.3](H/combined-315.json) | 4096 | 32 | 661,549 | 661,968 | 724,432 | 721,425 | 721,425 | 426,430 |

The [driver](select_rows.py) verifies every generated input and reference output, program hashes, selected method, orders and clocks. Replaying the native code also needs a working local compiler and matching Python headers.
