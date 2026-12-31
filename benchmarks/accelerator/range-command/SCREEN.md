# Development results for native range sums

[Design](DESIGN.md) · [Recorded timings](measurements/development.jsonl) · [Check](screen.py)

The selected solver is [AY](engines/AY/README.md) and the general control is [R](engines/R/README.md). The trial compared twelve solvers in five shuffled blocks per problem on 96 familiar inputs, giving 5,760 calls. Each solver received parsed inputs. The clock covered one calculation and its local preparation. It excluded command startup, input parsing and checking results. Equal clock readings count as zero.

Before measuring, all solvers had to match the exact answers on 512 regression problems and 192 extra checks. The trial compared the loop limits and expression trees from both readers. The rankings below sum the job medians in milliseconds. Each size has 24 jobs.

Build tool was `go version go1.27.5 darwin/arm64`. The trial executable has SHA-256 `5e8160bb2c7dde73db4182e0a9935322eb576300c02908213396b67de82aab5c`.

| Method | Short | Middle | Large | Trillion | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| [AY](engines/AY/README.md) | 0.12887 | 0.12513 | 0.11683 | 0.10746 | 0.47829 |
| [R](engines/R/README.md) | 0.13842 | 0.13038 | 0.12541 | 0.11533 | 0.50955 |
| [AA](engines/AA/README.md) | 0.14688 | 0.14958 | 0.13508 | 0.12629 | 0.55783 |
| [D](engines/D/README.md) | 0.16942 | 0.17571 | 0.14529 | 0.13954 | 0.62996 |
| [BH](engines/BH/README.md) | 0.16921 | 0.16833 | 0.15275 | 0.14104 | 0.63134 |
| [AN](engines/AN/README.md) | 0.16892 | 0.16329 | 0.15438 | 0.14666 | 0.63325 |
| [AS](engines/AS/README.md) | 0.18054 | 0.17583 | 0.17279 | 0.14925 | 0.67841 |
| [AE](engines/AE/README.md) | 0.18671 | 0.17904 | 0.16321 | 0.15492 | 0.68387 |
| [G](engines/G/README.md) | 0.18342 | 0.18242 | 0.18263 | 0.15579 | 0.70425 |
| [V](engines/V/README.md) | 0.19475 | 0.18963 | 0.17937 | 0.16592 | 0.72967 |
| [AM](engines/AM/README.md) | 0.20633 | 0.19317 | 0.17225 | 0.16108 | 0.73283 |
| [BD](engines/BD/README.md) | 0.26321 | 0.27279 | 0.23430 | 0.22200 | 0.99230 |
