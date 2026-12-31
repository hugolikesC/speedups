# Native schedule screen

[Decision rule](DESIGN.md) · [Recorded samples](measurements/development.jsonl) · [Code](screen.py)

The complete method is [AS](engines/AS/README.md). The selected command first tries [CO](engines/CO/README.md) and starts AS on a decline.

The trial ran 24 kernels, five interleaved calls each, on each of 96 familiar workloads. One invocation starts with the starting vector, schedule and horizon in memory. The timer includes planning and calculation. The trial excludes input parsing, process startup, result printing and verification. Times below sum the medians for the 96 workloads. Each checked method pays the fastest complete method’s median on any job where it declined. A separate comparison measures the actual combined first command. Equal timer ticks are recorded as zero.

Build tool was `go version go1.27.5 darwin/arm64`. The development binary has SHA-256 `0b70bac0592fade0e4be8e0ff5ae660cc3bde5c8a59999fdaf5372d6c78eebcc`.

Every complete solver had to return the expected tuple on the 704 regression problems, 192 extra arithmetic checks and all familiar jobs. A checked solver must decline or return the expected state. Correctness checks precede the timed screen and share no plan across jobs. All rates here are for choosing candidates, with no held-out outcome.

| Path | Method | Total ms | Declines on 704 | On 192 | On 96 |
| --- | --- | ---: | ---: | ---: | ---: |
| Full | [AS](engines/AS/README.md) | 0.4139 | 0 | 0 | 0 |
| Full | [AN](engines/AN/README.md) | 0.5559 | 0 | 0 | 0 |
| Full | [G](engines/G/README.md) | 0.5675 | 0 | 0 | 0 |
| Full | [BH](engines/BH/README.md) | 0.6649 | 0 | 0 | 0 |
| Full | [R](engines/R/README.md) | 0.7541 | 0 | 0 | 0 |
| Full | [AY](engines/AY/README.md) | 0.9257 | 0 | 0 | 0 |
| Full | [BD](engines/BD/README.md) | 0.9579 | 0 | 0 | 0 |
| Full | [AA](engines/AA/README.md) | 1.1610 | 0 | 0 | 0 |
| Full | [AM](engines/AM/README.md) | 1.5406 | 0 | 0 | 0 |
| Full | [AE](engines/AE/README.md) | 1.5687 | 0 | 0 | 0 |
| Full | [V](engines/V/README.md) | 1.5801 | 0 | 0 | 0 |
| Full | [D](engines/D/README.md) | 1.6405 | 0 | 0 | 0 |
| Checked | [CO](engines/CO/README.md) | 0.3368 | 92 | 84 | 12 |
| Checked | [CR](engines/CR/README.md) | 0.3416 | 86 | 83 | 12 |
| Checked | [BJ](engines/BJ/README.md) | 0.3580 | 87 | 82 | 12 |
| Checked | [CJ](engines/CJ/README.md) | 0.3611 | 87 | 86 | 12 |
| Checked | [BQ](engines/BQ/README.md) | 0.3866 | 87 | 86 | 12 |
| Checked | [BP](engines/BP/README.md) | 0.3889 | 86 | 76 | 12 |
| Checked | [BT](engines/BT/README.md) | 0.4151 | 86 | 87 | 12 |
| Checked | [BY](engines/BY/README.md) | 0.4297 | 87 | 82 | 12 |
| Checked | [BW](engines/BW/README.md) | 0.4551 | 88 | 86 | 12 |
| Checked | [BO](engines/BO/README.md) | 0.4907 | 87 | 86 | 12 |
| Checked | [CI](engines/CI/README.md) | 0.4981 | 87 | 86 | 12 |
| Checked | [BU](engines/BU/README.md) | 0.5188 | 87 | 84 | 12 |
