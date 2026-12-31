# Selecting a route solver and an input reader

[Design](DESIGN.md) · [Records](measurements/development.jsonl) · [Scoring](screen.py)

The command pairs [AE](readers/AE/README.md) with [AA](engines/AA/README.md). The general control uses the same reader plus [AS](engines/AS/README.md). There were 11,520 calls in five blocks per workload across 96 jobs. Readers start with compact JSON bytes in memory. Solvers receive the arrays. The clock covers the method and its local setup. It excludes output checking and process startup.

The trial checked every returned state and signed total and every input array against independent implementations. All 410 generated batches and 192 extra boundary cases preceded the development timing. Medians are summed in milliseconds.

Build tool was `go version go1.27.5 darwin/arm64`. The trial executable has SHA-256 `b8f6f795470390d1b4123ce2fdea22bdcfb5c78083961187168c0e6827eb370e`.

| Task | Method | Tiny | Single | Middle | Batch | Total |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Solve | [AA](engines/AA/README.md) | 0.00234 | 0.04321 | 0.22600 | 0.64225 | 0.91379 |
| Solve | [AS](engines/AS/README.md) | 0.00371 | 0.03362 | 0.29383 | 0.83571 | 1.16687 |
| Solve | [G](engines/G/README.md) | 0.00191 | 0.04487 | 0.31458 | 0.88246 | 1.24383 |
| Solve | [D](engines/D/README.md) | 0.00346 | 0.03729 | 0.33587 | 0.94459 | 1.32121 |
| Solve | [AE](engines/AE/README.md) | 0.00371 | 0.04133 | 0.34396 | 0.97000 | 1.35900 |
| Solve | [BD](engines/BD/README.md) | 0.00167 | 0.03571 | 0.34612 | 0.98717 | 1.37066 |
| Solve | [R](engines/R/README.md) | 0.00187 | 0.03892 | 0.33233 | 1.01529 | 1.38841 |
| Solve | [V](engines/V/README.md) | 0.00392 | 0.03858 | 0.31205 | 1.18446 | 1.53900 |
| Solve | [AM](engines/AM/README.md) | 0.00217 | 0.01883 | 0.42967 | 1.14504 | 1.59571 |
| Solve | [AN](engines/AN/README.md) | 0.00517 | 0.05308 | 0.45250 | 1.17487 | 1.68563 |
| Solve | [BH](engines/BH/README.md) | 0.00254 | 0.05079 | 0.39687 | 1.35283 | 1.80304 |
| Solve | [AY](engines/AY/README.md) | 0.00187 | 0.04458 | 0.40692 | 1.43579 | 1.88916 |
| Read | [AE](readers/AE/README.md) | 0.00629 | 0.61408 | 0.66384 | 1.48704 | 2.77125 |
| Read | [AY](readers/AY/README.md) | 0.00604 | 0.62996 | 0.68321 | 1.46313 | 2.78233 |
| Read | [AM](readers/AM/README.md) | 0.00683 | 0.65921 | 0.69567 | 1.52396 | 2.88567 |
| Read | [AA](readers/AA/README.md) | 0.00650 | 0.67008 | 0.73133 | 1.59134 | 2.99926 |
| Read | [AN](readers/AN/README.md) | 0.00700 | 0.70225 | 0.75088 | 1.69146 | 3.15158 |
| Read | [D](readers/D/README.md) | 0.00754 | 0.72138 | 0.77488 | 1.72892 | 3.23272 |
| Read | [G](readers/G/README.md) | 0.00734 | 0.75004 | 0.79850 | 1.73012 | 3.28600 |
| Read | [BD](readers/BD/README.md) | 0.00729 | 0.75308 | 0.80742 | 1.84958 | 3.41738 |
| Read | [BH](readers/BH/README.md) | 0.00921 | 0.84775 | 0.91138 | 1.98292 | 3.75126 |
| Read | [R](readers/R/README.md) | 0.00875 | 0.84371 | 0.90929 | 2.00625 | 3.76800 |
| Read | [AS](readers/AS/README.md) | 0.00900 | 0.90817 | 0.96537 | 2.13788 | 4.02042 |
| Read | [V](readers/V/README.md) | 0.00875 | 0.91675 | 0.99296 | 2.25929 | 4.17775 |
