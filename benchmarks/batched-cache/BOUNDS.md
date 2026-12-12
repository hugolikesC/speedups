# Are the observed call counts optimal?

[Full proof](A/README.md). Direct, ordinary LRU, the minimum with
compulsory admission and the minimum with batch scratch all start cold.
Every boundary retains the exact ordinary LRU state. Each total sums both
seeds, and every single workload and seed is also listed. Each compulsory
bound is certified by positions that overload the available slots.

Split counts batches where the two minima differ. Width is the largest
overlap of live reuse intervals plus the current request for that batch,
computed from its incoming cache. It diagnoses whether compulsory service
can attain the batch-scratch count at the given K. Peak counts distinct
IDs in the union of the incoming cache and requests. It describes scratch
space in reusable answers and excludes caller-owned lists. For totals,
both Width and Peak are maxima.

Each recording is checked against these bounds. The [source pattern](N/equality.json)
retains only first-occurrence numbers to allow offline replay without Git.

| Stage | K | Seed | Case | Lists | Direct | LRU | Compulsory | Scratch | Split | Width | Peak |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| apps | 16 | Both | All | 1196 | 36465 | 26612 | 25472 | 25461 | 11 | 17 | 89 |
| apps | 16 | 131047 | g-receipts | 60 | 916 | 569 | 505 | 505 | 0 | 9 | 29 |
| apps | 16 | 131047 | g-restock | 32 | 945 | 945 | 945 | 945 | 0 | 1 | 46 |
| apps | 16 | 131047 | i-highlights | 30 | 558 | 187 | 83 | 77 | 6 | 17 | 27 |
| apps | 16 | 131047 | i-pages | 45 | 1525 | 596 | 558 | 558 | 0 | 7 | 39 |
| apps | 16 | 131047 | j-billing | 72 | 2268 | 1346 | 1000 | 1000 | 0 | 15 | 34 |
| apps | 16 | 131047 | j-parcels | 50 | 2025 | 1970 | 1932 | 1932 | 0 | 4 | 72 |
| apps | 16 | 131047 | k-catalog-swatch | 28 | 501 | 126 | 123 | 123 | 0 | 12 | 30 |
| apps | 16 | 131047 | k-click-duration | 64 | 1647 | 1643 | 1640 | 1640 | 0 | 3 | 46 |
| apps | 16 | 131047 | l-visit-labels | 42 | 1274 | 402 | 402 | 402 | 0 | 9 | 26 |
| apps | 16 | 131047 | l-index-ruler | 71 | 2974 | 2974 | 2971 | 2971 | 0 | 2 | 89 |
| apps | 16 | 131047 | m-transfer-windows | 54 | 1692 | 672 | 646 | 646 | 0 | 13 | 39 |
| apps | 16 | 131047 | m-parcel-sort | 49 | 2004 | 1892 | 1889 | 1889 | 0 | 3 | 73 |
| apps | 16 | 700823 | g-receipts | 60 | 918 | 591 | 522 | 522 | 0 | 7 | 29 |
| apps | 16 | 700823 | g-restock | 32 | 945 | 945 | 945 | 945 | 0 | 1 | 46 |
| apps | 16 | 700823 | i-highlights | 30 | 558 | 179 | 79 | 74 | 5 | 17 | 24 |
| apps | 16 | 700823 | i-pages | 45 | 1523 | 604 | 562 | 562 | 0 | 7 | 38 |
| apps | 16 | 700823 | j-billing | 72 | 1980 | 1166 | 942 | 942 | 0 | 13 | 37 |
| apps | 16 | 700823 | j-parcels | 50 | 1982 | 1929 | 1894 | 1894 | 0 | 4 | 72 |
| apps | 16 | 700823 | k-catalog-swatch | 27 | 490 | 133 | 130 | 130 | 0 | 13 | 30 |
| apps | 16 | 700823 | k-click-duration | 65 | 1708 | 1703 | 1700 | 1700 | 0 | 3 | 46 |
| apps | 16 | 700823 | l-visit-labels | 42 | 1312 | 396 | 396 | 396 | 0 | 9 | 26 |
| apps | 16 | 700823 | l-index-ruler | 73 | 3048 | 3048 | 3048 | 3048 | 0 | 1 | 89 |
| apps | 16 | 700823 | m-transfer-windows | 54 | 1645 | 669 | 643 | 643 | 0 | 12 | 37 |
| apps | 16 | 700823 | m-parcel-sort | 49 | 2027 | 1927 | 1917 | 1917 | 0 | 4 | 73 |
| apps | 64 | Both | All | 1196 | 36465 | 23000 | 22688 | 22688 | 0 | 24 | 137 |
| apps | 64 | 131047 | g-receipts | 60 | 916 | 275 | 270 | 270 | 0 | 14 | 72 |
| apps | 64 | 131047 | g-restock | 32 | 945 | 943 | 942 | 942 | 0 | 3 | 94 |
| apps | 64 | 131047 | i-highlights | 30 | 558 | 40 | 40 | 40 | 0 | 20 | 40 |
| apps | 64 | 131047 | i-pages | 45 | 1525 | 541 | 541 | 541 | 0 | 7 | 87 |
| apps | 64 | 131047 | j-billing | 72 | 2268 | 412 | 313 | 313 | 0 | 24 | 70 |
| apps | 64 | 131047 | j-parcels | 50 | 2025 | 1886 | 1869 | 1869 | 0 | 5 | 118 |
| apps | 64 | 131047 | k-catalog-swatch | 28 | 501 | 121 | 121 | 121 | 0 | 12 | 77 |
| apps | 64 | 131047 | k-click-duration | 64 | 1647 | 1620 | 1616 | 1616 | 0 | 7 | 94 |
| apps | 64 | 131047 | l-visit-labels | 42 | 1274 | 270 | 208 | 208 | 0 | 9 | 70 |
| apps | 64 | 131047 | l-index-ruler | 71 | 2974 | 2923 | 2913 | 2913 | 0 | 11 | 137 |
| apps | 64 | 131047 | m-transfer-windows | 54 | 1692 | 643 | 643 | 643 | 0 | 15 | 85 |
| apps | 64 | 131047 | m-parcel-sort | 49 | 2004 | 1871 | 1865 | 1865 | 0 | 8 | 121 |
| apps | 64 | 700823 | g-receipts | 60 | 918 | 276 | 271 | 271 | 0 | 12 | 72 |
| apps | 64 | 700823 | g-restock | 32 | 945 | 943 | 942 | 942 | 0 | 3 | 94 |
| apps | 64 | 700823 | i-highlights | 30 | 558 | 45 | 45 | 45 | 0 | 19 | 45 |
| apps | 64 | 700823 | i-pages | 45 | 1523 | 543 | 543 | 543 | 0 | 7 | 84 |
| apps | 64 | 700823 | j-billing | 72 | 1980 | 238 | 238 | 238 | 0 | 23 | 73 |
| apps | 64 | 700823 | j-parcels | 50 | 1982 | 1860 | 1846 | 1846 | 0 | 5 | 118 |
| apps | 64 | 700823 | k-catalog-swatch | 27 | 490 | 127 | 127 | 127 | 0 | 13 | 78 |
| apps | 64 | 700823 | k-click-duration | 65 | 1708 | 1680 | 1678 | 1678 | 0 | 6 | 94 |
| apps | 64 | 700823 | l-visit-labels | 42 | 1312 | 246 | 186 | 186 | 0 | 9 | 70 |
| apps | 64 | 700823 | l-index-ruler | 73 | 3048 | 2964 | 2945 | 2945 | 0 | 16 | 137 |
| apps | 64 | 700823 | m-transfer-windows | 54 | 1645 | 643 | 643 | 643 | 0 | 12 | 85 |
| apps | 64 | 700823 | m-parcel-sort | 49 | 2027 | 1890 | 1883 | 1883 | 0 | 9 | 121 |
| source | 16 | Both | All | 56 | 2296 | 2102 | 1704 | 1688 | 16 | 17 | 74 |
| source | 16 | 131047 | n-review-lines | 10 | 383 | 306 | 290 | 290 | 0 | 7 | 63 |
| source | 16 | 131047 | n-guide-crc | 18 | 765 | 745 | 562 | 554 | 8 | 17 | 74 |
| source | 16 | 700823 | n-review-lines | 10 | 383 | 306 | 290 | 290 | 0 | 7 | 63 |
| source | 16 | 700823 | n-guide-crc | 18 | 765 | 745 | 562 | 554 | 8 | 17 | 74 |
| source | 64 | Both | All | 56 | 2296 | 1228 | 846 | 846 | 0 | 64 | 110 |
| source | 64 | 131047 | n-review-lines | 10 | 383 | 271 | 263 | 263 | 0 | 11 | 110 |
| source | 64 | 131047 | n-guide-crc | 18 | 765 | 343 | 160 | 160 | 0 | 64 | 97 |
| source | 64 | 700823 | n-review-lines | 10 | 383 | 271 | 263 | 263 | 0 | 11 | 110 |
| source | 64 | 700823 | n-guide-crc | 18 | 765 | 343 | 160 | 160 | 0 | 64 | 97 |

[Measurements](RESULTS.md) · [Methods and assumptions](README.md)
