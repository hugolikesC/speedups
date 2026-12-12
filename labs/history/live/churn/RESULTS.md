# Changing the number and size of file replacements

Each history starts with 32 files. The second column counts replacements on each of the seven following commits. Memory retains file answers and launches Git 16 times in all. Tree retains file answers and directory metadata and uses one Git process. Both return complete JSON and start cold. Times are milliseconds on an arm64 Mac with CPython 3.13.18 and Git 2.56.0. See the [plan](PLAN.md), [inputs](inputs.json), [recordings](results.json) and [reproduction guide](README.md).

We divide medians of eight totals per method, excluding a warmup. Above one favors tree. Wins count rounds where tree took less time. The primary comparison is the final row of the counts table.

## Counts

| Per file | Changed | Memory | Tree | Memory / tree | Wins | Tree min | Tree max |
|---|---:|---:|---:|---:|---:|---:|---:|
| 4 KiB | 1 | 287.229 | 92.788 | 3.096× | 8/8 | 85.485 | 102.016 |
| 4 KiB | 32 | 274.482 | 89.869 | 3.054× | 8/8 | 84.064 | 95.735 |
| 128 KiB | 1 | 276.398 | 102.868 | 2.687× | 8/8 | 95.830 | 106.538 |
| 128 KiB | 32 | 344.546 | 150.527 | 2.289× | 8/8 | 147.772 | 173.763 |
| 1,024 KiB | 1 | 361.425 | 179.772 | 2.010× | 8/8 | 172.599 | 225.066 |
| 1,024 KiB | 32 | 725.443 | 606.000 | 1.197× | 8/8 | 596.861 | 614.333 |

## Outlines

| Per file | Changed | Memory | Tree | Memory / tree | Wins | Tree min | Tree max |
|---|---:|---:|---:|---:|---:|---:|---:|
| 4 KiB | 1 | 285.294 | 97.817 | 2.917× | 8/8 | 93.456 | 106.657 |
| 4 KiB | 32 | 280.288 | 96.368 | 2.909× | 8/8 | 89.814 | 99.890 |
| 128 KiB | 1 | 294.949 | 112.971 | 2.611× | 8/8 | 106.975 | 116.812 |
| 128 KiB | 32 | 410.677 | 217.258 | 1.890× | 8/8 | 210.141 | 224.472 |
| 1,024 KiB | 1 | 429.349 | 256.122 | 1.676× | 8/8 | 246.759 | 265.643 |
| 1,024 KiB | 32 | 1,197.726 | 1,068.811 | 1.121× | 8/8 | 1,057.747 | 1,073.635 |

## Work over eight requests

Source MiB count uncompressed Git blob bodies delivered to either worker. The directory column counts raw tree bodies retrieved by tree. Reply bytes include the full JSON from every revision. They stay constant within a job and size even as the content changes.

| Per file | Changed | Checks | Directory reads | Source MiB | Count bytes | Outline bytes |
|---|---:|---:|---:|---:|---:|---:|
| 4 KiB | 1 | 39 | 23 | 0.1523 | 15,120 | 23,824 |
| 4 KiB | 32 | 256 | 72 | 1.0000 | 15,120 | 23,824 |
| 128 KiB | 1 | 39 | 23 | 4.8750 | 15,632 | 23,824 |
| 128 KiB | 32 | 256 | 72 | 32.0000 | 15,632 | 23,824 |
| 1,024 KiB | 1 | 39 | 23 | 39.0000 | 15,888 | 23,824 |
| 1,024 KiB | 32 | 256 | 72 | 256.0000 | 15,888 | 23,824 |

## First reply and the rest

The first reply includes startup. Later time sums the next seven reply intervals within a run. Final shutdown appears only in complete totals. Each entry is a separate median.

| Per file | Changed | Job | Memory first | Tree first | Memory later | Tree later |
|---|---:|---:|---:|---:|---:|---:|
| 4 KiB | 1 | lines | 98.959 | 84.226 | 181.575 | 3.357 |
| 4 KiB | 32 | lines | 95.777 | 80.381 | 176.090 | 4.218 |
| 128 KiB | 1 | lines | 100.444 | 92.164 | 166.909 | 5.101 |
| 128 KiB | 32 | lines | 111.377 | 89.874 | 225.922 | 55.234 |
| 1,024 KiB | 1 | lines | 154.668 | 155.824 | 199.529 | 17.351 |
| 1,024 KiB | 32 | lines | 151.163 | 157.823 | 571.004 | 441.379 |
| 4 KiB | 1 | structure | 100.594 | 88.732 | 182.373 | 3.643 |
| 4 KiB | 32 | structure | 94.747 | 83.586 | 177.433 | 7.733 |
| 128 KiB | 1 | structure | 110.043 | 99.601 | 178.203 | 7.219 |
| 128 KiB | 32 | structure | 120.218 | 104.347 | 290.233 | 108.003 |
| 1,024 KiB | 1 | structure | 209.130 | 219.399 | 218.172 | 30.116 |
| 1,024 KiB | 32 | structure | 212.203 | 221.783 | 979.585 | 841.817 |

## All measured round totals

Each pair is memory / tree in milliseconds, regardless of execution order. The first method in each round is recorded in the raw data.

| Per file | Changed | Job | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 KiB | 1 | lines | 295.204 / 88.308 | 292.236 / 88.779 | 280.269 / 100.325 | 277.521 / 92.686 | 285.609 / 85.485 | 288.849 / 92.891 | 278.766 / 100.534 | 289.893 / 102.016 |
| 4 KiB | 32 | lines | 291.428 / 92.288 | 279.538 / 89.293 | 274.118 / 91.502 | 272.001 / 95.735 | 286.281 / 90.444 | 270.488 / 86.795 | 264.630 / 87.516 | 274.846 / 84.064 |
| 128 KiB | 1 | lines | 280.115 / 95.830 | 272.712 / 102.461 | 274.158 / 100.517 | 278.638 / 106.538 | 264.051 / 96.633 | 353.797 / 103.276 | 251.584 / 103.942 | 319.299 / 106.019 |
| 128 KiB | 32 | lines | 348.321 / 173.763 | 325.262 / 147.772 | 340.770 / 151.715 | 351.179 / 168.603 | 336.433 / 148.931 | 330.685 / 147.804 | 356.597 / 154.961 | 348.613 / 149.339 |
| 1,024 KiB | 1 | lines | 355.322 / 172.945 | 353.449 / 194.396 | 373.006 / 172.599 | 346.766 / 176.874 | 358.710 / 173.136 | 365.416 / 190.247 | 435.763 / 182.671 | 364.140 / 225.066 |
| 1,024 KiB | 32 | lines | 727.247 / 604.135 | 720.503 / 596.861 | 722.867 / 607.013 | 738.504 / 608.550 | 723.639 / 605.261 | 723.014 / 603.862 | 730.725 / 606.738 | 732.665 / 614.333 |
| 4 KiB | 1 | structure | 296.726 / 97.509 | 283.425 / 98.124 | 272.188 / 95.184 | 302.008 / 106.657 | 287.162 / 104.154 | 281.873 / 93.456 | 291.382 / 96.810 | 269.121 / 98.775 |
| 4 KiB | 32 | structure | 303.088 / 89.814 | 280.648 / 91.765 | 273.711 / 99.378 | 260.862 / 99.890 | 279.928 / 95.725 | 286.693 / 92.987 | 280.969 / 97.010 | 271.257 / 97.597 |
| 128 KiB | 1 | structure | 280.336 / 113.939 | 277.283 / 111.034 | 306.936 / 106.975 | 299.115 / 111.814 | 295.436 / 116.812 | 303.553 / 113.067 | 294.462 / 112.875 | 294.144 / 115.003 |
| 128 KiB | 32 | structure | 420.760 / 210.141 | 414.581 / 219.008 | 420.176 / 214.760 | 402.153 / 212.749 | 407.475 / 218.243 | 407.146 / 224.472 | 406.219 / 216.273 | 413.880 / 222.524 |
| 1,024 KiB | 1 | structure | 425.901 / 258.594 | 421.166 / 246.759 | 435.310 / 248.606 | 424.301 / 265.643 | 440.870 / 249.661 | 428.563 / 257.966 | 430.135 / 254.277 | 438.041 / 258.984 |
| 1,024 KiB | 32 | structure | 1,212.150 / 1,066.633 | 1,197.662 / 1,073.226 | 1,197.789 / 1,073.635 | 1,195.434 / 1,057.747 | 1,187.216 / 1,073.419 | 1,205.035 / 1,067.101 | 1,198.424 / 1,068.911 | 1,175.645 / 1,068.711 |

The files are deliberately compressible and contain very little Python syntax per input byte. These measurements do not establish a crossover size for another repository.
