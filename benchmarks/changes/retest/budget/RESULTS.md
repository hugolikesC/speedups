# TrackedMap calls at bounded capacity

Each count is a number of evaluator calls. Lower is better. **Bound** is the offline minimum with compulsory admission and eager invalidation. **Bypass** allows a miss to skip admission. All methods start cold for every stream and seed.

**Matched** counts observations where TrackedMap equals the compulsory bound. **Captured** is its share of the savings possible at that budget, using totals across the 24 observations in each suite. All IDs gives each observation one slot per distinct requested ID.

## Initial applications

12 streams, seeds 399989 and 771217, 84,946 request positions.

| Entries | TrackedMap | Bound | Excess | Bypass | Matched | Captured |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 84,938 | 84,938 | 0 | 83,203 | 24/24 | 100.0% |
| 4 | 84,042 | 79,926 | 4,116 | 78,869 | 0/24 | 18.0% |
| 8 | 83,968 | 75,612 | 8,356 | 74,883 | 0/24 | 10.5% |
| 16 | 82,057 | 67,923 | 14,134 | 67,405 | 2/24 | 17.0% |
| 17 | 81,399 | 67,094 | 14,305 | 66,582 | 2/24 | 19.9% |
| 18 | 80,485 | 66,266 | 14,219 | 65,766 | 4/24 | 23.9% |
| 24 | 80,188 | 61,808 | 18,380 | 61,359 | 4/24 | 20.6% |
| 32 | 79,918 | 56,007 | 23,911 | 55,626 | 4/24 | 17.4% |
| 64 | 68,236 | 41,363 | 26,873 | 41,249 | 12/24 | 38.3% |
| 128 | 38,529 | 37,207 | 1,322 | 37,207 | 22/24 | 97.2% |
| 256 | 37,207 | 37,207 | 0 | 37,207 | 24/24 | 100.0% |
| All IDs | 37,207 | 37,207 | 0 | 37,207 | 24/24 | 100.0% |

## Retest applications

12 streams, seeds 451719 and 894631, 44,820 request positions.

| Entries | TrackedMap | Bound | Excess | Bypass | Matched | Captured |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 44,818 | 44,818 | 0 | 44,125 | 24/24 | 100.0% |
| 4 | 44,799 | 42,704 | 2,095 | 42,198 | 0/24 | 1.0% |
| 8 | 44,768 | 40,190 | 4,578 | 39,757 | 0/24 | 1.1% |
| 16 | 44,267 | 35,676 | 8,591 | 35,376 | 2/24 | 6.0% |
| 17 | 44,242 | 35,162 | 9,080 | 34,876 | 2/24 | 6.0% |
| 18 | 44,224 | 34,659 | 9,565 | 34,396 | 2/24 | 5.9% |
| 24 | 43,005 | 31,983 | 11,022 | 31,819 | 4/24 | 14.1% |
| 32 | 41,517 | 29,096 | 12,421 | 29,001 | 8/24 | 21.0% |
| 64 | 30,202 | 25,621 | 4,581 | 25,600 | 20/24 | 76.1% |
| 128 | 26,674 | 24,744 | 1,930 | 24,744 | 22/24 | 90.4% |
| 256 | 24,744 | 24,744 | 0 | 24,744 | 24/24 | 100.0% |
| All IDs | 24,744 | 24,744 | 0 | 24,744 | 24/24 | 100.0% |

## Four capacity curves

Each cell gives **TrackedMap calls / compulsory bound** at the first seed of the relevant suite. The trays and meter chart illustrate large gaps at 16 entries. Both the walks and guide fit at that capacity.

| Entries | j-tray-yield | o-includes | k-meter-peak | m-guide-index |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 864 / 864 | 912 / 912 | 672 / 672 | 266 / 266 |
| 4 | 864 / 720 | 912 / 737 | 672 / 587 | 266 / 209 |
| 8 | 864 / 533 | 912 / 505 | 672 / 478 | 266 / 135 |
| 16 | 844 / 193 | 96 / 96 | 672 / 264 | 58 / 58 |
| 17 | 539 / 156 | 96 / 96 | 672 / 239 | 58 / 58 |
| 18 | 119 / 119 | 96 / 96 | 672 / 214 | 58 / 58 |
| 24 | 119 / 119 | 96 / 96 | 156 / 156 | 58 / 58 |
| 32 | 119 / 119 | 96 / 96 | 156 / 156 | 58 / 58 |
| 64 | 119 / 119 | 96 / 96 | 156 / 156 | 58 / 58 |
| 128 | 119 / 119 | 96 / 96 | 156 / 156 | 58 / 58 |
| 256 | 119 / 119 | 96 / 96 | 156 / 156 | 58 / 58 |
| All IDs | 119 / 119 | 96 / 96 | 156 / 156 | 58 / 58 |

## Each observation at 16 entries

Positions count all requests, including duplicates. IDs count distinct requests. The ratio divides TrackedMap calls by the compulsory bound.

| Stream | Seed | IDs | Positions | TrackedMap | Bound | Bypass | Ratio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| f-catalog-links | 399989 | 1,968 | 4,160 | 4,016 | 3,269 | 3,255 | 1.229 |
| f-catalog-links | 771217 | 1,968 | 4,160 | 4,009 | 3,265 | 3,255 | 1.228 |
| f-pickup-badges | 399989 | 80 | 8,820 | 8,502 | 6,927 | 6,834 | 1.227 |
| f-pickup-badges | 771217 | 80 | 8,820 | 8,502 | 6,927 | 6,834 | 1.227 |
| g-latency | 399989 | 36 | 1,368 | 1,368 | 769 | 758 | 1.779 |
| g-latency | 771217 | 36 | 1,368 | 1,300 | 770 | 756 | 1.688 |
| g-signs | 399989 | 80 | 2,880 | 2,880 | 2,722 | 2,722 | 1.058 |
| g-signs | 771217 | 80 | 2,880 | 2,880 | 2,690 | 2,690 | 1.071 |
| h-connections | 399989 | 96 | 3,840 | 3,840 | 3,276 | 3,254 | 1.172 |
| h-connections | 771217 | 96 | 3,840 | 3,840 | 3,295 | 3,273 | 1.165 |
| h-diversions | 399989 | 50 | 2,601 | 2,573 | 1,870 | 1,861 | 1.376 |
| h-diversions | 771217 | 50 | 2,601 | 2,574 | 1,869 | 1,860 | 1.377 |
| j-cartons | 399989 | 120 | 7,500 | 7,458 | 6,436 | 6,381 | 1.159 |
| j-cartons | 771217 | 120 | 7,500 | 7,448 | 6,447 | 6,391 | 1.155 |
| j-tray-yield | 399989 | 18 | 864 | 844 | 193 | 193 | 4.373 |
| j-tray-yield | 771217 | 18 | 864 | 844 | 193 | 192 | 4.373 |
| o-catalog | 399989 | 96 | 4,072 | 4,062 | 3,454 | 3,416 | 1.176 |
| o-catalog | 771217 | 96 | 4,072 | 4,062 | 3,454 | 3,416 | 1.176 |
| o-includes | 399989 | 16 | 912 | 96 | 96 | 96 | 1.000 |
| o-includes | 771217 | 16 | 912 | 112 | 112 | 112 | 1.000 |
| p-booking | 399989 | 1,732 | 1,920 | 1,901 | 1,795 | 1,795 | 1.059 |
| p-booking | 771217 | 1,732 | 1,920 | 1,902 | 1,789 | 1,789 | 1.063 |
| p-stock | 399989 | 1,136 | 3,536 | 3,520 | 3,151 | 3,136 | 1.117 |
| p-stock | 771217 | 1,136 | 3,536 | 3,524 | 3,154 | 3,136 | 1.117 |
| c-build-gates | 451719 | 192 | 8,371 | 8,332 | 7,502 | 7,457 | 1.111 |
| c-build-gates | 894631 | 192 | 9,915 | 9,883 | 8,817 | 8,753 | 1.121 |
| c-retention | 451719 | 40 | 1,475 | 1,465 | 924 | 907 | 1.585 |
| c-retention | 894631 | 40 | 1,475 | 1,465 | 925 | 905 | 1.584 |
| d-cost-allocation | 451719 | 42 | 1,050 | 1,050 | 681 | 676 | 1.542 |
| d-cost-allocation | 894631 | 42 | 1,050 | 1,050 | 681 | 676 | 1.542 |
| d-order-prices | 451719 | 72 | 912 | 891 | 763 | 759 | 1.168 |
| d-order-prices | 894631 | 72 | 912 | 897 | 779 | 773 | 1.151 |
| k-meter-peak | 451719 | 48 | 672 | 672 | 264 | 247 | 2.545 |
| k-meter-peak | 894631 | 48 | 672 | 672 | 269 | 253 | 2.498 |
| k-scan-age | 451719 | 36 | 1,836 | 1,836 | 1,612 | 1,612 | 1.139 |
| k-scan-age | 894631 | 36 | 1,656 | 1,656 | 1,512 | 1,512 | 1.095 |
| l-icon-atlas | 451719 | 28 | 564 | 559 | 529 | 529 | 1.057 |
| l-icon-atlas | 894631 | 28 | 564 | 561 | 529 | 529 | 1.060 |
| l-mask-preview | 451719 | 40 | 870 | 870 | 536 | 520 | 1.623 |
| l-mask-preview | 894631 | 40 | 870 | 870 | 535 | 519 | 1.626 |
| m-departure-display | 451719 | 94 | 2,304 | 2,304 | 1,924 | 1,920 | 1.198 |
| m-departure-display | 894631 | 94 | 2,304 | 2,304 | 1,923 | 1,920 | 1.198 |
| m-guide-index | 451719 | 14 | 266 | 58 | 58 | 58 | 1.000 |
| m-guide-index | 894631 | 14 | 266 | 56 | 56 | 56 | 1.000 |
| r-adviser-slots | 451719 | 140 | 2,112 | 2,112 | 1,666 | 1,653 | 1.268 |
| r-adviser-slots | 894631 | 129 | 2,112 | 2,112 | 1,679 | 1,670 | 1.258 |
| r-seminar-rooms | 451719 | 36 | 1,296 | 1,296 | 756 | 736 | 1.714 |
| r-seminar-rooms | 894631 | 36 | 1,296 | 1,296 | 756 | 736 | 1.714 |

See [README.md](README.md) for assumptions, checks and reproduction.
