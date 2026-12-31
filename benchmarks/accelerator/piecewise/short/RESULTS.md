# Short integer totals with the tree already available

[Method](README.md) · [First pass](measurements/short-1.jsonl) · [Second pass](measurements/short-2.jsonl)

The first pass on typed applications selected [CJ](python/CJ/README.md) by the sum of job medians. On the other family the 0.28.0 kernel took 1.398× and 1.336× as long as this single choice. Against a direct tree interpreter the kernel took 0.806× and 0.795× as long. Results for applications originating in source text start after reading and validating the expression. The application families were already public. They are a transfer test on different inputs, not an unseen corpus.

All 62,400 calls returned the expected integer. Each pass has 240 jobs with 26 methods per job and five shuffled blocks. CPython 3.13 and 3.15 ran on one Apple Silicon Mac. The second pass reversed both orders. No new default was selected from these times. The caller has already provided a valid tree. This test excludes startup, imports, validation, parsing, data generation and answer checks.

## One method or a different choice for each length?

The length-specific choice also uses only the first pass on typed applications. Every ratio divides the sum of original kernel medians by the sum of candidate medians on the same jobs. A ratio greater than one favors the candidate. Each row covers 24 problems.

| Pass | Family | Length | Choice | Method | Ratio | Wins | Ties | Losses | Low | High |
| ---: | --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | typed | 1 | Overall | CJ | 1.125× | 23 | 0 | 1 | 0.931× | 1.345× |
| 1 | typed | 1 | By length | AY | 1.152× | 23 | 0 | 1 | 0.965× | 1.772× |
| 1 | typed | 1 | Literal | Loop | 0.879× | 1 | 0 | 23 | 0.736× | 1.020× |
| 1 | typed | 2 | Overall | CJ | 1.596× | 20 | 0 | 4 | 0.811× | 2.645× |
| 1 | typed | 2 | By length | D | 2.051× | 24 | 0 | 0 | 1.173× | 3.013× |
| 1 | typed | 2 | Literal | Loop | 1.679× | 19 | 0 | 5 | 0.743× | 2.800× |
| 1 | typed | 4 | Overall | CJ | 1.530× | 19 | 0 | 5 | 0.603× | 2.451× |
| 1 | typed | 4 | By length | AM | 1.565× | 20 | 0 | 4 | 0.811× | 2.111× |
| 1 | typed | 4 | Literal | Loop | 1.283× | 17 | 0 | 7 | 0.558× | 1.885× |
| 1 | typed | 8 | Overall | CJ | 1.404× | 16 | 0 | 8 | 0.738× | 2.165× |
| 1 | typed | 8 | By length | R | 1.407× | 16 | 1 | 7 | 0.710× | 2.153× |
| 1 | typed | 8 | Literal | Loop | 0.823× | 6 | 0 | 18 | 0.318× | 1.396× |
| 1 | typed | 16 | Overall | CJ | 1.119× | 16 | 1 | 7 | 0.651× | 1.579× |
| 1 | typed | 16 | By length | R | 1.165× | 17 | 0 | 7 | 0.650× | 1.639× |
| 1 | typed | 16 | Literal | Loop | 0.484× | 0 | 0 | 24 | 0.197× | 0.802× |
| 1 | text | 1 | Overall | CJ | 1.128× | 22 | 2 | 0 | 1.000× | 1.500× |
| 1 | text | 1 | By length | AY | 1.111× | 20 | 0 | 4 | 0.929× | 1.500× |
| 1 | text | 1 | Literal | Loop | 0.882× | 0 | 1 | 23 | 0.666× | 1.000× |
| 1 | text | 2 | Overall | CJ | 1.724× | 23 | 0 | 1 | 0.833× | 7.362× |
| 1 | text | 2 | By length | D | 2.299× | 24 | 0 | 0 | 1.092× | 9.351× |
| 1 | text | 2 | Literal | Loop | 1.825× | 20 | 0 | 4 | 0.896× | 5.426× |
| 1 | text | 4 | Overall | CJ | 1.651× | 23 | 1 | 0 | 1.000× | 2.640× |
| 1 | text | 4 | By length | AM | 1.511× | 19 | 2 | 3 | 0.910× | 2.216× |
| 1 | text | 4 | Literal | Loop | 1.333× | 17 | 0 | 7 | 0.564× | 2.493× |
| 1 | text | 8 | Overall | CJ | 1.460× | 21 | 0 | 3 | 0.762× | 2.179× |
| 1 | text | 8 | By length | R | 1.404× | 19 | 0 | 5 | 0.669× | 2.150× |
| 1 | text | 8 | Literal | Loop | 0.839× | 8 | 0 | 16 | 0.355× | 1.404× |
| 1 | text | 16 | Overall | CJ | 1.130× | 15 | 0 | 9 | 0.640× | 1.758× |
| 1 | text | 16 | By length | R | 1.136× | 15 | 0 | 9 | 0.627× | 1.739× |
| 1 | text | 16 | Literal | Loop | 0.477× | 0 | 0 | 24 | 0.246× | 0.820× |
| 2 | typed | 1 | Overall | CJ | 1.059× | 19 | 2 | 3 | 0.900× | 1.336× |
| 2 | typed | 1 | By length | AY | 1.105× | 18 | 4 | 2 | 0.912× | 1.712× |
| 2 | typed | 1 | Literal | Loop | 0.830× | 0 | 0 | 24 | 0.616× | 0.954× |
| 2 | typed | 2 | Overall | CJ | 1.521× | 20 | 1 | 3 | 0.762× | 2.690× |
| 2 | typed | 2 | By length | D | 2.010× | 24 | 0 | 0 | 1.159× | 3.039× |
| 2 | typed | 2 | Literal | Loop | 1.685× | 19 | 0 | 5 | 0.773× | 2.721× |
| 2 | typed | 4 | Overall | CJ | 1.439× | 17 | 0 | 7 | 0.619× | 2.390× |
| 2 | typed | 4 | By length | AM | 1.588× | 19 | 0 | 5 | 0.788× | 2.242× |
| 2 | typed | 4 | Literal | Loop | 1.264× | 18 | 0 | 6 | 0.500× | 1.947× |
| 2 | typed | 8 | Overall | CJ | 1.332× | 16 | 0 | 8 | 0.694× | 2.086× |
| 2 | typed | 8 | By length | R | 1.377× | 16 | 0 | 8 | 0.745× | 2.086× |
| 2 | typed | 8 | Literal | Loop | 0.820× | 7 | 0 | 17 | 0.288× | 1.410× |
| 2 | typed | 16 | Overall | CJ | 1.067× | 15 | 0 | 9 | 0.590× | 1.696× |
| 2 | typed | 16 | By length | R | 1.147× | 17 | 0 | 7 | 0.608× | 1.572× |
| 2 | typed | 16 | Literal | Loop | 0.493× | 0 | 0 | 24 | 0.167× | 0.839× |
| 2 | text | 1 | Overall | CJ | 1.065× | 17 | 4 | 3 | 0.704× | 1.803× |
| 2 | text | 1 | By length | AY | 1.107× | 16 | 4 | 4 | 0.841× | 1.803× |
| 2 | text | 1 | Literal | Loop | 0.825× | 0 | 0 | 24 | 0.666× | 0.951× |
| 2 | text | 2 | Overall | CJ | 1.625× | 21 | 0 | 3 | 0.778× | 7.085× |
| 2 | text | 2 | By length | D | 2.180× | 23 | 0 | 1 | 0.989× | 8.369× |
| 2 | text | 2 | Literal | Loop | 1.775× | 20 | 0 | 4 | 0.872× | 4.840× |
| 2 | text | 4 | Overall | CJ | 1.576× | 24 | 0 | 0 | 1.044× | 2.532× |
| 2 | text | 4 | By length | AM | 1.590× | 22 | 0 | 2 | 0.947× | 2.344× |
| 2 | text | 4 | Literal | Loop | 1.322× | 17 | 0 | 7 | 0.517× | 2.308× |
| 2 | text | 8 | Overall | CJ | 1.405× | 16 | 0 | 8 | 0.821× | 2.320× |
| 2 | text | 8 | By length | R | 1.389× | 16 | 1 | 7 | 0.709× | 2.283× |
| 2 | text | 8 | Literal | Loop | 0.829× | 9 | 0 | 15 | 0.353× | 1.457× |
| 2 | text | 16 | Overall | CJ | 1.078× | 13 | 0 | 11 | 0.667× | 1.810× |
| 2 | text | 16 | By length | R | 1.123× | 15 | 0 | 9 | 0.679× | 1.877× |
| 2 | text | 16 | Literal | Loop | 0.468× | 0 | 0 | 24 | 0.258× | 0.822× |

## Total microseconds across 120 jobs per family

| Method | Typed first | Typed second | Text first | Text second |
| --- | ---: | ---: | ---: | ---: |
| [CJ](python/CJ/README.md) | 507.874 | 472.341 | 513.294 | 470.876 |
| [R](python/R/README.md) | 512.331 | 460.748 | 533.212 | 474.666 |
| [CI](python/CI/README.md) | 529.091 | 466.340 | 534.839 | 466.043 |
| [BJ](python/BJ/README.md) | 547.710 | 501.996 | 550.831 | 499.007 |
| [AA](python/AA/README.md) | 550.040 | 486.202 | 595.753 | 529.126 |
| [AY](python/AY/README.md) | 574.119 | 510.007 | 628.667 | 549.995 |
| [BY](python/BY/README.md) | 575.045 | 528.632 | 578.626 | 529.335 |
| [BD](python/BD/README.md) | 589.374 | 557.416 | 652.916 | 619.215 |
| [AM](python/AM/README.md) | 592.294 | 496.660 | 657.212 | 541.245 |
| [V](python/V/README.md) | 595.623 | 553.503 | 602.909 | 555.251 |
| [BO](python/BO/README.md) | 609.088 | 570.332 | 654.166 | 608.417 |
| [BW](python/BW/README.md) | 613.749 | 544.172 | 696.837 | 609.128 |
| [AS](python/AS/README.md) | 630.964 | 577.878 | 656.795 | 596.920 |
| [BU](python/BU/README.md) | 649.956 | 595.585 | 665.964 | 609.376 |
| [CO](python/CO/README.md) | 657.296 | 590.329 | 682.363 | 609.164 |
| [G](python/G/README.md) | 696.419 | 635.660 | 736.838 | 664.255 |
| [CR](python/CR/README.md) | 697.544 | 594.998 | 742.085 | 636.757 |
| [BQ](python/BQ/README.md) | 703.541 | 667.870 | 752.131 | 717.333 |
| [BP](python/BP/README.md) | 710.379 | 665.672 | 735.044 | 676.243 |
| [BT](python/BT/README.md) | 720.338 | 648.708 | 724.965 | 646.621 |
| [AE](python/AE/README.md) | 720.663 | 687.124 | 754.630 | 726.501 |
| [D](python/D/README.md) | 723.959 | 639.296 | 757.173 | 659.793 |
| [AN](python/AN/README.md) | 728.459 | 648.081 | 765.335 | 677.583 |
| [BH](python/BH/README.md) | 756.464 | 660.789 | 769.457 | 676.332 |
| Loop | 852.540 | 750.499 | 889.748 | 791.332 |
| Kernel | 681.582 | 602.384 | 717.575 | 629.255 |
