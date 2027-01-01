# Loading the compiler only on demand

CPython 3.15.3 on macOS 27.3, arm64. The [plan](PLAN.md) covers 226 jobs, two passes and three paired observations per method. Every observation uses a fresh interpreter. The [audit](audit.py) reads the [raw data](measurements).

| Module | Bytes | SHA-256 |
| --- | ---: | --- |
| Full | 2,920,160 | `0d8a2a9b118cfa1590a1b9779bd294965c308241521dfc49a0673badeffe4048` |
| Small | 569,056 | `bd0eafc0621ac816f19d664327028594dd9440054840869692701cc5ad29dc12` |
| Companion | 2,920,160 | `0d8a2a9b118cfa1590a1b9779bd294965c308241521dfc49a0673badeffe4048` |

A retry means the small module failed without its companion. There were 61 retries in pass one and 62 in pass two. Both timed modules answered every request.

A pass requires both panel totals above 1.10 in both turns and all three language totals at or above 0.95. Ratios divide full time by deferred time. Above one favors deferral.

- First clock **miss**
- Process clock **miss**

## First

Times are milliseconds per job from medians of three. The first clock takes the median of paired import and call sums. Both counts jobs above each threshold on both passes. Worst is the lowest full over deferred ratio with the job and pass.

| Subset | Jobs | Full 1 | Deferred 1 | Full 2 | Deferred 2 | Ratio 1 | Ratio 2 | Both | Both >1.1× | Both >2× | Worst |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| All | 226 | 2.60477 | 2.72145 | 2.51465 | 2.63488 | 0.957128 | 0.954372 | 149 | 97 | 0 | 0.41262 n5 uniform pass 1 |
| Earlier mixed | 94 | 4.02984 | 4.36627 | 3.8421 | 4.1469 | 0.922947 | 0.926499 | 40 | 29 | 0 | 0.65002 m1 4000000 pass 1 |
| Changing data | 132 | 1.58996 | 1.55013 | 1.56935 | 1.55813 | 1.02569 | 1.0072 | 109 | 68 | 0 | 0.41262 n5 uniform pass 1 |
| bytes | 174 | 1.81379 | 1.83839 | 1.76566 | 1.81438 | 0.986621 | 0.97315 | 130 | 81 | 0 | 0.41262 n5 uniform pass 1 |
| range | 42 | 5.46346 | 5.86971 | 5.22287 | 5.59062 | 0.930789 | 0.93422 | 16 | 13 | 0 | 0.65002 m1 4000000 pass 1 |
| step | 10 | 4.36143 | 4.86406 | 4.17255 | 4.49737 | 0.896664 | 0.927774 | 3 | 3 | 0 | 0.71188 f1 1000000 pass 1 |
| Mixed 64 | 12 | 0.959958 | 0.832844 | 0.907295 | 0.781351 | 1.15263 | 1.16119 | 10 | 10 | 0 | 0.84474 m3 64 pass 1 |
| Mixed 1000000 | 70 | 3.85662 | 4.23288 | 3.68424 | 4.01912 | 0.911109 | 0.916678 | 29 | 19 | 0 | 0.6595 m1 1000000 pass 1 |
| Mixed 4000000 | 12 | 8.11018 | 8.67782 | 7.69775 | 8.25782 | 0.934587 | 0.932177 | 1 | 0 | 0 | 0.65002 m1 4000000 pass 1 |
| Eight new data types | 96 | 1.47849 | 1.34962 | 1.48089 | 1.4251 | 1.09548 | 1.03914 | 86 | 53 | 0 | 0.59323 n11 p6 pass 2 |
| Small twice | 163 | 1.30536 | 1.15457 | 1.26087 | 1.12765 | 1.1306 | 1.11814 | 149 | 97 | 0 | 0.80226 n4 damaged pass 1 |
| Retry twice | 60 | 6.18158 | 7.01626 | 5.91641 | 6.66303 | 0.881037 | 0.887945 | 0 | 0 | 0 | 0.41262 n5 uniform pass 1 |
| Retry pass 1 only | 1 | 2.39688 | 3.36696 | 0.87075 | 0.82225 | 0.711881 | 1.05898 | 0 | 0 | 0 | 0.71188 f1 1000000 pass 1 |
| Retry pass 2 only | 2 | 1.30685 | 1.255 | 3.46673 | 5.53529 | 1.04132 | 0.626296 | 0 | 0 | 0 | 0.61889 n11 p4 pass 2 |

## Import

Times are milliseconds per job from medians of three. The first clock takes the median of paired import and call sums. Both counts jobs above each threshold on both passes. Worst is the lowest full over deferred ratio with the job and pass.

| Subset | Jobs | Full 1 | Deferred 1 | Full 2 | Deferred 2 | Ratio 1 | Ratio 2 | Both | Both >1.1× | Both >2× | Worst |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| All | 226 | 0.87314 | 0.734512 | 0.815035 | 0.686791 | 1.18873 | 1.18673 | 209 | 176 | 0 | 0.77939 n4 damaged pass 1 |
| Earlier mixed | 94 | 0.864245 | 0.729938 | 0.810652 | 0.685097 | 1.184 | 1.18327 | 88 | 73 | 0 | 0.85725 m3 64 pass 1 |
| Changing data | 132 | 0.879473 | 0.737769 | 0.818156 | 0.687998 | 1.19207 | 1.18918 | 121 | 103 | 0 | 0.77939 n4 damaged pass 1 |
| bytes | 174 | 0.877633 | 0.737249 | 0.819298 | 0.689091 | 1.19042 | 1.18895 | 160 | 135 | 0 | 0.77939 n4 damaged pass 1 |
| range | 42 | 0.86767 | 0.727778 | 0.800152 | 0.676208 | 1.19222 | 1.18329 | 40 | 34 | 0 | 0.85725 m3 64 pass 1 |
| step | 10 | 0.817925 | 0.715179 | 0.803375 | 0.691229 | 1.14366 | 1.16224 | 9 | 7 | 0 | 0.96706 f1 1000000 pass 1 |
| Mixed 64 | 12 | 0.849233 | 0.73267 | 0.805038 | 0.685382 | 1.15909 | 1.17458 | 10 | 10 | 0 | 0.85725 m3 64 pass 1 |
| Mixed 1000000 | 70 | 0.858643 | 0.713757 | 0.809004 | 0.683781 | 1.20299 | 1.18313 | 68 | 57 | 0 | 0.96706 f1 1000000 pass 1 |
| Mixed 4000000 | 12 | 0.911938 | 0.821597 | 0.825879 | 0.692493 | 1.10996 | 1.19262 | 10 | 6 | 0 | 0.90766 m3 4000000 pass 1 |
| Eight new data types | 96 | 0.88458 | 0.731427 | 0.822157 | 0.689721 | 1.20939 | 1.19201 | 88 | 79 | 0 | 0.80247 n8 p5 pass 1 |
| Small twice | 163 | 0.877217 | 0.735992 | 0.818268 | 0.68984 | 1.19188 | 1.18617 | 150 | 128 | 0 | 0.77939 n4 damaged pass 1 |
| Retry twice | 60 | 0.865613 | 0.728382 | 0.805373 | 0.677387 | 1.18841 | 1.18894 | 58 | 47 | 0 | 0.91803 n5 uniform pass 1 |
| Retry pass 1 only | 1 | 0.781791 | 0.808417 | 0.766667 | 0.721917 | 0.967064 | 1.06199 | 0 | 0 | 0 | 0.96706 f1 1000000 pass 1 |
| Retry pass 2 only | 2 | 0.812312 | 0.760854 | 0.865604 | 0.702854 | 1.06763 | 1.23156 | 1 | 1 | 0 | 0.99097 n11 p4 pass 1 |

## Call

Times are milliseconds per job from medians of three. The first clock takes the median of paired import and call sums. Both counts jobs above each threshold on both passes. Worst is the lowest full over deferred ratio with the job and pass.

| Subset | Jobs | Full 1 | Deferred 1 | Full 2 | Deferred 2 | Ratio 1 | Ratio 2 | Both | Both >1.1× | Both >2× | Worst |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| All | 226 | 1.72672 | 1.98088 | 1.69771 | 1.9471 | 0.871695 | 0.871917 | 103 | 6 | 0 | 0.37098 n5 uniform pass 1 |
| Earlier mixed | 94 | 3.15899 | 3.63221 | 3.03101 | 3.4624 | 0.869714 | 0.875406 | 33 | 4 | 0 | 0.48261 k9 1000000 pass 1 |
| Changing data | 132 | 0.706775 | 0.804926 | 0.748241 | 0.868022 | 0.878061 | 0.862007 | 70 | 2 | 0 | 0.37098 n5 uniform pass 1 |
| bytes | 174 | 0.931153 | 1.09455 | 0.945249 | 1.12399 | 0.85072 | 0.840973 | 86 | 5 | 0 | 0.37098 n5 uniform pass 1 |
| range | 42 | 4.58942 | 5.13733 | 4.41468 | 4.91414 | 0.893348 | 0.898363 | 15 | 1 | 0 | 0.49333 m1 4000000 pass 1 |
| step | 10 | 3.54625 | 4.14588 | 3.37924 | 3.80758 | 0.855367 | 0.887505 | 2 | 0 | 0 | 0.62621 f1 1000000 pass 1 |
| Mixed 64 | 12 | 0.109399 | 0.0977226 | 0.102667 | 0.0942293 | 1.11949 | 1.08954 | 12 | 3 | 0 | 1.0216 m5 64 pass 2 |
| Mixed 1000000 | 70 | 2.99357 | 3.51541 | 2.87256 | 3.33453 | 0.851555 | 0.861459 | 20 | 1 | 0 | 0.48261 k9 1000000 pass 1 |
| Mixed 4000000 | 12 | 7.1735 | 7.84801 | 6.88362 | 7.57649 | 0.914054 | 0.908549 | 1 | 0 | 0 | 0.49333 m1 4000000 pass 1 |
| Eight new data types | 96 | 0.590504 | 0.618023 | 0.656427 | 0.732489 | 0.955473 | 0.89616 | 50 | 2 | 0 | 0.51347 n11 p6 pass 1 |
| Small twice | 163 | 0.426384 | 0.417035 | 0.440625 | 0.435564 | 1.02242 | 1.01162 | 103 | 6 | 0 | 0.83061 n6 damaged pass 1 |
| Retry twice | 60 | 5.30275 | 6.26988 | 5.10857 | 5.98805 | 0.84575 | 0.853127 | 0 | 0 | 0 | 0.37098 n5 uniform pass 1 |
| Retry pass 1 only | 1 | 1.58242 | 2.52696 | 0.104083 | 0.100542 | 0.626214 | 1.03522 | 0 | 0 | 0 | 0.62621 f1 1000000 pass 1 |
| Retry pass 2 only | 2 | 0.495458 | 0.490959 | 2.62121 | 4.8321 | 1.00916 | 0.542457 | 0 | 0 | 0 | 0.54079 n11 p8 pass 2 |

## Process

Times are milliseconds per job from medians of three. The first clock takes the median of paired import and call sums. Both counts jobs above each threshold on both passes. Worst is the lowest full over deferred ratio with the job and pass.

| Subset | Jobs | Full 1 | Deferred 1 | Full 2 | Deferred 2 | Ratio 1 | Ratio 2 | Both | Both >1.1× | Both >2× | Worst |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| All | 226 | 35.4337 | 35.7269 | 34.9671 | 34.9819 | 0.991791 | 0.999576 | 54 | 0 | 0 | 0.77769 n5 uniform pass 1 |
| Earlier mixed | 94 | 37.0045 | 37.3002 | 36.5204 | 36.5559 | 0.992074 | 0.999029 | 16 | 0 | 0 | 0.80832 m4 64 pass 1 |
| Changing data | 132 | 34.3151 | 34.6066 | 33.8609 | 33.861 | 0.991575 | 0.999998 | 38 | 0 | 0 | 0.77769 n5 uniform pass 1 |
| bytes | 174 | 34.5326 | 34.7637 | 33.9766 | 34.0581 | 0.993353 | 0.997609 | 47 | 0 | 0 | 0.77769 n5 uniform pass 1 |
| range | 42 | 38.7167 | 39.3707 | 38.6989 | 38.392 | 0.983387 | 1.00799 | 6 | 0 | 0 | 0.80832 m4 64 pass 1 |
| step | 10 | 37.3239 | 37.1837 | 36.5267 | 36.7335 | 1.00377 | 0.99437 | 1 | 0 | 0 | 0.95011 f1 1000000 pass 1 |
| Mixed 64 | 12 | 33.3609 | 34.3916 | 33.7636 | 32.8738 | 0.970032 | 1.02707 | 2 | 0 | 0 | 0.80832 m4 64 pass 1 |
| Mixed 1000000 | 70 | 36.6281 | 36.7367 | 36.1419 | 36.3306 | 0.997043 | 0.994807 | 13 | 0 | 0 | 0.89505 j10 1000000 pass 1 |
| Mixed 4000000 | 12 | 42.8438 | 43.4955 | 41.4851 | 41.5525 | 0.985018 | 0.998377 | 1 | 0 | 0 | 0.91395 m6 4000000 pass 1 |
| Eight new data types | 96 | 34.1437 | 34.3935 | 33.7902 | 33.7226 | 0.992737 | 1.002 | 28 | 0 | 0 | 0.80178 n7 p2 pass 1 |
| Small twice | 163 | 33.9554 | 34.0569 | 33.5498 | 33.3604 | 0.997019 | 1.00568 | 51 | 0 | 0 | 0.80178 n7 p2 pass 1 |
| Retry twice | 60 | 39.5379 | 40.343 | 38.7772 | 39.2853 | 0.980043 | 0.987068 | 3 | 0 | 0 | 0.77769 n5 uniform pass 1 |
| Retry pass 1 only | 1 | 36.32 | 38.2269 | 34.5197 | 34.4392 | 0.950115 | 1.00234 | 0 | 0 | 0 | 0.95011 f1 1000000 pass 1 |
| Retry pass 2 only | 2 | 32.3464 | 32.1055 | 36.3901 | 38.3058 | 1.0075 | 0.949991 | 0 | 0 | 0 | 0.92303 n11 p4 pass 2 |

## Per job

Each ratio is the lower of the two pass ratios. The retry flags are for passes one and two.

| Program | Kind | Input | Retry 1 | Retry 2 | First | Import | Call | Process |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [f1](../../first-process/native/hybrid/unseen/f1.py) | step | 1000000 | 1 | 0 | 0.711881 | 0.967064 | 0.626214 | 0.950115 |
| [f2](../../first-process/native/hybrid/unseen/f2.py) | step | 1000000 | 1 | 1 | 0.930951 | 1.09456 | 0.912252 | 0.985102 |
| [f3](../../first-process/native/hybrid/unseen/f3.py) | step | 1000000 | 0 | 0 | 1.13255 | 1.13317 | 1.01928 | 0.978251 |
| [f4](../../first-process/native/hybrid/unseen/f4.py) | step | 1000000 | 1 | 1 | 0.827084 | 1.19069 | 0.782277 | 0.959251 |
| [f5](../../first-process/native/hybrid/unseen/f5.py) | step | 1000000 | 1 | 1 | 0.891127 | 1.14217 | 0.876842 | 0.993058 |
| [f6](../../first-process/native/hybrid/unseen/f6.py) | step | 1000000 | 0 | 0 | 1.10314 | 1.12862 | 0.99627 | 0.981665 |
| [f7](../../first-process/native/hybrid/unseen/f7.py) | step | 1000000 | 1 | 1 | 0.766834 | 1.04482 | 0.675069 | 0.969688 |
| [f8](../../first-process/native/hybrid/unseen/f8.py) | step | 1000000 | 0 | 0 | 1.11021 | 1.12132 | 1.05126 | 1.005 |
| [f9](../../first-process/native/hybrid/unseen/f9.py) | step | 1000000 | 1 | 1 | 0.855752 | 1.13104 | 0.796214 | 0.977197 |
| [f10](../../first-process/native/hybrid/unseen/f10.py) | step | 1000000 | 1 | 1 | 0.951509 | 1.22842 | 0.930366 | 0.990367 |
| [h1](../../first-process/native/hybrid/binding/ordinary/command/unseen/h1.py) | range | 1000000 | 0 | 0 | 1.11043 | 1.17211 | 0.980085 | 0.992491 |
| [h2](../../first-process/native/hybrid/binding/ordinary/command/unseen/h2.py) | range | 1000000 | 1 | 1 | 0.952348 | 1.223 | 0.931837 | 1.02905 |
| [h3](../../first-process/native/hybrid/binding/ordinary/command/unseen/h3.py) | range | 1000000 | 1 | 1 | 0.854128 | 1.0849 | 0.8278 | 0.967665 |
| [h4](../../first-process/native/hybrid/binding/ordinary/command/unseen/h4.py) | range | 1000000 | 0 | 0 | 1.15409 | 1.162 | 0.996714 | 0.90316 |
| [h5](../../first-process/native/hybrid/binding/ordinary/command/unseen/h5.py) | range | 1000000 | 1 | 1 | 0.922001 | 1.13354 | 0.905573 | 0.981133 |
| [h6](../../first-process/native/hybrid/binding/ordinary/command/unseen/h6.py) | range | 1000000 | 1 | 1 | 0.936855 | 1.12834 | 0.922558 | 0.976412 |
| [h7](../../first-process/native/hybrid/binding/ordinary/command/unseen/h7.py) | range | 1000000 | 1 | 1 | 0.858041 | 1.19507 | 0.816982 | 0.983799 |
| [h8](../../first-process/native/hybrid/binding/ordinary/command/unseen/h8.py) | range | 1000000 | 1 | 1 | 0.846695 | 1.13943 | 0.813581 | 0.958381 |
| [h9](../../first-process/native/hybrid/binding/ordinary/command/unseen/h9.py) | range | 1000000 | 0 | 0 | 1.22916 | 1.24816 | 1.0404 | 1.03668 |
| [h10](../../first-process/native/hybrid/binding/ordinary/command/unseen/h10.py) | range | 1000000 | 1 | 1 | 0.867715 | 1.16162 | 0.841491 | 1.01447 |
| [h11](../../first-process/native/hybrid/binding/ordinary/command/unseen/h11.py) | range | 1000000 | 1 | 1 | 0.924059 | 1.00705 | 0.905885 | 0.980043 |
| [h12](../../first-process/native/hybrid/binding/ordinary/command/unseen/h12.py) | range | 1000000 | 1 | 1 | 0.93361 | 1.13185 | 0.911629 | 0.956477 |
| [j1](../../bytes/unseen/j1.py) | bytes | 1000000 | 0 | 0 | 1.08039 | 1.12899 | 1.03212 | 1.01583 |
| [j2](../../bytes/unseen/j2.py) | bytes | 1000000 | 0 | 0 | 1.01493 | 1.02205 | 1.00945 | 0.961867 |
| [j3](../../bytes/unseen/j3.py) | bytes | 1000000 | 0 | 0 | 0.992155 | 1.12754 | 0.846355 | 0.984014 |
| [j4](../../bytes/unseen/j4.py) | bytes | 1000000 | 1 | 1 | 0.735662 | 1.10034 | 0.650506 | 0.977579 |
| [j5](../../bytes/unseen/j5.py) | bytes | 1000000 | 0 | 0 | 1.11965 | 1.16562 | 1.0278 | 0.99297 |
| [j6](../../bytes/unseen/j6.py) | bytes | 1000000 | 1 | 1 | 0.913486 | 1.14838 | 0.880371 | 0.968878 |
| [j7](../../bytes/unseen/j7.py) | bytes | 1000000 | 1 | 1 | 0.796108 | 1.16756 | 0.703818 | 0.992037 |
| [j8](../../bytes/unseen/j8.py) | bytes | 1000000 | 1 | 1 | 0.821289 | 1.14997 | 0.78432 | 0.965169 |
| [j9](../../bytes/unseen/j9.py) | bytes | 1000000 | 1 | 1 | 0.836168 | 1.11771 | 0.783527 | 0.956652 |
| [j10](../../bytes/unseen/j10.py) | bytes | 1000000 | 1 | 1 | 0.886077 | 1.12895 | 0.822577 | 0.895054 |
| [j11](../../bytes/unseen/j11.py) | bytes | 1000000 | 1 | 1 | 0.850545 | 1.14484 | 0.792157 | 0.957584 |
| [j12](../../bytes/unseen/j12.py) | bytes | 1000000 | 1 | 1 | 0.814016 | 1.15552 | 0.722381 | 1.01052 |
| [k1](../unseen/k1.py) | range | 1000000 | 0 | 0 | 1.09205 | 1.11925 | 1.02637 | 0.945157 |
| [k2](../unseen/k2.py) | range | 1000000 | 1 | 1 | 0.908471 | 1.01815 | 0.89986 | 0.940685 |
| [k3](../unseen/k3.py) | range | 1000000 | 0 | 0 | 1.12244 | 1.14201 | 1.0189 | 0.910331 |
| [k4](../unseen/k4.py) | range | 1000000 | 1 | 1 | 0.912997 | 1.141 | 0.888929 | 0.915036 |
| [k5](../unseen/k5.py) | range | 1000000 | 0 | 0 | 1.10809 | 1.19606 | 1.01092 | 1.00419 |
| [k6](../unseen/k6.py) | range | 1000000 | 0 | 0 | 1.0919 | 1.18575 | 0.967412 | 0.991801 |
| [k7](../unseen/k7.py) | bytes | 1000000 | 0 | 0 | 1.06964 | 1.11196 | 0.983269 | 0.989527 |
| [k8](../unseen/k8.py) | bytes | 1000000 | 0 | 0 | 1.11424 | 1.13935 | 1.04046 | 0.970126 |
| [k9](../unseen/k9.py) | bytes | 1000000 | 1 | 1 | 0.670581 | 1.13013 | 0.482606 | 0.978408 |
| [k10](../unseen/k10.py) | bytes | 1000000 | 1 | 1 | 0.700133 | 1.13733 | 0.57358 | 0.958875 |
| [k11](../unseen/k11.py) | bytes | 1000000 | 0 | 0 | 1.0446 | 1.07455 | 0.95264 | 0.970661 |
| [k12](../unseen/k12.py) | bytes | 1000000 | 0 | 0 | 1.11926 | 1.1516 | 1.03428 | 0.950829 |
| [l1](../skips/unseen/l1.py) | range | 1000000 | 0 | 0 | 1.12631 | 1.13839 | 1.06514 | 0.979766 |
| [l2](../skips/unseen/l2.py) | range | 1000000 | 1 | 1 | 0.674962 | 1.13398 | 0.519533 | 0.978867 |
| [l3](../skips/unseen/l3.py) | range | 1000000 | 0 | 0 | 1.04118 | 1.04798 | 1.01709 | 0.960888 |
| [l4](../skips/unseen/l4.py) | range | 1000000 | 0 | 0 | 1.1921 | 1.18852 | 1.12273 | 1.00075 |
| [l5](../skips/unseen/l5.py) | range | 1000000 | 1 | 1 | 0.839342 | 1.08671 | 0.808047 | 0.96323 |
| [l6](../skips/unseen/l6.py) | range | 1000000 | 1 | 1 | 0.907621 | 1.17976 | 0.874308 | 0.991664 |
| [l7](../skips/unseen/l7.py) | bytes | 1000000 | 0 | 0 | 1.1746 | 1.28291 | 1.00879 | 0.995601 |
| [l8](../skips/unseen/l8.py) | bytes | 1000000 | 0 | 0 | 1.12901 | 1.21455 | 1.03008 | 1.01181 |
| [l9](../skips/unseen/l9.py) | bytes | 1000000 | 0 | 0 | 1.19771 | 1.25737 | 1.0342 | 1.00318 |
| [l10](../skips/unseen/l10.py) | bytes | 1000000 | 0 | 0 | 1.16375 | 1.17793 | 1.01197 | 0.986331 |
| [l11](../skips/unseen/l11.py) | bytes | 1000000 | 0 | 0 | 1.07761 | 1.17174 | 0.987103 | 1.02141 |
| [l12](../skips/unseen/l12.py) | bytes | 1000000 | 1 | 1 | 0.916605 | 1.15526 | 0.889449 | 0.966359 |
| [m1](../segments/unseen/m1.py) | range | 1000000 | 1 | 1 | 0.659497 | 1.13783 | 0.503429 | 0.972376 |
| [m1](../segments/unseen/m1.py) | range | 4000000 | 1 | 1 | 0.650025 | 1.14556 | 0.493325 | 0.94614 |
| [m1](../segments/unseen/m1.py) | range | 64 | 0 | 0 | 1.11988 | 1.11371 | 1.08784 | 0.989675 |
| [m2](../segments/unseen/m2.py) | range | 1000000 | 1 | 1 | 0.681923 | 1.19534 | 0.531723 | 0.990085 |
| [m2](../segments/unseen/m2.py) | range | 4000000 | 1 | 1 | 0.669025 | 1.15955 | 0.530954 | 0.976743 |
| [m2](../segments/unseen/m2.py) | range | 64 | 0 | 0 | 1.15881 | 1.18082 | 1.07913 | 0.985178 |
| [m3](../segments/unseen/m3.py) | range | 1000000 | 0 | 0 | 1.21004 | 1.2689 | 1.04048 | 1.01752 |
| [m3](../segments/unseen/m3.py) | range | 4000000 | 0 | 0 | 0.965542 | 0.907663 | 1.06756 | 0.995983 |
| [m3](../segments/unseen/m3.py) | range | 64 | 0 | 0 | 0.84474 | 0.857253 | 1.08443 | 0.949052 |
| [m4](../segments/unseen/m4.py) | range | 1000000 | 1 | 1 | 0.831862 | 1.21929 | 0.760079 | 0.974157 |
| [m4](../segments/unseen/m4.py) | range | 4000000 | 1 | 1 | 0.918445 | 1.08039 | 0.906752 | 0.976954 |
| [m4](../segments/unseen/m4.py) | range | 64 | 0 | 0 | 1.1792 | 1.20425 | 1.08694 | 0.808315 |
| [m5](../segments/unseen/m5.py) | range | 1000000 | 1 | 1 | 0.91585 | 1.13824 | 0.894184 | 0.981631 |
| [m5](../segments/unseen/m5.py) | range | 4000000 | 1 | 1 | 0.967595 | 1.14894 | 0.964261 | 0.982786 |
| [m5](../segments/unseen/m5.py) | range | 64 | 0 | 0 | 1.15285 | 1.16435 | 1.02161 | 0.990923 |
| [m6](../segments/unseen/m6.py) | range | 1000000 | 1 | 1 | 0.927679 | 1.19694 | 0.899972 | 0.987553 |
| [m6](../segments/unseen/m6.py) | range | 4000000 | 1 | 1 | 0.975006 | 1.22259 | 0.968163 | 0.913947 |
| [m6](../segments/unseen/m6.py) | range | 64 | 0 | 0 | 1.16373 | 1.18362 | 1.0626 | 0.988458 |
| [m7](../segments/unseen/m7.py) | bytes | 1000000 | 0 | 0 | 1.12583 | 1.23531 | 0.972247 | 1.01833 |
| [m7](../segments/unseen/m7.py) | bytes | 4000000 | 0 | 0 | 0.935809 | 1.02113 | 0.909437 | 0.994667 |
| [m7](../segments/unseen/m7.py) | bytes | 64 | 0 | 0 | 1.11097 | 1.11183 | 1.10345 | 0.996516 |
| [m8](../segments/unseen/m8.py) | bytes | 1000000 | 1 | 1 | 0.782028 | 1.16439 | 0.693016 | 0.95883 |
| [m8](../segments/unseen/m8.py) | bytes | 4000000 | 1 | 1 | 0.853679 | 0.969545 | 0.839964 | 0.992529 |
| [m8](../segments/unseen/m8.py) | bytes | 64 | 0 | 0 | 0.950287 | 0.935968 | 1.12321 | 0.971259 |
| [m9](../segments/unseen/m9.py) | bytes | 1000000 | 0 | 0 | 1.0208 | 1.02306 | 0.952857 | 0.983952 |
| [m9](../segments/unseen/m9.py) | bytes | 4000000 | 1 | 1 | 0.85267 | 1.15457 | 0.769627 | 0.928846 |
| [m9](../segments/unseen/m9.py) | bytes | 64 | 0 | 0 | 1.18404 | 1.19198 | 1.05117 | 0.975648 |
| [m10](../segments/unseen/m10.py) | bytes | 1000000 | 1 | 1 | 0.740382 | 1.18839 | 0.593064 | 0.962383 |
| [m10](../segments/unseen/m10.py) | bytes | 4000000 | 1 | 1 | 0.770326 | 1.07011 | 0.715877 | 0.951959 |
| [m10](../segments/unseen/m10.py) | bytes | 64 | 0 | 0 | 1.15723 | 1.17536 | 1.07527 | 1.00093 |
| [m11](../segments/unseen/m11.py) | bytes | 1000000 | 0 | 0 | 1.00777 | 0.978831 | 1.02666 | 0.970868 |
| [m11](../segments/unseen/m11.py) | bytes | 4000000 | 0 | 0 | 1.0216 | 1.05194 | 0.981746 | 1.00919 |
| [m11](../segments/unseen/m11.py) | bytes | 64 | 0 | 0 | 1.19243 | 1.14989 | 1.13088 | 1.01482 |
| [m12](../segments/unseen/m12.py) | bytes | 1000000 | 1 | 1 | 0.75401 | 1.05164 | 0.652369 | 0.948711 |
| [m12](../segments/unseen/m12.py) | bytes | 4000000 | 1 | 1 | 0.890562 | 1.18394 | 0.858809 | 0.992249 |
| [m12](../segments/unseen/m12.py) | bytes | 64 | 0 | 0 | 1.10549 | 1.10079 | 1.02539 | 0.963557 |
| [n1](../motifs/unseen/n1.py) | bytes | damaged | 0 | 0 | 1.04668 | 1.08048 | 0.923273 | 0.96237 |
| [n1](../motifs/unseen/n1.py) | bytes | p1 | 0 | 0 | 1.12193 | 1.13345 | 1.03425 | 1.00805 |
| [n1](../motifs/unseen/n1.py) | bytes | p2 | 0 | 0 | 1.10676 | 1.18763 | 0.979226 | 1.01237 |
| [n1](../motifs/unseen/n1.py) | bytes | p3 | 0 | 0 | 1.10768 | 1.12989 | 1.0698 | 1.00179 |
| [n1](../motifs/unseen/n1.py) | bytes | p4 | 0 | 0 | 1.07182 | 1.15649 | 0.9782 | 0.996477 |
| [n1](../motifs/unseen/n1.py) | bytes | p5 | 0 | 0 | 1.10629 | 1.15155 | 1.02575 | 0.987774 |
| [n1](../motifs/unseen/n1.py) | bytes | p6 | 0 | 0 | 1.0312 | 1.16007 | 0.999974 | 0.990261 |
| [n1](../motifs/unseen/n1.py) | bytes | p7 | 0 | 0 | 1.06672 | 1.15023 | 0.931839 | 0.986665 |
| [n1](../motifs/unseen/n1.py) | bytes | p8 | 0 | 0 | 1.08257 | 1.17706 | 1.01295 | 1.00562 |
| [n1](../motifs/unseen/n1.py) | bytes | repeat | 0 | 0 | 0.969464 | 0.95639 | 1.08787 | 0.973693 |
| [n1](../motifs/unseen/n1.py) | bytes | uniform | 1 | 1 | 0.794013 | 1.12424 | 0.715059 | 0.967042 |
| [n2](../motifs/unseen/n2.py) | bytes | damaged | 0 | 0 | 1.14021 | 1.15797 | 1.0258 | 1.01158 |
| [n2](../motifs/unseen/n2.py) | bytes | p1 | 0 | 0 | 1.1129 | 1.15526 | 1.01946 | 1.00249 |
| [n2](../motifs/unseen/n2.py) | bytes | p2 | 0 | 0 | 1.14823 | 1.19841 | 1.03293 | 1.02029 |
| [n2](../motifs/unseen/n2.py) | bytes | p3 | 0 | 0 | 1.15301 | 1.17429 | 1.03228 | 0.96008 |
| [n2](../motifs/unseen/n2.py) | bytes | p4 | 0 | 0 | 1.11426 | 1.24525 | 0.978503 | 1.00664 |
| [n2](../motifs/unseen/n2.py) | bytes | p5 | 0 | 0 | 1.123 | 1.16804 | 0.990132 | 1.00227 |
| [n2](../motifs/unseen/n2.py) | bytes | p6 | 0 | 0 | 1.06612 | 1.20851 | 0.984055 | 1.0107 |
| [n2](../motifs/unseen/n2.py) | bytes | p7 | 0 | 0 | 1.16287 | 1.18522 | 1.03308 | 0.903275 |
| [n2](../motifs/unseen/n2.py) | bytes | p8 | 0 | 0 | 1.16025 | 1.18484 | 1.03159 | 1.00518 |
| [n2](../motifs/unseen/n2.py) | bytes | repeat | 0 | 0 | 1.18249 | 1.20257 | 1.05721 | 0.983921 |
| [n2](../motifs/unseen/n2.py) | bytes | uniform | 1 | 1 | 0.770257 | 1.13147 | 0.664792 | 0.971146 |
| [n3](../motifs/unseen/n3.py) | bytes | damaged | 0 | 0 | 1.06323 | 1.0853 | 0.962771 | 0.995351 |
| [n3](../motifs/unseen/n3.py) | bytes | p1 | 0 | 0 | 0.967493 | 0.95364 | 1.0359 | 0.917318 |
| [n3](../motifs/unseen/n3.py) | bytes | p2 | 0 | 0 | 1.14691 | 1.22008 | 0.926837 | 0.988256 |
| [n3](../motifs/unseen/n3.py) | bytes | p3 | 0 | 0 | 1.13988 | 1.15394 | 1.07533 | 0.987888 |
| [n3](../motifs/unseen/n3.py) | bytes | p4 | 0 | 0 | 1.04674 | 1.20574 | 0.957009 | 1.01891 |
| [n3](../motifs/unseen/n3.py) | bytes | p5 | 0 | 0 | 1.06108 | 1.08738 | 1.01981 | 0.900327 |
| [n3](../motifs/unseen/n3.py) | bytes | p6 | 0 | 0 | 0.995633 | 0.995881 | 0.977492 | 0.997086 |
| [n3](../motifs/unseen/n3.py) | bytes | p7 | 0 | 0 | 1.15791 | 1.16409 | 1.04502 | 0.953664 |
| [n3](../motifs/unseen/n3.py) | bytes | p8 | 0 | 0 | 1.11072 | 1.1907 | 0.965107 | 0.988423 |
| [n3](../motifs/unseen/n3.py) | bytes | repeat | 0 | 0 | 1.16289 | 1.21273 | 1.07526 | 1.01693 |
| [n3](../motifs/unseen/n3.py) | bytes | uniform | 1 | 1 | 0.885565 | 1.24174 | 0.770701 | 0.956219 |
| [n4](../motifs/unseen/n4.py) | bytes | damaged | 0 | 0 | 0.802257 | 0.779386 | 0.988055 | 1.01493 |
| [n4](../motifs/unseen/n4.py) | bytes | p1 | 0 | 0 | 1.18259 | 1.19116 | 1.09735 | 1.00799 |
| [n4](../motifs/unseen/n4.py) | bytes | p2 | 0 | 0 | 1.18023 | 1.21895 | 1.09493 | 1.0183 |
| [n4](../motifs/unseen/n4.py) | bytes | p3 | 0 | 0 | 1.147 | 1.16037 | 1.07653 | 0.981254 |
| [n4](../motifs/unseen/n4.py) | bytes | p4 | 0 | 0 | 1.06992 | 1.15618 | 1.02423 | 1.00165 |
| [n4](../motifs/unseen/n4.py) | bytes | p5 | 0 | 0 | 1.13798 | 1.17122 | 1.00567 | 0.967432 |
| [n4](../motifs/unseen/n4.py) | bytes | p6 | 0 | 0 | 1.04102 | 1.13052 | 0.997566 | 0.981163 |
| [n4](../motifs/unseen/n4.py) | bytes | p7 | 0 | 0 | 1.13764 | 1.15461 | 1.0815 | 1.02541 |
| [n4](../motifs/unseen/n4.py) | bytes | p8 | 0 | 0 | 1.12261 | 1.18566 | 1.02042 | 0.999181 |
| [n4](../motifs/unseen/n4.py) | bytes | repeat | 0 | 0 | 1.14998 | 1.13642 | 1.04104 | 1.00571 |
| [n4](../motifs/unseen/n4.py) | bytes | uniform | 1 | 1 | 0.717672 | 1.05558 | 0.616046 | 0.8422 |
| [n5](../motifs/unseen/n5.py) | bytes | damaged | 0 | 0 | 1.19761 | 1.23356 | 1.05423 | 1.01934 |
| [n5](../motifs/unseen/n5.py) | bytes | p1 | 0 | 0 | 1.15542 | 1.16761 | 1.03136 | 1.0256 |
| [n5](../motifs/unseen/n5.py) | bytes | p2 | 0 | 0 | 1.01315 | 1.00852 | 1.00557 | 0.984924 |
| [n5](../motifs/unseen/n5.py) | bytes | p3 | 0 | 0 | 1.11278 | 1.14037 | 1.03812 | 0.977431 |
| [n5](../motifs/unseen/n5.py) | bytes | p4 | 0 | 0 | 1.06453 | 1.10588 | 0.979719 | 0.995695 |
| [n5](../motifs/unseen/n5.py) | bytes | p5 | 0 | 0 | 1.17725 | 1.20147 | 0.923875 | 0.993305 |
| [n5](../motifs/unseen/n5.py) | bytes | p6 | 0 | 0 | 1.00293 | 1.06049 | 0.954808 | 0.998407 |
| [n5](../motifs/unseen/n5.py) | bytes | p7 | 0 | 0 | 1.14566 | 1.18458 | 1.03372 | 0.996403 |
| [n5](../motifs/unseen/n5.py) | bytes | p8 | 0 | 0 | 1.15171 | 1.18368 | 1.04024 | 0.986807 |
| [n5](../motifs/unseen/n5.py) | bytes | repeat | 0 | 0 | 1.0883 | 1.0962 | 1.04615 | 1.00487 |
| [n5](../motifs/unseen/n5.py) | bytes | uniform | 1 | 1 | 0.412616 | 0.918029 | 0.370982 | 0.777691 |
| [n6](../motifs/unseen/n6.py) | bytes | damaged | 0 | 0 | 1.02291 | 1.05331 | 0.830605 | 1.00628 |
| [n6](../motifs/unseen/n6.py) | bytes | p1 | 0 | 0 | 1.10331 | 1.14055 | 1.03302 | 0.994029 |
| [n6](../motifs/unseen/n6.py) | bytes | p2 | 0 | 0 | 1.06092 | 1.08767 | 0.924897 | 1.00667 |
| [n6](../motifs/unseen/n6.py) | bytes | p3 | 0 | 0 | 1.15907 | 1.18735 | 0.95354 | 0.984452 |
| [n6](../motifs/unseen/n6.py) | bytes | p4 | 0 | 0 | 1.05517 | 1.18413 | 0.994638 | 0.998526 |
| [n6](../motifs/unseen/n6.py) | bytes | p5 | 0 | 0 | 1.14923 | 1.21957 | 1.01578 | 0.973917 |
| [n6](../motifs/unseen/n6.py) | bytes | p6 | 0 | 0 | 1.04094 | 1.20303 | 0.993221 | 1.00336 |
| [n6](../motifs/unseen/n6.py) | bytes | p7 | 0 | 0 | 1.16259 | 1.20078 | 1.05586 | 0.969708 |
| [n6](../motifs/unseen/n6.py) | bytes | p8 | 0 | 0 | 1.09595 | 1.12465 | 1.02162 | 0.870791 |
| [n6](../motifs/unseen/n6.py) | bytes | repeat | 0 | 0 | 1.10192 | 1.11537 | 1.00615 | 0.946639 |
| [n6](../motifs/unseen/n6.py) | bytes | uniform | 1 | 1 | 0.814335 | 1.1203 | 0.782832 | 0.976522 |
| [n7](../motifs/unseen/n7.py) | bytes | damaged | 0 | 0 | 1.16513 | 1.19047 | 1.04403 | 1.01475 |
| [n7](../motifs/unseen/n7.py) | bytes | p1 | 0 | 0 | 1.13591 | 1.14066 | 1.08194 | 0.999054 |
| [n7](../motifs/unseen/n7.py) | bytes | p2 | 0 | 0 | 1.14006 | 1.17452 | 0.968454 | 0.80178 |
| [n7](../motifs/unseen/n7.py) | bytes | p3 | 0 | 0 | 1.1439 | 1.19035 | 0.963273 | 1.0048 |
| [n7](../motifs/unseen/n7.py) | bytes | p4 | 0 | 0 | 1.10683 | 1.24412 | 1.00242 | 1.00574 |
| [n7](../motifs/unseen/n7.py) | bytes | p5 | 0 | 0 | 1.15434 | 1.17005 | 1.06721 | 0.968593 |
| [n7](../motifs/unseen/n7.py) | bytes | p6 | 0 | 0 | 1.03319 | 1.17066 | 0.975362 | 0.994697 |
| [n7](../motifs/unseen/n7.py) | bytes | p7 | 0 | 0 | 0.931607 | 0.909381 | 0.831657 | 0.97487 |
| [n7](../motifs/unseen/n7.py) | bytes | p8 | 0 | 0 | 1.02165 | 1.03539 | 0.995072 | 0.966831 |
| [n7](../motifs/unseen/n7.py) | bytes | repeat | 0 | 0 | 1.17313 | 1.20463 | 1.06557 | 0.962772 |
| [n7](../motifs/unseen/n7.py) | bytes | uniform | 1 | 1 | 0.85307 | 1.09433 | 0.805425 | 0.976926 |
| [n8](../motifs/unseen/n8.py) | bytes | damaged | 0 | 0 | 1.13035 | 1.14016 | 1.04661 | 0.961025 |
| [n8](../motifs/unseen/n8.py) | bytes | p1 | 0 | 0 | 1.19145 | 1.21283 | 0.908477 | 0.863338 |
| [n8](../motifs/unseen/n8.py) | bytes | p2 | 0 | 0 | 1.13127 | 1.20598 | 1.00452 | 0.977469 |
| [n8](../motifs/unseen/n8.py) | bytes | p3 | 0 | 0 | 1.17516 | 1.23655 | 1.07947 | 0.933683 |
| [n8](../motifs/unseen/n8.py) | bytes | p4 | 0 | 0 | 1.02164 | 1.04701 | 1.00216 | 0.966249 |
| [n8](../motifs/unseen/n8.py) | bytes | p5 | 0 | 0 | 0.87571 | 0.802467 | 0.999598 | 0.973978 |
| [n8](../motifs/unseen/n8.py) | bytes | p6 | 0 | 0 | 0.997024 | 1.22161 | 0.966205 | 0.99797 |
| [n8](../motifs/unseen/n8.py) | bytes | p7 | 0 | 0 | 1.13747 | 1.20156 | 1.02791 | 0.982076 |
| [n8](../motifs/unseen/n8.py) | bytes | p8 | 0 | 0 | 1.13135 | 1.15783 | 1.02657 | 1.02601 |
| [n8](../motifs/unseen/n8.py) | bytes | repeat | 0 | 0 | 1.14405 | 1.14479 | 1.09054 | 0.926845 |
| [n8](../motifs/unseen/n8.py) | bytes | uniform | 1 | 1 | 0.903716 | 1.19146 | 0.860669 | 0.949114 |
| [n9](../motifs/unseen/n9.py) | bytes | damaged | 0 | 0 | 1.13191 | 1.11122 | 1.02267 | 0.98477 |
| [n9](../motifs/unseen/n9.py) | bytes | p1 | 0 | 0 | 1.19794 | 1.23778 | 1.04862 | 1.00416 |
| [n9](../motifs/unseen/n9.py) | bytes | p2 | 0 | 0 | 1.09473 | 1.14294 | 0.979378 | 0.986887 |
| [n9](../motifs/unseen/n9.py) | bytes | p3 | 0 | 0 | 1.12683 | 1.1446 | 1.01858 | 0.987295 |
| [n9](../motifs/unseen/n9.py) | bytes | p4 | 0 | 0 | 1.07732 | 1.1605 | 1.01238 | 1.00775 |
| [n9](../motifs/unseen/n9.py) | bytes | p5 | 0 | 0 | 1.05631 | 1.18348 | 0.998172 | 1.01266 |
| [n9](../motifs/unseen/n9.py) | bytes | p6 | 0 | 0 | 1.04963 | 1.20431 | 0.963553 | 0.963558 |
| [n9](../motifs/unseen/n9.py) | bytes | p7 | 0 | 0 | 1.1306 | 1.16321 | 0.995481 | 0.992638 |
| [n9](../motifs/unseen/n9.py) | bytes | p8 | 0 | 0 | 1.05485 | 1.10715 | 0.940372 | 0.887982 |
| [n9](../motifs/unseen/n9.py) | bytes | repeat | 0 | 0 | 1.09482 | 1.10617 | 1.03996 | 0.980697 |
| [n9](../motifs/unseen/n9.py) | bytes | uniform | 1 | 1 | 0.877715 | 1.12837 | 0.820916 | 0.935692 |
| [n10](../motifs/unseen/n10.py) | bytes | damaged | 0 | 0 | 1.12352 | 1.14951 | 1.02027 | 1.03203 |
| [n10](../motifs/unseen/n10.py) | bytes | p1 | 0 | 0 | 0.955415 | 0.936207 | 0.980662 | 0.950852 |
| [n10](../motifs/unseen/n10.py) | bytes | p2 | 0 | 0 | 1.11667 | 1.15028 | 1.01884 | 1.00171 |
| [n10](../motifs/unseen/n10.py) | bytes | p3 | 0 | 0 | 1.10239 | 1.11364 | 1.04417 | 1.0016 |
| [n10](../motifs/unseen/n10.py) | bytes | p4 | 0 | 0 | 1.01088 | 1.02305 | 1.00223 | 0.972742 |
| [n10](../motifs/unseen/n10.py) | bytes | p5 | 0 | 0 | 1.13953 | 1.15499 | 1.06149 | 1.00296 |
| [n10](../motifs/unseen/n10.py) | bytes | p6 | 0 | 0 | 1.05859 | 1.19187 | 0.985976 | 0.96267 |
| [n10](../motifs/unseen/n10.py) | bytes | p7 | 0 | 0 | 0.986001 | 0.936676 | 0.966154 | 0.983495 |
| [n10](../motifs/unseen/n10.py) | bytes | p8 | 0 | 0 | 1.02384 | 1.02125 | 0.998741 | 0.961775 |
| [n10](../motifs/unseen/n10.py) | bytes | repeat | 0 | 0 | 1.18553 | 1.20869 | 1.07323 | 0.975527 |
| [n10](../motifs/unseen/n10.py) | bytes | uniform | 0 | 0 | 1.02405 | 1.04157 | 0.997953 | 0.996599 |
| [n11](../motifs/unseen/n11.py) | bytes | damaged | 0 | 0 | 1.16789 | 1.19179 | 1.08269 | 1.01668 |
| [n11](../motifs/unseen/n11.py) | bytes | p1 | 0 | 0 | 1.18088 | 1.23481 | 0.970312 | 0.992338 |
| [n11](../motifs/unseen/n11.py) | bytes | p2 | 0 | 0 | 1.1555 | 1.20194 | 0.973628 | 0.963294 |
| [n11](../motifs/unseen/n11.py) | bytes | p3 | 0 | 0 | 1.1093 | 1.13653 | 1.02617 | 0.926228 |
| [n11](../motifs/unseen/n11.py) | bytes | p4 | 0 | 1 | 0.618888 | 0.990967 | 0.543611 | 0.923025 |
| [n11](../motifs/unseen/n11.py) | bytes | p5 | 0 | 0 | 1.10415 | 1.15609 | 0.998145 | 0.948286 |
| [n11](../motifs/unseen/n11.py) | bytes | p6 | 1 | 1 | 0.59323 | 1.20364 | 0.513474 | 0.919516 |
| [n11](../motifs/unseen/n11.py) | bytes | p7 | 0 | 0 | 1.07439 | 1.11402 | 1.00074 | 0.990629 |
| [n11](../motifs/unseen/n11.py) | bytes | p8 | 0 | 1 | 0.636282 | 1.16799 | 0.540791 | 0.978154 |
| [n11](../motifs/unseen/n11.py) | bytes | repeat | 0 | 0 | 1.15498 | 1.16014 | 1.08311 | 0.99774 |
| [n11](../motifs/unseen/n11.py) | bytes | uniform | 1 | 1 | 0.839579 | 1.19656 | 0.763672 | 0.963302 |
| [n12](../motifs/unseen/n12.py) | bytes | damaged | 0 | 0 | 1.0193 | 1.01048 | 1.00618 | 0.990354 |
| [n12](../motifs/unseen/n12.py) | bytes | p1 | 0 | 0 | 1.06719 | 0.98861 | 1.11629 | 0.963185 |
| [n12](../motifs/unseen/n12.py) | bytes | p2 | 0 | 0 | 1.05425 | 1.08668 | 0.994199 | 0.860307 |
| [n12](../motifs/unseen/n12.py) | bytes | p3 | 0 | 0 | 1.20286 | 1.21343 | 1.14904 | 1.00364 |
| [n12](../motifs/unseen/n12.py) | bytes | p4 | 0 | 0 | 1.06456 | 1.16236 | 1.00272 | 0.855332 |
| [n12](../motifs/unseen/n12.py) | bytes | p5 | 0 | 0 | 1.16101 | 1.26281 | 1.04318 | 0.984023 |
| [n12](../motifs/unseen/n12.py) | bytes | p6 | 0 | 0 | 1.00614 | 1.17508 | 0.955262 | 0.982497 |
| [n12](../motifs/unseen/n12.py) | bytes | p7 | 0 | 0 | 1.09424 | 1.11327 | 0.994752 | 0.944273 |
| [n12](../motifs/unseen/n12.py) | bytes | p8 | 0 | 0 | 1.12293 | 1.20466 | 0.980461 | 0.97361 |
| [n12](../motifs/unseen/n12.py) | bytes | repeat | 0 | 0 | 1.09269 | 1.08777 | 1.05028 | 0.956626 |
| [n12](../motifs/unseen/n12.py) | bytes | uniform | 1 | 1 | 0.895245 | 1.28486 | 0.837502 | 0.994353 |
