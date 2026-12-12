# Nested requests after edits with one fixed choice

The [development recording](development.json) selected **F**. All test runs kept this [choice](choice.json). The [plan](PLAN.md) fixes the comparison and the split. Each number below uses the median of 8 measured whole streams, excluding one warm pass. Setup of a new instance, every response and release of the instance are included. All times are ms.

## Sums of stream medians

Direct takes the faster full computation separately for each stream. Fixed picks one of A to F with hindsight for this recording. Oracle picks the best of A to F separately per stream. A ratio below 1 is a loss for the selected method.

| Split and Python | Direct | A | F | Fixed | Oracle | Direct / F | A / F |
|---|---:|---:|---:|---:|---:|---:|---:|
| [development 3.13.18](development.json) | 83.350 | 151.675 | 63.899 | F 63.899 | 58.394 | 1.304× | 2.374× |
| [test 3.13.18](test-313.json) | 263.795 | 431.918 | 175.463 | F 175.463 | 163.953 | 1.503× | 2.462× |
| [test 3.15.3](test-315.json) | 224.033 | 384.812 | 155.344 | F 155.344 | 144.351 | 1.442× | 2.477× |

## Streams won by F

Faster means strictly lower median. The last column includes ties. The same application and seed occur on multiple interpreters.

| Split and Python | Streams | Faster than direct | Faster than A | Best of A–F |
|---|---:|---:|---:|---:|
| [development 3.13.18](development.json) | 10 | 9 | 7 | 4 |
| [test 3.13.18](test-313.json) | 24 | 24 | 20 | 12 |
| [test 3.15.3](test-315.json) | 24 | 24 | 16 | 12 |

## Per-stream medians

Each stream name links to its generator and description. The timing files above contain the complete order, raw clocks and fingerprints. These comparisons share a host and application families.

### Development 3.13.18

| Case and seed | Memo | Slots | A | B | C | D | E | F | Fastest candidate | Direct / F |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [editor-preview](I/README.md) 753469 | 7.913 | 7.117 | 1.802 | 2.240 | 1.587 | 1.587 | 2.113 | 3.287 | D | 2.17× |
| [release-matrix](I/README.md) 753469 | 10.214 | 8.578 | 22.747 | 20.521 | 11.876 | 14.712 | 10.108 | 12.926 | E | 0.66× |
| [j-catering-board](J/README.md) 753469 | 5.623 | 4.538 | 1.156 | 1.827 | 1.218 | 1.102 | 1.642 | 1.114 | D | 4.07× |
| [j-dispatch-packs](J/README.md) 753469 | 10.117 | 8.301 | 27.518 | 23.129 | 10.161 | 9.124 | 12.126 | 8.130 | F | 1.02× |
| [campaign-spotlight](K/README.md) 753469 | 11.099 | 8.972 | 16.467 | 14.099 | 11.726 | 8.734 | 9.065 | 7.198 | F | 1.25× |
| [ticket-triage](K/README.md) 753469 | 8.704 | 7.422 | 2.333 | 2.652 | 2.333 | 1.826 | 2.578 | 1.868 | D | 3.97× |
| [park-power-options](L/README.md) 753469 | 5.384 | 4.039 | 0.791 | 1.450 | 0.874 | 0.873 | 1.282 | 1.001 | A | 4.04× |
| [renewable-event-budget](L/README.md) 753469 | 24.818 | 22.585 | 69.309 | 53.602 | 32.071 | 35.431 | 49.217 | 22.080 | F | 1.02× |
| [cup-scoreboard](M/README.md) 753469 | 8.552 | 6.988 | 0.937 | 2.387 | 1.195 | 1.405 | 2.208 | 1.659 | A | 4.21× |
| [meet-seeding](M/README.md) 753469 | 5.518 | 4.809 | 8.615 | 7.524 | 7.721 | 5.683 | 6.684 | 4.636 | F | 1.04× |

### Test 3.13.18

| Case and seed | Memo | Slots | A | B | C | D | E | F | Fastest candidate | Direct / F |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [bottling-orders](N/README.md) 613939 | 7.046 | 5.888 | 18.055 | 15.538 | 7.304 | 6.525 | 8.334 | 5.579 | F | 1.06× |
| [bottling-orders](N/README.md) 928817 | 7.225 | 6.054 | 18.619 | 15.862 | 7.444 | 6.586 | 8.609 | 5.737 | F | 1.06× |
| [kitchen-quotes](N/README.md) 613939 | 12.305 | 10.255 | 2.925 | 3.385 | 2.355 | 2.269 | 3.605 | 2.525 | D | 4.06× |
| [kitchen-quotes](N/README.md) 928817 | 12.306 | 10.230 | 2.975 | 3.347 | 2.323 | 2.284 | 3.713 | 2.603 | D | 3.93× |
| [cafe-menu](O/README.md) 613939 | 6.506 | 5.781 | 2.081 | 2.477 | 1.716 | 1.868 | 2.621 | 1.766 | C | 3.27× |
| [cafe-menu](O/README.md) 928817 | 5.986 | 5.419 | 1.947 | 2.285 | 1.546 | 1.760 | 2.471 | 1.616 | C | 3.35× |
| [rail-preview](O/README.md) 613939 | 9.020 | 8.433 | 19.812 | 17.384 | 11.005 | 13.955 | 9.465 | 8.163 | F | 1.03× |
| [rail-preview](O/README.md) 928817 | 8.952 | 8.348 | 19.665 | 17.200 | 11.161 | 13.767 | 9.678 | 8.070 | F | 1.03× |
| [canvas-extent](P/README.md) 613939 | 12.863 | 11.123 | 2.653 | 2.840 | 2.488 | 2.065 | 2.925 | 4.311 | D | 2.58× |
| [canvas-extent](P/README.md) 928817 | 13.222 | 11.433 | 2.694 | 2.882 | 2.526 | 2.076 | 2.975 | 4.412 | D | 2.59× |
| [inspector-reflow](P/README.md) 613939 | 10.773 | 9.905 | 22.760 | 21.235 | 12.340 | 14.418 | 11.277 | 8.641 | F | 1.15× |
| [inspector-reflow](P/README.md) 928817 | 10.904 | 10.003 | 23.455 | 21.844 | 12.652 | 14.770 | 11.506 | 8.915 | F | 1.12× |
| [airport-arrivals](Q/README.md) 613939 | 16.095 | 15.300 | 9.080 | 6.546 | 4.589 | 6.392 | 10.169 | 5.968 | C | 2.56× |
| [airport-arrivals](Q/README.md) 928817 | 15.781 | 15.198 | 8.304 | 6.058 | 4.140 | 5.965 | 10.055 | 5.584 | C | 2.72× |
| [evening-deadlines](Q/README.md) 613939 | 23.968 | 22.757 | 60.159 | 42.204 | 23.038 | 22.164 | 40.036 | 20.983 | F | 1.08× |
| [evening-deadlines](Q/README.md) 928817 | 23.880 | 22.600 | 59.653 | 43.058 | 23.038 | 22.247 | 39.884 | 21.023 | F | 1.07× |
| [listing-import-checks](R/README.md) 613939 | 19.063 | 16.254 | 43.552 | 40.424 | 18.429 | 16.763 | 18.245 | 14.903 | F | 1.09× |
| [listing-import-checks](R/README.md) 928817 | 18.829 | 16.137 | 43.047 | 39.898 | 18.393 | 16.695 | 18.091 | 14.937 | F | 1.08× |
| [member-delivery-checks](R/README.md) 613939 | 11.172 | 9.670 | 1.034 | 1.912 | 1.169 | 1.286 | 1.744 | 1.295 | A | 7.47× |
| [member-delivery-checks](R/README.md) 928817 | 11.493 | 10.027 | 1.068 | 1.989 | 1.206 | 1.320 | 1.826 | 1.353 | A | 7.41× |
| [desk-assembly-quotes](S/README.md) 613939 | 10.133 | 8.850 | 8.322 | 6.177 | 5.672 | 4.796 | 7.655 | 6.390 | D | 1.38× |
| [desk-assembly-quotes](S/README.md) 928817 | 10.292 | 8.813 | 8.445 | 6.040 | 5.593 | 4.865 | 7.147 | 6.133 | D | 1.44× |
| [garment-shift-plans](S/README.md) 613939 | 9.005 | 7.659 | 25.764 | 20.648 | 12.895 | 15.456 | 14.638 | 7.296 | F | 1.05× |
| [garment-shift-plans](S/README.md) 928817 | 8.917 | 7.659 | 25.852 | 20.527 | 12.885 | 15.462 | 14.563 | 7.260 | F | 1.05× |

### Test 3.15.3

| Case and seed | Memo | Slots | A | B | C | D | E | F | Fastest candidate | Direct / F |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [bottling-orders](N/README.md) 613939 | 6.524 | 5.654 | 16.110 | 14.940 | 6.559 | 5.975 | 7.691 | 5.297 | F | 1.07× |
| [bottling-orders](N/README.md) 928817 | 6.548 | 5.673 | 15.990 | 15.057 | 6.602 | 5.969 | 7.686 | 5.376 | F | 1.06× |
| [kitchen-quotes](N/README.md) 613939 | 10.051 | 8.386 | 2.405 | 3.197 | 2.083 | 2.195 | 3.405 | 2.522 | C | 3.32× |
| [kitchen-quotes](N/README.md) 928817 | 10.039 | 8.300 | 2.425 | 3.144 | 2.039 | 2.201 | 3.418 | 2.530 | C | 3.28× |
| [cafe-menu](O/README.md) 613939 | 5.083 | 4.854 | 1.643 | 2.238 | 1.468 | 1.796 | 2.269 | 1.653 | C | 2.94× |
| [cafe-menu](O/README.md) 928817 | 5.024 | 4.783 | 1.628 | 2.163 | 1.410 | 1.776 | 2.276 | 1.630 | C | 2.93× |
| [rail-preview](O/README.md) 613939 | 7.618 | 7.570 | 17.955 | 16.035 | 9.888 | 12.963 | 8.505 | 7.433 | F | 1.02× |
| [rail-preview](O/README.md) 928817 | 7.594 | 7.535 | 17.938 | 15.924 | 10.103 | 12.993 | 8.791 | 7.376 | F | 1.02× |
| [canvas-extent](P/README.md) 613939 | 10.181 | 9.433 | 2.171 | 2.625 | 2.121 | 1.954 | 2.670 | 3.925 | D | 2.40× |
| [canvas-extent](P/README.md) 928817 | 10.510 | 9.740 | 2.271 | 2.749 | 2.198 | 2.010 | 2.804 | 4.070 | D | 2.39× |
| [inspector-reflow](P/README.md) 613939 | 9.342 | 9.113 | 20.982 | 19.461 | 11.330 | 13.676 | 10.395 | 7.990 | F | 1.14× |
| [inspector-reflow](P/README.md) 928817 | 9.466 | 9.256 | 21.781 | 20.265 | 11.599 | 13.994 | 10.546 | 8.275 | F | 1.12× |
| [airport-arrivals](Q/README.md) 613939 | 11.295 | 11.002 | 7.348 | 5.964 | 4.106 | 5.690 | 8.301 | 5.396 | C | 2.04× |
| [airport-arrivals](Q/README.md) 928817 | 11.246 | 10.899 | 6.747 | 5.462 | 3.690 | 5.236 | 8.157 | 5.094 | C | 2.14× |
| [evening-deadlines](Q/README.md) 613939 | 17.578 | 17.376 | 52.468 | 38.771 | 17.563 | 16.858 | 35.821 | 15.930 | F | 1.09× |
| [evening-deadlines](Q/README.md) 928817 | 17.907 | 17.570 | 52.887 | 39.124 | 17.682 | 17.024 | 36.114 | 16.119 | F | 1.09× |
| [listing-import-checks](R/README.md) 613939 | 16.030 | 14.901 | 39.419 | 38.271 | 16.371 | 15.239 | 16.100 | 13.696 | F | 1.09× |
| [listing-import-checks](R/README.md) 928817 | 16.036 | 14.543 | 38.539 | 39.557 | 16.738 | 15.399 | 16.018 | 13.775 | F | 1.06× |
| [member-delivery-checks](R/README.md) 613939 | 9.328 | 8.526 | 0.868 | 1.886 | 1.115 | 1.360 | 1.651 | 1.303 | A | 6.54× |
| [member-delivery-checks](R/README.md) 928817 | 9.854 | 9.023 | 0.940 | 2.051 | 1.202 | 1.442 | 1.769 | 1.411 | A | 6.39× |
| [desk-assembly-quotes](S/README.md) 613939 | 8.926 | 8.234 | 7.829 | 6.265 | 5.497 | 4.878 | 7.317 | 6.042 | D | 1.36× |
| [desk-assembly-quotes](S/README.md) 928817 | 8.987 | 8.431 | 7.781 | 5.895 | 5.354 | 4.872 | 6.879 | 5.734 | D | 1.47× |
| [garment-shift-plans](S/README.md) 613939 | 7.856 | 6.758 | 23.857 | 20.322 | 11.394 | 14.869 | 13.917 | 6.505 | F | 1.04× |
| [garment-shift-plans](S/README.md) 928817 | 7.484 | 6.471 | 22.831 | 19.424 | 10.978 | 14.104 | 13.171 | 6.261 | F | 1.03× |

## Primary test cases

Requests count all answers in order, including duplicates. Writes include unchanged assignments. The two direct methods always made the same number of calls. Counts come from separate replays.

| Case | Inputs | Questions | Frames | Writes | Requests | Memo calls | A calls | F calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| N/bottling-orders/613939 | 290 | 207 | 96 | 18,413 | 3,768 | 15,369 | 15,363 | 15,369 |
| N/bottling-orders/928817 | 290 | 207 | 96 | 18,413 | 3,768 | 15,369 | 15,364 | 15,369 |
| N/kitchen-quotes/613939 | 464 | 528 | 96 | 157 | 6,088 | 33,379 | 2,261 | 3,103 |
| N/kitchen-quotes/928817 | 464 | 528 | 96 | 157 | 6,088 | 33,048 | 2,245 | 3,114 |
| O/cafe-menu/613939 | 142 | 343 | 120 | 94 | 8,732 | 13,828 | 1,637 | 1,704 |
| O/cafe-menu/928817 | 142 | 343 | 120 | 94 | 8,732 | 13,857 | 1,637 | 1,700 |
| O/rail-preview/613939 | 448 | 418 | 108 | 180 | 14,040 | 17,166 | 16,819 | 17,076 |
| O/rail-preview/928817 | 448 | 418 | 108 | 180 | 14,040 | 17,094 | 16,728 | 16,993 |
| P/canvas-extent/613939 | 540 | 474 | 120 | 108 | 4,632 | 28,080 | 1,706 | 7,445 |
| P/canvas-extent/928817 | 540 | 474 | 120 | 108 | 4,632 | 28,080 | 1,718 | 7,445 |
| P/inspector-reflow/613939 | 173 | 268 | 100 | 533 | 9,600 | 23,907 | 16,848 | 18,974 |
| P/inspector-reflow/928817 | 173 | 268 | 100 | 533 | 9,600 | 23,905 | 17,581 | 19,653 |
| Q/airport-arrivals/613939 | 232 | 428 | 96 | 163 | 7,902 | 25,897 | 4,826 | 4,871 |
| Q/airport-arrivals/928817 | 232 | 428 | 96 | 177 | 7,902 | 25,791 | 4,470 | 4,550 |
| Q/evening-deadlines/613939 | 320 | 524 | 80 | 14,075 | 9,363 | 28,393 | 21,899 | 22,544 |
| Q/evening-deadlines/928817 | 320 | 524 | 80 | 14,075 | 9,363 | 28,352 | 21,908 | 22,533 |
| R/listing-import-checks/613939 | 384 | 576 | 96 | 29,214 | 9,861 | 43,146 | 41,740 | 43,106 |
| R/listing-import-checks/928817 | 384 | 576 | 96 | 29,162 | 9,762 | 43,100 | 41,680 | 43,053 |
| R/member-delivery-checks/613939 | 512 | 848 | 120 | 106 | 7,955 | 23,893 | 865 | 987 |
| R/member-delivery-checks/928817 | 512 | 848 | 120 | 106 | 7,955 | 24,878 | 890 | 1,044 |
| S/desk-assembly-quotes/613939 | 120 | 1,006 | 96 | 82 | 6,956 | 23,963 | 6,813 | 16,131 |
| S/desk-assembly-quotes/928817 | 120 | 1,006 | 96 | 82 | 6,956 | 24,051 | 6,916 | 14,839 |
| S/garment-shift-plans/613939 | 462 | 352 | 96 | 20,385 | 10,080 | 20,322 | 20,322 | 20,322 |
| S/garment-shift-plans/928817 | 462 | 352 | 96 | 20,382 | 10,080 | 20,213 | 20,213 | 20,213 |
