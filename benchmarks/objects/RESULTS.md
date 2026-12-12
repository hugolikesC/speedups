# Compact UTF-8 objects from changing dictionaries

The [decision](CHOICE.md) selected the stateless writer A on six development programs with two seeds each. Test means eleven further designs with two seeds each. Project means three [exports of actual timing records](project/README.md). Each application hands the same already prepared dictionaries to every method. Keys and order can change. A new writer starts each pass. All replies must match the original compact UTF-8 bytes exactly. No sorting, newline or conversion to pairs is required. See the [plan](PLAN.md).

The [controls](trial.py) use direct orjson.dumps, UltraJSON with literal UTF-8 and forward slashes, or a configured Python JSONEncoder. Both text encoders include conversion to bytes. The checked writers handle a subset of JSON with only scalar fields. The general encoders can accept many more shapes. This measures valid input. An excluded stream contributes to neither side of its library comparison. Best picks the lowest eligible direct median per stream, separately for each clock.

## Inputs and replies

Layout changes include additions, removals and changes of order. Order only counts changes without membership changes. Changed values count different JSON literals on keys shared by consecutive frames. The [analyzer](C/README.md) also accounts for reusable bytes and cases where equal Python values have different JSON spellings.

| Set | Streams | Replies | Fields | Bytes | Layout changes | Order only | Repeated replies | Changed values |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [development](development.json) | 12 | 1,728 | 128,650 | 6,000,517 | 1,002 | 296 | 54 | 52,590 |
| [test](test.json) | 22 | 3,560 | 195,389 | 5,129,532 | 2,876 | 508 | 21 | 69,948 |
| [project](project.json) | 3 | 2,138 | 15,606 | 281,681 | 1,026 | 192 | 0 | 9,221 |

## Times in milliseconds

CPython 3.13.18 on Darwin arm64, orjson 3.13.0, UltraJSON 5.13.0. One warm pass precedes eight balanced rounds. Total times are sums of per-stream medians. Full includes creation, all replies and release. First stops after the first complete reply. Both exclude compilation, library imports and loading. Overall divides the comparison total by A's time, with ratios above one favoring A. Wins count strictly lower medians for A. Min, middle and max describe individual ratios.

| Set | Clock | Compared with | Streams | Control | A | Overall | Wins | Min | Middle | Max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| development | Full | json | 12 | 25.011 | 3.025 | 8.269× | 12 | 4.338× | 11.075× | 12.737× |
| development | Full | orjson | 12 | 3.106 | 3.025 | 1.027× | 8 | 0.363× | 1.281× | 1.744× |
| development | Full | ujson | 12 | 13.127 | 3.025 | 4.340× | 12 | 3.127× | 5.212× | 7.732× |
| development | Full | Best | 12 | 3.106 | 3.025 | 1.027× | 8 | 0.363× | 1.281× | 1.744× |
| development | First | json | 12 | 0.196 | 0.035 | 5.634× | 12 | 2.896× | 5.996× | 9.749× |
| development | First | orjson | 12 | 0.033 | 0.035 | 0.964× | 7 | 0.402× | 1.065× | 2.033× |
| development | First | ujson | 12 | 0.118 | 0.035 | 3.402× | 12 | 2.541× | 3.691× | 5.778× |
| development | First | Best | 12 | 0.033 | 0.035 | 0.964× | 7 | 0.402× | 1.065× | 2.033× |
| test | Full | json | 22 | 32.609 | 3.063 | 10.646× | 22 | 7.219× | 11.248× | 12.870× |
| test | Full | orjson | 22 | 3.248 | 3.063 | 1.060× | 16 | 0.664× | 1.158× | 1.882× |
| test | Full | ujson | 22 | 21.716 | 3.063 | 7.090× | 22 | 5.632× | 7.339× | 8.742× |
| test | Full | Best | 22 | 3.248 | 3.063 | 1.060× | 16 | 0.664× | 1.158× | 1.882× |
| test | First | json | 22 | 0.245 | 0.043 | 5.758× | 22 | 3.347× | 5.387× | 8.125× |
| test | First | orjson | 22 | 0.048 | 0.043 | 1.119× | 16 | 0.667× | 1.073× | 2.063× |
| test | First | ujson | 22 | 0.187 | 0.043 | 4.386× | 22 | 3.395× | 4.286× | 6.592× |
| test | First | Best | 22 | 0.048 | 0.043 | 1.119× | 16 | 0.667× | 1.073× | 2.063× |
| project | Full | json | 3 | 3.154 | 0.233 | 13.511× | 3 | 11.396× | 13.916× | 14.571× |
| project | Full | orjson | 3 | 0.368 | 0.233 | 1.577× | 3 | 1.393× | 1.543× | 1.642× |
| project | Full | ujson | 3 | 1.914 | 0.233 | 8.198× | 3 | 7.002× | 8.404× | 8.893× |
| project | Full | Best | 3 | 0.368 | 0.233 | 1.577× | 3 | 1.393× | 1.543× | 1.642× |
| project | First | json | 3 | 0.013 | 0.004 | 3.097× | 3 | 2.506× | 3.446× | 3.614× |
| project | First | orjson | 3 | 0.005 | 0.004 | 1.092× | 2 | 0.931× | 1.000× | 1.438× |
| project | First | ujson | 3 | 0.016 | 0.004 | 3.653× | 3 | 3.462× | 3.621× | 3.912× |
| project | First | Best | 3 | 0.005 | 0.004 | 1.092× | 2 | 0.931× | 1.000× | 1.438× |

All libraries produced the required bytes on all streams. No exclusions.

## Native builds

One observation per candidate and recording. Each uses a new temporary file. Loading an existing binary again can have a different cost.

| Set | Writer | Build ms | First load ms |
|---|---:|---:|---:|
| development | A | 170.290 | 26.390 |
| development | B | 175.736 | 20.600 |
| development | E | 207.809 | 22.751 |
| test | A | 201.768 | 232.306 |
| test | B | 206.263 | 26.406 |
| test | E | 187.559 | 24.362 |
| project | A | 167.530 | 27.331 |
| project | B | 171.990 | 28.660 |
| project | E | 179.862 | 27.604 |

## Development in detail

Complete median times in ms. Sub-millisecond comparisons can be sensitive to measurement order and the objects used to build the input.

| Stream | Bytes | Layout changes | json | orjson | ujson | A | B | D | E | H | orjson / A |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| buckets/240179 | 657,098 | 143 | 2.530 | 0.695 | 1.823 | 0.583 | 0.846 | 4.354 | 1.242 | 4.434 | 1.192× |
| buckets/831577 | 657,245 | 143 | 2.450 | 0.670 | 1.685 | 0.526 | 0.832 | 4.100 | 1.203 | 4.353 | 1.274× |
| builds/240179 | 26,866 | 98 | 0.237 | 0.026 | 0.151 | 0.020 | 0.027 | 0.409 | 0.042 | 0.384 | 1.332× |
| builds/831577 | 26,871 | 98 | 0.238 | 0.026 | 0.149 | 0.020 | 0.029 | 0.402 | 0.044 | 0.377 | 1.287× |
| inventory/240179 | 184,464 | 17 | 1.268 | 0.185 | 0.766 | 0.106 | 0.085 | 2.056 | 0.100 | 1.044 | 1.744× |
| inventory/831577 | 184,464 | 17 | 1.184 | 0.167 | 0.685 | 0.099 | 0.087 | 2.019 | 0.096 | 1.024 | 1.687× |
| labels/240179 | 146,984 | 143 | 1.024 | 0.165 | 0.850 | 0.188 | 0.324 | 1.348 | 0.362 | 1.304 | 0.877× |
| labels/831577 | 146,790 | 143 | 1.024 | 0.172 | 0.839 | 0.188 | 0.325 | 1.358 | 0.360 | 1.309 | 0.913× |
| notes/240179 | 1,636,894 | 95 | 5.589 | 0.195 | 1.756 | 0.439 | 0.248 | 5.683 | 0.236 | 1.083 | 0.445× |
| notes/831577 | 1,636,894 | 95 | 4.952 | 0.147 | 1.665 | 0.406 | 0.219 | 5.248 | 0.206 | 1.003 | 0.363× |
| station/240179 | 347,781 | 5 | 2.307 | 0.332 | 1.430 | 0.225 | 0.098 | 3.229 | 0.099 | 1.293 | 1.473× |
| station/831577 | 348,166 | 5 | 2.207 | 0.325 | 1.328 | 0.225 | 0.097 | 3.165 | 0.100 | 1.271 | 1.445× |

## Test in detail

Complete median times in ms. Sub-millisecond comparisons can be sensitive to measurement order and the objects used to build the input.

| Stream | Bytes | Layout changes | json | orjson | ujson | A | B | D | E | H | orjson / A |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| I/event-budget/417839 | 255,001 | 73 | 1.468 | 0.143 | 0.885 | 0.130 | 0.277 | 2.108 | 0.321 | 2.223 | 1.096× |
| I/event-budget/933073 | 253,446 | 72 | 1.449 | 0.133 | 0.862 | 0.129 | 0.269 | 2.053 | 0.310 | 2.200 | 1.031× |
| J/guide-build-events/417839 | 54,967 | 243 | 0.515 | 0.058 | 0.326 | 0.047 | 0.087 | 0.778 | 0.123 | 0.883 | 1.235× |
| J/guide-build-events/933073 | 55,011 | 243 | 0.525 | 0.058 | 0.335 | 0.048 | 0.092 | 0.791 | 0.124 | 0.867 | 1.207× |
| K/weather-window/417839 | 370,195 | 130 | 2.151 | 0.218 | 1.434 | 0.191 | 0.322 | 3.362 | 0.582 | 3.493 | 1.138× |
| K/weather-window/933073 | 372,210 | 139 | 2.211 | 0.251 | 1.464 | 0.204 | 0.351 | 3.514 | 0.614 | 3.630 | 1.235× |
| L/walking-tour-subtitles/417839 | 403,850 | 47 | 1.944 | 0.190 | 1.516 | 0.269 | 0.201 | 2.472 | 0.200 | 1.176 | 0.707× |
| L/walking-tour-subtitles/933073 | 403,694 | 47 | 1.872 | 0.168 | 1.474 | 0.252 | 0.195 | 2.409 | 0.190 | 1.136 | 0.664× |
| M/rhythm-leaderboard/417839 | 378,322 | 191 | 2.856 | 0.387 | 1.843 | 0.268 | 0.575 | 4.598 | 1.006 | 4.808 | 1.444× |
| M/rhythm-leaderboard/933073 | 378,483 | 191 | 2.833 | 0.373 | 1.844 | 0.266 | 0.567 | 4.562 | 1.001 | 4.769 | 1.402× |
| N/calendar-search/417839 | 58,166 | 180 | 0.505 | 0.077 | 0.320 | 0.041 | 0.077 | 0.771 | 0.102 | 0.745 | 1.882× |
| N/calendar-search/933073 | 58,453 | 188 | 0.504 | 0.072 | 0.321 | 0.041 | 0.078 | 0.770 | 0.106 | 0.738 | 1.773× |
| O/equipment-rounds/417839 | 353,571 | 143 | 2.113 | 0.146 | 1.351 | 0.180 | 0.312 | 2.768 | 0.310 | 1.671 | 0.813× |
| O/equipment-rounds/933073 | 351,794 | 143 | 2.123 | 0.149 | 1.349 | 0.180 | 0.303 | 2.758 | 0.316 | 1.676 | 0.829× |
| P/suite-progress/417839 | 132,600 | 122 | 0.899 | 0.081 | 0.585 | 0.077 | 0.097 | 1.244 | 0.149 | 1.234 | 1.049× |
| P/suite-progress/933073 | 128,329 | 122 | 0.866 | 0.083 | 0.586 | 0.075 | 0.093 | 1.214 | 0.147 | 1.200 | 1.100× |
| Q/queue-dashboard/417839 | 464,928 | 11 | 2.984 | 0.219 | 1.982 | 0.255 | 0.194 | 4.226 | 0.388 | 1.916 | 0.861× |
| Q/queue-dashboard/933073 | 462,738 | 11 | 2.907 | 0.196 | 1.975 | 0.226 | 0.186 | 4.152 | 0.368 | 1.837 | 0.867× |
| R/material-preview-scene/417839 | 51,942 | 143 | 0.496 | 0.076 | 0.311 | 0.052 | 0.107 | 0.790 | 0.151 | 0.789 | 1.463× |
| R/material-preview-scene/933073 | 51,941 | 142 | 0.494 | 0.074 | 0.310 | 0.051 | 0.105 | 0.785 | 0.147 | 0.786 | 1.460× |
| S/futsal-match-feed/417839 | 45,054 | 146 | 0.448 | 0.047 | 0.323 | 0.040 | 0.071 | 0.686 | 0.083 | 0.648 | 1.183× |
| S/futsal-match-feed/933073 | 44,837 | 149 | 0.446 | 0.047 | 0.321 | 0.040 | 0.070 | 0.679 | 0.081 | 0.640 | 1.178× |

## Project in detail

Complete median times in ms. Sub-millisecond comparisons can be sensitive to measurement order and the objects used to build the input.

| Stream | Bytes | Layout changes | json | orjson | ujson | A | B | D | E | H | orjson / A |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| project-pipeline-samples | 157,078 | 784 | 2.100 | 0.248 | 1.268 | 0.151 | 0.193 | 3.266 | 0.297 | 3.168 | 1.642× |
| project-request-rounds | 68,085 | 239 | 0.533 | 0.065 | 0.328 | 0.047 | 0.092 | 0.832 | 0.126 | 0.859 | 1.393× |
| project-startup-events | 56,518 | 3 | 0.521 | 0.055 | 0.318 | 0.036 | 0.041 | 0.876 | 0.060 | 0.583 | 1.543× |
