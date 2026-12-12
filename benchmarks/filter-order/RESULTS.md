# Three filters in any order

[Plan and code](README.md) · [Interpretation](SUMMARY.md) · [Audit](review/README.md)

All times are medians of 20 full calls. A ratio divides the comparison time by the method time. Above one means faster. GM gives each batch equal weight on a log scale. W/T/L counts strict wins, exact ties and losses. Median and worst are ratios over batches. The six numbered methods use fixed orders. Best takes their minimum time separately for each batch.

A was selected on the first selection seed alone. Both final runs and both source runs keep A, even when another automatic method scored higher. Totals add one median from each case. The order minimizing the sum can differ from the order maximizing the geometric mean.

## Final with seed 431203

[Raw timings](final.json) · 6 batches · CPython 3.15.3 on arm64 Darwin. The highest automatic score here belongs to **B**. The locked method is **A**.

| Method | Total ms | GM vs 123 | W/T/L | GM vs best | W/T/L | Median vs best | Worst vs best |
|---|---:|---:|---:|---:|---:|---:|---:|
| 123 | 18.291 | 1.000000 | 0/6/0 | 0.808327 | 0/1/5 | 0.9068 | 0.4118 |
| 132 | 19.571 | 0.951183 | 4/0/2 | 0.768867 | 0/1/5 | 0.9237 | 0.4279 |
| 213 | 17.998 | 0.997397 | 2/0/4 | 0.806223 | 0/1/5 | 0.8858 | 0.5782 |
| 231 | 19.263 | 0.965452 | 2/0/4 | 0.780401 | 0/0/6 | 0.8199 | 0.6003 |
| 312 | 20.273 | 0.957360 | 4/0/2 | 0.773860 | 0/2/4 | 0.8498 | 0.4275 |
| 321 | 20.579 | 0.949258 | 3/0/3 | 0.767311 | 0/1/5 | 0.8473 | 0.4223 |
| pilot | 17.191 | 0.996696 | 3/0/3 | 0.805657 | 0/0/6 | 0.9425 | 0.5501 |
| **A** | 14.886 | 1.183456 | 3/0/3 | 0.956620 | 0/0/6 | 0.9675 | 0.8758 |
| B | 13.894 | 1.214642 | 4/0/2 | 0.981828 | 2/0/4 | 0.9230 | 0.8583 |
| F | 15.078 | 1.146964 | 3/0/3 | 0.927122 | 1/0/5 | 0.9749 | 0.7801 |

The single order with the smallest total is **213** at 17.998 ms. The best fixed order per case totals 14.554 ms. For A, ratios of totals are 1.2287× vs original, 1.2091× vs the single order and 0.9777× vs the per-case choice.

| Batch | Rows | Kept | 123 µs | Order | Best µs | A µs | vs 123 | vs best |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| h-rail | 9000 | 1114 | 4579.35 | 321 | 1885.75 | 1951.31 | 2.3468 | 0.9664 |
| h-rooms | 8500 | 2574 | 2339.12 | 132 | 1946.27 | 1999.31 | 1.1700 | 0.9735 |
| h-vans | 9000 | 1884 | 2725.71 | 213 | 2699.38 | 2787.13 | 0.9780 | 0.9685 |
| o-rover | 144 | 21 | 21.35 | 312 | 19.69 | 22.48 | 0.9500 | 0.8758 |
| o-parcels | 4608 | 760 | 5741.17 | 312 | 5119.27 | 5128.06 | 1.1196 | 0.9983 |
| o-spindle | 8192 | 1885 | 2883.87 | 123 | 2883.87 | 2997.75 | 0.9620 | 0.9620 |

## Final with seed 913439

[Raw timings](final-repeat.json) · 6 batches · CPython 3.15.3 on arm64 Darwin. The highest automatic score here belongs to **B**. The locked method is **A**.

| Method | Total ms | GM vs 123 | W/T/L | GM vs best | W/T/L | Median vs best | Worst vs best |
|---|---:|---:|---:|---:|---:|---:|---:|
| 123 | 18.184 | 1.000000 | 0/6/0 | 0.796754 | 0/1/5 | 0.8831 | 0.4063 |
| 132 | 19.482 | 0.961017 | 4/0/2 | 0.765694 | 0/1/5 | 0.9256 | 0.4221 |
| 213 | 18.004 | 0.997436 | 3/0/3 | 0.794711 | 0/1/5 | 0.8736 | 0.5711 |
| 231 | 19.258 | 0.962005 | 2/0/4 | 0.766481 | 0/0/6 | 0.8180 | 0.5912 |
| 312 | 20.036 | 0.970358 | 4/0/2 | 0.773137 | 0/2/4 | 0.8503 | 0.4199 |
| 321 | 20.480 | 0.952167 | 3/0/3 | 0.758643 | 0/1/5 | 0.8333 | 0.4141 |
| pilot | 15.131 | 1.096587 | 3/0/3 | 0.873710 | 0/0/6 | 0.9626 | 0.5564 |
| **A** | 14.641 | 1.203369 | 3/0/3 | 0.958789 | 0/0/6 | 0.9727 | 0.8767 |
| B | 13.807 | 1.234960 | 4/0/2 | 0.983959 | 2/0/4 | 0.9679 | 0.8408 |
| F | 14.250 | 1.203849 | 3/0/3 | 0.959171 | 1/0/5 | 0.9805 | 0.8150 |

The single order with the smallest total is **213** at 18.004 ms. The best fixed order per case totals 14.321 ms. For A, ratios of totals are 1.2420× vs original, 1.2297× vs the single order and 0.9781× vs the per-case choice.

| Batch | Rows | Kept | 123 µs | Order | Best µs | A µs | vs 123 | vs best |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| h-rail | 9000 | 1152 | 4629.10 | 321 | 1880.62 | 1937.88 | 2.3888 | 0.9705 |
| h-rooms | 8500 | 2619 | 2304.00 | 132 | 1877.02 | 1918.46 | 1.2010 | 0.9784 |
| h-vans | 9000 | 1837 | 2718.73 | 213 | 2694.48 | 2763.63 | 0.9838 | 0.9750 |
| o-rover | 144 | 20 | 21.31 | 312 | 18.81 | 21.46 | 0.9932 | 0.8767 |
| o-parcels | 4608 | 713 | 5675.27 | 312 | 5014.54 | 5069.27 | 1.1195 | 0.9892 |
| o-spindle | 8192 | 1830 | 2835.54 | 123 | 2835.54 | 2930.27 | 0.9677 | 0.9677 |

## Source with seed 431203

[Raw timings](source.json) · 3 batches · CPython 3.15.3 on arm64 Darwin. The highest automatic score here belongs to **A**. The locked method is **A**.

| Method | Total ms | GM vs 123 | W/T/L | GM vs best | W/T/L | Median vs best | Worst vs best |
|---|---:|---:|---:|---:|---:|---:|---:|
| 123 | 62.375 | 1.000000 | 0/3/0 | 0.614452 | 0/1/2 | 0.9620 | 0.2411 |
| 132 | 61.718 | 0.686607 | 2/0/1 | 0.421888 | 0/1/2 | 0.3091 | 0.2429 |
| 213 | 79.330 | 1.152007 | 1/0/2 | 0.707853 | 0/0/3 | 0.7690 | 0.5558 |
| 231 | 81.051 | 0.730029 | 1/0/2 | 0.448568 | 0/0/3 | 0.5551 | 0.2077 |
| 312 | 61.872 | 0.482848 | 1/0/2 | 0.296687 | 0/0/3 | 0.5496 | 0.0516 |
| 321 | 88.372 | 0.494689 | 1/0/2 | 0.303963 | 0/1/2 | 0.5426 | 0.0518 |
| pilot | 47.915 | 1.453366 | 1/0/2 | 0.893024 | 0/0/3 | 0.9528 | 0.7769 |
| **A** | 45.568 | 1.563904 | 2/0/1 | 0.960945 | 1/0/2 | 0.9595 | 0.9133 |
| B | 46.612 | 1.531312 | 2/0/1 | 0.940918 | 0/0/3 | 0.9196 | 0.9182 |
| F | 47.299 | 1.510244 | 2/0/1 | 0.927973 | 0/0/3 | 0.9649 | 0.8559 |

The single order with the smallest total is **132** at 61.718 ms. The best fixed order per case totals 45.591 ms. For A, ratios of totals are 1.3688× vs original, 1.3544× vs the single order and 1.0005× vs the per-case choice.

| Batch | Rows | Kept | 123 µs | Order | Best µs | A µs | vs 123 | vs best |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| s-signatures | 63626 | 195 | 20022.67 | 321 | 4828.27 | 5286.56 | 3.7875 | 0.9133 |
| s-timings | 6687 | 11 | 481.94 | 123 | 481.94 | 502.29 | 0.9595 | 0.9595 |
| s-wordy | 70313 | 18378 | 41870.48 | 132 | 40281.27 | 39779.60 | 1.0526 | 1.0126 |

## Source with seed 913439

[Raw timings](source-repeat.json) · 3 batches · CPython 3.15.3 on arm64 Darwin. The highest automatic score here belongs to **A**. The locked method is **A**.

| Method | Total ms | GM vs 123 | W/T/L | GM vs best | W/T/L | Median vs best | Worst vs best |
|---|---:|---:|---:|---:|---:|---:|---:|
| 123 | 61.971 | 1.000000 | 0/3/0 | 0.619144 | 0/1/2 | 0.9772 | 0.2429 |
| 132 | 61.922 | 0.684241 | 2/0/1 | 0.423644 | 0/1/2 | 0.3104 | 0.2449 |
| 213 | 77.979 | 1.154155 | 1/0/2 | 0.714588 | 0/0/3 | 0.7683 | 0.5715 |
| 231 | 80.791 | 0.726994 | 1/0/2 | 0.450114 | 0/0/3 | 0.5622 | 0.2076 |
| 312 | 63.086 | 0.477645 | 1/0/2 | 0.295731 | 0/0/3 | 0.5556 | 0.0516 |
| 321 | 87.816 | 0.493633 | 1/0/2 | 0.305630 | 0/1/2 | 0.5515 | 0.0518 |
| pilot | 45.918 | 1.461365 | 2/0/1 | 0.904796 | 1/0/2 | 0.9624 | 0.7625 |
| **A** | 45.953 | 1.474216 | 2/0/1 | 0.912753 | 1/0/2 | 0.9287 | 0.8090 |
| B | 46.377 | 1.469185 | 2/0/1 | 0.909637 | 1/0/2 | 0.9209 | 0.8007 |
| F | 47.292 | 1.462488 | 1/0/2 | 0.905491 | 0/0/3 | 0.9731 | 0.7830 |

The single order with the smallest total is **132** at 61.922 ms. The best fixed order per case totals 45.956 ms. For A, ratios of totals are 1.3486× vs original, 1.3475× vs the single order and 1.0001× vs the per-case choice.

| Batch | Rows | Kept | 123 µs | Order | Best µs | A µs | vs 123 | vs best |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| s-signatures | 63626 | 195 | 19897.19 | 321 | 4832.81 | 5203.94 | 3.8235 | 0.9287 |
| s-timings | 6687 | 11 | 480.77 | 123 | 480.77 | 594.29 | 0.8090 | 0.8090 |
| s-wordy | 70313 | 18378 | 41592.75 | 132 | 40642.92 | 40154.35 | 1.0358 | 1.0122 |

## Selection with seed 431203

[Raw timings](selection.json) · 12 batches · CPython 3.15.3 on arm64 Darwin. The highest automatic score here belongs to **A**. The locked method is **A**.

| Method | Total ms | GM vs 123 | W/T/L | GM vs best | W/T/L | Median vs best | Worst vs best |
|---|---:|---:|---:|---:|---:|---:|---:|
| 123 | 48.931 | 1.000000 | 0/12/0 | 0.649304 | 0/2/10 | 0.9295 | 0.1463 |
| 132 | 52.081 | 0.895789 | 5/0/7 | 0.581640 | 0/3/9 | 0.6438 | 0.1475 |
| 213 | 44.948 | 0.969842 | 7/0/5 | 0.629722 | 0/2/10 | 0.7943 | 0.2046 |
| 231 | 39.519 | 1.027287 | 5/0/7 | 0.667022 | 0/2/10 | 0.7251 | 0.2129 |
| 312 | 43.265 | 0.956660 | 5/0/7 | 0.621163 | 0/0/12 | 0.7192 | 0.2530 |
| 321 | 42.787 | 0.981993 | 4/0/8 | 0.637612 | 0/3/9 | 0.8793 | 0.2199 |
| pilot | 31.844 | 1.223886 | 6/0/6 | 0.794674 | 0/0/12 | 0.9314 | 0.4348 |
| **A** | 27.620 | 1.480204 | 7/0/5 | 0.961103 | 0/0/12 | 0.9741 | 0.8315 |
| B | 26.465 | 1.479688 | 8/0/4 | 0.960768 | 1/0/11 | 0.9476 | 0.8035 |
| F | 28.902 | 1.409538 | 8/0/4 | 0.915219 | 3/0/9 | 0.9793 | 0.4361 |

The single order with the smallest total is **231** at 39.519 ms. The best fixed order per case totals 26.938 ms. For A, ratios of totals are 1.7716× vs original, 1.4308× vs the single order and 0.9753× vs the per-case choice.

| Batch | Rows | Kept | 123 µs | Order | Best µs | A µs | vs 123 | vs best |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| c-service-feed | 10800 | 750 | 2914.19 | 213 | 2854.00 | 2909.19 | 1.0017 | 0.9810 |
| c-export-stalls | 10800 | 1381 | 6710.56 | 231 | 2925.88 | 2947.92 | 2.2764 | 0.9925 |
| c-shift-handoff | 36 | 5 | 8.69 | 123 | 8.69 | 9.12 | 0.9521 | 0.9521 |
| g-frames | 896 | 69 | 6721.12 | 321 | 983.48 | 991.17 | 6.7810 | 0.9922 |
| g-notes | 2048 | 269 | 1704.08 | 213 | 1616.52 | 1731.50 | 0.9842 | 0.9336 |
| g-labels | 320 | 320 | 4536.08 | 132 | 4525.21 | 4548.56 | 0.9973 | 0.9949 |
| n-pump | 20000 | 545 | 1058.08 | 123 | 1058.08 | 1108.48 | 0.9545 | 0.9545 |
| n-weighing | 5000 | 812 | 6063.52 | 321 | 2730.85 | 2823.77 | 2.1473 | 0.9671 |
| n-stage | 7200 | 1849 | 5271.56 | 231 | 5266.62 | 5319.71 | 0.9909 | 0.9900 |
| r-pages | 8000 | 863 | 525.52 | 132 | 478.40 | 497.10 | 1.0572 | 0.9624 |
| r-returns | 3600 | 275 | 1331.54 | 132 | 1100.73 | 1323.75 | 1.0059 | 0.8315 |
| r-notices | 4200 | 326 | 12085.98 | 321 | 3389.73 | 3409.38 | 3.5449 | 0.9942 |

## Selection with seed 913439

[Raw timings](selection-repeat.json) · 12 batches · CPython 3.15.3 on arm64 Darwin. The highest automatic score here belongs to **F**. The locked method is **A**.

| Method | Total ms | GM vs 123 | W/T/L | GM vs best | W/T/L | Median vs best | Worst vs best |
|---|---:|---:|---:|---:|---:|---:|---:|
| 123 | 48.914 | 1.000000 | 0/12/0 | 0.640515 | 0/4/8 | 0.9376 | 0.1178 |
| 132 | 52.334 | 0.885754 | 5/0/7 | 0.567338 | 0/2/10 | 0.6251 | 0.1190 |
| 213 | 45.287 | 0.956672 | 6/0/6 | 0.612763 | 0/2/10 | 0.7946 | 0.1594 |
| 231 | 39.424 | 1.027702 | 4/0/8 | 0.658258 | 0/1/11 | 0.7058 | 0.2016 |
| 312 | 43.310 | 0.956467 | 4/0/8 | 0.612631 | 0/0/12 | 0.7195 | 0.2448 |
| 321 | 42.742 | 0.986121 | 5/0/7 | 0.631625 | 0/3/9 | 0.8776 | 0.2042 |
| pilot | 31.962 | 1.208712 | 5/0/7 | 0.774198 | 0/0/12 | 0.8909 | 0.4209 |
| **A** | 27.881 | 1.480475 | 6/0/6 | 0.948266 | 0/0/12 | 0.9729 | 0.8354 |
| B | 26.525 | 1.475256 | 7/0/5 | 0.944923 | 1/0/11 | 0.9480 | 0.8116 |
| F | 26.859 | 1.515720 | 9/0/3 | 0.970841 | 4/0/8 | 0.9892 | 0.8617 |

The single order with the smallest total is **231** at 39.424 ms. The best fixed order per case totals 26.722 ms. For A, ratios of totals are 1.7544× vs original, 1.4140× vs the single order and 0.9584× vs the per-case choice.

| Batch | Rows | Kept | 123 µs | Order | Best µs | A µs | vs 123 | vs best |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| c-service-feed | 10800 | 735 | 3024.48 | 213 | 2949.40 | 3001.79 | 1.0076 | 0.9825 |
| c-export-stalls | 10800 | 1418 | 6542.62 | 231 | 2876.25 | 2956.10 | 2.2133 | 0.9730 |
| c-shift-handoff | 36 | 8 | 7.81 | 123 | 7.81 | 8.17 | 0.9567 | 0.9567 |
| g-frames | 896 | 49 | 6664.98 | 321 | 785.29 | 790.60 | 8.4302 | 0.9933 |
| g-notes | 2048 | 248 | 1544.58 | 123 | 1544.58 | 1587.81 | 0.9728 | 0.9728 |
| g-labels | 320 | 320 | 4592.69 | 213 | 4571.15 | 4596.71 | 0.9991 | 0.9944 |
| n-pump | 20000 | 483 | 1050.96 | 123 | 1050.96 | 1158.60 | 0.9071 | 0.9071 |
| n-weighing | 5000 | 825 | 6175.08 | 321 | 2863.90 | 2930.40 | 2.1073 | 0.9773 |
| n-stage | 7200 | 1798 | 5209.79 | 123 | 5209.79 | 5350.40 | 0.9737 | 0.9737 |
| r-pages | 8000 | 909 | 538.96 | 132 | 485.12 | 519.42 | 1.0376 | 0.9340 |
| r-returns | 3600 | 237 | 1233.17 | 132 | 1032.54 | 1235.92 | 0.9978 | 0.8354 |
| r-notices | 4200 | 313 | 12329.00 | 321 | 3345.27 | 3745.56 | 3.2916 | 0.8931 |
