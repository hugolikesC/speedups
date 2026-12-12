# One decision across six runs

We selected [method E](E/README.md) on the first 18 batches. The [decision](selected.json) stays fixed for every other row. Ratios divide reference time by method time. Higher than 1 favors the method. The four fixed options are direct, grouped, cached and one-pass evaluation. The best single method minimizes the sum of medians across that set. The best per case can change from one batch to the next.

## Selected policy

| Set | Seed | Direct wins by E | Over 10% | Best per case wins by E | Direct / E | Best per case / E |
|---|---:|---:|---:|---:|---:|---:|
| [Selection](selection.json) | 5284291 | 14/18 | 11/18 | 4/18 | 1.6795× | 0.9958× |
| [Selection](selection-repeat.json) | 3917647 | 14/18 | 13/18 | 4/18 | 1.6657× | 1.0004× |
| [Held back](final.json) | 5284291 | 8/9 | 6/9 | 2/9 | 1.7085× | 0.9159× |
| [Held back](final-repeat.json) | 3917647 | 8/9 | 6/9 | 2/9 | 1.9097× | 1.0036× |
| [Source files](real.json) | 5284291 | 2/4 | 2/4 | 1/4 | 1.4949× | 0.8484× |
| [Source files](real-repeat.json) | 3917647 | 2/4 | 2/4 | 0/4 | 1.5051× | 0.8324× |

The two ratio columns are geometric means across cases. The 10% column counts strict speed ratios above 1.10 against direct. A narrow win can reflect clock noise. See the [paired intervals](intervals.json) and [statistical method](R/README.md).

## Sums of medians in milliseconds

These sums give one batch to every case. They are calculated from the separate measurements.

| Set | Seed | Direct | Best single | Single ms | Best per case | Earlier selector | E | Direct / E | Single / E |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| Selection | 5284291 | 14.797 | onepass | 9.284 | 6.541 | 7.315 | 6.630 | 2.232× | 1.400× |
| Selection | 3917647 | 15.777 | onepass | 9.994 | 7.145 | 7.967 | 7.320 | 2.155× | 1.365× |
| Held back | 5284291 | 9.386 | onepass | 4.711 | 4.027 | 4.394 | 4.146 | 2.264× | 1.136× |
| Held back | 3917647 | 9.542 | onepass | 4.692 | 3.995 | 4.384 | 4.075 | 2.342× | 1.151× |
| Source files | 5284291 | 11.833 | cached | 7.304 | 6.282 | 6.894 | 7.582 | 1.561× | 0.963× |
| Source files | 3917647 | 11.854 | cached | 7.268 | 6.306 | 6.899 | 7.714 | 1.537× | 0.942× |

## All policies

Each cell gives the geometric mean against the best per case. Columns follow the seed order above. The earlier selector is the frozen 0.6 implementation.

| Method | Selection 1 | Selection 2 | Held back 1 | Held back 2 | Source 1 | Source 2 |
|---|---:|---:|---:|---:|---:|---:|
| Earlier selector | 0.8406× | 0.8484× | 0.8458× | 0.8555× | 0.8983× | 0.8892× |
| [A](A/README.md) | 0.9193× | 0.9161× | 0.9203× | 0.9449× | 0.8572× | 0.8433× |
| [B](B/README.md) | 0.9110× | 0.8606× | 0.9304× | 0.9207× | 0.8871× | 0.8718× |
| [C](C/README.md) | 0.9063× | 0.8624× | 0.8951× | 0.9031× | 0.8329× | 0.8114× |
| [D](D/README.md) | 0.9652× | 0.9660× | 0.8955× | 0.8962× | 0.9091× | 0.8925× |
| [E](E/README.md) | 0.9958× | 1.0004× | 0.9159× | 1.0036× | 0.8484× | 0.8324× |
| [F](F/README.md) | 0.9876× | 0.9892× | 0.9810× | 0.9902× | 0.9908× | 0.9867× |
| [G](G/README.md) | 0.9024× | 0.8984× | 0.8635× | 0.8664× | 0.8420× | 0.8159× |
| [H](H/README.md) | 0.8290× | 0.8376× | 0.7027× | 0.6978× | 0.8665× | 0.8580× |

## Every comparison

All durations below are median microseconds per batch. The calls column gives the range over all timed rounds of E. The item count gives the number of calls under direct evaluation. Different runs can take different paths on the same data.

### Selection · [seed 5284291](selection.json)

| Case | Items | Keys | E calls | Direct | Grouped | Cached | One pass | Earlier | E | Direct / E | Best / E |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [i-trim](I/README.md) | 2048 | 2048 | 2048 | 107.67 | 264.67 | 243.50 | 315.88 | 120.50 | 98.75 | 1.090× | 1.090× |
| [i-review-wrap](I/README.md) | 384 | 214 | 214 | 799.96 | 564.04 | 560.54 | 549.54 | 585.38 | 559.62 | 1.429× | 0.982× |
| [i-catalog](I/README.md) | 768 | 64 | 64 | 2,436.42 | 259.71 | 261.00 | 247.58 | 272.00 | 254.88 | 9.559× | 0.971× |
| [j-skew-grid](J/README.md) | 768 | 480 | 480 | 738.92 | 330.33 | 329.58 | 327.92 | 358.38 | 336.83 | 2.194× | 0.974× |
| [j-aligned-grid](J/README.md) | 768 | 480 | 480 | 749.12 | 802.67 | 805.00 | 805.42 | 843.75 | 812.67 | 0.922× | 0.922× |
| [j-event-ms](J/README.md) | 8192 | 7168 | 8192 | 397.42 | 1,428.96 | 1,256.62 | 1,114.38 | 410.12 | 368.12 | 1.080× | 1.080× |
| [k-opening-hours](K/README.md) | 480 | 53 | 53 | 3,155.42 | 394.08 | 390.21 | 385.50 | 400.96 | 388.54 | 8.121× | 0.992× |
| [k-parcel-rates](K/README.md) | 576 | 256 | 256 | 522.71 | 391.33 | 391.12 | 374.29 | 483.67 | 375.54 | 1.392× | 0.997× |
| [k-packet-index](K/README.md) | 3072 | 3015 | 3072 | 167.42 | 1,259.79 | 1,337.00 | 1,349.04 | 197.38 | 173.54 | 0.965× | 0.965× |
| [l-wave-info](L/README.md) | 512 | 152 | 512 | 69.62 | 479.71 | 448.42 | 447.38 | 125.04 | 80.04 | 0.870× | 0.870× |
| [l-packbits](L/README.md) | 192 | 57 | 57 | 1,298.21 | 408.83 | 419.21 | 413.38 | 424.21 | 405.79 | 3.199× | 1.007× |
| [l-page-inflate](L/README.md) | 128 | 38 | 38 | 285.96 | 268.92 | 270.21 | 267.33 | 278.54 | 273.58 | 1.045× | 0.977× |
| [m-tabs](M/README.md) | 24 | 24 | 24 | 2.42 | 4.17 | 5.92 | 5.04 | 5.88 | 2.50 | 0.967× | 0.967× |
| [m-visits](M/README.md) | 960 | 240 | 240 | 510.29 | 263.88 | 260.88 | 232.21 | 297.83 | 243.62 | 2.095× | 0.953× |
| [m-cartons](M/README.md) | 256 | 114 | 114 | 926.54 | 436.96 | 437.54 | 437.00 | 446.62 | 438.83 | 2.111× | 0.996× |
| [n-pick-zones](N/README.md) | 4096 | 2065 | 4096 | 115.08 | 294.83 | 263.08 | 299.08 | 126.58 | 90.79 | 1.268× | 1.268× |
| [n-casepacks](N/README.md) | 640 | 314 | 314 | 1,736.08 | 1,178.75 | 1,178.21 | 1,130.62 | 1,311.62 | 1,141.25 | 1.521× | 0.991× |
| [n-kit-counts](N/README.md) | 1536 | 816 | 816 | 777.67 | 613.21 | 571.67 | 582.04 | 626.12 | 585.33 | 1.329× | 0.977× |

### Selection · [seed 3917647](selection-repeat.json)

| Case | Items | Keys | E calls | Direct | Grouped | Cached | One pass | Earlier | E | Direct / E | Best / E |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [i-trim](I/README.md) | 2048 | 2048 | 2048 | 148.54 | 320.71 | 294.83 | 344.92 | 133.88 | 111.96 | 1.327× | 1.327× |
| [i-review-wrap](I/README.md) | 384 | 232 | 232 | 849.75 | 638.25 | 638.38 | 622.42 | 666.46 | 637.62 | 1.333× | 0.976× |
| [i-catalog](I/README.md) | 768 | 64 | 64 | 2,531.17 | 275.96 | 274.33 | 260.67 | 282.92 | 265.83 | 9.522× | 0.981× |
| [j-skew-grid](J/README.md) | 768 | 480 | 480 | 831.33 | 366.21 | 360.67 | 369.38 | 389.17 | 372.21 | 2.234× | 0.969× |
| [j-aligned-grid](J/README.md) | 768 | 480 | 480 | 793.08 | 847.67 | 860.96 | 845.96 | 880.79 | 856.04 | 0.926× | 0.926× |
| [j-event-ms](J/README.md) | 8192 | 7168 | 8192 | 410.21 | 1,445.79 | 1,321.00 | 1,141.88 | 432.29 | 369.75 | 1.109× | 1.109× |
| [k-opening-hours](K/README.md) | 480 | 57 | 57 | 3,319.96 | 450.29 | 436.92 | 428.33 | 484.08 | 469.08 | 7.078× | 0.913× |
| [k-parcel-rates](K/README.md) | 576 | 264 | 264 | 543.29 | 420.92 | 418.33 | 395.79 | 524.54 | 398.79 | 1.362× | 0.992× |
| [k-packet-index](K/README.md) | 3072 | 3015 | 3072 | 178.83 | 1,334.54 | 1,448.17 | 1,427.71 | 214.08 | 201.21 | 0.889× | 0.889× |
| [l-wave-info](L/README.md) | 512 | 152 | 512 | 74.38 | 503.33 | 477.04 | 474.92 | 135.62 | 85.92 | 0.866× | 0.866× |
| [l-packbits](L/README.md) | 192 | 57 | 57 | 1,372.12 | 433.71 | 441.75 | 439.29 | 453.83 | 428.67 | 3.201× | 1.012× |
| [l-page-inflate](L/README.md) | 128 | 38 | 38 | 308.83 | 286.29 | 292.00 | 286.17 | 299.17 | 292.29 | 1.057× | 0.979× |
| [m-tabs](M/README.md) | 24 | 24 | 24 | 2.38 | 3.96 | 5.42 | 4.79 | 5.71 | 2.38 | 1.000× | 1.000× |
| [m-visits](M/README.md) | 960 | 240 | 240 | 528.50 | 283.58 | 270.21 | 248.38 | 308.50 | 251.00 | 2.106× | 0.990× |
| [m-cartons](M/README.md) | 256 | 124 | 124 | 976.67 | 497.83 | 506.33 | 501.54 | 512.46 | 507.58 | 1.924× | 0.981× |
| [n-pick-zones](N/README.md) | 4096 | 2114 | 4096 | 125.54 | 318.83 | 284.83 | 323.96 | 135.83 | 96.96 | 1.295× | 1.295× |
| [n-casepacks](N/README.md) | 640 | 319 | 319 | 1,927.29 | 1,322.42 | 1,337.46 | 1,245.79 | 1,434.71 | 1,322.96 | 1.457× | 0.942× |
| [n-kit-counts](N/README.md) | 1536 | 816 | 816 | 854.79 | 664.92 | 636.54 | 632.54 | 673.25 | 649.75 | 1.316× | 0.974× |

### Held back · [seed 5284291](final.json)

| Case | Items | Keys | E calls | Direct | Grouped | Cached | One pass | Earlier | E | Direct / E | Best / E |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [o-stock](O/README.md) | 96 | 8 | 8 | 1,428.75 | 167.42 | 165.75 | 151.00 | 180.29 | 156.79 | 9.112× | 0.963× |
| [o-shore](O/README.md) | 2048 | 1000 | 1000 | 719.38 | 652.83 | 664.75 | 625.83 | 689.21 | 648.62 | 1.109× | 0.965× |
| [o-boxes](O/README.md) | 4096 | 4096 | 4096 | 225.29 | 878.58 | 928.88 | 716.00 | 249.67 | 224.96 | 1.001× | 1.001× |
| [p-billing](P/README.md) | 2400 | 988 | 990 | 566.96 | 622.42 | 600.71 | 538.88 | 648.42 | 549.67 | 1.031× | 0.980× |
| [p-dock-slot](P/README.md) | 64 | 48 | 48 | 11.71 | 21.79 | 23.08 | 20.33 | 22.58 | 24.21 | 0.484× | 0.484× |
| [p-stock-card](P/README.md) | 2048 | 608 | 608 | 1,760.75 | 687.92 | 691.92 | 675.96 | 700.54 | 701.54 | 2.510× | 0.964× |
| [q-http-status](Q/README.md) | 2048 | 1992 | 2048 | 75.12 | 217.71 | 214.17 | 259.71 | 87.33 | 66.08 | 1.137× | 1.137× |
| [q-icons](Q/README.md) | 384 | 48 | 48 | 2,889.17 | 425.42 | 418.67 | 410.17 | 430.75 | 425.04 | 6.797× | 0.965× |
| [q-manifests](Q/README.md) | 768 | 496 | 496 | 1,709.17 | 1,336.04 | 1,360.62 | 1,312.83 | 1,385.58 | 1,349.50 | 1.267× | 0.973× |

### Held back · [seed 3917647](final-repeat.json)

| Case | Items | Keys | E calls | Direct | Grouped | Cached | One pass | Earlier | E | Direct / E | Best / E |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [o-stock](O/README.md) | 96 | 8 | 8 | 1,626.17 | 173.12 | 165.50 | 158.83 | 180.04 | 162.12 | 10.030× | 0.980× |
| [o-shore](O/README.md) | 2048 | 951 | 951–2048 | 726.71 | 618.96 | 625.79 | 573.96 | 636.79 | 616.33 | 1.179× | 0.931× |
| [o-boxes](O/README.md) | 4096 | 4096 | 4096 | 234.54 | 879.12 | 942.04 | 741.17 | 252.92 | 213.71 | 1.097× | 1.097× |
| [p-billing](P/README.md) | 2400 | 1003 | 1003–1005 | 596.92 | 651.42 | 622.46 | 550.67 | 674.62 | 580.58 | 1.028× | 0.948× |
| [p-dock-slot](P/README.md) | 64 | 48 | 48–64 | 11.83 | 21.33 | 21.83 | 20.79 | 21.88 | 11.92 | 0.993× | 0.993× |
| [p-stock-card](P/README.md) | 2048 | 608 | 608 | 1,722.71 | 689.54 | 689.67 | 675.62 | 701.25 | 676.88 | 2.545× | 0.998× |
| [q-http-status](Q/README.md) | 2048 | 1992 | 2048 | 74.50 | 209.88 | 209.38 | 255.33 | 85.29 | 65.33 | 1.140× | 1.140× |
| [q-icons](Q/README.md) | 384 | 48 | 48 | 2,850.21 | 411.50 | 414.08 | 404.50 | 419.42 | 412.71 | 6.906× | 0.980× |
| [q-manifests](Q/README.md) | 768 | 496 | 496 | 1,698.33 | 1,338.33 | 1,347.21 | 1,310.92 | 1,411.75 | 1,335.33 | 1.272× | 0.982× |

### Source files · [seed 5284291](real.json)

| Case | Items | Keys | E calls | Direct | Grouped | Cached | One pass | Earlier | E | Direct / E | Best / E |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [source_manifest](real_cases.py) | 192 | 192 | 192 | 1,210.58 | 1,648.29 | 1,693.96 | 1,667.42 | 1,679.00 | 1,682.62 | 0.719× | 0.719× |
| [source_html](real_cases.py) | 8192 | 7225 | 7225 | 2,027.25 | 2,561.62 | 2,511.04 | 2,785.21 | 2,073.92 | 2,846.21 | 0.712× | 0.712× |
| [source_terms](real_cases.py) | 4096 | 474 | 474 | 3,524.12 | 939.67 | 855.54 | 841.46 | 892.42 | 821.75 | 4.289× | 1.024× |
| [source_imports](real_cases.py) | 1592 | 583 | 583 | 5,070.96 | 2,203.08 | 2,243.21 | 2,213.17 | 2,248.50 | 2,231.67 | 2.272× | 0.987× |

### Source files · [seed 3917647](real-repeat.json)

| Case | Items | Keys | E calls | Direct | Grouped | Cached | One pass | Earlier | E | Direct / E | Best / E |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [source_manifest](real_cases.py) | 192 | 192 | 192 | 1,190.75 | 1,651.21 | 1,653.46 | 1,645.67 | 1,652.92 | 1,668.04 | 0.714× | 0.714× |
| [source_html](real_cases.py) | 8192 | 7233 | 7233 | 2,167.79 | 2,715.83 | 2,582.71 | 2,975.33 | 2,135.33 | 3,015.79 | 0.719× | 0.719× |
| [source_terms](real_cases.py) | 4096 | 440 | 440 | 3,448.58 | 925.33 | 783.83 | 736.58 | 838.08 | 770.08 | 4.478× | 0.956× |
| [source_imports](real_cases.py) | 1588 | 580 | 580 | 5,046.92 | 2,243.67 | 2,248.04 | 2,210.75 | 2,272.96 | 2,260.08 | 2.233× | 0.978× |
