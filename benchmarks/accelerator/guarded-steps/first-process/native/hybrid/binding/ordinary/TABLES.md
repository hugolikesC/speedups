# Ordinary loop timings

From [all observations](measurements) under the [fixed plan](PLAN.md). Each observation comes from a new Python process. The three internal intervals are import and loading, first computation, and their sum before taking a median. The outer clock includes the rest of the command. Times are means of per-job medians in milliseconds.

CPython 3.15.3, Darwin 27.3, arm64.

- libstepfast.dylib `7e18c079dc518ec2624cdd30e40bbc41480f2ce358f733110a771c049a9626f0`
- stepfast_native.abi3.so `e208ec97d24c73c4cacd0100c41373eb4b03c75296edf503ac4b6c40971a1734`
- bytecode `6613ab272526cd109ca01c7dc97204038c2d3fc3c0d74aa4193a075f28b458ee`

## Average elapsed time

| Ticks | Pass | Method | Outer ms | Import ms | Call ms | First use ms |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 8 | 1 | plain | 34.692521 | — | 0.004889 | 0.004889 |
| 8 | 1 | expert | 34.125431 | — | 0.084660 | 0.084660 |
| 8 | 1 | source | 37.804177 | 4.612688 | 0.296649 | 4.916879 |
| 8 | 1 | installed | 35.228389 | 1.814167 | 0.426375 | 2.240486 |
| 8 | 1 | best | 33.692364 | — | 0.004670 | 0.004670 |
| 8 | 2 | plain | 33.698951 | — | 0.004941 | 0.004941 |
| 8 | 2 | expert | 33.479604 | — | 0.093549 | 0.093549 |
| 8 | 2 | source | 38.135316 | 4.692976 | 0.298740 | 4.996188 |
| 8 | 2 | installed | 35.343295 | 1.825743 | 0.435031 | 2.274104 |
| 8 | 2 | best | 32.866767 | — | 0.004701 | 0.004701 |
| 1,000,000 | 1 | plain | 158.612170 | — | 115.782014 | 115.782014 |
| 1,000,000 | 1 | expert | 126.837403 | — | 83.678365 | 83.678365 |
| 1,000,000 | 1 | source | 57.031045 | 4.639674 | 6.094639 | 10.751198 |
| 1,000,000 | 1 | installed | 53.073959 | 1.902604 | 6.361746 | 8.279368 |
| 1,000,000 | 1 | best | 124.034851 | — | 81.913295 | 81.913295 |
| 1,000,000 | 2 | plain | 165.629722 | — | 121.559580 | 121.559580 |
| 1,000,000 | 2 | expert | 127.537785 | — | 84.568840 | 84.568840 |
| 1,000,000 | 2 | source | 55.541430 | 4.922302 | 4.981166 | 9.877598 |
| 1,000,000 | 2 | installed | 50.887913 | 1.960719 | 5.300497 | 7.263941 |
| 1,000,000 | 2 | best | 126.910774 | — | 83.729781 | 83.729781 |

Best takes the faster Python control for each job and clock. Both control functions are ready at the start of their inner clocks.

## Ratios

Each row divides the total for the left method by the total on the right. Above one favors the right. Each count requires the same file to clear the threshold on both passes. Worst is the largest right-side time divided by the comparison time for a single file and pass.

| Ticks | Comparison | Pass 1 | Pass 2 | Wins 1 | Wins 2 | Both | Both >1.25× | Both >5× | Both >10× | Worst |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 8 | Command plain / source | 0.91769 | 0.88367 | 1 | 0 | 0 | 0 | 0 | 0 | g1 pass 2 1.22543× |
| 8 | Command best / source | 0.89123 | 0.86185 | 0 | 0 | 0 | 0 | 0 | 0 | g8 pass 2 1.33062× |
| 8 | Command best / installed | 0.95640 | 0.92993 | 1 | 0 | 0 | 0 | 0 | 0 | g2 pass 2 1.22093× |
| 8 | Command source / installed | 1.07312 | 1.07900 | 11 | 10 | 9 | 0 | 0 | 0 | g2 pass 2 1.09714× |
| 8 | First use plain / source | 0.00099 | 0.00099 | 0 | 0 | 0 | 0 | 0 | 0 | g1 pass 1 2145.34× |
| 8 | First use best / source | 0.00095 | 0.00094 | 0 | 0 | 0 | 0 | 0 | 0 | g3 pass 1 3542.8× |
| 8 | First use best / installed | 0.00208 | 0.00207 | 0 | 0 | 0 | 0 | 0 | 0 | g3 pass 1 1653.28× |
| 8 | First use source / installed | 2.19456 | 2.19699 | 12 | 12 | 12 | 12 | 0 | 0 | g2 pass 2 0.507196× |
| 8 | After import plain / source | 0.01648 | 0.01654 | 0 | 0 | 0 | 0 | 0 | 0 | g10 pass 2 129.836× |
| 8 | After import best / source | 0.01574 | 0.01574 | 0 | 0 | 0 | 0 | 0 | 0 | g3 pass 1 175.89× |
| 1,000,000 | Command plain / source | 2.78115 | 2.98209 | 12 | 12 | 12 | 12 | 0 | 0 | g12 pass 1 0.7533× |
| 1,000,000 | Command best / source | 2.17487 | 2.28497 | 5 | 5 | 5 | 5 | 0 | 0 | g12 pass 1 1.44804× |
| 1,000,000 | Command best / installed | 2.33702 | 2.49393 | 5 | 8 | 5 | 5 | 0 | 0 | g5 pass 1 1.27414× |
| 1,000,000 | Command source / installed | 1.07456 | 1.09145 | 11 | 11 | 10 | 1 | 0 | 0 | g7 pass 1 1.12996× |
| 1,000,000 | First use plain / source | 10.76922 | 12.30659 | 12 | 12 | 12 | 12 | 11 | 6 | g12 pass 1 0.358472× |
| 1,000,000 | First use best / source | 7.61899 | 8.47674 | 5 | 5 | 5 | 5 | 5 | 5 | g3 pass 1 5231.15× |
| 1,000,000 | First use best / installed | 9.89367 | 11.52677 | 5 | 5 | 5 | 5 | 5 | 5 | g3 pass 1 3714.97× |
| 1,000,000 | First use source / installed | 1.29855 | 1.35981 | 12 | 12 | 12 | 7 | 0 | 0 | g7 pass 1 0.896974× |
| 1,000,000 | After import plain / source | 18.99735 | 24.40384 | 12 | 12 | 12 | 12 | 11 | 10 | g12 pass 1 0.222129× |
| 1,000,000 | After import best / source | 13.44022 | 16.80927 | 5 | 6 | 5 | 5 | 5 | 5 | g3 pass 1 2515.36× |

## Every file at one million iterations

Counts show how many iterations were skipped by polynomial proofs or exact cycles. The four timing ratios are the worse of the two passes for the source translator.

| File | Skipped 1 | Skipped 2 | Command vs plain | Command vs better | First use vs better | After import vs better |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [g1](applications/g1.py) | 12,137 | 12,165 | 1.81698 | 0.851927 | 0.000331433 | 0.000957532 |
| [g2](applications/g2.py) | 0 | 0 | 3.55282 | 3.20321 | 10.4568 | 14.5698 |
| [g3](applications/g3.py) | 0 | 999,926 | 1.67 | 0.768001 | 0.000191162 | 0.000397558 |
| [g4](applications/g4.py) | 999,840 | 999,840 | 2.59335 | 0.719518 | 0.000374687 | 0.00488251 |
| [g5](applications/g5.py) | 784 | 1,372 | 1.99508 | 0.714209 | 0.000585634 | 0.000899497 |
| [g6](applications/g6.py) | 0 | 0 | 3.37126 | 3.37126 | 14.4569 | 24.2702 |
| [g7](applications/g7.py) | 0 | 0 | 3.68232 | 3.68232 | 11.4685 | 14.9681 |
| [g8](applications/g8.py) | 12,696 | 15,096 | 1.93826 | 0.836761 | 0.000463678 | 0.00122338 |
| [g9](applications/g9.py) | 0 | 0 | 4.06591 | 4.06591 | 17.8696 | 28.2945 |
| [g10](applications/g10.py) | 999,654 | 999,645 | 1.64964 | 0.901135 | 0.000439731 | 0.00586343 |
| [g11](applications/g11.py) | 0 | 0 | 3.47871 | 3.38561 | 20.4159 | 45.8249 |
| [g12](applications/g12.py) | 1,422 | 999,197 | 1.32749 | 0.690587 | 0.0857435 | 0.138373 |
