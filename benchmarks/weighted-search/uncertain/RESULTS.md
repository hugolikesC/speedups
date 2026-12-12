# Search guarantees with uncertain file costs

Natural is path order. Best is the cheapest of the eight supplied orders for each
query at the same realized costs. The old order uses exact byte sizes in planning.
The robust order uses both endpoints. Each has a separate worst factor against
Natural and against Best, evaluated across the specified box. Smaller is better.
The last two columns replay 32 known queries at the **low** endpoint only.
Those sums use bytes. They are descriptive and play no role in the optimization.

| High cost | Natural cap | Old / natural | Old / best | Robust / natural | Robust / best | Critical jobs | Old bytes | Robust bytes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| p | none | 6.09753 | 6.38018 | 6.09753 | 6.38018 | 90 | 24,500,089 | 24,500,089 |
| p | 11/10 | 1.09140 | 20.97657 | 1.09999 | 20.97657 | 24 | 22,639,562 | 22,386,182 |
| p | 2 | 1.98925 | 7.54007 | 1.99982 | 7.54007 | 75 | 23,914,197 | 24,335,666 |
| 2p | none | 11.19507 | 11.76037 | 11.19507 | 11.76037 | 90 | 24,500,089 | 24,500,089 |
| 2p | 11/10 | 1.18280 (over cap) | 40.95315 | 1.09998 | 54.00571 | 155 | 22,639,562 | 22,509,688 |
| 2p | 2 | 2.97851 (over cap) | 14.08014 | 1.99917 | 17.43171 | 32 | 23,914,197 | 23,686,068 |
| p + 256 | none | 6.35402 | 6.69592 | 6.35402 | 6.64329 | 89 | 24,500,089 | 24,508,658 |
| p + 256 | 11/10 | 1.19593 (over cap) | 23.53102 | 1.09999 | 44.80769 | 5 | 22,639,562 | 22,561,243 |
| p + 256 | 2 | 2.07114 (over cap) | 8.37830 | 1.99952 | 8.21967 | 76 | 23,914,197 | 24,387,532 |
| p + 4096 | none | 21.17327 | 26.80521 | 14.06693 | 16.49399 | 18 | 24,500,089 | 24,764,775 |
| p + 4096 | 11/10 | 3.47446 (over cap) | 61.84772 | 1.09991 | 1126.11194 | 19 | 22,639,562 | 23,385,248 |
| p + 4096 | 2 | 9.34455 (over cap) | 34.09024 | 1.99979 | 113.45673 | 6 | 23,914,197 | 24,197,398 |
| p + 32768 | none | 146.08099 | 200.95184 | 80.48812 | 92.41662 | 16 | 24,500,089 | 24,943,426 |
| p + 32768 | 11/10 | 20.50733 (over cap) | 347.94577 | 1.09994 | 27397.63636 | 47 | 22,639,562 | 23,444,769 |
| p + 32768 | 2 | 66.12079 (over cap) | 233.11497 | 1.99988 | 4458.90909 | 9 | 23,914,197 | 23,310,107 |

## When the same unknown affects every file

Here every row is scored on the line segment between the two cost vectors.
Box plan reuses the order from the first table, now facing only shared uncertainty.
Shared optimizes for exactly that smaller set. Each factor includes every query,
even though the final column counts only the 32 recorded queries at low cost.

| High cost | Natural cap | Old / natural | Old / best | Box plan / best | Shared / natural | Shared / best | Critical jobs | Shared bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| p | none | 6.09753 | 6.38018 | 6.38018 | 6.09753 | 6.38018 | 90 | 24,500,089 |
| p | 11/10 | 1.09140 | 20.97657 | 20.97657 | 1.09999 | 20.97657 | 24 | 22,386,182 |
| p | 2 | 1.98925 | 7.54007 | 7.54007 | 1.99982 | 7.54007 | 75 | 24,335,666 |
| 2p | none | 6.09753 | 6.38018 | 6.38018 | 6.09753 | 6.38018 | 90 | 24,500,089 |
| 2p | 11/10 | 1.09140 | 20.97657 | 27.50285 | 1.09999 | 20.97657 | 24 | 22,386,182 |
| 2p | 2 | 1.98925 | 7.54007 | 9.21586 | 1.99982 | 7.54007 | 75 | 24,335,666 |
| p + 256 | none | 6.09753 | 6.54508 | 6.49052 | 6.09753 | 6.49052 | 84 | 24,543,690 |
| p + 256 | 11/10 | 1.18492 (over cap) | 21.27880 | 42.34615 | 1.09998 | 42.34615 | 5 | 22,514,341 |
| p + 256 | 2 | 2.02811 (over cap) | 8.04500 | 8.00725 | 1.99903 | 7.86172 | 29 | 24,376,227 |
| p + 4096 | none | 12.13875 | 13.17335 | 10.53410 | 8.21496 | 9.35952 | 17 | 24,891,501 |
| p + 4096 | 11/10 | 2.36628 (over cap) | 30.49009 | 606.47015 | 1.09992 | 328.67910 | 11 | 23,210,519 |
| p + 4096 | 2 | 5.60748 (over cap) | 16.91291 | 54.37981 | 1.99952 | 25.27885 | 4 | 24,501,534 |
| p + 32768 | none | 20.37329 | 30.79843 | 27.23728 | 12.79701 | 13.99939 | 30 | 25,067,666 |
| p + 32768 | 11/10 | 3.60490 (over cap) | 68.21290 | 4559.33333 | 1.09994 | 754.75962 | 28 | 23,501,880 |
| p + 32768 | 2 | 9.69586 (over cap) | 34.18821 | 487.03030 | 1.99916 | 42.62716 | 9 | 24,335,037 |
