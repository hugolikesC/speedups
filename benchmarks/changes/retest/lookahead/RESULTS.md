# Calls with the current request list visible

Counts sum over two seeds per application. Each stream starts cold. Panel is the current-list rule, LRU is TrackedMap, and MRU always evicts the most recently used entry. Bound is the minimum with the whole future known and compulsory admission.

Savings count LRU calls avoided. Wins count strict reductions against LRU across 24 observations. W/T/L shows panel wins, ties and losses against MRU. Every individual LRU hit was preserved.

## Initial applications

84,946 ordered requests at each capacity.

| Entries | LRU | Panel | Savings | Wins | MRU | W/T/L | Bound |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 16 | 82,057 | 71,055 | 11,002 | 22 | 71,756 | 9/3/12 | 67,923 |
| 17 | 81,399 | 70,393 | 11,006 | 22 | 71,140 | 9/3/12 | 67,094 |
| 18 | 80,485 | 69,732 | 10,753 | 20 | 70,518 | 10/4/10 | 66,266 |
| 23 | 80,217 | 66,859 | 13,358 | 20 | 67,746 | 10/4/10 | 62,543 |
| 24 | 80,188 | 66,310 | 13,878 | 20 | 67,177 | 10/5/9 | 61,808 |
| 35 | 78,325 | 60,044 | 18,281 | 20 | 61,138 | 10/5/9 | 53,945 |
| 36 | 77,677 | 59,476 | 18,201 | 18 | 60,568 | 7/7/10 | 53,299 |
| 64 | 68,236 | 47,952 | 20,284 | 12 | 49,678 | 8/11/5 | 41,363 |
| 256 | 37,207 | 37,207 | 0 | 0 | 39,566 | 4/20/0 | 37,207 |

## Retest applications

44,820 ordered requests at each capacity.

| Entries | LRU | Panel | Savings | Wins | MRU | W/T/L | Bound |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 16 | 44,267 | 37,833 | 6,434 | 22 | 38,262 | 11/2/11 | 35,676 |
| 17 | 44,242 | 37,403 | 6,839 | 22 | 37,861 | 12/2/10 | 35,162 |
| 18 | 44,224 | 36,980 | 7,244 | 22 | 37,473 | 12/3/9 | 34,659 |
| 23 | 43,401 | 34,923 | 8,478 | 22 | 35,623 | 12/3/9 | 32,388 |
| 24 | 43,005 | 34,515 | 8,490 | 20 | 35,230 | 12/3/9 | 31,983 |
| 35 | 39,943 | 30,646 | 9,297 | 16 | 31,174 | 13/4/7 | 28,139 |
| 36 | 37,754 | 30,289 | 7,465 | 12 | 30,835 | 13/8/3 | 27,864 |
| 64 | 30,202 | 27,454 | 2,748 | 4 | 27,748 | 2/20/2 | 25,621 |
| 256 | 24,744 | 24,744 | 0 | 0 | 24,744 | 0/24/0 | 24,744 |

## Near the number of requests per refresh

These examples use the first registered seed of each suite.

| Stream | Entries | LRU | Panel | MRU | Bound |
| --- | ---: | ---: | ---: | ---: | ---: |
| j-tray-yield | 16 | 844 | 206 | 200 | 193 |
| j-tray-yield | 17 | 539 | 162 | 160 | 156 |
| j-tray-yield | 18 | 119 | 119 | 119 | 119 |
| k-meter-peak | 16 | 672 | 344 | 432 | 264 |
| k-meter-peak | 23 | 274 | 175 | 322 | 156 |
| k-meter-peak | 24 | 156 | 156 | 308 | 156 |
| r-seminar-rooms | 16 | 1,296 | 778 | 761 | 756 |
| r-seminar-rooms | 35 | 756 | 126 | 115 | 99 |
| r-seminar-rooms | 36 | 83 | 83 | 83 | 83 |

## All observations with 16 entries

| Stream | Seed | Requests | LRU | Panel | MRU | Bound |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| f-catalog-links | 399989 | 4,160 | 4,016 | 3,296 | 3,453 | 3,269 |
| f-catalog-links | 771217 | 4,160 | 4,009 | 3,294 | 3,464 | 3,265 |
| f-pickup-badges | 399989 | 8,820 | 8,502 | 7,163 | 7,124 | 6,927 |
| f-pickup-badges | 771217 | 8,820 | 8,502 | 7,107 | 7,083 | 6,927 |
| g-latency | 399989 | 1,368 | 1,368 | 860 | 822 | 769 |
| g-latency | 771217 | 1,368 | 1,300 | 831 | 829 | 770 |
| g-signs | 399989 | 2,880 | 2,880 | 2,864 | 2,847 | 2,722 |
| g-signs | 771217 | 2,880 | 2,880 | 2,830 | 2,845 | 2,690 |
| h-connections | 399989 | 3,840 | 3,840 | 3,488 | 3,470 | 3,276 |
| h-connections | 771217 | 3,840 | 3,840 | 3,480 | 3,474 | 3,295 |
| h-diversions | 399989 | 2,601 | 2,573 | 1,937 | 1,949 | 1,870 |
| h-diversions | 771217 | 2,601 | 2,574 | 1,932 | 1,945 | 1,869 |
| j-cartons | 399989 | 7,500 | 7,458 | 6,765 | 6,754 | 6,436 |
| j-cartons | 771217 | 7,500 | 7,448 | 6,763 | 6,743 | 6,447 |
| j-tray-yield | 399989 | 864 | 844 | 206 | 200 | 193 |
| j-tray-yield | 771217 | 864 | 844 | 207 | 200 | 193 |
| o-catalog | 399989 | 4,072 | 4,062 | 3,742 | 3,815 | 3,454 |
| o-catalog | 771217 | 4,072 | 4,062 | 3,733 | 3,826 | 3,454 |
| o-includes | 399989 | 912 | 96 | 96 | 96 | 96 |
| o-includes | 771217 | 912 | 112 | 112 | 112 | 112 |
| p-booking | 399989 | 1,920 | 1,901 | 1,877 | 1,868 | 1,795 |
| p-booking | 771217 | 1,920 | 1,902 | 1,871 | 1,871 | 1,789 |
| p-stock | 399989 | 3,536 | 3,520 | 3,296 | 3,462 | 3,151 |
| p-stock | 771217 | 3,536 | 3,524 | 3,305 | 3,504 | 3,154 |
| c-build-gates | 451719 | 8,371 | 8,332 | 7,915 | 8,022 | 7,502 |
| c-build-gates | 894631 | 9,915 | 9,883 | 9,312 | 9,436 | 8,817 |
| c-retention | 451719 | 1,475 | 1,465 | 980 | 972 | 924 |
| c-retention | 894631 | 1,475 | 1,465 | 978 | 973 | 925 |
| d-cost-allocation | 451719 | 1,050 | 1,050 | 699 | 692 | 681 |
| d-cost-allocation | 894631 | 1,050 | 1,050 | 699 | 692 | 681 |
| d-order-prices | 451719 | 912 | 891 | 844 | 847 | 763 |
| d-order-prices | 894631 | 912 | 897 | 851 | 845 | 779 |
| k-meter-peak | 451719 | 672 | 672 | 344 | 432 | 264 |
| k-meter-peak | 894631 | 672 | 672 | 345 | 400 | 269 |
| k-scan-age | 451719 | 1,836 | 1,836 | 1,626 | 1,615 | 1,612 |
| k-scan-age | 894631 | 1,656 | 1,656 | 1,521 | 1,513 | 1,512 |
| l-icon-atlas | 451719 | 564 | 559 | 539 | 532 | 529 |
| l-icon-atlas | 894631 | 564 | 561 | 539 | 537 | 529 |
| l-mask-preview | 451719 | 870 | 870 | 591 | 617 | 536 |
| l-mask-preview | 894631 | 870 | 870 | 592 | 622 | 535 |
| m-departure-display | 451719 | 2,304 | 2,304 | 1,964 | 1,988 | 1,924 |
| m-departure-display | 894631 | 2,304 | 2,304 | 1,975 | 1,980 | 1,923 |
| m-guide-index | 451719 | 266 | 58 | 58 | 58 | 58 |
| m-guide-index | 894631 | 266 | 56 | 56 | 56 | 56 |
| r-adviser-slots | 451719 | 2,112 | 2,112 | 1,910 | 1,960 | 1,666 |
| r-adviser-slots | 894631 | 2,112 | 2,112 | 1,942 | 1,949 | 1,679 |
| r-seminar-rooms | 451719 | 1,296 | 1,296 | 778 | 761 | 756 |
| r-seminar-rooms | 894631 | 1,296 | 1,296 | 775 | 763 | 756 |

See [README.md](README.md) for the model, limitations and checks.
