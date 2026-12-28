# Complete local Markdown link checks

Each pass includes a fresh resolver and regex compilation, traversal, page sorting, UTF-8 reads, extraction, percent decoding, target checks and ordered results. All methods must reproduce every page and link in order, including repeated occurrences.

| Tree | Files | Pages | Markdown bytes | Links | Distinct | Found |
| --- | --- | --- | --- | --- | --- | --- |
| early | 646 | 134 | 876623 | 706 | 579 | 706 |
| middle | 2674 | 718 | 3905957 | 3862 | 2429 | 3862 |
| late | 5619 | 1725 | 8616608 | 5610 | 3749 | 5610 |

Times are medians over eight balanced rounds after a separate first pass. The sum adds the three tree medians. Ratios above one favor the denominator. Wins, ties and losses use exact doubled medians. Names shown for equal fastest times follow method order.

## CPython 3.13.18 on Darwin arm64

### Complete passes in milliseconds

| Tree | Normal/Original | Normal/Guarded | Memo/Original | Memo/Guarded | Prefix/Original | Prefix/Guarded | Index/Original | Index/Guarded |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| early | 44.4300 | 36.8620 | 46.6993 | 31.7963 | 23.6930 | 15.2665 | 23.0118 | 14.5710 |
| middle | 266.2526 | 205.1148 | 198.2942 | 165.5769 | 117.7928 | 89.3801 | 122.4998 | 76.2461 |
| late | 498.7049 | 370.2494 | 389.1765 | 321.4609 | 285.4598 | 195.4784 | 255.6883 | 181.8797 |
| Sum | 809.3875 | 612.2261 | 634.1701 | 518.8340 | 426.9457 | 300.1250 | 401.2000 | 272.6968 |

### Original divided by Guarded, holding the resolver fixed

| Resolver | early | middle | late | Sum ratio | Guarded W/T/L |
| --- | --- | --- | --- | --- | --- |
| Normal | 1.2053 | 1.2981 | 1.3469 | 1.3220 | 3/0/0 |
| Memo | 1.4687 | 1.1976 | 1.2106 | 1.2223 | 3/0/0 |
| Prefix | 1.5520 | 1.3179 | 1.4603 | 1.4226 | 3/0/0 |
| Index | 1.5793 | 1.6066 | 1.4058 | 1.4712 | 3/0/0 |

### Comparison with the combined Index/Guarded pass

All ratios below divide the indicated control by Index/Guarded on the same tree. Best Original selects the fastest resolver with the old expression. In the sum row each name uses one configuration across all trees.

| Tree | Fastest of eight | Best Original | Best Original × | Normal/Original × | Normal/Guarded × |
| --- | --- | --- | --- | --- | --- |
| early | Index/Guarded | Index | 1.5793 | 3.0492 | 2.5298 |
| middle | Index/Guarded | Prefix | 1.5449 | 3.4920 | 2.6902 |
| late | Index/Guarded | Index | 1.4058 | 2.7419 | 2.0357 |
| Sum | Index/Guarded | Index | 1.4712 | 2.9681 | 2.2451 |

Temporary root depth and byte length · early 8/76, middle 8/76, late 8/76.

## CPython 3.15.3 on Darwin arm64

### Complete passes in milliseconds

| Tree | Normal/Original | Normal/Guarded | Memo/Original | Memo/Guarded | Prefix/Original | Prefix/Guarded | Index/Original | Index/Guarded |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| early | 56.4682 | 42.8244 | 43.8029 | 45.4929 | 25.6395 | 20.2544 | 33.0460 | 19.5510 |
| middle | 229.9230 | 202.9511 | 199.7497 | 154.6751 | 115.8147 | 80.5500 | 126.0182 | 80.0278 |
| late | 1054.9799 | 812.7669 | 898.2546 | 858.5607 | 721.8029 | 442.6378 | 699.2141 | 499.4386 |
| Sum | 1341.3712 | 1058.5423 | 1141.8071 | 1058.7287 | 863.2572 | 543.4422 | 858.2783 | 599.0174 |

### Original divided by Guarded, holding the resolver fixed

| Resolver | early | middle | late | Sum ratio | Guarded W/T/L |
| --- | --- | --- | --- | --- | --- |
| Normal | 1.3186 | 1.1329 | 1.2980 | 1.2672 | 3/0/0 |
| Memo | 0.9629 | 1.2914 | 1.0462 | 1.0785 | 2/0/1 |
| Prefix | 1.2659 | 1.4378 | 1.6307 | 1.5885 | 3/0/0 |
| Index | 1.6902 | 1.5747 | 1.4000 | 1.4328 | 3/0/0 |

### Comparison with the combined Index/Guarded pass

All ratios below divide the indicated control by Index/Guarded on the same tree. Best Original selects the fastest resolver with the old expression. In the sum row each name uses one configuration across all trees.

| Tree | Fastest of eight | Best Original | Best Original × | Normal/Original × | Normal/Guarded × |
| --- | --- | --- | --- | --- | --- |
| early | Index/Guarded | Prefix | 1.3114 | 2.8882 | 2.1904 |
| middle | Index/Guarded | Prefix | 1.4472 | 2.8730 | 2.5360 |
| late | Prefix/Guarded | Index | 1.4000 | 2.1123 | 1.6274 |
| Sum | Prefix/Guarded | Index | 1.4328 | 2.2393 | 1.7671 |

Temporary root depth and byte length · early 8/76, middle 8/76, late 8/76.

The three trees share a public project history. OS and directory caches can be warm, and path depth and interpreter builds can affect performance. The regex implements a specific extractor. This job excludes repository checks unrelated to local links. Read the [plan](PLAN.md) and [verification instructions](README.md).
