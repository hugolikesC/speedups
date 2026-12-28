# Checking local Markdown targets

Total milliseconds include a fresh checker and its synchronous release. Inventory receives decoded targets. Pages adds discovery, reading, extraction and decoding. The two stages are separate tasks. The comparison excludes the other checks in the repository verifier.

Tree | Files | Dirs | Pages | Markdown bytes | Links | Distinct keys | Found
---|---:|---:|---:|---:|---:|---:|---:
early | 646 | 59 | 134 | 876623 | 706 | 579 | 706
middle | 2674 | 451 | 718 | 3905957 | 3862 | 2429 | 3862
late | 5619 | 1281 | 1725 | 8616608 | 5610 | 3749 | 5610
sparse | 1025 | 66 | 1 | 61 | 2 | 2 | 2
hot | 2 | 1 | 2 | 91988 | 2048 | 1 | 2048
missing | 1 | 34 | 1 | 39604 | 1024 | 1024 | 0

Ratios above one favor Index. Best uses the fastest control median in each row. History sums use a single control across the three historical trees. The fastest control may differ across trees, so strict wins against the best per tree are also counted. Comparisons use unrounded medians.

## CPython 3.13.18 on Darwin arm64

Temporary root depth and byte length pairs were (8, 76).

### Inventory

Tree | Normal | Memo | Prefix | Index | Normal/Index | Best | Best/Index
---|---:|---:|---:|---:|---:|---|---:
early | 45.98327 | 45.20346 | 9.08994 | 6.99402 | 6.575 | Prefix | 1.300
middle | 155.98300 | 113.10748 | 28.12844 | 23.98544 | 6.503 | Prefix | 1.173
late | 214.67254 | 163.47702 | 38.60360 | 35.01306 | 6.131 | Prefix | 1.103
sparse | 0.06794 | 0.07815 | 0.03802 | 0.04950 | 1.372 | Prefix | 0.768
hot | 60.47044 | 6.60498 | 7.16117 | 7.98035 | 7.577 | Memo | 0.828
missing | 43.58515 | 46.02348 | 7.61354 | 30.98652 | 1.407 | Prefix | 0.246
History sum | 416.63881 | 321.78796 | 75.82198 | 65.99252 | 6.313 | Prefix | 1.149

Index beat every control on 3/3 historical trees.

### Pages

Tree | Normal | Memo | Prefix | Index | Normal/Index | Best | Best/Index
---|---:|---:|---:|---:|---:|---|---:
early | 76.59846 | 52.11340 | 32.45835 | 35.82908 | 2.138 | Prefix | 0.906
middle | 263.99490 | 211.86806 | 119.69504 | 128.82985 | 2.049 | Prefix | 0.929
late | 536.20752 | 543.20815 | 297.56550 | 340.83892 | 1.573 | Prefix | 0.873
sparse | 0.27277 | 0.27250 | 0.23021 | 0.24704 | 1.104 | Prefix | 0.932
hot | 68.10296 | 8.31431 | 8.04423 | 9.11375 | 7.473 | Prefix | 0.883
missing | 65.22504 | 49.66663 | 7.38900 | 33.82506 | 1.928 | Prefix | 0.218
History sum | 876.80088 | 807.18960 | 449.71890 | 505.49785 | 1.735 | Prefix | 0.890

Index beat every control on 0/3 historical trees.

## CPython 3.15.3 on Darwin arm64

Temporary root depth and byte length pairs were (8, 76).

### Inventory

Tree | Normal | Memo | Prefix | Index | Normal/Index | Best | Best/Index
---|---:|---:|---:|---:|---:|---|---:
early | 24.04500 | 23.43654 | 5.33758 | 5.15058 | 4.668 | Prefix | 1.036
middle | 159.96298 | 134.11042 | 27.87833 | 26.85194 | 5.957 | Prefix | 1.038
late | 216.31846 | 167.82108 | 40.07908 | 34.75379 | 6.224 | Prefix | 1.153
sparse | 0.06169 | 0.06858 | 0.03354 | 0.04381 | 1.408 | Prefix | 0.766
hot | 48.89923 | 5.80335 | 5.90840 | 6.60433 | 7.404 | Memo | 0.879
missing | 30.72575 | 34.37346 | 5.79550 | 20.45517 | 1.502 | Prefix | 0.283
History sum | 400.32644 | 325.36804 | 73.29500 | 66.75631 | 5.997 | Prefix | 1.098

Index beat every control on 3/3 historical trees.

### Pages

Tree | Normal | Memo | Prefix | Index | Normal/Index | Best | Best/Index
---|---:|---:|---:|---:|---:|---|---:
early | 51.13788 | 43.77219 | 28.67892 | 28.09752 | 1.820 | Prefix | 1.021
middle | 353.70315 | 232.94994 | 175.85017 | 165.96265 | 2.131 | Prefix | 1.060
late | 481.90558 | 580.02467 | 391.79381 | 399.25775 | 1.207 | Prefix | 0.981
sparse | 0.27948 | 0.30433 | 0.26763 | 0.27125 | 1.030 | Prefix | 0.987
hot | 53.37390 | 7.37517 | 7.62785 | 8.40152 | 6.353 | Memo | 0.878
missing | 31.99304 | 32.72140 | 5.25912 | 19.38929 | 1.650 | Prefix | 0.271
History sum | 886.74660 | 856.74679 | 596.32290 | 593.31792 | 1.495 | Prefix | 1.005

Index beat every control on 2/3 historical trees.

Page and directory caches may already be warm. Absolute root depth, local filesystem, interpreter and the shape of future projects can change the results. The three snapshots share one history. The small synthetic cases show specific trade-offs and have no weight in the history sums.
