# B and Hybrid on four additional applications

The [protocol](PLAN.md) fixed the primary comparison of B with Masked after a [previous experiment](../RESULTS.md). Ratios divide the baseline by the method. Above one favors the method. Each total sums eight stream medians, in milliseconds. A pair of seeds shares one application design. Control uses its own specialist.

## CPython [3.13.18](py313.json)

| Method | Baseline | Ratio | Wins | Losses | Min | Max |
|---|---|---|---|---|---|---|
| B | Masked | 1.096× | 4 | 4 | 0.641× | 1.304× |
| Hybrid | Masked | 0.922× | 5 | 3 | 0.647× | 1.699× |
| Hybrid | E | 0.907× | 3 | 5 | 0.743× | 1.634× |
| B | NativeDirect | 0.882× | 4 | 4 | 0.753× | 3.416× |
| B | Control | 0.722× | 6 | 2 | 0.389× | 1.747× |
| Hybrid | Control | 0.608× | 6 | 2 | 0.261× | 1.556× |

| Stream | NativeDirect | Masked | A | B | D | E | Hybrid | Control |
|---|---|---|---|---|---|---|---|---|
| four/shuttle/573499 | 2.457 | 2.782 | 2.607 | 2.164 | 2.892 | 2.675 | 1.637 | 2.328 |
| four/shuttle/641093 | 2.336 | 2.408 | 1.803 | 1.847 | 3.373 | 2.209 | 2.226 | 3.226 |
| one/catalog/573499 | 1.955 | 0.392 | 0.476 | 0.572 | 0.498 | 0.527 | 0.535 | 0.650 |
| one/catalog/641093 | 1.556 | 0.312 | 0.577 | 0.486 | 0.580 | 0.324 | 0.433 | 0.651 |
| three/weather/573499 | 20.758 | 33.171 | 35.359 | 26.302 | 27.692 | 26.886 | 28.960 | 11.844 |
| three/weather/641093 | 25.477 | 28.585 | 27.627 | 29.626 | 32.838 | 32.810 | 44.172 | 11.524 |
| two/rooms/573499 | 9.342 | 12.331 | 13.335 | 12.408 | 11.148 | 12.032 | 10.139 | 15.771 |
| two/rooms/641093 | 9.700 | 11.482 | 11.781 | 10.047 | 11.248 | 12.480 | 11.056 | 14.294 |
| Total | 73.580 | 91.464 | 93.563 | 83.453 | 90.269 | 89.943 | 99.157 | 60.288 |

## CPython [3.15.3](py315.json)

| Method | Baseline | Ratio | Wins | Losses | Min | Max |
|---|---|---|---|---|---|---|
| B | Masked | 1.109× | 7 | 1 | 0.907× | 1.262× |
| Hybrid | Masked | 0.997× | 4 | 4 | 0.714× | 1.170× |
| Hybrid | E | 0.947× | 1 | 7 | 0.721× | 1.071× |
| B | NativeDirect | 0.977× | 5 | 3 | 0.837× | 4.039× |
| B | Control | 0.993× | 6 | 2 | 0.419× | 2.143× |
| Hybrid | Control | 0.892× | 6 | 2 | 0.378× | 1.686× |

| Stream | NativeDirect | Masked | A | B | D | E | Hybrid | Control |
|---|---|---|---|---|---|---|---|---|
| four/shuttle/573499 | 1.321 | 1.213 | 1.045 | 0.961 | 1.210 | 0.968 | 1.046 | 1.731 |
| four/shuttle/641093 | 1.306 | 1.205 | 1.086 | 1.037 | 1.248 | 1.000 | 1.089 | 1.836 |
| one/catalog/573499 | 1.477 | 0.331 | 0.288 | 0.366 | 0.421 | 0.246 | 0.342 | 0.431 |
| one/catalog/641093 | 0.948 | 0.280 | 0.294 | 0.240 | 0.349 | 0.298 | 0.393 | 0.515 |
| three/weather/573499 | 8.420 | 10.032 | 9.954 | 9.781 | 9.865 | 10.392 | 10.846 | 4.223 |
| three/weather/641093 | 8.299 | 10.177 | 10.084 | 9.914 | 10.166 | 10.234 | 10.993 | 4.156 |
| two/rooms/573499 | 5.743 | 7.018 | 6.246 | 5.608 | 8.201 | 5.867 | 6.819 | 10.114 |
| two/rooms/641093 | 6.103 | 7.903 | 7.426 | 6.491 | 8.066 | 7.233 | 6.755 | 11.142 |
| Total | 33.616 | 38.160 | 36.422 | 34.398 | 39.527 | 36.240 | 38.281 | 34.149 |

## Calls to application code

| Stream | Requests | NativeDirect | Masked | A | B | D | E | Hybrid | Control |
|---|---|---|---|---|---|---|---|---|---|
| four/shuttle/573499 | 3696 | 5437 | 4048 | 3203 | 2965 | 4048 | 2965 | 2965 | 0 |
| four/shuttle/641093 | 3696 | 5377 | 3941 | 3256 | 3041 | 3941 | 3041 | 3041 | 0 |
| one/catalog/573499 | 2976 | 6933 | 899 | 893 | 893 | 899 | 893 | 893 | 0 |
| one/catalog/641093 | 2976 | 6130 | 893 | 875 | 873 | 893 | 873 | 873 | 0 |
| three/weather/573499 | 4320 | 35683 | 35683 | 35683 | 35627 | 35683 | 35627 | 35627 | 0 |
| three/weather/641093 | 4320 | 35712 | 35712 | 35712 | 35653 | 35712 | 35653 | 35653 | 0 |
| two/rooms/573499 | 3680 | 28025 | 22973 | 22859 | 20961 | 22973 | 20961 | 20961 | 0 |
| two/rooms/641093 | 3680 | 27949 | 22679 | 22531 | 20605 | 22679 | 20605 | 20605 | 0 |

Timing includes a new engine, edits, all replies and release, with extensions already loaded. The warmup is excluded. Counts came from additional passes. The raw records include build and load observations and all measured rounds. A specialist can bypass the supplied callback. One arm64 Mac hosted both runs.
