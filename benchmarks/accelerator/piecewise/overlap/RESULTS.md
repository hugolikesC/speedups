# Counting the overlap of two changing rates

[Design and checks](README.md) · [First pass](measurements/run-1.jsonl) · [Second pass](measurements/run-2.jsonl)

Each ratio is the sum of job medians in the baseline column divided by the sum in the candidate column. Values above one favor the candidate. Wins and losses refer to individual job medians. Times are sums in microseconds.

Kernel is the 0.28.0 calculation on valid trees. Route includes recognizing the product and falling back for other trees. Public and Checked add the same full validation to Kernel and Route respectively. Literal is a direct application loop. Specialist uses a formula written for that particular generator. Neither application-specific method checks arbitrary trees.

| Pass | Group | Baseline | Candidate | Baseline µs | Candidate µs | Ratio | Wins | Ties | Losses | Low | High |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Small | Public | Checked | 120.418 | 69.124 | 1.742× | 24 | 0 | 0 | 1.572× | 2.015× |
| 1 | Small | Kernel | Route | 78.789 | 28.748 | 2.741× | 24 | 0 | 0 | 2.324× | 3.240× |
| 1 | Small | Literal | Checked | 32.961 | 69.124 | 0.477× | 0 | 0 | 24 | 0.318× | 0.657× |
| 1 | Small | Specialist | Checked | 10.333 | 69.124 | 0.149× | 0 | 0 | 24 | 0.118× | 0.231× |
| 1 | Small | Specialist | Route | 10.333 | 28.748 | 0.359× | 0 | 0 | 24 | 0.258× | 0.563× |
| 1 | Long | Public | Checked | 168.418 | 98.041 | 1.718× | 24 | 0 | 0 | 1.197× | 5.088× |
| 1 | Long | Kernel | Route | 101.293 | 42.831 | 2.365× | 24 | 0 | 0 | 1.271× | 3.201× |
| 1 | Long | Literal | Checked | 433651.668 | 98.041 | 4423.167× | 24 | 0 | 0 | 2661.410× | 9725.078× |
| 1 | Long | Specialist | Checked | 24.959 | 98.041 | 0.255× | 0 | 0 | 24 | 0.161× | 0.439× |
| 1 | Long | Specialist | Route | 24.959 | 42.831 | 0.583× | 0 | 0 | 24 | 0.395× | 0.872× |
| 1 | Edges | Public | Checked | 377.082 | 256.127 | 1.472× | 72 | 0 | 0 | 1.087× | 2.336× |
| 1 | Edges | Kernel | Route | 251.791 | 130.088 | 1.936× | 72 | 0 | 0 | 1.091× | 3.333× |
| 1 | Other | Public | Checked | 450.502 | 454.918 | 0.990× | 9 | 2 | 37 | 0.772× | 1.261× |
| 1 | Other | Kernel | Route | 262.873 | 263.042 | 0.999× | 12 | 5 | 31 | 0.945× | 1.192× |
| 2 | Small | Public | Checked | 101.170 | 57.252 | 1.767× | 24 | 0 | 0 | 1.673× | 1.886× |
| 2 | Small | Kernel | Route | 68.712 | 25.707 | 2.673× | 24 | 0 | 0 | 2.346× | 3.135× |
| 2 | Small | Literal | Checked | 23.374 | 57.252 | 0.408× | 0 | 0 | 24 | 0.298× | 0.586× |
| 2 | Small | Specialist | Checked | 9.000 | 57.252 | 0.157× | 0 | 0 | 24 | 0.117× | 0.226× |
| 2 | Small | Specialist | Route | 9.000 | 25.707 | 0.350× | 0 | 0 | 24 | 0.270× | 0.500× |
| 2 | Long | Public | Checked | 116.877 | 68.959 | 1.695× | 24 | 0 | 0 | 1.412× | 2.264× |
| 2 | Long | Kernel | Route | 80.251 | 32.919 | 2.438× | 24 | 0 | 0 | 1.923× | 3.384× |
| 2 | Long | Literal | Checked | 288062.791 | 68.959 | 4177.305× | 24 | 0 | 0 | 2624.000× | 12546.576× |
| 2 | Long | Specialist | Checked | 17.335 | 68.959 | 0.251× | 0 | 0 | 24 | 0.194× | 0.328× |
| 2 | Long | Specialist | Route | 17.335 | 32.919 | 0.527× | 0 | 0 | 24 | 0.385× | 0.833× |
| 2 | Edges | Public | Checked | 343.667 | 231.916 | 1.482× | 72 | 0 | 0 | 1.033× | 1.914× |
| 2 | Edges | Kernel | Route | 244.461 | 130.299 | 1.876× | 72 | 0 | 0 | 1.034× | 2.656× |
| 2 | Other | Public | Checked | 384.130 | 388.257 | 0.989× | 15 | 3 | 30 | 0.842× | 1.058× |
| 2 | Other | Kernel | Route | 233.500 | 237.124 | 0.985× | 8 | 2 | 38 | 0.937× | 1.019× |

Small and Long use the same 24 application generators at 8 and 200,000 positions. Edges uses 72 hand-derived problems of length one billion to one quadrillion. Other uses 48 prior applications at 200,000 positions, none with a matching top-level product.

All 7,680 timed calls returned their expected integer. Five shuffled blocks per job ran under CPython 3.13, then 3.15 in reverse job and method order on one Apple Silicon Mac. These are calls on prepared inputs in a running interpreter. Generating expressions, checking answers, parsing source, imports and process startup are outside the measurements.
