# Charge one per computation and one per field read

Each frame uses a 16-slot cache. The formulas below use known charges from a
separate direct pass. Planning time and the cost of discovering charges are
excluded. These are offline comparisons of a work model.

One always takes an available one-step saving. Pairs picks the best mix
of these steps. Panel minimizes calls in the current list. Exact minimizes
the charge while preserving each LRU hit and the final LRU state.
Gap counts frames where the exact charge is lower than Panel's.

| Suite | Seed | Stream | Frames | LRU | One | Pairs | Panel | Exact | Panel calls | Exact calls | Gap |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Initial | Both | All | 1290 | 532157 | 529178 | 528910 | 448150 | 447403 | 71055 | 71055 | 170 |
| Retest | Both | All | 1017 | 289987 | 289909 | 289909 | 242493 | 241811 | 37833 | 37833 | 102 |
| Initial | 399989 | f-catalog-links | 80 | 31995 | 31981 | 31981 | 26288 | 26268 | 3296 | 3296 | 20 |
| Initial | 399989 | f-pickup-badges | 108 | 29835 | 29835 | 29835 | 25061 | 25061 | 7163 | 7163 | 0 |
| Initial | 771217 | f-catalog-links | 80 | 31946 | 31925 | 31925 | 26272 | 26250 | 3294 | 3294 | 22 |
| Initial | 771217 | f-pickup-badges | 108 | 29650 | 29650 | 29650 | 25203 | 25183 | 7107 | 7107 | 9 |
| Initial | 399989 | g-latency | 36 | 5780 | 5780 | 5780 | 3669 | 3582 | 860 | 860 | 29 |
| Initial | 399989 | g-signs | 36 | 16046 | 16046 | 16046 | 15990 | 15990 | 2864 | 2864 | 0 |
| Initial | 771217 | g-latency | 36 | 5551 | 5551 | 5551 | 3655 | 3598 | 831 | 831 | 20 |
| Initial | 771217 | g-signs | 36 | 15370 | 15370 | 15370 | 15232 | 15232 | 2830 | 2830 | 0 |
| Initial | 399989 | h-diversions | 52 | 52163 | 52121 | 52121 | 39422 | 39330 | 1937 | 1937 | 7 |
| Initial | 399989 | h-connections | 40 | 21058 | 21058 | 21058 | 19111 | 19101 | 3488 | 3488 | 9 |
| Initial | 771217 | h-diversions | 52 | 52198 | 52156 | 52156 | 39290 | 39205 | 1932 | 1932 | 5 |
| Initial | 771217 | h-connections | 40 | 21166 | 21166 | 21166 | 19084 | 19084 | 3480 | 3480 | 0 |
| Initial | 399989 | j-cartons | 64 | 42285 | 42271 | 42271 | 38194 | 38061 | 6765 | 6765 | 20 |
| Initial | 399989 | j-tray-yield | 48 | 10525 | 9001 | 8777 | 2448 | 2426 | 206 | 206 | 3 |
| Initial | 771217 | j-cartons | 64 | 42881 | 42881 | 42881 | 39009 | 38816 | 6763 | 6763 | 24 |
| Initial | 771217 | j-tray-yield | 48 | 9704 | 8426 | 8382 | 2499 | 2493 | 207 | 207 | 2 |
| Initial | 399989 | o-includes | 57 | 989 | 989 | 989 | 989 | 989 | 96 | 96 | 0 |
| Initial | 399989 | o-catalog | 50 | 19820 | 19820 | 19820 | 18340 | 18340 | 3742 | 3742 | 0 |
| Initial | 771217 | o-includes | 57 | 1141 | 1141 | 1141 | 1141 | 1141 | 112 | 112 | 0 |
| Initial | 771217 | o-catalog | 50 | 19820 | 19820 | 19820 | 18295 | 18295 | 3733 | 3733 | 0 |
| Initial | 399989 | p-stock | 26 | 26193 | 26176 | 26176 | 24710 | 24710 | 3296 | 3296 | 0 |
| Initial | 399989 | p-booking | 48 | 9694 | 9680 | 9680 | 9575 | 9575 | 1877 | 1877 | 0 |
| Initial | 771217 | p-stock | 26 | 26734 | 26731 | 26731 | 25215 | 25215 | 3305 | 3305 | 0 |
| Initial | 771217 | p-booking | 48 | 9613 | 9603 | 9603 | 9458 | 9458 | 1871 | 1871 | 0 |
| Retest | 451719 | c-retention | 46 | 9208 | 9198 | 9198 | 6210 | 6158 | 980 | 980 | 12 |
| Retest | 451719 | c-build-gates | 92 | 36334 | 36319 | 36319 | 34465 | 34463 | 7915 | 7915 | 1 |
| Retest | 894631 | c-retention | 46 | 9209 | 9209 | 9209 | 6188 | 6123 | 978 | 978 | 15 |
| Retest | 894631 | c-build-gates | 106 | 43834 | 43834 | 43834 | 41189 | 41187 | 9312 | 9312 | 1 |
| Retest | 451719 | d-cost-allocation | 25 | 8478 | 8478 | 8478 | 5619 | 5529 | 699 | 699 | 15 |
| Retest | 451719 | d-order-prices | 66 | 15043 | 15031 | 15031 | 14283 | 14283 | 844 | 844 | 0 |
| Retest | 894631 | d-cost-allocation | 25 | 8478 | 8478 | 8478 | 5619 | 5529 | 699 | 699 | 15 |
| Retest | 894631 | d-order-prices | 66 | 16566 | 16555 | 16555 | 15772 | 15772 | 851 | 851 | 0 |
| Retest | 451719 | k-meter-peak | 28 | 8872 | 8872 | 8872 | 4608 | 4608 | 344 | 344 | 0 |
| Retest | 451719 | k-scan-age | 51 | 10274 | 10274 | 10274 | 9098 | 9095 | 1626 | 1626 | 2 |
| Retest | 894631 | k-meter-peak | 28 | 8872 | 8872 | 8872 | 4621 | 4621 | 345 | 345 | 0 |
| Retest | 894631 | k-scan-age | 46 | 9680 | 9680 | 9680 | 8878 | 8877 | 1521 | 1521 | 1 |
| Retest | 451719 | l-mask-preview | 29 | 3892 | 3892 | 3892 | 2666 | 2666 | 591 | 591 | 0 |
| Retest | 451719 | l-icon-atlas | 20 | 10369 | 10347 | 10347 | 10057 | 10051 | 539 | 539 | 1 |
| Retest | 894631 | l-mask-preview | 29 | 3913 | 3913 | 3913 | 2693 | 2693 | 592 | 592 | 0 |
| Retest | 894631 | l-icon-atlas | 20 | 10391 | 10383 | 10383 | 10079 | 10063 | 539 | 539 | 1 |
| Retest | 451719 | m-guide-index | 19 | 226 | 226 | 226 | 226 | 226 | 58 | 58 | 0 |
| Retest | 451719 | m-departure-display | 48 | 17238 | 17238 | 17238 | 14684 | 14684 | 1964 | 1964 | 0 |
| Retest | 894631 | m-guide-index | 19 | 218 | 218 | 218 | 218 | 218 | 56 | 56 | 0 |
| Retest | 894631 | m-departure-display | 48 | 17174 | 17174 | 17174 | 14722 | 14722 | 1975 | 1975 | 0 |
| Retest | 451719 | r-seminar-rooms | 36 | 12193 | 12193 | 12193 | 7496 | 7226 | 778 | 778 | 21 |
| Retest | 451719 | r-adviser-slots | 44 | 8448 | 8448 | 8448 | 7640 | 7640 | 1910 | 1910 | 0 |
| Retest | 894631 | r-seminar-rooms | 36 | 12629 | 12629 | 12629 | 7694 | 7609 | 775 | 775 | 17 |
| Retest | 894631 | r-adviser-slots | 44 | 8448 | 8448 | 8448 | 7768 | 7768 | 1942 | 1942 | 0 |

[Solver and assumptions](README.md) · [Paired time measurements](../clocks/README.md)
