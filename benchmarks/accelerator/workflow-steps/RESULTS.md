# Weighted walks with deterministic transitions

[Design](README.md) · [Selection](CHOICES.md) · [Audit](audit.py) · [Pass one](measurements/confirm-1.jsonl) · [Pass two](measurements/confirm-2.jsonl)

On the 24 reserved large jobs the direct loops took 172.83× and 141.52× the total time of the selected solver. For short jobs the ratios were 0.72× and 0.77×. Walking each orbit separately took 5.40× and 4.92× as long on large jobs. The other finalist took 0.99× and 0.96× as long.

For a single walk of 10¹⁵ steps the mean of the 24 reserved job medians for A was 7.26 and 6.24 microseconds. For 1,024 walks per job it was 1013.41 and 1067.02 microseconds. The direct loops were omitted at these horizons. The lengths describe the requested walks, so these jobs provide no measured comparison with exhaustive traversal.

All 11,760 confirmation calls gave the exact answer. Each method ran five times per job in interleaved blocks. The two passes used CPython 3.13.18 and 3.15.3 on one Apple Silicon Mac. Pass two reversed the job and method orders. Each measurement starts with a validated graph, costs and queries available in memory. It includes local setup but excludes importing modules, preparing and validating data and checking the answers.

## Results by scale

A is BY and B is BO. Both reuse paths within one batch. M doubles distances for the entire graph. R visits orbits separately for each query. D runs the application’s original step-by-step loop. X uses a shortcut for each familiar calculation. Divide each rival’s sum of medians by the sum for A. A ratio above one favors A. Each row compares 24 jobs.

| Pass | Set | Scale | Rival | A total ms | Rival total ms | Ratio | A wins | Ties | Losses | Min | Max |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Reserved | Short | D | 0.0264 | 0.0190 | 0.719× | 0 | 0 | 24 | 0.583× | 0.919× |
| 1 | Reserved | Short | R | 0.0264 | 0.0551 | 2.085× | 24 | 0 | 0 | 1.840× | 2.607× |
| 1 | Reserved | Short | M | 0.0264 | 0.1123 | 4.252× | 24 | 0 | 0 | 3.436× | 5.250× |
| 1 | Reserved | Short | B | 0.0264 | 0.0661 | 2.501× | 24 | 0 | 0 | 1.624× | 3.571× |
| 1 | Reserved | Single | R | 0.1743 | 0.2031 | 1.165× | 19 | 0 | 5 | 0.847× | 1.882× |
| 1 | Reserved | Single | M | 0.1743 | 372.9913 | 2,139.558× | 24 | 0 | 0 | 657.308× | 9,290.820× |
| 1 | Reserved | Single | B | 0.1743 | 0.1788 | 1.026× | 18 | 0 | 6 | 0.856× | 1.359× |
| 1 | Reserved | Middle | D | 5.4050 | 134.3626 | 24.859× | 24 | 0 | 0 | 14.328× | 89.598× |
| 1 | Reserved | Middle | R | 5.4050 | 17.7376 | 3.282× | 23 | 0 | 1 | 0.941× | 16.152× |
| 1 | Reserved | Middle | M | 5.4050 | 46.8704 | 8.672× | 24 | 0 | 0 | 4.842× | 34.471× |
| 1 | Reserved | Middle | B | 5.4050 | 4.3264 | 0.800× | 0 | 0 | 24 | 0.702× | 0.893× |
| 1 | Reserved | Large | D | 6.3815 | 1102.8856 | 172.827× | 24 | 0 | 0 | 116.221× | 446.358× |
| 1 | Reserved | Large | R | 6.3815 | 34.4414 | 5.397× | 24 | 0 | 0 | 1.348× | 29.447× |
| 1 | Reserved | Large | M | 6.3815 | 56.7721 | 8.896× | 24 | 0 | 0 | 5.928× | 27.473× |
| 1 | Reserved | Large | B | 6.3815 | 6.3262 | 0.991× | 11 | 0 | 13 | 0.889× | 1.145× |
| 1 | Reserved | Batch | M | 24.3218 | 462.0596 | 18.998× | 24 | 0 | 0 | 16.232× | 31.753× |
| 1 | Reserved | Batch | B | 24.3218 | 24.7408 | 1.017× | 12 | 0 | 12 | 0.873× | 1.494× |
| 1 | Familiar | Short | D | 0.0253 | 0.0186 | 0.736× | 0 | 0 | 24 | 0.593× | 0.885× |
| 1 | Familiar | Short | R | 0.0253 | 0.0542 | 2.143× | 24 | 0 | 0 | 1.871× | 2.429× |
| 1 | Familiar | Short | M | 0.0253 | 0.1167 | 4.613× | 24 | 0 | 0 | 4.258× | 5.306× |
| 1 | Familiar | Short | B | 0.0253 | 0.0717 | 2.835× | 24 | 0 | 0 | 2.136× | 3.798× |
| 1 | Familiar | Short | X | 0.0253 | 0.0433 | 1.713× | 19 | 2 | 3 | 0.720× | 3.703× |
| 1 | Familiar | Single | R | 0.4023 | 0.3908 | 0.971× | 16 | 1 | 7 | 0.691× | 1.807× |
| 1 | Familiar | Single | M | 0.4023 | 375.2446 | 932.674× | 24 | 0 | 0 | 88.075× | 8,109.972× |
| 1 | Familiar | Single | B | 0.4023 | 0.4017 | 0.998× | 13 | 1 | 10 | 0.637× | 1.831× |
| 1 | Familiar | Single | X | 0.4023 | 0.3615 | 0.899× | 13 | 0 | 11 | 0.430× | 2.915× |
| 1 | Familiar | Middle | D | 5.8747 | 135.0509 | 22.989× | 24 | 0 | 0 | 14.862× | 98.183× |
| 1 | Familiar | Middle | R | 5.8747 | 25.8093 | 4.393× | 23 | 0 | 1 | 0.887× | 28.364× |
| 1 | Familiar | Middle | M | 5.8747 | 47.8329 | 8.142× | 24 | 0 | 0 | 5.011× | 36.125× |
| 1 | Familiar | Middle | B | 5.8747 | 4.7628 | 0.811× | 0 | 0 | 24 | 0.774× | 0.885× |
| 1 | Familiar | Middle | X | 5.8747 | 5.8048 | 0.988× | 5 | 0 | 19 | 0.450× | 5.578× |
| 1 | Familiar | Large | D | 6.9159 | 1102.3493 | 159.393× | 24 | 0 | 0 | 105.785× | 350.004× |
| 1 | Familiar | Large | R | 6.9159 | 51.5918 | 7.460× | 24 | 0 | 0 | 1.253× | 48.222× |
| 1 | Familiar | Large | M | 6.9159 | 57.4602 | 8.308× | 24 | 0 | 0 | 5.699× | 18.597× |
| 1 | Familiar | Large | B | 6.9159 | 6.8580 | 0.992× | 9 | 1 | 14 | 0.815× | 1.069× |
| 1 | Familiar | Large | X | 6.9159 | 6.8711 | 0.994× | 12 | 0 | 12 | 0.501× | 1.397× |
| 1 | Familiar | Batch | M | 24.9771 | 457.8335 | 18.330× | 24 | 0 | 0 | 13.984× | 27.308× |
| 1 | Familiar | Batch | B | 24.9771 | 25.0748 | 1.004× | 11 | 0 | 13 | 0.858× | 1.120× |
| 1 | Familiar | Batch | X | 24.9771 | 22.0226 | 0.882× | 6 | 0 | 18 | 0.629× | 1.362× |
| 2 | Reserved | Short | D | 0.0243 | 0.0186 | 0.765× | 1 | 0 | 23 | 0.640× | 1.001× |
| 2 | Reserved | Short | R | 0.0243 | 0.0505 | 2.081× | 24 | 0 | 0 | 1.871× | 2.416× |
| 2 | Reserved | Short | M | 0.0243 | 0.1222 | 5.032× | 24 | 0 | 0 | 4.070× | 6.852× |
| 2 | Reserved | Short | B | 0.0243 | 0.0647 | 2.664× | 24 | 0 | 0 | 1.875× | 3.202× |
| 2 | Reserved | Single | R | 0.1498 | 0.2150 | 1.435× | 21 | 1 | 2 | 0.609× | 2.806× |
| 2 | Reserved | Single | M | 0.1498 | 455.8690 | 3,042.514× | 24 | 0 | 0 | 1,250.948× | 12,601.300× |
| 2 | Reserved | Single | B | 0.1498 | 0.1527 | 1.019× | 12 | 0 | 12 | 0.313× | 3.406× |
| 2 | Reserved | Middle | D | 5.4740 | 108.9022 | 19.894× | 24 | 0 | 0 | 10.278× | 87.067× |
| 2 | Reserved | Middle | R | 5.4740 | 17.9173 | 3.273× | 20 | 0 | 4 | 0.853× | 14.541× |
| 2 | Reserved | Middle | M | 5.4740 | 52.7413 | 9.635× | 24 | 0 | 0 | 4.875× | 33.900× |
| 2 | Reserved | Middle | B | 5.4740 | 4.2043 | 0.768× | 0 | 0 | 24 | 0.685× | 0.853× |
| 2 | Reserved | Large | D | 6.4600 | 914.1942 | 141.517× | 24 | 0 | 0 | 94.786× | 395.521× |
| 2 | Reserved | Large | R | 6.4600 | 31.7674 | 4.918× | 24 | 0 | 0 | 1.230× | 24.822× |
| 2 | Reserved | Large | M | 6.4600 | 63.9698 | 9.903× | 24 | 0 | 0 | 6.516× | 33.404× |
| 2 | Reserved | Large | B | 6.4600 | 6.2192 | 0.963× | 9 | 0 | 15 | 0.831× | 1.143× |
| 2 | Reserved | Batch | M | 25.6085 | 525.1471 | 20.507× | 24 | 0 | 0 | 16.993× | 34.179× |
| 2 | Reserved | Batch | B | 25.6085 | 25.2820 | 0.987× | 11 | 0 | 13 | 0.868× | 1.073× |
| 2 | Familiar | Short | D | 0.0243 | 0.0180 | 0.744× | 0 | 0 | 24 | 0.608× | 0.916× |
| 2 | Familiar | Short | R | 0.0243 | 0.0521 | 2.149× | 24 | 0 | 0 | 1.917× | 2.482× |
| 2 | Familiar | Short | M | 0.0243 | 0.1253 | 5.164× | 24 | 0 | 0 | 4.297× | 6.257× |
| 2 | Familiar | Short | B | 0.0243 | 0.0708 | 2.917× | 24 | 0 | 0 | 2.120× | 3.477× |
| 2 | Familiar | Short | X | 0.0243 | 0.0405 | 1.672× | 19 | 2 | 3 | 0.818× | 3.737× |
| 2 | Familiar | Single | R | 0.3304 | 0.4243 | 1.284× | 21 | 0 | 3 | 0.926× | 3.074× |
| 2 | Familiar | Single | M | 0.3304 | 472.0220 | 1,428.746× | 24 | 0 | 0 | 131.295× | 8,261.074× |
| 2 | Familiar | Single | B | 0.3304 | 0.3285 | 0.994× | 10 | 0 | 14 | 0.708× | 2.870× |
| 2 | Familiar | Single | X | 0.3304 | 0.3892 | 1.178× | 15 | 0 | 9 | 0.500× | 3.192× |
| 2 | Familiar | Middle | D | 6.0476 | 107.2575 | 17.735× | 24 | 0 | 0 | 11.211× | 69.347× |
| 2 | Familiar | Middle | R | 6.0476 | 23.6618 | 3.913× | 23 | 0 | 1 | 0.860× | 26.501× |
| 2 | Familiar | Middle | M | 6.0476 | 53.8471 | 8.904× | 24 | 0 | 0 | 5.167× | 36.709× |
| 2 | Familiar | Middle | B | 6.0476 | 4.7140 | 0.779× | 0 | 0 | 24 | 0.722× | 0.938× |
| 2 | Familiar | Middle | X | 6.0476 | 5.4785 | 0.906× | 6 | 0 | 18 | 0.342× | 4.642× |
| 2 | Familiar | Large | D | 6.9364 | 913.1646 | 131.648× | 24 | 0 | 0 | 89.025× | 408.299× |
| 2 | Familiar | Large | R | 6.9364 | 46.6413 | 6.724× | 24 | 0 | 0 | 1.186× | 44.360× |
| 2 | Familiar | Large | M | 6.9364 | 65.0157 | 9.373× | 24 | 0 | 0 | 6.348× | 29.630× |
| 2 | Familiar | Large | B | 6.9364 | 6.8485 | 0.987× | 7 | 0 | 17 | 0.851× | 1.095× |
| 2 | Familiar | Large | X | 6.9364 | 6.5416 | 0.943× | 11 | 0 | 13 | 0.488× | 1.485× |
| 2 | Familiar | Batch | M | 26.9268 | 539.8403 | 20.048× | 24 | 0 | 0 | 17.621× | 29.537× |
| 2 | Familiar | Batch | B | 26.9268 | 26.9392 | 1.000× | 14 | 0 | 10 | 0.901× | 1.133× |
| 2 | Familiar | Batch | X | 26.9268 | 23.9845 | 0.891× | 6 | 0 | 18 | 0.602× | 1.402× |

## The twofold rule

Require a ratio of at least two in each pass and no loss above 10% within the given group. The same rule applies to every rival. Each column reports whether A met that rule.

| Set | Scale | D | R | M | B | X |
| --- | --- | --- | --- | --- | --- | --- |
| Reserved | Short | No | Yes | Yes | Yes | — |
| Reserved | Single | — | No | Yes | No | — |
| Reserved | Middle | Yes | No | Yes | No | — |
| Reserved | Large | Yes | Yes | Yes | No | — |
| Reserved | Batch | — | — | Yes | No | — |
| Familiar | Short | No | Yes | Yes | Yes | No |
| Familiar | Single | — | No | Yes | No | No |
| Familiar | Middle | Yes | No | Yes | No | No |
| Familiar | Large | Yes | Yes | Yes | No | No |
| Familiar | Batch | — | — | Yes | No | No |

## Development totals in milliseconds

The selection used three blocks of all 24 candidates on familiar applications with different seeds. Development calls are separate from the comparison above. Every method uses the same inputs at the four sizes.

| Rank | Method | Total | Tiny | Single | Medium | Batch |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | [BY](python/BY/README.md) | 18.9594 | 0.0112 | 0.3138 | 5.1055 | 13.5289 |
| 2 | [BO](python/BO/README.md) | 19.1848 | 0.0231 | 0.3128 | 5.0905 | 13.7583 |
| 3 | [CR](python/CR/README.md) | 19.3362 | 0.0223 | 0.3985 | 5.1363 | 13.7791 |
| 4 | [CI](python/CI/README.md) | 19.4680 | 0.0229 | 0.3141 | 5.0970 | 14.0340 |
| 5 | [CO](python/CO/README.md) | 19.7906 | 0.0215 | 0.3109 | 5.2874 | 14.1707 |
| 6 | [BT](python/BT/README.md) | 19.8580 | 0.0151 | 0.3236 | 5.3521 | 14.1672 |
| 7 | [BH](python/BH/README.md) | 20.0450 | 0.0248 | 0.3168 | 5.5326 | 14.1708 |
| 8 | [AE](python/AE/README.md) | 20.0629 | 0.0587 | 0.4062 | 5.2953 | 14.3026 |
| 9 | [G](python/G/README.md) | 20.2269 | 0.0235 | 0.3110 | 5.2058 | 14.6866 |
| 10 | [BQ](python/BQ/README.md) | 20.3359 | 0.0194 | 0.3267 | 5.1888 | 14.8009 |
| 11 | [BD](python/BD/README.md) | 20.3670 | 0.0245 | 0.3143 | 5.6437 | 14.3844 |
| 12 | [BW](python/BW/README.md) | 20.7561 | 0.0230 | 0.3421 | 5.7906 | 14.6004 |
| 13 | [BP](python/BP/README.md) | 20.8647 | 0.0167 | 0.3776 | 5.2790 | 15.1914 |
| 14 | [CJ](python/CJ/README.md) | 21.3877 | 0.0207 | 0.3233 | 5.5897 | 15.4541 |
| 15 | [BU](python/BU/README.md) | 25.1530 | 0.0200 | 0.3259 | 6.7771 | 18.0301 |
| 16 | [BJ](python/BJ/README.md) | 27.0932 | 0.0190 | 0.3267 | 7.5090 | 19.2385 |
| 17 | [AN](python/AN/README.md) | 29.1049 | 0.0242 | 0.3116 | 8.0578 | 20.7113 |
| 18 | [AA](python/AA/README.md) | 30.3838 | 0.0195 | 0.3319 | 8.5164 | 21.5160 |
| 19 | [AM](python/AM/README.md) | 30.9763 | 0.0213 | 0.3660 | 9.0333 | 21.5557 |
| 20 | [D](python/D/README.md) | 32.2055 | 0.0204 | 0.4036 | 9.5729 | 22.2085 |
| 21 | [AS](python/AS/README.md) | 32.9852 | 0.0187 | 0.3019 | 9.5781 | 23.0866 |
| 22 | [AY](python/AY/README.md) | 35.0807 | 0.0301 | 0.3700 | 10.0808 | 24.5998 |
| 23 | [R](python/R/README.md) | 36.9396 | 0.0159 | 0.3820 | 11.8378 | 24.7040 |
| 24 | [V](python/V/README.md) | 40.9274 | 0.0187 | 0.3733 | 11.7732 | 28.7623 |

## Pass 1 medians in microseconds

Size gives states × questions. Steps gives the sum of the requested lengths. The application links explain the calculation. Specialist times link to the specialized method.

| Set | Example | Scale | Size | Steps | A | B | D | R | M | X |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Familiar | [D](applications/D/README.md) | Short | 24 × 3 | 15 | 1.125 | 3.625 | 0.875 | 2.334 | 5.084 | [2.875](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Short | 24 × 3 | 13 | 1.042 | 2.958 | 0.750 | 2.000 | 4.625 | [1.167](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Short | 24 × 3 | 16 | 1.125 | 3.334 | 0.667 | 2.458 | 4.792 | [4.166](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Short | 24 × 3 | 14 | 0.958 | 2.459 | 0.708 | 1.958 | 4.292 | [1.084](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Short | 24 × 3 | 13 | 1.000 | 2.958 | 0.667 | 2.083 | 4.667 | [1.125](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Short | 24 × 3 | 14 | 0.875 | 3.125 | 0.625 | 2.125 | 4.500 | [1.209](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Short | 24 × 3 | 13 | 0.958 | 2.583 | 0.625 | 1.792 | 4.333 | [0.916](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Short | 24 × 3 | 15 | 1.417 | 4.875 | 1.125 | 3.167 | 6.916 | [2.167](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Short | 24 × 3 | 17 | 1.042 | 2.375 | 0.750 | 2.500 | 5.041 | [1.375](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Short | 24 × 3 | 15 | 1.250 | 2.750 | 0.833 | 2.791 | 5.417 | [1.333](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Short | 24 × 3 | 15 | 1.042 | 3.000 | 0.917 | 2.291 | 4.792 | [0.750](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Short | 24 × 3 | 13 | 1.083 | 2.375 | 0.750 | 2.083 | 5.292 | [2.250](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Short | 24 × 3 | 15 | 1.042 | 2.750 | 0.625 | 2.125 | 4.709 | [1.042](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Short | 24 × 3 | 15 | 1.042 | 3.958 | 0.875 | 2.292 | 5.333 | [3.417](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Short | 24 × 3 | 16 | 1.083 | 3.416 | 0.875 | 2.625 | 4.833 | [1.333](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Short | 24 × 3 | 15 | 0.958 | 2.375 | 0.666 | 2.083 | 5.083 | [1.416](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Short | 24 × 3 | 13 | 0.917 | 1.959 | 0.667 | 1.875 | 4.208 | [3.292](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Short | 24 × 3 | 14 | 1.083 | 3.000 | 0.791 | 2.125 | 4.625 | [1.333](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Short | 24 × 3 | 16 | 1.083 | 3.166 | 0.750 | 2.209 | 5.083 | [1.458](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Short | 24 × 3 | 16 | 1.041 | 2.833 | 0.875 | 2.375 | 4.709 | [3.083](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Short | 24 × 3 | 15 | 1.083 | 2.833 | 0.958 | 2.292 | 4.750 | [1.042](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Short | 24 × 3 | 14 | 0.959 | 2.917 | 0.666 | 2.209 | 4.083 | [0.959](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Short | 24 × 3 | 17 | 1.125 | 3.167 | 0.791 | 2.417 | 4.916 | [3.292](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Short | 24 × 3 | 13 | 0.959 | 2.917 | 0.792 | 2.000 | 4.583 | [1.250](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 3.917 | 4.542 | — | 5.042 | 15609.459 | [6.000](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 3.958 | 4.041 | — | 3.541 | 14822.666 | [2.709](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 11.292 | 10.666 | — | 11.417 | 14922.625 | [15.666](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 12.167 | 13.041 | — | 15.583 | 15350.625 | [9.167](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 14.083 | 14.291 | — | 13.708 | 15414.166 | [9.500](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 5.875 | 5.958 | — | 6.667 | 14741.333 | [5.125](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 15.791 | 13.583 | — | 18.250 | 15746.292 | [17.667](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 10.833 | 10.666 | — | 13.750 | 14313.500 | [8.083](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 184.542 | 186.750 | — | 157.125 | 16253.583 | [147.416](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 10.334 | 11.208 | — | 10.125 | 15291.083 | [7.417](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 12.709 | 12.417 | — | 13.750 | 15205.416 | [19.667](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 4.667 | 3.625 | — | 5.834 | 16643.375 | [6.084](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 14.000 | 8.917 | — | 9.667 | 19048.084 | [15.917](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 10.791 | 10.791 | — | 8.042 | 14829.209 | [5.375](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 4.750 | 5.416 | — | 8.583 | 15978.125 | [10.208](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 7.166 | 6.709 | — | 7.959 | 17952.541 | [11.708](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 1.791 | 1.958 | — | 2.583 | 14524.959 | [2.208](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 6.833 | 7.625 | — | 7.125 | 15053.417 | [8.792](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 6.583 | 7.334 | — | 6.250 | 17974.875 | [6.417](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 32.000 | 32.125 | — | 34.083 | 14862.042 | [13.750](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 3.459 | 6.334 | — | 4.208 | 16193.208 | [10.083](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 3.750 | 3.459 | — | 3.750 | 14879.625 | [3.833](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 13.166 | 12.834 | — | 14.042 | 14772.333 | [10.750](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 7.875 | 7.375 | — | 9.709 | 14862.042 | [7.959](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Middle | 4,096 × 64 | 196,116 | 104.375 | 85.834 | 5162.833 | 121.833 | 1880.375 | [60.209](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Middle | 4,096 × 64 | 202,696 | 231.000 | 179.583 | 5821.042 | 273.542 | 1862.791 | [301.667](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Middle | 4,096 × 64 | 188,815 | 321.000 | 256.083 | 4989.292 | 582.042 | 1755.417 | [206.333](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Middle | 4,096 × 64 | 200,790 | 319.125 | 249.292 | 5486.792 | 977.709 | 1748.250 | [227.375](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Middle | 4,096 × 64 | 196,851 | 288.834 | 240.625 | 5821.417 | 459.708 | 2032.250 | [261.125](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Middle | 4,096 × 64 | 191,590 | 205.542 | 176.292 | 4740.750 | 269.041 | 1719.833 | [197.000](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Middle | 4,096 × 64 | 193,115 | 342.875 | 273.459 | 5152.000 | 1706.291 | 1884.834 | [315.000](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Middle | 4,096 × 64 | 192,195 | 250.417 | 195.458 | 5108.042 | 1258.334 | 1858.125 | [209.792](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Middle | 4,096 × 64 | 200,153 | 156.000 | 129.209 | 6843.958 | 4424.792 | 2068.750 | [870.208](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Middle | 4,096 × 64 | 194,500 | 212.875 | 167.458 | 5920.625 | 280.250 | 2097.333 | [170.709](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Middle | 4,096 × 64 | 201,366 | 325.958 | 271.166 | 5486.167 | 672.208 | 1941.208 | [330.042](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Middle | 4,096 × 64 | 197,081 | 55.500 | 49.125 | 5449.167 | 113.042 | 2004.917 | [35.083](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Middle | 4,096 × 64 | 200,381 | 259.042 | 213.708 | 6390.667 | 303.458 | 2435.083 | [246.666](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Middle | 4,096 × 64 | 196,630 | 247.625 | 194.917 | 5370.042 | 404.916 | 1870.625 | [330.083](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Middle | 4,096 × 64 | 201,924 | 380.458 | 317.375 | 6167.083 | 1140.417 | 2327.917 | [349.708](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Middle | 4,096 × 64 | 203,737 | 263.042 | 211.875 | 5682.084 | 428.958 | 2464.917 | [250.750](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Middle | 4,096 × 64 | 201,458 | 129.875 | 101.083 | 5183.458 | 115.209 | 1831.166 | [61.083](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Middle | 4,096 × 64 | 197,364 | 170.333 | 134.541 | 5313.125 | 410.583 | 1853.542 | [240.667](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Middle | 4,096 × 64 | 209,062 | 339.250 | 290.500 | 6642.500 | 915.834 | 2309.666 | [286.500](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Middle | 4,096 × 64 | 194,476 | 215.625 | 166.792 | 5343.292 | 1245.042 | 1948.292 | [124.708](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Middle | 4,096 × 64 | 194,231 | 174.000 | 136.708 | 5883.792 | 201.541 | 2259.084 | [124.292](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Middle | 4,096 × 64 | 192,662 | 219.750 | 171.667 | 5189.250 | 284.791 | 1857.833 | [98.834](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Middle | 4,096 × 64 | 202,670 | 289.292 | 240.750 | 6361.292 | 735.125 | 1951.875 | [260.875](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Middle | 4,096 × 64 | 203,363 | 372.916 | 309.334 | 5542.250 | 8484.625 | 1868.833 | [246.083](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Large | 4,096 × 128 | 1,601,383 | 167.500 | 155.458 | 43658.000 | 260.875 | 2303.041 | [123.958](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Large | 4,096 × 128 | 1,573,566 | 309.584 | 297.667 | 45945.083 | 554.292 | 2249.792 | [324.792](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Large | 4,096 × 128 | 1,509,611 | 413.625 | 408.792 | 43755.292 | 1279.667 | 2357.167 | [339.125](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Large | 4,096 × 128 | 1,534,185 | 325.125 | 344.333 | 42401.125 | 1827.041 | 2142.000 | [254.500](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Large | 4,096 × 128 | 1,564,666 | 349.458 | 352.167 | 45331.333 | 954.542 | 2326.875 | [273.458](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Large | 4,096 × 128 | 1,616,054 | 315.709 | 289.709 | 46081.916 | 583.750 | 2188.833 | [347.375](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Large | 4,096 × 128 | 1,527,795 | 372.000 | 380.917 | 42357.500 | 3431.042 | 2449.542 | [495.208](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Large | 4,096 × 128 | 1,542,173 | 274.125 | 265.833 | 41646.875 | 2049.917 | 2184.959 | [226.167](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Large | 4,096 × 128 | 1,594,451 | 229.625 | 219.500 | 59553.042 | 9446.375 | 2683.750 | [269.584](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Large | 4,096 × 128 | 1,597,582 | 253.209 | 254.750 | 48679.959 | 546.625 | 2416.584 | [313.291](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Large | 4,096 × 128 | 1,570,790 | 312.917 | 315.292 | 43279.458 | 1335.042 | 2218.000 | [398.875](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Large | 4,096 × 128 | 1,578,113 | 130.125 | 106.042 | 45544.292 | 257.709 | 2419.875 | [65.250](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Large | 4,096 × 128 | 1,557,158 | 312.041 | 308.292 | 50149.125 | 621.459 | 2810.000 | [350.916](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Large | 4,096 × 128 | 1,571,089 | 279.916 | 270.000 | 42863.875 | 788.667 | 2165.583 | [357.125](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Large | 4,096 × 128 | 1,616,207 | 366.750 | 371.459 | 50778.792 | 2160.292 | 2679.833 | [403.791](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Large | 4,096 × 128 | 1,604,101 | 316.667 | 316.167 | 47533.708 | 859.792 | 3040.791 | [442.292](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Large | 4,096 × 128 | 1,619,188 | 181.250 | 181.250 | 42368.125 | 227.166 | 2235.625 | [120.875](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Large | 4,096 × 128 | 1,563,022 | 212.084 | 217.083 | 44180.625 | 834.917 | 2240.542 | [259.208](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Large | 4,096 × 128 | 1,588,794 | 357.042 | 355.084 | 51767.625 | 1785.292 | 2774.917 | [422.250](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Large | 4,096 × 128 | 1,538,664 | 291.291 | 295.750 | 41188.042 | 2890.208 | 2225.750 | [164.625](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Large | 4,096 × 128 | 1,530,783 | 187.291 | 177.333 | 45941.125 | 387.167 | 2475.875 | [179.292](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Large | 4,096 × 128 | 1,553,732 | 302.209 | 322.916 | 43244.375 | 593.417 | 2344.709 | [181.833](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Large | 4,096 × 128 | 1,608,429 | 315.958 | 315.083 | 49819.541 | 1501.083 | 2308.000 | [272.458](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Large | 4,096 × 128 | 1,605,575 | 340.417 | 337.083 | 44280.500 | 16415.500 | 2218.125 | [284.875](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Batch | 8,192 × 1,024 | 769,446,262,758,659,301 | 905.208 | 899.833 | — | — | 18832.417 | [706.333](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Batch | 8,192 × 1,024 | 764,774,652,037,314,756 | 1141.042 | 1136.584 | — | — | 19470.500 | [893.084](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Batch | 8,192 × 1,024 | 776,423,690,926,101,131 | 1290.375 | 1107.500 | — | — | 18044.375 | [821.292](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Batch | 8,192 × 1,024 | 769,046,917,597,931,464 | 1009.292 | 1033.709 | — | — | 17519.250 | [635.292](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Batch | 8,192 × 1,024 | 764,853,337,268,425,367 | 1103.750 | 1205.875 | — | — | 18791.875 | [750.125](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Batch | 8,192 × 1,024 | 777,056,128,718,016,281 | 1050.459 | 1019.542 | — | — | 17607.666 | [843.667](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Batch | 8,192 × 1,024 | 778,140,674,668,196,927 | 1088.334 | 1100.208 | — | — | 18172.833 | [1452.958](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Batch | 8,192 × 1,024 | 763,671,496,123,620,984 | 965.542 | 1044.167 | — | — | 17602.167 | [707.084](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Batch | 8,192 × 1,024 | 765,590,925,129,199,539 | 964.125 | 948.125 | — | — | 19837.000 | [884.000](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Batch | 8,192 × 1,024 | 767,387,527,145,021,856 | 1253.333 | 1121.291 | — | — | 20448.375 | [963.542](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Batch | 8,192 × 1,024 | 770,810,789,027,766,712 | 1040.625 | 1019.375 | — | — | 18348.417 | [1238.625](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Batch | 8,192 × 1,024 | 768,298,586,027,602,935 | 692.500 | 692.792 | — | — | 18911.041 | [505.958](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Batch | 8,192 × 1,024 | 778,243,842,750,513,822 | 1082.459 | 1070.542 | — | — | 21528.166 | [1300.250](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Batch | 8,192 × 1,024 | 772,369,876,255,919,166 | 1010.583 | 1003.417 | — | — | 18098.250 | [850.459](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Batch | 8,192 × 1,024 | 766,169,505,762,061,211 | 999.542 | 1082.750 | — | — | 19170.417 | [1059.167](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Batch | 8,192 × 1,024 | 774,746,604,145,009,163 | 1198.083 | 1130.458 | — | — | 22452.125 | [1632.334](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Batch | 8,192 × 1,024 | 770,869,010,972,462,039 | 1050.542 | 1009.583 | — | — | 18281.875 | [782.333](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Batch | 8,192 × 1,024 | 769,135,515,701,250,951 | 1023.375 | 1090.417 | — | — | 20196.333 | [824.416](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Batch | 8,192 × 1,024 | 765,976,029,999,817,529 | 1137.458 | 1217.583 | — | — | 21460.500 | [1512.208](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Batch | 8,192 × 1,024 | 767,655,387,075,572,356 | 962.042 | 1004.458 | — | — | 18485.500 | [615.291](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Batch | 8,192 × 1,024 | 760,320,531,078,650,565 | 841.250 | 837.917 | — | — | 18644.542 | [748.417](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Batch | 8,192 × 1,024 | 771,628,633,898,685,733 | 1085.042 | 1080.917 | — | — | 18260.125 | [684.333](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Batch | 8,192 × 1,024 | 762,485,138,631,834,575 | 1100.875 | 1118.334 | — | — | 18443.583 | [734.125](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Batch | 8,192 × 1,024 | 764,604,605,744,408,707 | 981.292 | 1099.375 | — | — | 19226.166 | [877.333](specialists/CR/README.md) |
| Reserved | [D](new/D/README.md) | Short | 24 × 3 | 14 | 1.125 | 3.208 | 0.833 | 2.250 | 5.333 | — |
| Reserved | [G](new/G/README.md) | Short | 24 × 3 | 14 | 1.000 | 2.792 | 0.667 | 1.917 | 4.458 | — |
| Reserved | [R](new/R/README.md) | Short | 24 × 3 | 16 | 1.167 | 2.625 | 0.792 | 2.167 | 4.250 | — |
| Reserved | [V](new/V/README.md) | Short | 24 × 3 | 15 | 1.083 | 2.708 | 0.875 | 2.291 | 4.625 | — |
| Reserved | [AA](new/AA/README.md) | Short | 24 × 3 | 14 | 1.291 | 3.875 | 0.916 | 2.792 | 5.416 | — |
| Reserved | [AE](new/AE/README.md) | Short | 24 × 3 | 15 | 1.084 | 3.500 | 0.667 | 2.167 | 4.584 | — |
| Reserved | [AM](new/AM/README.md) | Short | 24 × 3 | 16 | 1.334 | 2.166 | 0.791 | 2.625 | 4.584 | — |
| Reserved | [AN](new/AN/README.md) | Short | 24 × 3 | 14 | 1.042 | 2.000 | 0.709 | 1.917 | 4.458 | — |
| Reserved | [AS](new/AS/README.md) | Short | 24 × 3 | 18 | 1.167 | 3.208 | 0.917 | 2.542 | 4.625 | — |
| Reserved | [AY](new/AY/README.md) | Short | 24 × 3 | 14 | 1.125 | 2.541 | 0.833 | 2.250 | 4.875 | — |
| Reserved | [BD](new/BD/README.md) | Short | 24 × 3 | 13 | 1.042 | 2.792 | 0.791 | 2.125 | 4.834 | — |
| Reserved | [BH](new/BH/README.md) | Short | 24 × 3 | 17 | 1.083 | 2.250 | 0.750 | 2.292 | 4.584 | — |
| Reserved | [BJ](new/BJ/README.md) | Short | 24 × 3 | 15 | 1.291 | 2.958 | 0.833 | 2.500 | 4.833 | — |
| Reserved | [BO](new/BO/README.md) | Short | 24 × 3 | 15 | 0.959 | 2.250 | 0.709 | 2.042 | 3.916 | — |
| Reserved | [BP](new/BP/README.md) | Short | 24 × 3 | 17 | 0.959 | 2.709 | 0.709 | 2.500 | 4.209 | — |
| Reserved | [BQ](new/BQ/README.md) | Short | 24 × 3 | 17 | 1.166 | 2.917 | 0.833 | 2.541 | 4.833 | — |
| Reserved | [BT](new/BT/README.md) | Short | 24 × 3 | 16 | 1.000 | 3.166 | 0.583 | 2.166 | 5.250 | — |
| Reserved | [BU](new/BU/README.md) | Short | 24 × 3 | 15 | 1.042 | 2.709 | 0.833 | 2.292 | 5.167 | — |
| Reserved | [BW](new/BW/README.md) | Short | 24 × 3 | 16 | 1.000 | 2.500 | 0.709 | 2.208 | 4.250 | — |
| Reserved | [BY](new/BY/README.md) | Short | 24 × 3 | 12 | 1.042 | 2.667 | 0.958 | 1.959 | 4.750 | — |
| Reserved | [CI](new/CI/README.md) | Short | 24 × 3 | 16 | 0.875 | 3.125 | 0.708 | 2.250 | 3.875 | — |
| Reserved | [CJ](new/CJ/README.md) | Short | 24 × 3 | 17 | 1.250 | 3.208 | 0.916 | 2.458 | 5.250 | — |
| Reserved | [CO](new/CO/README.md) | Short | 24 × 3 | 15 | 1.167 | 2.291 | 0.834 | 2.334 | 5.167 | — |
| Reserved | [CR](new/CR/README.md) | Short | 24 × 3 | 18 | 1.125 | 1.917 | 0.833 | 2.500 | 4.208 | — |
| Reserved | [D](new/D/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 3.792 | 4.333 | — | 4.041 | 14946.000 | — |
| Reserved | [G](new/G/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 11.625 | 12.250 | — | 11.375 | 14687.708 | — |
| Reserved | [R](new/R/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 3.375 | 3.708 | — | 3.958 | 14664.750 | — |
| Reserved | [V](new/V/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 4.958 | 4.500 | — | 9.333 | 14890.375 | — |
| Reserved | [AA](new/AA/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 4.625 | 4.792 | — | 5.084 | 15413.625 | — |
| Reserved | [AE](new/AE/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 7.625 | 7.750 | — | 6.458 | 14752.125 | — |
| Reserved | [AM](new/AM/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 6.541 | 6.458 | — | 6.125 | 14628.708 | — |
| Reserved | [AN](new/AN/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 5.583 | 7.292 | — | 8.958 | 17409.666 | — |
| Reserved | [AS](new/AS/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 19.541 | 19.917 | — | 18.500 | 14527.500 | — |
| Reserved | [AY](new/AY/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 25.292 | 21.667 | — | 32.958 | 16624.625 | — |
| Reserved | [BD](new/BD/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 6.125 | 7.500 | — | 8.291 | 16001.458 | — |
| Reserved | [BH](new/BH/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 2.791 | 3.792 | — | 2.792 | 18178.959 | — |
| Reserved | [BJ](new/BJ/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 8.084 | 8.583 | — | 10.000 | 15123.750 | — |
| Reserved | [BO](new/BO/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 4.583 | 5.458 | — | 6.417 | 14909.708 | — |
| Reserved | [BP](new/BP/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 10.417 | 11.000 | — | 14.542 | 14494.584 | — |
| Reserved | [BQ](new/BQ/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 6.583 | 6.875 | — | 7.333 | 15447.917 | — |
| Reserved | [BT](new/BT/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 4.458 | 4.500 | — | 4.083 | 15160.834 | — |
| Reserved | [BU](new/BU/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 1.625 | 1.791 | — | 1.666 | 15097.583 | — |
| Reserved | [BW](new/BW/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 4.000 | 4.458 | — | 4.083 | 14907.791 | — |
| Reserved | [BY](new/BY/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 7.833 | 7.792 | — | 9.083 | 15624.750 | — |
| Reserved | [CI](new/CI/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 10.083 | 10.292 | — | 10.334 | 15590.583 | — |
| Reserved | [CJ](new/CJ/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 5.667 | 5.417 | — | 6.500 | 15501.084 | — |
| Reserved | [CO](new/CO/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 5.083 | 5.208 | — | 5.708 | 16651.208 | — |
| Reserved | [CR](new/CR/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 4.042 | 3.459 | — | 5.458 | 17756.000 | — |
| Reserved | [D](new/D/README.md) | Middle | 4,096 × 64 | 194,213 | 270.042 | 215.500 | 5723.084 | 278.792 | 2098.292 | — |
| Reserved | [G](new/G/README.md) | Middle | 4,096 × 64 | 194,148 | 377.917 | 308.667 | 5573.250 | 6104.250 | 1854.333 | — |
| Reserved | [R](new/R/README.md) | Middle | 4,096 × 64 | 200,464 | 219.250 | 180.750 | 5453.500 | 248.542 | 1892.708 | — |
| Reserved | [V](new/V/README.md) | Middle | 4,096 × 64 | 208,467 | 174.292 | 135.250 | 5630.917 | 208.375 | 1915.792 | — |
| Reserved | [AA](new/AA/README.md) | Middle | 4,096 × 64 | 200,170 | 235.917 | 184.416 | 5330.042 | 278.041 | 1837.208 | — |
| Reserved | [AE](new/AE/README.md) | Middle | 4,096 × 64 | 190,868 | 228.416 | 182.083 | 5747.166 | 316.375 | 1992.084 | — |
| Reserved | [AM](new/AM/README.md) | Middle | 4,096 × 64 | 194,342 | 144.041 | 117.167 | 6157.500 | 263.500 | 2145.250 | — |
| Reserved | [AN](new/AN/README.md) | Middle | 4,096 × 64 | 200,192 | 190.584 | 133.792 | 5390.959 | 215.833 | 1848.666 | — |
| Reserved | [AS](new/AS/README.md) | Middle | 4,096 × 64 | 207,572 | 394.417 | 295.125 | 5651.291 | 1780.417 | 1909.583 | — |
| Reserved | [AY](new/AY/README.md) | Middle | 4,096 × 64 | 196,696 | 355.750 | 298.958 | 5645.459 | 961.875 | 1876.292 | — |
| Reserved | [BD](new/BD/README.md) | Middle | 4,096 × 64 | 205,471 | 388.375 | 325.708 | 5790.625 | 2370.416 | 2087.584 | — |
| Reserved | [BH](new/BH/README.md) | Middle | 4,096 × 64 | 204,462 | 242.625 | 203.292 | 5561.917 | 508.167 | 2162.625 | — |
| Reserved | [BJ](new/BJ/README.md) | Middle | 4,096 × 64 | 190,415 | 337.583 | 277.500 | 5857.666 | 680.083 | 1876.583 | — |
| Reserved | [BO](new/BO/README.md) | Middle | 4,096 × 64 | 173,361 | 148.209 | 124.250 | 4768.417 | 250.792 | 1824.084 | — |
| Reserved | [BP](new/BP/README.md) | Middle | 4,096 × 64 | 198,026 | 210.417 | 166.833 | 5215.667 | 769.083 | 1705.542 | — |
| Reserved | [BQ](new/BQ/README.md) | Middle | 4,096 × 64 | 205,915 | 176.833 | 137.375 | 6375.500 | 233.584 | 1897.583 | — |
| Reserved | [BT](new/BT/README.md) | Middle | 4,096 × 64 | 202,344 | 159.167 | 125.875 | 5994.042 | 149.750 | 1986.959 | — |
| Reserved | [BU](new/BU/README.md) | Middle | 4,096 × 64 | 195,902 | 179.958 | 146.084 | 5358.416 | 505.458 | 1879.291 | — |
| Reserved | [BW](new/BW/README.md) | Middle | 4,096 × 64 | 191,605 | 172.000 | 141.625 | 6090.958 | 371.792 | 2134.583 | — |
| Reserved | [BY](new/BY/README.md) | Middle | 4,096 × 64 | 197,097 | 255.125 | 200.583 | 5215.542 | 424.959 | 1835.458 | — |
| Reserved | [CI](new/CI/README.md) | Middle | 4,096 × 64 | 195,326 | 146.750 | 105.458 | 5605.708 | 261.791 | 2071.625 | — |
| Reserved | [CJ](new/CJ/README.md) | Middle | 4,096 × 64 | 192,622 | 192.125 | 147.708 | 5177.167 | 193.708 | 1892.375 | — |
| Reserved | [CO](new/CO/README.md) | Middle | 4,096 × 64 | 198,631 | 144.083 | 117.875 | 5574.875 | 193.125 | 2040.292 | — |
| Reserved | [CR](new/CR/README.md) | Middle | 4,096 × 64 | 198,776 | 61.083 | 54.542 | 5472.917 | 168.875 | 2105.584 | — |
| Reserved | [D](new/D/README.md) | Large | 4,096 × 128 | 1,543,503 | 302.042 | 302.417 | 44208.708 | 520.458 | 2366.167 | — |
| Reserved | [G](new/G/README.md) | Large | 4,096 × 128 | 1,590,647 | 346.041 | 360.792 | 45320.083 | 10189.875 | 2228.833 | — |
| Reserved | [R](new/R/README.md) | Large | 4,096 × 128 | 1,562,965 | 270.708 | 271.417 | 44732.917 | 504.917 | 2170.875 | — |
| Reserved | [V](new/V/README.md) | Large | 4,096 × 128 | 1,620,978 | 260.708 | 231.709 | 52026.042 | 468.542 | 2531.166 | — |
| Reserved | [AA](new/AA/README.md) | Large | 4,096 × 128 | 1,572,667 | 282.000 | 283.334 | 42313.125 | 543.375 | 2180.125 | — |
| Reserved | [AE](new/AE/README.md) | Large | 4,096 × 128 | 1,570,508 | 275.041 | 288.875 | 47705.333 | 623.167 | 2363.208 | — |
| Reserved | [AM](new/AM/README.md) | Large | 4,096 × 128 | 1,581,807 | 192.500 | 185.209 | 50594.166 | 518.250 | 2537.250 | — |
| Reserved | [AN](new/AN/README.md) | Large | 4,096 × 128 | 1,570,997 | 217.541 | 212.750 | 42682.917 | 451.083 | 2197.709 | — |
| Reserved | [AS](new/AS/README.md) | Large | 4,096 × 128 | 1,576,729 | 346.875 | 348.333 | 42225.958 | 3415.292 | 2179.583 | — |
| Reserved | [AY](new/AY/README.md) | Large | 4,096 × 128 | 1,553,666 | 403.208 | 389.125 | 46861.125 | 1986.208 | 2400.375 | — |
| Reserved | [BD](new/BD/README.md) | Large | 4,096 × 128 | 1,576,853 | 342.125 | 331.083 | 47363.792 | 5074.875 | 2399.500 | — |
| Reserved | [BH](new/BH/README.md) | Large | 4,096 × 128 | 1,608,024 | 283.917 | 277.041 | 45572.667 | 1176.209 | 2613.875 | — |
| Reserved | [BJ](new/BJ/README.md) | Large | 4,096 × 128 | 1,559,007 | 380.375 | 376.875 | 51078.500 | 1459.750 | 2254.750 | — |
| Reserved | [BO](new/BO/README.md) | Large | 4,096 × 128 | 1,534,160 | 186.458 | 172.917 | 41150.750 | 468.208 | 2045.416 | — |
| Reserved | [BP](new/BP/README.md) | Large | 4,096 × 128 | 1,596,863 | 246.917 | 231.750 | 44382.750 | 1586.208 | 2208.292 | — |
| Reserved | [BQ](new/BQ/README.md) | Large | 4,096 × 128 | 1,554,901 | 271.000 | 270.042 | 50536.750 | 507.791 | 2471.333 | — |
| Reserved | [BT](new/BT/README.md) | Large | 4,096 × 128 | 1,569,848 | 235.541 | 250.208 | 48345.750 | 317.583 | 2513.833 | — |
| Reserved | [BU](new/BU/README.md) | Large | 4,096 × 128 | 1,539,869 | 228.292 | 229.667 | 42628.417 | 1150.125 | 2251.042 | — |
| Reserved | [BW](new/BW/README.md) | Large | 4,096 × 128 | 1,565,006 | 206.500 | 213.416 | 51715.959 | 748.709 | 2525.917 | — |
| Reserved | [BY](new/BY/README.md) | Large | 4,096 × 128 | 1,596,933 | 295.292 | 290.958 | 44329.292 | 884.167 | 2322.958 | — |
| Reserved | [CI](new/CI/README.md) | Large | 4,096 × 128 | 1,591,736 | 186.500 | 185.416 | 43426.917 | 640.542 | 2305.542 | — |
| Reserved | [CJ](new/CJ/README.md) | Large | 4,096 × 128 | 1,533,799 | 313.667 | 285.625 | 43712.292 | 466.542 | 2426.208 | — |
| Reserved | [CO](new/CO/README.md) | Large | 4,096 × 128 | 1,586,574 | 211.792 | 226.792 | 46934.875 | 411.333 | 2629.291 | — |
| Reserved | [CR](new/CR/README.md) | Large | 4,096 × 128 | 1,532,803 | 96.417 | 110.417 | 43036.500 | 328.166 | 2648.833 | — |
| Reserved | [D](new/D/README.md) | Batch | 8,192 × 1,024 | 762,118,788,146,275,806 | 1035.041 | 1041.500 | — | — | 18523.292 | — |
| Reserved | [G](new/G/README.md) | Batch | 8,192 × 1,024 | 767,109,757,503,080,054 | 1055.667 | 1032.459 | — | — | 18619.750 | — |
| Reserved | [R](new/R/README.md) | Batch | 8,192 × 1,024 | 765,510,960,408,884,614 | 1032.375 | 1008.958 | — | — | 17928.458 | — |
| Reserved | [V](new/V/README.md) | Batch | 8,192 × 1,024 | 774,455,415,725,498,163 | 980.541 | 928.084 | — | — | 18627.250 | — |
| Reserved | [AA](new/AA/README.md) | Batch | 8,192 × 1,024 | 764,515,831,339,713,722 | 1051.583 | 1065.542 | — | — | 18560.292 | — |
| Reserved | [AE](new/AE/README.md) | Batch | 8,192 × 1,024 | 767,088,003,612,508,310 | 1106.125 | 1079.333 | — | — | 18259.125 | — |
| Reserved | [AM](new/AM/README.md) | Batch | 8,192 × 1,024 | 764,858,454,421,628,238 | 927.667 | 834.083 | — | — | 18249.708 | — |
| Reserved | [AN](new/AN/README.md) | Batch | 8,192 × 1,024 | 764,246,487,799,857,668 | 1081.208 | 992.584 | — | — | 18165.666 | — |
| Reserved | [AS](new/AS/README.md) | Batch | 8,192 × 1,024 | 776,545,702,019,191,983 | 1028.833 | 1058.417 | — | — | 18062.625 | — |
| Reserved | [AY](new/AY/README.md) | Batch | 8,192 × 1,024 | 778,664,472,046,646,235 | 1011.834 | 1050.791 | — | — | 18427.000 | — |
| Reserved | [BD](new/BD/README.md) | Batch | 8,192 × 1,024 | 771,271,711,334,247,001 | 1079.542 | 1612.875 | — | — | 20779.208 | — |
| Reserved | [BH](new/BH/README.md) | Batch | 8,192 × 1,024 | 761,908,212,956,041,093 | 1088.375 | 1575.250 | — | — | 25746.333 | — |
| Reserved | [BJ](new/BJ/README.md) | Batch | 8,192 × 1,024 | 767,270,424,905,064,352 | 1135.208 | 1149.750 | — | — | 21386.958 | — |
| Reserved | [BO](new/BO/README.md) | Batch | 8,192 × 1,024 | 776,070,897,873,894,865 | 1008.958 | 881.042 | — | — | 18454.542 | — |
| Reserved | [BP](new/BP/README.md) | Batch | 8,192 × 1,024 | 762,121,071,810,525,807 | 879.916 | 800.250 | — | — | 17863.125 | — |
| Reserved | [BQ](new/BQ/README.md) | Batch | 8,192 × 1,024 | 769,209,028,266,187,117 | 1044.291 | 1050.250 | — | — | 18211.916 | — |
| Reserved | [BT](new/BT/README.md) | Batch | 8,192 × 1,024 | 762,229,075,722,037,373 | 1201.708 | 1159.333 | — | — | 19506.417 | — |
| Reserved | [BU](new/BU/README.md) | Batch | 8,192 × 1,024 | 766,260,994,671,138,435 | 934.250 | 978.750 | — | — | 18660.750 | — |
| Reserved | [BW](new/BW/README.md) | Batch | 8,192 × 1,024 | 769,414,121,926,540,570 | 851.625 | 877.292 | — | — | 18385.416 | — |
| Reserved | [BY](new/BY/README.md) | Batch | 8,192 × 1,024 | 772,171,118,580,134,856 | 1100.041 | 973.000 | — | — | 19823.000 | — |
| Reserved | [CI](new/CI/README.md) | Batch | 8,192 × 1,024 | 773,369,997,815,070,665 | 880.125 | 893.000 | — | — | 18822.000 | — |
| Reserved | [CJ](new/CJ/README.md) | Batch | 8,192 × 1,024 | 769,874,752,353,882,387 | 1089.042 | 1095.333 | — | — | 19208.166 | — |
| Reserved | [CO](new/CO/README.md) | Batch | 8,192 × 1,024 | 763,662,229,760,469,242 | 1067.667 | 959.958 | — | — | 21142.667 | — |
| Reserved | [CR](new/CR/README.md) | Batch | 8,192 × 1,024 | 764,267,958,408,454,416 | 650.209 | 643.000 | — | — | 20645.917 | — |

## Pass 2 medians in microseconds

Size gives states × questions. Steps gives the sum of the requested lengths. The application links explain the calculation. Specialist times link to the specialized method.

| Set | Example | Scale | Size | Steps | A | B | D | R | M | X |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Familiar | [D](applications/D/README.md) | Short | 24 × 3 | 15 | 1.167 | 3.875 | 0.875 | 2.375 | 5.708 | [2.958](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Short | 24 × 3 | 13 | 1.000 | 3.250 | 0.667 | 1.917 | 5.042 | [1.000](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Short | 24 × 3 | 16 | 0.959 | 2.708 | 0.709 | 2.083 | 4.542 | [3.584](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Short | 24 × 3 | 14 | 0.958 | 2.625 | 0.667 | 2.000 | 5.083 | [1.041](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Short | 24 × 3 | 13 | 0.959 | 3.334 | 0.709 | 2.167 | 6.000 | [1.167](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Short | 24 × 3 | 14 | 1.042 | 3.500 | 0.708 | 2.125 | 5.125 | [1.458](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Short | 24 × 3 | 13 | 0.959 | 2.750 | 0.583 | 2.083 | 5.042 | [0.959](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Short | 24 × 3 | 15 | 1.000 | 3.250 | 0.792 | 2.042 | 5.000 | [1.625](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Short | 24 × 3 | 17 | 1.042 | 2.417 | 0.792 | 2.500 | 5.375 | [1.208](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Short | 24 × 3 | 15 | 1.042 | 2.209 | 0.791 | 2.167 | 5.125 | [1.250](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Short | 24 × 3 | 15 | 0.959 | 3.000 | 0.792 | 2.250 | 5.500 | [0.791](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Short | 24 × 3 | 13 | 1.000 | 2.500 | 0.709 | 2.083 | 5.042 | [1.959](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Short | 24 × 3 | 15 | 1.042 | 2.875 | 0.750 | 2.250 | 5.041 | [1.083](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Short | 24 × 3 | 15 | 1.000 | 2.917 | 0.916 | 2.084 | 4.917 | [3.333](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Short | 24 × 3 | 16 | 1.125 | 3.208 | 0.750 | 2.792 | 6.500 | [1.209](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Short | 24 × 3 | 15 | 0.917 | 2.833 | 0.709 | 2.250 | 5.334 | [0.792](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Short | 24 × 3 | 13 | 0.916 | 2.125 | 0.584 | 1.792 | 4.667 | [3.000](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Short | 24 × 3 | 14 | 1.042 | 3.000 | 0.834 | 2.042 | 5.167 | [1.375](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Short | 24 × 3 | 16 | 1.000 | 3.042 | 0.792 | 2.250 | 5.459 | [1.375](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Short | 24 × 3 | 16 | 1.125 | 3.375 | 0.875 | 2.250 | 4.834 | [3.084](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Short | 24 × 3 | 15 | 1.041 | 2.500 | 0.791 | 2.292 | 5.958 | [1.125](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Short | 24 × 3 | 14 | 0.917 | 3.083 | 0.583 | 1.917 | 4.417 | [0.750](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Short | 24 × 3 | 17 | 1.042 | 3.291 | 0.834 | 2.167 | 5.084 | [3.250](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Short | 24 × 3 | 13 | 1.000 | 3.084 | 0.834 | 2.250 | 5.291 | [1.167](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 4.042 | 4.250 | — | 5.417 | 19277.333 | [9.208](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 3.917 | 3.750 | — | 4.000 | 17516.417 | [2.625](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 8.333 | 10.000 | — | 13.750 | 17106.500 | [17.417](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 13.750 | 9.917 | — | 20.917 | 21678.166 | [9.333](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 13.000 | 11.125 | — | 12.042 | 17018.750 | [6.500](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 4.625 | 4.208 | — | 5.417 | 16774.042 | [5.458](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 7.167 | 6.584 | — | 11.917 | 17174.792 | [12.167](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 10.333 | 10.125 | — | 18.291 | 18591.833 | [13.209](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 135.333 | 134.542 | — | 150.542 | 17768.500 | [134.500](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 12.708 | 9.666 | — | 12.750 | 19011.875 | [10.708](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 11.042 | 11.750 | — | 14.583 | 20682.959 | [29.083](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 3.250 | 6.625 | — | 9.292 | 24530.542 | [10.375](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 13.916 | 11.458 | — | 13.708 | 28101.792 | [12.208](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 8.750 | 8.917 | — | 8.708 | 17601.542 | [5.208](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 3.625 | 3.833 | — | 5.209 | 18197.958 | [8.125](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 6.167 | 5.875 | — | 9.583 | 22705.708 | [12.958](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 2.250 | 6.458 | — | 6.917 | 18587.417 | [4.250](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 5.917 | 5.833 | — | 7.291 | 18197.291 | [8.084](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 14.625 | 16.000 | — | 20.500 | 29563.292 | [22.208](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 23.667 | 23.583 | — | 38.250 | 18056.792 | [17.583](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 3.416 | 2.417 | — | 4.333 | 19011.459 | [5.709](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 3.625 | 4.083 | — | 6.167 | 19355.625 | [8.291](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 10.042 | 9.833 | — | 13.833 | 17127.583 | [7.375](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 6.875 | 7.666 | — | 10.916 | 18383.792 | [16.667](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Middle | 4,096 × 64 | 196,116 | 96.042 | 77.500 | 4055.625 | 108.084 | 2054.292 | [51.917](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Middle | 4,096 × 64 | 202,696 | 229.791 | 177.750 | 4915.792 | 247.458 | 2130.167 | [280.417](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Middle | 4,096 × 64 | 188,815 | 326.041 | 248.084 | 3748.583 | 506.208 | 1942.250 | [195.000](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Middle | 4,096 × 64 | 200,790 | 308.417 | 229.791 | 4101.917 | 837.875 | 1851.209 | [211.500](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Middle | 4,096 × 64 | 196,851 | 318.459 | 248.584 | 4628.584 | 425.333 | 2271.083 | [269.375](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Middle | 4,096 × 64 | 191,590 | 225.250 | 162.583 | 3463.875 | 250.875 | 1938.291 | [144.875](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Middle | 4,096 × 64 | 193,115 | 337.250 | 255.375 | 3781.042 | 1499.667 | 2063.250 | [295.708](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Middle | 4,096 × 64 | 192,195 | 254.416 | 198.125 | 3909.500 | 1165.000 | 2163.958 | [199.666](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Middle | 4,096 × 64 | 200,153 | 155.333 | 114.125 | 5744.375 | 4116.500 | 2159.125 | [721.125](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Middle | 4,096 × 64 | 194,500 | 218.208 | 170.125 | 4933.250 | 261.500 | 2216.000 | [123.750](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Middle | 4,096 × 64 | 201,366 | 366.583 | 283.458 | 4912.334 | 680.416 | 2129.500 | [416.000](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Middle | 4,096 × 64 | 197,081 | 62.125 | 58.250 | 4308.167 | 109.541 | 2280.541 | [29.250](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Middle | 4,096 × 64 | 200,381 | 277.459 | 207.709 | 5016.708 | 303.666 | 3189.000 | [255.250](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Middle | 4,096 × 64 | 196,630 | 244.084 | 187.375 | 3977.750 | 355.708 | 2023.750 | [301.750](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Middle | 4,096 × 64 | 201,924 | 409.584 | 317.916 | 4982.750 | 1046.625 | 2469.959 | [324.542](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Middle | 4,096 × 64 | 203,737 | 261.541 | 219.667 | 4554.167 | 435.125 | 3091.042 | [298.583](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Middle | 4,096 × 64 | 201,458 | 130.542 | 108.000 | 4276.292 | 112.209 | 2157.916 | [44.625](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Middle | 4,096 × 64 | 197,364 | 171.958 | 141.292 | 4014.375 | 367.125 | 2057.166 | [234.333](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Middle | 4,096 × 64 | 209,062 | 396.625 | 330.750 | 5958.209 | 970.708 | 3151.250 | [285.958](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Middle | 4,096 × 64 | 194,476 | 206.458 | 155.958 | 4086.833 | 1107.792 | 2134.625 | [127.709](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Middle | 4,096 × 64 | 194,231 | 141.334 | 103.542 | 4428.292 | 189.291 | 2285.417 | [100.083](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Middle | 4,096 × 64 | 192,662 | 216.541 | 165.292 | 3816.959 | 245.084 | 1901.209 | [87.500](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Middle | 4,096 × 64 | 202,670 | 292.917 | 236.792 | 5100.792 | 658.750 | 2115.959 | [250.041](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Middle | 4,096 × 64 | 203,363 | 400.667 | 316.000 | 4541.291 | 7661.292 | 2070.125 | [229.542](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Large | 4,096 × 128 | 1,601,383 | 163.416 | 174.833 | 36722.458 | 243.583 | 2654.875 | [153.166](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Large | 4,096 × 128 | 1,573,566 | 285.958 | 284.791 | 39033.583 | 496.750 | 2499.625 | [313.083](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Large | 4,096 × 128 | 1,509,611 | 378.625 | 370.375 | 33706.917 | 1086.417 | 2403.667 | [260.708](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Large | 4,096 × 128 | 1,534,185 | 308.292 | 297.333 | 31859.458 | 1564.875 | 2198.125 | [230.750](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Large | 4,096 × 128 | 1,564,666 | 384.459 | 342.917 | 38484.333 | 844.417 | 2522.375 | [270.625](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Large | 4,096 × 128 | 1,616,054 | 254.750 | 249.125 | 33461.625 | 516.583 | 2334.542 | [317.917](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Large | 4,096 × 128 | 1,527,795 | 329.542 | 316.625 | 33031.083 | 2962.625 | 2448.292 | [349.333](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Large | 4,096 × 128 | 1,542,173 | 308.916 | 302.000 | 33796.209 | 1942.042 | 2490.459 | [227.000](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Large | 4,096 × 128 | 1,594,451 | 178.708 | 175.542 | 45790.125 | 7927.542 | 2501.792 | [194.250](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Large | 4,096 × 128 | 1,597,582 | 280.666 | 302.917 | 43602.750 | 518.334 | 2932.375 | [257.250](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Large | 4,096 × 128 | 1,570,790 | 335.750 | 346.917 | 37795.541 | 1270.458 | 2540.375 | [427.334](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Large | 4,096 × 128 | 1,578,113 | 85.042 | 83.458 | 34722.542 | 226.125 | 2519.792 | [48.792](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Large | 4,096 × 128 | 1,557,158 | 311.208 | 307.084 | 39825.917 | 584.542 | 3634.625 | [367.500](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Large | 4,096 × 128 | 1,571,089 | 307.792 | 290.917 | 36506.584 | 748.292 | 2597.916 | [349.834](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Large | 4,096 × 128 | 1,616,207 | 408.791 | 396.500 | 45746.667 | 2044.167 | 2953.833 | [458.208](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Large | 4,096 × 128 | 1,604,101 | 280.666 | 307.250 | 39255.584 | 831.417 | 3741.416 | [416.916](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Large | 4,096 × 128 | 1,619,188 | 183.750 | 173.917 | 35536.791 | 217.917 | 2500.541 | [89.583](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Large | 4,096 × 128 | 1,563,022 | 215.875 | 213.875 | 38502.166 | 756.125 | 2507.000 | [267.542](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Large | 4,096 × 128 | 1,588,794 | 427.916 | 444.583 | 47219.542 | 1897.875 | 3967.250 | [482.291](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Large | 4,096 × 128 | 1,538,664 | 354.666 | 334.375 | 35818.583 | 2721.334 | 2684.667 | [195.666](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Large | 4,096 × 128 | 1,530,783 | 183.416 | 156.125 | 38179.000 | 366.833 | 2724.084 | [155.000](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Large | 4,096 × 128 | 1,553,732 | 282.959 | 276.333 | 33548.750 | 508.875 | 2520.333 | [152.000](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Large | 4,096 × 128 | 1,608,429 | 346.666 | 357.750 | 44858.917 | 1441.708 | 2682.959 | [290.167](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Large | 4,096 × 128 | 1,605,575 | 338.583 | 343.000 | 36159.500 | 14922.500 | 2454.750 | [266.708](specialists/CR/README.md) |
| Familiar | [D](applications/D/README.md) | Batch | 8,192 × 1,024 | 769,446,262,758,659,301 | 1132.166 | 1103.250 | — | — | 24525.750 | [886.042](specialists/D/README.md) |
| Familiar | [G](applications/G/README.md) | Batch | 8,192 × 1,024 | 764,774,652,037,314,756 | 1181.292 | 1173.667 | — | — | 21503.709 | [906.333](specialists/G/README.md) |
| Familiar | [R](applications/R/README.md) | Batch | 8,192 × 1,024 | 776,423,690,926,101,131 | 1088.667 | 1128.833 | — | — | 19985.084 | [785.500](specialists/R/README.md) |
| Familiar | [V](applications/V/README.md) | Batch | 8,192 × 1,024 | 769,046,917,597,931,464 | 1047.041 | 1048.417 | — | — | 20045.334 | [661.083](specialists/V/README.md) |
| Familiar | [AA](applications/AA/README.md) | Batch | 8,192 × 1,024 | 764,853,337,268,425,367 | 1123.166 | 1157.375 | — | — | 20520.000 | [754.750](specialists/AA/README.md) |
| Familiar | [AE](applications/AE/README.md) | Batch | 8,192 × 1,024 | 777,056,128,718,016,281 | 1284.250 | 1204.125 | — | — | 23340.959 | [1074.500](specialists/AE/README.md) |
| Familiar | [AM](applications/AM/README.md) | Batch | 8,192 × 1,024 | 778,140,674,668,196,927 | 1133.792 | 1126.125 | — | — | 20849.500 | [1385.500](specialists/AM/README.md) |
| Familiar | [AN](applications/AN/README.md) | Batch | 8,192 × 1,024 | 763,671,496,123,620,984 | 1176.708 | 1333.708 | — | — | 22752.459 | [894.625](specialists/AN/README.md) |
| Familiar | [AS](applications/AS/README.md) | Batch | 8,192 × 1,024 | 765,590,925,129,199,539 | 909.458 | 866.167 | — | — | 20643.500 | [800.708](specialists/AS/README.md) |
| Familiar | [AY](applications/AY/README.md) | Batch | 8,192 × 1,024 | 767,387,527,145,021,856 | 1219.667 | 1189.958 | — | — | 22814.042 | [1038.042](specialists/AY/README.md) |
| Familiar | [BD](applications/BD/README.md) | Batch | 8,192 × 1,024 | 770,810,789,027,766,712 | 1165.750 | 1172.458 | — | — | 22546.958 | [1460.750](specialists/BD/README.md) |
| Familiar | [BH](applications/BH/README.md) | Batch | 8,192 × 1,024 | 768,298,586,027,602,935 | 720.208 | 758.125 | — | — | 21272.875 | [458.625](specialists/BH/README.md) |
| Familiar | [BJ](applications/BJ/README.md) | Batch | 8,192 × 1,024 | 778,243,842,750,513,822 | 1171.916 | 1181.667 | — | — | 26396.584 | [1358.042](specialists/BJ/README.md) |
| Familiar | [BO](applications/BO/README.md) | Batch | 8,192 × 1,024 | 772,369,876,255,919,166 | 1086.166 | 1107.375 | — | — | 20808.250 | [911.750](specialists/BO/README.md) |
| Familiar | [BP](applications/BP/README.md) | Batch | 8,192 × 1,024 | 766,169,505,762,061,211 | 1171.625 | 1203.791 | — | — | 21994.000 | [1126.292](specialists/BP/README.md) |
| Familiar | [BQ](applications/BQ/README.md) | Batch | 8,192 × 1,024 | 774,746,604,145,009,163 | 1397.958 | 1260.083 | — | — | 27918.667 | [1959.708](specialists/BQ/README.md) |
| Familiar | [BT](applications/BT/README.md) | Batch | 8,192 × 1,024 | 770,869,010,972,462,039 | 1102.083 | 1069.875 | — | — | 20786.583 | [849.333](specialists/BT/README.md) |
| Familiar | [BU](applications/BU/README.md) | Batch | 8,192 × 1,024 | 769,135,515,701,250,951 | 1176.584 | 1110.292 | — | — | 23765.250 | [814.250](specialists/BU/README.md) |
| Familiar | [BW](applications/BW/README.md) | Batch | 8,192 × 1,024 | 765,976,029,999,817,529 | 1293.875 | 1316.208 | — | — | 27911.542 | [1590.959](specialists/BW/README.md) |
| Familiar | [BY](applications/BY/README.md) | Batch | 8,192 × 1,024 | 767,655,387,075,572,356 | 1035.375 | 1065.083 | — | — | 21472.333 | [681.917](specialists/BY/README.md) |
| Familiar | [CI](applications/CI/README.md) | Batch | 8,192 × 1,024 | 760,320,531,078,650,565 | 889.792 | 890.042 | — | — | 21877.875 | [841.959](specialists/CI/README.md) |
| Familiar | [CJ](applications/CJ/README.md) | Batch | 8,192 × 1,024 | 771,628,633,898,685,733 | 1154.333 | 1102.125 | — | — | 20532.417 | [694.375](specialists/CJ/README.md) |
| Familiar | [CO](applications/CO/README.md) | Batch | 8,192 × 1,024 | 762,485,138,631,834,575 | 1161.792 | 1206.958 | — | — | 20472.125 | [769.417](specialists/CO/README.md) |
| Familiar | [CR](applications/CR/README.md) | Batch | 8,192 × 1,024 | 764,604,605,744,408,707 | 1103.125 | 1163.541 | — | — | 25104.458 | [1280.042](specialists/CR/README.md) |
| Reserved | [D](new/D/README.md) | Short | 24 × 3 | 14 | 1.042 | 3.000 | 0.875 | 2.041 | 5.833 | — |
| Reserved | [G](new/G/README.md) | Short | 24 × 3 | 14 | 0.917 | 2.708 | 0.792 | 1.875 | 4.833 | — |
| Reserved | [R](new/R/README.md) | Short | 24 × 3 | 16 | 0.959 | 2.750 | 0.750 | 2.250 | 5.375 | — |
| Reserved | [V](new/V/README.md) | Short | 24 × 3 | 15 | 1.000 | 2.333 | 0.792 | 1.875 | 4.750 | — |
| Reserved | [AA](new/AA/README.md) | Short | 24 × 3 | 14 | 1.208 | 3.458 | 0.875 | 2.375 | 6.250 | — |
| Reserved | [AE](new/AE/README.md) | Short | 24 × 3 | 15 | 1.042 | 3.292 | 0.667 | 2.084 | 5.250 | — |
| Reserved | [AM](new/AM/README.md) | Short | 24 × 3 | 16 | 0.917 | 1.792 | 0.833 | 2.209 | 4.667 | — |
| Reserved | [AN](new/AN/README.md) | Short | 24 × 3 | 14 | 0.958 | 2.041 | 0.750 | 2.000 | 5.208 | — |
| Reserved | [AS](new/AS/README.md) | Short | 24 × 3 | 18 | 1.167 | 2.917 | 0.792 | 2.250 | 5.000 | — |
| Reserved | [AY](new/AY/README.md) | Short | 24 × 3 | 14 | 0.917 | 2.500 | 0.625 | 1.917 | 4.458 | — |
| Reserved | [BD](new/BD/README.md) | Short | 24 × 3 | 13 | 1.000 | 2.833 | 0.708 | 1.958 | 4.458 | — |
| Reserved | [BH](new/BH/README.md) | Short | 24 × 3 | 17 | 1.042 | 2.375 | 0.791 | 1.959 | 4.666 | — |
| Reserved | [BJ](new/BJ/README.md) | Short | 24 × 3 | 15 | 0.959 | 2.792 | 0.709 | 1.958 | 4.583 | — |
| Reserved | [BO](new/BO/README.md) | Short | 24 × 3 | 15 | 0.958 | 2.459 | 0.667 | 1.875 | 4.583 | — |
| Reserved | [BP](new/BP/README.md) | Short | 24 × 3 | 17 | 0.958 | 2.500 | 0.708 | 2.291 | 5.000 | — |
| Reserved | [BQ](new/BQ/README.md) | Short | 24 × 3 | 17 | 1.083 | 2.792 | 0.708 | 2.250 | 4.792 | — |
| Reserved | [BT](new/BT/README.md) | Short | 24 × 3 | 16 | 0.833 | 2.667 | 0.834 | 2.000 | 5.708 | — |
| Reserved | [BU](new/BU/README.md) | Short | 24 × 3 | 15 | 0.958 | 2.417 | 0.875 | 2.083 | 5.084 | — |
| Reserved | [BW](new/BW/README.md) | Short | 24 × 3 | 16 | 1.042 | 2.917 | 0.833 | 2.334 | 5.458 | — |
| Reserved | [BY](new/BY/README.md) | Short | 24 × 3 | 12 | 0.958 | 2.625 | 0.750 | 1.792 | 5.250 | — |
| Reserved | [CI](new/CI/README.md) | Short | 24 × 3 | 16 | 1.167 | 3.417 | 0.750 | 2.333 | 4.750 | — |
| Reserved | [CJ](new/CJ/README.md) | Short | 24 × 3 | 17 | 1.041 | 3.250 | 0.792 | 2.166 | 5.500 | — |
| Reserved | [CO](new/CO/README.md) | Short | 24 × 3 | 15 | 1.166 | 3.000 | 0.875 | 2.250 | 5.625 | — |
| Reserved | [CR](new/CR/README.md) | Short | 24 × 3 | 18 | 1.000 | 1.875 | 0.833 | 2.416 | 5.166 | — |
| Reserved | [D](new/D/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 7.500 | 4.792 | — | 9.833 | 20072.625 | — |
| Reserved | [G](new/G/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 9.958 | 9.834 | — | 14.250 | 19962.750 | — |
| Reserved | [R](new/R/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 3.167 | 2.959 | — | 4.083 | 17317.458 | — |
| Reserved | [V](new/V/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 3.750 | 3.625 | — | 9.459 | 18497.250 | — |
| Reserved | [AA](new/AA/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 3.000 | 3.333 | — | 4.834 | 18982.042 | — |
| Reserved | [AE](new/AE/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 6.167 | 6.792 | — | 6.708 | 17448.375 | — |
| Reserved | [AM](new/AM/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 5.416 | 5.208 | — | 6.542 | 17573.833 | — |
| Reserved | [AN](new/AN/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 2.875 | 9.792 | — | 7.833 | 20351.166 | — |
| Reserved | [AS](new/AS/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 15.125 | 20.625 | — | 23.875 | 18920.584 | — |
| Reserved | [AY](new/AY/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 13.250 | 13.583 | — | 21.500 | 17397.416 | — |
| Reserved | [BD](new/BD/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 5.250 | 7.542 | — | 7.750 | 19633.584 | — |
| Reserved | [BH](new/BH/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 9.709 | 3.042 | — | 5.917 | 29173.209 | — |
| Reserved | [BJ](new/BJ/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 9.750 | 6.500 | — | 7.709 | 18066.250 | — |
| Reserved | [BO](new/BO/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 4.625 | 3.750 | — | 8.542 | 17395.042 | — |
| Reserved | [BP](new/BP/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 7.750 | 10.291 | — | 21.750 | 18782.541 | — |
| Reserved | [BQ](new/BQ/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 4.583 | 3.959 | — | 6.292 | 17980.125 | — |
| Reserved | [BT](new/BT/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 4.250 | 5.542 | — | 5.334 | 18233.708 | — |
| Reserved | [BU](new/BU/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 1.417 | 1.875 | — | 1.750 | 17856.042 | — |
| Reserved | [BW](new/BW/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 3.375 | 3.666 | — | 3.375 | 17314.459 | — |
| Reserved | [BY](new/BY/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 7.542 | 6.333 | — | 9.209 | 18762.833 | — |
| Reserved | [CI](new/CI/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 7.375 | 7.000 | — | 8.250 | 16176.584 | — |
| Reserved | [CJ](new/CJ/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 4.292 | 4.875 | — | 6.833 | 17439.209 | — |
| Reserved | [CO](new/CO/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 4.666 | 4.667 | — | 6.917 | 19183.708 | — |
| Reserved | [CR](new/CR/README.md) | Single | 8,192 × 1 | 1,000,000,000,000,000 | 5.041 | 3.083 | — | 6.416 | 23348.250 | — |
| Reserved | [D](new/D/README.md) | Middle | 4,096 × 64 | 194,213 | 320.084 | 221.458 | 5088.083 | 273.084 | 2628.750 | — |
| Reserved | [G](new/G/README.md) | Middle | 4,096 × 64 | 194,148 | 500.333 | 426.709 | 5142.292 | 7275.292 | 2439.084 | — |
| Reserved | [R](new/R/README.md) | Middle | 4,096 × 64 | 200,464 | 211.917 | 151.375 | 4140.708 | 222.000 | 2011.250 | — |
| Reserved | [V](new/V/README.md) | Middle | 4,096 × 64 | 208,467 | 174.209 | 133.125 | 4349.333 | 185.416 | 2154.875 | — |
| Reserved | [AA](new/AA/README.md) | Middle | 4,096 × 64 | 200,170 | 257.166 | 191.833 | 4394.125 | 251.750 | 2137.042 | — |
| Reserved | [AE](new/AE/README.md) | Middle | 4,096 × 64 | 190,868 | 233.750 | 177.833 | 4560.541 | 296.958 | 2119.084 | — |
| Reserved | [AM](new/AM/README.md) | Middle | 4,096 × 64 | 194,342 | 142.292 | 106.916 | 4981.125 | 263.750 | 2309.084 | — |
| Reserved | [AN](new/AN/README.md) | Middle | 4,096 × 64 | 200,192 | 153.083 | 115.250 | 4234.583 | 194.375 | 2019.500 | — |
| Reserved | [AS](new/AS/README.md) | Middle | 4,096 × 64 | 207,572 | 339.375 | 263.667 | 4134.625 | 1519.708 | 1952.250 | — |
| Reserved | [AY](new/AY/README.md) | Middle | 4,096 × 64 | 196,696 | 359.875 | 288.791 | 4187.666 | 877.042 | 2120.917 | — |
| Reserved | [BD](new/BD/README.md) | Middle | 4,096 × 64 | 205,471 | 415.166 | 324.833 | 4525.334 | 2124.666 | 2288.542 | — |
| Reserved | [BH](new/BH/README.md) | Middle | 4,096 × 64 | 204,462 | 257.375 | 205.250 | 4878.875 | 497.041 | 2806.000 | — |
| Reserved | [BJ](new/BJ/README.md) | Middle | 4,096 × 64 | 190,415 | 324.959 | 250.042 | 4086.417 | 572.375 | 2050.875 | — |
| Reserved | [BO](new/BO/README.md) | Middle | 4,096 × 64 | 173,361 | 116.125 | 84.750 | 3286.166 | 221.833 | 1773.750 | — |
| Reserved | [BP](new/BP/README.md) | Middle | 4,096 × 64 | 198,026 | 211.500 | 154.542 | 4090.750 | 718.042 | 1871.791 | — |
| Reserved | [BQ](new/BQ/README.md) | Middle | 4,096 × 64 | 205,915 | 155.709 | 117.750 | 4060.375 | 185.417 | 2064.625 | — |
| Reserved | [BT](new/BT/README.md) | Middle | 4,096 × 64 | 202,344 | 149.250 | 112.042 | 4804.666 | 136.708 | 2204.417 | — |
| Reserved | [BU](new/BU/README.md) | Middle | 4,096 × 64 | 195,902 | 182.167 | 146.583 | 4469.333 | 487.959 | 2163.125 | — |
| Reserved | [BW](new/BW/README.md) | Middle | 4,096 × 64 | 191,605 | 155.583 | 114.375 | 4835.875 | 334.042 | 2202.083 | — |
| Reserved | [BY](new/BY/README.md) | Middle | 4,096 × 64 | 197,097 | 276.167 | 212.042 | 4276.791 | 385.625 | 2116.666 | — |
| Reserved | [CI](new/CI/README.md) | Middle | 4,096 × 64 | 195,326 | 118.542 | 92.875 | 3767.417 | 222.250 | 1879.667 | — |
| Reserved | [CJ](new/CJ/README.md) | Middle | 4,096 × 64 | 192,622 | 179.291 | 134.167 | 3782.250 | 169.458 | 2016.625 | — |
| Reserved | [CO](new/CO/README.md) | Middle | 4,096 × 64 | 198,631 | 147.041 | 114.417 | 4724.042 | 186.667 | 2257.209 | — |
| Reserved | [CR](new/CR/README.md) | Middle | 4,096 × 64 | 198,776 | 93.041 | 63.709 | 8100.833 | 315.875 | 3154.083 | — |
| Reserved | [D](new/D/README.md) | Large | 4,096 × 128 | 1,543,503 | 310.583 | 329.000 | 37199.833 | 507.625 | 2670.959 | — |
| Reserved | [G](new/G/README.md) | Large | 4,096 × 128 | 1,590,647 | 370.875 | 375.709 | 39496.209 | 9205.833 | 2416.458 | — |
| Reserved | [R](new/R/README.md) | Large | 4,096 × 128 | 1,562,965 | 289.459 | 291.875 | 38785.084 | 514.250 | 2551.917 | — |
| Reserved | [V](new/V/README.md) | Large | 4,096 × 128 | 1,620,978 | 237.250 | 230.333 | 49141.542 | 421.792 | 2624.417 | — |
| Reserved | [AA](new/AA/README.md) | Large | 4,096 × 128 | 1,572,667 | 365.208 | 332.000 | 35445.583 | 526.917 | 2677.625 | — |
| Reserved | [AE](new/AE/README.md) | Large | 4,096 × 128 | 1,570,508 | 269.333 | 276.000 | 38943.250 | 561.834 | 2594.958 | — |
| Reserved | [AM](new/AM/README.md) | Large | 4,096 × 128 | 1,581,807 | 172.250 | 155.375 | 41572.167 | 475.792 | 2761.250 | — |
| Reserved | [AN](new/AN/README.md) | Large | 4,096 × 128 | 1,570,997 | 256.084 | 228.375 | 35838.708 | 422.042 | 2617.750 | — |
| Reserved | [AS](new/AS/README.md) | Large | 4,096 × 128 | 1,576,729 | 396.041 | 386.000 | 37712.375 | 3315.875 | 2667.916 | — |
| Reserved | [AY](new/AY/README.md) | Large | 4,096 × 128 | 1,553,666 | 347.125 | 358.375 | 32902.750 | 1695.500 | 2456.542 | — |
| Reserved | [BD](new/BD/README.md) | Large | 4,096 × 128 | 1,576,853 | 360.208 | 354.750 | 43941.541 | 4870.666 | 2748.375 | — |
| Reserved | [BH](new/BH/README.md) | Large | 4,096 × 128 | 1,608,024 | 318.042 | 294.292 | 42981.166 | 1159.667 | 3699.166 | — |
| Reserved | [BJ](new/BJ/README.md) | Large | 4,096 × 128 | 1,559,007 | 328.334 | 331.875 | 35311.083 | 1213.000 | 2430.875 | — |
| Reserved | [BO](new/BO/README.md) | Large | 4,096 × 128 | 1,534,160 | 180.750 | 154.708 | 33397.042 | 472.541 | 2284.125 | — |
| Reserved | [BP](new/BP/README.md) | Large | 4,096 × 128 | 1,596,863 | 234.083 | 205.416 | 37615.417 | 1435.542 | 2374.750 | — |
| Reserved | [BQ](new/BQ/README.md) | Large | 4,096 × 128 | 1,554,901 | 276.416 | 244.875 | 34772.708 | 412.792 | 2819.709 | — |
| Reserved | [BT](new/BT/README.md) | Large | 4,096 × 128 | 1,569,848 | 226.208 | 207.667 | 38664.875 | 278.292 | 2560.583 | — |
| Reserved | [BU](new/BU/README.md) | Large | 4,096 × 128 | 1,539,869 | 250.167 | 256.000 | 35828.708 | 1094.625 | 2748.916 | — |
| Reserved | [BW](new/BW/README.md) | Large | 4,096 × 128 | 1,565,006 | 166.167 | 167.958 | 39056.417 | 628.792 | 2391.625 | — |
| Reserved | [BY](new/BY/README.md) | Large | 4,096 × 128 | 1,596,933 | 303.375 | 270.250 | 36444.000 | 800.792 | 2545.125 | — |
| Reserved | [CI](new/CI/README.md) | Large | 4,096 × 128 | 1,591,736 | 195.792 | 191.500 | 34598.958 | 621.416 | 2548.042 | — |
| Reserved | [CJ](new/CJ/README.md) | Large | 4,096 × 128 | 1,533,799 | 263.750 | 259.833 | 34601.084 | 412.333 | 2488.459 | — |
| Reserved | [CO](new/CO/README.md) | Large | 4,096 × 128 | 1,586,574 | 238.375 | 198.041 | 38776.291 | 373.583 | 2813.459 | — |
| Reserved | [CR](new/CR/README.md) | Large | 4,096 × 128 | 1,532,803 | 104.084 | 118.958 | 41167.417 | 345.917 | 3476.792 | — |
| Reserved | [D](new/D/README.md) | Batch | 8,192 × 1,024 | 762,118,788,146,275,806 | 1231.083 | 1261.042 | — | — | 22258.041 | — |
| Reserved | [G](new/G/README.md) | Batch | 8,192 × 1,024 | 767,109,757,503,080,054 | 1052.583 | 1082.083 | — | — | 21152.250 | — |
| Reserved | [R](new/R/README.md) | Batch | 8,192 × 1,024 | 765,510,960,408,884,614 | 1193.083 | 1151.792 | — | — | 21294.416 | — |
| Reserved | [V](new/V/README.md) | Batch | 8,192 × 1,024 | 774,455,415,725,498,163 | 1326.042 | 1151.000 | — | — | 22532.916 | — |
| Reserved | [AA](new/AA/README.md) | Batch | 8,192 × 1,024 | 764,515,831,339,713,722 | 1099.750 | 1112.709 | — | — | 21127.375 | — |
| Reserved | [AE](new/AE/README.md) | Batch | 8,192 × 1,024 | 767,088,003,612,508,310 | 1126.083 | 1122.208 | — | — | 20479.708 | — |
| Reserved | [AM](new/AM/README.md) | Batch | 8,192 × 1,024 | 764,858,454,421,628,238 | 973.458 | 896.917 | — | — | 20821.750 | — |
| Reserved | [AN](new/AN/README.md) | Batch | 8,192 × 1,024 | 764,246,487,799,857,668 | 1114.084 | 1098.166 | — | — | 21279.833 | — |
| Reserved | [AS](new/AS/README.md) | Batch | 8,192 × 1,024 | 776,545,702,019,191,983 | 1083.833 | 1129.167 | — | — | 20156.417 | — |
| Reserved | [AY](new/AY/README.md) | Batch | 8,192 × 1,024 | 778,664,472,046,646,235 | 1111.083 | 1145.042 | — | — | 21238.209 | — |
| Reserved | [BD](new/BD/README.md) | Batch | 8,192 × 1,024 | 771,271,711,334,247,001 | 1032.458 | 1008.334 | — | — | 22452.625 | — |
| Reserved | [BH](new/BH/README.md) | Batch | 8,192 × 1,024 | 761,908,212,956,041,093 | 945.958 | 896.583 | — | — | 27030.292 | — |
| Reserved | [BJ](new/BJ/README.md) | Batch | 8,192 × 1,024 | 767,270,424,905,064,352 | 1133.750 | 1173.542 | — | — | 21768.292 | — |
| Reserved | [BO](new/BO/README.md) | Batch | 8,192 × 1,024 | 776,070,897,873,894,865 | 946.208 | 882.792 | — | — | 19426.958 | — |
| Reserved | [BP](new/BP/README.md) | Batch | 8,192 × 1,024 | 762,121,071,810,525,807 | 904.083 | 794.709 | — | — | 20329.625 | — |
| Reserved | [BQ](new/BQ/README.md) | Batch | 8,192 × 1,024 | 769,209,028,266,187,117 | 1104.417 | 1117.833 | — | — | 21427.666 | — |
| Reserved | [BT](new/BT/README.md) | Batch | 8,192 × 1,024 | 762,229,075,722,037,373 | 1245.958 | 1186.916 | — | — | 21529.833 | — |
| Reserved | [BU](new/BU/README.md) | Batch | 8,192 × 1,024 | 766,260,994,671,138,435 | 984.500 | 1031.250 | — | — | 21239.791 | — |
| Reserved | [BW](new/BW/README.md) | Batch | 8,192 × 1,024 | 769,414,121,926,540,570 | 971.292 | 1042.583 | — | — | 22901.792 | — |
| Reserved | [BY](new/BY/README.md) | Batch | 8,192 × 1,024 | 772,171,118,580,134,856 | 1079.792 | 1072.916 | — | — | 22368.458 | — |
| Reserved | [CI](new/CI/README.md) | Batch | 8,192 × 1,024 | 773,369,997,815,070,665 | 953.875 | 976.167 | — | — | 20515.417 | — |
| Reserved | [CJ](new/CJ/README.md) | Batch | 8,192 × 1,024 | 769,874,752,353,882,387 | 1133.083 | 1129.042 | — | — | 21099.583 | — |
| Reserved | [CO](new/CO/README.md) | Batch | 8,192 × 1,024 | 763,662,229,760,469,242 | 1026.250 | 952.917 | — | — | 22149.625 | — |
| Reserved | [CR](new/CR/README.md) | Batch | 8,192 × 1,024 | 764,267,958,408,454,416 | 835.792 | 866.292 | — | — | 28566.208 | — |
