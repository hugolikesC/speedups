# Counting two byte values in Git histories, buffers and files

CPython 3.13.18 and 3.15.3 on Darwin arm64 with Apple Clang 21.0.0 and Git 2.56.0. The default build reports `neon`. These are observations on one host. Run `python3 -B tables.py --check` to verify all ten records offline.

## Complete Git sessions

Times are median milliseconds for eight balanced rounds after one excluded warmup. Each session includes startup, sequential requests with full replies, any worker library load and shutdown. **Bold** marks the minimum of the four medians in that row. A / B divides medians. Parentheses give B’s paired round wins–losses against A, omitting ties.

Transfer reads 1 GiB across eight generated snapshots. The speedups history has 16 revisions. Memory trusts Git’s object IDs. Chunks verifies them and uses built-in counts. Portable and default verify them and load the scanner at startup. The [eager](engine/PLAN.md) and deferred experiments have separate controls.

| Python | History | Memory | Chunks | Portable | Default | Chunks / portable | Chunks / default |
|---|---:|---:|---:|---:|---:|---:|---:|
| 3.13 | Transfer | 2,082.90 | 2,197.92 | **878.35** | 883.63 | 2.502× (8–0) | 2.487× (8–0) |
| 3.13 | speedups | 739.95 | **226.09** | 239.32 | 239.39 | 0.945× (2–6) | 0.944× (3–5) |
| 3.15 | Transfer | 1,413.07 | 1,556.37 | **885.57** | 889.82 | 1.757× (8–0) | 1.749× (8–0) |
| 3.15 | speedups | 744.85 | 240.77 | 227.65 | **225.69** | 1.058× (4–4) | 1.067× (5–3) |

### Deferred loading

The [lazy plan](lazy/PLAN.md) counts newly requested blobs of at least 8 KiB toward a 16 MiB trigger. The current header counts. The recorded sizes predict request 1 for Transfer (1,073,741,824 eligible bytes) and no activation for speedups (2,908,094 eligible bytes). Timed workers did not log activation. A positive final column is extra time in milliseconds versus chunks.

| Python | History | Memory | Chunks | Default | Lazy | Chunks / lazy | Default / lazy | Lazy − chunks |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 3.13 | Transfer | 1,998.66 | 2,156.66 | **831.74** | 862.17 | 2.501× (8–0) | 0.965× (2–6) | -1294.48 |
| 3.13 | speedups | 760.08 | 247.31 | **233.58** | 240.42 | 1.029× (5–3) | 0.972× (4–4) | -6.89 |
| 3.15 | Transfer | 1,279.67 | 1,501.75 | **823.21** | 829.62 | 1.810× (8–0) | 0.992× (3–5) | -672.13 |
| 3.15 | speedups | 716.88 | 227.88 | **221.54** | 225.29 | 1.012× (4–4) | 0.983× (4–4) | -2.59 |

## Separate setup observations

Each cell lists milliseconds in build order. Build covers compilation and linking. Load covers constructing the measurement helper’s scanner. Worker startup is already inside the session times. The lazy trial builds both libraries and uses only default. Dashes indicate no separate load observation. Links open the raw records.

| Study | Order | 3.13 build | 3.13 load | 3.15 build | 3.15 load |
|---|---:|---:|---:|---:|---:|
| Git [3.13](engine/py313.json) [3.15](engine/py315.json) | portable, default | 112.63, 158.03 | 59.76, 23.69 | 96.87, 172.46 | 232.21, 235.94 |
| Lazy [3.13](lazy/py313.json) [3.15](lazy/py315.json) | portable, default | 579.96, 160.16 | 78.51, 18.34 | 302.90, 168.73 | 298.90, 27.17 |
| Built-ins [3.13](test/py313.json) [3.15](test/py315.json) | portable, default | 103.49, 151.89 | 62.34, 17.48 | 96.91, 145.86 | 25.06, 22.47 |
| C controls [3.13](controls/py313.json) [3.15](controls/py315.json) | one, two, portable, default | 87.91, 126.31, 147.43, 158.08 | — | 97.23, 94.44, 98.48, 141.92 | — |
| Pairs [3.13](pair/py313.json) [3.15](pair/py315.json) | portable, default | 297.24, 207.85 | — | 88.10, 131.67 | — |

## LF and TAB in bytearrays

Each entry divides the named method’s median by the default build’s median in the same trial series. Above 1× favors default. The [built-in comparison](test/README.md) uses two counts and six measured rounds. The [C controls](controls/README.md) use eight measured rounds. Simple C takes the smaller of the one-loop and two-loop medians. Portable uses the same 8-bit counters as default without explicit NEON. All native calls include the Python wrapper. Warmups are excluded.

| Buffer | 3.13 built-in | 3.13 simple C | 3.13 portable | 3.15 built-in | 3.15 simple C | 3.15 portable |
|---|---:|---:|---:|---:|---:|---:|
| Log 64 B | 0.145× | 1.013× | 1.006× | 0.109× | 1.006× | 0.997× |
| Log 512 B | 0.807× | 1.139× | 0.999× | 0.437× | 1.145× | 0.996× |
| Log 2 KiB | 3.201× | 1.563× | 1.003× | 1.450× | 1.569× | 0.996× |
| Log 64 KiB | 44.022× | 9.511× | 1.025× | 19.492× | 9.364× | 0.998× |
| Log 1 MiB | 74.218× | 14.845× | 0.993× | 33.179× | 14.875× | 1.004× |
| Log 16 MiB | 73.201× | 14.402× | 0.943× | 29.718× | 15.446× | 1.033× |
| All LF 64 B | 0.126× | 1.007× | 1.008× | 0.104× | 1.014× | 1.008× |
| All LF 512 B | 0.643× | 1.140× | 1.003× | 0.430× | 1.148× | 1.000× |
| All LF 2 KiB | 2.294× | 1.579× | 1.005× | 1.423× | 1.562× | 1.006× |
| All LF 64 KiB | 31.921× | 9.339× | 1.002× | 18.736× | 9.257× | 0.992× |
| All LF 1 MiB | 52.236× | 14.641× | 0.987× | 32.522× | 15.009× | 0.998× |
| All LF 16 MiB | 54.520× | 14.964× | 1.012× | 33.682× | 14.627× | 0.965× |

### Repeated log file reads

Median milliseconds for one open, scan and close of 32 MiB plus 37 bytes in 64 KiB blocks after priming. The baseline is the built-in count pair in Test and the smaller one-loop or two-loop median in the separate C comparison.

| Python | Series | Built-in | One loop | Two loops | Portable | Default | Baseline / default |
|---|---:|---:|---:|---:|---:|---:|---:|
| 3.13 | Test | 54.32 | — | — | 3.47 | 3.51 | 15.473× |
| 3.13 | C | — | 12.96 | 13.13 | 3.56 | 3.40 | 3.810× |
| 3.15 | Test | 25.16 | — | — | 3.48 | 3.47 | 7.259× |
| 3.15 | C | — | 13.12 | 13.17 | 3.45 | 3.43 | 3.824× |

## Other target bytes

The [pair study](pair/PLAN.md) uses direct built-in counts as the numerator and BytePair with the default library as the denominator. Direct counts once for equal targets and twice otherwise. BytePair uses two built-ins below 2,048 bytes. CSV equal reuses the CSV bytes. Ratios use eight measured rounds after a separate one-pass warmup. Files contain 8 MiB plus 733 bytes, read in 1 MiB blocks after priming. The last two columns are median file milliseconds.

| Python | Material (byte values) | 512 B | 64 KiB | 1 MiB | File | Direct ms | Default ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| 3.13 | CSV (44, 34) | 0.869× | 39.629× | 71.196× | 27.503× | 13.04 | 0.47 |
| 3.13 | Paths (47, 46) | 0.871× | 37.514× | 67.873× | 27.542× | 12.43 | 0.45 |
| 3.13 | JSONL (123, 58) | 0.864× | 40.123× | 70.899× | 26.036× | 12.96 | 0.50 |
| 3.13 | Raster (0, 255) | 0.861× | 37.331× | 69.456× | 21.561× | 12.50 | 0.58 |
| 3.13 | Text (32, 10) | 0.865× | 38.462× | 70.386× | 28.226× | 12.83 | 0.45 |
| 3.13 | CSV equal (44, 44) | 0.431× | 18.989× | 34.305× | 11.262× | 6.61 | 0.59 |
| 3.15 | CSV (44, 34) | 0.805× | 17.841× | 32.346× | 13.069× | 6.07 | 0.46 |
| 3.15 | Paths (47, 46) | 0.807× | 17.811× | 32.256× | 13.100× | 6.08 | 0.46 |
| 3.15 | JSONL (123, 58) | 0.786× | 17.867× | 36.682× | 11.911× | 6.74 | 0.57 |
| 3.15 | Raster (0, 255) | 0.806× | 17.567× | 32.232× | 13.441× | 6.05 | 0.45 |
| 3.15 | Text (32, 10) | 0.812× | 17.785× | 32.205× | 13.079× | 6.06 | 0.46 |
| 3.15 | CSV equal (44, 44) | 0.403× | 8.925× | 16.160× | 7.026× | 3.18 | 0.45 |

Each case has equal weight below. Wins count cases with a lower median than direct. The range and median are across case ratios. Builtin is BytePair without a library.

| Python | Method | Wins | Min direct / method | Median | Max |
|---|---:|---:|---:|---:|---:|
| 3.13 | builtin | 5/24 | 0.436× | 0.995× | 1.014× |
| 3.13 | portable | 18/24 | 0.432× | 28.271× | 71.150× |
| 3.13 | default | 18/24 | 0.431× | 27.884× | 71.196× |
| 3.15 | builtin | 3/24 | 0.407× | 0.996× | 1.001× |
| 3.15 | portable | 18/24 | 0.403× | 13.231× | 36.233× |
| 3.15 | default | 18/24 | 0.403× | 13.271× | 36.682× |

Constructor times in microseconds, minimum–maximum over six materials. The first portable setup can include importing ctypes. Each object serves four cases. The separate setup and warmup clocks stay outside the ratios.

| Python | Builtin | Portable | Default |
|---|---:|---:|---:|
| 3.13 | 2.50–3.62 | 218.71–121,019.38 | 96.17–10,627.29 |
| 3.15 | 1.92–3.88 | 176.38–22,060.71 | 81.12–17,032.92 |
