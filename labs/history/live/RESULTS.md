# What if the next commit is unknown?

The main comparison is memory / tree. Both keep the Python worker and the latest file results alive. Memory asks Git for a fresh tree listing each time. Tree keeps Git open and remembers directory objects. Resume starts over with a local disk cache. Together alone knows all 16 requests from the start. A ratio above one favors tree. Wins count rounds where tree beat memory.

Times are milliseconds on CPython 3.13.18 with Git 2.56.0 on one arm64 Mac. We divide medians of eight complete runs, excluding one warmup. The timer covers startup, every reply and shutdown. See the [design](PLAN.md), [raw data](results.json), [source hashes](sources.json) and [usage guide](README.md).

## Outlines

| Project | Memory | Tree | Resume | Together | Memory / tree | Resume / tree | Together / tree | Wins |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Requests | 515.647 | 155.563 | 1,616.595 | 185.275 | 3.315× | 10.392× | 1.191× | 8/8 |
| Flask | 470.489 | 184.888 | 1,586.197 | 208.615 | 2.545× | 8.579× | 1.128× | 8/8 |
| pytest | 844.131 | 479.222 | 1,980.056 | 503.036 | 1.761× | 4.132× | 1.050× | 8/8 |
| Speedups | 1,466.856 | 1,014.654 | 2,693.360 | 965.518 | 1.446× | 2.654× | 0.952× | 8/8 |

## Byte, line and tab counts

| Project | Memory | Tree | Resume | Together | Memory / tree | Resume / tree | Together / tree | Wins |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Requests | 431.026 | 87.116 | 1,502.841 | 122.377 | 4.948× | 17.251× | 1.405× | 8/8 |
| Flask | 371.892 | 96.043 | 1,440.834 | 126.603 | 3.872× | 15.002× | 1.318× | 8/8 |
| pytest | 415.258 | 113.386 | 1,533.655 | 139.450 | 3.662× | 13.526× | 1.230× | 8/8 |
| Speedups | 719.449 | 234.677 | 1,790.863 | 248.094 | 3.066× | 7.631× | 1.057× | 8/8 |

## Work on one pass of either job

All methods return every selected path. The live workers perform the same checks. Tree uses one Git process, requests every commit object and rehashes all received bodies. The source and directory byte counts exclude commit bodies and Git framing. The directory peak counts distinct tree objects retained for one completed revision.

| Project | Memory Git launches | Tree Git launches | Paths | Checks | Source bytes | Directory reads | Directory bytes | Directory peak |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Requests | 29 | 1 | 576 | 51 | 729,836 | 69 | 29,179 | 24 |
| Flask | 23 | 1 | 1,312 | 114 | 1,183,029 | 103 | 35,840 | 54 |
| pytest | 26 | 1 | 4,096 | 293 | 5,016,512 | 170 | 118,475 | 80 |
| Speedups | 32 | 1 | 13,254 | 876 | 5,746,505 | 315 | 174,485 | 235 |

## First and later requests

The first reply includes worker startup. Each later interval begins as the parent receives the previous reply. For resume it includes the previous exit and the next launch. The last interval covers the final exit. The later total covers 15 replies, and the typical interval is the median of their medians within each run. Separate medians need not add to the total. Together receives all IDs at once, so we omit it from this latency comparison.

### Outlines

| Project | Method | First | Later total | Typical interval | Final exit | Min total | Max total |
|---|---:|---:|---:|---:|---:|---:|---:|
| Requests | memory | 126.217 | 382.469 | 25.776 | 5.317 | 503.422 | 531.321 |
| Requests | tree | 115.753 | 33.267 | 0.639 | 5.253 | 142.822 | 165.804 |
| Requests | resume | 128.042 | 1,485.588 | 100.434 | 4.622 | 1,581.944 | 1,685.760 |
| Flask | memory | 147.028 | 318.143 | 15.524 | 5.127 | 442.269 | 500.655 |
| Flask | tree | 135.772 | 40.192 | 0.432 | 5.368 | 172.771 | 218.439 |
| Flask | resume | 141.965 | 1,440.580 | 91.812 | 4.488 | 1,571.790 | 1,612.012 |
| pytest | memory | 328.936 | 517.950 | 28.712 | 5.079 | 820.144 | 903.193 |
| pytest | tree | 322.822 | 151.139 | 1.738 | 5.472 | 460.027 | 510.643 |
| pytest | resume | 332.860 | 1,639.793 | 105.404 | 4.545 | 1,949.199 | 2,009.784 |
| Speedups | memory | 810.681 | 651.200 | 43.137 | 5.288 | 1,434.157 | 1,507.944 |
| Speedups | tree | 886.655 | 118.263 | 6.009 | 5.512 | 986.232 | 1,085.227 |
| Speedups | resume | 819.611 | 1,859.641 | 123.338 | 4.908 | 2,605.753 | 2,761.502 |

### Byte, line and tab counts

| Project | Method | First | Later total | Typical interval | Final exit | Min total | Max total |
|---|---:|---:|---:|---:|---:|---:|---:|
| Requests | memory | 95.797 | 329.127 | 22.981 | 5.203 | 422.909 | 466.981 |
| Requests | tree | 77.292 | 4.096 | 0.236 | 5.273 | 82.537 | 95.681 |
| Requests | resume | 93.936 | 1,403.117 | 94.460 | 4.687 | 1,480.283 | 1,546.503 |
| Flask | memory | 93.634 | 272.258 | 13.699 | 5.282 | 349.223 | 388.967 |
| Flask | tree | 86.012 | 5.078 | 0.247 | 5.103 | 91.789 | 102.084 |
| Flask | resume | 96.107 | 1,335.602 | 87.412 | 4.548 | 1,407.670 | 1,489.127 |
| pytest | memory | 104.097 | 308.559 | 23.485 | 5.203 | 407.718 | 437.634 |
| pytest | tree | 95.374 | 12.615 | 0.575 | 5.534 | 103.946 | 120.771 |
| pytest | resume | 105.281 | 1,421.895 | 95.427 | 4.500 | 1,461.908 | 1,594.325 |
| Speedups | memory | 177.334 | 541.494 | 33.635 | 5.246 | 694.394 | 785.482 |
| Speedups | tree | 182.140 | 48.613 | 2.400 | 5.629 | 228.279 | 243.906 |
| Speedups | resume | 180.940 | 1,605.196 | 105.323 | 4.716 | 1,742.417 | 1,899.351 |

## Measured rounds

The columns follow the method names regardless of execution order. These histories were known when the worker was designed. The numbers describe local source analysis, including complete output.

### Requests

| Job | Round | Order | Memory | Tree | Resume | Together |
|---|---:|---:|---:|---:|---:|---:|
| Outlines | 1 | together → tree → resume → memory | 531.321 | 165.804 | 1,639.392 | 192.583 |
| Outlines | 2 | resume → together → memory → tree | 511.994 | 146.945 | 1,685.760 | 195.351 |
| Outlines | 3 | memory → resume → tree → together | 503.422 | 161.452 | 1,600.811 | 184.261 |
| Outlines | 4 | tree → memory → together → resume | 528.041 | 158.377 | 1,639.109 | 185.113 |
| Outlines | 5 | tree → together → memory → resume | 529.908 | 152.598 | 1,629.432 | 202.703 |
| Outlines | 6 | together → resume → tree → memory | 513.890 | 142.822 | 1,581.944 | 181.045 |
| Outlines | 7 | memory → tree → resume → together | 504.946 | 152.748 | 1,603.758 | 182.450 |
| Outlines | 8 | resume → memory → together → tree | 517.403 | 161.070 | 1,602.564 | 185.437 |
| Counts | 1 | tree → together → memory → resume | 442.652 | 82.537 | 1,506.852 | 118.240 |
| Counts | 2 | memory → tree → resume → together | 430.929 | 87.871 | 1,521.216 | 127.093 |
| Counts | 3 | together → resume → tree → memory | 430.899 | 95.681 | 1,491.617 | 131.714 |
| Counts | 4 | resume → memory → together → tree | 422.909 | 94.258 | 1,480.283 | 110.409 |
| Counts | 5 | memory → together → tree → resume | 431.123 | 86.361 | 1,546.503 | 115.410 |
| Counts | 6 | resume → tree → together → memory | 428.918 | 90.880 | 1,498.829 | 126.514 |
| Counts | 7 | together → resume → memory → tree | 466.981 | 82.622 | 1,480.469 | 115.193 |
| Counts | 8 | tree → memory → resume → together | 438.860 | 83.561 | 1,528.377 | 138.388 |

### Flask

| Job | Round | Order | Memory | Tree | Resume | Together |
|---|---:|---:|---:|---:|---:|---:|
| Outlines | 1 | together → tree → resume → memory | 449.627 | 218.439 | 1,572.689 | 209.202 |
| Outlines | 2 | memory → resume → tree → together | 460.899 | 179.221 | 1,571.790 | 227.225 |
| Outlines | 3 | resume → together → memory → tree | 500.655 | 175.835 | 1,612.012 | 202.523 |
| Outlines | 4 | tree → memory → together → resume | 481.818 | 192.954 | 1,583.047 | 213.630 |
| Outlines | 5 | resume → memory → together → tree | 442.269 | 190.556 | 1,593.502 | 206.007 |
| Outlines | 6 | tree → together → memory → resume | 480.348 | 190.868 | 1,589.347 | 210.487 |
| Outlines | 7 | together → resume → tree → memory | 473.300 | 172.771 | 1,578.933 | 204.248 |
| Outlines | 8 | memory → tree → resume → together | 467.678 | 173.398 | 1,596.681 | 208.028 |
| Counts | 1 | memory → together → resume → tree | 352.747 | 93.717 | 1,420.205 | 129.709 |
| Counts | 2 | resume → memory → tree → together | 380.658 | 98.688 | 1,440.245 | 119.394 |
| Counts | 3 | together → tree → memory → resume | 371.796 | 91.789 | 1,427.601 | 122.826 |
| Counts | 4 | tree → resume → together → memory | 349.223 | 102.084 | 1,407.670 | 137.357 |
| Counts | 5 | resume → together → memory → tree | 364.934 | 96.041 | 1,474.201 | 126.426 |
| Counts | 6 | memory → resume → tree → together | 380.187 | 96.045 | 1,489.127 | 126.779 |
| Counts | 7 | together → tree → resume → memory | 371.989 | 94.340 | 1,441.423 | 120.169 |
| Counts | 8 | tree → memory → together → resume | 388.967 | 99.746 | 1,450.621 | 127.158 |

### pytest

| Job | Round | Order | Memory | Tree | Resume | Together |
|---|---:|---:|---:|---:|---:|---:|
| Outlines | 1 | tree → memory → resume → together | 820.144 | 479.761 | 1,951.691 | 499.657 |
| Outlines | 2 | resume → tree → together → memory | 903.193 | 460.027 | 1,992.320 | 526.380 |
| Outlines | 3 | memory → together → tree → resume | 834.312 | 485.733 | 1,995.927 | 497.409 |
| Outlines | 4 | together → resume → memory → tree | 835.587 | 463.067 | 1,949.199 | 506.063 |
| Outlines | 5 | tree → resume → memory → together | 825.510 | 481.698 | 1,967.793 | 506.542 |
| Outlines | 6 | resume → together → tree → memory | 852.675 | 478.682 | 2,001.643 | 500.009 |
| Outlines | 7 | together → memory → resume → tree | 877.243 | 474.646 | 2,009.784 | 498.415 |
| Outlines | 8 | memory → tree → together → resume | 856.453 | 510.643 | 1,964.976 | 557.165 |
| Counts | 1 | resume → tree → together → memory | 412.442 | 120.771 | 1,525.520 | 135.137 |
| Counts | 2 | tree → memory → resume → together | 414.478 | 113.250 | 1,544.239 | 138.488 |
| Counts | 3 | together → resume → memory → tree | 411.554 | 113.522 | 1,541.790 | 140.411 |
| Counts | 4 | memory → together → tree → resume | 432.792 | 114.155 | 1,517.530 | 145.003 |
| Counts | 5 | resume → memory → tree → together | 407.718 | 103.946 | 1,461.908 | 137.818 |
| Counts | 6 | memory → together → resume → tree | 437.634 | 109.320 | 1,557.099 | 126.929 |
| Counts | 7 | together → tree → memory → resume | 423.472 | 113.527 | 1,508.362 | 146.186 |
| Counts | 8 | tree → resume → together → memory | 416.038 | 110.097 | 1,594.325 | 144.881 |

### Speedups

| Job | Round | Order | Memory | Tree | Resume | Together |
|---|---:|---:|---:|---:|---:|---:|
| Outlines | 1 | memory → together → resume → tree | 1,507.944 | 1,026.144 | 2,649.269 | 976.320 |
| Outlines | 2 | resume → memory → tree → together | 1,479.697 | 988.476 | 2,761.502 | 976.766 |
| Outlines | 3 | together → tree → memory → resume | 1,466.303 | 1,043.016 | 2,710.219 | 948.136 |
| Outlines | 4 | tree → resume → together → memory | 1,444.991 | 986.232 | 2,723.205 | 942.165 |
| Outlines | 5 | resume → memory → tree → together | 1,434.157 | 1,085.227 | 2,680.989 | 968.641 |
| Outlines | 6 | tree → resume → together → memory | 1,445.212 | 1,003.164 | 2,605.753 | 953.175 |
| Outlines | 7 | memory → together → resume → tree | 1,501.913 | 990.358 | 2,654.787 | 1,043.493 |
| Outlines | 8 | together → tree → memory → resume | 1,467.409 | 1,032.714 | 2,705.730 | 962.395 |
| Counts | 1 | tree → together → resume → memory | 730.828 | 240.185 | 1,877.312 | 259.933 |
| Counts | 2 | together → memory → tree → resume | 785.482 | 237.151 | 1,767.204 | 248.675 |
| Counts | 3 | resume → tree → memory → together | 709.901 | 243.906 | 1,836.437 | 232.786 |
| Counts | 4 | memory → resume → together → tree | 702.889 | 228.279 | 1,899.351 | 260.760 |
| Counts | 5 | memory → tree → together → resume | 719.589 | 232.203 | 1,742.417 | 240.160 |
| Counts | 6 | together → memory → resume → tree | 694.394 | 229.610 | 1,783.727 | 247.513 |
| Counts | 7 | resume → together → tree → memory | 719.309 | 228.827 | 1,790.223 | 267.624 |
| Counts | 8 | tree → resume → memory → together | 756.092 | 239.925 | 1,791.504 | 242.609 |

The [independent work calculation](counts/README.md) checks each revision separately. The recorded time also includes output and process overheads that a count of file checks cannot capture.
