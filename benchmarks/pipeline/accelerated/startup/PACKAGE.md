# Package startup and dashboard exports

Each measurement starts a new interpreter, reads the [prepared input](PLAN.md), writes 64 JSON lines per pass to a regular file and exits. A pass is 233,585 bytes. The [driver](package.py) compares every byte. The longer run repeats the same four projects 32 times. Filesystem caches can be warm.

JSON and Layout are the [original controls](RESULTS.md). Eager and Lazy use the same checked Python FixedRows with different package initializers. Helper imports speedups.fastrows from the lazy package, reads a relative file name and calls load. Native imports the same prebuilt extension directly. Both use the original checked [C source](../native/rows.c). The build and a first test import happen before the rounds.

Values are median ms over 12 rounds after one warmup, without package bytecode. Direct takes the faster of JSON and Layout by median per row. Wins compare matched rounds against that one choice. Ratios above one favor the denominator.

| CPython | Passes | Json | Layout | Eager | Lazy | Helper | Native |
|---|---:|---:|---:|---:|---:|---:|---:|
| [3.13.18](package-313.json) | 1 | 38.316 | 40.653 | 90.397 | 45.374 | 49.943 | 40.882 |
| [3.13.18](package-313.json) | 32 | 115.280 | 80.098 | 129.624 | 79.938 | 69.749 | 59.212 |
| [3.15.3](package-315.json) | 1 | 43.203 | 42.382 | 89.146 | 45.643 | 47.468 | 41.038 |
| [3.15.3](package-315.json) | 32 | 92.815 | 70.781 | 119.249 | 71.029 | 57.552 | 55.070 |

| CPython | Passes | Direct | Eager / Lazy | Direct / Lazy | Direct / Helper | Direct / Native |
|---|---:|---:|---:|---:|---:|---:|
| [3.13.18](package-313.json) | 1 | Json | 1.992× · 12/12 | 0.844× · 3/12 | 0.767× · 1/12 | 0.937× · 7/12 |
| [3.13.18](package-313.json) | 32 | Layout | 1.622× · 12/12 | 1.002× · 5/12 | 1.148× · 11/12 | 1.353× · 11/12 |
| [3.15.3](package-315.json) | 1 | Layout | 1.953× · 12/12 | 0.929× · 2/12 | 0.893× · 1/12 | 1.033× · 8/12 |
| [3.15.3](package-315.json) | 32 | Layout | 1.679× · 12/12 | 0.997× · 4/12 | 1.230× · 11/12 | 1.285× · 11/12 |
