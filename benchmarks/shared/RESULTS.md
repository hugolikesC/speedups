# Shared transforms and ordered reductions

The [fixed study](PLAN.md) uses four synthetic applications with two seeds each on Darwin arm64. One producer supplies changed or moved records. The initial pieces and event payloads are already available. All methods pay for producer maintenance, computing three answers per revision and releasing the engine.

Full is the entire stream. First runs from construction through the first three answers and is included in Full. Each row uses the median of eight scored passes after one warmup. Independent scans three times. Fused scans once. LRU caches a complete decoded row but still traverses the list. Shared caches maps and ordered subtrees.

## Sums of stream medians in milliseconds

| CPython | Cost | Independent | Fused | LRU | Shared |
|---|---:|---:|---:|---:|---:|
| [3.13.18](py313.json) | Full | 519.1040 | 184.3730 | 46.8034 | 284.4493 |
| [3.13.18](py313.json) | First | 12.3104 | 4.3179 | 5.0908 | 38.5166 |
| [3.15.3](py315.json) | Full | 482.0279 | 174.4386 | 46.4810 | 441.8942 |
| [3.15.3](py315.json) | First | 11.6364 | 4.1418 | 4.9281 | 37.8606 |

## Shared against each baseline

Ratios divide baseline time by Shared time. Above one favors Shared. Sum divides totals. Geo weights the eight streams equally. Min and max are individual ratios. The two seeds of an application share one design.

| CPython | Cost | Baseline | Sum | Geo | Wins | Ties | Losses | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 3.13.18 | Full | Independent | 1.8249 | 3.3238 | 6 | 0 | 2 | 0.1684 | 18.6099 |
| 3.13.18 | Full | Fused | 0.6482 | 1.1828 | 6 | 0 | 2 | 0.0609 | 6.1838 |
| 3.13.18 | Full | LRU | 0.1645 | 0.2981 | 0 | 0 | 8 | 0.0930 | 0.5383 |
| 3.13.18 | First | Independent | 0.3196 | 0.3037 | 0 | 0 | 8 | 0.1493 | 0.8607 |
| 3.13.18 | First | Fused | 0.1121 | 0.1070 | 0 | 0 | 8 | 0.0524 | 0.2922 |
| 3.13.18 | First | LRU | 0.1322 | 0.1315 | 0 | 0 | 8 | 0.0764 | 0.3090 |
| 3.15.3 | Full | Independent | 1.0908 | 2.6904 | 6 | 0 | 2 | 0.0588 | 19.4015 |
| 3.15.3 | Full | Fused | 0.3948 | 0.9823 | 6 | 0 | 2 | 0.0223 | 6.9661 |
| 3.15.3 | Full | LRU | 0.1052 | 0.2693 | 0 | 0 | 8 | 0.0495 | 0.5406 |
| 3.15.3 | First | Independent | 0.3073 | 0.2769 | 0 | 0 | 8 | 0.0945 | 0.9152 |
| 3.15.3 | First | Fused | 0.1094 | 0.0979 | 0 | 0 | 8 | 0.0299 | 0.3325 |
| 3.15.3 | First | LRU | 0.1302 | 0.1292 | 0 | 0 | 8 | 0.0637 | 0.3260 |

## Every stream in nanoseconds

W and L indicate a strict Shared win or loss against the named baseline before rounding.

| CPython | Cost | Stream | Independent | Fused | LRU | Shared | vs Independent | vs Fused | vs LRU |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 3.13.18 | Full | dispatch/221459 | 76,467,125 | 28,556,750.5 | 4,911,583 | 12,378,062.5 | W 6.1776× | W 2.3070× | L 0.3968× |
| 3.13.18 | Full | dispatch/771953 | 89,071,750 | 33,094,333 | 5,451,646 | 15,769,458.5 | W 5.6484× | W 2.0986× | L 0.3457× |
| 3.13.18 | Full | flash/221459 | 19,522,500 | 6,796,063 | 10,878,208.5 | 111,587,625 | L 0.1750× | L 0.0609× | L 0.0975× |
| 3.13.18 | Full | flash/771953 | 19,321,187 | 7,031,354 | 10,664,708 | 114,703,812.5 | L 0.1684× | L 0.0613× | L 0.0930× |
| 3.13.18 | Full | invoice/221459 | 66,537,250 | 23,780,833.5 | 5,406,917 | 10,144,146 | W 6.5592× | W 2.3443× | L 0.5330× |
| 3.13.18 | Full | invoice/771953 | 65,078,604.5 | 23,568,437 | 5,306,875 | 9,858,333 | W 6.6014× | W 2.3907× | L 0.5383× |
| 3.13.18 | Full | telemetry/221459 | 89,544,646 | 30,456,500 | 2,089,792 | 4,980,333.5 | W 17.9796× | W 6.1154× | L 0.4196× |
| 3.13.18 | Full | telemetry/771953 | 93,560,937 | 31,088,729 | 2,093,666.5 | 5,027,479 | W 18.6099× | W 6.1838× | L 0.4164× |
| 3.13.18 | First | dispatch/221459 | 1,631,646 | 597,812.5 | 686,542 | 5,622,437.5 | L 0.2902× | L 0.1063× | L 0.1221× |
| 3.13.18 | First | dispatch/771953 | 1,930,542 | 657,770.5 | 819,771 | 6,433,250 | L 0.3001× | L 0.1022× | L 0.1274× |
| 3.13.18 | First | flash/221459 | 589,187.5 | 207,416.5 | 300,833.5 | 2,894,770.5 | L 0.2035× | L 0.0717× | L 0.1039× |
| 3.13.18 | First | flash/771953 | 584,687.5 | 205,229 | 299,124.5 | 3,915,875 | L 0.1493× | L 0.0524× | L 0.0764× |
| 3.13.18 | First | invoice/221459 | 1,353,270.5 | 489,083.5 | 608,250 | 7,040,437 | L 0.1922× | L 0.0695× | L 0.0864× |
| 3.13.18 | First | invoice/771953 | 1,369,354 | 491,833.5 | 605,979.5 | 6,868,083 | L 0.1994× | L 0.0716× | L 0.0882× |
| 3.13.18 | First | telemetry/221459 | 2,454,083.5 | 824,021 | 877,104.5 | 2,851,104 | L 0.8607× | L 0.2890× | L 0.3076× |
| 3.13.18 | First | telemetry/771953 | 2,397,604 | 844,750 | 893,166.5 | 2,890,604 | L 0.8294× | L 0.2922× | L 0.3090× |
| 3.15.3 | Full | dispatch/221459 | 72,898,541.5 | 26,703,583 | 5,168,833.5 | 13,351,750 | W 5.4598× | W 2.0000× | L 0.3871× |
| 3.15.3 | Full | dispatch/771953 | 71,254,604 | 25,123,229.5 | 5,125,917 | 12,079,666.5 | W 5.8987× | W 2.0798× | L 0.4243× |
| 3.15.3 | Full | flash/221459 | 12,445,521 | 4,737,417 | 8,538,375 | 125,051,521 | L 0.0995× | L 0.0379× | L 0.0683× |
| 3.15.3 | Full | flash/771953 | 15,401,521 | 5,831,729 | 12,968,813 | 261,772,083 | L 0.0588× | L 0.0223× | L 0.0495× |
| 3.15.3 | Full | invoice/221459 | 65,015,666 | 22,936,062 | 5,270,500 | 10,032,645.5 | W 6.4804× | W 2.2861× | L 0.5253× |
| 3.15.3 | Full | invoice/771953 | 63,628,541.5 | 23,584,687.5 | 5,347,645.5 | 9,892,417 | W 6.4321× | W 2.3841× | L 0.5406× |
| 3.15.3 | Full | telemetry/221459 | 90,301,249.5 | 30,274,562.5 | 2,024,229.5 | 4,654,333.5 | W 19.4015× | W 6.5046× | L 0.4349× |
| 3.15.3 | Full | telemetry/771953 | 91,082,250 | 35,247,375 | 2,036,729 | 5,059,812.5 | W 18.0011× | W 6.9661× | L 0.4025× |
| 3.15.3 | First | dispatch/221459 | 1,592,958 | 603,187 | 689,187.5 | 5,684,812.5 | L 0.2802× | L 0.1061× | L 0.1212× |
| 3.15.3 | First | dispatch/771953 | 1,537,125 | 560,958.5 | 719,021 | 5,309,895.5 | L 0.2895× | L 0.1056× | L 0.1354× |
| 3.15.3 | First | flash/221459 | 391,250.5 | 141,896 | 266,166.5 | 2,830,917 | L 0.1382× | L 0.0501× | L 0.0940× |
| 3.15.3 | First | flash/771953 | 497,729.5 | 157,458.5 | 335,333.5 | 5,264,666.5 | L 0.0945× | L 0.0299× | L 0.0637× |
| 3.15.3 | First | invoice/221459 | 1,351,646 | 470,479 | 594,833 | 6,656,333 | L 0.2031× | L 0.0707× | L 0.0894× |
| 3.15.3 | First | invoice/771953 | 1,304,583.5 | 475,729 | 578,624.5 | 6,627,333.5 | L 0.1968× | L 0.0718× | L 0.0873× |
| 3.15.3 | First | telemetry/221459 | 2,370,020.5 | 790,583.5 | 865,666.5 | 2,655,437.5 | L 0.8925× | L 0.2977× | L 0.3260× |
| 3.15.3 | First | telemetry/771953 | 2,591,083.5 | 941,458.5 | 879,270.5 | 2,831,187.5 | L 0.9152× | L 0.3325× | L 0.3106× |

## Separate traced allocations in KiB, live / peak

Each cell comes from one untimed pass with fresh input objects made at delivery. Live is sampled after the last reply while the producer, caches and all replies are still present. Peak covers that same run through the last reply. These are Python allocation traces. The stored scenario fixtures and interpreter startup are excluded.

| CPython | Stream | Independent | Fused | LRU | Shared |
|---|---:|---:|---:|---:|---:|
| 3.13.18 | dispatch/221459 | 230.0 / 231.6 | 230.3 / 231.9 | 391.5 / 392.0 | 3,017.7 / 3,046.6 |
| 3.13.18 | dispatch/771953 | 230.3 / 231.8 | 230.6 / 232.0 | 389.3 / 389.6 | 3,000.6 / 3,048.4 |
| 3.13.18 | flash/221459 | 121.1 / 241.5 | 121.3 / 241.7 | 6,873.9 / 6,994.3 | 3,985.4 / 5,270.3 |
| 3.13.18 | flash/771953 | 121.1 / 241.5 | 121.3 / 241.7 | 6,873.9 / 6,994.3 | 3,985.4 / 5,270.3 |
| 3.13.18 | invoice/221459 | 76.3 / 77.0 | 76.6 / 77.3 | 425.7 / 452.3 | 2,755.7 / 2,879.3 |
| 3.13.18 | invoice/771953 | 76.5 / 77.3 | 76.9 / 77.6 | 424.1 / 452.5 | 2,752.0 / 2,878.3 |
| 3.13.18 | telemetry/221459 | 65.0 / 67.4 | 65.1 / 67.5 | 199.5 / 201.3 | 941.3 / 942.7 |
| 3.13.18 | telemetry/771953 | 65.1 / 67.5 | 65.2 / 67.5 | 197.3 / 199.0 | 937.4 / 939.6 |
| 3.15.3 | dispatch/221459 | 59.9 / 61.2 | 59.9 / 61.2 | 340.3 / 340.8 | 3,098.6 / 3,122.2 |
| 3.15.3 | dispatch/771953 | 59.9 / 61.2 | 59.9 / 61.3 | 338.5 / 338.8 | 3,080.9 / 3,124.7 |
| 3.15.3 | flash/221459 | 121.0 / 241.4 | 121.0 / 241.4 | 7,129.6 / 7,250.0 | 4,084.2 / 5,369.4 |
| 3.15.3 | flash/771953 | 121.0 / 241.4 | 121.0 / 241.4 | 7,129.6 / 7,250.0 | 4,084.2 / 5,369.4 |
| 3.15.3 | invoice/221459 | 79.2 / 79.9 | 79.2 / 79.9 | 447.2 / 473.4 | 2,855.4 / 2,977.1 |
| 3.15.3 | invoice/771953 | 79.3 / 80.0 | 79.2 / 79.9 | 445.4 / 473.4 | 2,851.3 / 2,975.4 |
| 3.15.3 | telemetry/221459 | 63.7 / 65.8 | 63.7 / 65.7 | 195.7 / 197.2 | 969.2 / 970.3 |
| 3.15.3 | telemetry/771953 | 63.7 / 65.7 | 63.7 / 65.6 | 193.6 / 195.0 | 964.9 / 966.8 |

## Stream sizes

Visits and full bytes are totals for one complete traversal at every revision. Supplied bytes count the initial pieces and replacement payloads once.

| Stream | Initial pieces | Edits | Moves | Visits | Supplied bytes | Full bytes |
|---|---:|---:|---:|---:|---:|---:|
| dispatch/221459 | 768 | 44 | 33 | 34,560 | 16,425 | 708,356 |
| dispatch/771953 | 768 | 44 | 33 | 34,560 | 16,316 | 708,361 |
| flash/221459 | 512 | 32 | 0 | 16,896 | 3,244,032 | 3,244,032 |
| flash/771953 | 512 | 32 | 0 | 16,896 | 3,244,032 | 3,244,032 |
| invoice/221459 | 1,280 | 48 | 0 | 62,760 | 15,499 | 694,961 |
| invoice/771953 | 1,280 | 48 | 0 | 62,760 | 15,451 | 696,410 |
| telemetry/221459 | 384 | 36 | 0 | 14,238 | 53,186 | 1,593,779 |
| telemetry/771953 | 384 | 36 | 0 | 14,238 | 52,497 | 1,593,833 |

## Calls and cache behavior outside timing

Both runtimes agree. Stage counts follow the declared common pipeline from left to right. Bytes count inputs to the first stage, excluding hash and equality checks. Merges count Shared's explicit reducers. The list methods update scalar accumulators directly. LRU counts whole parsed rows. Shared counts map and subtree entries together. A dash means that measure does not apply.

| Stream | Method | Stage calls | Bytes | Merges | Hits | Misses | Evictions | Final entries |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| dispatch/221459 | Independent | 103,680 / 103,680 / 103,680 / 103,680 | 2,125,068 | — | — | — | — | — |
| dispatch/221459 | Fused | 34,560 / 34,560 / 34,560 / 34,560 | 708,356 | — | — | — | — | — |
| dispatch/221459 | LRU | 801 / 801 / 801 / 801 | 16,425 | — | 33759 | 801 | 0 | 801 |
| dispatch/221459 | Shared | 801 / 801 / 801 / 801 | 16,425 | 6234 | 3966 | 11841 | 0 | 11841 |
| dispatch/771953 | Independent | 103,680 / 103,680 / 103,680 / 103,680 | 2,125,083 | — | — | — | — | — |
| dispatch/771953 | Fused | 34,560 / 34,560 / 34,560 / 34,560 | 708,361 | — | — | — | — | — |
| dispatch/771953 | LRU | 796 / 796 / 796 / 796 | 16,316 | — | 33764 | 796 | 0 | 796 |
| dispatch/771953 | Shared | 796 / 796 / 796 / 796 | 16,316 | 6156 | 3903 | 11728 | 0 | 11728 |
| flash/221459 | Independent | 50,688 | 9,732,096 | — | — | — | — | — |
| flash/221459 | Fused | 16,896 | 3,244,032 | — | — | — | — | — |
| flash/221459 | LRU | 16,896 | 3,244,032 | — | 0 | 16896 | 512 | 16384 |
| flash/221459 | Shared | 16,896 | 3,244,032 | 50589 | 0 | 118173 | 101789 | 16384 |
| flash/771953 | Independent | 50,688 | 9,732,096 | — | — | — | — | — |
| flash/771953 | Fused | 16,896 | 3,244,032 | — | — | — | — | — |
| flash/771953 | LRU | 16,896 | 3,244,032 | — | 0 | 16896 | 512 | 16384 |
| flash/771953 | Shared | 16,896 | 3,244,032 | 50589 | 0 | 118173 | 101789 | 16384 |
| invoice/221459 | Independent | 188,280 | 2,084,883 | — | — | — | — | — |
| invoice/221459 | Fused | 62,760 | 694,961 | — | — | — | — | — |
| invoice/221459 | LRU | 1,399 | 15,499 | — | 61361 | 1399 | 0 | 1399 |
| invoice/221459 | Shared | 1,399 | 15,499 | 5667 | 1617 | 11263 | 0 | 11263 |
| invoice/771953 | Independent | 188,280 | 2,089,230 | — | — | — | — | — |
| invoice/771953 | Fused | 62,760 | 696,410 | — | — | — | — | — |
| invoice/771953 | LRU | 1,392 | 15,451 | — | 61368 | 1392 | 0 | 1392 |
| invoice/771953 | Shared | 1,392 | 15,451 | 5661 | 1632 | 11229 | 0 | 11229 |
| telemetry/221459 | Independent | 42,714 | 4,781,337 | — | — | — | — | — |
| telemetry/221459 | Fused | 14,238 | 1,593,779 | — | — | — | — | — |
| telemetry/221459 | LRU | 475 | 53,186 | — | 13763 | 475 | 0 | 475 |
| telemetry/221459 | Shared | 475 | 53,186 | 2349 | 1035 | 4249 | 0 | 4249 |
| telemetry/771953 | Independent | 42,714 | 4,781,499 | — | — | — | — | — |
| telemetry/771953 | Fused | 14,238 | 1,593,833 | — | — | — | — | — |
| telemetry/771953 | LRU | 469 | 52,497 | — | 13769 | 469 | 0 | 469 |
| telemetry/771953 | Shared | 469 | 52,497 | 2337 | 1041 | 4213 | 0 | 4213 |
