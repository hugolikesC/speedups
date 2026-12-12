# The same dictionaries measured in 16 fresh interpreters

The [recording](py313.json) uses CPython 3.13.18 and orjson 3.13.0 on Darwin arm64. This repeats the [original comparison](../RESULTS.md) with method A fixed. Workers are repeated measurements on one machine. Each loads both encoders. Process startup is outside the clock. See the [protocol](PLAN.md).

Fresh uses newly decoded dictionaries without earlier serialization. Warm encodes a set of dictionaries once before measuring the same method on the same objects. Pipeline includes decoding a prepared in-memory array with orjson.loads and dropping the input dictionaries. All three clocks keep each complete encoded reply until timing stops. Rebuilding the input from JSON can change how keys and strings are shared. The [Unicode checks](../edges/README.md) illustrate why prior use can matter.

For each worker, average two measurements per method per stream in balanced order. Sum those means for each group. Times below are medians in ms across workers. The ratio is the median of the paired worker ratios, which can differ from the ratio of the two medians. Values above one favor A. Wins count workers where A took less time. The primary comparison is Fresh on the test group.

| Group | Clock | orjson ms | A ms | Ratio | Min | Max | A wins |
|---|---:|---:|---:|---:|---:|---:|---:|
| test | Fresh | 3.563 | 3.434 | 1.040× | 1.021× | 1.051× | 16/16 |
| test | Warm | 2.897 | 2.917 | 0.994× | 0.986× | 1.007× | 2/16 |
| test | Pipeline | 11.970 | 11.913 | 1.005× | 1.001× | 1.010× | 16/16 |
| project | Fresh | 0.283 | 0.204 | 1.388× | 1.324× | 1.713× | 16/16 |
| project | Warm | 0.272 | 0.200 | 1.363× | 1.344× | 1.393× | 16/16 |
| project | Pipeline | 0.959 | 0.884 | 1.083× | 1.068× | 1.093× | 16/16 |

## Test by stream

| Stream | Clock | orjson ms | A ms | Ratio | Min | Max | A wins |
|---|---:|---:|---:|---:|---:|---:|---:|
| I/event-budget/417839 | Fresh | 0.138 | 0.131 | 1.054× | 0.959× | 1.112× | 14/16 |
| I/event-budget/417839 | Warm | 0.128 | 0.122 | 1.051× | 1.000× | 1.091× | 15/16 |
| I/event-budget/417839 | Pipeline | 0.536 | 0.533 | 1.007× | 0.980× | 1.039× | 13/16 |
| I/event-budget/933073 | Fresh | 0.136 | 0.129 | 1.040× | 0.994× | 1.301× | 15/16 |
| I/event-budget/933073 | Warm | 0.128 | 0.121 | 1.048× | 0.942× | 1.092× | 15/16 |
| I/event-budget/933073 | Pipeline | 0.531 | 0.527 | 1.012× | 0.948× | 1.066× | 13/16 |
| J/guide-build-events/417839 | Fresh | 0.074 | 0.059 | 1.270× | 1.171× | 1.406× | 16/16 |
| J/guide-build-events/417839 | Warm | 0.053 | 0.041 | 1.276× | 1.242× | 1.412× | 16/16 |
| J/guide-build-events/417839 | Pipeline | 0.193 | 0.178 | 1.082× | 1.017× | 1.196× | 16/16 |
| J/guide-build-events/933073 | Fresh | 0.075 | 0.057 | 1.297× | 1.212× | 1.520× | 16/16 |
| J/guide-build-events/933073 | Warm | 0.052 | 0.041 | 1.280× | 1.229× | 1.316× | 16/16 |
| J/guide-build-events/933073 | Pipeline | 0.195 | 0.176 | 1.084× | 1.043× | 1.183× | 16/16 |
| K/weather-window/417839 | Fresh | 0.212 | 0.191 | 1.105× | 1.064× | 1.423× | 16/16 |
| K/weather-window/417839 | Warm | 0.201 | 0.187 | 1.063× | 0.980× | 1.113× | 15/16 |
| K/weather-window/417839 | Pipeline | 0.789 | 0.778 | 1.017× | 0.982× | 1.059× | 15/16 |
| K/weather-window/933073 | Fresh | 0.210 | 0.193 | 1.076× | 1.020× | 1.137× | 16/16 |
| K/weather-window/933073 | Warm | 0.206 | 0.189 | 1.076× | 0.955× | 1.110× | 15/16 |
| K/weather-window/933073 | Pipeline | 0.793 | 0.779 | 1.015× | 1.002× | 1.059× | 16/16 |
| L/walking-tour-subtitles/417839 | Fresh | 0.373 | 0.436 | 0.852× | 0.811× | 0.894× | 0/16 |
| L/walking-tour-subtitles/417839 | Warm | 0.171 | 0.250 | 0.677× | 0.609× | 0.748× | 0/16 |
| L/walking-tour-subtitles/417839 | Pipeline | 0.999 | 1.071 | 0.934× | 0.913× | 0.990× | 0/16 |
| L/walking-tour-subtitles/933073 | Fresh | 0.366 | 0.436 | 0.838× | 0.804× | 0.878× | 0/16 |
| L/walking-tour-subtitles/933073 | Warm | 0.163 | 0.251 | 0.643× | 0.612× | 0.739× | 0/16 |
| L/walking-tour-subtitles/933073 | Pipeline | 0.992 | 1.061 | 0.932× | 0.917× | 0.956× | 0/16 |
| M/rhythm-leaderboard/417839 | Fresh | 0.368 | 0.275 | 1.337× | 1.287× | 1.396× | 16/16 |
| M/rhythm-leaderboard/417839 | Warm | 0.351 | 0.270 | 1.296× | 1.212× | 1.365× | 16/16 |
| M/rhythm-leaderboard/417839 | Pipeline | 1.227 | 1.151 | 1.067× | 1.042× | 1.086× | 16/16 |
| M/rhythm-leaderboard/933073 | Fresh | 0.364 | 0.273 | 1.327× | 1.301× | 1.393× | 16/16 |
| M/rhythm-leaderboard/933073 | Warm | 0.348 | 0.268 | 1.300× | 1.276× | 1.420× | 16/16 |
| M/rhythm-leaderboard/933073 | Pipeline | 1.221 | 1.145 | 1.069× | 1.054× | 1.088× | 16/16 |
| N/calendar-search/417839 | Fresh | 0.074 | 0.041 | 1.806× | 1.730× | 2.109× | 16/16 |
| N/calendar-search/417839 | Warm | 0.066 | 0.039 | 1.690× | 1.485× | 1.811× | 16/16 |
| N/calendar-search/417839 | Pipeline | 0.197 | 0.163 | 1.201× | 1.163× | 1.295× | 16/16 |
| N/calendar-search/933073 | Fresh | 0.077 | 0.040 | 1.894× | 1.648× | 2.117× | 16/16 |
| N/calendar-search/933073 | Warm | 0.065 | 0.039 | 1.700× | 1.361× | 1.920× | 16/16 |
| N/calendar-search/933073 | Pipeline | 0.196 | 0.164 | 1.189× | 1.077× | 1.291× | 16/16 |
| O/equipment-rounds/417839 | Fresh | 0.133 | 0.183 | 0.728× | 0.682× | 0.795× | 0/16 |
| O/equipment-rounds/417839 | Warm | 0.117 | 0.165 | 0.709× | 0.666× | 0.729× | 0/16 |
| O/equipment-rounds/417839 | Pipeline | 0.532 | 0.580 | 0.911× | 0.884× | 0.941× | 0/16 |
| O/equipment-rounds/933073 | Fresh | 0.131 | 0.183 | 0.713× | 0.691× | 0.794× | 0/16 |
| O/equipment-rounds/933073 | Warm | 0.117 | 0.166 | 0.706× | 0.691× | 0.728× | 0/16 |
| O/equipment-rounds/933073 | Pipeline | 0.528 | 0.580 | 0.908× | 0.878× | 0.920× | 0/16 |
| P/suite-progress/417839 | Fresh | 0.083 | 0.078 | 1.054× | 1.004× | 1.149× | 16/16 |
| P/suite-progress/417839 | Warm | 0.071 | 0.070 | 1.015× | 0.900× | 1.029× | 13/16 |
| P/suite-progress/417839 | Pipeline | 0.265 | 0.264 | 1.015× | 0.981× | 1.061× | 12/16 |
| P/suite-progress/933073 | Fresh | 0.079 | 0.077 | 1.017× | 0.986× | 1.205× | 14/16 |
| P/suite-progress/933073 | Warm | 0.070 | 0.069 | 1.009× | 0.968× | 1.200× | 10/16 |
| P/suite-progress/933073 | Pipeline | 0.259 | 0.256 | 1.010× | 0.972× | 1.046× | 11/16 |
| Q/queue-dashboard/417839 | Fresh | 0.185 | 0.229 | 0.802× | 0.771× | 0.871× | 0/16 |
| Q/queue-dashboard/417839 | Warm | 0.174 | 0.223 | 0.783× | 0.752× | 0.801× | 0/16 |
| Q/queue-dashboard/417839 | Pipeline | 0.867 | 0.906 | 0.957× | 0.903× | 0.975× | 0/16 |
| Q/queue-dashboard/933073 | Fresh | 0.182 | 0.223 | 0.822× | 0.774× | 0.934× | 0/16 |
| Q/queue-dashboard/933073 | Warm | 0.173 | 0.217 | 0.798× | 0.701× | 0.881× | 0/16 |
| Q/queue-dashboard/933073 | Pipeline | 0.859 | 0.890 | 0.966× | 0.937× | 1.007× | 2/16 |
| R/material-preview-scene/417839 | Fresh | 0.076 | 0.051 | 1.514× | 1.397× | 1.636× | 16/16 |
| R/material-preview-scene/417839 | Warm | 0.072 | 0.047 | 1.534× | 1.425× | 1.709× | 16/16 |
| R/material-preview-scene/417839 | Pipeline | 0.208 | 0.181 | 1.148× | 1.114× | 1.180× | 16/16 |
| R/material-preview-scene/933073 | Fresh | 0.076 | 0.050 | 1.527× | 1.476× | 1.672× | 16/16 |
| R/material-preview-scene/933073 | Warm | 0.071 | 0.046 | 1.545× | 1.473× | 1.605× | 16/16 |
| R/material-preview-scene/933073 | Pipeline | 0.206 | 0.181 | 1.134× | 1.066× | 1.185× | 16/16 |
| S/futsal-match-feed/417839 | Fresh | 0.057 | 0.041 | 1.399× | 1.371× | 1.547× | 16/16 |
| S/futsal-match-feed/417839 | Warm | 0.047 | 0.039 | 1.193× | 1.080× | 1.236× | 16/16 |
| S/futsal-match-feed/417839 | Pipeline | 0.173 | 0.156 | 1.103× | 1.083× | 1.122× | 16/16 |
| S/futsal-match-feed/933073 | Fresh | 0.056 | 0.040 | 1.404× | 1.089× | 1.433× | 16/16 |
| S/futsal-match-feed/933073 | Warm | 0.047 | 0.039 | 1.203× | 1.188× | 1.233× | 16/16 |
| S/futsal-match-feed/933073 | Pipeline | 0.173 | 0.156 | 1.107× | 1.067× | 1.177× | 16/16 |

## Project by stream

| Stream | Clock | orjson ms | A ms | Ratio | Min | Max | A wins |
|---|---:|---:|---:|---:|---:|---:|---:|
| project-pipeline-samples | Fresh | 0.182 | 0.127 | 1.417× | 1.333× | 1.913× | 16/16 |
| project-pipeline-samples | Warm | 0.176 | 0.126 | 1.402× | 1.367× | 1.454× | 16/16 |
| project-pipeline-samples | Pipeline | 0.614 | 0.565 | 1.092× | 1.073× | 1.111× | 16/16 |
| project-request-rounds | Fresh | 0.057 | 0.043 | 1.286× | 1.097× | 1.556× | 16/16 |
| project-request-rounds | Warm | 0.051 | 0.042 | 1.233× | 1.193× | 1.430× | 16/16 |
| project-request-rounds | Pipeline | 0.189 | 0.181 | 1.056× | 0.970× | 1.110× | 14/16 |
| project-startup-events | Fresh | 0.043 | 0.033 | 1.327× | 1.279× | 1.550× | 16/16 |
| project-startup-events | Warm | 0.043 | 0.032 | 1.344× | 1.326× | 1.402× | 16/16 |
| project-startup-events | Pipeline | 0.150 | 0.139 | 1.083× | 1.066× | 1.098× | 16/16 |
