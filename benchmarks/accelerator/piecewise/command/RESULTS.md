# One exact sum per process

[Method](README.md) · [First pass](measurements/launch-1.jsonl) · [Second pass](measurements/launch-2.jsonl)

Each row compares one command with Curve over the same 24 problems. Times in milliseconds are the mean of per-job medians. Each ratio divides the sum of the other program’s medians by the sum for Curve. Values above one favor Curve. Wins and losses refer to Curve on individual jobs.

| Pass | Group | Other | Curve ms | Other ms | Ratio | Wins | Ties | Losses | Low | High |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Tiny | Python | 11.207 | 45.439 | 4.054× | 24 | 0 | 0 | 3.210× | 6.180× |
| 1 | Tiny | Literal | 11.207 | 43.761 | 3.905× | 24 | 0 | 0 | 3.102× | 5.608× |
| 1 | Tiny | Specialist | 11.207 | 42.659 | 3.806× | 24 | 0 | 0 | 2.962× | 5.777× |
| 1 | Long | Python | 11.695 | 45.126 | 3.859× | 24 | 0 | 0 | 2.968× | 4.986× |
| 1 | Long | Literal | 11.695 | 62.863 | 5.375× | 24 | 0 | 0 | 4.201× | 8.180× |
| 1 | Long | Specialist | 11.695 | 43.043 | 3.680× | 24 | 0 | 0 | 2.906× | 4.951× |
| 1 | New | Python | 11.016 | 45.047 | 4.089× | 24 | 0 | 0 | 2.908× | 5.344× |
| 1 | Huge | Python | 11.223 | 44.455 | 3.961× | 24 | 0 | 0 | 3.079× | 4.754× |
| 2 | Tiny | Python | 12.303 | 43.083 | 3.502× | 24 | 0 | 0 | 2.883× | 4.687× |
| 2 | Tiny | Literal | 12.303 | 42.431 | 3.449× | 24 | 0 | 0 | 2.745× | 5.158× |
| 2 | Tiny | Specialist | 12.303 | 40.635 | 3.303× | 24 | 0 | 0 | 2.791× | 4.337× |
| 2 | Long | Python | 13.949 | 45.530 | 3.264× | 24 | 0 | 0 | 2.685× | 4.083× |
| 2 | Long | Literal | 13.949 | 61.023 | 4.375× | 24 | 0 | 0 | 3.407× | 7.015× |
| 2 | Long | Specialist | 13.949 | 43.164 | 3.094× | 24 | 0 | 0 | 2.473× | 4.649× |
| 2 | New | Python | 12.342 | 43.065 | 3.489× | 24 | 0 | 0 | 2.340× | 4.656× |
| 2 | Huge | Python | 12.466 | 42.440 | 3.405× | 24 | 0 | 0 | 2.635× | 4.296× |

All 1,728 launches matched the expected answer. Tiny and Long cover 24 earlier applications at 8 and 200,000 positions. New and Huge use different expressions at 200,000 and 10¹⁵ positions. Python is the checked 0.28.0 method. Literal and Specialist are the direct Python loop and a tailored Python formula for each earlier application.

Each program starts from a prepared JSON file. Timing includes launch, imports, reading, computation, output capture and exit. Input generation, build, installation and parent-side verification are separate. File caches can be warm. Three shuffled blocks per problem ran on one Apple Silicon Mac with CPython 3.13 and 3.15. The second pass reversed both orders. The native binary was identical. These comparisons include interpreter costs and do not isolate arithmetic speed.
