# Import and first call in new interpreters

Times in milliseconds include importing Accelerator. Each process starts before the timer. The stats case also reads the first named counters. See [method](README.md).

| Python | Code | Task | Modules old/new | Old ms | New ms | Old/new | New wins |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | source | import | 20/6 | 8.93500 | 5.29354 | 1.688 | 8/8 |
| 3.13.18 | source | map | 20/6 | 8.87525 | 5.31321 | 1.670 | 8/8 |
| 3.13.18 | source | integers | 21/17 | 10.77035 | 9.22954 | 1.167 | 8/8 |
| 3.13.18 | source | stats | 20/20 | 8.91646 | 9.02492 | 0.988 | 3/8 |
| 3.13.18 | bytecode | import | 20/6 | 5.70427 | 1.15073 | 4.957 | 8/8 |
| 3.13.18 | bytecode | map | 20/6 | 5.70813 | 1.17454 | 4.860 | 8/8 |
| 3.13.18 | bytecode | integers | 21/17 | 5.94575 | 3.26565 | 1.821 | 8/8 |
| 3.13.18 | bytecode | stats | 20/20 | 5.65240 | 5.60056 | 1.009 | 8/8 |
| 3.15.3 | source | import | 27/6 | 10.82710 | 5.75515 | 1.881 | 8/8 |
| 3.15.3 | source | map | 27/6 | 10.64602 | 5.80879 | 1.833 | 8/8 |
| 3.15.3 | source | integers | 28/21 | 12.58975 | 9.86206 | 1.277 | 8/8 |
| 3.15.3 | source | stats | 27/27 | 10.51946 | 10.58002 | 0.994 | 2/8 |
| 3.15.3 | bytecode | import | 27/6 | 6.89294 | 1.22719 | 5.617 | 8/8 |
| 3.15.3 | bytecode | map | 27/6 | 6.86475 | 1.23640 | 5.552 | 8/8 |
| 3.15.3 | bytecode | integers | 28/21 | 7.13515 | 3.51650 | 2.029 | 8/8 |
| 3.15.3 | bytecode | stats | 27/27 | 6.95483 | 6.94412 | 1.002 | 3/8 |
