# Four calculations in one executable

[Plan](DESIGN.md) · [Audit](audit.py) · [First pass](measurements/commands-1.jsonl) · [Reverse pass](measurements/commands-2.jsonl)

Across 72 reserved jobs the installed Python accelerator took 4.288× and 3.849× as long as the combined program. The combined program won 72 and 72 of 72 comparisons. Direct Python code took 8.999× and 7.498× as long overall and 4.552× and 4.116× as long on the short jobs.

The four standalone Go programs took 0.994× and 0.977× as long as the combined binary on the same mix. The combined program won 34 and 35 of 72 head-to-head tests. The same algorithms run on both sides of this comparison. Small differences can reflect launch noise.

All 2,880 process launches returned the expected bytes. The same Apple Silicon Mac ran both passes, with CPython 3.13.18 and 3.15.3. Each of the 24 previously unseen applications supplied three jobs. Each method ran once in each of five shuffled blocks. Pass two reversed the jobs and the methods. C is the combined command. S is the matching single-purpose command. P uses the installed portable [0.27.0 package](https://github.com/hugolikesC/speedups/releases/tag/v0.27.0). D runs the literal application.

The timer includes spawning a process, reading a prepared local file, doing the work, collecting output and exit. Builds, installation, generating inputs and checking results are separate. Files may be in the operating system cache. The Python comparisons include interpreter overhead. Nothing here establishes a speedup for arbitrary programs.

## Prespecified targets

P and D each require a twofold advantage in total with no individual loss above 10% on either pass. S requires total C time within 10% of the separate commands or faster, on both passes. The breakdown shows the same checks for each family and size.

| Group | Jobs | P | D | S |
| --- | ---: | --- | --- | --- |
| all | 72 | Yes | Yes | Yes |
| sum | 18 | Yes | Yes | Yes |
| ranges | 18 | Yes | Yes | Yes |
| step | 18 | Yes | Yes | Yes |
| walk | 18 | Yes | Yes | Yes |
| short | 24 | Yes | Yes | Yes |
| middle | 24 | Yes | Yes | Yes |
| large | 24 | Yes | Yes | Yes |

## Timings

Divide the sum of the competing method’s medians by the sum for C on the same jobs. A ratio above one favors C. The low and high values are individual extremes. Times are sums in milliseconds. Family groups and size groups overlap.

| Pass | Group | Rival | C ms | Rival ms | Ratio | Wins | Ties | Losses | Low | High |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | all | P | 844.901 | 3622.552 | 4.288× | 72 | 0 | 0 | 2.715× | 6.013× |
| 1 | all | D | 844.901 | 7603.239 | 8.999× | 72 | 0 | 0 | 3.152× | 22.586× |
| 1 | all | S | 844.901 | 840.084 | 0.994× | 34 | 0 | 38 | 0.631× | 1.483× |
| 1 | sum | P | 213.963 | 975.607 | 4.560× | 18 | 0 | 0 | 2.920× | 6.013× |
| 1 | sum | D | 213.963 | 2113.329 | 9.877× | 18 | 0 | 0 | 3.679× | 22.586× |
| 1 | sum | S | 213.963 | 205.216 | 0.959× | 5 | 0 | 13 | 0.763× | 1.320× |
| 1 | ranges | P | 213.425 | 940.011 | 4.404× | 18 | 0 | 0 | 3.189× | 5.530× |
| 1 | ranges | D | 213.425 | 1900.987 | 8.907× | 18 | 0 | 0 | 3.152× | 19.010× |
| 1 | ranges | S | 213.425 | 227.774 | 1.067× | 11 | 0 | 7 | 0.751× | 1.483× |
| 1 | step | P | 217.633 | 874.697 | 4.019× | 18 | 0 | 0 | 3.217× | 5.040× |
| 1 | step | D | 217.633 | 2395.259 | 11.006× | 18 | 0 | 0 | 4.050× | 22.345× |
| 1 | step | S | 217.633 | 220.855 | 1.015× | 11 | 0 | 7 | 0.746× | 1.428× |
| 1 | walk | P | 199.879 | 832.237 | 4.164× | 18 | 0 | 0 | 2.715× | 4.961× |
| 1 | walk | D | 199.879 | 1193.664 | 5.972× | 18 | 0 | 0 | 3.723× | 11.599× |
| 1 | walk | S | 199.879 | 186.239 | 0.932× | 7 | 0 | 11 | 0.631× | 1.128× |
| 1 | short | P | 241.302 | 1129.016 | 4.679× | 24 | 0 | 0 | 3.748× | 6.013× |
| 1 | short | D | 241.302 | 1098.350 | 4.552× | 24 | 0 | 0 | 3.657× | 5.265× |
| 1 | short | S | 241.302 | 241.606 | 1.001× | 14 | 0 | 10 | 0.763× | 1.308× |
| 1 | middle | P | 256.430 | 1164.411 | 4.541× | 24 | 0 | 0 | 3.473× | 5.530× |
| 1 | middle | D | 256.430 | 1345.570 | 5.247× | 24 | 0 | 0 | 3.152× | 7.927× |
| 1 | middle | S | 256.430 | 255.079 | 0.995× | 10 | 0 | 14 | 0.777× | 1.320× |
| 1 | large | P | 347.168 | 1329.125 | 3.828× | 24 | 0 | 0 | 2.715× | 5.861× |
| 1 | large | D | 347.168 | 5159.319 | 14.861× | 24 | 0 | 0 | 5.196× | 22.586× |
| 1 | large | S | 347.168 | 343.398 | 0.989× | 10 | 0 | 14 | 0.631× | 1.483× |
| 2 | all | P | 878.960 | 3383.025 | 3.849× | 72 | 0 | 0 | 2.253× | 5.366× |
| 2 | all | D | 878.960 | 6590.341 | 7.498× | 72 | 0 | 0 | 2.928× | 26.626× |
| 2 | all | S | 878.960 | 858.434 | 0.977× | 35 | 0 | 37 | 0.543× | 1.571× |
| 2 | sum | P | 233.363 | 867.294 | 3.717× | 18 | 0 | 0 | 2.253× | 5.068× |
| 2 | sum | D | 233.363 | 1984.844 | 8.505× | 18 | 0 | 0 | 3.065× | 21.580× |
| 2 | sum | S | 233.363 | 212.345 | 0.910× | 6 | 0 | 12 | 0.552× | 1.402× |
| 2 | ranges | P | 226.041 | 862.452 | 3.815× | 18 | 0 | 0 | 2.681× | 4.840× |
| 2 | ranges | D | 226.041 | 1513.679 | 6.696× | 18 | 0 | 0 | 2.928× | 18.596× |
| 2 | ranges | S | 226.041 | 237.449 | 1.050× | 12 | 0 | 6 | 0.779× | 1.270× |
| 2 | step | P | 213.146 | 845.628 | 3.967× | 18 | 0 | 0 | 2.698× | 5.093× |
| 2 | step | D | 213.146 | 2045.832 | 9.598× | 18 | 0 | 0 | 3.869× | 26.626× |
| 2 | step | S | 213.146 | 204.262 | 0.958× | 11 | 0 | 7 | 0.543× | 1.284× |
| 2 | walk | P | 206.411 | 807.651 | 3.913× | 18 | 0 | 0 | 2.826× | 5.366× |
| 2 | walk | D | 206.411 | 1045.987 | 5.068× | 18 | 0 | 0 | 3.347× | 7.761× |
| 2 | walk | S | 206.411 | 204.378 | 0.990× | 6 | 0 | 12 | 0.822× | 1.571× |
| 2 | short | P | 254.126 | 1063.864 | 4.186× | 24 | 0 | 0 | 3.528× | 5.068× |
| 2 | short | D | 254.126 | 1046.075 | 4.116× | 24 | 0 | 0 | 3.528× | 5.486× |
| 2 | short | S | 254.126 | 255.171 | 1.004× | 10 | 0 | 14 | 0.757× | 1.270× |
| 2 | middle | P | 281.718 | 1084.176 | 3.848× | 24 | 0 | 0 | 2.826× | 5.366× |
| 2 | middle | D | 281.718 | 1277.451 | 4.534× | 24 | 0 | 0 | 2.928× | 7.149× |
| 2 | middle | S | 281.718 | 275.131 | 0.977× | 11 | 0 | 13 | 0.629× | 1.571× |
| 2 | large | P | 343.116 | 1234.985 | 3.599× | 24 | 0 | 0 | 2.253× | 5.093× |
| 2 | large | D | 343.116 | 4266.816 | 12.435× | 24 | 0 | 0 | 5.074× | 26.626× |
| 2 | large | S | 343.116 | 328.132 | 0.956× | 14 | 0 | 10 | 0.543× | 1.284× |

## Pass 1 job medians in milliseconds

| Command | Job | Size | Work | C | S | P | D |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| sum | [D](new/q13/D/README.md) | short | 2 × 4 rows | 8.784 | 9.520 | 45.603 | 45.362 |
| sum | [G](new/q13/G/README.md) | short | 3 × 4 rows | 8.635 | 9.060 | 51.927 | 43.518 |
| sum | [R](new/q13/R/README.md) | short | 4 × 4 rows | 9.228 | 8.630 | 48.567 | 47.101 |
| sum | [V](new/q13/V/README.md) | short | 2 × 4 rows | 12.280 | 9.372 | 58.081 | 51.235 |
| sum | [AA](new/q13/AA/README.md) | short | 3 × 4 rows | 8.992 | 8.941 | 45.507 | 41.755 |
| sum | [AE](new/q13/AE/README.md) | short | 4 × 4 rows | 12.082 | 10.934 | 54.123 | 44.456 |
| ranges | [D](new/q14/D/README.md) | short | 40 terms | 8.896 | 9.547 | 48.540 | 46.753 |
| ranges | [G](new/q14/G/README.md) | short | 256 terms | 9.777 | 10.928 | 50.611 | 44.265 |
| ranges | [R](new/q14/R/README.md) | short | 48 terms | 8.905 | 11.648 | 49.246 | 42.990 |
| ranges | [V](new/q14/V/README.md) | short | 100 terms | 11.848 | 11.274 | 44.829 | 43.335 |
| ranges | [AA](new/q14/AA/README.md) | short | 50 terms | 10.265 | 10.462 | 53.563 | 54.048 |
| ranges | [AE](new/q14/AE/README.md) | short | 224 terms | 10.379 | 10.030 | 49.722 | 41.444 |
| step | [D](new/q15/D/README.md) | short | 12 ticks | 10.173 | 12.101 | 43.855 | 46.494 |
| step | [G](new/q15/G/README.md) | short | 12 ticks | 9.257 | 9.372 | 40.856 | 45.383 |
| step | [R](new/q15/R/README.md) | short | 12 ticks | 10.397 | 10.482 | 45.606 | 49.398 |
| step | [V](new/q15/V/README.md) | short | 12 ticks | 11.717 | 10.660 | 44.716 | 47.451 |
| step | [AA](new/q15/AA/README.md) | short | 12 ticks | 10.704 | 12.287 | 44.036 | 50.006 |
| step | [AE](new/q15/AE/README.md) | short | 12 ticks | 9.230 | 9.804 | 45.288 | 45.168 |
| walk | [D](new/q16/D/README.md) | short | 3 paths ≤ 6 | 9.490 | 10.644 | 43.428 | 43.877 |
| walk | [G](new/q16/G/README.md) | short | 3 paths ≤ 6 | 8.991 | 9.848 | 43.097 | 44.766 |
| walk | [R](new/q16/R/README.md) | short | 3 paths ≤ 6 | 8.865 | 8.509 | 43.270 | 45.318 |
| walk | [V](new/q16/V/README.md) | short | 3 paths ≤ 6 | 10.427 | 8.404 | 43.735 | 44.449 |
| walk | [AA](new/q16/AA/README.md) | short | 3 paths ≤ 6 | 8.841 | 9.083 | 41.573 | 40.869 |
| walk | [AE](new/q16/AE/README.md) | short | 3 paths ≤ 6 | 13.138 | 10.068 | 49.237 | 48.908 |
| sum | [D](new/q13/D/README.md) | middle | 2 × 512 rows | 9.362 | 10.676 | 48.323 | 46.823 |
| sum | [G](new/q13/G/README.md) | middle | 3 × 64 rows | 10.731 | 10.104 | 51.269 | 71.875 |
| sum | [R](new/q13/R/README.md) | middle | 4 × 20 rows | 9.663 | 9.494 | 45.865 | 44.885 |
| sum | [V](new/q13/V/README.md) | middle | 2 × 512 rows | 10.310 | 9.857 | 50.704 | 61.619 |
| sum | [AA](new/q13/AA/README.md) | middle | 3 × 64 rows | 9.042 | 11.938 | 49.201 | 59.895 |
| sum | [AE](new/q13/AE/README.md) | middle | 4 × 20 rows | 12.320 | 11.595 | 52.182 | 47.393 |
| ranges | [D](new/q14/D/README.md) | middle | 26,011 terms | 15.221 | 15.051 | 52.866 | 53.674 |
| ranges | [G](new/q14/G/README.md) | middle | 28,561 terms | 9.962 | 9.062 | 54.291 | 46.741 |
| ranges | [R](new/q14/R/README.md) | middle | 26,100 terms | 8.782 | 9.699 | 46.936 | 44.451 |
| ranges | [V](new/q14/V/README.md) | middle | 29,241 terms | 8.967 | 9.414 | 44.004 | 42.028 |
| ranges | [AA](new/q14/AA/README.md) | middle | 26,714 terms | 15.559 | 13.741 | 57.659 | 49.036 |
| ranges | [AE](new/q14/AE/README.md) | middle | 29,240 terms | 8.624 | 10.768 | 47.688 | 46.237 |
| step | [D](new/q15/D/README.md) | middle | 200,000 ticks | 9.490 | 9.667 | 42.589 | 75.229 |
| step | [G](new/q15/G/README.md) | middle | 200,000 ticks | 13.255 | 10.302 | 46.302 | 66.581 |
| step | [R](new/q15/R/README.md) | middle | 200,000 ticks | 12.232 | 10.288 | 55.064 | 71.019 |
| step | [V](new/q15/V/README.md) | middle | 200,000 ticks | 8.323 | 8.501 | 41.943 | 59.421 |
| step | [AA](new/q15/AA/README.md) | middle | 200,000 ticks | 12.374 | 12.925 | 48.893 | 64.584 |
| step | [AE](new/q15/AE/README.md) | middle | 200,000 ticks | 11.103 | 11.004 | 49.934 | 76.852 |
| walk | [D](new/q16/D/README.md) | middle | 64 paths ≤ 4,096 | 12.221 | 11.961 | 52.358 | 54.606 |
| walk | [G](new/q16/G/README.md) | middle | 64 paths ≤ 4,096 | 9.090 | 9.515 | 44.491 | 52.811 |
| walk | [R](new/q16/R/README.md) | middle | 64 paths ≤ 4,096 | 10.925 | 10.838 | 43.445 | 51.362 |
| walk | [V](new/q16/V/README.md) | middle | 64 paths ≤ 4,096 | 9.279 | 10.471 | 45.598 | 50.276 |
| walk | [AA](new/q16/AA/README.md) | middle | 64 paths ≤ 4,096 | 10.570 | 9.519 | 48.016 | 58.289 |
| walk | [AE](new/q16/AE/README.md) | middle | 64 paths ≤ 4,096 | 9.028 | 8.689 | 44.789 | 49.884 |
| sum | [D](new/q13/D/README.md) | large | 2 × 2048 rows | 16.572 | 16.860 | 80.066 | 126.694 |
| sum | [G](new/q13/G/README.md) | large | 3 × 160 rows | 22.513 | 18.125 | 65.736 | 508.482 |
| sum | [R](new/q13/R/README.md) | large | 4 × 48 rows | 9.110 | 9.077 | 53.392 | 59.024 |
| sum | [V](new/q13/V/README.md) | large | 2 × 2048 rows | 13.653 | 12.137 | 64.197 | 305.923 |
| sum | [AA](new/q13/AA/README.md) | large | 3 × 160 rows | 14.369 | 14.257 | 54.744 | 305.321 |
| sum | [AE](new/q13/AE/README.md) | large | 4 × 48 rows | 16.317 | 14.637 | 56.120 | 201.968 |
| ranges | [D](new/q14/D/README.md) | large | 2,514,726 terms | 15.836 | 12.762 | 50.508 | 301.057 |
| ranges | [G](new/q14/G/README.md) | large | 2,560,000 terms | 15.266 | 18.794 | 61.530 | 249.637 |
| ranges | [R](new/q14/R/README.md) | large | 2,552,584 terms | 15.029 | 22.282 | 57.067 | 252.921 |
| ranges | [V](new/q14/V/README.md) | large | 2,547,216 terms | 11.944 | 15.085 | 55.839 | 184.648 |
| ranges | [AA](new/q14/AA/README.md) | large | 2,529,432 terms | 15.599 | 11.723 | 52.103 | 183.868 |
| ranges | [AE](new/q14/AE/README.md) | large | 2,547,215 terms | 12.567 | 15.507 | 63.009 | 173.852 |
| step | [D](new/q15/D/README.md) | large | 2,000,000 ticks | 14.488 | 19.521 | 57.068 | 312.859 |
| step | [G](new/q15/G/README.md) | large | 2,000,000 ticks | 13.153 | 11.534 | 53.362 | 270.744 |
| step | [R](new/q15/R/README.md) | large | 2,000,000 ticks | 17.052 | 12.724 | 55.303 | 364.634 |
| step | [V](new/q15/V/README.md) | large | 2,000,000 ticks | 14.440 | 11.842 | 55.922 | 161.495 |
| step | [AA](new/q15/AA/README.md) | large | 2,000,000 ticks | 14.500 | 15.355 | 53.309 | 236.119 |
| step | [AE](new/q15/AE/README.md) | large | 2,000,000 ticks | 15.745 | 22.486 | 50.652 | 351.823 |
| walk | [D](new/q16/D/README.md) | large | 128 paths ≤ 16,384 | 11.264 | 11.610 | 45.001 | 101.198 |
| walk | [G](new/q16/G/README.md) | large | 128 paths ≤ 16,384 | 11.848 | 9.626 | 51.584 | 93.556 |
| walk | [R](new/q16/R/README.md) | large | 128 paths ≤ 16,384 | 9.945 | 10.364 | 45.864 | 115.348 |
| walk | [V](new/q16/V/README.md) | large | 128 paths ≤ 16,384 | 14.767 | 13.974 | 49.852 | 105.053 |
| walk | [AA](new/q16/AA/README.md) | large | 128 paths ≤ 16,384 | 12.138 | 11.093 | 45.178 | 94.089 |
| walk | [AE](new/q16/AE/README.md) | large | 128 paths ≤ 16,384 | 19.053 | 12.021 | 51.722 | 99.005 |

## Pass 2 job medians in milliseconds

| Command | Job | Size | Work | C | S | P | D |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| sum | [D](new/q13/D/README.md) | short | 2 × 4 rows | 8.685 | 9.130 | 43.289 | 37.417 |
| sum | [G](new/q13/G/README.md) | short | 3 × 4 rows | 11.239 | 10.558 | 46.773 | 40.134 |
| sum | [R](new/q13/R/README.md) | short | 4 × 4 rows | 8.930 | 9.574 | 45.256 | 48.995 |
| sum | [V](new/q13/V/README.md) | short | 2 × 4 rows | 9.042 | 8.391 | 45.296 | 41.799 |
| sum | [AA](new/q13/AA/README.md) | short | 3 × 4 rows | 11.157 | 12.938 | 49.514 | 42.008 |
| sum | [AE](new/q13/AE/README.md) | short | 4 × 4 rows | 12.008 | 11.434 | 45.872 | 44.180 |
| ranges | [D](new/q14/D/README.md) | short | 40 terms | 10.250 | 10.970 | 45.101 | 41.974 |
| ranges | [G](new/q14/G/README.md) | short | 256 terms | 11.558 | 14.107 | 45.609 | 40.909 |
| ranges | [R](new/q14/R/README.md) | short | 48 terms | 11.675 | 9.791 | 42.947 | 41.498 |
| ranges | [V](new/q14/V/README.md) | short | 100 terms | 10.492 | 10.037 | 40.661 | 48.004 |
| ranges | [AA](new/q14/AA/README.md) | short | 50 terms | 11.021 | 12.073 | 45.975 | 43.986 |
| ranges | [AE](new/q14/AE/README.md) | short | 224 terms | 12.839 | 16.307 | 47.776 | 45.296 |
| step | [D](new/q15/D/README.md) | short | 12 ticks | 11.215 | 8.490 | 45.657 | 43.389 |
| step | [G](new/q15/G/README.md) | short | 12 ticks | 9.750 | 11.828 | 47.434 | 43.023 |
| step | [R](new/q15/R/README.md) | short | 12 ticks | 10.807 | 9.668 | 49.241 | 45.233 |
| step | [V](new/q15/V/README.md) | short | 12 ticks | 10.645 | 10.605 | 41.090 | 43.621 |
| step | [AA](new/q15/AA/README.md) | short | 12 ticks | 9.788 | 11.228 | 42.566 | 45.691 |
| step | [AE](new/q15/AE/README.md) | short | 12 ticks | 9.299 | 8.643 | 39.803 | 41.912 |
| walk | [D](new/q16/D/README.md) | short | 3 paths ≤ 6 | 11.462 | 11.733 | 40.437 | 45.910 |
| walk | [G](new/q16/G/README.md) | short | 3 paths ≤ 6 | 9.539 | 8.984 | 43.479 | 46.712 |
| walk | [R](new/q16/R/README.md) | short | 3 paths ≤ 6 | 10.931 | 10.894 | 42.030 | 43.761 |
| walk | [V](new/q16/V/README.md) | short | 3 paths ≤ 6 | 9.711 | 9.387 | 40.705 | 41.919 |
| walk | [AA](new/q16/AA/README.md) | short | 3 paths ≤ 6 | 11.534 | 9.638 | 43.746 | 46.013 |
| walk | [AE](new/q16/AE/README.md) | short | 3 paths ≤ 6 | 10.549 | 8.765 | 43.606 | 42.691 |
| sum | [D](new/q13/D/README.md) | middle | 2 × 512 rows | 11.927 | 9.384 | 49.200 | 48.732 |
| sum | [G](new/q13/G/README.md) | middle | 3 × 64 rows | 9.953 | 11.347 | 44.757 | 71.154 |
| sum | [R](new/q13/R/README.md) | middle | 4 × 20 rows | 10.013 | 9.646 | 44.699 | 43.669 |
| sum | [V](new/q13/V/README.md) | middle | 2 × 512 rows | 10.030 | 14.061 | 46.916 | 65.518 |
| sum | [AA](new/q13/AA/README.md) | middle | 3 × 64 rows | 15.089 | 13.223 | 47.052 | 63.719 |
| sum | [AE](new/q13/AE/README.md) | middle | 4 × 20 rows | 14.574 | 9.461 | 47.469 | 44.674 |
| ranges | [D](new/q14/D/README.md) | middle | 26,011 terms | 11.602 | 9.034 | 52.352 | 46.998 |
| ranges | [G](new/q14/G/README.md) | middle | 28,561 terms | 13.150 | 14.964 | 43.211 | 44.410 |
| ranges | [R](new/q14/R/README.md) | middle | 26,100 terms | 15.067 | 12.945 | 44.756 | 44.124 |
| ranges | [V](new/q14/V/README.md) | middle | 29,241 terms | 9.941 | 9.463 | 41.470 | 40.701 |
| ranges | [AA](new/q14/AA/README.md) | middle | 26,714 terms | 9.376 | 9.964 | 43.322 | 42.816 |
| ranges | [AE](new/q14/AE/README.md) | middle | 29,240 terms | 11.833 | 12.721 | 46.350 | 44.354 |
| step | [D](new/q15/D/README.md) | middle | 200,000 ticks | 9.549 | 12.151 | 39.319 | 63.210 |
| step | [G](new/q15/G/README.md) | middle | 200,000 ticks | 9.314 | 10.705 | 42.945 | 62.745 |
| step | [R](new/q15/R/README.md) | middle | 200,000 ticks | 15.327 | 9.633 | 45.421 | 73.638 |
| step | [V](new/q15/V/README.md) | middle | 200,000 ticks | 11.335 | 11.414 | 47.793 | 56.930 |
| step | [AA](new/q15/AA/README.md) | middle | 200,000 ticks | 13.139 | 13.175 | 48.007 | 63.210 |
| step | [AE](new/q15/AE/README.md) | middle | 200,000 ticks | 13.717 | 13.951 | 46.269 | 70.121 |
| walk | [D](new/q16/D/README.md) | middle | 64 paths ≤ 4,096 | 10.873 | 10.089 | 42.936 | 46.710 |
| walk | [G](new/q16/G/README.md) | middle | 64 paths ≤ 4,096 | 10.812 | 10.521 | 46.342 | 48.047 |
| walk | [R](new/q16/R/README.md) | middle | 64 paths ≤ 4,096 | 8.730 | 13.716 | 46.850 | 46.679 |
| walk | [V](new/q16/V/README.md) | middle | 64 paths ≤ 4,096 | 14.659 | 12.825 | 41.419 | 49.064 |
| walk | [AA](new/q16/AA/README.md) | middle | 64 paths ≤ 4,096 | 10.383 | 10.216 | 41.724 | 49.710 |
| walk | [AE](new/q16/AE/README.md) | middle | 64 paths ≤ 4,096 | 11.323 | 10.523 | 43.599 | 46.518 |
| sum | [D](new/q13/D/README.md) | large | 2 × 2048 rows | 17.780 | 16.204 | 52.166 | 114.054 |
| sum | [G](new/q13/G/README.md) | large | 3 × 160 rows | 22.051 | 12.173 | 49.670 | 438.686 |
| sum | [R](new/q13/R/README.md) | large | 4 × 48 rows | 9.306 | 10.356 | 43.299 | 49.240 |
| sum | [V](new/q13/V/README.md) | large | 2 × 2048 rows | 21.305 | 14.941 | 56.874 | 245.457 |
| sum | [AA](new/q13/AA/README.md) | large | 3 × 160 rows | 15.426 | 14.768 | 54.413 | 332.904 |
| sum | [AE](new/q13/AE/README.md) | large | 4 × 48 rows | 14.846 | 14.758 | 54.779 | 212.504 |
| ranges | [D](new/q14/D/README.md) | large | 2,514,726 terms | 11.086 | 12.123 | 53.661 | 206.154 |
| ranges | [G](new/q14/G/README.md) | large | 2,560,000 terms | 14.322 | 16.912 | 51.779 | 175.815 |
| ranges | [R](new/q14/R/README.md) | large | 2,552,584 terms | 14.773 | 14.502 | 55.280 | 180.514 |
| ranges | [V](new/q14/V/README.md) | large | 2,547,216 terms | 13.443 | 15.446 | 57.075 | 134.897 |
| ranges | [AA](new/q14/AA/README.md) | large | 2,529,432 terms | 14.727 | 15.596 | 54.495 | 136.008 |
| ranges | [AE](new/q14/AE/README.md) | large | 2,547,215 terms | 18.885 | 20.494 | 50.632 | 155.219 |
| step | [D](new/q15/D/README.md) | large | 2,000,000 ticks | 11.032 | 14.166 | 56.184 | 272.882 |
| step | [G](new/q15/G/README.md) | large | 2,000,000 ticks | 12.789 | 13.371 | 51.804 | 209.416 |
| step | [R](new/q15/R/README.md) | large | 2,000,000 ticks | 10.976 | 10.985 | 43.192 | 292.256 |
| step | [V](new/q15/V/README.md) | large | 2,000,000 ticks | 13.528 | 14.305 | 52.148 | 137.476 |
| step | [AA](new/q15/AA/README.md) | large | 2,000,000 ticks | 18.823 | 10.213 | 50.777 | 227.315 |
| step | [AE](new/q15/AE/README.md) | large | 2,000,000 ticks | 12.113 | 9.733 | 55.980 | 253.765 |
| walk | [D](new/q16/D/README.md) | large | 128 paths ≤ 16,384 | 11.305 | 11.729 | 46.720 | 79.018 |
| walk | [G](new/q16/G/README.md) | large | 128 paths ≤ 16,384 | 10.087 | 9.783 | 50.090 | 78.289 |
| walk | [R](new/q16/R/README.md) | large | 128 paths ≤ 16,384 | 17.934 | 14.735 | 56.648 | 90.990 |
| walk | [V](new/q16/V/README.md) | large | 128 paths ≤ 16,384 | 10.597 | 12.723 | 46.819 | 82.050 |
| walk | [AA](new/q16/AA/README.md) | large | 128 paths ≤ 16,384 | 13.480 | 14.664 | 43.576 | 81.095 |
| walk | [AE](new/q16/AE/README.md) | large | 128 paths ≤ 16,384 | 12.502 | 13.453 | 46.926 | 80.811 |
