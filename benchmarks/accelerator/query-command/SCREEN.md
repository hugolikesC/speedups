# Native calculation screen

[Decision rule](DESIGN.md) · [Recorded samples](measurements/development.jsonl) · [Code](screen.py)

The complete method is [AM](engines/AM/README.md). The checked path did not save 5% in this comparison. The selected command runs the complete method directly.

The trial ran 24 kernels, five interleaved calls each, on each of 124 familiar workloads. One invocation starts with the parsed expression, normalized edges and rows in memory. The timer includes planning and calculation. The trial excludes input parsing, process startup, result printing and verification. Times below sum the medians for the 124 workloads. Each checked method pays the fastest complete method’s median on any job where it declined. A separate comparison measures the actual combined first command. Equal timer ticks are recorded as zero.

Build tool was `go version go1.27.5 darwin/arm64`. The development binary has SHA-256 `e1df3f63599467628506014284b04a5b350b18a54d286373826ce558c61918b5`.

Every complete solver had to return the expected integer on the 612 regression problems, 192 extra arithmetic checks and all familiar jobs. A checked solver must decline or return the expected integer. Correctness checks precede the timed screen and share no plan across queries. All rates here are for choosing candidates, with no held-out outcome.

| Path | Method | Total ms | Declines on 612 | On 192 | On 124 |
| --- | --- | ---: | ---: | ---: | ---: |
| Full | [AM](engines/AM/README.md) | 2.0292 | 0 | 0 | 0 |
| Full | [V](engines/V/README.md) | 4.0472 | 0 | 0 | 0 |
| Full | [G](engines/G/README.md) | 4.7757 | 0 | 0 | 0 |
| Full | [AN](engines/AN/README.md) | 4.7877 | 0 | 0 | 0 |
| Full | [AE](engines/AE/README.md) | 4.7990 | 0 | 0 | 0 |
| Full | [AY](engines/AY/README.md) | 4.9774 | 0 | 0 | 0 |
| Full | [AA](engines/AA/README.md) | 5.1933 | 0 | 0 | 0 |
| Full | [R](engines/R/README.md) | 5.7523 | 0 | 0 | 0 |
| Full | [AS](engines/AS/README.md) | 6.0242 | 0 | 0 | 0 |
| Full | [D](engines/D/README.md) | 6.5547 | 0 | 0 | 0 |
| Full | [BH](engines/BH/README.md) | 8.9578 | 0 | 0 | 0 |
| Full | [BD](engines/BD/README.md) | 9.1970 | 0 | 0 | 0 |
| Checked | [BU](engines/BU/README.md) | 2.7717 | 141 | 141 | 0 |
| Checked | [BQ](engines/BQ/README.md) | 3.2164 | 129 | 140 | 0 |
| Checked | [CJ](engines/CJ/README.md) | 3.7093 | 140 | 142 | 0 |
| Checked | [BJ](engines/BJ/README.md) | 4.6530 | 135 | 144 | 0 |
| Checked | [BW](engines/BW/README.md) | 5.6285 | 133 | 141 | 0 |
| Checked | [BP](engines/BP/README.md) | 5.6760 | 129 | 139 | 0 |
| Checked | [BO](engines/BO/README.md) | 5.9619 | 129 | 139 | 0 |
| Checked | [BT](engines/BT/README.md) | 6.0342 | 135 | 144 | 0 |
| Checked | [BY](engines/BY/README.md) | 6.1566 | 132 | 140 | 0 |
| Checked | [CI](engines/CI/README.md) | 6.7937 | 135 | 143 | 0 |
| Checked | [CO](engines/CO/README.md) | 7.0563 | 133 | 144 | 0 |
| Checked | [CR](engines/CR/README.md) | 7.0575 | 139 | 145 | 0 |
