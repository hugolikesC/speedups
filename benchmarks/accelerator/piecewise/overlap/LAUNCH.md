# What remains after a fresh Python launch?

[Arithmetic comparison](RESULTS.md) · [Runner](one.py) · [First pass](measurements/launch-1.jsonl) · [Second pass](measurements/launch-2.jsonl)

One prepared JSON file supplies one product to a fresh interpreter. Public is the unmodified 0.28.0 function. Checked includes the shortcut and the same full validation. Literal and Specialist are the direct loop and tailored formula for that application. Each child imports only its own implementation and reads the same input. The parent times process creation through exit and output capture, then requires the exact answer and an empty error stream.

Every row compares 24 applications. Times are the mean of their per-job medians in milliseconds. Ratios divide the sum of the baseline medians by that of Checked. A number above one favors Checked. Wins, ties and losses use the same direction.

| Pass | Length | Baseline | Baseline ms | Checked ms | Ratio | Wins | Ties | Losses | Low | High |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 8 | Public | 45.850 | 46.382 | 0.989× | 9 | 0 | 15 | 0.883× | 1.169× |
| 1 | 8 | Literal | 46.189 | 46.382 | 0.996× | 10 | 0 | 14 | 0.884× | 1.326× |
| 1 | 8 | Specialist | 43.257 | 46.382 | 0.933× | 3 | 0 | 21 | 0.813× | 1.139× |
| 1 | 200000 | Public | 48.512 | 49.503 | 0.980× | 11 | 0 | 13 | 0.778× | 1.140× |
| 1 | 200000 | Literal | 63.206 | 49.503 | 1.277× | 24 | 0 | 0 | 1.021× | 1.687× |
| 1 | 200000 | Specialist | 46.393 | 49.503 | 0.937× | 4 | 0 | 20 | 0.831× | 1.086× |
| 2 | 8 | Public | 43.633 | 44.346 | 0.984× | 9 | 0 | 15 | 0.893× | 1.103× |
| 2 | 8 | Literal | 42.905 | 44.346 | 0.968× | 4 | 0 | 20 | 0.887× | 1.134× |
| 2 | 8 | Specialist | 42.185 | 44.346 | 0.951× | 4 | 0 | 20 | 0.860× | 1.065× |
| 2 | 200000 | Public | 44.584 | 45.133 | 0.988× | 8 | 0 | 16 | 0.910× | 1.088× |
| 2 | 200000 | Literal | 55.334 | 45.133 | 1.226× | 24 | 0 | 0 | 1.044× | 1.769× |
| 2 | 200000 | Specialist | 42.749 | 45.133 | 0.947× | 3 | 0 | 21 | 0.870× | 1.113× |

All 1,152 child processes returned the required output. Three shuffled blocks ran per application and length. The second pass reversed both orders. The machine was the same Apple Silicon Mac running CPython 3.13 and 3.15. Each application used seed 861410 plus its roster position, different from the in-memory trial. Timing excludes installation, input creation and parent-side checks. System file caches may be warm. These timings include the different imports used by each implementation. Small differences may reflect launch noise.
